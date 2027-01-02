"""Kinetic Pulse: editable, phrase-led motion sequences and local silent inserts."""
import math
from pathlib import Path
from documentary_templates import finite, short_text

ID="kinetic-pulse"
SPEC={
    "title":"Kinetic Pulse",
    "ru":"Kinetic Pulse / Динамичный моушн",
    "description":"Impact typography, luminous 3D geometry, rapid semantic transitions and moving depth.",
    "ru_description":"Ударная типографика, светящаяся объёмная геометрия, динамичные смысловые переходы.",
    "best_for":["talking-head","tech","business","explainer","tutorial","entertainment","education"],
}
KINDS=("type","orbit","cascade","contrast","shards","motion_insert")
PALETTES=("acid","ice","ember")
SYMBOLS=("signal","frame","play","target","spark","none")
LIMITS={"type":(2,4),"orbit":(1,3),"cascade":(3,3),"contrast":(2,2),"shards":(0,2)}

def validate(raw,duration,fps,assets,base):
    if not isinstance(raw,list) or not 1<=len(raw)<=40:
        raise ValueError("Provide 1-40 Kinetic Pulse scenes.")
    out=[];cursor=0
    for item in raw:
        if not isinstance(item,dict):raise ValueError("Kinetic scene must be an object.")
        k=item.get("kind")
        if k not in KINDS:raise ValueError("Unknown Kinetic Pulse scene kind.")
        a,b=finite(item.get("start"),"start"),finite(item.get("end"),"end")
        start,end=round(a*fps),round(b*fps)
        span=(end-start)/fps
        if a<0 or b>duration+.001 or start<cursor or end-start<math.ceil(1*fps):
            raise ValueError("Kinetic scenes must be ordered, disjoint, >=1s, within the final edit.")
        row={"kind":k,"start":start/fps,"end":end/fps,"start_frame":start,"end_frame":end}
        if k=="motion_insert":
            p=item.get("clip")
            if not isinstance(p,str) or "://" in p or p.startswith(("//","\\\\")):raise ValueError("Use a local, authorized, already rendered silent insert.")
            f=(base/p).resolve(strict=True)
            if not f.is_file() or f.suffix.lower() not in (".mp4",".mov",".mkv",".webm"):raise ValueError("Invalid local motion insert.")
            trim=finite(item.get("clip_start",0),"clip_start")
            if trim<0:raise ValueError("clip_start must be nonnegative.")
            row.update(clip=str(f),clip_start=trim)
        else:
            headline=short_text(item.get("headline",""),"headline",56,True)
            detail=short_text(item.get("detail",""),"detail",66)
            raw_items=item.get("items",[])
            if not isinstance(raw_items,list):raise ValueError("items must be a list.")
            lo,hi=LIMITS[k]
            if not lo<=len(raw_items)<=hi:raise ValueError(f"{k}: provide {lo}-{hi} words/short labels.")
            items=[short_text(x,"item",30,True) for x in raw_items]
            beats=item.get("reveal_at")
            if beats is not None:
                if not isinstance(beats,list) or len(beats)!=len(items):raise ValueError("reveal_at must match items.")
                beats=[finite(x,"reveal_at") for x in beats]
                if any(x<0 or x>span-.22 for x in beats) or beats!=sorted(beats):
                    raise ValueError("Reveals must be ordered scene-local times before scene end.")
            else:
                beats=[round((.10+i*.20)*span,3) for i in range(len(items))]
                beats=[min(t,max(0,span-.22)) for t in beats]
            palette=item.get("palette","acid")
            if palette not in PALETTES:raise ValueError("Unknown kinetic palette.")
            symbol=item.get("symbol","none")
            if symbol not in SYMBOLS:raise ValueError("Use a bundled geometric symbol or an original image object.")
            objects=item.get("objects",[])
            expected={"type":(0,0),"orbit":(0,1),"cascade":(0,3),"contrast":(0,2),"shards":(0,0)}[k]
            if not isinstance(objects,list) or len(objects) not in expected or any(not isinstance(x,str) or x not in assets for x in objects):
                raise ValueError(f"{k}: provide no assets or exactly {expected[1]} known local image IDs.")
            if k=="orbit" and not objects and symbol=="none":raise ValueError("Orbit requires a related symbol or local image.")
            row.update(headline=headline,detail=detail,items=items,reveal_at=beats,palette=palette,symbol=symbol,objects=objects)
        cursor=end;out.append(row)
    return out
