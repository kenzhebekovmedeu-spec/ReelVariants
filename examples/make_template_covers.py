"""Generate cover sheets from the shipped, actually rendered animation examples.

Requires Pillow, fonts (Segoe UI or DejaVu Sans), FFmpeg/ffprobe for Studio
frames. No network, image generation, source-video import or audio processing.
"""
from pathlib import Path
import json
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]/"reelvariants"
MOTION=ROOT/"assets"/"motion3d"
PREVIEWS=ROOT/"assets"/"previews"
W,H=1280,800
FONT_CHOICES=[
    (Path("C:/Windows/Fonts/segoeui.ttf"),Path("C:/Windows/Fonts/segoeuib.ttf")),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
]
REG,BOLD=next((a,b) for a,b in FONT_CHOICES if a.is_file() and b.is_file())
MOTION_COPY={
    "camera-dolly-zoom": ("Camera movement","Vertigo perspective, stable subject","#aab3ff"),
    "code-3d-extrude": ("3D technology","A tilted, illuminated code slab","#8baeff"),
    "code-particle-assemble": ("3D technology","A particle cloud becomes readable code","#8baeff"),
    "gallery-tunnel": ("3D space","Camera flight through a geometric corridor","#ff9964"),
    "glass-hero": ("3D material","Rotating glass and refracted typography","#b0dbe6"),
    "transitions-3d": ("Perspective transition","A rotating card flip between scenes","#ff9964"),
    "cuboid-carousel": ("3D space","A sequence of solid cards turns in space","#e9c69a"),
    "orbit-card": ("3D product","A card turns toward changing light","#b0dbe6"),
    "three-orbiting-cards": ("3D space","Colored cards orbit and reveal depth","#b4a9ff"),
    "camera-rig-depth-stack": ("Perspective camera","Layered cards with parallax and depth","#b4a9ff"),
    "caption-camera-follow": ("Kinetic typography","Camera follows the spoken words","#f3d05f"),
    "caption-parallax-layers": ("Kinetic typography","Large editorial words move through depth","#ff8181"),
    "caption-particle-burst": ("Kinetic typography","Highlighted words with particle accents","#f3d05f"),
    "locked-nucleus-orbit": ("Interface motion","Orbiting labels circle a fixed core","#8adbc3"),
    "multi-device-splay": ("Interface motion","Layered mobile screens unfold","#a3c6ff"),
    "parallax-device-dive": ("Interface motion","Camera dives into a demo mobile dashboard","#a3c6ff"),
    "parallax-unzoom": ("Perspective transition","Pull back to reveal a larger mosaic","#ffc36a"),
    "perspective-marquee": ("Kinetic typography","Scrolling labels in perspective","#e0ddce"),
    "particle-text-dissolve": ("Kinetic typography","Text appears and disperses as particles","#8adbc3"),
    "glass-shard-title": ("3D material","Faceted glass fragments form a title","#d5a9e3"),
}
STUDIO={
    "paper-archive": ("Archive Journey","Paper Documentary","Layers of landscape, archives and animated objects","#8ecbe3",(.12,.4,.7)),
    "paper-editorial": ("Editorial Cutout","Paper Documentary","Bold editorial compositions and moving cutouts","#ff777d",(.12,.4,.7)),
    "paper-dossier": ("Field Dossier","Paper Documentary","Cartographic grids, evidence and annotations","#91c7ac",(.12,.4,.7)),
    "expert-interface": ("Expert Interface","Expert Motion","Animated interfaces, processes and devices","#c3ed87",(.12,.4,.85)),
    "kinetic-pulse": ("Kinetic Pulse","Kinetic Motion","Impact type, luminous 3D shapes and moving depth","#dcff62",(.15,.34,.95)),
    "lucid-voice": ("Lucid Voice Motion","Voiceover","Soft dimensional visuals with active-word captions","#5499f1",(.10,.71,.93)),
}

def font(size,bold=False):
    return ImageFont.truetype(str(BOLD if bold else REG),size)
def fit_font(draw, text, max_width, start=58, minimum=24, bold=True):
    for size in range(start,minimum-1,-1):
        f=font(size,bold)
        if draw.textlength(text,font=f)<=max_width:return f
    raise ValueError("Text too wide: "+text)
def text(draw,xy,s,size,color,bold=False):
    draw.text(xy,s,font=font(size,bold),fill=color,anchor="lt")
