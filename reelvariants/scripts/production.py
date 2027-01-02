#!/usr/bin/env python3
"""Local B-roll audition, controlled cover tests and portable editable plan bundles."""
import argparse,hashlib,io,json,math,shutil,subprocess,sys,tempfile
from contextlib import contextmanager
import os
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
from reelvariants import VIDEO_SUFFIXES,probe,number
from audio_source import AUDIO_SUFFIXES
from typography import get_font

IMAGE_SUFFIXES={".png",".jpg",".jpeg",".webp"}
MEDIA=IMAGE_SUFFIXES|VIDEO_SUFFIXES
PALETTES={"navy":"#172c5a","brick":"#9c2937","teal":"#125d50"}

def local(value,base=Path.cwd(),suffixes=MEDIA):
    value=str(value)
    if "://" in value or value.startswith(("//","\\\\")):raise ValueError("Only authorized local files, no network paths.")
    path=(base/value).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in suffixes:raise ValueError("Unsupported local file type.")
    return path

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

@contextmanager
def fresh(out):
    out=Path(out).absolute()
    if out.exists():raise ValueError("Choose a new output directory; nothing is overwritten.")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rv-production-",dir=out.parent) as tmp:
        staged=Path(tmp)/"output";staged.mkdir()
        yield staged
        # Exclusive mkdir prevents overwriting a folder created during rendering.
        out.mkdir()
        try:
            for p in staged.iterdir():
                # Move directories into the fresh bucket; exclusive copy for files.
                if p.is_dir():
                    if (out/p.name).exists():raise FileExistsError(out/p.name)
                    p.rename(out/p.name)
                else:os.link(p,out/p.name)
        except OSError:
            # Preserve already transferred outputs; never delete a user's folder.
            raise

def still(path,time,meta=None):
    if path.suffix.lower() in IMAGE_SUFFIXES:
        if time!=0:raise ValueError("An image has no time offset.")
        with Image.open(path) as raw:
            if raw.width*raw.height>30_000_000:raise ValueError("Image exceeds 30 megapixels.")
            return ImageOps.exif_transpose(raw).convert("RGB")
    meta=meta or probe(path)
    if not math.isfinite(time) or not 0<=time<meta["duration"]:raise ValueError("Frame time outside source duration.")
    cmd=["ffmpeg","-v","error","-nostdin","-ss",str(time),"-protocol_whitelist","file,crypto,data","-i",str(path),
         "-map","0:"+str(meta["video_index"]),"-an","-frames:v","1","-threads","1",
         "-vf","scale=1920:1920:force_original_aspect_ratio=decrease:force_divisible_by=2","-f","image2pipe","-vcodec","png","-"]
    raw=subprocess.check_output(cmd)
    if not raw:raise ValueError("Could not decode requested frame.")
    with Image.open(io.BytesIO(raw)) as im:return im.convert("RGB")

