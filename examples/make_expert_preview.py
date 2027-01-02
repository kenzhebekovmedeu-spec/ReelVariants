"""Render the exact silent Expert Motion gallery preview using the shipped engine."""
from pathlib import Path
import argparse
import subprocess
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from expert_templates import ID, validate
from expert_motion import render_scene
from reelvariants import probe


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    preview=out/(ID+".mp4"); poster=out/(ID+".jpg")
    if preview.exists() or poster.exists():raise ValueError("Choose a new preview output directory.")
    raw=[
        {"kind":"interface","start":0,"end":3,"headline":"Find the moments","eyebrow":"EDIT WORKFLOW  /  01","query":"Great short clips","items":["Opening hook","Clear explanation","Strong payoff"]},
        {"kind":"workflow","start":3,"end":5.8,"headline":"One recording. Three edits.","eyebrow":"EDIT WORKFLOW  /  02","items":["Review the full story","Select strong moments","Render the three edits"]},
        {"kind":"comparison","start":5.8,"end":8.2,"headline":"Keep what matters","eyebrow":"EDIT WORKFLOW  /  03","items":["Raw recording","A focused short story"]},
        {"kind":"metric","start":8.2,"end":10.7,"headline":"Distinct edits","eyebrow":"ILLUSTRATIVE EXAMPLE","value":3,"unit":"clips"},
        {"kind":"funnel","start":10.7,"end":13.3,"headline":"From idea to export","eyebrow":"EDIT WORKFLOW  /  05","items":["Source footage","Strong moments","Final cuts"]}
        ,{"kind":"device","start":13.3,"end":16.5,"headline":"Ready to share","eyebrow":"EDIT WORKFLOW  /  06","items":["Clip library","Export","Saved"]}
    ]
    fps=24;total=16.5
    scenes=validate(raw,total,fps)
    with tempfile.TemporaryDirectory(prefix="rv-expert-preview-") as tmp:
        tmp=Path(tmp);files=[]
        for i,scene in enumerate(scenes):
            dest=tmp/f"scene-{i}.mp4";print(scene["kind"],flush=True)
            render_scene(dest,scene,540,fps);files.append(dest)
        manifest=tmp/"concat.txt";manifest.write_text("".join(f"file '{f.name}'\n" for f in files),encoding="utf8")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","concat","-safe","1","-i",manifest.name,"-an","-c","copy","-movflags","+faststart",str(preview)],cwd=tmp,check=True)
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-ss","1.9","-i",str(preview),"-frames:v","1","-q:v","2",str(poster)],check=True)
    meta=probe(preview)
    if (meta["width"],meta["height"])!=(540,960) or abs(meta["duration"]-total)>.1 or meta["audio"]:
        raise ValueError(f"Unexpected expert preview: {meta}")
    subprocess.run(["ffmpeg","-v","error","-xerror","-nostdin","-threads","2","-i",str(preview),"-f","null","-"],check=True)


if __name__=="__main__":main()
