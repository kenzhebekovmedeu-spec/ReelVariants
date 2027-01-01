#!/usr/bin/env python3
"""Rank reviewed highlights and write an edit plan, without inventing trend data."""
import argparse
import json
import sys
from pathlib import Path

from reelvariants import number, probe
from youtube_sources import DEFAULT_REGISTRY, resolve

TEMPLATES = {"cold-open", "story", "reaction", "explanation", "result-first"}

def make_plan(data, source_path, duration, count=3, min_duration=12, max_duration=60):
    if not 1 <= count <= 12 or not 0.2 <= min_duration <= max_duration <= 180:
        raise ValueError("Invalid count or duration range.")
    rows = data["candidates"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("Provide 1–1000 reviewed candidates.")
    ranked = []
    for i, row in enumerate(rows):
        a, b = number(row["start"], "start"), number(row["end"], "end")
        if a < 0 or b > duration + 0.001 or b <= a:
            raise ValueError(f"Candidate {i+1}: invalid timestamps.")
        if not min_duration <= b-a <= max_duration:
            continue
        template = row["template"]
        if template not in TEMPLATES:
            raise ValueError(f"Candidate {i+1}: unknown template.")
        evidence, hypothesis = row["evidence"], row["hypothesis"]
        if not all(isinstance(x, str) and x.strip() for x in (evidence, hypothesis)):
            raise ValueError("Each candidate needs observed evidence and a creative hypothesis.")
        scores = [number(row[k], k) for k in ("hook", "context", "payoff")]
        if any(not 0 <= n <= 5 for n in scores):
            raise ValueError("Editorial ratings must be between 0 and 5.")
        replay = row.get("replay")
        if replay is not None:
            replay = number(replay, "replay")
            if not 0 <= replay <= 5 or not isinstance(row.get("replay_evidence"), str) or not row["replay_evidence"].strip():
                raise ValueError("A replay rating requires observed source evidence and a value from 0 to 5.")
        # Ranking is a transparent editorial heuristic, not prediction of views.
        base = scores[0]*0.4 + scores[1]*0.3 + scores[2]*0.3
        replay_value = replay if replay is not None else 2.5
        score = base*0.9 + replay_value*0.1
        ranked.append((score, a, b, i, row))
    chosen = []
    for score, a, b, i, row in sorted(ranked, key=lambda x: (-x[0], x[1], x[3])):
        overlap = any(max(0, min(b, e)-max(a, s)) > 0.2*min(b-a, e-s) for _,s,e,_,_ in chosen)
        if overlap:
            continue
        chosen.append((score,a,b,i,row))
        if len(chosen) == count:
            break
    if not chosen:
        raise ValueError("No candidates meet the requested duration.")
    return {"source": str(source_path), "width": data.get("width", 1080), "height": data.get("height", 1920),
            "fps": data.get("fps", 30), "framing": data.get("framing", "fit"),
            "variants": [{"name": f"highlight-{n:02d}", "hypothesis": r["template"] + ": " + r["hypothesis"],
                          "segments": [[a, min(b,duration)]],
                          "editorial_score": round(score,3), "evidence": r["evidence"],
                          "replay": r.get("replay"), "replay_evidence": r.get("replay_evidence")}
                         for n,(score,a,b,i,r) in enumerate(chosen,1)]}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidates", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--registry", default=DEFAULT_REGISTRY, type=Path)
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--min-duration", type=float, default=12)
    p.add_argument("--max-duration", type=float, default=60)
    args = p.parse_args(argv)
    try:
        data = json.loads(args.candidates.read_text(encoding="utf-8-sig"))
        src = data["source"]
        if src.startswith("https://"):
            found = resolve(src, args.registry)
            if found["status"] != "ready":
                raise ValueError(found["message"])
            source = Path(found["source"])
        else:
            source = (args.candidates.resolve().parent / src).resolve(strict=True)
        meta = probe(source)
        plan = make_plan(data, source, meta["duration"], args.count, args.min_duration, args.max_duration)
        if src.startswith("https://"):
            plan["provenance"] = {"source_url": found["url"], "author": str(data.get("author", "")), "permission_note": str(data.get("permission_note", ""))}
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(plan, f, indent=2, ensure_ascii=False)
        print(json.dumps({"selected": len(plan["variants"]), "requested": args.count, "plan":str(args.out)}, ensure_ascii=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"ReelVariants: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
