"""Lucid Motion: original soft-dimensional animation for voiceover-only Reels."""
from PIL import Image,ImageDraw,ImageFilter,ImageOps
from functools import lru_cache
from bisect import bisect_right
import math
from typography import get_font
from kinetic_motion import rot,project
from paper_motion import ease,smooth,lerp,color

W,H=720,1280
TONES={"light":("#f5f7fa","#dce4ef","#162741","#617089","#ffffff"),
       "deep":("#0a142b","#214579","#f5f8ff","#acc5e9","#183457"),
       "warm":("#f6f2e9","#ded4c4","#292a31","#746f70","#fffdf8")}
ACCENTS={"blue":"#226eda","teal":"#15928b","amber":"#d98a25","violet":"#785bd6"}

def mix(a,b,t):
    a,b=color(a),color(b);return tuple(round(lerp(x,y,t)) for x,y in zip(a,b))

@lru_cache(maxsize=24)
def back(width,tone):
    h=width*16//9;bg,tint,ink,muted,card=TONES[tone]
    low=Image.new("RGB",(72,128));px=[]
    for y in range(128):
        for x in range(72):
            r=min(1,math.hypot((x-36)/50,(y-62)/100))
            px.append(mix(bg,tint,r*r*.9))
    low.putdata(px)
    im=low.resize((width,h),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(im)
    # Faint, precise drafting grid, low contrast.
    gap=max(8,round(width/32))
    dot=mix(bg,muted,.13 if tone!="deep" else .18)
    for y in range(gap,h,gap):
        for x in range(gap,width,gap):d.ellipse((x,y,x+1,y+1),fill=dot)
    return im

def solve(matrix):
    """Solve an 8x8 inverse projective map without a NumPy runtime dependency."""
    a=[list(row) for row in matrix];n=len(a)
    for i in range(n):
        j=max(range(i,n),key=lambda k:abs(a[k][i]))
        if abs(a[j][i])<1e-8:raise ValueError("Degenerate card transform.")
        a[i],a[j]=a[j],a[i];q=a[i][i];a[i]=[v/q for v in a[i]]
        for j in range(n):
            if j==i:continue
            k=a[j][i];a[j]=[x-k*y for x,y in zip(a[j],a[i])]
    return tuple(row[-1] for row in a)
def inverse_quad(quad,sw,sh):
    matrix=[]
    for (x,y),(u,v) in zip(quad,[(0,0),(sw,0),(sw,sh),(0,sh)]):
        matrix += [[x,y,1,0,0,0,-u*x,-u*y,u],[0,0,0,x,y,1,-v*x,-v*y,v]]
    return solve(matrix)

def read_image(path):
    with Image.open(path) as f:
        if f.width*f.height>20_000_000:raise ValueError("Art image too large.")
        im=ImageOps.exif_transpose(f).convert("RGBA");im.thumbnail((950,950),Image.Resampling.LANCZOS)
        return im

def groups(words):
    """Actual word times; preserve text and punctuation. Small, readable chunks."""
    out=[];row=[]
    for w in words:
        if row and (len(row)>=3 or sum(len(x["text"])+1 for x in row)+len(w["text"])>22 or w["start"]-row[-1]["end"]>.45):
            out.append(row);row=[]
        row.append(w)
        if w["text"].rstrip().endswith((".","?","!",";",":")):out.append(row);row=[]
    if row:out.append(row)
    return out

class CaptionTrack:
    def __init__(self,words):self.rows=groups(words);self.starts=[r[0]["start"] for r in self.rows]
    def at(self,t):
        i=bisect_right(self.starts,t)-1
        if i<0:return [],-1
        row=self.rows[i]
        if t>row[-1]["end"]+.10:return [],-1
        active=next((j for j,w in enumerate(row) if w["start"]<=t<w["end"]),-1)
        return row,active

class Lucid:
    def __init__(self,scene,width,assets,word_track,all_scenes,wave,duration):
        self.sc=scene;self.w=width;self.h=width*16//9;self.s=width/W
        self.tone=scene["tone"];self.bg,self.tint,self.ink,self.muted,self.card=TONES[self.tone]
        self.accent=ACCENTS[scene["accent"]];self.active="#8ed7ff" if self.tone=="deep" else self.accent
        self.base=back(width,self.tone);self.track=word_track;self.scenes=all_scenes;self.wave=wave;self.duration=duration
        self.art=[read_image(assets[x]) for x in scene["objects"]]
        self._panels={}
    def q(self,v):return round(v*self.s)
    def rect(self,d,box,fill,r=0,outline=None,w=1):
        box=tuple(map(self.q,box))
        if r:d.rounded_rectangle(box,self.q(r),fill=fill,outline=outline,width=max(1,self.q(w)))
        else:d.rectangle(box,fill=fill,outline=outline,width=max(1,self.q(w)))
    def line(self,d,ps,fill,w=2):
        d.line([(self.q(x),self.q(y)) for x,y in ps],fill,width=max(1,self.q(w)),joint="curve")
    def ellipse(self,d,box,fill=None,outline=None,w=1):
        d.ellipse(tuple(map(self.q,box)),fill=fill,outline=outline,width=max(1,self.q(w)))
    def polygon(self,d,ps,fill):
        d.polygon([(self.q(x),self.q(y)) for x,y in ps],fill=fill)
    def text(self,im,txt,x,y,size,fg=None,maxw=600,lines=2,role="bold",align="left"):
        if not txt:return y
        d=ImageDraw.Draw(im);fg=fg or self.ink;size=int(size)
        while size>=15:
            f=get_font(role,self.q(size));rows=[];row=""
            for w in txt.split():
                test=(row+" "+w).strip()
                if row and d.textlength(test,font=f)>self.q(maxw):
                    rows.append(row);row=w
                else:row=test
            if row:rows.append(row)
            if len(rows)<=lines and max([d.textlength(r,font=f) for r in rows] or [0])<=self.q(maxw):break
            size-=2
        else:raise ValueError("Shorten the visual scene text.")
        for i,row in enumerate(rows):
            bb=d.textbbox((0,0),row,font=f);xx=self.q(x)
            if align=="center":xx-=round(d.textlength(row,font=f)/2)
            d.text((xx,self.q(y+i*size*1.12)-bb[1]),row,font=f,fill=fg)
        return y+len(rows)*size*1.12
    def new_card(self,w,h,r=26,dark=False):
        # Dimensioned panel, soft material with a subtle top gleam.
        sz=(self.q(w),self.q(h));top="#fdfefe" if not dark else "#243858";bottom="#e6edf5" if not dark else "#13233e"
        low=Image.new("RGBA",(1,90));low.putdata([mix(top,bottom,i/89)+(255,) for i in range(90)])
        layer=low.resize(sz,Image.Resampling.BICUBIC)
        mask=Image.new("L",sz,0);ImageDraw.Draw(mask).rounded_rectangle((0,0,sz[0]-1,sz[1]-1),radius=self.q(r),fill=255)
        layer.putalpha(mask)
        d=ImageDraw.Draw(layer);d.rounded_rectangle((1,1,sz[0]-2,sz[1]-2),radius=self.q(r),outline="#ffffff" if not dark else "#6286b4",width=max(1,self.q(2)))
        return layer
    def place(self,im,layer,cx,cy,zoom=1,ax=.0,ay=.0,az=.0,shadow=14):
        sw,sh=layer.size;w=sw/self.s*zoom;h=sh/self.s*zoom
        q=[project(rot(p,ax,ay,az),cx,cy,920) for p in [(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)]]
        pts=[(self.q(x),self.q(y)) for x,y in q];xs,ys=zip(*pts)
        left,top=min(xs),min(ys);ww,hh=max(2,max(xs)-left+1),max(2,max(ys)-top+1)
        mat=inverse_quad([(x-left,y-top) for x,y in pts],sw,sh)
        tile=layer.transform((ww,hh),Image.Transform.PERSPECTIVE,mat,Image.Resampling.BICUBIC)
        # Soft area shadow lies below far edge; separate from moving projected panel.
        pad=max(2,self.q(shadow*2));mask=Image.new("L",(ww+2*pad,hh+2*pad));mask.paste(tile.getchannel("A"),(pad,pad))
        mask=mask.filter(ImageFilter.GaussianBlur(max(1,self.q(shadow)))).point(lambda v:round(v*.32))
        shd=Image.new("RGB",mask.size,"#162a49")
        im.paste(shd,(left-pad+self.q(4),top-pad+self.q(12)),mask)
        im.paste(tile,(left,top),tile)
    def icon(self,layer,symbol,x,y,r,bg=None):
        d=ImageDraw.Draw(layer);c=self.accent;white="#f8fbff";ink="#132848"
        if symbol=="none":return
        # Original vector badge with luminous fill and a very restrained edge.
        self.rect(d,(x-r,y-r,x+r,y+r),bg or c,r=r*.32,outline="#c5def8",w=2)
        w=max(2,r*.085)
        def L(ps,fill=white):self.line(d,ps,fill,w)
        if symbol=="play":self.polygon(d,[(x-r*.3,y-r*.48),(x-r*.3,y+r*.48),(x+r*.52,y)],white)
        elif symbol=="mic":
            self.rect(d,(x-r*.22,y-r*.48,x+r*.22,y+r*.12),white,r=r*.21)
            self.line(d,[(x-r*.39,y-r*.02),(x-r*.39,y+r*.12),(x-r*.22,y+r*.32),(x+r*.22,y+r*.32),(x+r*.39,y+r*.12),(x+r*.39,y-r*.02)],white,w)
            L([(x,y+r*.32),(x,y+r*.57),(x-r*.25,y+r*.57),(x+r*.25,y+r*.57)])
        elif symbol=="check":L([(x-r*.5,y),(x-r*.13,y+r*.31),(x+r*.52,y-r*.38)])
        elif symbol=="cut":
            self.ellipse(d,(x-r*.50,y+r*.12,x-r*.13,y+r*.49),None,white,w)
            self.ellipse(d,(x+r*.13,y+r*.12,x+r*.50,y+r*.49),None,white,w)
            L([(x-r*.28,y+r*.23),(x+r*.43,y-r*.5)]);L([(x+r*.28,y+r*.23),(x-r*.43,y-r*.5)])
        elif symbol in ("frame","camera"):
            self.rect(d,(x-r*.55,y-r*.40,x+r*.55,y+r*.40),None,r=r*.12,outline=white,w=w)
            self.ellipse(d,(x-r*.23,y-r*.23,x+r*.23,y+r*.23),None,white,w)
            if symbol=="camera":self.rect(d,(x-r*.32,y-r*.54,x+r*.14,y-r*.40),white,r=3)
        elif symbol=="chat":
            self.rect(d,(x-r*.56,y-r*.42,x+r*.56,y+r*.32),white,r=r*.14)
            self.polygon(d,[(x-r*.30,y+r*.21),(x-r*.3,y+r*.51),(x,y+r*.25)],white)
            for i in range(3):self.ellipse(d,(x-r*.27+i*r*.20,y-r*.06,x-r*.16+i*r*.20,y+r*.05),c)
        elif symbol=="palette":
            for i,col in enumerate(["#ffd772","#fa9568","#c7e6f2","#77cbb9"]):
                self.rect(d,(x-r*.55+i*r*.24,y-r*.46+i*r*.12,x-r*.15+i*r*.24,y+r*.43+i*r*.04),col,r=4)
        elif symbol=="type":self.text(layer,"Aa",x,y-r*.43,r*.70,white,r*1.45,1,"bold","center")
        elif symbol in ("phone","monitor"):
            ww=r*.4 if symbol=="phone" else r*.58;hh=r*.57 if symbol=="phone" else r*.36
            self.rect(d,(x-ww,y-hh,x+ww,y+hh),None,r=r*.08,outline=white,w=w)
            if symbol=="monitor":L([(x,y+hh),(x,y+r*.53),(x-r*.29,y+r*.53),(x+r*.29,y+r*.53)])
            else:self.ellipse(d,(x-3,y+hh-10,x+3,y+hh-4),white)
        elif symbol=="folder":
            self.rect(d,(x-r*.60,y-r*.38,x+r*.10,y-r*.13),white,r=5)
            self.rect(d,(x-r*.60,y-r*.2,x+r*.60,y+r*.45),white,r=8)
        elif symbol=="book":
            self.rect(d,(x-r*.52,y-r*.42,x+r*.52,y+r*.45),None,r=6,outline=white,w=w)
            L([(x,y-r*.42),(x,y+r*.45)])
            for dx in [-1,1]:L([(x+dx*r*.15,y-r*.18),(x+dx*r*.37,y-r*.18)])
        elif symbol=="globe":
            self.ellipse(d,(x-r*.52,y-r*.52,x+r*.52,y+r*.52),None,white,w)
            self.ellipse(d,(x-r*.23,y-r*.52,x+r*.23,y+r*.52),None,white,w)
            L([(x-r*.5,y),(x+r*.5,y)])
        elif symbol=="pin":
            self.ellipse(d,(x-r*.37,y-r*.48,x+r*.37,y+r*.25),white)
            self.polygon(d,[(x-r*.3,y+r*.04),(x+r*.3,y+r*.04),(x,y+r*.62)],white)
            self.ellipse(d,(x-r*.14,y-r*.22,x+r*.14,y+r*.06),c)
        elif symbol=="chart":
            L([(x-r*.55,y+r*.48),(x-r*.55,y-r*.46)])
            L([(x-r*.55,y+r*.48),(x+r*.58,y+r*.48)])
            L([(x-r*.38,y+r*.28),(x-r*.05,y-r*.04),(x+r*.18,y+r*.08),(x+r*.52,y-r*.39)])
        elif symbol=="clock":
            self.ellipse(d,(x-r*.51,y-r*.51,x+r*.51,y+r*.51),None,white,w)
            L([(x,y-r*.30),(x,y),(x+r*.27,y+r*.15)])
        elif symbol=="question":self.text(layer,"?",x,y-r*.52,r*1.12,white,r*1.40,1,"bold","center")
        else:
            self.ellipse(d,(x-r*.31,y-r*.50,x+r*.31,y+r*.14),white)
            self.rect(d,(x-r*.16,y+r*.11,x+r*.16,y+r*.42),white,r=5)
            self.line(d,[(x-r*.19,y+r*.50),(x+r*.19,y+r*.50)],white,w)
    def bulb(self,layer,cx,cy,r):
        d=ImageDraw.Draw(layer)
        # Original softly shaded globe and metal base; not an app logo.
        for i in range(42,0,-1):
            j=i/42;rr=r*j
            shade=mix(self.accent,"#f0fbff",1-j*.78)
            self.ellipse(d,(cx-rr,cy-rr*.95,cx+rr,cy+rr*.95),shade)
        self.ellipse(d,(cx-r,cy-r*.95,cx+r,cy+r*.95),None,"#e1f0ff",3)
        self.ellipse(d,(cx-r*.64,cy-r*.62,cx-r*.12,cy-r*.24),"#f5fdff")
        self.rect(d,(cx-r*.30,cy+r*.71,cx+r*.30,cy+r*1.32),"#839dbb",r=12,outline="#f9fcff",w=2)
        for i in range(3):
            y=cy+r*.78+i*r*.17;self.rect(d,(cx-r*.33,y,cx+r*.33,y+r*.105),"#5c789c",r=5)
        self.ellipse(d,(cx-r*.26,cy+r*1.23,cx+r*.26,cy+r*1.40),"#526985")
    def heading(self,im,t):
        p=ease(t/.35);self.text(im,self.sc["headline"],360,120+(1-p)*24,62,maxw=610,lines=2,align="center")
    def revelation(self,t,i,D):
        at=self.sc["reveal_at"][i];return ease((t-at)/max(.12,min(.38,(D-at)*.6)))
    def graphic(self,im,t,D):
        kind=self.sc["kind"];p=ease(t/.48);cx=360;figs=self.sc["symbols"];label=self.sc["items"]
        def sym(i,default="none"):return figs[i] if i<len(figs) else default
        if kind=="message":
            self.heading(im,t)
            layer=self.new_card(600,252,r=38)
            d=ImageDraw.Draw(layer);self.icon(layer,sym(0,"chat"),71,72,45)
            self.text(layer,label[0],140,39,36,"#142843",410,1,"semibold")
            msg=label[-1] if len(label)>1 else self.sc["detail"]
            self.text(layer,msg,38,123,47,"#142843",522,2)
            self.place(im,layer,360,490+(1-p)*94,zoom=.84+.16*p+.035*math.sin(t*1.15),ax=.08+.03*math.sin(t),ay=-.18*(1-p)+.055*math.sin(t*.8),az=-.04-.10*(1-p))
        elif kind=="object":
            self.heading(im,t)
            layer=self.new_card(474,432,r=48)
            if self.art:
                a=ImageOps.contain(self.art[0],(self.q(340),self.q(300)),Image.Resampling.LANCZOS)
                layer.paste(a,(self.q(237)-a.width//2,self.q(200)-a.height//2),a)
            elif sym(0)=="idea":self.bulb(layer,237,174,112)
            else:self.icon(layer,sym(0),237,201,142)
            if label:self.text(layer,label[0],237,375,34,"#1f3351",405,1,"semibold","center")
            self.place(im,layer,cx,535+(1-p)*50,.86+.14*p+.03*math.sin(t*1.1),ax=.08,ay=.22*math.sin(t*1.25),az=-.08+math.sin(t*.8)*.025)
            if len(label)>1:self.text(im,label[1],cx,760,34,self.ink,560,2,"semibold","center")
        elif kind=="swatches":
            self.heading(im,t);colors=["#676bb0","#2776c9","#37a6b1","#66b79a","#e6b959","#ee825f"]
            for i,c in enumerate(colors):
                layer=self.new_card(138,390,r=18)
                d=ImageDraw.Draw(layer)
                for j in range(5):
                    self.rect(d,(7,8+j*63,131,69+j*63),mix(c,"#ffffff",j*.12),r=4)
                self.ellipse(d,(59,351,79,371),"#c5d1e0","#60708b",2)
                angle=(i-2.5)*(.27*p+.015*math.sin(t*1.8))
                # Pivot around the shared physical lower rivet.
                center_x=360+math.sin(angle)*155;center_y=652-math.cos(angle)*155
                self.place(im,layer,center_x,center_y,1,ax=.04,ay=.08,az=angle)
            if label:self.text(im,label[0],cx,770,36,self.ink,570,2,"semibold","center")
        elif kind=="timeline":
            self.heading(im,t)
            layer=self.new_card(620,420,r=28,dark=True);d=ImageDraw.Draw(layer)
            self.text(layer,f"{min(self.duration,self.sc['start']+t):05.1f}s / {self.duration:.1f}s",28,24,24,"#c2d4e9",410,1,"mono")
            self.line(d,[(22,70),(596,70)],"#6e88ac",1)
            for i,row in enumerate(label):
                at=self.revelation(t,i,D)
                if at<=0:continue
                y=97+i*63;self.rect(d,(24,y,170,y+47),"#1e3558",r=5)
                self.text(layer,row,34,y+12,21,"#b9d8fa",125,1,"semibold")
                if i==0: # actual voice amplitude across the audio track
                    for j in range(min(94,len(self.wave))):
                        idx=min(len(self.wave)-1,round(j*len(self.wave)/max(1,min(94,len(self.wave)))))
                        x=185+j*4.35;h=5+self.wave[idx]*37
                        self.line(d,[(x,y+23-h/2),(x,y+23+h/2)],"#79d4ff",2)
                elif i==2: # actual word-group boundaries, not copied editor screenshots
                    for row in self.track.rows:
                        x=185+409*row[0]["start"]/max(.1,self.duration)
                        x2=185+409*row[-1]["end"]/max(.1,self.duration)
                        if x2>x+1:self.rect(d,(x,y+4,x2,y+43),"#d6a75d",r=2)
                else:
                    for j,sc in enumerate(self.scenes):
                        x=185+409*sc["start"]/max(.1,self.duration);x2=185+409*sc["end"]/max(.1,self.duration)
                        if x2>x+3:self.rect(d,(x,y,x2-2,y+47),mix("#74a8dd",self.accent,(j%3)*.25),r=4)
            # True RMS of the supplied voiceover, not made-up music or measured claims.
            for j in range(min(105,len(self.wave))):
                idx=min(len(self.wave)-1,round(j*len(self.wave)/max(1,min(105,len(self.wave)))))
                x=184+j*3.8;h=4+min(37,self.wave[idx]*37)
                self.line(d,[(x,379-h/2),(x,379+h/2)],"#72c8f4",2)
            play=185+409*min(1,(self.sc["start"]+t)/max(.1,self.duration))
            self.line(d,[(play,76),(play,404)],"#fff1aa",3)
            self.polygon(d,[(play-7,76),(play+7,76),(play,91)],"#fff1aa")
            self.place(im,layer,cx,526+(1-p)*58,.93+.07*p+.055*smooth(t/D),ax=.10+.03*math.sin(t),ay=-.13+.12*p,az=-.035)
        elif kind=="contrast":
            self.heading(im,t)
            for i in range(2):
                z=self.revelation(t,i,D)
                if z<=0:continue
                layer=self.new_card(275,324,r=29,dark=i==1)
                if len(self.art)>i:
                    a=ImageOps.contain(self.art[i],(self.q(235),self.q(215)));layer.paste(a,(self.q(137)-a.width//2,self.q(130)-a.height//2),a)
                else:self.icon(layer,sym(i,"question" if i==0 else "check"),137,118,82,bg="#818fa4" if i==0 else self.accent)
                self.text(layer,label[i],137,242,34,"#172a45" if i==0 else "#eff7ff",245,2,"bold","center")
                self.place(im,layer,207+306*i+(1-z)*(-80 if i==0 else 80),514+(1-z)*52,.92+.08*z,ax=.05,ay=.18*(-1 if i==0 else 1),az=(-.10 if i==0 else .10)*(1-.55*z))
        elif kind=="checklist":
            self.heading(im,t)
            # Every row has a distinct reveal; the animation retains one stable visual anchor.
            h=100 if len(label)>3 else 132
            gap=18;top=302+(550-(len(label)*h+(len(label)-1)*gap))/2
            dark=self.tone=="deep"
            for i,value in enumerate(label):
                z=self.revelation(t,i,D)
                if z<=0:continue
                layer=self.new_card(598,h,r=25,dark=dark)
                d=ImageDraw.Draw(layer)
                self.icon(layer,sym(i,"check"),57,h/2,33)
                size=32 if len(label)>3 else 39
                maxw=400
                single=d.textlength(value,font=get_font("semibold",self.q(size)))<=self.q(maxw)
                self.text(layer,value,110,round((h-size*(1 if single else 2)*1.12)/2),size,
                          "#f5f8ff" if dark else "#162741",maxw,2,"semibold")
                self.text(layer,f"{i+1:02}",555,round((h-22)/2),23,
                          "#acc5e9" if dark else "#617089",55,1,"mono","center")
                self.place(im,layer,360+(1-z)*64,top+i*(h+gap)+h/2+(1-z)*26,
                           .94+.06*z,ax=.045*(1-z),ay=-.16*(1-z),az=-.025*(1-z),shadow=9)
        elif kind=="device":
            self.heading(im,t)
            layer=self.new_card(385,640,r=51,dark=True);d=ImageDraw.Draw(layer)
            self.rect(d,(13,13,372,625),"#f5f8ff",r=44)
            self.rect(d,(138,25,245,43),"#0e1a2a",r=8)
            self.icon(layer,sym(0,"phone"),192,126,55)
            for i,word in enumerate(label):
                z=self.revelation(t,i,D)
                if z<=0:continue
                y=235+i*112+(1-z)*32
                self.rect(d,(39,y,347,y+86),"#e3edf9",r=17,outline="#d2dceb")
                self.ellipse(d,(54,y+21,95,y+62),self.accent)
                self.text(layer,word,108,y+24,30,"#162b4a",221,2,"semibold")
            self.place(im,layer,cx,593+(1-p)*40,.79+.10*p+.03*math.sin(t*.9),ax=.06+.025*math.sin(t*1.2),ay=-.31+.24*math.sin(t*.9),az=.075)
        else:
            # Large statement with deliberate two-weight typographic timing.
            self.text(im,self.sc["headline"],360,280+(1-p)*50,130,self.ink,624,2,"bold","center")
            d=ImageDraw.Draw(im);self.rect(d,(125,445,125+470*p,453),self.accent,r=3)
            for i,v in enumerate(label):
                z=self.revelation(t,i,D)
                if z<=0:continue
                self.text(im,v,360,550+i*112+(1-z)*42,81,self.active if i==len(label)-1 else self.ink,600,1,"bold","center")
    def captions(self,im,global_time):
        row,active=self.track.at(global_time)
        if not row:return
        d=ImageDraw.Draw(im);size=65
        # Lay actual glyph widths out, keeping the active spoken word colored.
        while size>=22:
            font1=get_font("sans",self.q(size));font2=get_font("bold",self.q(size))
            words=[(w["text"],font2 if i==active else font1,self.active if i==active else self.ink) for i,w in enumerate(row)]
            widths=[d.textlength(a,font=b) for a,b,c in words];space=d.textlength(" ",font=font1)
            if sum(widths)+(len(words)-1)*space<=self.q(646):break
            size-=2
        total=sum(widths)+(len(words)-1)*space
        x=(self.w-total)/2;y=self.q(1010)
        # Use a soft contrasting, subtle shadow only on a deep background.
        for (value,f,fg),w in zip(words,widths):
            bbox=d.textbbox((0,0),value,font=f)
            if self.tone=="deep":d.text((round(x)+1,y-bbox[1]+1),value,font=f,fill="#07101c")
            d.text((round(x),y-bbox[1]),value,font=f,fill=fg);x+=w+space
    def frame(self,t,global_time,D):
        im=self.base.copy();self.graphic(im,t,D);self.captions(im,global_time)
        return im
