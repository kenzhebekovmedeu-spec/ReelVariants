"""Original 9:16 motion graphics. No web requests, font downloads, branded media or music."""
from PIL import Image, ImageDraw, ImageOps
import math
from functools import lru_cache
from paper_motion import font, ease, smooth, lerp

W,H=720,1280
INK="#101821"; WHITE="#f6f5ed"; MUTED="#96a8b4"; LIME="#c7f866"
VIOLET="#d6cdfc"; TEAL="#73e2cc"; DARK="#172634"


@lru_cache(maxsize=12)
def background(width,kind):
    h=width*16//9
    # A low-resolution procedural light field, resized once per composition.
    small=Image.new("RGB",(90,160))
    pixels=[]
    light=kind=="comparison"
    base=(233,235,226) if light else (12,20,30)
    tint=(248,248,238) if light else ((34,77,83) if kind=="interface" else (43,51,86))
    for y in range(160):
        for x in range(90):
            radial=max(0,1-math.hypot((x-58)/75,(y-88)/118))
            rad=radial**2
            pixels.append(tuple(round(lerp(a,b,rad)) for a,b in zip(base,tint)))
    small.putdata(pixels)
    return small.resize((width,h),Image.Resampling.BICUBIC)


class ExpertFrame:
    def __init__(self, scene, width, assets=None):
        self.sc=scene;self.w=width;self.h=width*16//9;self.scale=width/W
        self.kind=scene["kind"];self.light=self.kind=="comparison"
        self.bg=background(width,self.kind)
        self.art=[]
        for key in scene.get("objects",[]):
            with Image.open(assets[key]) as img:
                if img.width*img.height>20_000_000:raise ValueError("Expert illustration exceeds 20 megapixels.")
                art=ImageOps.exif_transpose(img).convert("RGB")
                art.thumbnail((1200,1200),Image.Resampling.LANCZOS)
                self.art.append(art)
    def item_progress(self,t,duration,i,delay):
        anchors=self.sc.get("reveal_at")
        if anchors is None:return self.progress(t,duration,delay)
        a=anchors[i];span=max(.09,min(.52,(duration-a)*.7))
        return ease((t-a)/span)
    def thumbnail(self,img,art,box,r=10):
        x,y,w,h=map(self.q,box)
        tile=ImageOps.fit(art,(w,h),Image.Resampling.LANCZOS)
        mask=Image.new("L",(w,h),0)
        ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=self.q(r),fill=255)
        img.paste(tile,(x,y),mask)
    def q(self,v):return round(v*self.scale)
    def box(self,coords):return tuple(self.q(v) for v in coords)
    def rect(self,d,box,fill,r=0,outline=None,width=1):
        box=self.box(box)
        if r:d.rounded_rectangle(box,self.q(r),fill,outline,width=max(1,self.q(width)))
        else:d.rectangle(box,fill,outline,width=max(1,self.q(width)))
    def line(self,d,points,fill,width=2):
        d.line([tuple(self.q(v) for v in p) for p in points],fill,width=max(1,self.q(width)),joint="curve")
    def ellipse(self,d,box,fill=None,outline=None,width=1):
        d.ellipse(self.box(box),fill,outline,width=max(1,self.q(width)))
    def poly(self,d,points,fill):
        d.polygon([tuple(self.q(v) for v in p) for p in points],fill)
    def text(self,d,text,x,y,size=34,fill=WHITE,maxw=580,face="bold",lines=2,align="left"):
        # Measured word wrapping in the actual output font, including Cyrillic.
        if not text:return y
        size=int(size)
        while True:
            f=font(face,max(7,self.q(size)))
            rows=[]
            for para in str(text).splitlines():
                row=""
                for word in para.split():
                    test=(row+" "+word).strip()
                    if row and d.textlength(test,font=f)>self.q(maxw):rows.append(row);row=word
                    else:row=test
                rows.append(row)
            fit=len(rows)<=lines and all(d.textlength(s,font=f)<=self.q(maxw) for s in rows)
            if fit or size<=11:break
            size-=2
        if not fit:raise ValueError("Text cannot fit the expert scene safely. Shorten the label.")
        for i,line in enumerate(rows):
            xx=self.q(x); yy=self.q(y+i*size*1.11)
            if align=="center":xx-=round(d.textlength(line,font=f)/2)
            offset=d.textbbox((0,0),line,font=f)[1]
            d.text((xx,yy-offset),line,font=f,fill=fill)
        return y+len(rows)*size*1.11
    def arrow(self,d,x,y,dy,color):
        if dy<4:return
        self.line(d,[(x,y),(x,y+dy)],color,4)
        if dy>13:self.line(d,[(x-10,y+dy-10),(x,y+dy),(x+10,y+dy-10)],color,4)
    def header(self,d,t):
        fg=INK if self.light else WHITE
        muted="#516263" if self.light else MUTED
        self.line(d,[(62,96),(650,96)],"#b8c4b9" if self.light else "#3b5361",1)
        self.ellipse(d,(64,120,82,138),fill="#638438" if self.light else LIME)
        if self.sc["eyebrow"]:self.text(d,self.sc["eyebrow"],98,117,19,fill=muted,face="mono",maxw=550,lines=1)
        # Keep the topic visible from the opening, with a short decisive entrance.
        x=60+16*(1-ease(t/.32))
        self.text(d,self.sc["headline"],x,174,66,fill=fg,maxw=590,lines=2)
        if self.sc["detail"]:
            self.text(d,self.sc["detail"],62,1036,28,fill=muted,face="sans",maxw=585,lines=2)
    def progress(self,t,duration,delay=0):
        # All semantic elements reach their final state early enough to read.
        return ease((t-delay*duration)/max(.13,min(.52,duration*.30)))
    def workflow(self,d,t,D):
        items=self.sc["items"]; n=len(items)
        top=392; gap=(900-top)/(n-1)
        for i,label in enumerate(items):
            p=self.item_progress(t,D,i,i*.11)
            if p<=0:continue
            y=top+i*gap+(1-p)*42
            x=108+(1-p)*45
            if i:
                self.arrow(d,124,top+(i-1)*gap+103,max(0,gap-115)*p,LIME)
            # staggered connected nodes, not an unrelated caption stack
            self.rect(d,(x+8,y+8,650,y+105), "#08131d",18)
            self.rect(d,(x,y,636,y+96), "#24394a",18, "#52717d")
            self.ellipse(d,(x-40,y+20,x+18,y+78),LIME if i==n-1 else "#2f5366")
            self.text(d,f"{i+1:02d}",x-11,y+39,23,INK if i==n-1 else WHITE,face="mono",align="center",maxw=50,lines=1)
            self.text(d,label,x+40,y+22,33,maxw=636-x-64,lines=2)
            self.rect(d,(612,y+30,618,y+66),LIME,3)
    def interface(self,d,t,D):
        p=self.progress(t,D);y=354+(1-p)*54
        # Original stylized application chrome, not a real platform screenshot.
        self.rect(d,(78,y+18,666,y+572),"#08131c",27)
        self.rect(d,(58,y,648,y+552),"#edf1e9",26)
        self.rect(d,(58,y,648,y+78),"#d3ded5",26)
        self.rect(d,(58,y+48,648,y+78),"#d3ded5")
        for i,c in enumerate(("#87968b","#87968b","#648849")):self.ellipse(d,(85+i*23,y+30,98+i*23,y+43),c)
        self.rect(d,(553,y+31,610,y+42),"#9fb4a7",5)
        self.rect(d,(86,y+106,620,y+180),WHITE,14,"#a4b5a8",2)
        self.ellipse(d,(108,y+127,132,y+151),None,"#4a665b",3)
        self.line(d,[(127,y+147),(140,y+160)],"#4a665b",3)
        q=self.sc["query"];fraction=smooth((t-.04*D)/max(.1,.34*D));typed=q[:math.ceil(len(q)*fraction)]
        self.text(d,typed,155,y+125,29,INK,maxw=440,lines=1)
        items=self.sc["items"]
        for i,label in enumerate(items):
            k=self.item_progress(t,D,i,.25+i*.10)
            if k<=0:continue
            yy=y+205+i*92+(1-k)*22
            self.rect(d,(88,yy,616,yy+76),"#dce8d5" if i==0 else "#f8faf3",12,"#b9cbbc")
            self.rect(d,(106,yy+18,147,yy+58),LIME if i==0 else "#c3d5c9",9)
            self.line(d,[(116,yy+38),(124,yy+46),(137,yy+29)],"#2c463c",4)
            self.text(d,label,167,yy+20,29,INK,maxw=425,lines=2)
        # Pointer arrives at the selected object once the query resolves.
        k=smooth((t-.38*D)/max(.15,.27*D))
        if k>0:
            cx=lerp(630,553,k);cy=lerp(y+130,y+252,k)
            self.poly(d,[(cx,cy),(cx+12,cy+37),(cx+19,cy+23),(cx+35,cy+20)],"#101c23")
            self.line(d,[(cx,cy),(cx+12,cy+37),(cx+19,cy+23),(cx+35,cy+20),(cx,cy)],WHITE,2)
    def comparison(self,im,t,D):
        d=ImageDraw.Draw(im)
        items=self.sc["items"]
        for i,label in enumerate(items):
            p=self.item_progress(t,D,i,i*.19);y=372+i*282
            if p<=0:continue
            x=60+(1-p)*100*(-1 if i==0 else 1)
            color="#dee1d7" if i==0 else INK
            self.rect(d,(x+8,y+11,x+596,y+239),"#c8cfc4",24)
            self.rect(d,(x,y,x+596,y+228),color,24,"#a7b8a9" if i==0 else "#263e40",2)
            self.text(d,f"0{i+1}",x+32,y+27,28,"#65766a" if i==0 else LIME,face="mono",maxw=100,lines=1)
            self.text(d,label,x+32,y+75,52,INK if i==0 else WHITE,maxw=300 if self.art else 520,lines=2)
            if self.art:self.thumbnail(im,self.art[i],(x+350,y+28,216,168),15)
            if i==1 and not self.art:
                self.line(d,[(x+485,y+37),(x+548,y+37),(x+548,y+90)],LIME,5)
                self.line(d,[(x+535,y+75),(x+548,y+90),(x+561,y+75)],LIME,5)
        k=self.progress(t,D,.12)
        self.arrow(d,360,610,32*k,"#57765b")
    def metric(self,d,t,D):
        v=self.sc["value"]
        p=smooth(t/max(.20,D*.68))
        # Rings are a decorative reveal, never a fabricated data chart.
        cx,cy=360,665
        for r in (232,205,177):
            self.ellipse(d,(cx-r,cy-r,cx+r,cy+r),None,"#335566",1)
        self.ellipse(d,(cx-156,cy-156,cx+156,cy+156),"#172e3c","#4d7c86",2)
        for i in range(38):
            a=(i/38)*math.tau+t*.35
            rr=233 if i%4==0 else 224
            self.line(d,[(cx+rr*math.cos(a),cy+rr*math.sin(a)),(cx+244*math.cos(a),cy+244*math.sin(a))],"#719792" if i%4==0 else "#2e4e60",2)
        value=v*p
        digits=f"{value:,.0f}" if v.is_integer() else f"{value:,.2f}".rstrip("0").rstrip(".")
        if p>=1:digits=f"{v:,.0f}" if v.is_integer() else str(v)
        self.text(d,digits,360,572,146,LIME,maxw=535,lines=1,align="center")
        self.text(d,self.sc["unit"],360,746,38,WHITE,maxw=410,lines=1,align="center")
    def funnel(self,d,t,D):
        for i,label in enumerate(self.sc["items"]):
            p=self.item_progress(t,D,i,i*.14)
            if p<=0:continue
            y=366+i*203+(1-p)*68;w=580-i*118
            c=("#34526a", "#519e95", LIME)[i]
            self.poly(d,[(360-w/2,y),(360+w/2,y),(360+w/2-42,y+155),(360-w/2+42,y+155)],c)
            self.text(d,label,360,y+53,39,INK if i>0 else WHITE,maxw=w-115,lines=2,align="center")
            if i<2:self.arrow(d,360,y+158,34*p,"#8ab5b1")
    def device(self,im,t,D):
        # A dimensional device mockup, independently timed UI tiles, and a
        # foreground result that detaches from the screen. Local vector art.
        p=self.item_progress(t,D,0,0);k=self.item_progress(t,D,2,.35)
        layer=Image.new("RGBA",(self.q(440),self.q(720)),(0,0,0,0))
        d=ImageDraw.Draw(layer)
        self.rect(d,(46,28,413,704),"#0a1118",52,"#728793",3)
        self.rect(d,(24,10,390,686),"#253848",52,"#96a9ae",3)
        self.rect(d,(38,24,376,672),"#0d1922",40)
        self.rect(d,(146,42,260,61),"#071018",10)
        if p>0:self.text(d,self.sc["items"][0],62,95,36,WHITE,maxw=290,lines=2)
        # Three image tiles with different original geometric thumbnails.
        for i,c in enumerate(("#5d7e9d","#a7a4cb","#7a9c89")):
            f=self.progress(t,D,.08+i*.09);yy=212+i*110
            if f<=0:continue
            xx=61+(1-f)*50
            self.rect(d,(xx,yy,352,yy+88),"#253845",12)
            self.rect(d,(xx+10,yy+10,xx+114,yy+78),c,9)
            if self.art:self.thumbnail(layer,self.art[i],(xx+10,yy+10,104,68),9)
            else:self.poly(d,[(xx+49,yy+26),(xx+49,yy+63),(xx+79,yy+45)],WHITE)
            self.rect(d,(xx+131,yy+19,xx+263,yy+31),"#b5c8ce",5)
            self.rect(d,(xx+131,yy+43,xx+223,yy+51),"#688795",4)
        action=self.item_progress(t,D,1,.0)
        if action>0:
            self.rect(d,(65,579,350,634),LIME,15)
            self.text(d,self.sc["items"][1],207,593,25,INK,maxw=255,lines=1,align="center")
        rotated=layer.rotate(lerp(12,5,p),Image.Resampling.BICUBIC,expand=True)
        px=self.q(102-33*k);py=self.q(340+38*(1-p))
        im.paste(rotated,(px,py),rotated)
        d=ImageDraw.Draw(im)
        if k>0:
            x=lerp(245,274,k);y=lerp(760,683,k)
            self.rect(d,(x+12,y+16,664,y+153),"#0a141d",22)
            self.rect(d,(x,y,650,y+139),"#c7f866",22,"#d8fca8",2)
            self.ellipse(d,(x+22,y+29,x+82,y+89),INK)
            self.line(d,[(x+37,y+58),(x+48,y+69),(x+66,y+47)],LIME,5)
            self.text(d,self.sc["items"][2],x+100,y+39,35,INK,maxw=650-x-116,lines=2)

    def frame(self,t,duration):
        im=self.bg.copy();d=ImageDraw.Draw(im)
        # Restrained moving editorial field beneath the actual semantic animation.
        if not self.light:
            for x in range(40,700,40):
                for y in range(332,1000,40):
                    d.point((self.q(x),self.q(y)),"#355065")
        self.header(d,t)
        if self.kind in ("device","comparison"):getattr(self,self.kind)(im,t,duration)
        else:getattr(self,self.kind)(d,t,duration)
        self.line(d,[(62,1168),(650,1168)],"#bbc7b8" if self.light else "#355061",1)
        return im


def render_scene(path,scene,width,fps,assets=None):
    from paper_motion import encode_composition
    encode_composition(path,ExpertFrame(scene,width,assets),scene,fps)
