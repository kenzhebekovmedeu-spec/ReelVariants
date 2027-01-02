#!/usr/bin/env python3
"""Render actual independently animated documentary cutouts over an edited local narration."""
import argparse
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import wave
from array import array

import reelvariants as rv
from captions import write_ass
from typography import prepare_ass_fonts
from documentary_templates import TEMPLATES, load_assets, validate_scenes, finite
from expert_templates import ID as EXPERT_ID, validate as validate_expert
from kinetic_templates import ID as KINETIC_ID, validate as validate_kinetic

def read_plan(path):
    # Keep the existing trim/crop/caption validation; duplicate narration cuts are
    # allowed ONLY for genuinely different template/scene compositions here.
    source, meta, plan = rv.load_plan(path, allow_same_cuts=True)
    raw=json.loads(path.read_text(encoding="utf-8-sig"))
    if plan["width"]*16!=plan["height"]*9:
        raise ValueError("Documentary templates require full 9:16 output.")
    if raw.get("source_has_visible_captions") is not False or meta["subtitle_tracks"]:
        raise ValueError("Inspect actual source captions before replacing full frames. Existing captions must be preserved; do not hide or duplicate them.")
    assets=load_assets(raw.get("custom_assets",{}),path.parent)
    fingerprints=set()
    for v,item in zip(plan["variants"],raw["variants"]):
        template=item.get("template")
        if template not in TEMPLATES and template not in (EXPERT_ID,KINETIC_ID):
            raise ValueError("Choose an actual Studio template ID from documentary_templates.py.")
        if v.get("style") or v.get("graphics") or v.get("sound_design")!="none":
            raise ValueError("Do not combine legacy ASS cards/style/sound with documentary scenes.")
        if template==EXPERT_ID:
            scenes=validate_expert(item.get("scenes"),v["duration"],plan["fps"],assets)
        elif template==KINETIC_ID:
            scenes=validate_kinetic(item.get("scenes"),v["duration"],plan["fps"],assets,path.parent)
            for sc in scenes:
                if sc["kind"]!="motion_insert":continue
                clip_info=rv.probe(Path(sc["clip"]))
                if clip_info["audio"] or clip_info["subtitle_tracks"] or clip_info["display_width"]*16!=clip_info["display_height"]*9:
                    raise ValueError("A motion insert must be a silent, caption-free, already portrait-rendered clip.")
                if sc["clip_start"]+sc["end"]-sc["start"]>clip_info["duration"]+.001:
                    raise ValueError("Motion insert source is too short for the requested scene.")
                sc["video_index"]=clip_info["video_index"]
        else:
            scenes=validate_scenes(item.get("scenes"),v["duration"],assets,plan["fps"])
        fingerprint=json.dumps([v["segments"],template,scenes],sort_keys=True)
        if fingerprint in fingerprints:
            raise ValueError("Duplicate montage. Choose different templates or shot compositions.")
        fingerprints.add(fingerprint)
        gain=finite(item.get("voice_gain_db",0),"voice_gain_db")
        if not -12<=gain<=12:raise ValueError("voice_gain_db must be between -12 and +12.")
        audio=item.get("paper_sound","none")
        if template in (EXPERT_ID,KINETIC_ID) and audio!="none":raise ValueError("Expert and Kinetic scenes use original narration; paper rustles are not applicable.")
        if audio not in ("none","paper"):
            raise ValueError("paper_sound must be none or paper (original nonmusical rustle).")
        v.update(template=template,scenes=scenes,voice_gain_db=gain,paper_sound=audio)
    return source,meta,plan,assets

def paper_fx(path, duration, points):
    """Original nonmusical, dry paper flicks and texture swishes. No external samples."""
    rate=24000
    n=round(duration*rate)
    a=array("h",[0])*n
    rng=random.Random(1226)
    for start in sorted(set(points)):
        at=round(start*rate)
        prev=0.
        for i in range(min(round(rate*.24),n-at)):
            t=i/rate
            noise=rng.uniform(-1,1); prev=.76*prev+.24*noise
            envelope=min(1,t/.024)*math.exp(-t*15)
            val=(noise-prev)*.035*envelope+prev*.075*envelope
            a[at+i]=max(-32768,min(32767,a[at+i]+round(32767*val)))
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(a.tobytes())

