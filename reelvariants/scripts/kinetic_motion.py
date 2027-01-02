"""Original Kinetic Pulse renderer: perspective geometry, type masks and semantic beats.

Pillow + FFmpeg; no network, stock clips, music or external font downloads.
"""
from PIL import Image,ImageDraw,ImageOps,ImageFilter,ImageChops
from functools import lru_cache
import math
import random
import subprocess
from paper_motion import font,ease,smooth,lerp,color

W,H=720,1280
PALETTES={
 "acid":("#dcff62","#f6f8ec","#a3b49c","#182c24","#080d0c"),
 "ice":("#9beeff","#f1faff","#a0b8cb","#142c43","#080e1a"),
 "ember":("#ffae70","#fff4e7","#c1a0a4","#3b253b","#100b18"),
}

def rot(p,ax,ay,az=0):
    x,y,z=p
    c,s=math.cos(ax),math.sin(ax);y,z=y*c-z*s,y*s+z*c
    c,s=math.cos(ay),math.sin(ay);x,z=x*c+z*s,-x*s+z*c
    c,s=math.cos(az),math.sin(az);x,y=x*c-y*s,x*s+y*c
    return x,y,z

def project(p,cx,cy,focal=850):
    x,y,z=p;k=focal/max(160,focal+z)
    return cx+x*k,cy+y*k

def blend(c1,c2,p):
    a,b=color(c1),color(c2)
    return tuple(round(lerp(x,y,p)) for x,y in zip(a,b))

