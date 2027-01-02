"""Bundled, licensed, deterministic Latin/Russian/Kazakh typography."""
from pathlib import Path
import shutil
from functools import lru_cache

FONT_DIR=Path(__file__).resolve().parents[1]/"assets"/"fonts"
ROLES={
    "sans":"GolosText-Regular.ttf",
    "bold":"GolosText-Bold.ttf",
    "semibold":"GolosText-SemiBold.ttf",
    "condensed":"RobotoCondensed-Black.ttf",
    "condensed-bold":"RobotoCondensed-Bold.ttf",
    "serif":"NotoSerif-Bold.ttf",
    "serif-regular":"NotoSerif-Regular.ttf",
    "mono":"NotoSansMono-Regular.ttf",
    "neutral":"NotoSans-Regular.ttf",
    "neutral-bold":"NotoSans-Bold.ttf",
}
CAPTION_FAMILIES={"clean":"Golos Text","impact":"Roboto Condensed","editorial":"Noto Serif","neutral":"Noto Sans"}

def bundled_font(role):
    if role not in ROLES:raise ValueError("Unknown font role: "+str(role))
    p=FONT_DIR/ROLES[role]
    if not p.is_file():raise ValueError("The bundled font library is incomplete. Install the entire skill.")
    return p

@lru_cache(maxsize=160)
def get_font(role,size):
    from PIL import ImageFont
    return ImageFont.truetype(str(bundled_font(role)),max(8,int(size)))

def prepare_ass_fonts(render_dir):
    """Use a safe relative font directory so libass works on Windows and Linux."""
    target=Path(render_dir)/"rv-fonts"
    target.mkdir(exist_ok=True)
    for name in set(ROLES.values()):
        src=FONT_DIR/name
        if not src.is_file():raise ValueError("Missing bundled font: "+name)
        dest=target/name
        if not dest.is_file():shutil.copyfile(src,dest)
    return target.name