def render_variant(source,meta,plan,v,assets,target,art_width,base_cache=None):
    from paper_motion import render_scene
    w,h,fps=(plan[x] for x in ("width","height","fps"))
    temp=target.parent
    base_cache={} if base_cache is None else base_cache
    base_key=json.dumps([v["segments"],v["focus"],plan["framing"],w,h,fps,v.get("color_grade")])
    base=temp/(v["name"]+"-base.mp4")
    # Preserve the exact original narration and cut points. Add captions after
    # compositing so they remain legible during full-frame animation.
    base_v={**v,"captions":{"mode":"preserve","language":None,"cues":[]},"style":None,"graphics":[],"sound_design":"none"}
    if base_key in base_cache:
        base,base_info=base_cache[base_key]
    else:
        base_plan=plan
        if w>540 and meta["width"]<=540 and meta["height"]<=960:
            # Avoid encoding the same low-resolution face footage at 1080 twice.
            # The final composite still uses the requested output dimensions.
            base_plan={**plan,"width":540,"height":960}
        base_info=rv.render_one(source,meta,base_plan,base_v,base)
        base_cache[base_key]=(base,base_info)
    actual_frames=round(base_info["duration"]*fps)
    if v["scenes"][-1]["end_frame"]>actual_frames:
        raise ValueError("Scene extends beyond the verified rendered narration.")
    command=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n","-filter_complex_threads","1","-threads","2","-i",str(base)]
    filters=[];parts=[];cursor=0
    for i,sc in enumerate(v["scenes"]):
        file=temp/f'{v["name"]}-scene-{i:02}.mp4'
        print(f'  {v["name"]}: animated scene {i+1}/{len(v["scenes"])} ({sc["kind"]})',flush=True)
        if v["template"]==EXPERT_ID:
            from expert_motion import render_scene as render_expert
            render_expert(file,sc,art_width,fps,assets)
        elif v["template"]==KINETIC_ID:
            if sc["kind"]=="motion_insert":
                # This is deliberately a locally rendered, silent, reviewed animation;
                # preserve the source narration and take exactly the scene frame count.
                rv.run(["ffmpeg","-v","error","-nostdin","-n","-ss",str(sc["clip_start"]),"-protocol_whitelist","file,crypto,data","-i",sc["clip"],"-map","0:"+str(sc["video_index"]),"-vf",f"fps={fps},scale={art_width}:{art_width*16//9}:flags=lanczos,setsar=1","-frames:v",str(sc["end_frame"]-sc["start_frame"]),"-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-preset","veryfast","-crf","18",str(file)])
            else:
                from kinetic_motion import render_scene as render_kinetic
                render_kinetic(file,sc,art_width,fps,assets)
        else:render_scene(file,v["template"],sc,assets,art_width,fps)
        clip=rv.probe(file)
        if abs(clip["duration"]-(sc["end_frame"]-sc["start_frame"])/fps)>.05:
            raise ValueError("Scene render duration mismatch.")
        command += ["-threads","2","-i",str(file)]
        a,b=sc["start_frame"],sc["end_frame"]
        if a>cursor:
            key=f"gap{i}"
            filters.append(f"[0:v]trim=start_frame={cursor}:end_frame={a},setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[{key}]");parts.append("["+key+"]")
        key=f"shot{i}"
        filters.append(f"[{i+1}:v]setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[{key}]")
        parts.append("["+key+"]");cursor=b
    if cursor<actual_frames:
        filters.append(f"[0:v]trim=start_frame={cursor}:end_frame={actual_frames},setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[tail]")
        parts.append("[tail]")
    filters.append("".join(parts)+f"concat=n={len(parts)}:v=1:a=0[edited]")
    vf="[edited]"
    if v["captions"]["mode"]=="add":
        cc=temp/(v["name"]+"-captions.ass")
        write_ass(cc,v["captions"],v["segments"],w,h)
        font_dir=prepare_ass_fonts(temp)
        filters.append(f"[edited]ass=filename={cc.name}:fontsdir={font_dir}[captioned]");vf="[captioned]"
    af=None
    if v["paper_sound"]=="paper":
        fx=temp/(v["name"]+"-paper.wav")
        paper_fx(fx,base_info["duration"],[s["start"] for s in v["scenes"]])
        fx_index=len(v["scenes"])+1
        command += ["-i",str(fx)]
        if meta["audio"]:
            filters += [f"[0:a]volume={v['voice_gain_db']}dB,aresample=48000,aformat=channel_layouts=stereo[voice]",
                        f"[{fx_index}:a]aresample=48000,aformat=channel_layouts=stereo[fx]",
                        "[voice][fx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[audio]"]
        else:filters += [f"[{fx_index}:a]aresample=48000[audio]"]
        af="[audio]"
    elif meta["audio"]:
        filters.append(f"[0:a]volume={v['voice_gain_db']}dB,alimiter=limit=0.95[audio]");af="[audio]"
    command += ["-filter_complex",";".join(filters),"-map",vf]
    if af:command+=["-map",af,"-c:a","aac","-b:a","192k"]
    else:command+=["-an"]
    command+=["-c:v","libx264","-preset","veryfast","-crf","18","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart","-map_metadata","-1",str(target)]
    rv.run(command,cwd=temp)
    actual=rv.probe(target)
    if (actual["width"],actual["height"])!=(w,h) or abs(actual["fps"]-fps)>.1 or abs(actual["duration"]-v["duration"])>max(.15,len(v["segments"])/fps+.06) or actual["audio"]!=(meta["audio"] or v["paper_sound"]=="paper"):
        raise ValueError(f"Final render failed validation: {actual}")
    # Decode the actual file, not just its container header.
    rv.run(["ffmpeg","-nostdin","-v","error","-xerror","-threads","2","-i",str(target),"-f","null","-"])
    return actual

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--art-width",type=int,choices=[360,540,720,1080],default=720,help="Cutout composition width; final output uses plan dimensions.")
    args=parser.parse_args(argv)
    try:
        if not all(shutil.which(x) for x in ("ffmpeg","ffprobe")):
            raise ValueError("FFmpeg and ffprobe are required.")
        source,meta,plan,assets=read_plan(args.plan.resolve())
        print(json.dumps({"source":source.name,"source_info":meta,**plan},ensure_ascii=True,indent=2))
        if args.dry_run:return 0
        try:import PIL
        except ImportError:raise ValueError("Install Pillow in an isolated environment, or use uv run --no-project --with pillow python ...")
        output=args.out.resolve()
        output.mkdir(parents=True,exist_ok=True)
        targets=[v["name"]+".mp4" for v in plan["variants"]]+["report.json"]
        if any((output/name).exists() for name in targets):raise ValueError("Choose a new output folder. No overwrite.")
        with tempfile.TemporaryDirectory(prefix=".rv-documentary-",dir=output) as temp:
            temp=Path(temp)
            report={"source":source.name,"source_info":meta,"engine":"studio-motion" if any(v["template"] in (EXPERT_ID,KINETIC_ID) for v in plan["variants"]) else "paper-motion","variants":[]}
            cache={}
            for v in plan["variants"]:
                filename=v["name"]+".mp4"
                print("Rendering "+filename,flush=True)
                actual=render_variant(source,meta,plan,v,assets,temp/filename,min(args.art_width,plan["width"]) if plan["width"] in [360,540,720,1080] else args.art_width,cache)
                report["variants"].append({**v,"file":filename,"actual":actual})
            (temp/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
            for n in targets:os.link(temp/n,output/n)
        print(f"Verified {len(plan['variants'])} finished Studio edits in {output}")
        return 0
    except (OSError,ValueError,KeyError,TypeError,ZeroDivisionError,subprocess.SubprocessError) as e:
        print(f"ReelVariants: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
