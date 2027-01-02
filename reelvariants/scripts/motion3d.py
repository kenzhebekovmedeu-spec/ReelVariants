#!/usr/bin/env python3
"""Install the optional reviewed HyperFrames 3D Motion library.

No source video, soundtrack, API key, paid service or npm install is required.
The core ReelVariants Studio remains independent of this optional bundle.
"""
import argparse
import hashlib
import html
import json
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

BUNDLE=Path(__file__).resolve().parents[1]/"assets"/"motion3d"
LIMIT=12*1024*1024
PIN="dd3cad82e8b3625393120dd23892e1a701e5acb1"


def safe_path(root,name):
    p=Path(name)
    if not isinstance(name,str) or p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise ValueError("Invalid manifest path.")
    dest=(root/name).resolve()
    if not dest.is_relative_to(root.resolve()):raise ValueError("Path outside pack.")
    return dest


def sha(data):return hashlib.sha256(data).hexdigest()


def allowed(url):
    p=urlsplit(url)
    return (p.scheme=="https" and not p.username and not p.password and not p.port and not p.query and not p.fragment and (
        p.hostname=="raw.githubusercontent.com" and p.path.startswith(f"/heygen-com/hyperframes/{PIN}/registry/blocks/")
        or p.hostname=="cdn.jsdelivr.net" and p.path.startswith(("/npm/gsap@3.14.2/","/npm/gsap@3.15.0/","/npm/three@0.147.0/","/npm/three@0.184.0/","/npm/d3-delaunay@6.0.4/"))
        or p.hostname=="static.heygen.ai" and p.path.startswith("/hyperframes-oss/registry-assets/") and p.path.endswith(".png")
    ))


def derive(data,transform):
    if transform!="shard-portrait":raise ValueError("Unknown adaptation.")
    if data.count(b"1920/1080")!=3 or data.count(b"i.setSize(1920,1080,")!=1:raise ValueError("Unexpected source.")
    return data.replace(b"1920/1080",b"1080/1920").replace(b"i.setSize(1920,1080,",b"i.setSize(1080,1920,").replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")


def manifest():
    payload=json.loads((BUNDLE/"dependencies.json").read_text(encoding="utf8"))
    if payload["upstream_commit"]!=PIN:raise ValueError("Unexpected source version.")
    return payload["files"]


def rows(root=BUNDLE):
    return json.loads((root/"catalog.json").read_text(encoding="utf8"))


def obtain(item,root,cache):
    if "derive_from" in item:
        data=derive(safe_path(root,item["derive_from"]).read_bytes(),item["transform"])
    else:
        url=item["url"]
        if not allowed(url):raise ValueError("Unapproved dependency source.")
        cached=safe_path(cache,item["path"]) if cache else None
        if cached and cached.is_file() and cached.stat().st_size<=LIMIT and sha(cached.read_bytes())==item["sha256"]:
            data=cached.read_bytes()
        else:
            with urlopen(Request(url,headers={"User-Agent":"ReelVariants-Motion3D/1"}),timeout=60) as response:
                if not allowed(response.geturl()):raise ValueError("Dependency redirected outside pinned sources.")
                data=response.read(LIMIT+1)
    if len(data)>LIMIT or sha(data)!=item["sha256"]:raise ValueError("Dependency checksum mismatch: "+item["path"])
    return data


def gallery(root):
    catalog=rows(root);cards=[]
    for r in catalog:
        cover=html.escape(r["cover"],quote=True)
        title=html.escape(r["ru_title"]); kind=html.escape(r["kind"]); slug=html.escape(r["id"])
        desc=html.escape(r["ru_description"])
        cards.append(f'<article data-format="{r["width"]}x{r["height"]}" data-kind="{kind}"><a class="cover" href="{cover}" target="_blank" rel="noopener"><img src="{cover}" alt="{title}" loading="lazy"></a><section><b>{title}</b><p>{kind} · {r["width"]}×{r["height"]} · {r["duration"]:.1f}s</p><p>{desc}</p><code>{slug}</code><button data-id="{slug}">Смотреть анимацию</button></section></article>')
    data=json.dumps(catalog,ensure_ascii=False).replace("<","\\u003c")
    page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ReelVariants 3D Motion Library</title>