def frame(canvas, box, im, accent):
    d=ImageDraw.Draw(canvas)
    x,y,w,h=box
    d.rounded_rectangle((x-2,y-2,x+w+2,y+h+2),radius=3,fill="#3e4752")
    a=ImageOps.contain(im.convert("RGB"),(w,h),Image.Resampling.LANCZOS)
    d.rectangle((x,y,x+w-1,y+h-1),fill="#0a0b0e")
    canvas.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2))
    d.rectangle((x,y,x+3,y+h),fill=accent)
def label(d,x,y,value):
    text(d,(x,y),value,20,"#c0cad4")
def detail(im, portrait):
    # A clearly-labelled inspection crop of the actual frame. Full frames stay alongside.
    w,h=im.size
    if portrait:
        cw,ch=round(w*.88),round(h*.53)
    else: cw,ch=round(w*.56),round(h*.55)
    return im.crop(((w-cw)//2,(h-ch)//2,(w+cw)//2,(h+ch)//2))
def make_cover(out,title,genre,subtitle,accent,fmt,frames,kind):
    canvas=Image.new("RGB",(W,H),"#111923")
    d=ImageDraw.Draw(canvas)
    # Small color strip + a slate film-viewer shell; color belongs to the scene.
    d.rectangle((0,0,W,7),fill=accent)
    text(d,(44,30),"ReelVariants",24,"#e8edf2",True)
    d.text((W-44,32),f"{kind}  /  {fmt}",font=font(23,True),fill=accent,anchor="ra")
    d.text((44,76),title,font=fit_font(d,title,W-88),fill="#f6f4ec",anchor="lt")
    text(d,(46,150),subtitle,26,"#ccd4dc")
    d.line((44,190,W-44,190),fill="#344351",width=2)
    # Actual sampled frames. Avoid stretching or crop masquerading as full preview.
    if kind=="Studio template":
        for (im,t),x in zip(frames,(94,493,892)):
            frame(canvas,(x,218,294,523),im,accent)
            label(d,x,753,f"Frame at {t:.1f}s")
    elif fmt=="9:16":
        for (im,t),x in zip(frames,(44,344)):
            frame(canvas,(x,219,280,498),im,accent)
            label(d,x,735,f"Frame at {t:.1f}s")
        # Enlarged crop to help evaluate small on-screen UI and title detail.
        crop=detail(frames[-1][0],True)
        frame(canvas,(663,219,573,498),crop,accent)
        label(d,663,735,"Enlarged detail · same frame")
    else:
        # The full first scene takes the largest area; a second instant and detail reveal motion.
        im,t=frames[0]
        frame(canvas,(44,219,784,441),im,accent);label(d,44,680,f"Frame at {t:.1f}s")
        im2,t2=frames[-1]
        frame(canvas,(862,219,374,210),im2,accent);label(d,862,446,f"Frame at {t2:.1f}s")
        frame(canvas,(862,488,374,210),detail(im2,False),accent);label(d,862,716,"Detail crop")
    # Bottom edge for identity; all art is actual frame samples, not a promise of a whole edit.
    out.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(out,quality=92,optimize=True,subsampling=0)

def motion_covers():
    catalog=json.loads((MOTION/"catalog.json").read_text(encoding="utf8"))
    for r in catalog:
        ident=r["id"].removesuffix("-portrait")
        genre,subtitle,accent=MOTION_COPY[ident]
        fmt="9:16" if r["height"]>r["width"] else "16:9"
        frames=[]
        for x in r["cover_frames"]:
            with Image.open(MOTION/x["file"]) as im:frames.append((im.copy(),x["time"]))
        make_cover(MOTION/r["cover"],r["title"],genre,subtitle,accent,fmt,frames,"Motion insert")
def studio_covers(selected=None):
    for slug,(title,genre,subtitle,accent,positions) in STUDIO.items():
        if selected is not None and slug not in selected:continue
        p=PREVIEWS/(slug+".mp4")
        duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]))
        frames=[]
        with tempfile.TemporaryDirectory(prefix="rv-cover-") as tmp:
            for i,n in enumerate(positions):
                t=duration*n
                f=Path(tmp)/f"frame-{i}.jpg"
                subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-ss",str(t),"-i",str(p),"-frames:v","1","-q:v","2",str(f)],check=True)
                with Image.open(f) as im:frames.append((im.copy(),t))
        make_cover(PREVIEWS/"covers"/(slug+".jpg"),title,genre,subtitle,accent,"9:16",frames,"Studio template")

if __name__=="__main__":
    motion_covers()
    studio_covers()
    print("31 real-frame covers generated.")
