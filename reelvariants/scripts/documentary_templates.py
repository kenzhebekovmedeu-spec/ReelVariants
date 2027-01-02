"""Selectable, actually rendered documentary templates and local scene validation."""
from pathlib import Path
import argparse
import html
import json
import math
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "plane": ("Vintage aircraft", "aviation travel discovery 1940s"),
    "compass": ("Antique compass (blank movable needle)", "navigation discovery direction"),
    "ore": ("Mineral / iron ore specimen", "geology mining material"),
    "cloud": ("Engraved cloud", "sky atmosphere foreground"),
    "geologist": ("Field geologist", "geology science exploration"),
    "tents": ("Canvas field camp", "settlement construction expedition"),
    "mine": ("Industrial headframe and plant", "industry mining construction"),
    "town": ("Mid-century masonry housing", "town city settlement"),
    "excavator": ("Vintage excavator", "industry construction mining"),
    "surveyor": ("Field surveyor with tripod", "surveying geography measurement"),
    "steppe": ("Open steppe landscape", "terrain landscape horizon"),
    "notebook": ("Field notebook", "notes evidence archive research"),
    "clock": ("Analog clock", "time deadline rhythm"),
    "camera": ("Vintage camera", "photography creativity filming"),
    "magnifier": ("Magnifying glass", "research search investigation"),
    "eye": ("Human eye cutout", "attention perception observation"),
    "phone": ("Blank-screen phone", "mobile social media product"),
    "computer": ("Blank-screen computer", "technology software work"),
    "book": ("Open blank book", "learning research knowledge"),
    "bulb": ("Glass light bulb", "ideas discovery invention"),
    "papers": ("Clipped blank papers", "documents evidence writing"),
    "globe": ("Illustrative globe", "geography world travel"),
    "headphones": ("Over-ear headphones", "audio podcast listening"),
    "hand": ("Open hand cutout", "presenting action people"),
}
TEMPLATES = {
    "paper-archive": {
        "title": "Archive Journey", "ru": "Архивное путешествие",
        "description": "Layered landscape, archival cutouts, moving camera, blue sky and warm paper.",
        "ru_description": "Пейзажная глубина, вырезки, движение камеры, бумажные переходы.",
        "best_for": ["history", "story", "travel", "documentary"],
    },
    "paper-editorial": {
        "title": "Editorial Cutout", "ru": "Редакционный коллаж",
        "description": "Bold editorial typography, large isolated photographic cutouts and emphatic montage.",
        "ru_description": "Крупная типографика, вырезанные предметы, контрастный и быстрый монтаж.",
        "best_for": ["history", "explainer", "talking-head", "documentary"],
    },
    "paper-dossier": {
        "title": "Field Dossier", "ru": "Полевое досье",
        "description": "Dark cartography, evidence cards, route traces and technical annotation.",
        "ru_description": "Тёмная картография, карточки улик, маршрут и технические пометки.",
        "best_for": ["history", "explainer", "tutorial", "documentary"],
    },
}
SCENES = {
    "landscape": "Wide layered landscape with separate near/far subjects and parallax.",
    "route": "Flying/traveling cutout and independently animated route trace.",
    "artifact": "Macro object reveal, with independently animated compass needle when applicable.",
    "evidence": "Evidence montage, staggered overlapping subjects and annotations.",
    "timeline": "Large date behind hero cutouts; chronological reveal.",
    "comparison": "Two distinct subjects enter a split visual comparison.",
    "collage": "General-purpose editorial montage of 1–4 independently moving subjects.",
}
ENTRANCES = ("rise","left","right","drop","zoom","cut")
MOVEMENTS = ("float","pan-left","pan-right","push","pull","tilt","still")
ID = re.compile(r"^[a-z][a-z0-9-]{0,47}$")

def catalog():
    rows = []
    from expert_templates import ID as expert_id, SPEC as expert_spec, KINDS as expert_kinds
    for slug, spec in {**TEMPLATES,expert_id:expert_spec}.items():
        preview = ROOT / "assets" / "previews" / (slug + ".mp4")
        poster = preview.with_suffix(".jpg")
        rows.append({"id": slug, "collection":"Expert Motion" if slug==expert_id else "Paper Documentary", "scene_kinds":list(expert_kinds) if slug==expert_id else list(SCENES), **spec, "preview": str(preview) if preview.is_file() else None,
                     "poster": str(poster) if poster.is_file() else None, "ready": preview.is_file() and poster.is_file()})
    return rows

def asset_catalog():
    return [{"id": k, "description": title, "tags": tags.split(),
             "path": str(ROOT / "assets" / "paper" / (k + ".png")),
             "origin": "Original illustrative artwork; not an archival photograph."}
            for k, (title, tags) in ASSETS.items()]

