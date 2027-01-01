"""Create the exact preview MP4s from the same scene engine. No external or private media."""
import argparse
from pathlib import Path
import sys
import tempfile
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reelvariants"/"scripts"))
from documentary_templates import TEMPLATES, load_assets, validate_scenes
from paper_motion import render_scene
from reelvariants import probe
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if any((out/(slug+ext)).exists() for slug in TEMPLATES for ext in (".mp4",".jpg")):
        raise SystemExit("Choose a new preview output directory.")
    assets=load_assets({},Path.cwd())
    raw=[
        {"kind":"route","start":0,"end":3.2,"objects":["plane","cloud","steppe"],"headline":"Across the steppe","eyebrow":"THE JOURNEY / 01","layout":"full-bleed","transition":"cut","motion":{"plane":{"enter":0,"entrance":"left","move":"pan-right","ease":.52}}},
        {"kind":"artifact","start":3.2,"end":5.8,"objects":["compass"],"headline":"An unusual reading","eyebrow":"THE DISCOVERY / 02","transition":"paper","motion":{"compass":{"enter":0,"entrance":"zoom","move":"push","emphasis":1.4}}},
        {"kind":"evidence","start":5.8,"end":8.6,"objects":["geologist","ore","notebook"],"headline":"Beneath the surface","eyebrow":"THE EVIDENCE / 03","transition":"paper","motion":{"geologist":{"entrance":"left","move":"float"},"ore":{"enter":.45,"entrance":"right","move":"push"},"notebook":{"enter":.85,"entrance":"rise","move":"still"}}},
        {"kind":"timeline","start":8.6,"end":11.0,"objects":["steppe","town","mine"],"headline":"A new chapter","eyebrow":"ILLUSTRATIVE STORY / 04","layout":"full-bleed","transition":"paper","motion":{"town":{"entrance":"rise","move":"push"},"mine":{"enter":.7,"entrance":"right","move":"pan-left"}}},
    ]
    fps=24;scenes=validate_scenes(raw,11,assets,fps)
    with tempfile.TemporaryDirectory(prefix="rv-previews-") as tmp:
        tmp=Path(tmp)
        for slug in TEMPLATES:
            clips=[]
            for i,sc in enumerate(scenes):
                f=tmp/f"{slug}-{i}.mp4"
                print(f"{slug}: {sc['kind']}",flush=True);render_scene(f,slug,sc,assets,540,fps);clips.append(f)
            concat=tmp/(slug+".txt")
            # No user-supplied paths in this generated manifest.
            concat.write_text("".join(f"file '{x.name}'\n" for x in clips),encoding="utf8")
            preview=out/(slug+".mp4")
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n","-f","concat","-safe","1","-i",concat.name,"-an","-c","copy","-movflags","+faststart",str(preview)],cwd=tmp,check=True)
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-ss","1.35","-i",str(preview),"-frames:v","1","-q:v","2",str(out/(slug+".jpg"))],check=True)
            info=probe(preview)
            if (info["width"],info["height"])!=(540,960) or abs(info["duration"]-11)>.10 or info["audio"]:
                raise ValueError(f"Unexpected preview: {info}")
    return 0
if __name__=="__main__":raise SystemExit(main())
