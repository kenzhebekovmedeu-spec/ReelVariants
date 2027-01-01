"""Bounded, CPU-only crop analysis for vertical video."""
import subprocess

SAMPLE_W, SAMPLE_H = 96,54

def sample_frames(source, video_index, start, end):
    rate=6/max(0.3,end-start)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-ss",f"{start:.6f}","-t",f"{end-start:.6f}",
         "-threads","2","-protocol_whitelist","file,crypto,data","-i",str(source),"-map",f"0:{video_index}",
         "-vf",f"fps={rate:.8f},scale={SAMPLE_W}:{SAMPLE_H},format=gray","-frames:v","6","-threads","1","-f","rawvideo","pipe:1"]
    try:
        result=subprocess.run(cmd,capture_output=True,timeout=60)
        if result.returncode:return []
        stride=SAMPLE_W*SAMPLE_H
        return [result.stdout[i:i+stride] for i in range(0,len(result.stdout)-stride+1,stride)]
    except (OSError,subprocess.TimeoutExpired):
        return []

def border_region(frames,w=SAMPLE_W,h=SAMPLE_H):
    if len(frames)<3:return (0,0,w,h)
    rowdark=lambda y: all(sum(v<=18 for v in f[y*w:(y+1)*w])>=w*.97 for f in frames)
    coldark=lambda x: all(sum(f[y*w+x]<=18 for y in range(h))>=h*.97 for f in frames)
    t=b=l=r=0
    while t<h//2 and rowdark(t):t+=1
    while b<h//2 and rowdark(h-1-b):b+=1
    while l<w//2 and coldark(l):l+=1
    while r<w//2 and coldark(w-1-r):r+=1
    if min(t,b)<2 or abs(t-b)>2 or h-t-b<h*.28:t=b=0
    if min(l,r)<2 or abs(l-r)>2 or w-l-r<w*.28:l=r=0
    return (l,t,w-r,h-b)

def motion_focus(frames, region,w=SAMPLE_W,h=SAMPLE_H):
    if len(frames)<3:return (0.5,0.5,"center-fallback")
    l,t,r,b=region
    sx=sy=total=0.0
    points=[(x,y,y*w+x) for y in range(t+1,max(t+2,b-max(2,(b-t)//8))) for x in range(l+1,r-1)]
    if not points:return (0.5,0.5,"center-fallback")
    for before,after in zip(frames,frames[1:]):
        diffs=[abs(after[i]-before[i]) for _,_,i in points]
        if sum(diffs)/len(diffs)>42:continue
        strong=sum(d>20 for d in diffs)
        if strong<8 or strong>len(diffs)*.52:continue
        for (x,y,_),d in zip(points,diffs):
            d=max(0,d-18);total+=d;sx+=(x-l)*d;sy+=(y-t)*d
    if total<150:return (0.5,0.5,"center-fallback")
    return (max(.15,min(.85,sx/total/max(1,r-l))),max(.2,min(.8,sy/total/max(1,b-t))),"motion-heuristic")

def analysis(source,video_index,start,end,hint=None):
    frames=sample_frames(source,video_index,start,end)
    l,t,r,b=region=border_region(frames)
    x,y,method=motion_focus(frames,region)
    if hint is not None:x,y=hint;method="reviewed-focus"
    return {"focus_x":round(x,4),"focus_y":round(y,4),"method":method,
            "region":[l/SAMPLE_W,t/SAMPLE_H,(r-l)/SAMPLE_W,(b-t)/SAMPLE_H]}

def filter_for(w,h,info):
    x,y,fw,fh=info["region"]
    prefix=""
    if min(fw,fh)<.999:
        prefix=f"crop=trunc(iw*{fw:.8f}/2)*2:trunc(ih*{fh:.8f}/2)*2:trunc(iw*{x:.8f}/2)*2:trunc(ih*{y:.8f}/2)*2,"
    fx,fy=info["focus_x"],info["focus_y"]
    return (prefix+f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop={w}:{h}:max(0\\,min(iw-ow\\,iw*{fx:.6f}-ow/2)):max(0\\,min(ih-oh\\,ih*{fy:.6f}-oh/2))")