def finite(value, label):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{label} must be finite.")
    return float(value)

def short_text(value, label, limit, required=False):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()) or any(ord(c)<32 and c!="\n" for c in value):
        raise ValueError(f"{label}: provide text of at most {limit} characters.")
    return value.strip()

def load_assets(raw, base):
    result = {row["id"]: Path(row["path"]) for row in asset_catalog()}
    if any(not path.is_file() for path in result.values()):
        raise ValueError("Bundled paper artwork is missing. Install the entire skill directory.")
    if not isinstance(raw, dict) or len(raw) > 60:
        raise ValueError("custom_assets must map up to 60 IDs to local image paths.")
    for key, val in raw.items():
        if not isinstance(key, str) or not ID.fullmatch(key) or key in result:
            raise ValueError(f"Invalid or reserved custom asset ID: {key!r}")
        if not isinstance(val, str) or "://" in val:
            raise ValueError("Use an existing local PNG/JPEG/WebP or transparent cutout.")
        f = (base / val).resolve(strict=True)
        if not f.is_file() or f.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"} or f.stat().st_size > 25 * 1024 * 1024:
            raise ValueError(f"Invalid local asset: {key}")
        result[key] = f
    return result

def validate_scenes(raw, duration, assets, fps):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 40:
        raise ValueError("Provide 1–40 actual animated scenes; not empty title cards.")
    clean = []
    cursor = 0
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Every scene must be an object.")
        kind = item.get("kind")
        if kind not in SCENES:
            raise ValueError(f"Unknown scene kind: {kind}")
        a, b = finite(item.get("start"),"start"), finite(item.get("end"),"end")
        start, end = round(a*fps), round(b*fps)
        if a < 0 or b > duration + 0.001 or start < cursor or end-start < math.ceil(.65*fps):
            raise ValueError("Scenes must be ordered, nonoverlapping, >=0.65s and inside the final edit.")
        ids = item.get("objects")
        if not isinstance(ids, list) or not 1 <= len(ids) <= 4 or any(not isinstance(x,str) or x not in assets for x in ids):
            raise ValueError("Each scene requires 1–4 known, relevant asset IDs.")
        if kind == "comparison" and len(ids) < 2:
            raise ValueError("Comparison needs at least two independent subjects.")
        if kind == "route" and len(ids) < 2:
            raise ValueError("Route needs a traveling object and at least one background subject.")
        transition = item.get("transition", "cut")
        if transition not in ("cut", "paper", "slide"):
            raise ValueError("Transition must be cut, paper or slide.")
        layout=item.get("layout","paper")
        if layout not in ("paper","full-bleed"):
            raise ValueError("Layout must be paper or full-bleed.")
        motion=item.get("motion",{})
        if not isinstance(motion,dict) or any(key not in ids or not isinstance(value,dict) for key,value in motion.items()):
            raise ValueError("Motion must map the scene's object IDs to motion options.")
        movement={}
        for key, options in motion.items():
            enter=finite(options.get("enter",0),"motion.enter")
            span=finite(options.get("ease",.50),"motion.ease")
            entrance=options.get("entrance","rise")
            move=options.get("move","float")
            emphasis=options.get("emphasis")
            if entrance not in ENTRANCES or move not in MOVEMENTS or not 0<=enter<=b-a-.1 or not .08<=span<=1.5:
                raise ValueError("Invalid object timing, entrance or movement.")
            if emphasis is not None:
                emphasis=finite(emphasis,"motion.emphasis")
                if not enter<=emphasis<=b-a:raise ValueError("Object emphasis must occur on the scene timeline after its entrance.")
            movement[key]={"enter":enter,"ease":span,"entrance":entrance,"move":move,"emphasis":emphasis}
        clean.append({"kind":kind, "start":start/fps, "end":end/fps, "start_frame":start, "end_frame":end,
                      "objects":ids, "headline":short_text(item.get("headline",""),"headline",72),
                      "eyebrow":short_text(item.get("eyebrow",""),"eyebrow",36),
                      "detail":short_text(item.get("detail",""),"detail",100),
                      "date":short_text(item.get("date",""),"date",18),
                      "transition":transition,"layout":layout,"motion":movement})
        cursor = end
    return clean

