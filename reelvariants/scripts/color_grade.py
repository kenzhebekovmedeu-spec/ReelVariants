"""Bounded, inspectable SDR color grading for source footage, never for captions."""
import math
from pathlib import Path

# contrast, brightness, saturation, gamma, red/green/blue shifts for shadow/mid/high
PROFILES={
    "none": {"name":"Original","ru":"Без коррекции","eq":(1,0,1,1),"balance":(0,)*9},
    "clean": {"name":"Clean portrait","ru":"Чистый портрет","eq":(1.035,.003,1.035,1.04),"balance":(.006,0,-.004,.006,.002,-.005,.003,0,-.002)},
    "warm-documentary": {"name":"Warm documentary","ru":"Тёплая документалистика","eq":(1.025,.004,.90,1.045),"balance":(.015,.004,-.017,.011,.004,-.014,.027,.009,-.025)},
    "cool-tech": {"name":"Cool technology","ru":"Холодный digital","eq":(1.045,.001,1.04,1.025),"balance":(-.023,.008,.032,-.006,.001,.011,-.006,.003,.012)},
    "premium": {"name":"Premium contrast","ru":"Премиальный контраст","eq":(1.075,-.003,.92,1.025),"balance":(-.015,.006,.018,.004,.001,-.003,.019,.006,-.017)},
    "cinematic": {"name":"Cinematic warm/cool","ru":"Киношный тепло-холод","eq":(1.075,-.006,.89,1.04),"balance":(-.035,.018,.030,.004,.001,-.004,.034,.012,-.030)},
    "vivid": {"name":"Vivid social","ru":"Насыщенный Reels","eq":(1.045,.004,1.13,1.018),"balance":(0,)*9},
}
AUTO={
 "paper-archive":"warm-documentary","paper-editorial":"clean","paper-dossier":"cool-tech",
 "expert-interface":"clean","kinetic-pulse":"cool-tech","lucid-motion":"clean",
 "premium-commercial":"premium","cinematic-storytelling":"cinematic","dynamic-entertainment":"vivid",
 "paper-documentary":"warm-documentary","visual-explainer":"clean","expert-motion":"clean","kinetic-motion":"cool-tech",
}

def finite(value,name,lo,hi):
    if type(value) not in (float,int) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError(f"{name} must be between {lo} and {hi}.")
    return float(value)

def validate(raw,template=None):
    if raw is None:return None  # old plans retain their previous behavior exactly
    if not isinstance(raw,dict) or set(raw)-{"profile","strength","brightness","warmth","saturation"}:
        raise ValueError("color_grade requires a known profile and bounded corrections.")
    profile=raw.get("profile","auto")
    if profile=="auto":profile=AUTO.get(template,"clean")
    if profile not in PROFILES:raise ValueError("Unknown source color profile.")
    return {"profile":profile,
            "strength":finite(raw.get("strength",.75),"color strength",0,1),
            "brightness":finite(raw.get("brightness",0),"brightness correction",-.055,.055),
            "warmth":finite(raw.get("warmth",0),"warmth correction",-.07,.07),
            "saturation":finite(raw.get("saturation",0),"saturation correction",-.20,.20)}

def filter_chain(spec):
    if spec is None:return ""
    p=PROFILES[spec["profile"]];strength=spec["strength"]
    c,b,s,g=p["eq"]
    contrast=1+(c-1)*strength
    brightness=b*strength+spec["brightness"]
    sat=1+(s-1)*strength+spec["saturation"]
    gamma=1+(g-1)*strength
    bal=[v*strength for v in p["balance"]]
    warmth=spec["warmth"]
    # Preserve luminance, gently warm/cool midtones; do not claim a calibrated Kelvin setting.
    bal[3]+=warmth;bal[5]-=warmth
    filters=[]
    if any(abs(v-n)>1e-6 for v,n in zip((contrast,brightness,sat,gamma),(1,0,1,1))):
        filters.append(f"eq=contrast={contrast:.5f}:brightness={brightness:.5f}:saturation={sat:.5f}:gamma={gamma:.5f}:gamma_weight=0.7")
    if any(abs(x)>1e-6 for x in bal):
        opts=":".join(f"{k}={v:.5f}" for k,v in zip(("rs","gs","bs","rm","gm","bm","rh","gh","bh"),bal))
        filters.append("colorbalance="+opts+":pl=1")
    return ",".join(filters)
