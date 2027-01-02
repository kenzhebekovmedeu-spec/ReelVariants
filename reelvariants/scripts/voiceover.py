#!/usr/bin/env python3
"""Make a complete visual reel from one local voiceover and a semantic, timed scene plan."""
import argparse,json,math,os,subprocess,sys,tempfile
from pathlib import Path
from audio_source import probe_audio,waveform
from documentary_templates import load_assets
from speech_moments import normalize_words
from reelvariants import probe,SAFE_NAME,RESERVED
from voice_templates import ID,validate
from audio_accents import reveal_cues,write_accents

def prepare(source,out,model,language,threads):
    from transcribe import transcribe
    source=source.resolve(strict=True);meta=probe_audio(source)
    if meta["duration"]>180:raise ValueError("Split a voiceover over 180 seconds into intentional short edits.")
    if out.exists() and any(out.iterdir()):raise ValueError("Choose an empty analysis folder.")
    out.mkdir(parents=True,exist_ok=True)
    transcript=transcribe(source,model,language,threads)
    (out/"words.json").write_text(json.dumps(transcript,ensure_ascii=False,indent=2),encoding="utf8")
    beats=[];row=[]
    for w in transcript["words"]:
        if row and (w["start"]-row[-1]["end"]>.65 or w["end"]-row[0]["start"]>4.5):
            beats.append(row);row=[]
        row.append(w)
        if w["text"].endswith((".","?","!",":",";")):beats.append(row);row=[]
    if row:beats.append(row)
    result={"source":str(source),"duration":meta["duration"],"language":transcript["language"],"review_required":True,"words":"words.json","speech_beats":[{"start":r[0]["start"],"end":r[-1]["end"],"text":" ".join(x["text"] for x in r)} for r in beats]}
    (out/"analysis.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result

def read_plan(path):
    p=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(p,dict) or p.get("transcript_reviewed") is not True:raise ValueError("Review the actual word timestamps and spoken text before rendering.")
    source=(path.parent/p["source"]).resolve(strict=True);meta=probe_audio(source)
    duration=meta["duration"]
    if duration>180:raise ValueError("Voiceover must be <=180 seconds for this workflow.")
    word_path=p["words"]
    if not isinstance(word_path,str) or "://" in word_path:raise ValueError("Use the local reviewed words.json.")
    data=json.loads((path.parent/word_path).read_text(encoding="utf-8-sig"))
    if not isinstance(data,dict):raise ValueError("Words file must be an object.")
    if "source_duration" in data and abs(float(data["source_duration"])-duration)>.15:raise ValueError("Word timing does not match the voiceover duration.")
    words=normalize_words(data["words"],duration)
    width,height,fps=(p.get("width",1080),p.get("height",1920),p.get("fps",24))
    if width not in (360,540,720,1080) or height!=width*16//9 or fps not in (24,25,30):
        raise ValueError("Choose native vertical 360/540/720/1080 width and 24/25/30 fps.")
    assets=load_assets(p.get("custom_assets",{}),path.parent)
    raw=p.get("variants")
    if not isinstance(raw,list) or not 1<=len(raw)<=6:raise ValueError("Provide one or more authored visual variants.")
    result=[];names=set();fingerprints=set()
    for v in raw:
        if v.get("template",ID)!=ID:raise ValueError("Lucid is the ready voice-only template.")
        name=v["name"]
        if not isinstance(name,str) or not SAFE_NAME.fullmatch(name) or name.upper() in RESERVED or name.casefold() in names:raise ValueError("Unsafe or duplicate name.")
        scenes=validate(v["scenes"],duration,fps,assets,path.parent)
        for sc in scenes:
            if sc["kind"]!="motion_insert":continue
            clip=probe(Path(sc["clip"]))
            if clip["audio"] or clip["subtitle_tracks"] or clip["display_width"]*16!=clip["display_height"]*9:
                raise ValueError("Motion insert must be already portrait-rendered, silent and subtitle-free.")
            if sc["clip_start"]+sc["end"]-sc["start"]>clip["duration"]+.001:raise ValueError("Motion insert not long enough.")
            sc["video_index"]=clip["video_index"]
        key=json.dumps(scenes,sort_keys=True)
        if key in fingerprints:raise ValueError("Voice-only variants must have genuinely different visual staging.")
        fingerprints.add(key);names.add(name.casefold())
        mode=v.get("sound_design","checklist")
        cues=reveal_cues(scenes,fps,duration,mode)
        result.append({"template":ID,"name":name,"scenes":scenes,"sound_design":mode,"sound_cues":cues})
    return source,meta,words,assets,{"width":width,"height":height,"fps":fps,"variants":result,"language":data.get("language")}

def render(source,meta,words,assets,settings,variant,target,art_width):
    from voice_motion import Lucid,CaptionTrack
    from PIL import Image
    width,height,fps=(settings[k] for k in ("width","height","fps"))
    duration=meta["duration"];n=math.ceil(duration*fps-1e-8)
    aw=min(width,art_width);ah=aw*16//9;track=CaptionTrack(words)
    wave=waveform(source,duration)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24","-s",f"{aw}x{ah}","-r",str(fps),"-i","-",
         "-protocol_whitelist","file,crypto,data","-i",str(source),"-map","0:v:0","-map","1:a:0","-vf",f"scale={width}:{height}:flags=lanczos,setsar=1","-frames:v",str(n),"-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-map_metadata","-1","-movflags","+faststart",str(target)]
    accents=None
    if variant.get("sound_cues"):
        fx=target.with_name(target.stem+"-sfx.wav")
        accents=write_accents(fx,duration,variant["sound_cues"])
        idx=cmd.index("-map")
        cmd[idx:idx]=["-i",str(fx),"-filter_complex",
                      "[1:a:0]volume=0.94[voice];[voice][2:a:0]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.97:level=false:latency=1[mix]"]
        cmd[cmd.index("1:a:0")]="[mix]"
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i,sc in enumerate(variant["scenes"]):
            count=sc["end_frame"]-sc["start_frame"];D=count/fps
            painter=Lucid(sc,aw,assets,track,variant["scenes"],wave,duration)
            print(f'  {i+1}/{len(variant["scenes"])} {sc["kind"]}',flush=True)
            if sc["kind"]=="motion_insert":
                decoder=subprocess.Popen(["ffmpeg","-v","error","-nostdin","-ss",str(sc["clip_start"]),"-protocol_whitelist","file,crypto,data","-i",sc["clip"],"-map","0:"+str(sc["video_index"]),"-an","-vf",f"fps={fps},scale={aw}:{ah}:flags=lanczos,setsar=1","-frames:v",str(count),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
                try:
                    for j in range(count):
                        raw=decoder.stdout.read(aw*ah*3)
                        if len(raw)!=aw*ah*3:raise ValueError("Motion insert decoded too few frames.")
                        frame=Image.frombytes("RGB",(aw,ah),raw)
                        painter.captions(frame,(sc["start_frame"]+j)/fps)
                        proc.stdin.write(frame.tobytes())
                    decoder.stdout.close()
                    if decoder.wait()!=0:raise ValueError("Motion insert decoding failed.")
                finally:
                    if decoder.poll() is None:decoder.kill();decoder.wait()
            else:
                for j in range(count):
                    t=j/fps;proc.stdin.write(painter.frame(t,(sc["start_frame"]+j)/fps,D).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:raise ValueError("Voice montage encoding failed.")
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    actual=probe(target)
    if (actual["width"],actual["height"])!=(width,height) or not actual["audio"] or abs(actual["duration"]-duration)>max(.12,2/fps) or abs(actual["fps"]-fps)>.1:raise ValueError("Voice montage verification failed.")
    subprocess.run(["ffmpeg","-v","error","-nostdin","-xerror","-threads","2","-i",str(target),"-f","null","-"],check=True)
    if accents is not None:actual["sound_effects"]=accents
    return actual

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("prepare");a.add_argument("source",type=Path);a.add_argument("--out",type=Path,required=True)
    a.add_argument("--model",choices=["tiny","base","small"],default="base")
    a.add_argument("--language",default="auto");a.add_argument("--threads",type=int,default=2)
    b=sub.add_parser("render");b.add_argument("plan",type=Path);b.add_argument("--out",type=Path,required=True)
    b.add_argument("--art-width",type=int,choices=[360,540,720,1080],default=720);b.add_argument("--dry-run",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.command=="prepare":
            result=prepare(a.source,a.out.resolve(),a.model,a.language,a.threads)
            print(json.dumps(result,ensure_ascii=True,indent=2));return 0
        source,meta,words,assets,settings=read_plan(a.plan.resolve())
        print(json.dumps({"duration":meta["duration"],"source":source.name,**settings},ensure_ascii=True,indent=2))
        if a.dry_run:return 0
        out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
        names=[v["name"]+".mp4" for v in settings["variants"]]+["report.json"]
        names.extend(v["name"]+"-sfx.wav" for v in settings["variants"] if v["sound_cues"])
        if any((out/x).exists() for x in names):raise ValueError("Use a fresh output folder, no overwrite.")
        with tempfile.TemporaryDirectory(prefix=".rv-voice-",dir=out) as tmp:
            d=Path(tmp);result={"source":source.name,"engine":"lucid-voice","source_duration":meta["duration"],"language":settings["language"],"variants":[]}
            for v in settings["variants"]:
                name=v["name"]+".mp4"
                actual=render(source,meta,words,assets,settings,v,d/name,a.art_width)
                result["variants"].append({**v,"file":name,"actual":actual})
            (d/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
            for x in names:os.link(d/x,out/x)
        print(f"Verified {len(settings['variants'])} full voiceover reels in {out}");return 0
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:
        print("ReelVariants:",exc,file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
