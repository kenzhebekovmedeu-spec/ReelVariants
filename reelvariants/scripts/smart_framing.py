"""Shot-stable face framing with explicit no-face and missing-detector fallbacks."""
import re
import statistics
import subprocess
from pathlib import Path

from framing import analysis, filter_for

MODEL=Path(__file__).resolve().parents[1]/"assets"/"models"/"face_detection_yunet_2023mar.onnx"

def shot_boundaries(times,duration,min_shot=.75,max_shots=24):
    points=[0.]
    for t in sorted(set(times)):
        if len(points)>=max_shots:break
        if t-points[-1]>=min_shot and duration-t>=min_shot:
            points.append(t)
    return list(zip(points,points[1:]+[duration]))

def scene_times(source,index,start,end):
    cmd=["ffmpeg","-hide_banner","-nostdin","-v","info","-ss",f"{start:.6f}","-t",f"{end-start:.6f}",
         "-threads","2","-protocol_whitelist","file,crypto,data","-i",str(source),"-map",f"0:{index}",
         "-vf","scale=320:-2,select='gt(scene,0.32)',showinfo","-an","-f","null","-"]
    try:
        r=subprocess.run(cmd,capture_output=True,encoding="utf-8",errors="replace",timeout=90)
        return [float(t) for t in re.findall(r"pts_time:([0-9.]+)",r.stderr)] if r.returncode==0 else []
    except (OSError,subprocess.TimeoutExpired):return []

def focus_from_faces(frames,region,source_aspect,target_aspect):
    x,y,w,h=region
    centers=[]; widths=[]
    active_aspect=source_aspect*w/h
    crop_fraction=min(1.,target_aspect/active_aspect)
    for boxes in frames:
        # Group people in the same shot rather than guessing the active speaker.
        boxes=[b for b in boxes if b[2]>0 and b[3]>0 and x<=b[0]+b[2]/2<=x+w and y<=b[1]+b[3]/2<=y+h]
        if not boxes:continue
        left,right=min(b[0] for b in boxes),max(b[0]+b[2] for b in boxes)
        top,bottom=min(b[1] for b in boxes),max(b[1]+b[3] for b in boxes)
        centers.append(((left+right-2*x)/(2*w),(top+bottom-2*y)/(2*h)))
        widths.append((right-left)/w)
    if len(centers)<2:return None
    fx=statistics.median(a for a,b in centers);fy=statistics.median(b for a,b in centers)
    spread=max(a for a,b in centers)-min(a for a,b in centers)
    # Wide groups or a face jumping between distinct positions keep the whole frame.
    blur=active_aspect>target_aspect*1.2 and (statistics.median(widths)>.94*crop_fraction or spread>.8*crop_fraction)
    return {"focus_x":round(max(0,min(1,fx)),4),"focus_y":round(max(0,min(1,fy)),4),
            "method":"face-group-context" if blur else "face-median","layout":"blur" if blur else "crop",
            "face_samples":len(centers),"region":list(region)}

def choose_layout(info,faces,source_aspect,target_aspect,detector_available):
    if faces:return faces
    wide=source_aspect*info["region"][2]/info["region"][3]>target_aspect*1.2
    blur=detector_available and wide and info["method"]=="center-fallback"
    return {**info,"layout":"blur" if blur else "crop",
            "method":"no-face-context" if blur else info["method"],
            "face_detector":"available" if detector_available else "unavailable"}

def open_detector():
    try:
        import cv2
        import numpy as np
        if not MODEL.is_file():return None
        cv2.setNumThreads(1)
        detector=cv2.FaceDetectorYN.create(str(MODEL),"",(320,320),.65,.3,80)
        return cv2,np,detector
    except (ImportError,OSError,RuntimeError,AttributeError):return None
    except Exception:return None  # Optional detector must not make core rendering unusable.

def face_frames(source,index,start,end,aspect,backend):
    cv2,np,det=backend
    if aspect>=1: w,h=512,max(64,round(512/aspect))
    else: w,h=max(64,round(512*aspect)),512
    cmd=["ffmpeg","-hide_banner","-nostdin","-v","error","-ss",f"{start:.6f}","-t",f"{end-start:.6f}",
         "-threads","2","-protocol_whitelist","file,crypto,data","-i",str(source),"-map",f"0:{index}",
         "-vf",f"fps={5/max(.2,end-start):.8f},scale={w}:{h},format=bgr24","-frames:v","5","-threads","1","-f","rawvideo","pipe:1"]
    try:
        r=subprocess.run(cmd,capture_output=True,timeout=45)
        if r.returncode:return []
        stride=w*h*3;frames=[]
        det.setInputSize((w,h))
        for pos in range(0,len(r.stdout)-stride+1,stride):
            img=np.frombuffer(r.stdout[pos:pos+stride],dtype=np.uint8).reshape(h,w,3)
            _,rows=det.detect(img)
            frames.append([] if rows is None else [(float(b[0])/w,float(b[1])/h,float(b[2])/w,float(b[3])/h)
                                                   for b in rows if b[2]>=18 and b[3]>=18])
        return frames
    except (OSError,subprocess.TimeoutExpired,cv2.error):return []

def smart_shots(source,meta,start,end,target_w,target_h,hint=None):
    duration=end-start;aspect=meta.get("display_width",meta["width"])/meta.get("display_height",meta["height"])
    if hint is not None:
        return [{"start":0.,"end":duration,"layout":"crop",**analysis(source,meta["video_index"],start,end,hint)}]
    backend=open_detector()
    shots=[]
    for a,b in shot_boundaries(scene_times(source,meta["video_index"],start,end),duration):
        info=analysis(source,meta["video_index"],start+a,start+b)
        frames=face_frames(source,meta["video_index"],start+a,start+b,aspect,backend) if backend else []
        faces=focus_from_faces(frames,info["region"],aspect,target_w/target_h) if frames else None
        result=choose_layout(info,faces,aspect,target_w/target_h,backend is not None and len(frames)>=2)
        shots.append({"start":a,"end":b,**result})
    return shots

def shot_filter(input_label,output_label,shot,w,h):
    trim=f"trim=start={shot['start']:.6f}:end={shot['end']:.6f},setpts=PTS-STARTPTS"
    if shot["layout"]=="crop":
        resize=filter_for(w,h,shot)
        return [f"[{input_label}]{trim},{resize},setsar=1,format=yuv420p[{output_label}]"]
    # Preserve all visual content over a full-height soft background, no black bars.
    return [f"[{input_label}]{trim},split=2[{output_label}bg][{output_label}front]",
            f"[{output_label}bg]scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h},gblur=sigma=20[{output_label}blur]",
            f"[{output_label}front]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2[{output_label}fit]",
            f"[{output_label}blur][{output_label}fit]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[{output_label}]"]