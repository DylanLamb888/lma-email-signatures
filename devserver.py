#!/usr/bin/env python3
"""Local preview of site/ with the real /api/render function: python3 devserver.py [port]"""
import functools
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = Path(__file__).resolve().parent / "site"
sys.path.insert(0, str(SITE / "api"))
import render  # noqa: E402


class Dev(SimpleHTTPRequestHandler):
    do_POST = render.handler.do_POST
    reply = render.handler.reply


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8737
ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Dev, directory=str(SITE))).serve_forever()
