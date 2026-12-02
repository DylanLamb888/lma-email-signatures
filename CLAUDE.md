# Guide for Claude Code

This repository is a working email signature tool for La Maison Ani restaurants. The person you are
helping wants the same tool for another restaurant in the group. Follow the steps below in order. Each
step ends with a check. Do not start the next step until the check passes.

If you already have this folder on the computer, for example from a zip file, work inside it and start
at Step 1. If you are reading this on GitHub, clone the repository first and work inside the cloned folder.

```bash
git clone https://github.com/DylanLamb888/lma-email-signatures.git signatures-<restaurant>
```

## How to Work With This Person

- They are a marketing manager, not a developer. Run every command yourself.
- Start work at Step 1 as soon as you have read this guide. Do not ask whether to begin.
- Explain each step in one or two plain sentences. Do not show code unless they ask.
- Ask them only for the items marked **Ask**. Everything else you can do alone.
- Steps marked **Theirs** need their own hands: an account, a password or a sign-in. Tell them exactly
  what to click or type, then wait.
- Show them the result at each check. They approve how the signatures look.

## Rules

- Do not change the artwork (`_template.png`), the fonts or the text sizes and positions in
  `make_signature.py`. Every restaurant uses the same design.
- This repository is public. Once `team.json` holds real staff, never push this folder to a public
  repository. Keep it on this computer or in a private repository.
- One folder and one Vercel project for each restaurant. For a second restaurant, clone the repository
  again, or unzip the zip file again, into a folder with that restaurant's name and repeat the steps.
- Never type a password or create an account for them.

## What the Tool Does

Staff open a web page, find their name, click Copy Signature and paste it into Outlook. Each person
can correct their own details on the page first. The page is built from a team list and published to
Vercel.

| File | Purpose |
|---|---|
| `team.json` | The team list. The three people in it are placeholders. |
| `make_signature.py` | Draws one signature. Holds the restaurant's name, address and email domains. |
| `make_all.py` | Draws every signature in `team.json`. |
| `make_site.py` | Builds the page and the server function into `site/`. |
| `site_template.html` | The page design and wording. |
| `deploy_site.py` | Publishes `site/` to Vercel and checks the live site. |
| `review_edits.py` | Applies corrections staff saved on the page (Step 8). |
| `devserver.py` | Shows the page on this computer. |

## Step 1. Check the Tools

The tool needs Homebrew, Python 3.11 or newer, Node, the FriBidi text library, the Pillow image library
and the Vercel CLI.

1. If macOS shows a dialog that offers to install developer tools, that is **Theirs**. They click
   Install and wait for it to finish. Then run the command again.
2. Run `brew --version`. If Homebrew is missing, that is **Theirs**. They open brew.sh, paste its
   install command into Terminal and enter their Mac password when asked.
3. Install Python, Node and FriBidi with Homebrew. It skips what is already there.

```bash
brew install python node fribidi
```

4. If `vercel --version` fails, run `npm install -g vercel`.
5. Create a private Python environment in this folder with Homebrew's Python, and install Pillow.

```bash
"$(brew --prefix)/bin/python3" -m venv .venv
.venv/bin/python -m pip install Pillow
```

Run every script in this guide with `.venv/bin/python`.

**Check:** `.venv/bin/python -c "from PIL import features; print(features.check('raqm'))"` prints `True`.

If it prints `False`, the environment was not made with Homebrew's Python or FriBidi is missing. Delete
`.venv`, repeat items 3 and 5, and check again. Do not go on while it prints `False`. The signatures
would not match the ones the server draws.

## Step 2. Build the Example

Build the page with the three placeholder people, before you change anything.

```bash
.venv/bin/python make_all.py
.venv/bin/python make_site.py
.venv/bin/python devserver.py
```

The last command keeps running, so start it in the background. Open http://127.0.0.1:8737 in a browser
for them. To use another port, add the number after the command, for example `devserver.py 8750`.

**Check:** the page shows three signatures. Click Edit Details on one, change the title and click
Update Signature. The signature redraws with the new title.

