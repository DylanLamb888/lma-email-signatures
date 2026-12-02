<p align="center">
  <img src="logo-7615C.svg" alt="la maison ani by Chef Izu" width="300">
</p>

<h1 align="center">Email Signatures</h1>

<p align="center">
  A page where each member of staff finds their name, copies their email signature<br>
  and pastes it into Outlook. No designer, no back and forth.
</p>

<p align="center">
  <img src="docs/sample-signature.png" alt="A sample signature" width="480">
</p>

<p align="center">
  <img src="docs/page.png" alt="The signature page with three placeholder staff" width="760">
</p>

The names, titles and address shown are placeholders. Each restaurant puts in its own.

## What Staff Do

1. Open the page and find their name.
2. Click **Edit Details** if something is wrong, and correct it.
3. Click **Copy Signature**.
4. Paste it into Outlook's signature settings.

A new starter fills in the form at the bottom of the page and gets a signature straight away.

## Set It Up for Your Restaurant

You need a Mac with Claude Code. Give Claude Code this link and say which restaurant it is for.

```text
https://github.com/DylanLamb888/lma-email-signatures
Set this up for my restaurant.
```

Claude does the work and asks you for three things:
- the restaurant's address, as two short lines
- the email domains your staff use
- the team list, with full name, job title, work email and up to two phone numbers for each person

Claude builds the page on your computer first and shows it to you. Nothing goes online until you
approve every signature. To put it online, Claude asks you to create a Vercel account, which hosts
the page.

## For Claude Code

If someone gave you this link and asked you to set the tool up, do this.

1. Clone the repository into a new folder named for the restaurant, for example `signatures-dubai`.

```bash
git clone https://github.com/DylanLamb888/lma-email-signatures.git signatures-<restaurant>
```

2. Read `CLAUDE.md` in that folder from start to finish before you run anything.
3. Follow its steps in order, from Step 1. Work inside the cloned folder.

Do not rebuild the tool from this page. `CLAUDE.md` is the full guide, and every step in it has a check.

## What Each Restaurant Changes

| What | Where |
|---|---|
| Team | `team.json` |
| Restaurant name, address and email domains | `VENUE`, `ADDRESS` and `DOMAINS` at the top of `make_signature.py` |
| Server region | `REGION` in `make_site.py` |
| Vercel project name | `PROJECT` in `deploy_site.py` |

The tool checks the team list before it draws anything, and it refuses to publish while a placeholder
is left.

The artwork, fonts and text positions stay the same for every restaurant.

## How It Works

1. `team.json` lists each person.
2. `make_all.py` draws one signature for each person onto `_template.png` in ITC Caslon 224.
3. `make_site.py` builds the page and a small server function into `site/`.
4. `deploy_site.py` publishes `site/` to Vercel and checks the live page.
5. When someone clicks Edit Details, the server function draws a new signature.
6. `review_edits.py` lists the corrections staff saved and writes the ones you accept into `team.json`.

The server draws each signature with the same font and spacing as the files built on your computer.
The deploy check compares them pixel for pixel. It also confirms that the font, the team list and the
server code cannot be downloaded from the live page.

## Privacy

The page is hidden from search engines. Anyone who has its address can open it and see the team's
names, emails and phone numbers, so share the address with staff only.

This repository is public. Keep your own copy, with your real team list, on your computer or in a
private repository.
