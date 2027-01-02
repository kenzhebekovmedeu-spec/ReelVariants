"""Expert Motion: validated portrait-native semantic motion graphics."""
import math
from documentary_templates import finite, short_text

ID="expert-interface"
SPEC={
    "title":"Expert Motion / Interface",
    "ru":"Expert Motion / Цифровой монтаж",
    "description":"Animated interfaces, flowing systems, comparisons and verified numbers.",
    "ru_description":"Анимированные интерфейсы, схемы процессов, сравнения и числовые акценты.",
    "best_for":["talking-head","explainer","tutorial","tech","business","education"],
}
KINDS=("workflow","interface","comparison","metric","funnel","device")


def validate(raw,duration,fps,assets=None):
    if not isinstance(raw,list) or not 1<=len(raw)<=40:raise ValueError("Provide 1-40 expert scenes.")
    result=[];cursor=0
    for item in raw:
        if not isinstance(item,dict):raise ValueError("Expert scene must be an object.")
        kind=item.get("kind")
        if kind not in KINDS:raise ValueError("Unknown expert scene kind.")
        a,b=finite(item.get("start"),"start"),finite(item.get("end"),"end")
        start,end=round(a*fps),round(b*fps)
        if a<0 or b>duration+.001 or start<cursor or end-start<math.ceil(1.0*fps):
            raise ValueError("Expert scenes must be ordered, nonoverlapping, >=1s and inside the edit.")
        headline=short_text(item.get("headline",""),"headline",60,True)
        detail=short_text(item.get("detail",""),"detail",80)
        eyebrow=short_text(item.get("eyebrow",""),"eyebrow",24)
        raw_items=item.get("items",[])
        if not isinstance(raw_items,list):raise ValueError("items must be a list.")
        allowed={"workflow":(3,4),"interface":(2,3),"comparison":(2,2),"metric":(0,0),"funnel":(3,3),"device":(3,3)}
        lo,hi=allowed[kind]
        if not lo<=len(raw_items)<=hi:raise ValueError(f"{kind}: provide {lo}-{hi} labels.")
        items=[short_text(v,"item",42,True) for v in raw_items]
        beats=item.get("reveal_at")
        if beats is not None:
            if not isinstance(beats,list) or len(beats)!=len(items):raise ValueError("reveal_at must match item count.")
            beats=[finite(x,"reveal_at") for x in beats]
            if any(x<0 or x>b-a-.15 for x in beats) or beats!=sorted(beats):
                raise ValueError("Item reveals must be ordered local times before the scene ends.")
        objects=item.get("objects",[])
        if not isinstance(objects,list) or (objects and (kind not in ("comparison","device") or len(objects)!=(2 if kind=="comparison" else 3))):
            raise ValueError("Optional objects: two local images for comparison or three for device.")
        if any(not isinstance(x,str) or x not in (assets or {}) for x in objects):
            raise ValueError("Use only existing bundled or registered local image IDs.")
        value=unit=query=None
        if kind=="metric":
            value=finite(item.get("value"),"metric")
            if abs(value)>1_000_000_000:raise ValueError("Metric out of bounds.")
            unit=short_text(item.get("unit",""),"unit",18,True)
        if kind=="interface":query=short_text(item.get("query",""),"query",44,True)
        result.append({"kind":kind,"start":start/fps,"end":end/fps,"start_frame":start,"end_frame":end,
                       "headline":headline,"detail":detail,"eyebrow":eyebrow,"items":items,
                       "value":value,"unit":unit,"query":query,"reveal_at":beats,"objects":objects})
        cursor=end
    return result