## Step 3. Collect the Restaurant's Details

**Ask** for these four things. A spreadsheet, a pasted list or a photo of a list is fine.

1. The restaurant's name as staff say it, for example "Dubai". It goes in the page heading.
2. The address, as two short lines. They print at the bottom of every signature.
3. The email domains staff use, for example `lamaisonanidubai.com`.
4. The team. For each person: full name, job title, work email and up to two phone numbers.

Limits the page enforces:
- Name up to 40 characters, title up to 50.
- At most two phones. Digits, spaces, dots, brackets, hyphens and a leading `+` only.
- The email must end in one of the domains from item 3.

## Step 4. Put the Details In

1. **Team.** Replace the contents of `team.json`. Keep the format, one person on each line.

```json
[
 {"label": "ONE", "name": "Team Member One", "title": "Job Title", "email": "one@yourrestaurant.com", "phones": ["+00 000 000 0000"]},
 {"label": "TWO", "name": "Team Member Two", "title": "Job Title", "email": "two@yourrestaurant.com", "phones": []}
]
```

   `label` names the person's image file. Use the first name in capitals, without accents, for example
   `ZOLTAN` for Zoltán. If two people share a first name, use the full name, for example `MARIE DUPONT`.
   Plain letters, digits and spaces only. `name` keeps its accents.

2. **Restaurant settings.** At the top of `make_signature.py`, change the three marked settings.

```python
VENUE = "Dubai"
ADDRESS = ("First address line", "Second address line")
DOMAINS = ("lamaisonanidubai.com",)
```

   - `VENUE` is the restaurant's name from Step 3. The page heading reads "Dubai Email Signatures".
   - `ADDRESS` is exactly two lines.
   - `DOMAINS` lists every email domain the team uses, in lower case. One domain alone keeps the comma
     after it.

3. **Server region.** In `make_site.py`, `REGION` is `lhr1`, which is in the UK. Change it to the Vercel
   region code nearest the restaurant. Look the code up in Vercel's regions documentation. Leave it if
   you are not sure. The site works from any region.

4. **Example files.** Delete the three example signatures made in Step 2.

```bash
rm -f *" - EMAIL SIGNATURE.png" *" - EMAIL SIGNATURE.pdf"
```

**Check:** run the line below. It lists the placeholders still in place. Only the `PROJECT` line may
remain, because Step 6 sets it.

```bash
.venv/bin/python -c "import deploy_site; print('\n'.join(deploy_site.placeholders()))"
```

## Step 5. Build and Approve

Stop the preview from Step 2 by ending its background command. Then build again and restart it.

```bash
.venv/bin/python make_all.py
.venv/bin/python make_site.py
.venv/bin/python devserver.py
```

`make_all.py` checks the whole team list before it draws anything. If it stops with "Fix these and run
again", it lists every problem by person. Fix each one in `team.json` and build again.

- **"the font cannot print"** and a letter. The signature font lacks that letter. **Ask** which plain
  letter to use, for example o for ő. Change only that letter. Accents the font has, such as é and á, stay.
  A name in another script, such as Arabic, needs its Latin spelling.
- **"the email domain is not in DOMAINS"**. Add the domain to `DOMAINS`, or correct the email.
- **"is also used by"**. Two people share a label or an email. Give each their own.

A long name or title shrinks to fit the panel. This is normal.

**Check:** open the page in a browser for them. The same images are the `- EMAIL SIGNATURE.png` files
in this folder. They read every signature for spelling, title, email, phones and address. Fix
`team.json` and rebuild until they approve.

## Step 6. Publish

1. **Theirs.** They create a Vercel account at vercel.com with their work email, if they have none.
2. **Theirs.** They sign this computer in. Open a terminal for them and have them run `vercel login`,
   then follow the link it prints.
3. Run `vercel whoami`. It prints their account name.
4. In `deploy_site.py`, set `PROJECT` to a name for this restaurant, for example `lma-dubai-signatures`.
   Lower case and hyphens only.
5. Publish.

```bash
.venv/bin/python deploy_site.py
```

