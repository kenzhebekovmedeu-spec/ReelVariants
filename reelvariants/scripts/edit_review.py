"""Review-only multilingual repeated words and adjacent possible retakes.

No cut is applied or approved here. Candidates are source-time ranges.
"""
import unicodedata
from difflib import SequenceMatcher


def token(text):
    normalized=unicodedata.normalize("NFKC",text).casefold()
    return "".join(ch for ch in normalized if ch.isalnum() or unicodedata.category(ch).startswith("M"))


def candidates(words):
    # Import lazily because speech_moments invokes this module for its reports.
    from speech_moments import sentences
    out=[]
    tokens=[token(w["text"]) for w in words]

    def add(kind,a,b,c,d):
        # Never propose cutting over a following/intervening word.
        if (a>b or b>=c or words[b]["end"]>words[c]["start"] or
            (a>0 and words[a-1]["end"]>words[a]["start"])):
            return
        out.append({"kind":kind,"start":words[a]["start"],"end":words[b]["end"],
                    "remove":" ".join(w["text"] for w in words[a:b+1]),
                    "keep":" ".join(w["text"] for w in words[c:d+1]),
                    "context":" ".join(w["text"] for w in words[max(0,a-6):min(len(words),d+7)]),
                    "approved":False,"note":"Review spoken meaning and audio before cutting. Emphasis may be intentional."})

    for i in range(1,len(words)):
        if tokens[i] and tokens[i]==tokens[i-1] and 0<=words[i]["start"]-words[i-1]["end"]<=.45:
            add("repeated_word",i-1,i-1,i,i)

    spans=sentences(words)
    for (a,b,_),(c,d,_) in zip(spans,spans[1:]):
        if not 0<=words[c]["start"]-words[b]["end"]<=5:continue
        left=list(filter(None,tokens[a:b+1]))
        right=list(filter(None,tokens[c:d+1]))
        # Compare bounded adjacent phrases only, no removal across unrelated context.
        if not 2<=len(left)<=60 or not 3<=len(right)<=60:continue
        if len(left)>=4 and min(len(left),len(right))>=4 and left[:2]==right[:2] and SequenceMatcher(None,left,right,autojunk=False).ratio()>=.80:
            add("possible_retake",a,b,c,d)
        elif 2<=len(left)<=7 and len(right)>len(left) and right[:len(left)]==left:
            add("possible_restart",a,b,c,d)
    return sorted(out,key=lambda x:(x["start"],x["end"],x["kind"]))
