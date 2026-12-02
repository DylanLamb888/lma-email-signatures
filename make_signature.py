#!/usr/bin/env python3
"""Make La Maison Ani email signatures from the Illustrator template.

Takes the clean template (`_template.png`, Raffy's design with an empty centre
panel), clears the flat centre panel and sets name / title / email /
phone(s) / restaurant address in ITC Caslon 224 at the sizes and positions
measured from the original. Writes "<LABEL> - EMAIL SIGNATURE.png" and ".pdf"
next to this script. The PNG is 960x280 px (twice the display size, so it
stays sharp on Retina screens) and shows at 480x140 in an email. Staff install
it from the signature site (made by make_site.py): the copy button
carries the 480x140 display size, so Outlook never shows it big. The PDF keeps
full resolution for print.

    python3 make_signature.py LABEL "Full Name" "Title" "email" "phone"

Phones are optional (zero, one or more). The two address lines always print,
directly under the last contact line. Rebuild the whole team with
`python3 make_all.py`.
"""
import sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "_template.png"
FONT = str(HERE / "fonts" / "ITC Caslon 224 Std {}.ttf")
BG = (245, 229, 224)
FG = (119, 106, 96)
CLEAR = (560, 95, 1150, 420)  # flat panel down to the bottom edge, no leaves inside it
SCALE = 3  # draw at 3x, then downsample
WEIGHTS = ("Black", "Bold", "Medium")  # the font weights used below
CX = 851.7
DISPLAY_SIZE = (480, 140)  # how big it shows in an email
FILE_SIZE = (960, 280)  # 2x for Retina sharpness

# ---- the three settings each restaurant changes ----
VENUE = "Restaurant"  # the restaurant's name as staff say it, e.g. "Dubai". Shown in the page heading
ADDRESS = ("Address Line One", "Address Line Two")  # exactly two short lines, printed on every signature
DOMAINS = ("yourrestaurant.com",)  # the email domains staff use, lower case
# -----------------------------------------------------

# (weight, size px, centre x, baseline y), measured from the original
NAME = ("Black", 31.9, CX, 138.7)
TITLE = ("Bold", 28.71, CX, 174.6)
EMAIL = ("Bold", 26.58, 846.2, 246.0)
PHONE = ("Medium", 26.58, CX)
PHONE_Y0, PHONE_STEP = 276.7, 30.7
ADDRESS_STYLE = ("Medium", 25.0, CX)
ADDRESS_STEP = 30.0
ADDRESS_GAP = 36.0  # last contact baseline to address baseline
MAX_W = 560.0  # widest a line may be, in template px (the panel is 590 wide)


@lru_cache(maxsize=64)  # capped: every shrunk line asks for its own size
def _font(weight, size):
    return ImageFont.truetype(FONT.format(weight), size)


_CANVAS = []


def _canvas():
    """The template at 3x with the centre panel cleared. Made once, copied for each signature."""
    if not _CANVAS:
        base = Image.open(TEMPLATE).convert("RGB")
        big = base.resize((base.width * SCALE, base.height * SCALE), Image.LANCZOS)
        ImageDraw.Draw(big).rectangle([c * SCALE for c in CLEAR], fill=BG)
        _CANVAS.append(big)
    return _CANVAS[0].copy()


def missing_chars(*texts):
    """Characters the font has no glyph for. They would print as an empty box."""
    out = []
    for wt in WEIGHTS:
        f = _font(wt, 40)
        box = f.getmask("\U0010fffd")  # what the font draws for a character it lacks
        box = (box.size, bytes(box))
        for c in dict.fromkeys("".join(texts)):
            if c.isspace() or c in out:
                continue
            m = f.getmask(c)
            if (m.size, bytes(m)) == box:
                out.append(c)
    return out


def render(name, title, email, phones=()):
    """The signature at 3x (4320x1260). Raises ValueError for a character the font lacks."""
    bad = missing_chars(name, title, email, *phones)
    if bad:
        raise ValueError("The font cannot print: " + " ".join(bad))
    big = _canvas()
    d = ImageDraw.Draw(big)

    lines = [(name, NAME), (title, TITLE), (email, EMAIL)]
    last_y = EMAIL[3]
    for i, p in enumerate(phones):
        last_y = PHONE_Y0 + i * PHONE_STEP
        lines.append((p, PHONE + (last_y,)))
    for i, a in enumerate(ADDRESS):
        lines.append((a, ADDRESS_STYLE + (last_y + ADDRESS_GAP + i * ADDRESS_STEP,)))

    for text, (wt, size, cx, y) in lines:
        f = _font(wt, size * SCALE)
        width = f.getlength(text) / SCALE
        if width > MAX_W:  # long title or name: shrink to fit the flat panel
            f = _font(wt, size * SCALE * MAX_W / width)
        d.text((cx * SCALE, y * SCALE), text, font=f, fill=FG, anchor="ms")
    return big


def make(label, name, title, email, phones=()):
    big = render(name, title, email, phones)
    stem = HERE / f"{label} - EMAIL SIGNATURE"
    # 2x pixels; 192 dpi so classic Outlook for Windows shows it at 480x140.
    big.resize(FILE_SIZE, Image.LANCZOS).save(f"{stem}.png", dpi=(192, 192), optimize=True)
    big.save(f"{stem}.pdf", resolution=72 * SCALE)
    return f"{stem}.png"


if __name__ == "__main__":
    label, name, title, email = sys.argv[1:5]
    print(make(label, name, title, email, sys.argv[5:]))
