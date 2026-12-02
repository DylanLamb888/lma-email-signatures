# server-lib

`libfribidi.so.0` is the FriBidi text library for Linux (x86_64). The signature
site's server needs it so Pillow can space letter pairs (kerning) the same way
it does on this Mac. `make_site.py` copies it into `site/api/_assets/`.

Source: Debian 12 package `libfribidi0_1.0.8-2.1_amd64.deb` from deb.debian.org,
SHA256 `87fce56627aab7b2968501d370aa3ed6d1c792119efa765e71a690bdfe570e62`
(checked 1 Dec 2026). It only runs on Vercel, never on this Mac.
