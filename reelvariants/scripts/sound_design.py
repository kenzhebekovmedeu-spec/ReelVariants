"""Deterministic, original low-volume sound accents and optional ambient bed."""
import math
import random
import wave
from array import array
from pathlib import Path
from styles import STYLES

RATE=24000
TAU=math.tau
# Different timbres, never external samples or melodies.
TONES={"tech":(540,950),"paper":(230,400),"polished":(320,720),"pop":(730,370),"cinema":(145,280),"ui":(840,1180),"clean":(420,670)}

def make_soundscape(path,spec,duration,cut_times):
    tone=STYLES[spec["style"]]["sound"]; low,high=TONES[tone]
    count=max(1,round(duration*RATE)); samples=array("h",[0])*count
    rng=random.Random(20270101)
    def add(index,value):
        if 0<=index<count:
            samples[index]=max(-32768,min(32767,samples[index]+int(value*32767)))
    if spec["sound_design"]=="bed":
        # Quiet, synthesized non-quoting ambient harmony. No recognizable melody.
        # Render small blocks, with fade at the beginning/end and gentle movement.
        one=[110,164.81,220] if tone in ("cinema","paper","polished") else [130.81,196,261.63]
        for i in range(count):
            t=i/RATE
            fade=min(1,t/.7,(duration-t)/.8)
            v=sum(math.sin(TAU*f*t+math.sin(TAU*.17*t)*.13) for f in one)/3
            slow=.66+.34*math.sin(TAU*.23*t)**2
            add(i,.037*max(0,fade)*slow*v)
    # One accent at each authored card or cut, with no overlapping clutter.
    ticks=sorted({round(float(t),2) for t in cut_times if 0<=t<duration} | {round(c["start"],2) for c in spec["graphics"]})
    accepted=[]
    for t in ticks:
        if not accepted or t-accepted[-1]>.3: accepted.append(t)
    for t in accepted:
        start=round(t*RATE);length=min(round(.22*RATE),count-start)
        for i in range(max(0,length)):
            x=i/RATE;env=min(1,x/.009)*math.exp(-x*17)*(1-i/max(1,length))
            chirp=math.sin(TAU*(low*x+(high-low)*x*x/.44))
            noise=(rng.random()*2-1)*.18
            add(start+i,.09*env*(chirp+noise))
    with wave.open(str(Path(path)),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE);out.writeframes(samples.tobytes())
