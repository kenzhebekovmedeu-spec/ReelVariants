#!/usr/bin/env python3
"""Build sentence-boundary clip candidates from real timestamped speech.

The score measures structural editability, not humor, meaning or predicted views.
A coding agent reads the full transcript and judges context, hook and payoff.
"""
import argparse
from bisect import bisect_right
import json
import sys
from pathlib import Path

from reelvariants import number, probe

END_MARKS = ".?!…。！？"
MAX_WORDS = 250_000


def normalize_words(raw, duration):
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_WORDS:
        raise ValueError("Provide 1-250000 real timestamped words.")
    words = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Every word must be an object.")
        text = item.get("text", item.get("w"))
        start = number(item.get("start", item.get("s")), "word start")
        end = number(item.get("end", item.get("e")), "word end")
        if not isinstance(text, str) or not text.strip() or len(text) > 300:
            raise ValueError("Invalid transcript word.")
        if not (0 <= start < duration and start < end <= duration + .01) or (words and start < words[-1]["start"]):
            raise ValueError("Word timestamps must be ordered and inside the source.")
        words.append({"text": text.strip(), "start": start, "end": min(end,duration)})
    return words


def sentences(words):
    spans, first = [], 0
    for i, word in enumerate(words):
        nxt = words[i+1] if i+1 < len(words) else None
        punct = word["text"].rstrip('”"\'»)]').endswith(tuple(END_MARKS))
        if punct or nxt is None or nxt["start"] - word["end"] >= .8:
            spans.append((first,i,punct or nxt is None))
            first = i+1
    return spans


def shortlist(words, duration, minimum=20, maximum=40, target=30):
    if not .2 <= minimum <= target <= maximum <= 180:
        raise ValueError("Use min <= target <= max, all between .2 and 180 seconds.")
    spans = sentences(words)
    rows = []
    # Only whole sentence/pause boundaries. No mechanical mid-word cuts.
    for si, (first, _, _) in enumerate(spans):
        start = max(0, words[first]["start"] - .10)
        if first:
            if words[first-1]["end"] > words[first]["start"]: continue
            start = max(start, words[first-1]["end"])
        for j in range(si,len(spans)):
            _, last, terminal = spans[j]
            stop = min(duration, words[last]["end"] + .25)
            if last+1 < len(words):
                stop = min(stop, max(words[last]["end"],words[last+1]["start"]-.04))
            length = stop-start
            if length > maximum:
                break
            if length < minimum:
                continue
            selected = words[first:last+1]
            speech = sum(w["end"]-w["start"] for w in selected)
            density = min(1,speech/length)
            close = max(0,1-abs(length-target)/max(target-minimum,maximum-target,1))
            score = 2*close + density + (.5 if terminal else 0)
            rows.append({"start":round(start,6),"end":round(stop,6),"score":round(score,4),
                         "text":" ".join(w["text"] for w in selected),
                         "first_word":first,"last_word":last,
                         "speech_density":round(density,3),
                         "boundary":"sentence" if terminal else "pause"})
    return rows


def choose(rows, count=3):
    if not 1 <= count <= 12:
        raise ValueError("Choose 1-12 clips.")
    ordered=sorted(rows,key=lambda r:(r["end"],r["start"]))
    ends=[r["end"] for r in ordered]
    # Weighted interval selection: prefer the requested quantity of disjoint clips,
    # then maximize structural evidence. Never pad a short source with duplicates.
    dp=[[(0.0,()) for _ in range(count+1)]]
    for i,r in enumerate(ordered):
        prev=bisect_right(ends,r["start"],0,i)
        row=[(0.0,())]
        for k in range(1,count+1):
            skip=dp[-1][k]
            score,ids=dp[prev][k-1]
            take=(score+r["score"],ids+(i,))
            row.append(max(skip,take,key=lambda x:(len(x[1]),x[0])))
        dp.append(row)
    return sorted((ordered[i] for i in dp[-1][count][1]),key=lambda r:(-r["score"],r["start"]))


def make_clip_plan(source, picks, language=None, provenance=None):
    return {"source":str(source),"width":1080,"height":1920,"fps":30,
            "framing":"smart","source_has_visible_captions":None,
            "provenance":provenance or {},
            "variants":[{"name":f"moment-{i:02d}","hypothesis":"Complete speech window; review hook, context and payoff.",
                         "segments":[[r["start"],r["end"]]],"evidence":r["text"],
                         "editorial_score":r["score"]} for i,r in enumerate(picks,1)]}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path); p.add_argument("--words",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--count",type=int,default=3)
    p.add_argument("--min-duration",type=float,default=20);p.add_argument("--max-duration",type=float,default=40)
    p.add_argument("--target",type=float,default=30);p.add_argument("--provenance",type=Path)
    a=p.parse_args(argv)
    try:
        source=a.source.resolve(strict=True)
        meta=probe(source)
        payload=json.loads(a.words.read_text(encoding="utf-8-sig"))
        words=normalize_words(payload.get("words") if isinstance(payload,dict) else payload,meta["duration"])
        lang=payload.get("language") if isinstance(payload,dict) else None
        rows=shortlist(words,meta["duration"],a.min_duration,a.max_duration,a.target)
        picks=choose(rows,a.count)
        from edit_review import candidates as edit_candidates
        review=edit_candidates(words)
        out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
        lines=[f"[{words[first]['start']:.2f}-{words[last]['end']:.2f}] "
               +" ".join(w["text"] for w in words[first:last+1]) for first,last,_ in sentences(words)]
        (out/"transcript.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
        (out/"edit-review.json").write_text(json.dumps({"source_time":True,"auto_applied":False,"candidates":review},ensure_ascii=False,indent=2),encoding="utf-8")
        report={"requested":a.count,"selected":len(picks),"language":lang,
                "note":"Structural shortlist only. Review the actual source and select coherent hook-context-payoff moments; no popularity forecast.",
                "candidates":sorted(rows,key=lambda r:(-r["score"],r["start"]))[:120],"recommended":picks}
        (out/"moments.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        if picks:
            provenance=json.loads(a.provenance.read_text(encoding="utf-8")) if a.provenance else {}
            if "provenance" in provenance:provenance=provenance["provenance"]
            plan=make_clip_plan(source,picks,lang,provenance)
            (out/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps({"selected":len(picks),"requested":a.count,"report":str(out/"moments.json"),"transcript":str(out/"transcript.txt"),"edit_review":str(out/"edit-review.json"),
                          "plan":str(out/"plan.json") if picks else None},ensure_ascii=True))
        return 0 if picks else 3
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(f"ReelVariants: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())