<style>*{box-sizing:border-box}body{margin:0;padding:32px;background:#111824;color:#ecf1f5;font:16px system-ui;max-width:1440px;margin:auto}h1{font-size:42px;letter-spacing:-1.5px;margin:8px 0}p{color:#acbac7;line-height:1.5}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}article{background:#202d3b;border:1px solid #34485c;border-radius:12px;overflow:hidden}section{padding:16px}button,select{background:#b9f47b;color:#14291e;border:none;padding:11px 14px;border-radius:7px;margin:6px 5px 6px 0;cursor:pointer;font:600 14px system-ui}code{display:block;color:#b9f47b;overflow-wrap:anywhere}b{font-size:20px}.cover{display:block}.cover img{display:block;width:100%;aspect-ratio:8/5;object-fit:contain;background:#111923}.cover:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid #b9f47b;outline-offset:2px}dialog{background:#182330;color:#fff;border:1px solid #40586b;border-radius:12px;width:min(95vw,1000px);padding:16px}dialog::backdrop{background:#000b}#screen{position:relative;width:100%;height:min(65vh,650px);background:#07090e;overflow:hidden}iframe{border:0;position:absolute;transform-origin:top left}input{width:75%}small{color:#b6c5d0}</style>
<header><small>REELVARIANTS / MOTION LAB</small><h1>3D Motion Library</h1><p>25 проверенных анимационных заготовок, включая 10 вертикальных. Два реальных кадра каждой сцены. Для живого просмотра запусти Open-3D-Gallery.cmd. Демонстрационные числа и слова заменяй своими.</p><label>Формат: <select id="filter"><option value="all">Все</option><option value="1080x1920">9:16</option><option value="1920x1080">16:9</option><option value="webgl">WebGL / Three.js</option></select></label></header>
<main>"""+''.join(cards)+"""</main><dialog id="modal"><button id="close">Закрыть</button><strong id="title"></strong><div id="screen"><iframe id="frame" sandbox="allow-scripts allow-same-origin"></iframe></div><button id="play">▶ / ❚❚</button><input id="seek" type="range" min="0" max="5" step=".02" value="0"><span id="time"></span></dialog>
<script>const C="""+data+""";const modal=document.querySelector('#modal'),frame=document.querySelector('#frame'),screen=document.querySelector('#screen'),seek=document.querySelector('#seek');let active=null,tl=null,playing=false,last=0;function fit(){if(!active)return;let s=Math.min(screen.clientWidth/active.width,screen.clientHeight/active.height);frame.style.width=active.width+'px';frame.style.height=active.height+'px';frame.style.transform='scale('+s+')';frame.style.left=(screen.clientWidth-active.width*s)/2+'px';frame.style.top=(screen.clientHeight-active.height*s)/2+'px';}window.addEventListener('resize',fit);function at(t){if(!tl)return;tl.pause();tl.totalTime(t,false);seek.value=t;document.querySelector('#time').textContent=t.toFixed(1)+'s';}function tick(now){if(playing&&tl){if(last&&now-last>33){let t=Number(seek.value)+(now-last)/1000;at(t>Number(seek.max)?0:t);last=now;}else if(!last)last=now;}requestAnimationFrame(tick);}requestAnimationFrame(tick);
document.querySelector('#filter').onchange=e=>document.querySelectorAll('article').forEach(a=>a.hidden=!(e.target.value==='all'||e.target.value===a.dataset.format||e.target.value==='webgl'&&a.dataset.kind.startsWith('WebGL')));
for(const b of document.querySelectorAll('button[data-id]'))b.onclick=()=>{if(location.protocol==='file:'){alert('Запусти Open-3D-Gallery.cmd в этой папке для проигрывания.');return;}active=C.find(x=>x.id===b.dataset.id);document.querySelector('#title').textContent=active.ru_title;modal.showModal();fit();tl=null;playing=false;frame.src=active.source;};
frame.onload=async()=>{if(!active||!modal.open)return;for(let i=0;i<80;i++){await new Promise(r=>setTimeout(r,150));try{let w=frame.contentWindow;let ts=Object.values(w.__timelines||{});if(ts.length){await Promise.race([Promise.all(Object.values(w.__hf?.buildReady||{})),new Promise(r=>setTimeout(r,9000))]);tl=ts[0];seek.max=Math.min(active.duration,tl.duration());at(0);playing=true;last=0;break;}}catch(e){}}};seek.oninput=()=>{playing=false;at(Number(seek.value));};document.querySelector('#play').onclick=()=>{playing=!playing;last=0;};document.querySelector('#close').onclick=()=>modal.close();modal.onclose=()=>{playing=false;active=null;tl=null;frame.src='about:blank';};</script></html>"""
    (root/"Gallery.html").write_text(page,encoding="utf8")


def install(target,cache=None):
    target=target.resolve()
    if target.exists():raise ValueError("Library already exists. Choose a new folder; no overwrite.")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rv-3d-install-",dir=target.parent) as temp:
        root=Path(temp)/"library"
        shutil.copytree(BUNDLE,root)
        # Derivatives depend on source bytes; process them after all original dependencies.
        for item in sorted(manifest(),key=lambda i:"derive_from" in i):
            p=safe_path(root,item["path"]);p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as f:f.write(obtain(item,root,cache))
        gallery(root)
        root.rename(target)
    return target


def verify(root, include_covers=True):
    root=root.resolve()
    for x in manifest():
        p=safe_path(root,x["path"])
        if not p.is_file() or sha(p.read_bytes())!=x["sha256"]:raise ValueError("Missing or mismatched file: "+x["path"])
    for r in rows():
        files=[r["source"],*[p["file"] for p in r["preview"]]]
        if include_covers:files += [r["cover"],*[p["file"] for p in r["cover_frames"]]]
        for rel in files:
            if not safe_path(root,rel).is_file():raise ValueError("Missing template or preview: "+rel)
    return len(rows())


def refresh_gallery(root):
    """Refresh generated preview assets of an installed, matching source pack."""
    root=root.resolve()
    if not root.is_dir():raise ValueError("Install the library before refreshing it.")
    verify(root,include_covers=False)
    old=rows(root);new=rows()
    if [(r["id"],r["source"]) for r in old]!=[(r["id"],r["source"]) for r in new]:
        raise ValueError("Different template catalog; choose a new install folder.")
    # Only bundled generated previews and metadata. Source HTML and deps stay untouched.
    for r in new:
        for rel in [r["cover"],*[x["file"] for x in r["cover_frames"]]]:
            src=safe_path(BUNDLE,rel);dest=safe_path(root,rel)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists() or dest.read_bytes()!=src.read_bytes():
                shutil.copyfile(src,dest)
    shutil.copyfile(BUNDLE/"catalog.json",root/"catalog.json")
    gallery(root)
    return verify(root)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--install",nargs="?",const=str(Path.home()/"Desktop/ReelVariants 3D Library"),type=Path)
    p.add_argument("--cache",type=Path,help="Optional pre-fetched exact dependency bytes.")
    p.add_argument("--verify",type=Path)
    p.add_argument("--refresh-gallery",type=Path,help="Refresh covers and Gallery.html in a matching installed pack.")
    a=p.parse_args()
    try:
        if a.install:
            out=install(a.install,a.cache); print(f"Installed {verify(out)} motion templates at {out}")
        elif a.refresh_gallery:print(f"Updated the picture gallery for {refresh_gallery(a.refresh_gallery)} motion templates.")
        elif a.verify:print(f"Verified {verify(a.verify)} motion templates.")
        else:print(json.dumps(rows(),ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError) as e:
        print("Motion3D:",e,file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
