#!/usr/bin/env python3
"""Build the self-service signature site.

Writes `site/`: the page, one PNG per person, and a Vercel Python function
(`api/render.py`) that rebuilds a signature from edited details with
make_signature.py. Everything the function needs sits in `api/_assets/`, which
Vercel bundles into the function but never serves as a file, so the font
cannot be downloaded from the site.

The function:
- runs in the Vercel region set in REGION, on the same Pillow version as this Mac, with
  the text library from `server-lib/`, so its images match the local ones
  pixel for pixel;
- refuses a name or title with a letter the font lacks, and names the letter;
- saves each edit (old and new details) as a small file under `edits/` in the
  project's Vercel Blob store. Browse them in the Vercel dashboard
  under Storage. The store's token is the project's BLOB_READ_WRITE_TOKEN;
- answers a GET on /api/render with its versions. `"raqm": true` there means
  letter-pair spacing is working.

The page design is `site_template.html`. Cards are sorted by the name shown.

    python3 make_all.py       rebuild the signatures from team.json
    python3 deploy_site.py    build site/, deploy it and run the checks
    python3 review_edits.py   see and apply the edits people saved on the site
"""
import html
import json
import shutil
import unicodedata
from pathlib import Path

import PIL
from make_all import TEAM
from PIL import Image, ImageDraw

from make_signature import BG, CLEAR, DISPLAY_SIZE, FILE_SIZE, FONT, HERE, TEMPLATE, VENUE, WEIGHTS

SITE = HERE / "site"
REGION = "lhr1"  # where the server runs (lhr1 is in the UK). Use the Vercel region nearest the team
W, H = DISPLAY_SIZE

