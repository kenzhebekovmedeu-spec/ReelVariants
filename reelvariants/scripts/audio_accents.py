"""Frame-accurate, original nonmusical reveal effects. No music or remote assets."""
import math, random, sys, wave
from array import array
from pathlib import Path

MODES=("off","checklist","accents")
VISIBLE_REVEALS={"timeline","contrast","device","type","checklist"}
RATE=24000

def reveal_cues(scenes,fps,duration,mode):
    if mode not in MODES:raise ValueError("Unknown sound_design; choose off, checklist or accents.")
    if mode=="off":return []
    result=[];previous=-math.inf
    for scene in scenes:
        kind=scene["kind"]
        if kind not in ({"checklist"} if mode=="checklist" else VISIBLE_REVEALS):continue
        for i,at in enumerate(scene["reveal_at"]):
            frame=scene["start_frame"]+math.floor(at*fps+1e-8)+1
            t=frame/fps
            if frame>=scene["end_frame"] or t>=duration or t-previous<.15:continue
            result.append({"frame":frame,"time":t,"kind":"interface-click","scene":kind,"item":i})
            previous=t
    return result

def write_accents(path,duration,cues):
    if not math.isfinite(duration) or not 0<duration<=180:raise ValueError("Invalid effects duration.")
    data=array("h",[0])*round(RATE*duration)
    rng=random.Random(48127);prev_time=-math.inf
    for cue in cues:
        t=cue["time"]
        if not math.isfinite(t) or not 0<=t<duration or t-prev_time<.14:raise ValueError("Invalid or excessively dense sound cue.")
        prev_time=t;start=round(t*RATE);low=0.
        for i in range(min(round(.075*RATE),len(data)-start)):
            u=i/RATE;noise=rng.uniform(-1,1);low=.70*low+.30*noise
            envelope=min(1,u/.002)*math.exp(-u*70)
            data[start+i]=round((noise-low)*.065*envelope*32767)
    peak=max((abs(x) for x in data),default=0)
    if sys.byteorder!="little":data.byteswap()
    with Path(path).open("xb") as f:
        with wave.open(f,"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(data.tobytes())
    return {"cues":cues,"sample_rate":RATE,"peak":peak/32768}
