"""Original, portable creative presets. No network, media assets or AI services."""
import argparse
import json
import math
import textwrap
from pathlib import Path

from captions import clock, safe_ass

# grade: contrast, brightness, saturation, gamma; zoom is a modest cut-to-cut punch-in.
STYLES = {
    "kinetic-motion": {"name":"Kinetic Motion","accent":"C8FA36","grade":(1.065,-.008,1.08,1.00),"zoom":1.07,"pace":"quick, deliberate emphasis","sound":"tech"},
    "paper-documentary": {"name":"Paper Documentary","accent":"A43E28","grade":(1.025,.012,.82,1.045),"zoom":1.025,"pace":"layered, explanatory","sound":"paper"},
    "premium-commercial": {"name":"Premium Commercial","accent":"DBB570","grade":(1.085,-.012,.91,1.015),"zoom":1.04,"pace":"measured product reveals","sound":"polished"},
    "dynamic-entertainment": {"name":"Dynamic Entertainment","accent":"FFC636","grade":(1.055,.005,1.18,1.01),"zoom":1.10,"pace":"reaction and payoff","sound":"pop"},
    "cinematic-storytelling": {"name":"Cinematic Storytelling","accent":"E4CCA4","grade":(1.075,-.018,.84,1.04),"zoom":1.03,"pace":"motivated, cinematic cuts","sound":"cinema"},
    "visual-explainer": {"name":"Visual Explainer","accent":"62B8FF","grade":(1.025,.008,1.025,1.03),"zoom":1.035,"pace":"visualize one idea at a time","sound":"ui"},
    "expert-motion": {"name":"Expert Motion","accent":"43E4CB","grade":(1.04,.012,.98,1.065),"zoom":1.065,"pace":"speech-led, varied framing","sound":"clean"},
}
RECOMMENDATIONS = {
    "talking-head": ("expert-motion","kinetic-motion","visual-explainer"),
    "podcast": ("expert-motion","cinematic-storytelling","visual-explainer"),
    "tutorial": ("visual-explainer","expert-motion","kinetic-motion"),
    "history": ("paper-documentary","cinematic-storytelling","visual-explainer"),
    "product": ("premium-commercial","kinetic-motion","visual-explainer"),
    "portfolio": ("premium-commercial","paper-documentary","expert-motion"),
    "gameplay": ("dynamic-entertainment","kinetic-motion","cinematic-storytelling"),
    "story": ("cinematic-storytelling","paper-documentary","dynamic-entertainment"),
    "mixed": ("expert-motion","kinetic-motion","cinematic-storytelling"),
}
KINDS = {"title","point","step","metric","compare","quote","cta"}

def recommend(category):
    if category not in RECOMMENDATIONS:
        raise ValueError("Unknown footage category. Choose "+", ".join(RECOMMENDATIONS))
    return list(RECOMMENDATIONS[category])

def finite(value):
    return type(value) in (int,float) and math.isfinite(value)