The script redraws every signature, builds the site, publishes it and prints Vercel's report, then a
PASS or FAIL line for each check. It refuses to publish while any example detail is left, and names
each one.

6. If the script stops with "the live address is", Vercel gave the site a different address because
   the name was taken. Set `URL` in `deploy_site.py` to the address it prints and run the checks alone.

```bash
.venv/bin/python deploy_site.py --check
```

**Check:** the script ends with "All checks passed." Open the address and show them the live page.

If a check fails:
- **"page lists 0 of N people"** or every line fails: `URL` is wrong. Read the address on the Aliased
  line of Vercel's report. It is the short one, `https://<name>.vercel.app`. Put it in `URL` and run
  the checks alone.
- **"server spaces letter pairs"** fails: `server-lib/libfribidi.so.0` did not reach the server. Confirm
  the file is in `site/api/_assets/` and publish again.
- **"signatures match the local files"** fails: run `make_all.py`, then publish again.
- **Every line fails and `URL` is the short address:** the project asks visitors to sign in. **Theirs.** In
  the Vercel dashboard they open the project, then Settings, then Deployment Protection, and turn
  Vercel Authentication off for the production address.
- **The deploy fails and mentions a region:** set `REGION` in `make_site.py` back to `lhr1`.
- **The deploy asks which team or scope to use:** they have more than one Vercel team. **Ask** which
  one, then add `"--scope", "<team>"` to the deploy command in `deploy_site.py`.
- **The deploy itself fails on `--name`:** your Vercel CLI no longer accepts that option. In
  `deploy_site.py`, run `vercel link --yes --project <PROJECT>` in `site/` before the deploy command
  and remove `--name` and its value.

## Step 7. Hand Over

Give them three things.

1. The live address.
2. This message for the team, with the address filled in.

> Hi team,
>
> Your email signature is ready.
>
> 1. Open [address] and find your name.
> 2. If a detail is wrong, click Edit Details and correct it first.
> 3. Click Copy Signature.
> 4. In Outlook, go to Settings, then Signatures, paste it in and save.
>
> If pasting does not work, click Download Image and insert the file as a picture. If your name is not
> on the page, use New to the Team or Not Listed at the bottom.

3. One sentence on privacy. The page is hidden from search engines, and anyone who has the address can
   open it and see the team's names, emails and phone numbers.

**Check:** they open the live page, copy one signature and paste it into an Outlook email.

## Step 8. Optional: Keep Staff Corrections

Without this step the site works fully. Staff can still correct their details and copy the result.
The corrections are not kept, so the team list does not learn from them.

1. **Theirs.** In the Vercel dashboard they open the project, then Storage, and create a Blob store.
   Two choices matter:
   - access is **Public**. Each correction is saved at a long random address that is not listed anywhere;
   - when they connect the store to the project, they tick the box that adds a read-write token.
2. Run `vercel env ls` inside `site/`. It lists `BLOB_READ_WRITE_TOKEN`. If it does not, the box in
   item 1 was not ticked.
3. Publish again with `.venv/bin/python deploy_site.py`.
4. To see what staff changed, run the review script.

```bash
.venv/bin/python review_edits.py
.venv/bin/python review_edits.py --apply 1 3
.venv/bin/python review_edits.py --dismiss 2
```

   The first line lists the saved corrections with numbers. `--apply` writes those numbers into
   `team.json`. `--dismiss` drops them.
5. After `--apply`, rebuild and publish.

```bash
.venv/bin/python make_all.py && .venv/bin/python deploy_site.py
```

**Check:** correct a detail on the live page, then run `review_edits.py`. The correction is listed.

Anyone who has the page address can save a correction, under any name. Before you apply a changed email
or phone, they confirm it with the person.

## Later Changes

When someone joins, leaves or changes title, edit `team.json`, then publish with
`.venv/bin/python deploy_site.py`. It redraws the signatures first. In a new Claude Code session, open
this folder and this guide loads again.

When someone leaves, also delete their two `- EMAIL SIGNATURE` files from this folder.