RENDER = r'''
import base64, ctypes, io, json, os, re, secrets, sys, time, unicodedata
import http.client, threading, urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_assets")
sys.path.insert(0, A)
try:  # the text library Pillow needs to space letter pairs (kerning), as it does on the Mac
    ctypes.CDLL(os.path.join(A, "libfribidi.so.0"), mode=ctypes.RTLD_GLOBAL)
except OSError:
    pass
import make_signature as sig  # noqa: E402

sig.TEMPLATE = os.path.join(A, "_template.png")
sig.FONT = os.path.join(A, "ITC Caslon 224 Std {}.ttf")
sig._canvas()  # prepare the template once, when the function starts

DOMAINS = sig.DOMAINS
LOCAL = re.compile(r"^[a-z0-9][a-z0-9._-]{0,40}$")
PHONE = re.compile(r"^\+?[0-9 ().-]{6,20}$")
KEYS = ("name", "title", "email", "phones")
with open(os.path.join(A, "team.json"), encoding="utf-8") as fh:
    TEAM = json.load(fh)  # the details each ready-made signature was built from
BLOB = []  # one connection to the Blob store, kept open while the function stays warm


def tidy(value):
    # drop invisible characters, collapse runs of spaces
    text = unicodedata.normalize("NFC", str(value))
    return " ".join("".join(c for c in text if unicodedata.category(c)[0] != "C" or c.isspace()).split())


def plain(c):
    # the closest letter the font does have, e.g. o for an o with a double accent
    base = unicodedata.normalize("NFKD", c)[0]
    return base if base != c and not sig.missing_chars(base) else None


def clean(data):
    name, title = tidy(data.get("name", "")), tidy(data.get("title", ""))
    email = tidy(data.get("email", "")).lower()
    phones = [p for p in map(tidy, data.get("phones", [])) if p]
    if not 2 <= len(name) <= 40:
        return None, "Enter your full name (up to 40 characters)."
    if not 2 <= len(title) <= 50:
        return None, "Enter your job title (up to 50 characters)."
    local, _, domain = email.partition("@")
    if not LOCAL.match(local) or domain not in DOMAINS:
        return None, "Use your La Maison Ani work email."
    if len(phones) > 2 or any(not PHONE.match(p) for p in phones):
        return None, "Phone numbers can use digits, spaces, dots and a leading +, two at most."
    bad = sig.missing_chars(name, title)
    if bad:
        swaps = [plain(c) for c in bad]
        tip = " Use " + ", ".join(swaps) + " in its place." if len(bad) == 1 and swaps[0] else (
            " Use " + ", ".join(swaps) + " in their place." if all(swaps) else " Use plain letters in their place.")
        return None, "The signature font cannot print " + ", ".join(bad) + "." + tip
    return (name, title, email, phones), None


def record(fields):
    # keep every signature that differs from the ready-made one: a log line, and a small file
    # in the project's Vercel Blob store (the log alone is deleted after an hour)
    now = dict(zip(KEYS, fields))
    was = next((t for t in TEAM if t["email"] == now["email"]), None) or next(
        (t for t in TEAM if t["name"].lower() == now["name"].lower()), None)
    if was == now:
        return
    when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    edit = {"when": when, "listed": was is not None,
            "changed": [k for k in KEYS if was is None or was[k] != now[k]], "was": was, "now": now}
    body = json.dumps(edit, ensure_ascii=False)
    print(json.dumps({"event": "signature_edit", **edit}, ensure_ascii=False), flush=True)
    token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    if not token:
        return
    # the file name is fixed before sending, so a second try can never store the edit twice
    path = "/" + urllib.parse.quote(
        "edits/" + when + "-" + now["email"].split("@")[0] + "-" + secrets.token_hex(8) + ".json")
    headers = {"authorization": "Bearer " + token, "x-api-version": "7",
               "x-content-type": "application/json", "x-add-random-suffix": "0"}
    problem = None
    for attempt in (1, 2):  # a kept-open connection can go stale: open a new one and try once more
        try:
            if not BLOB:
                BLOB.append(http.client.HTTPSConnection("blob.vercel-storage.com", timeout=4))
            BLOB[0].request("PUT", path, body.encode(), headers)
            res = BLOB[0].getresponse()
            detail = res.read().decode("utf-8", "replace")[:300]  # read it all, or the connection cannot be reused
            if res.status < 300 or attempt == 2:  # a refusal on the second try means the first one landed
                return
            problem = {"status": res.status, "detail": detail}
            break
        except Exception as e:
            BLOB.clear()
            problem = {"detail": type(e).__name__}
    print(json.dumps({"event": "edit_not_saved", **problem}), flush=True)  # the signature is still returned


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            n = min(int(self.headers.get("content-length", 0)), 4000)
            fields, err = clean(json.loads(self.rfile.read(n) or b"{}"))
        except Exception:
            fields, err = None, "Something went wrong. Try again."
        if err:
            return self.reply(400, {"error": err})
        t0 = time.perf_counter()
        saving = threading.Thread(target=record, args=(fields,))  # save the edit while the image is drawn
        saving.start()
        try:
            big = sig.render(*fields)
        except ValueError as e:  # a character the font lacks that the checks above did not catch
            saving.join()
            return self.reply(400, {"error": str(e)})
        buf = io.BytesIO()
        big.resize(sig.FILE_SIZE, sig.Image.LANCZOS).save(buf, "PNG", dpi=(192, 192))
        saving.join()
        ms = round((time.perf_counter() - t0) * 1000)
        self.reply(200, {"png": base64.b64encode(buf.getvalue()).decode()}, ms)

    def do_GET(self):
        # health check: the versions that decide how the text is drawn
        from PIL import features
        self.reply(200, {"python": sys.version.split()[0], "pillow": sig.Image.__version__,
                         "freetype": features.version("freetype2"), "raqm": features.check("raqm"),
                         "region": os.environ.get("VERCEL_REGION")})

    def reply(self, code, body, ms=None):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        if ms is not None:
            self.send_header("Server-Timing", f"render;dur={ms}")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())
'''

PAGE = (HERE / "site_template.html").read_text()  # the page design; CARDS, FORM_NEW, COUNT, WIDTH, HEIGHT, VENUE are filled in


def form(key, values):
    name, title, email, phones = values
    phones = list(phones) + ["", ""]
    v = lambda s: html.escape(s, quote=True)
    return f"""<form id="f-{key}" onsubmit="remake('s-{key}', this); return false;">
        <label>Full name<input name="name" value="{v(name)}" maxlength="40" required></label>
        <label>Job title<input name="title" value="{v(title)}" maxlength="50" required></label>
        <label>Work email<input name="email" type="email" value="{v(email)}" maxlength="80" required></label>
        <label class="half">Phone (optional)<input name="phone1" value="{v(phones[0])}" maxlength="20" inputmode="tel"></label>
        <label class="half">Second phone (optional)<input name="phone2" value="{v(phones[1])}" maxlength="20" inputmode="tel"></label>
        <div class="formfoot"><button class="make" type="submit">Update Signature</button><span class="msg"></span></div>
      </form>"""