def read_style_plan(item, duration):
    style=item.get("style")
    graphics=item.get("graphics",[])
    sound=item.get("sound_design","none")
    intensity=item.get("style_intensity",1.0)
    if style is not None and (not isinstance(style,str) or style not in STYLES):
        raise ValueError("Unknown style. Choose "+", ".join(STYLES))
    if sound not in ("none","sfx","bed"):
        raise ValueError("sound_design must be none, sfx or bed.")
    if not finite(intensity) or not 0<=intensity<=1:
        raise ValueError("style_intensity must be between 0 and 1.")
    if not isinstance(graphics,list) or len(graphics)>40 or (not style and (graphics or sound!="none")):
        raise ValueError("Use a named style for up to 40 graphics or sound design.")
    clean=[]
    for cue in graphics:
        if not isinstance(cue,dict):
            raise ValueError("Each graphic is an object.")
        a,b=cue.get("start"),cue.get("end")
        headline,detail=cue.get("headline"),cue.get("detail","")
        kind,anchor=cue.get("kind","point"),cue.get("anchor","lower")
        points=cue.get("points",[])
        if not finite(a) or not finite(b) or not 0<=a<b<=duration+.001 or b-a<.35:
            raise ValueError("Graphic times are output-relative, within the edit, and at least .35s.")
        if (not isinstance(headline,str) or not headline.strip() or len(headline)>56
            or not isinstance(detail,str) or len(detail)>100 or any(ord(c)<32 and c not in "\n\t" for c in headline+detail)
            or not isinstance(kind,str) or kind not in KINDS or anchor not in ("top","lower","full")):
            raise ValueError("Invalid graphic headline, detail, kind or anchor.")
        if (not isinstance(points,list) or len(points)>4 or
            any(not isinstance(t,str) or not t.strip() or len(t)>32 or any(ord(c)<32 for c in t) for t in points)
            or (points and anchor!="full")):
            raise ValueError("Use up to four short, reviewed point labels in a full-frame graphic.")
        clean.append({"start":float(a),"end":min(float(b),duration),"headline":headline.strip(),"detail":detail.strip(),"kind":kind,"anchor":anchor,"points":[t.strip() for t in points]})
    clean.sort(key=lambda c:c["start"])
    if any(a["end"]>b["start"]+.001 for a,b in zip(clean,clean[1:])):
        raise ValueError("Editorial cards must not overlap.")
    return {"style":style,"style_intensity":float(intensity),"graphics":clean,"sound_design":sound}

def grade_filter(style,intensity):
    if not style or intensity<=0: return ""
    c,b,s,g=STYLES[style]["grade"]
    return "eq=contrast=%.4f:brightness=%.4f:saturation=%.4f:gamma=%.4f" % (1+(c-1)*intensity,b*intensity,1+(s-1)*intensity,1+(g-1)*intensity)

def punch_filter(style,intensity,index,w,h):
    """Cut-level punch-ins, not face tracking. Keep the inspected crop as the center."""
    if not style or not index%2 or intensity<=0: return ""
    z=1+(STYLES[style]["zoom"]-1)*intensity
    zw=max(w,math.ceil(w*z/2)*2); zh=max(h,math.ceil(h*z/2)*2)
    return f"scale={zw}:{zh},crop={w}:{h}"

# ASS vector graphics in an original 1080x1920 design coordinate system.
# All user text is sanitized, and is never interpolated into a filter or vector expression.
def color(rgb):
    return "&H"+rgb[4:6]+rgb[2:4]+rgb[0:2]+"&"

def clean_text(value, width, max_lines):
    lines=textwrap.wrap(" ".join(value.split()),width=width,break_long_words=True,break_on_hyphens=False)
    if len(lines)>max_lines:
        lines=lines[:max_lines]
        lines[-1]=lines[-1][:-1]+"…"
    return safe_ass("\n".join(lines))

