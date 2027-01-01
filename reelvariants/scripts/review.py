#!/usr/bin/env python3
"""Build a bounded, timestamped visual index from an authorized local video."""
import argparse
import json
import sys
import re
import subprocess
from pathlib import Path
from reelvariants import probe, run

def silence_candidates(source, meta):
    """Detect quiet stretches as edit suggestions; no semantic transcript or auto deletion."""
    if not meta["audio"]:
        return {"status":"no-audio","intervals":[]}
    cmd=["ffmpeg","-hide_banner","-nostdin","-v","info","-threads","2",
         "-protocol_whitelist","file,crypto,data","-i",str(source),"-vn","-af","silencedetect=noise=-35dB:d=0.4","-f","null","-"]
    try:
        result=subprocess.run(cmd,capture_output=True,encoding="utf-8",errors="replace",timeout=180)
    except (OSError,subprocess.TimeoutExpired):
        return {"status":"unavailable","intervals":[]}
    if result.returncode:
        return {"status":"unavailable","intervals":[]}
    starts=[]; intervals=[]
    for line in result.stderr.splitlines():
        for action,value in re.findall(r"silence_(start|end):\s*(-?\d+(?:\.\d+)?)",line):
            t=max(0,min(meta["duration"],float(value)))
            if action=="start": starts.append(t)
            elif starts:
                a=starts.pop(0)
                if t-a>=.35: intervals.append([round(a,3),round(t,3)])
    for a in starts:
        if meta["duration"]-a>=.35: intervals.append([round(a,3),round(meta["duration"],3)])
    return {"status":"ok","intervals":intervals,"threshold_db":-35,"minimum_seconds":.4,
            "note":"Quiet stretches are suggestions only. Inspect actual speech and scene timing before removing them."}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--count", type=int, default=24)
    p.add_argument("--scan-silence",action="store_true",help="Find quiet gaps as candidate cuts.")
    args = p.parse_args(argv)
    try:
        if not 3 <= args.count <= 120:
            raise ValueError("Sample count must be between 3 and 120.")
        source = args.source.resolve(strict=True)
        meta = probe(source)
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
        rows = []
        for i in range(args.count):
            t = meta["duration"] * (i+0.5)/args.count
            name = f"frame-{i+1:03d}.jpg"
            run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n","-ss",f"{t:.6f}",
                 "-threads","2","-protocol_whitelist","file,crypto,data","-i",str(source),"-map",f"0:{meta['video_index']}",
                 "-frames:v","1","-vf","scale=480:-2","-q:v","4",str(out/name)])
            if not (out/name).is_file():
                raise ValueError(f"No frame decoded near {t:.2f}s.")
            rows.append({"sample_seconds": round(t,3), "file":name})
        (out/"review.json").write_text(json.dumps({"source":source.name,"duration":meta["duration"],
            "sampling":"equally spaced approximate seeks, not exhaustive; confirm candidate ranges with the source",
            "frames":rows, **({"silence":silence_candidates(source,meta)} if args.scan_silence else {})}, indent=2),encoding="utf-8")
        print(f"Created {len(rows)} timestamped sample frames.")
        return 0
    except (OSError,ValueError,KeyError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr)
        return 2
if __name__ == "__main__":
    raise SystemExit(main())
