"""Validate and map agent-reviewed source-time captions without duplicating existing text."""
import math
import re
from typography import CAPTION_FAMILIES

LANG=re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}$")

def read_caption_plan(item,source_meta,source_has_visible):
    spec=item.get("captions",{"mode":"preserve"})
    if not isinstance(spec,dict) or spec.get("mode","preserve") not in {"preserve","none","add"}:
        raise ValueError("Caption mode must be preserve, none or add.")
    mode=spec.get("mode","preserve")
    if mode!="add":return {"mode":mode,"language":None,"cues":[]}
    if source_has_visible is not False or source_meta.get("subtitle_tracks"):
        raise ValueError("Do not add captions to existing or uninspected subtitles; use preserve.")
    language=spec.get("language")
    if not isinstance(language,str) or not LANG.fullmatch(language):
        raise ValueError("Set caption language, e.g. en, ru, kk, es, pt-BR.")
    font_style=spec.get("font","clean")
    if font_style not in CAPTION_FAMILIES:raise ValueError("Caption font must be clean, impact, editorial or neutral.")
    cues=spec.get("cues")
    if not isinstance(cues,list) or not 1<=len(cues)<=5000:
        raise ValueError("Use actual reviewed source-time caption cues.")
    clean=[]
    for cue in cues:
        if not isinstance(cue,list) or len(cue)!=3:raise ValueError("Each caption cue must be [start, end, text].")
        a,b,text=cue
        if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a) or not math.isfinite(b) or not 0<=a<b<=source_meta["duration"]+.01 or not isinstance(text,str) or not text.strip() or len(text)>300:
            raise ValueError("Invalid caption cue.")
        clean.append([a,min(b,source_meta["duration"]),text.strip()])
    return {"mode":mode,"language":language,"cues":clean,"font":font_style}

def remap(cues,cuts):
    offset=0;result=[]
    for a,b in cuts:
        for start,end,text in cues:
            s=max(a,start);e=min(b,end)
            if e-s>=.08:result.append((offset+s-a,offset+e-a,text))
        offset+=b-a
    return sorted(result)

def clock(t):
    c=max(0,round(t*100));h,c=divmod(c,360000);m,c=divmod(c,6000);s,c=divmod(c,100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"

def safe_ass(text):
    return text.replace("\\","＼").replace("{","｛").replace("}","｝").replace("\r","").replace("\n",r"\N")

def write_ass(path,spec,cuts,w,h):
    cues=remap(spec["cues"],cuts)
    if not cues:raise ValueError("No reviewed caption cues overlap this edit.")
    size=max(16,round(h*.036));bottom=max(12,round(h*.18));margin=max(10,round(w*.075))
    family=CAPTION_FAMILIES[spec.get("font","clean")]
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{family},{size},&H00FFFFFF,&H0000FFFF,&H00000000,&H50000000,-1,0,0,0,100,100,0,0,1,{max(1,round(h*.002))},1,2,{margin},{margin},{bottom},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines=[f"Dialogue: 0,{clock(a)},{clock(b)},Default,,0,0,0,,{safe_ass(text)}" for a,b,text in cues]
    path.write_text(header+"\n".join(lines)+"\n",encoding="utf-8-sig")