def make_gallery(folder, category=None, lang="en"):
    rows = catalog()
    if category:
        rows.sort(key=lambda r: category.casefold() not in r["best_for"])
    if not all(r["ready"] for r in rows):
        raise ValueError("A real rendered preview is missing. Do not advertise an unverified template.")
    folder.mkdir(parents=True, exist_ok=True)
    names = [Path(row[key]).name for row in rows for key in ("preview","poster")] + ["index.html"]
    if any((folder / n).exists() for n in names) or (folder/"art").exists():
        raise ValueError("Choose a new gallery folder.")
    cards=[]
    ru=lang=="ru"
    for row in rows:
        for key in ("preview","poster"):
            shutil.copyfile(row[key], folder / Path(row[key]).name)
        title = row["ru" if ru else "title"]
        desc = row["ru_description" if ru else "description"]
        cards.append(f'<article><video controls playsinline preload="metadata" poster="{Path(row["poster"]).name}" src="{Path(row["preview"]).name}"></video><section><p class="eyebrow">{html.escape(row["collection"].upper())} / {len(cards)+1:02}</p><h2>{html.escape(title)}</h2><p>{html.escape(desc)}</p><button data-id="{row["id"]}">{html.escape(row["id"])}</button></section></article>')
    heading = "Выбери стиль монтажа" if ru else "Choose your edit"
    subtitle = "Реальные демо движка. Нажми на идентификатор, чтобы скопировать его в чат." if ru else "Actual engine previews. Click a template ID to copy it into your agent chat."
    art_dir=folder/"art";art_dir.mkdir()
    art_cards=[]
    for item in asset_catalog():
        filename=item["id"]+".png"
        shutil.copyfile(item["path"],art_dir/filename)
        art_cards.append(f'<figure><img loading="lazy" src="art/{filename}" alt="{html.escape(item["description"])}"><figcaption>{html.escape(item["id"])}</figcaption></figure>')
    assets_heading="Библиотека из 24 готовых вырезок" if ru else "Browse the 24 included cutouts"
    assets_note="Скилл выбирает подходящие объекты сам. Это оригинальные иллюстрации, не архивные фотографии." if ru else "The agent picks relevant objects automatically. These are original illustrations, not archive photos."
    page = f"""<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ReelVariants — {heading}</title>
<style>*,*:before,*:after{{box-sizing:border-box}}body{{background:#171a1a;color:#f0ece2;font:16px system-ui;margin:0;padding:36px;max-width:1300px;margin:auto}}h1{{font:54px Georgia,serif;letter-spacing:-2px;margin:18px 0}}.eyebrow{{font:12px system-ui;letter-spacing:2px;color:#c59d70}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:22px;margin-top:32px}}article{{background:#252a29;border:1px solid #464c48;border-radius:9px;overflow:hidden}}video{{width:100%;background:#141716;aspect-ratio:9/16;object-fit:contain;max-height:550px}}section{{padding:20px}}h2{{font:29px Georgia,serif;margin:8px 0}}p{{line-height:1.5;color:#e0dbd0}}button{{background:#d9bd97;color:#171a1a;border:0;padding:12px;cursor:pointer;border-radius:4px;font:14px monospace}}button:focus-visible{{outline:3px solid white}}@media(max-width:600px){{body{{padding:20px}}h1{{font-size:39px}}}}</style>
<style>details{{margin-top:35px;padding:20px;background:#252a29;border:1px solid #464c48;border-radius:9px}}summary{{cursor:pointer;font-weight:600}}.assets{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:14px;margin-top:16px}}figure{{margin:0;padding:9px;background:#ddceb5;color:#1b191c;border-radius:5px;text-align:center}}figure img{{width:100%;height:130px;object-fit:contain}}figcaption{{font:13px monospace;overflow-wrap:anywhere}}</style>
<header><p class="eyebrow">REELVARIANTS / STUDIO COLLECTIONS</p><h1>{heading}</h1><p>{subtitle}</p></header><main>{''.join(cards)}</main><details><summary>{assets_heading}</summary><p>{assets_note}</p><div class="assets">{''.join(art_cards)}</div></details>
<script>for(const b of document.querySelectorAll('button'))b.addEventListener('click',async()=>{{try{{await navigator.clipboard.writeText(b.dataset.id);b.textContent='✓ '+b.dataset.id}}catch(e){{b.textContent=b.dataset.id;}}}});</script></html>"""
    (folder/"index.html").write_text(page,encoding="utf8")
    return folder/"index.html"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets",action="store_true",help="List reusable illustrated subjects.")
    p.add_argument("--gallery",type=Path,help="Copy actual preview videos into a local HTML selection gallery.")
    p.add_argument("--category",help="Sort recommended templates first.")
    p.add_argument("--lang",choices=["en","ru"],default="en")
    a=p.parse_args()
    if a.gallery:
        print(make_gallery(a.gallery.resolve(),a.category,a.lang))
    else:
        print(json.dumps(asset_catalog() if a.assets else catalog(),ensure_ascii=True,indent=2))
if __name__=="__main__":
    main()
