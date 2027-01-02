"""Render the actual silent Kinetic Pulse gallery demonstration."""
from pathlib import Path
import argparse
import subprocess
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from kinetic_templates import ID,validate
from kinetic_motion import render_scene
from reelvariants import probe

DEMO=[
 {"kind":"type","start":0,"end":3,"headline":"A stronger edit starts here","items":["ONE IDEA","NO FILLER","REAL PAYOFF"],"reveal_at":[.15,.65,1.4],"detail":"Make every second count."},
 {"kind":"orbit","start":3,"end":6.5,"headline":"Find the signal","symbol":"target","items":["Speech","Emotion","Meaning"],"reveal_at":[.35,1,1.65],"detail":"Find a moment that stands on its own."},
 {"kind":"cascade","start":6.5,"end":10.5,"headline":"Build the story","items":["Hook","Context","Payoff"],"reveal_at":[.1,.85,1.75],"detail":"A clear beginning, middle and end.","palette":"ice"},
 {"kind":"contrast","start":10.5,"end":14,"headline":"Cut the visual noise","items":["Long pauses","Focused story"],"reveal_at":[.12,.92],"detail":"Preserve the actual meaning.","palette":"ice"},
 {"kind":"shards","start":14,"end":17,"headline":"MAKE IT LAND.","items":["One clear idea","A stronger ending"],"reveal_at":[.8,1.4],"palette":"ember"},
]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    dest=out/(ID+".mp4");poster=out/(ID+".jpg")
    if dest.exists() or poster.exists():raise ValueError("Choose a new preview output directory.")
    fps,total=24,17
    scenes=validate(DEMO,total,fps,{},out)
    with tempfile.TemporaryDirectory(prefix="rv-kinetic-preview-") as tmp:
        tmp=Path(tmp);files=[]
        for i,s in enumerate(scenes):
            f=tmp/f"scene-{i}.mp4";print("Render",s["kind"],flush=True)
            render_scene(f,s,540,fps,{});files.append(f)
        manifest=tmp/"concat.txt"
        manifest.write_text("".join(f"file '{f.name}'\n" for f in files),encoding="utf8")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","concat","-safe","1","-i",manifest.name,"-an","-c","copy","-movflags","+faststart",str(dest)],cwd=tmp,check=True)
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-ss","5.6","-i",str(dest),"-frames:v","1","-q:v","2",str(poster)],check=True)
    m=probe(dest)
    if m["width"]!=540 or m["height"]!=960 or abs(m["duration"]-total)>.08 or m["audio"]:raise ValueError("Kinetic preview verification failed.")
    subprocess.run(["ffmpeg","-v","error","-xerror","-nostdin","-threads","2","-i",str(dest),"-f","null","-"],check=True)
    print("Verified silent Kinetic Pulse preview.")

if __name__=="__main__":main()
