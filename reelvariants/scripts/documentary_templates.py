"""Selectable, actually rendered documentary templates and local scene validation."""
from pathlib import Path
import argparse
import json
import math
import re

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
    from kinetic_templates import ID as kinetic_id, SPEC as kinetic_spec, KINDS as kinetic_kinds
    from voice_templates import ID as voice_id, SPEC as voice_spec, KINDS as voice_kinds
    styles={voice_id:voice_spec,kinetic_id:kinetic_spec,expert_id:expert_spec,**TEMPLATES}
    families={voice_id:("Lucid Voice Motion",voice_kinds),expert_id:("Expert Motion",expert_kinds),kinetic_id:("Kinetic Motion",kinetic_kinds)}
    for slug, spec in styles.items():
        preview = ROOT / "assets" / "previews" / (slug + ".mp4")
        poster = preview.with_suffix(".jpg")
        cover = preview.parent / "covers" / (slug + ".jpg")
        family,kinds=families.get(slug,("Paper Documentary",SCENES))
        rows.append({"id": slug, "collection":family, "scene_kinds":list(kinds), **spec, "preview": str(preview) if preview.is_file() else None,
                     "poster": str(poster) if poster.is_file() else None, "cover": str(cover) if cover.is_file() else None, "ready": preview.is_file() and poster.is_file() and cover.is_file()})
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
    from template_gallery import build_gallery
    from motion3d import rows as motion_rows
    choices=catalog()
    if category:
        choices.sort(key=lambda row: category.casefold() not in row["best_for"])
    return build_gallery(folder,choices,asset_catalog(),motion_rows(),lang)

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
