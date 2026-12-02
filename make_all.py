#!/usr/bin/env python3
"""Rebuild every staff signature in team.json (with the restaurant address).

The team list is `team.json`, one person per line: label (the file name),
name, title, email and phones. Change it when someone joins, leaves or changes
title or phone, then run `python3 make_all.py` and `python3 deploy_site.py`.
`review_edits.py` can make the change for you from an edit a person saved on
the site.
The people in the repository's `team.json` are placeholders.
"""
import json
import re
import sys
import unicodedata

from make_signature import ADDRESS, DOMAINS, HERE, VENUE, make, missing_chars

TEAM_FILE = HERE / "team.json"
def tidy(value):
    """As the server tidies what staff type: joined accents, no invisible characters, single spaces."""
    text = unicodedata.normalize("NFC", str(value))
    return " ".join("".join(c for c in text if unicodedata.category(c)[0] != "C" or c.isspace()).split())


def load_team():
    try:
        people = json.loads(TEAM_FILE.read_text(encoding="utf-8"))
        return [(tidy(p["label"]), tidy(p["name"]), tidy(p["title"]), tidy(p["email"]),
                 [t for t in map(tidy, p.get("phones", [])) if t]) for p in people]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"team.json is not in the expected format ({type(e).__name__}: {e}). Each person needs "
                 "label, name, title, email and phones, as in the examples in CLAUDE.md.")


TEAM = load_team()


def save_team(people):
    """Write the team list back, one person per line."""
    TEAM_FILE.write_text("[\n" + ",\n".join(" " + json.dumps(p, ensure_ascii=False) for p in people) + "\n]\n",
                         encoding="utf-8")


def problems():
    """Everything wrong with the team list and the address, in plain words. Empty when all is well."""
    out = []
    if not TEAM:
        out.append("team.json lists no one.")
    if not re.fullmatch(r"[^\W\d_][\w '&.-]{0,39}", VENUE) or "CARDS" in VENUE or "FORM_NEW" in VENUE:
        out.append("VENUE in make_signature.py must be a short name on one line, such as Dubai.")
    if len(ADDRESS) != 2:
        out.append("ADDRESS in make_signature.py must be exactly two lines.")
    bad = missing_chars(*ADDRESS)
    if bad:
        out.append("Address: the font cannot print " + " ".join(bad))
    labels, emails = {}, {}
    for label, name, title, email, phones in TEAM:
        if not re.fullmatch(r"[A-Za-z0-9 ]+", label):
            out.append(f"{name}: the label '{label}' may use plain letters, digits and spaces only.")
        if labels.setdefault(label.casefold(), name) != name:
            out.append(f"{name}: the label '{label}' is also used by {labels[label.casefold()]}. Labels must differ.")
        if emails.setdefault(email, name) != name:
            out.append(f"{name}: the email {email} is also used by {emails[email]}.")
        if not 2 <= len(name) <= 40:
            out.append(f"{name}: the name must be 2 to 40 characters.")
        if not 2 <= len(title) <= 50:
            out.append(f"{name}: the title must be 2 to 50 characters.")
        local, _, domain = email.partition("@")
        if email != email.lower() or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,40}", local):
            out.append(f"{name}: write the email in lower case, with letters, digits, dots and hyphens only.")
        elif domain not in DOMAINS:
            out.append(f"{name}: the email domain {domain} is not in DOMAINS in make_signature.py.")
        if len(phones) > 2 or any(not re.fullmatch(r"\+?[0-9 ().-]{6,20}", p) for p in phones):
            out.append(f"{name}: at most two phones, with digits, spaces, dots, brackets, hyphens and a leading + only.")
        bad = missing_chars(name, title, email, *phones)
        if bad:
            out.append(f"{name}: the font cannot print " + " ".join(bad))
    return out


def make_team():
    """Check the list, then draw every signature. Stops with the full list of problems."""
    found = problems()
    if found:
        sys.exit("Fix these and run again:\n" + "\n".join("  " + p for p in found))
    return [make(*row) for row in TEAM]


if __name__ == "__main__":
    print("\n".join(make_team()))