def asset_review(paths,out,width=540,height=960,slot=2):
    if not (1<=len(paths)<=20 and type(width) is int and type(height) is int and 2<=width<=2160 and 2<=height<=3840):raise ValueError("Choose 1–20 local candidates and valid target dimensions.")
    slot=number(slot,"slot")
    if not 0<slot<=180:raise ValueError("Invalid shot duration.")
    rows=[];seen={};samples=[]
    with fresh(out) as d:
        for i,p in enumerate(paths):
            path=local(p);ident=f"candidate-{i+1:02}"
            sha=digest(path);duplicate=seen.get(sha);seen.setdefault(sha,ident)
            if path.suffix.lower() in IMAGE_SUFFIXES:
                im=still(path,0);w,h=im.size;duration=None;frames=[im];times=[0]
            else:
                m=probe(path);w,h=m["display_width"],m["display_height"];duration=m["duration"]
                times=[duration*x for x in (.15,.5,.85)]
                frames=[still(path,t,m) for t in times]
            scale=max(width/w,height/h);crop=min((width/height)/(w/h),(w/h)/(width/height))
            flags=[]
            if crop<.65:flags.append("heavy_crop_inspect_subject")
            if scale>1.001:flags.append("upscale_needed")
            if duration is not None and duration+1e-3<slot:flags.append("shorter_than_slot")
            if duplicate:flags.append("identical_file")
            row={"id":ident,"file":path.name,"display_dimensions":[w,h],"duration":duration,"sample_times":times,
                 "crop_retained":round(crop,5),"cover_scale":round(scale,4),"duplicate_of":duplicate,"flags":flags}
            rows.append(row);samples.append((row,frames))
        cw,ch=184,160;sheet=Image.new("RGB",(3*cw+24,len(rows)*(ch+48)+20),"#10192a");draw=ImageDraw.Draw(sheet)
        for i,(row,frames) in enumerate(samples):
            y=10+i*(ch+48)
            label=row["id"]+"  ·  "+str(row["display_dimensions"][0])+"×"+str(row["display_dimensions"][1])
            draw.text((12,y),label,font=get_font("semibold",16),fill="#f5f8ff")
            for j,im in enumerate(frames):
                box=ImageOps.contain(im,(cw-10,ch));sheet.paste(box,(12+j*cw+(cw-10-box.width)//2,y+25+(ch-box.height)//2))
            draw.text((12,y+ch+27),(" / ".join(row["flags"]) or "Review meaning and crop in sampled frames")[:75],font=get_font("sans",12),fill="#b6c9de")
        sheet.save(d/"contact-sheet.jpg",quality=92)
        result={"target":[width,height],"slot_seconds":slot,"candidates":rows,"contact_sheet":"contact-sheet.jpg",
                "requires_visual_review":True,"limitations":"Technical fit only. Inspect subject, meaning, continuity, actual motion, quality and permission; samples are not a semantic ranking."}
        write_json(d/"asset-review.json",result)
    return result

def contrast(hexcolor):
    v=[int(hexcolor[i:i+2],16)/255 for i in (1,3,5)]
    lum=sum(w*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c,w in zip(v,(.2126,.7152,.0722)))
    return round(1.05/(lum+.05),3)

def cover_layout(title,width,height):
    if not isinstance(title,str) or not 1<=len(title.strip())<=100:raise ValueError("A concise cover headline is required.")
    band=(0,round(height*.50),width,round(height*.75))
    draw=ImageDraw.Draw(Image.new("RGB",(1,1)));available=round(width*.86)
    for size in range(round(width*.105),round(width*.047),-1):
        f=get_font("bold",size);lines=[];line=""
        for word in title.split():
            trial=(line+" "+word).strip()
            if line and draw.textlength(trial,font=f)>available:lines.append(line);line=word
            else:line=trial
        if line:lines.append(line)
        if len(lines)<=3 and all(draw.textlength(x,font=f)<=available for x in lines) and len(lines)*size*1.14<(band[3]-band[1])*.88:return band,f,lines,size
    raise ValueError("Shorten the cover headline for mobile readability.")

def make_covers(source,time,title,out,width=540):
    if width not in (360,540,720,1080):raise ValueError("Use a standard portrait cover width.")
    p=local(source);time=number(time,"time");height=width*16//9
    frame=ImageOps.fit(still(p,time),(width,height),Image.Resampling.LANCZOS)
    band,font,lines,size=cover_layout(title,width,height)
    with fresh(out) as d:
        variants=[]
        for name,color in PALETTES.items():
            im=frame.copy();draw=ImageDraw.Draw(im);draw.rectangle((0,band[1],width-1,band[3]-1),fill=color)
            y=(band[1]+band[3]-len(lines)*size*1.14)/2
            for row in lines:
                b=draw.textbbox((0,0),row,font=font);x=(width-draw.textlength(row,font=font))/2
                draw.text((round(x),round(y-b[1])),row,font=font,fill="#ffffff");y+=size*1.14
            namefile=f"cover-{name}.png";im.save(d/namefile)
            variants.append({"file":namefile,"band_color":color,"text_contrast":contrast(color)})
        sheet=Image.new("RGB",(3*270,480))
        for i,v in enumerate(variants):
            with Image.open(d/v["file"]) as im:sheet.paste(im.resize((270,480),Image.Resampling.LANCZOS),(i*270,0))
        sheet.save(d/"contact-sheet.jpg",quality=93)
        result={"source":p.name,"time":time,"title":title,"dimensions":[width,height],"changed_region":band,
                "variants":variants,"constant":["source frame","crop","title","font","size","placement"],"variable":"band_color",
                "note":"No predicted winner. Test eligible covers using actual audience results; preview crop and subject before publishing."}
        write_json(d/"cover-report.json",result)
    return result

def handoff(plan,out):
    p=local(plan,suffixes={".json"});raw=json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(raw,dict) or not isinstance(raw.get("variants"),list):raise ValueError("Expected a ReelVariants plan.")
    base=p.parent;src=local(raw["source"],base,VIDEO_SUFFIXES|AUDIO_SUFFIXES)
    is_voice=src.suffix.lower() in AUDIO_SUFFIXES
    is_studio=not is_voice and any(v.get("scenes") for v in raw["variants"])
    # Validate the whole plan before collecting only media referenced by its schema.
    refs=[]
    def ref(container,key,suffixes):
        f=local(container[key],base,suffixes);refs.append((container,key,f))
    ref(raw,"source",VIDEO_SUFFIXES|AUDIO_SUFFIXES)
    if is_voice:
        from voiceover import read_plan
        ref(raw,"words",{".json"})
        for k in raw.get("custom_assets",{}):ref(raw["custom_assets"],k,IMAGE_SUFFIXES)
        for v in raw["variants"]:
            for scene in v.get("scenes",[]):
                if scene.get("kind")=="motion_insert":ref(scene,"clip",VIDEO_SUFFIXES)
        _,meta,words,_,settings=read_plan(p)
        engine="voiceover";timeline={"duration":meta["duration"],"words":words,"variants":settings["variants"]}
    elif is_studio:
        from documentary import read_plan
        for k in raw.get("custom_assets",{}):ref(raw["custom_assets"],k,IMAGE_SUFFIXES)
        for v in raw["variants"]:
            for scene in v.get("scenes",[]):
                if scene.get("kind")=="motion_insert":ref(scene,"clip",VIDEO_SUFFIXES)
        _,meta,settings,_=read_plan(p);engine="documentary";timeline={"variants":settings["variants"]}
    else:
        from reelvariants import load_plan
        _,meta,settings=load_plan(p);engine="reelvariants";timeline={"variants":settings["variants"]}
    with fresh(out) as d:
        (d/"media").mkdir();copied={};manifest=[]
        for owner,key,f in refs:
            sha=digest(f);dedup=(sha,f.suffix.lower())
            if dedup not in copied:
                rel="media/"+sha[:24]+f.suffix.lower();shutil.copyfile(f,d/rel)
                copied[dedup]=rel;manifest.append({"path":rel,"sha256":sha,"bytes":f.stat().st_size})
            owner[key]=copied[dedup]
        # Validated motion insert paths are absolute: rewrite them to the bundled media.
        rel_by_path={str(f):copied[(digest(f),f.suffix.lower())] for _,_,f in refs}
        for v in timeline["variants"]:
            for s in v.get("scenes",[]):
                if "clip" in s:s["clip"]=rel_by_path[s["clip"]]
        timeline.update({"engine":engine,"source":raw["source"],"width":settings["width"],"height":settings["height"],"fps":settings["fps"],
                         "note":"Structured editable scene/cut/word plan for ReelVariants. No claim of lossless editable NLE effects."})
        write_json(d/"plan.json",raw);write_json(d/"timeline.json",timeline)
        if is_voice or is_studio:read_plan(d/"plan.json")
        else:load_plan(d/"plan.json")
        result={"portable":True,"engine":engine,"files":manifest,"plan":"plan.json","timeline":"timeline.json",
                "note":"Rerender with the installed ReelVariants engine and bundled media. For NLE interchange use a verified local exporter; procedural effects are not automatically translated into native layers."}
        write_json(d/"manifest.json",result)
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("assets");a.add_argument("paths",type=Path,nargs="+");a.add_argument("--out",type=Path,required=True)
    a.add_argument("--width",type=int,default=540);a.add_argument("--height",type=int,default=960);a.add_argument("--slot",type=float,default=2)
    c=sub.add_parser("covers");c.add_argument("source",type=Path);c.add_argument("--time",type=float,default=0);c.add_argument("--title",required=True);c.add_argument("--out",type=Path,required=True);c.add_argument("--width",type=int,default=540)
    h=sub.add_parser("handoff");h.add_argument("plan",type=Path);h.add_argument("--out",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        if args.command=="assets":result=asset_review(args.paths,args.out,args.width,args.height,args.slot)
        elif args.command=="covers":result=make_covers(args.source,args.time,args.title,args.out,args.width)
        else:result=handoff(args.plan,args.out)
        print(json.dumps(result,ensure_ascii=True,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:
        print("ReelVariants:",exc,file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
