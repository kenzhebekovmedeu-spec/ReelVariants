#!/usr/bin/env python3
"""Build a bounded, timestamped visual index from an authorized local video."""
import argparse
import json
import sys
from pathlib import Path
from reelvariants import probe, run

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--count", type=int, default=24)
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
            "frames":rows}, indent=2),encoding="utf-8")
        print(f"Created {len(rows)} timestamped sample frames.")
        return 0
    except (OSError,ValueError,KeyError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr)
        return 2
if __name__ == "__main__":
    raise SystemExit(main())