@lru_cache(maxsize=9)
def background(width,palette,kind):
    accent,white,muted,tint,base=PALETTES[palette]
    small=Image.new("RGB",(90,160));pixels=[]
    for y in range(160):
        for x in range(90):
            cx,cy=(48,76) if kind in ("orbit","shards") else (25,94) if kind=="type" else (52,90)
            r=max(0,1-math.hypot((x-cx)/66,(y-cy)/102))
            a=max(0,1-math.hypot((x-cx)/38,(y-cy)/52))
            c=blend(base,tint,min(1,r*r*.90+a*a*.32))
            if kind in ("orbit","shards"):
                c=blend(c,accent,a**3*.11)
            pixels.append(c)
    small.putdata(pixels)
    return small.resize((width,width*16//9),Image.Resampling.BICUBIC)

class Pulse:
    def __init__(self,scene,width,assets):
        self.sc=scene;self.w=width;self.h=width*16//9;self.s=width/W
        self.d=(scene["end_frame"]-scene["start_frame"])
        self.accent,self.white,self.muted,self.tint,self.base=PALETTES[scene["palette"]]
        self.bg=background(width,scene["palette"],scene["kind"])
        self.art=[]
        for id in scene["objects"]:
            with Image.open(assets[id]) as im:
                if im.width*im.height>20_000_000:raise ValueError("Kinetic artwork is too large.")
                a=ImageOps.exif_transpose(im).convert("RGBA");a.thumbnail((1000,1000),Image.Resampling.LANCZOS);self.art.append(a)
        rng=random.Random(721)
        self.shards=[(rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(26,88),rng.uniform(0,math.tau),rng.uniform(.5,1.5)) for _ in range(36)]
    def q(self,x):return round(x*self.s)
    def pts(self,ps):return [(self.q(x),self.q(y)) for x,y in ps]
    def rect(self,d,box,fill,outline=None,w=1,r=0):
        b=tuple(map(self.q,box))
        if r:d.rounded_rectangle(b,radius=max(1,self.q(r)),fill=fill,outline=outline,width=max(1,self.q(w)))
        else:d.rectangle(b,fill=fill,outline=outline,width=max(1,self.q(w)))
    def line(self,d,ps,fill,w=1):
        if len(ps)>1:d.line(self.pts(ps),fill=fill,width=max(1,self.q(w)),joint="curve")
    def poly(self,d,ps,fill,outline=None,w=1):
        if fill is not None:d.polygon(self.pts(ps),fill=fill)
        if outline:self.line(d,[*ps,ps[0]],outline,w)
    def ellipse(self,d,box,fill=None,outline=None,w=1):
        d.ellipse(tuple(map(self.q,box)),fill=fill,outline=outline,width=max(1,self.q(w)))
    def text(self,im,txt,x,y,size,fill=None,maxw=620,lines=2,face="bold",align="left",reveal=1,shadow=False):
        """Fit to real glyph widths, mask the actual letters, never arbitrary crop."""
        if not txt or reveal<=0:return
        d=ImageDraw.Draw(im);fill=fill or self.white
        if not txt.isascii() and face=="condensed":face="bold"
        while size>=16:
            f=font(face,max(8,self.q(size)));rows=[]
            for para in str(txt).splitlines():
                cur=""
                for word in para.split():
                    candidate=(cur+" "+word).strip()
                    if cur and d.textlength(candidate,font=f)>self.q(maxw):rows.append(cur);cur=word
                    else:cur=candidate
                if cur:rows.append(cur)
            widths=[d.textlength(row,font=f) for row in rows]
            if len(rows)<=lines and max(widths,default=0)<=self.q(maxw):break
            size-=2
        else:raise ValueError("Kinetic text cannot fit. Shorten the label.")
        for i,row in enumerate(rows):
            bb=d.textbbox((0,0),row,font=f)
            tw=max(1,bb[2]-bb[0]+self.q(5));th=max(1,bb[3]-bb[1]+self.q(4))
            layer=Image.new("RGBA",(tw,th),(0,0,0,0))
            ImageDraw.Draw(layer).text((self.q(2)-bb[0],self.q(1)-bb[1]),row,font=f,fill=fill)
            if reveal<1:
                n=max(1,round(layer.width*reveal));layer=layer.crop((0,0,n,layer.height))
            px=self.q(x)-round(tw/2 if align=="center" else tw if align=="right" else 0)
            py=self.q(y+i*size*1.08)
            if shadow:
                alpha=layer.getchannel("A").filter(ImageFilter.GaussianBlur(max(1,self.q(5))))
                sh=Image.new("RGBA",layer.size,color(self.accent)+(0,));sh.putalpha(alpha.point(lambda p:p//3))
                im.paste(sh,(px,py+self.q(4)),sh)
            im.paste(layer,(px,py),layer)
    def step(self,t,n,D):
        at=self.sc["reveal_at"][n]
        return ease((t-at)/min(.34,max(.12,(D-at)*.60)))
    def stage(self,im,t):
        d=ImageDraw.Draw(im);kind=self.sc["kind"]
        if kind in ("orbit","cascade"):
            horizon=825
            for z in (0,95,220,390,620,910):
                y=horizon+340/(1+z/130)
                self.line(d,[(0,y),(720,y)],blend(self.base,self.muted,.17),1)
            drift=24*math.sin(t*.85)
            for x in range(-720,1441,140):
                self.line(d,[(360+drift,horizon),(x,1240)],blend(self.base,self.muted,.16),1)
        elif kind=="type":
            # Long light rails move behind the text along a strong diagonal.
            for i in range(5):
                x=545+i*27+34*math.sin(t*.7+i*.13)
                self.line(d,[(x,-40),(x-225,1310)],blend(self.base,self.accent,.08+i*.014),2)
            self.poly(d,[(575,0),(720,0),(720,340),(615,405)],blend(self.base,self.accent,.09))
        elif kind=="contrast":
            self.poly(d,[(0,615),(720,420),(720,1280),(0,1280)],blend(self.base,self.tint,.65))
            self.line(d,[(0,615),(720,420)],blend(self.tint,self.accent,.35),2)
        # Sparse moving tick marks in the safe left rail, not a fabricated UI.
        self.line(d,[(34,284),(34,946)],blend(self.base,self.accent,.25),1)
        y=284+662*((t*.32)%1)
        self.line(d,[(34,y-28),(34,y+28)],self.accent,3)
    def bloom(self,im,mask,radius=13,strength=.6):
        # Add a soft, colored optical glow around real emitted geometry.
        alpha=mask.filter(ImageFilter.GaussianBlur(max(1,self.q(radius))))
        tinted=Image.new("RGB",im.size,self.accent)
        glow=Image.composite(tinted,Image.new("RGB",im.size),alpha.point(lambda p:round(p*strength)))
        im.paste(ImageChops.add(im,glow))
    def heading(self,im,t):
        p=ease(t/.3)
        self.text(im,self.sc["headline"],60,138+(1-p)*18,76,self.white,600,2,reveal=max(.22,p))
    def footer(self,im,t):
        p=ease((t-.2)/.4)
        if self.sc["detail"]:self.text(im,self.sc["detail"],62,1030+(1-p)*14,32,self.muted,600,2,"sans",reveal=p)
    def sprite(self,im,i,cx,cy,w,h,angle=0):
        if i>=len(self.art):return
        a=ImageOps.contain(self.art[i],(max(1,self.q(w)),max(1,self.q(h))),Image.Resampling.LANCZOS)
        if abs(angle)>.1:a=a.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        x=self.q(cx)-a.width//2;y=self.q(cy)-a.height//2
        im.paste(a,(x,y),a)
    def cube(self,d,cx,cy,size,ax,ay,az=0):
        v=[rot((x*size,y*size,z*size),ax,ay,az) for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        faces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(1,5,6,2),(0,3,7,4)]
        normals=[(0,0,-1),(0,0,1),(0,-1,0),(0,1,0),(1,0,0),(-1,0,0)]
        for i,face in sorted(enumerate(faces),key=lambda x:sum(v[j][2] for j in x[1])/4,reverse=True):
            ps=[project(v[j],cx,cy) for j in face]
            nx,ny,nz=rot(normals[i],ax,ay,az)
            light=max(0,-.46*nx-.67*ny-.59*nz)
            fill=blend(self.tint,self.accent,.10+light*.67)
            self.poly(d,ps,fill,blend(self.accent,self.white,.22+light*.45),3)
            edge=blend(fill,self.white,.18+light*.14)
            a,b=ps[0],ps[1];self.line(d,[(lerp(a[0],b[0],.10),lerp(a[1],b[1],.10)),(lerp(a[0],b[0],.85),lerp(a[1],b[1],.85))],edge,1)
    def symbol(self,d,name,cx,cy,size):
        c=self.accent;s=size
        if name=="play":
            self.poly(d,[(cx-s*.4,cy-s*.5),(cx-s*.4,cy+s*.5),(cx+s*.53,cy)],c)
        elif name=="target":
            for rr in (.5,.30,.11):
                r=s*rr;self.ellipse(d,(cx-r,cy-r,cx+r,cy+r),None if rr>.11 else c,c,3)
            self.line(d,[(cx+s*.37,cy-s*.37),(cx+s*.65,cy-s*.65)],c,4)
        elif name=="signal":
            pts=[(cx-s*.64,cy),(cx-s*.36,cy),(cx-s*.15,cy-s*.4),(cx+s*.04,cy+s*.36),(cx+s*.25,cy-s*.12),(cx+s*.60,cy-s*.12)]
            self.line(d,pts,c,5)
        elif name=="frame":
            r=s*.42
            for dx,dy in ((-1,-1),(1,-1),(-1,1),(1,1)):
                self.line(d,[(cx+dx*r,cy+dy*r*.35),(cx+dx*r,cy+dy*r),(cx+dx*r*.35,cy+dy*r)],c,5)
            self.poly(d,[(cx-s*.15,cy-s*.23),(cx-s*.15,cy+s*.23),(cx+s*.22,cy)],c)
        elif name=="spark":
            self.poly(d,[(cx,cy-s*.62),(cx+s*.12,cy-s*.10),(cx+s*.62,cy),(cx+s*.12,cy+s*.10),(cx,cy+s*.62),(cx-s*.12,cy+s*.10),(cx-s*.62,cy),(cx-s*.12,cy-s*.10)],c)
    def type_scene(self,im,t,D):
        d=ImageDraw.Draw(im)
        # A staggered typographic climax. Entry masks expose actual glyphs.
        p=ease(t/.35)
        self.text(im,self.sc["headline"],64,152,42,self.muted,580,2,"sans",reveal=p)
        n=len(self.sc["items"]);ys=275 if n<=3 else 235;gap=207 if n<=3 else 165
        for i,label in enumerate(self.sc["items"]):
            p=self.step(t,i,D)
            if p<=0:continue
            y=ys+i*gap+(1-p)*28
            shade=self.accent if i==n-1 else self.white
            x=64+(1-p)*70
            if i==n-1:
                # A sharp luminous underline expands with the final phrase.
                self.rect(d,(x,y-16,x+590*p,y-10),shade)
            self.text(im,label,x,y,174 if n<=3 else 145,shade,586,1,"condensed",reveal=max(.06,p),shadow=i==n-1)
        self.line(d,[(64,960),(656,960)],blend(self.accent,self.base,.55),1)
        self.footer(im,t)
    def orbit(self,im,t,D):
        self.heading(im,t);d=ImageDraw.Draw(im)
        p=ease(t/.42);cx,cy=360,632
        r=198+46*p
        mask=Image.new("L",im.size,0);md=ImageDraw.Draw(mask)
        for j,(ax,ay) in enumerate(((.65+.25*math.sin(t),.34+t*.44),(-.5,.7+t*.37),(1.0,-.45+t*.32))):
            pts=[project(rot((r*math.cos(k*math.tau/75),r*math.sin(k*math.tau/75),0),ax,ay),cx,cy) for k in range(76)]
            self.line(d,pts,blend(self.tint,self.accent,.48+.15*j),3)
            md.line(self.pts(pts),fill=170,width=max(1,self.q(6)))
            # Bright moving signal is attached to the projected path, not an arbitrary dot.
            i=int((t*.55+j*.28)*75)%75;x,y=pts[i];tail=[pts[(i-k)%75] for k in range(9,-1,-1)]
            self.line(d,tail,self.accent,5);self.ellipse(d,(x-7,y-7,x+7,y+7),self.white,self.accent,2)
            md.line(self.pts(tail),fill=255,width=max(1,self.q(9)))
        self.bloom(im,mask,15,.86)
        d=ImageDraw.Draw(im)
        if self.art:self.sprite(im,0,cx,cy,310*p,310*p,angle=-5+5*math.sin(t))
        else:
            self.cube(d,cx,cy,108*p,.32+t*.24,.6+t*.46,.08)
            self.ellipse(d,(cx-67,cy-67,cx+67,cy+67),self.base,self.accent,2)
            self.symbol(d,self.sc["symbol"],cx,cy,98)
        # Make annotations meaningfully different positions around the object.
        slots=[(70,337,175,468),(418,392,544,513),(96,876,250,798)]
        for i,label in enumerate(self.sc["items"]):
            k=self.step(t,i,D)
            if k<=0:continue
            x,y,tx,ty=slots[i];xx=x+(1-k)*(-45 if i!=1 else 45)
            self.line(d,[(tx,ty),(lerp(tx,xx+20,k),lerp(ty,y+46,k))],blend(self.muted,self.accent,.6),2)
            self.ellipse(d,(tx-4,ty-4,tx+4,ty+4),self.accent)
            self.rect(d,(xx,y,xx+246,y+78),self.tint,blend(self.accent,self.tint,.5),1,r=5)
            self.text(im,label,xx+14,y+12,28,self.white,218,2,"bold",reveal=k)
        self.footer(im,t)
    def cascade(self,im,t,D):
        self.heading(im,t);d=ImageDraw.Draw(im)
        items=self.sc["items"]
        centers=[(338,374),(383,630),(338,879)]
        # Connect real plane centers as the next beat resolves.
        for i,(cx,cy) in enumerate(centers):
            p=self.step(t,i,D)
            if p<=0:continue
            cx+=(-1 if i%2==0 else 1)*(1-p)*155
            cy+=(1-p)*64
            dep=(1-p)*230
            if i:
                lx,ly=centers[i-1]
                ex,ey=lerp(lx,cx,p),lerp(ly+66,cy-76,p)
                self.line(d,[(lx,ly+66),(ex,ey)],self.accent,4)
                self.ellipse(d,(ex-5,ey-5,ex+5,ey+5),self.white)
            ax=.12+.25*(1-p);ay=(-1 if i%2==0 else 1)*(.25+.75*(1-p))+.07*math.sin(t*1.8+i)
            corners=[project((x,y,z+dep),cx,cy) for x,y,z in [rot(a,ax,ay) for a in [(-282,-92,0),(282,-92,0),(282,92,0),(-282,92,0)]]]
            shadow=[(x+8,y+15) for x,y in corners]
            self.poly(d,shadow,self.base)
            self.poly(d,corners,blend(self.tint,self.accent,.17+.21*i),self.accent if i==2 else blend(self.muted,self.accent,.35),2)
            self.line(d,[corners[0],corners[1]],self.accent,3)
            self.text(im,f"{i+1:02}",cx-239,cy-50,49,self.base if i==2 else self.accent,100,1,"mono",reveal=p)
            if self.art:self.sprite(im,i,cx+186,cy,122*p,117*p,angle=0)
            else:
                self.cube(d,cx+180,cy,42*p,.5,t*.4+i,.12)
                self.symbol(d,("frame","signal","target")[i],cx+180,cy,45)
            self.text(im,items[i],cx-120,cy-42,58,self.base if i==2 else self.white,230,2,"bold",reveal=p)
        self.footer(im,t)
    def contrast(self,im,t,D):
        d=ImageDraw.Draw(im);p=self.step(t,0,D);q=self.step(t,1,D)
        self.heading(im,t)
        # Two opposing cinematic fields, split by a moving diagonal line.
        if p>0:
            w=596*p
            self.poly(d,[(62,342),(62+w,342),(62+w,552),(62,650)],blend(self.tint,self.muted,.10),blend(self.muted,self.base,.5),1)
            self.text(im,self.sc["items"][0],82,365,55,self.white,340 if self.art else 555,2,reveal=p)
            if self.art:self.sprite(im,0,527,520,184*p,174*p)
            else:
                # Uneven raw wave bars (illustrative, not claimed audio data).
                for i in range(12):
                    h=(20,68,41,84,29,105,36,72,43,90,27,60)[i];x=94+i*42
                    if x<62+w:self.rect(d,(x,552-h*.35,x+13,552+h*.35),blend(self.muted,self.base,.38),r=3)
        if q>0:
            x=658-596*q
            self.poly(d,[(x,674),(658,576),(658,956),(x,956)],blend(self.tint,self.accent,.12),self.accent,2)
            self.line(d,[(x,674),(658,576)],self.accent,5)
            self.text(im,self.sc["items"][1],634,697,60,self.white,330 if self.art else 550,2,align="right",reveal=q)
            if self.art:self.sprite(im,1,178,840,190*q,178*q)
            else:
                for i,(x,y) in enumerate([(122,910),(312,880),(503,849)]):
                    if i:
                        prev=[(122,910),(312,880),(503,849)][i-1]
                        self.line(d,[prev,(x,y)],self.accent,7)
                    self.ellipse(d,(x-12,y-12,x+12,y+12),self.accent,self.white,2)
        self.footer(im,t)
    def shards_scene(self,im,t,D):
        d=ImageDraw.Draw(im)
        p=ease(t/min(.8,D*.4));spin=t*.48;mask=Image.new("L",im.size,0);md=ImageDraw.Draw(mask)
        # Independent rotating 3D triangular fragments resolve into a central halo.
        for i,(u,v,z,sz,a,speed) in enumerate(self.shards):
            spread=1.14-.37*p+.11*math.sin(spin+i)
            pos=(u*350*spread,v*372*spread,z*260*(1-p*.5))
            x0,y0=project(pos,360,620)
            verts=[rot((math.cos(a+j*2.1)*sz,math.sin(a+j*2.1)*sz,z*sz*.5),spin*speed,a+spin,spin*.6) for j in range(3)]
            ps=[project(v,x0,y0) for v in verts];light=.25+.68*((i%7)/7)
            self.poly(d,ps,blend(self.tint,self.accent,light),blend(self.white,self.accent,.4),2)
            md.line(self.pts([*ps,ps[0]]),fill=180,width=max(1,self.q(4)))
        self.bloom(im,mask,15,.76)
        d=ImageDraw.Draw(im)
        rr=230*p
        self.ellipse(d,(360-rr,620-rr,360+rr,620+rr),None,blend(self.tint,self.accent,.63),2)
        self.ellipse(d,(360-rr-14,620-rr-14,360+rr+14,620+rr+14),None,blend(self.tint,self.accent,.35),1)
        # Quiet translucent band for legible hero title, with geometric motion visible around it.
        overlay=Image.new("RGBA",im.size,(0,0,0,0))
        od=ImageDraw.Draw(overlay);od.rounded_rectangle(tuple(map(self.q,(36,470,684,800))),radius=self.q(20),fill=color(self.base)+(205,))
        im.paste(overlay,(0,0),overlay);d=ImageDraw.Draw(im)
        self.line(d,[(65,482),(65+590*p,482)],self.accent,5)
        k=ease((t-.12)/.44)
        self.text(im,self.sc["headline"],360,530+(1-k)*30,122,self.white,600,2,"condensed","center",max(.10,k),True)
        for i,label in enumerate(self.sc["items"]):
            b=self.step(t,i,D)
            if b>0:self.text(im,label,360,864+i*65,36,self.accent if i==0 else self.white,570,1,"bold","center",b)
        self.footer(im,t)
    def frame(self,t,D):
        im=self.bg.copy();self.stage(im,t)
        method={"type":self.type_scene,"orbit":self.orbit,"cascade":self.cascade,"contrast":self.contrast,"shards":self.shards_scene}[self.sc["kind"]]
        method(im,t,D)
        return im


def render_scene(target,scene,width,fps,assets):
    pulse=Pulse(scene,width,assets);n=scene["end_frame"]-scene["start_frame"];duration=n/fps
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{width*16//9}","-r",str(fps),"-i","-","-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(n):proc.stdin.write(pulse.frame(i/fps,duration).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:raise ValueError("Kinetic scene encoder failed.")
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
