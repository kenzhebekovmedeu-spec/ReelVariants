"""Original clean dimensional voice-only montage plan."""
import math
from pathlib import Path
from documentary_templates import finite,short_text
ID="lucid-voice"
SPEC={"title":"Lucid Voice Motion","ru":"Lucid / Монтаж из озвучки","description":"Narration-only: dimensional objects, clean interfaces, a real speech timeline and active-word captions.","ru_description":"Монтаж из одной озвучки: объёмные предметы, светлые интерфейсы и подсветка слов по речи.","best_for":["voiceover","explainer","tech","education","business","story"],"voice_only":True}
KINDS=("message","object","swatches","timeline","contrast","type","device","checklist","motion_insert")
SYMBOLS=("mic","play","frame","cut","chat","type","palette","phone","monitor","check","folder","book","globe","pin","chart","camera","idea","question","clock","none")
TONES=("light","deep","warm")
ACCENTS=("blue","teal","amber","violet")
LIMITS={"message":(1,2),"object":(0,2),"swatches":(0,3),"timeline":(2,4),"contrast":(2,2),"type":(1,3),"device":(1,3),"checklist":(2,5)}

def validate(raw,duration,fps,assets,base=None):
    if not isinstance(raw,list) or not 1<=len(raw)<=100:raise ValueError("Author 1-100 meaning-driven visual scenes.")
    cursor=0;total=math.ceil(duration*fps-1e-8);result=[]
    for i,item in enumerate(raw):
        if not isinstance(item,dict):raise ValueError("Scene must be a dictionary.")
        kind=item.get("kind")
        if kind not in KINDS:raise ValueError("Unknown Lucid scene kind.")
        a,b=finite(item.get("start"),"start"),finite(item.get("end"),"end")
        start,end=round(a*fps),round(b*fps)
        if i==len(raw)-1 and abs(b-duration)<=1/fps+.001:end=total
        if a<0 or b>duration+1/fps+.001 or start!=cursor or end<=start or end>total or end-start<math.ceil(.65*fps):
            raise ValueError("Voice montage scenes must cover every frame from start to finish, no holes or overlap, each at least 0.65 s.")
        if kind=="motion_insert":
            name=item.get("clip")
            if not isinstance(name,str) or "://" in name or name.startswith(("//","\\\\")):
                raise ValueError("Use an authorized, already rendered local motion clip.")
            f=((base or Path.cwd())/name).resolve(strict=True)
            if not f.is_file() or f.suffix.lower() not in (".mp4",".mov",".mkv",".webm"):raise ValueError("Invalid motion insert.")
            trim=finite(item.get("clip_start",0),"clip_start")
            if trim<0:raise ValueError("clip_start must be nonnegative.")
            tone=item.get("tone","deep");accent=item.get("accent","blue")
            if tone not in TONES or accent not in ACCENTS:raise ValueError("Choose the caption tone to match the verified local clip.")
            result.append({"kind":kind,"start_frame":start,"end_frame":end,"start":start/fps,"end":end/fps,"clip":str(f),"clip_start":trim,"headline":"","detail":"","items":[],"symbols":[],"objects":[],"tone":tone,"accent":accent,"reveal_at":[]})
            cursor=end
            continue
        head=short_text(item.get("headline",""),"headline",55,kind=="type")
        detail=short_text(item.get("detail",""),"detail",80)
        labels=item.get("items",[])
        lo,hi=LIMITS[kind]
        if not isinstance(labels,list) or not lo<=len(labels)<=hi:raise ValueError(f"{kind} needs {lo}-{hi} meaningful short labels.")
        labels=[short_text(x,"item",46,True) for x in labels]
        symbols=item.get("symbols",[])
        if not isinstance(symbols,list) or len(symbols)>3 or any(s not in SYMBOLS for s in symbols):raise ValueError("Choose only known relevant icon symbols.")
        objects=item.get("objects",[])
        if not isinstance(objects,list) or len(objects)>2 or any(x not in assets for x in objects):raise ValueError("Choose existing local illustration IDs.")
        if kind=="object" and not objects and (not symbols or symbols[0]=="none"):raise ValueError("Object scene needs an actual related icon or artwork.")
        tone=item.get("tone","light");accent=item.get("accent","blue")
        if tone not in TONES or accent not in ACCENTS:raise ValueError("Choose a known tone and accent.")
        beats=item.get("reveal_at")
        span=(end-start)/fps
        if beats is None:
            if kind=="checklist":
                beats=[.08+i*(span-.43)/max(1,len(labels)-1) for i in range(len(labels))]
            else:beats=[min(.12+i*.28,max(0,span-.2)) for i in range(len(labels))]
        elif not isinstance(beats,list) or len(beats)!=len(labels):raise ValueError("reveal_at needs one time for each item.")
        beats=[finite(x,"reveal_at") for x in beats]
        if any(x<0 or x>span-.15 for x in beats) or beats!=sorted(beats):raise ValueError("Reveal beats must be scene-local and ordered.")
        if kind=="checklist" and (beats[-1]>span-.24 or any(b-a<.22 for a,b in zip(beats,beats[1:]))):
            raise ValueError("Checklist needs at least 0.22 s between reveals and 0.24 s to settle; use fewer items or a longer scene.")
        result.append({"kind":kind,"start_frame":start,"end_frame":end,"start":start/fps,"end":end/fps,"headline":head,"detail":detail,"items":labels,"symbols":symbols,"objects":objects,"tone":tone,"accent":accent,"reveal_at":beats})
        cursor=end
    if cursor!=total:raise ValueError("The final visual scene must end with the narration.")
    return result
