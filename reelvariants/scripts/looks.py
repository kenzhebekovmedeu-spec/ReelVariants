"""Inspect actual bundled typography and source-footage SDR color grades before editing."""
from pathlib import Path
import argparse
import subprocess
import json
import tempfile
from PIL import Image,ImageDraw,ImageOps
from typography import get_font
from color_grade import PROFILES,validate,filter_chain

def typography_sheet(out):
    im=Image.new("RGB",(1280,950),"#111923");d=ImageDraw.Draw(im)
    d.text((42,32),"REELVARIANTS / TYPOGRAPHY",font=get_font("mono",24),fill="#a6d4f8")
    d.text((42,75),"Многоязычные шрифты",font=get_font("bold",52),fill="white")
    cases=[("Golos Text","bold","ЧИСТАЯ ГРАФИКА","Әр сөз маңызды", "#b7e6ff"),
           ("Roboto Condensed","condensed","СИЛЬНЫЙ ХУК","Қысқа да нұсқа", "#dcff62"),
           ("Noto Serif","serif","История в деталях","Өткеннің ізі", "#e7cbae"),
           ("Noto Sans","neutral-bold","Ясное объяснение","Түсінікті мазмұн", "#a8d4ff"),
           ("Noto Sans Mono","mono","01 / ANALYSIS","Ғ Қ Ң Ө Ұ Ү Һ І", "#b7e6ff")]
    for i,(name,role,ru,kk,col) in enumerate(cases):
        y=165+i*150
        d.line((42,y,1236,y),fill="#405366",width=2)
        d.text((42,y+23),name,font=get_font("semibold",30),fill="#c8d1dc")
        d.text((42,y+71),role,font=get_font("mono",20),fill="#8497aa")
        d.text((350,y+18),ru,font=get_font(role,46),fill=col)
        d.text((352,y+84),kk,font=get_font(role,31),fill="#e2ebf5")
    im.save(out,quality=93,subsampling=0)

def grade_sheet(source,time,out):
    if not source.is_file():raise ValueError("Use a local authorized image or video.")
    if time<0:raise ValueError("Choose a nonnegative source time.")
    im=Image.new("RGB",(1280,1000),"#111923");d=ImageDraw.Draw(im)
    d.text((35,28),"REELVARIANTS / COLOR LOOKS",font=get_font("mono",24),fill="#add4f3")
    d.text((36,67),"Один исходник, разные стили",font=get_font("bold",49),fill="white")
    with tempfile.TemporaryDirectory(prefix="rv-look-") as tmp:
        for i,(id,spec) in enumerate(PROFILES.items()):
            f=Path(tmp)/f"{id}.jpg";g=filter_chain(validate({"profile":id,"strength":.9}))
            vf=(g+"," if g else "")+"scale=300:360:force_original_aspect_ratio=decrease"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-protocol_whitelist","file,crypto,data","-ss",str(time),"-i",str(source),"-map","0:v:0","-an","-frames:v","1","-vf",vf,"-q:v","2",str(f)],check=True)
            with Image.open(f) as pic:
                a=ImageOps.contain(pic,(300,360));x=20+(i%4)*315;y=150+(i//4)*415
                im.paste(a,(x+(300-a.width)//2,y))
            name=spec["ru"];size=23
            while size>15 and d.textlength(name,font=get_font("semibold",size))>299:size-=1
            d.text((x+6,y+367),name,font=get_font("semibold",size),fill="#e4edf5")
            d.text((x+6,y+394),id,font=get_font("mono",16),fill="#9dc4e8")
    im.save(out,quality=92,subsampling=0)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--sample",type=Path,help="Optional local footage or still for grade comparison")
    p.add_argument("--time",type=float,default=0)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    font_path=a.out/"Typography.jpg";look_path=a.out/"Color-Looks.jpg"
    if font_path.exists() or (a.sample and look_path.exists()):raise ValueError("Choose a new output folder.")
    typography_sheet(font_path)
    if a.sample:grade_sheet(a.sample.resolve(strict=True),a.time,look_path)
    (a.out/"profiles.json").write_text(json.dumps(PROFILES,ensure_ascii=False,indent=2),encoding="utf8")
    print(a.out)
if __name__=="__main__":main()
