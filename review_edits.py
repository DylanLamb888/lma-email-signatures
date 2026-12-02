#!/usr/bin/env python3
"""Review the edits people saved on the signature site and apply them to team.json.

    python3 review_edits.py                 list the saved edits, numbered
    python3 review_edits.py --apply 1 3     put edits 1 and 3 into team.json
    python3 review_edits.py --dismiss 2     drop edit 2 and change nothing

An edit is what someone typed under Edit details (or in the new-starter form)
before copying their signature. Applying one changes that person's line in
team.json, or adds a line for a new person. Applied and dismissed edits leave
the store and are kept in `edits-log.jsonl` here. After applying, run
`python3 make_all.py` and `python3 deploy_site.py` to rebuild and publish.

The edits live in the Vercel Blob store connected to the project. The script reads
the store's token through the Vercel CLI for this run only and never prints it.
"""
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from make_all import TEAM_FILE, save_team
from make_signature import HERE

API = "https://blob.vercel-storage.com"
LOG = HERE / "edits-log.jsonl"
FIELDS = ("name", "title", "email", "phones")


def token():
    site = HERE / "site"
    if not (site / ".vercel").exists():
        sys.exit("Run python3 deploy_site.py once first, so the site folder is linked to Vercel.")
    with tempfile.TemporaryDirectory() as tmp:
        env = Path(tmp) / "env"
        done = subprocess.run(["vercel", "env", "pull", str(env), "--yes", "--environment", "production"],
                              cwd=site, capture_output=True, text=True)
        if done.returncode != 0 or not env.exists():
            sys.exit("Could not read the store's token. Is the Vercel CLI signed in (vercel login)?")
        for line in env.read_text().splitlines():
            if line.startswith("BLOB_READ_WRITE_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"')
    sys.exit("The Vercel project has no BLOB_READ_WRITE_TOKEN.")


def call(tok, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data, {"authorization": "Bearer " + tok, "x-api-version": "7",
                                                    "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def saved_edits(tok):
    """Every saved edit, oldest first, so the numbers stay the same when new ones arrive."""
    blobs, cursor = [], None
    while True:
        page = call(tok, "/?prefix=edits/&limit=1000" + (f"&cursor={cursor}" if cursor else ""))
        blobs += page.get("blobs", [])
        cursor = page.get("cursor")
        if not page.get("hasMore"):
            break
    edits = []
    for b in sorted(blobs, key=lambda b: b["pathname"]):
        with urllib.request.urlopen(b["url"], timeout=30) as r:
            edits.append({"url": b["url"], **json.loads(r.read())})
    return edits


def phones(p):
    return ", ".join(p) if p else "no phone"


def show(n, e):
    when = datetime.strptime(e["when"], "%Y-%m-%dT%H-%M-%SZ").replace(tzinfo=timezone.utc).astimezone()
    was, now = e["was"], e["now"]
    print(f"{n}. {when:%-d %b %H:%M}  {now['name']}" + ("" if was else "  (not on the list)"))
    if was:
        for k in FIELDS:
            if was[k] != now[k]:
                old, new = (phones(was[k]), phones(now[k])) if k == "phones" else (was[k], now[k])
                print(f"     {k}: {old}  ->  {new}")
    else:
        print(f"     {now['title']}, {now['email']}, {phones(now['phones'])}")


def apply(e, people):
    was, now = e["was"], e["now"]
    if was:
        person = next((p for p in people if p["email"] == was["email"]), None) or next(
            (p for p in people if p["name"] == was["name"]), None)
        if person is None:
            return f"{was['name']} is no longer in team.json, so nothing was changed"
        person.update({k: now[k] for k in FIELDS})
        return f"updated {person['name']}"
    if any(p["email"] == now["email"] for p in people):
        return f"{now['email']} is already in team.json, so nothing was added"
    def plain(text):  # capitals, no accents, letters, digits and spaces only
        ascii_ = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        return " ".join(re.sub(r"[^A-Za-z0-9 ]", "", ascii_).upper().split())
    taken = {p["label"].casefold() for p in people}
    label = plain(now["name"].split()[0]) or "PERSON"
    if label.casefold() in taken:
        label = plain(now["name"]) or label
    n = 2
    while label.casefold() in taken:
        label = f"{label.rstrip('0123456789 ')} {n}"
        n += 1
    people.append({"label": label, **{k: now[k] for k in FIELDS}})
    return f"added {now['name']} (files will be named '{label} - EMAIL SIGNATURE')"


def main():
    args = sys.argv[1:]
    mode = args[0] if args else "--list"
    if mode not in ("--list", "--apply", "--dismiss") or (mode != "--list" and not args[1:]):
        sys.exit(__doc__)
    tok = token()
    edits = saved_edits(tok)
    if mode == "--list":
        if not edits:
            print("No saved edits.")
        for n, e in enumerate(edits, 1):
            show(n, e)
        if edits:
            print("\nAnyone who has the page address can save an edit. Confirm a changed email or phone "
                  "with the person before you apply it.")
        return
    try:
        picked = [edits[int(a) - 1] for a in args[1:] if int(a) >= 1]
    except (ValueError, IndexError):
        sys.exit(f"Give edit numbers from 1 to {len(edits)}. Run with no arguments to see them.")
    people = json.loads(TEAM_FILE.read_text(encoding="utf-8"))
    for e in picked:
        result = apply(e, people) if mode == "--apply" else "dismissed"
        print(f"{e['now']['name']}: {result}")
        record = {k: v for k, v in e.items() if k != "url"}
        record.update(decision=mode[2:], result=result, decided=datetime.now().strftime("%Y-%m-%d %H:%M"))
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    if mode == "--apply":
        save_team(people)
        print("\nteam.json is updated. Now run:  python3 make_all.py && python3 deploy_site.py")
    call(tok, "/delete", {"urls": [e["url"] for e in picked]})


if __name__ == "__main__":
    main()