def build():
    link = SITE / ".vercel"  # the folder's link to its Vercel project; keep it across builds
    saved = HERE / ".vercel-link"
    if link.exists():
        if saved.exists():
            shutil.rmtree(saved)
        shutil.move(str(link), str(saved))
    if SITE.exists():
        shutil.rmtree(SITE)
    assets = SITE / "api" / "_assets"
    (SITE / "img").mkdir(parents=True)
    shutil.copytree(HERE / "webfonts", SITE / "fonts")
    shutil.copy(HERE / "logo-7615C.svg", SITE / "img" / "logo.svg")  # the logo lockup, brown 7615C
    assets.mkdir(parents=True)
    shutil.copy(HERE / "make_signature.py", assets / "make_signature.py")
    shutil.copy(TEMPLATE, assets / "_template.png")
    for wt in WEIGHTS:
        shutil.copy(FONT.format(wt), assets / Path(FONT.format(wt)).name)
    (SITE / "api" / "render.py").write_text(RENDER.lstrip())
    shutil.copy(HERE / "server-lib" / "libfribidi.so.0", assets / "libfribidi.so.0")  # see server-lib/README.md
    (assets / "team.json").write_text(json.dumps(
        [dict(name=n, title=t, email=e, phones=list(p)) for _, n, t, e, p in TEAM], ensure_ascii=False))
    # the same Pillow as this Mac, so server-made signatures match the ones built here
    (SITE / "requirements.txt").write_text(f"Pillow=={PIL.__version__}\n")
    (SITE / "vercel.json").write_text(json.dumps(
        {"regions": [REGION],  # next to the team; the default is Washington
         "functions": {"api/render.py": {"includeFiles": "api/_assets/**", "maxDuration": 15}}}, indent=2))

    # the new-starter placeholder: the design with an empty centre panel
    blank = Image.open(TEMPLATE).convert("RGB")
    ImageDraw.Draw(blank).rectangle(CLEAR, fill=BG)
    blank.resize(FILE_SIZE, Image.LANCZOS).save(SITE / "img" / "blank.png", dpi=(192, 192), optimize=True)

    cards = []
    by_name = sorted(TEAM, key=lambda row: unicodedata.normalize("NFKD", row[1]).casefold())  # the order people look in
    for i, (label, name, title, email, phones) in enumerate(by_name):
        key = f"p{i}"
        lazy = ' loading="lazy" decoding="async"' if i >= 4 else ""  # only the first screen loads at once
        file = html.escape(f"{name} - La Maison Ani signature.png", quote=True)
        shutil.copy(HERE / f"{label} - EMAIL SIGNATURE.png", SITE / "img" / f"{key}.png")
        alt = html.escape(f"{name}, La Maison Ani {VENUE}", quote=True)
        search = html.escape(f"{name} {title}".lower(), quote=True)
        cards.append(f"""
    <article class="card" data-name="{search}" style="--i: {i}">
      <header><h2>{html.escape(name)}</h2><p class="role">{html.escape(title)}</p></header>
      <div class="sig" id="s-{key}"><img src="img/{key}.png" width="{W}" height="{H}" alt="{alt}"{lazy} style="width:{W}px;height:{H}px"></div>
      <div class="actions"><button class="copy" onclick="copySig('s-{key}', this)">Copy Signature</button><button class="edit" onclick="toggle('{key}', this)" aria-expanded="false">Edit Details</button><a class="dl" href="img/{key}.png" download="{file}">Download Image</a></div>
      <div class="drawer" id="d-{key}"><div>
      {form(key, (name, title, email, phones))}
      </div></div>
    </article>""")
    # the cards go in last, so a name or title in capitals can never be mistaken for a placeholder
    page = (PAGE.replace("COUNT", str(len(TEAM)))
                .replace("WIDTH", str(W)).replace("HEIGHT", str(H))
                .replace("VENUE", html.escape(VENUE, quote=True))
                .replace("FORM_NEW", form("new", ("", "", "", [])))
                .replace("CARDS", "".join(cards)))
    (SITE / "index.html").write_text(page)
    if saved.exists():
        shutil.move(str(saved), str(link))
    return SITE


if __name__ == "__main__":
    print(build())