class Overlay:
    def __init__(self, cue):
        self.cue=cue
        self.events=[]
        self.a,self.b=cue["start"],cue["end"]
        self.ms=max(100,round((self.b-self.a)*1000))
        self.enter=min(240,self.ms//3)
        self.exit=min(170,self.ms//4)

    def line(self, layer, tags, payload, delay=0):
        start=self.a+min(max(0,delay),max(0,(self.b-self.a)*.48))
        self.events.append(f"Dialogue: {layer},{clock(start)},{clock(self.b)},Default,,0,0,0,,{{{tags}}}{payload}")

    def pos(self,x,y,dx=0,dy=0):
        if dx or dy:
            return rf"\move({x+dx},{y+dy},{x},{y},0,{self.enter})"
        return rf"\pos({x},{y})"

    def shape(self,x,y,path,fill,alpha=0,layer=1,dx=0,dy=0,border=0,stroke="000000",delay=0,motion=False):
        tags=rf"\an7{self.pos(x,y,dx,dy)}\p1\1c{color(fill)}\1a&H{alpha:02X}&\3c{color(stroke)}\bord{border}\shad0\fad({self.enter},{self.exit})"
        if motion:
            tags+=rf"\fscx86\fscy86\t(0,{self.enter},\fscx100\fscy100)\t({self.enter},{max(self.enter+1,self.ms-160)},\fscx104\fscy104)"
        self.line(layer,tags,path+r"{\p0}",delay)

    def box(self,x,y,w,h,fill,**kwargs):
        self.shape(x,y,f"m 0 0 l {w} 0 {w} {h} 0 {h}",fill,**kwargs)

    def roundbox(self,x,y,w,h,r,fill,**kwargs):
        self.shape(x,y,f"m {r} 0 l {w-r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h-r} b {w} {h} {w} {h} {w-r} {h} l {r} {h} b 0 {h} 0 {h} 0 {h-r} l 0 {r} b 0 0 0 0 {r} 0",fill,**kwargs)

    def text(self, x,y,value,size,fill,*,font="Golos Text",bold=True,align=7,width=20,lines=3,dx=0,dy=0,spacing=0,outline=0,pop=False,layer=5,delay=0):
        if not value: return
        tags=rf"\an{align}{self.pos(x,y,dx,dy)}\fn{font}\fs{size}\b{1 if bold else 0}\1c{color(fill)}\3c&H151015&\bord{outline}\shad0\fsp{spacing}\fad({min(110,self.enter)},{self.exit})"
        if pop:
            tags+=rf"\fscx82\fscy82\t(0,{self.enter},\fscx100\fscy100)"
        self.line(layer,tags,clean_text(value,width,lines),delay)

    def marker(self,x,y,accent):
        # An original four-point sparkle, not a copied logo.
        self.shape(x,y,"m 18 0 l 23 13 36 18 23 23 18 36 13 23 0 18 13 13",accent,layer=4,dy=20)

def draw_full(spec,cue):
    """A real graphic insert, replacing the picture briefly while retaining the cut's audio."""
    style=spec["style"];accent=STYLES[style]["accent"];o=Overlay(cue)
    palettes={
        "kinetic-motion":("101410","E9FBE2","283825"),
        "paper-documentary":("F1E9D7","241F1C","DED2B8"),
        "premium-commercial":("101419","F4E6CD","2A3036"),
        "dynamic-entertainment":("211327","FFF4D3","4A2450"),
        "cinematic-storytelling":("1A1B20","F6E9D7","38353D"),
        "visual-explainer":("EAF4FC","152F4C","B7D9EE"),
        "expert-motion":("112C2D","F0FFFA","245253"),
    }
    bg,fg,muted=palettes[style]
    o.box(0,0,1080,1920,bg,layer=0)
    serif=style in ("paper-documentary","premium-commercial","cinematic-storytelling")
    if cue["points"]:
        # The labels describe actual reviewed content, not made-up measurements.
        points=cue["points"];count=len(points)
        fs=138 if len(cue["headline"])<=17 else 100 if len(cue["headline"])<=30 else 72
        o.text(540,264,cue["headline"],fs,fg,font="Noto Serif" if serif else "Golos Text",align=8,width=18,lines=3,dy=50,pop=not serif)
        height=156 if count>=3 else 220
        gap=30 if count>=3 else 46
        y0=820-(count*height+(count-1)*gap)//2+120
        for i,t in enumerate(points):
            y=y0+i*(height+gap);delay=.16*i
            if style=="paper-documentary":
                x=112+28*(i%2);w=850-28*(i%2)
                o.shape(x+14,y+13,f"m 0 0 l {w} 4 {w-8} {height} 8 {height+4}",muted,layer=1,dx=65,delay=delay)
                o.shape(x,y,f"m 0 8 l {w} 0 {w-6} {height} 5 {height-5}","FEF8E9",border=1,stroke="B7A990",layer=2,dx=-55,delay=delay)
                o.box(x+20,y+26,13,height-54,accent,layer=3,delay=delay)
                o.text(x+68,y+38,t,62,fg,font="Noto Serif",width=25,lines=2,dx=-40,delay=delay)
            elif style=="premium-commercial" or style=="cinematic-storytelling":
                o.box(164,y+height-8,752,2,accent,alpha=62,layer=2,dx=70,delay=delay)
                o.text(540,y+25,t,70,fg,font="Noto Serif",bold=False,align=8,width=26,lines=2,dy=35,delay=delay)
                if style=="premium-commercial":o.marker(120,y+45,accent)
            elif style=="dynamic-entertainment":
                x=82+55*(i%2);w=866-30*(i%2)
                o.shape(x,y,f"m 24 0 l {w} 6 {w-32} {height-9} 0 {height} ",accent if i%2==0 else muted,layer=2,dx=100*(-1 if i%2==0 else 1),delay=delay)
                o.text(x+75,y+36,t,69,bg if i%2==0 else fg,width=25,lines=2,pop=True,delay=delay)
            elif style=="kinetic-motion":
                o.shape(100,y,f"m 18 0 l 885 0 862 {height} 0 {height}",muted,border=2,stroke=accent,layer=2,dx=(-90 if i%2==0 else 90),delay=delay)
                o.box(122,y+25,11,height-50,accent,delay=delay,layer=3)
                o.text(162,y+34,t,69,fg,width=25,lines=2,pop=True,dx=(-65 if i%2==0 else 65),delay=delay)
                o.marker(922,y+26,accent)
            else:
                face="FFFFFF" if style=="visual-explainer" else muted
                o.roundbox(110,y,860,height,30,face,layer=2,dx=(-70 if i%2==0 else 70),delay=delay)
                o.roundbox(137,y+24,97,height-48,20,accent,layer=3,dy=38,delay=delay)
                o.shape(158,y+height//2-24,"m 0 12 l 28 12 28 0 52 24 28 48 28 36 0 36",bg,layer=4,delay=delay,motion=True)
                o.text(265,y+35,t,64,fg,width=24,lines=2,dx=50,delay=delay)
        o.text(540,1460,cue["detail"],50,fg,bold=False,align=8,width=35,lines=3,dy=40)
        o.box(442,1625,196,5,accent,layer=4)
        return o.events
    # Each visual composition has geometry, depth, and motion matched to its direction.
    if style=="kinetic-motion":
        for i in range(5):
            o.box(130+i*180,680,2,650,muted,alpha=30,layer=1,dy=90)
        o.shape(185,700,"m 350 0 b 790 0 790 630 350 630 b -90 630 -90 0 350 0",muted,border=3,stroke=accent,alpha=150,layer=2,dy=100)
        o.shape(334,805,"m 205 0 l 410 215 205 430 0 215",accent,alpha=25,layer=3,dy=110)
        o.shape(404,881,"m 135 0 l 270 139 135 278 0 139",bg,layer=4,dy=85)
        o.marker(514,980,accent)
    elif style=="paper-documentary":
        o.shape(215,671,"m 0 20 l 535 0 560 620 18 650",muted,dx=90,layer=1)
        o.shape(320,732,"m 15 0 l 531 42 510 610 0 586","FFF9E8",dy=100,layer=2)
        o.shape(180,800,"m 55 0 l 418 40 388 555 0 500",accent,dx=-90,layer=3)
        for i in range(5):o.box(232,900+i*62,265-i*15,5,"FFF5DC",layer=4,dx=-60)
        o.roundbox(510,905,242,242,121,fg,alpha=25,layer=5,dy=50)
        o.shape(550,957,"m 75 0 l 150 78 75 157 0 78",muted,layer=6,dy=50)
    elif style=="premium-commercial":
        o.box(146,640,788,2,accent,alpha=55,layer=1)
        o.box(146,1305,788,2,accent,alpha=55,layer=1)
        o.shape(325,733,"m 215 0 l 430 220 215 440 0 220",muted,border=3,stroke=accent,layer=2,dy=75)
        o.shape(385,794,"m 155 0 l 310 159 155 318 0 159",bg,border=2,stroke=accent,layer=3,dy=75)
        o.box(508,931,64,2,accent,layer=4)
        o.box(539,900,2,64,accent,layer=4)
    elif style=="dynamic-entertainment":
        o.shape(0,638,"m 0 105 l 1080 0 1080 502 0 655",muted,layer=1,dx=-180)
        o.shape(110,720,"m 220 0 l 320 150 455 45 435 247 635 313 438 410 500 615 303 483 165 640 180 427 0 365 192 253",accent,layer=2,dy=90)
        o.shape(370,855,"m 45 0 l 260 100 45 200 100 115 0 115 0 85 100 85",bg,layer=3,dy=90)
        for j in range(4):o.marker(742+j*24,775+j*95,fg)
    elif style=="cinematic-storytelling":
        o.box(150,700,780,2,accent,alpha=60,layer=1)
        o.box(150,1265,780,2,accent,alpha=60,layer=1)
        o.roundbox(306,756,468,430,215,muted,alpha=60,layer=2,dy=55)
        o.roundbox(377,820,326,304,151,bg,layer=3,dy=55)
        o.box(490,971,100,2,accent,layer=4)
    elif style=="visual-explainer":
        o.roundbox(126,717,828,565,40,"FFFFFF",layer=1,dy=90)
        for j in range(3):
            x=171+j*268
            o.roundbox(x,868,202,190,24,muted,layer=2,dy=75-j*20)
            o.roundbox(x+40,906,122,118,21,accent,layer=3,dy=75-j*20)
            o.box(x+56,1101,90,7,fg,layer=4,alpha=110)
        o.shape(387,945,"m 0 0 l 35 18 0 36",fg,layer=3,dx=-55)
        o.shape(655,945,"m 0 0 l 35 18 0 36",fg,layer=3,dx=-55)
    else:
        o.roundbox(160,738,760,545,45,muted,layer=1,dy=60)
        o.roundbox(218,798,644,324,32,"E7FBF4",layer=2,dy=120)
        o.roundbox(262,847,170,224,20,accent,layer=3,dy=100)
        for i in range(4):
            o.box(480,865+i*59,320-i*42,13,"326357",layer=4,dx=110)
        o.roundbox(285,1151,510,65,30,accent,layer=4,dx=-70)
    fs=138 if len(cue["headline"])<=17 else 100 if len(cue["headline"])<=30 else 72
    o.text(540,344,cue["headline"],fs,fg,font="Noto Serif" if serif else "Golos Text",align=8,width=20,lines=3,dy=65,pop=not serif)
    o.text(540,1395,cue["detail"],50,fg,bold=False,align=8,width=39,lines=3,dy=55)
    o.box(448,1570,184,5,accent,layer=4)
    return o.events

def draw_card(spec,cue):
    if cue["anchor"]=="full": return draw_full(spec,cue)
    style=spec["style"]; accent=STYLES[style]["accent"]; o=Overlay(cue)
    y=1160 if cue["anchor"]=="lower" else 180
    headline,detail=cue["headline"],cue["detail"]
    # Text lengths affect the scale without overflowing the safe title area.
    size=103 if len(headline)<20 else 82 if len(headline)<35 else 62
    if style=="kinetic-motion":
        o.shape(70,y+28,"m 16 0 l 912 0 885 185 0 185","101912",alpha=44,dx=-110)
        o.box(70,y+22,935,7,accent,dx=-90,layer=2)
        o.marker(946,y-4,accent)
        o.text(540,y+57,headline,size,"FFFFFF",align=8,width=20,dx=-60,pop=True,outline=3)
        o.roundbox(150,y+228,780,70,20,"141A17",alpha=20,layer=2,dx=60)
        o.text(540,y+237,detail,42,accent,bold=True,align=8,width=39,lines=2,dx=55)
    elif style=="paper-documentary":
        o.shape(100,y+14,"m 0 0 l 883 11 902 315 16 325","42392E",alpha=30,dx=35)
        o.shape(78,y,"m 0 10 l 912 0 928 315 22 327","F2E9D5",dy=52,layer=2)
        o.box(107,y+26,92,9,accent,layer=3,dy=52)
        o.box(108,y+290,846,2,"8D7B63",alpha=75,layer=3)
        o.text(108,y+45,headline,size,"211D1A",font="Noto Serif",width=22,dy=44)
        o.text(111,y+226,detail,42,"5A4034",bold=False,width=46,lines=2,dy=44)
        o.shape(910,y-12,"m 0 0 l 93 9 88 42 0 35",accent,layer=4,dy=38)
    elif style=="premium-commercial":
        o.roundbox(74,y,932,302,12,"161719",alpha=69,dy=45)
        o.box(102,y+22,2,250,accent,layer=3,dy=45)
        o.box(130,y+22,782,2,accent,alpha=70,layer=2,dx=50)
        o.text(132,y+66,headline,max(56,size-7),"FFF4E0",font="Noto Serif",bold=False,width=23,dy=32)
        o.text(132,y+229,detail,40,accent,bold=False,width=44,lines=2,spacing=1,dy=20)
        o.marker(925,y+27,accent)
    elif style=="dynamic-entertainment":
        o.shape(74,y,"m 35 0 l 946 16 912 310 0 288","140D22",dx=110)
        o.shape(74,y+9,"m 30 0 l 925 12 918 27 0 39",accent,layer=2,dx=110)
        for x,yy in ((70,y-39),(950,y-20),(918,y+300)):
            o.marker(x,yy,accent)
        o.text(540,y+78,headline,size,accent,align=8,width=21,pop=True,outline=3)
        o.text(540,y+235,detail,42,"FFFFFF",align=8,width=42,lines=2,pop=True)
    elif style=="cinematic-storytelling":
        o.box(54,y+10,972,290,"0A0A0D",alpha=104,dy=18)
        o.box(137,y+30,806,2,accent,alpha=36,layer=2)
        o.text(540,y+63,headline,max(56,size-9),"F5F0E5",font="Noto Serif",bold=False,align=8,width=24,spacing=1,dy=20,outline=1)
        o.text(540,y+224,detail,40,accent,bold=False,align=8,width=44,lines=2,dy=17)
        o.box(458,y+290,164,2,accent,layer=2)
    elif style=="visual-explainer":
        o.roundbox(70,y,940,190,26,"11253D",alpha=10,dx=-75)
        o.roundbox(70,y+203,940,116,22,"E7F4FF",dx=75,layer=2)
        o.roundbox(94,y+25,28,138,8,accent,layer=3,dy=30)
        o.text(151,y+30,headline,max(54,size-5),"FFFFFF",width=22,lines=2,dx=-50)
        # A small directional graphic separates the explanation from its headline.
        o.shape(112,y+232,"m 0 12 l 33 12 33 0 59 26 33 52 33 40 0 40","235C94",layer=4,dx=40)
        o.text(194,y+220,detail,41,"143754",bold=False,width=37,lines=2,dx=45)
    else: # expert-motion
        o.roundbox(68,y+28,944,286,28,"142B2C",alpha=30,dy=36)
        o.roundbox(68,y,250,56,24,accent,dx=-60,layer=3)
        # Labels are visual icons rather than translated language; the actual headline is user-localized.
        # Avoid injecting English labels into non-English videos: display a glyph instead of label text.
        o.shape(94,y+14,"m 0 15 l 17 15 17 0 30 23 17 46 17 31 0 31","142B2C",layer=4,dx=-35)
        o.box(137,y+25,147,6,"142B2C",layer=4,dx=-35)
        o.text(102,y+73,headline,size,"FFFFFF",width=23,dy=35)
        o.text(104,y+229,detail,42,accent,bold=False,width=44,lines=2,dx=35)
        o.marker(924,y+42,accent)
    # Small marks distinguish the meaning of cards without inventing data or text.
    if cue["kind"]=="step":
        o.shape(950,y+104,"m 0 0 l 24 14 0 28 0 20 12 14 0 8",accent,layer=4,dy=14)
    elif cue["kind"]=="compare":
        o.box(938,y+99,28,7,accent,layer=4)
        o.box(938,y+116,28,7,accent,layer=4)
    elif cue["kind"]=="metric":
        o.shape(950,y+100,"m 0 24 l 0 15 8 15 8 8 16 8 16 0 24 0 24 24",accent,layer=4,dy=12)
    return o.events

def write_graphics(path,spec,width,height):
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Golos Text,64,&H00FFFFFF,&H0000FFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events=[line for cue in spec["graphics"] for line in draw_card(spec,cue)]
    Path(path).write_text(header+"\n".join(events)+"\n",encoding="utf-8-sig")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recommend",choices=RECOMMENDATIONS)
    args=p.parse_args()
    if args.recommend:
        print(json.dumps(recommend(args.recommend),indent=2))
    else: print(json.dumps(STYLES,indent=2))

if __name__=="__main__":
    main()
