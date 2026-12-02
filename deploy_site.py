#!/usr/bin/env python3
"""Build, deploy and check the signature site in one command.

    python3 deploy_site.py           build site/, deploy it, then run the checks
    python3 deploy_site.py --check   only run the checks on the live site

The checks confirm the page lists everyone, the server spaces letters as this
Mac does, every server-made signature matches the local file pixel for pixel,
an unsupported letter is refused, and the font and team list are not public.
It exits with an error if a check fails. Needs the Vercel CLI, signed in
(`vercel login`).
"""
import base64
import io
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request

import PIL
from PIL import Image, ImageChops

import make_site
from make_all import TEAM, make_team
from make_signature import ADDRESS, DOMAINS, HERE, VENUE

# Your Vercel project. Set PROJECT before the first deploy (lower case, hyphens), for example
# "lma-dubai-signatures". If Vercel gives the site a different address, put that address in URL.
PROJECT = "lma-venue-signatures"
URL = f"https://{PROJECT}.vercel.app"


def get(path, body=None):
    """Status and body of a GET, or of a POST when a JSON body is given."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(URL + path, data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def check():
    results = []

    def note(ok, text):
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + text)

    status, page = get("/")
    cards = page.count(b'<article class="card"')
    note(status == 200 and cards == len(TEAM), f"page lists {cards} of {len(TEAM)} people")

    status, body = get("/api/render")
    health = json.loads(body) if status == 200 else {}
    note(health.get("raqm") is True, "server spaces letter pairs (raqm on)")
    note(health.get("region") == make_site.REGION, f"server runs in {make_site.REGION} (region {health.get('region')})")
    note(health.get("pillow") == PIL.__version__, f"server image library {health.get('pillow')} matches this Mac ({PIL.__version__})")

    same = 0
    for label, name, title, email, phones in TEAM:
        status, body = get("/api/render", dict(name=name, title=title, email=email, phones=phones))
        if status != 200:
            print(f"      {name}: server answered {status}")
            continue
        live = Image.open(io.BytesIO(base64.b64decode(json.loads(body)["png"]))).convert("RGB")
        local = Image.open(HERE / f"{label} - EMAIL SIGNATURE.png").convert("RGB")
        if live.size == local.size and ImageChops.difference(live, local).getbbox() is None:
            same += 1
        else:
            print(f"      {name}: server image differs from the local file")
    note(same == len(TEAM), f"{same} of {len(TEAM)} server-made signatures match the local files exactly")

    status, body = get("/api/render", dict(name="Zoltán Szőke", title="Chef", email="z.s@" + DOMAINS[0], phones=[]))
    note(status == 400 and b"cannot print" in body, "a letter the font lacks is refused")

    private = ["/api/_assets/team.json", "/api/_assets/libfribidi.so.0", "/api/_assets/make_signature.py",
               "/api/_assets/ITC%20Caslon%20224%20Std%20Bold.ttf"]
    codes = [get(p)[0] for p in private]
    note(all(c == 404 for c in codes), "font, team list and server code are not downloadable")

    print("\nAll checks passed." if all(results) else "\nSOME CHECKS FAILED. The site is live as deployed; fix and run again.")
    return all(results)


def placeholders():
    """Example details that must be replaced before anything goes online."""
    out = []
    if VENUE == "Restaurant":
        out.append("VENUE in make_signature.py is still 'Restaurant'.")
    if any("Address Line" in a for a in ADDRESS):
        out.append("ADDRESS in make_signature.py is still the example.")
    if "yourrestaurant.com" in DOMAINS or any(e.endswith("@yourrestaurant.com") for _, _, _, e, _ in TEAM):
        out.append("The example domain yourrestaurant.com is still in DOMAINS or in team.json.")
    if any(n.startswith("Team Member") for _, n, _, _, _ in TEAM):
        out.append("team.json still lists the example people.")
    if PROJECT == "lma-venue-signatures":
        out.append("PROJECT in deploy_site.py is still the example name.")
    return out


if __name__ == "__main__":
    if "--check" not in sys.argv:
        left = placeholders()
        if left:
            sys.exit("Not published. Replace the example details first:\n" + "\n".join("  " + p for p in left))
        make_team()  # redraw every signature, so the site never ships an old image
        site = make_site.build()
        print("Built", site)
        done = subprocess.run(["vercel", "deploy", "--yes", "--prod", "--name", PROJECT], cwd=site,
                              capture_output=True, text=True)
        if done.returncode != 0:
            sys.exit("Deploy failed:\n" + (done.stderr or done.stdout)[-1500:])
        print((done.stdout + done.stderr).strip()[-600:])  # Vercel's own report, with the live address
        live = re.findall(r"Aliased:?\s+(https://[\w.-]+\.vercel\.app)", done.stdout + done.stderr)
        if live and live[-1].rstrip("/") != URL.rstrip("/"):
            # never send the team's details to an address that is not this project's
            sys.exit(f"\nPublished, but the live address is {live[-1]}, not {URL}.\n"
                     "Set URL in deploy_site.py to that address, then run: deploy_site.py --check")
        print("\nChecking", URL, "\n")
    sys.exit(0 if check() else 1)
