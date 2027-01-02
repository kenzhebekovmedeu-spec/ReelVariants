"""Original 2.5D editorial scene renderer. Pillow compositing, FFmpeg encoding.
Scene objects are independent raster layers; never fetch external media."""
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageChops
from functools import lru_cache
from pathlib import Path
import math
import os
import random
import subprocess

RESAMPLE = Image.Resampling.LANCZOS
PALETTES = {
    "paper-archive": dict(paper="#e9deca", ink="#2a302c", accent="#a94831", sky="#769eab", dark="#263e3e", pale="#f7efde", muted="#b1a58d"),
    "paper-editorial": dict(paper="#eeeae0", ink="#19181b", accent="#c31c3c", sky="#dbd2c5", dark="#1b191c", pale="#fffaf0", muted="#bbb5aa"),
    "paper-dossier": dict(paper="#213337", ink="#ebe4d1", accent="#e2ad60", sky="#263f42", dark="#152324", pale="#ded0b4", muted="#6c8986"),
}
def ease(x):
    x=max(0,min(1,x))
    return 1-(1-x)**3
def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def lerp(a,b,t): return a+(b-a)*t
def color(c):
    if isinstance(c,tuple): return c
    return tuple(int(c[i:i+2],16) for i in (1,3,5))

def font_candidates(face):
    wd=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    candidates={
        "serif":[wd/"georgiab.ttf",Path("/System/Library/Fonts/Supplemental/Georgia Bold.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")],
        "sans":[wd/"arial.ttf",Path("/System/Library/Fonts/Supplemental/Arial.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")],
        "bold":[wd/"arialbd.ttf",Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")],
        "condensed":[wd/"impact.ttf",Path("/System/Library/Fonts/Supplemental/Impact.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf")],
        "mono":[wd/"consola.ttf",Path("/System/Library/Fonts/Menlo.ttc"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")],
    }
    return candidates[face]
@lru_cache(maxsize=128)
def font(face,size):
    for f in font_candidates(face):
        if f.is_file(): return ImageFont.truetype(str(f),size)
    # Pillow's scalable default does not have comprehensive Cyrillic glyph coverage.
    raise ValueError("Install a Unicode serif/sans font (Arial/Georgia or DejaVu Sans/Serif).")

class Cinema:
    def __init__(self, template, scene, assets, width=720):
        self.template=template; self.scene=scene; self.assets=assets
        self.w=width; self.h=width*16//9; self.s=width/720
        self.p=PALETTES[template]
        self.kind=scene["kind"]; self.ids=scene["objects"]
        self.bg=self.make_background()
        self._textures={}
        self.illustrations={}
        for asset in dict.fromkeys(self.ids):
            with Image.open(assets[asset]) as im:
                if im.width*im.height>20_000_000: raise ValueError("Artwork exceeds 20 megapixels.")
                a=ImageOps.exif_transpose(im).convert("RGBA")
                a.thumbnail((1800,1800), RESAMPLE)
                self.illustrations[asset]=a
        self._sprite_cache={}

    def q(self,x): return round(x*self.s)
    def box(self,x0,y0,x1,y1): return tuple(self.q(v) for v in (x0,y0,x1,y1))
    def line(self,img,points,fill,width=1):
        ImageDraw.Draw(img).line([(self.q(x),self.q(y)) for x,y in points],fill=fill,width=max(1,self.q(width)),joint="curve")
    def ellipse(self,img,box,fill=None,outline=None,width=1):
        ImageDraw.Draw(img).ellipse(self.box(*box),fill=fill,outline=outline,width=max(1,self.q(width)))
    def rect(self,img,box,fill=None,outline=None,width=1):
        ImageDraw.Draw(img).rectangle(self.box(*box),fill=fill,outline=outline,width=max(1,self.q(width)))
    def label(self,img,text,x,y,size=21,face="mono",fill=None,max_width=600,anchor="left"):
        if not text:return y
        fill=fill or self.p["ink"]
        size=int(size)
        # Fit by wrapping to no more than 3 lines; preserve intentional line breaks.
        draw=ImageDraw.Draw(img)
        while True:
            f=font(face,max(8,self.q(size)))
            lines=[]
            for part in text.splitlines():
                line=""
                for word in part.split():
                    test=(line+" "+word).strip()
                    if line and draw.textlength(test,font=f)>self.q(max_width):
                        lines.append(line);line=word
                    else:line=test
                lines.append(line)
            maxline=max((draw.textlength(l,font=f) for l in lines),default=0)
            if (len(lines)<=3 and maxline<=self.q(max_width)) or size<=16:break
            size-=2
        pitch=size*1.06
        for i,l in enumerate(lines):
            x0=self.q(x)
            if anchor=="center":x0-=round(draw.textlength(l,font=f)/2)
            elif anchor=="right":x0-=round(draw.textlength(l,font=f))
            bb=draw.textbbox((0,0),l,font=f)
            draw.text((x0,self.q(y+i*pitch)-bb[1]),l,font=f,fill=fill)
        return y+len(lines)*pitch

    def make_background(self):
        p=self.p
        # Stable textured cotton paper, not a flat solid card.
        r=random.Random(1206)
        amb=Image.new("L",(180,320))
        amb.putdata([max(0,min(255,round(r.gauss(132,21)))) for _ in range(180*320)])
        amb=amb.resize((self.w,self.h),RESAMPLE)
        grain=Image.new("L",(self.w,self.h))
        grain.putdata([r.randrange(104,153) for _ in range(self.w*self.h)])
        tex=Image.blend(amb,grain,.43)
        base=color(p["paper"])
        dark=tuple(max(0,v-23) for v in base); light=tuple(min(255,v+17) for v in base)
        im=ImageOps.colorize(tex,dark,light).convert("RGBA")
        d=ImageDraw.Draw(im)
        if self.template=="paper-dossier":
            for x in range(25,720,45):self.line(im,[(x,0),(x,1280)],"#31474b")
            for y in range(20,1280,45):self.line(im,[(0,y),(720,y)],"#31474b")
            for k in range(7):
                points=[(x,360+k*84+22*math.sin(x/93+k)+14*math.sin(x/45+.8*k)) for x in range(-5,750,8)]
                self.line(im,points,"#3c5657",1)
        elif self.template=="paper-archive":
            # Thin irregular ruled lines and restrained print speckling.
            for y in [62,1118,1198]:
                self.line(im,[(44,y),(676,y)],p["muted"])
            for _ in range(360):
                x=r.randrange(self.w);y=r.randrange(self.h);v=r.choice([(112,94,70,42),(255,255,246,65)])
                d.point((x,y),v)
            im=Image.alpha_composite(Image.new("RGBA",im.size,p["paper"]),im)
        else:
            for x in [36,684]:self.line(im,[(x,48),(x,1220)],"#d0c9bb",1)
            for y in [82,1174]:self.line(im,[(36,y),(684,y)],"#ccc4b5",1)
        return im


    def polygon(self,img,points,fill):
        ImageDraw.Draw(img).polygon([(self.q(x),self.q(y)) for x,y in points],fill=fill)

    def torn(self,img,top,bottom,fill,seed):
        rng=random.Random(seed)
        pts=[(x,top+rng.uniform(-12,12)) for x in range(-30,751,13)]
        pts += [(x,bottom+rng.uniform(-8,8)) for x in range(750,-31,-13)]
        mask=Image.new("L",img.size,0)
        ImageDraw.Draw(mask).polygon([(self.q(x),self.q(y)) for x,y in pts],fill=255)
        if fill not in self._textures:
            shade=color(fill)
            gray=ImageOps.autocontrast(ImageOps.grayscale(self.bg),cutoff=2)
            self._textures[fill]=ImageOps.colorize(gray,tuple(max(0,x-13) for x in shade),tuple(min(255,x+13) for x in shade)).convert("RGBA")
        img.paste(self._textures[fill],(0,0),mask)

    def pin(self,img,x,y,col):
        self.ellipse(img,(x-9,y-6,x+9,y+13),"#796e61")
        self.ellipse(img,(x-9,y-9,x+9,y+9),col)
        self.ellipse(img,(x-3,y-5,x+1,y-1),"#f4e5d1")

    def dash(self,img,points,amount,col,thick=3):
        length=max(0,min(len(points)-1,round(amount*(len(points)-1))))
        for i in range(0,length,3):
            j=min(i+1,length)
            self.line(img,[points[i],points[j]],col,thick)
        if length>1:
            x,y=points[length];self.ellipse(img,(x-5,y-5,x+5,y+5),col)

    def paper_card(self,img,x,y,w,h,angle=0):
        # Hand-cut edge, drop shadow, and separate layer card.
        card=Image.new("RGBA",(self.q(w+28),self.q(h+28)),(0,0,0,0))
        d=ImageDraw.Draw(card)
        d.rectangle(self.box(15,17,w+20,h+22),fill=(0,0,0,45))
        d.rectangle(self.box(6,5,w+6,h+5),fill="#e3d9c3")
        d.rectangle(self.box(13,12,w-1,h-2),fill="#f6edda")
        card=card.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        img.alpha_composite(card,(self.q(x)-card.width//2,self.q(y)-card.height//2))

    def sprite(self,img,asset,x,y,width,height,angle=0,alpha=1,t=0,outline=True,scale=1):
        if alpha<=0:return
        cache_key=(asset,outline)
        raw=self._sprite_cache.get(cache_key)
        cached=raw is not None
        if not cached:raw=self.illustrations[asset]
        if asset=="compass":
            raw=raw.copy()
            # Separate animated needle over the blank vintage dial.
            # This is illustrative movement, not a measured historical reading.
            draw=ImageDraw.Draw(raw)
            cx,cy=raw.width*.50,raw.height*.595
            turn=-.28+.67*smooth(t/.65)+.36*math.sin(t*3.6)*smooth(t/.4)+.08*math.sin(t*13)
            length=min(raw.size)*.27
            ux,uy=math.sin(turn),-math.cos(turn)
            vx,vy=-uy,ux
            top=(cx+length*ux,cy+length*uy);bottom=(cx-length*ux,cy-length*uy)
            side1=(cx+8*vx,cy+8*vy);side2=(cx-8*vx,cy-8*vy)
            draw.polygon([top,side1,side2],fill="#a62824")
            draw.polygon([bottom,side1,side2],fill="#38444b")
            draw.ellipse((cx-4,cy-4,cx+4,cy+4),fill="#edc47b",outline="#514739")
        if not cached and self.template=="paper-editorial" and asset!="compass":
            # Retain the alpha channel, editorial grayscale photographic treatment.
            mask=raw.getchannel("A")
            grey=ImageOps.autocontrast(ImageOps.grayscale(raw),cutoff=1)
            raw=ImageOps.colorize(grey,"#171619","#eae7dc").convert("RGBA")
            raw.putalpha(mask)
        # Add outline independently from the illustration and soft offset shadow.
        if not cached and outline:
            raw=ImageOps.expand(raw,8,fill=(0,0,0,0))
            mask=raw.getchannel("A")
            out=Image.new("RGBA",raw.size,"#f4edda")
            out.putalpha(mask.filter(ImageFilter.MaxFilter(9)))
            out.alpha_composite(raw);raw=out
        if not cached and asset!="compass":self._sprite_cache[cache_key]=raw
        ratio=min(self.q(width)/raw.width,self.q(height)/raw.height)*scale
        raw=raw.resize((max(1,round(raw.width*ratio)),max(1,round(raw.height*ratio))),RESAMPLE)
        if angle:raw=raw.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        if alpha<.999:
            raw.putalpha(raw.getchannel("A").point(lambda v:round(v*alpha)))
        left=self.q(x)-raw.width//2;top=self.q(y)-raw.height//2
        shadow=Image.new("RGBA",raw.size,(11,11,14,255))
        shadow.putalpha(raw.getchannel("A").filter(ImageFilter.GaussianBlur(max(1,self.q(3)))).point(lambda z:round(z*.30)))
        img.alpha_composite(shadow,(left+self.q(7),top+self.q(10)))
        img.alpha_composite(raw,(left,top))

    def reveal(self,img,key,x,y,w,h,t,index=0,angle=0,outline=True,scale=1):
        if key in self.scene.get("motion",{}):
            spec=self.scene["motion"][key];local=t-spec["enter"]
            if local<0:return
            p=ease(local/spec["ease"])
            delta=1-p; dx=dy=0; size=1
            if spec["entrance"]=="rise":dy=95*delta
            elif spec["entrance"]=="left":dx=-175*delta
            elif spec["entrance"]=="right":dx=175*delta
            elif spec["entrance"]=="drop":dy=-100*delta
            elif spec["entrance"]=="zoom":size=.65+.35*p
            else:p=1
            u=max(0,min(1,local/max(.1,self.duration-spec["enter"])))
            if spec["move"]=="pan-left":dx-=82*u
            elif spec["move"]=="pan-right":dx+=82*u
            elif spec["move"]=="push":size*=1+.19*smooth(u)
            elif spec["move"]=="pull":size*=1.17-.17*smooth(u)
            elif spec["move"]=="tilt":angle+=8*(2*smooth(u)-1)
            elif spec["move"]=="float":dy+=12*math.sin(local*1.5)
            if spec["emphasis"] is not None:
                size*=1+.14*math.exp(-((t-spec["emphasis"])/.29)**2)
            self.sprite(img,key,x+dx,y+dy,w,h,angle=angle,alpha=p,t=local,outline=outline,scale=scale*size)
            return
        p=ease((t-.22*index)/.52)
        # Motion starts outside the resting position, with staggered, independent depth.
        drift=math.sin(t*.85+index*1.2)*(11+7*index)
        self.sprite(img,key,x+drift+(-1 if index%2==0 else 1)*55*(1-p),y+67*(1-p),w,h,
                    angle+(1-p)*(-9 if index%2==0 else 9),.25+.75*p,t,outline,scale*(.85+.15*p))

    def heading(self,img,t,ink=None,accent=None,face="serif",top=150,size=83):
        s=self.scene; p=self.p
        ink=ink or p["ink"];accent=accent or p["accent"]
        y=top+round(15*(1-ease(t/.32)))
        if s["eyebrow"]:
            self.line(img,[(50,106),(104,106)],accent,5)
            self.label(img,s["eyebrow"],121,95,21,"mono",accent,550)
        # Fast masked headline entry, then stable, readable typography.
        if s["headline"]:
            layer=Image.new("RGBA",img.size,(0,0,0,0))
            end_y=self.label(layer,s["headline"],48,y,size,face,ink,624)
            if t<.28:
                x_offset=self.q(25*(1-ease(t/.28)))
                reveal_height=max(1,self.q((end_y-y+12)*(.40+.60*ease(t/.23))))
                area=layer.crop((0,self.q(y)-2,self.w,min(self.h,self.q(y)-2+reveal_height)))
                img.alpha_composite(area,(x_offset,self.q(y)-2))
            else:img.alpha_composite(layer)
        if s["detail"]: self.label(img,s["detail"],50,1134,22,"sans",ink,620)
        self.line(img,[(50,1108),(670,1108)],accent,2)

    def archive(self,img,t,u):
        s=self.scene;p=self.p;kind=self.kind
        # Blue landscape window assembled from torn sheets and foreground layers.
        if kind in ("landscape","route","timeline"):
            bleed=self.scene.get("layout")=="full-bleed"
            self.torn(img,-25 if bleed else 294,1059,p["sky"],20)
            if bleed:self.torn(img,69,295,p["pale"],25)
            self.torn(img,916,1126,"#b6a68d",87)
            if "cloud" in self.ids:
                self.sprite(img,"cloud",130+u*40,410,400,260,angle=-4,alpha=.88,t=t)
                self.sprite(img,"cloud",650-u*42,544,250,180,angle=7,alpha=.63,t=t)
            if "steppe" in self.ids:
                self.sprite(img,"steppe",363+u*33,895,825,435,angle=-2,t=t,outline=True,scale=1.06)
                self.torn(img,1023,1110,"#bdad92",39)
            if s["date"]:
                self.label(img,s["date"],360,331,174,"condensed",p["pale"],670,"center")
            foreground=[a for a in self.ids if a not in {"cloud","steppe"}]
            if kind=="route":
                # Dynamic route (conceptual trajectory; no invented GPS coordinates).
                points=[(70+580*v/39,792-225*v/39-55*math.sin(v/39*math.pi)) for v in range(40)]
                self.dash(img,points,smooth(t/1.35),p["pale"],4)
                for i,a in enumerate(foreground):
                    self.reveal(img,a,175+365*smooth(u),643-145*u,635,395,t,i,-10+10*u,scale=1+.08*u)
            else:
                for i,a in enumerate(foreground):
                    if len(foreground)==1:
                        x,y,w,h=360,800,644,565
                    elif i==0:
                        x,y,w,h=270+25*u,760,560,552
                    else:x,y,w,h=530-i*18,865+25*(i-1),340,520
                    self.reveal(img,a,x,y,w,h,t,i,(-3 if not i else 4),scale=1+u*.09)
        elif kind=="artifact":
            self.torn(img,340,1013,"#c8bcaa",14)
            self.ellipse(img,(110,361,610,861),"#9aabac")
            for i in range(3):
                self.ellipse(img,(86-i*11,337-i*11,634+i*11,885+i*11),None,p["muted"],1)
            self.reveal(img,self.ids[0],360,669,570,645,t,0,-4,scale=.98+.13*u)
            for i,a in enumerate(self.ids[1:]):
                self.reveal(img,a,128+462*(i%2),842,220,220,t,i+1,7)
            # Graphic pointer is restrained; it marks the object, not a fabricated observation.
            self.line(img,[(540,565),(617,498),(659,498)],p["accent"],3)
            self.ellipse(img,(532,557,548,573),p["accent"])
        elif kind in ("evidence","comparison","collage"):
            self.torn(img,365,1028,"#adbdba",4)
            self.paper_card(img,266,658,360,508,-8)
            self.paper_card(img,481,730,346,432,7)
            for i,a in enumerate(self.ids):
                if len(self.ids)==1:
                    args=(360,695,540,640)
                elif i==0:args=(240,658,370,570)
                elif i==1:args=(500,726,380,390)
                else:args=(140+440*(i%2),922,235,216)
                self.reveal(img,a,*args,t,i,(-5 if i%2==0 else 7))
            self.pin(img,154,424,p["accent"]);self.pin(img,567,538,p["accent"])
        self.heading(img,t,size=77)

    def editorial(self,img,t,u):
        s=self.scene;p=self.p;kind=self.kind
        dark=kind in ("evidence","timeline","comparison")
        ink=p["pale"] if dark else p["ink"]; accent=p["accent"]
        if dark:
            # Keep texture, invert luminance into restrained charcoal paper.
            gray=ImageOps.grayscale(self.bg)
            im=ImageOps.colorize(gray,"#141316","#29262a").convert("RGBA")
            img.alpha_composite(im)
        if kind=="comparison":
            self.polygon(img,[(0,328),(720,460),(720,1000),(0,864)],p["paper"] if dark else p["dark"])
        radius=(330 if s.get("layout")=="full-bleed" else 245)+24*ease(t/.28)+8*math.sin(t*.9)
        center=(360,675)
        self.ellipse(img,(center[0]-radius,center[1]-radius,center[0]+radius,center[1]+radius),accent)
        if s["date"]:
            self.label(img,s["date"],360,342,176,"condensed",p["pale"] if dark else p["ink"],680,"center")
        # Motion geometry and cutout order deliberately differ from Archive Journey.
        ordered=sorted(self.ids,key=lambda a:0 if a=="steppe" else (1 if a=="cloud" else 2))
        fg=[a for a in ordered if a not in ("steppe","cloud")]
        for i,a in enumerate(ordered):
            if a=="cloud" and kind=="route":
                args=(585-u*95,421,285,200)
            elif a=="steppe":
                args=(360+u*20,890,758,330)
            elif kind=="route" and a==fg[0]:
                args=(195+u*300,648-100*u,617,398)
            elif kind in ("landscape","timeline") and a in fg:
                j=fg.index(a)
                args=(270,725,530,480) if j==0 else (544,843,320,400)
            elif kind=="comparison":
                args=(190+350*i,670,338,530) if i<2 else (360,875,260,210)
            elif i==0:args=(360,665,588,608) if len(self.ids)==1 else (280,666,455,573)
            elif i==1:args=(510,790,380,395)
            else:args=(115+465*(i%2),905,240,230)
            self.reveal(img,a,*args,t,i,(-8 if i%2==0 else 5),outline=True,scale=1+.035*u)
        for x,y in [(74,405),(648,924)]:
            self.line(img,[(x-17,y),(x+17,y)],ink,3);self.line(img,[(x,y-17),(x,y+17)],ink,3)
        self.heading(img,t,ink,"#ef7890" if dark else accent,"bold",top=149,size=83)

    def dossier(self,img,t,u):
        s=self.scene;p=self.p;kind=self.kind
        if s.get("layout")!="full-bleed":self.rect(img,(39,303,681,1083),None,p["muted"],2)
        for x in [42,676]:
            for y in [306,1080]:
                self.line(img,[(x-12,y),(x+12,y)],p["accent"],3)
                self.line(img,[(x,y-12),(x,y+12)],p["accent"],3)
        if s["date"]:
            self.label(img,s["date"],654,329,94,"condensed",p["accent"],290,"right")
        if kind=="route":
            trace=[(80+550*v/39,822-280*v/39-40*math.sin(v/7)) for v in range(40)]
            self.dash(img,trace,smooth(t/1.45),p["accent"],4)
        else:
            self.ellipse(img,(132,420,588,876),None,p["muted"],2)
            self.ellipse(img,(184,472,536,824),None,p["muted"],1)
            self.line(img,[(94,645),(628,645)],p["muted"],1)
            self.line(img,[(360,373),(360,951)],p["muted"],1)
        ordered=sorted(self.ids,key=lambda a:0 if a=="steppe" else (1 if a=="cloud" else 2))
        fg=[a for a in ordered if a not in ("steppe","cloud")]
        for i,a in enumerate(ordered):
            if a=="steppe":args=(360,930,638,307)
            elif a=="cloud":args=(516-u*85,495,310,220)
            elif kind=="route" and a==fg[0]:args=(205+u*275,695-105*u,540,342)
            elif kind in ("landscape","timeline") and a in fg:
                j=fg.index(a)
                args=(260,726,495,485) if j==0 else (536,848,314,402)
            elif i==0:args=(315,678,510,615) if len(self.ids)==1 else (240,653,384,528)
            elif i==1:args=(505,796,336,365)
            else:args=(120+490*(i%2),942,214,211)
            if kind in ("evidence","comparison") and i<2:
                self.paper_card(img,args[0],args[1],args[2]*.93,args[3]*.90,(-6 if i==0 else 7))
            self.reveal(img,a,*args,t,i,-4 if i%2==0 else 5,scale=1+.035*u)
        self.heading(img,t,p["ink"],p["accent"],"serif",top=147,size=73)

    def frame(self,t,duration):
        self.duration=duration
        u=max(0,min(1,t/max(.001,duration)))
        img=self.bg.copy()
        if self.template=="paper-archive":self.archive(img,t,u)
        elif self.template=="paper-editorial":self.editorial(img,t,u)
        else:self.dossier(img,t,u)
        # A textured sheet peels away at the scene boundary; never a long blank slide.
        transition=self.scene["transition"]
        if transition!="cut" and t<.19:
            v=ease(t/.19)
            if transition=="paper":
                edge=615-760*v
                rng=random.Random(83)
                pts=[(-50,-30)]+[(edge+rng.uniform(-12,13),y) for y in range(-30,1320,24)]+[(-50,1320)]
                self.polygon(img,pts,self.p["pale"])
            else:
                edge=1280-1460*v
                self.rect(img,(0,0,720,max(0,edge)),self.p["dark"])
        return img.convert("RGB")

def render_scene(path, template, scene, assets, width, fps):
    encode_composition(path,Cinema(template,scene,assets,width),scene,fps)

def encode_composition(path,comp,scene,fps):
    frames=scene["end_frame"]-scene["start_frame"];duration=frames/fps
    command=["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-n",
             "-f","rawvideo","-pix_fmt","rgb24","-s",f"{comp.w}x{comp.h}","-framerate",str(fps),"-i","-",
             "-an","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","-crf","18","-threads","2","-movflags","+faststart",str(path)]
    with subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
        try:
            for n in range(frames):
                proc.stdin.write(comp.frame(n/fps,duration).tobytes())
            proc.stdin.close()
            error=proc.stderr.read()
            if proc.wait()!=0:raise ValueError("Scene encoder failed: "+error.decode(errors="replace")[-1500:])
        except BaseException:
            if proc.poll() is None:proc.kill()
            proc.wait()
            raise
