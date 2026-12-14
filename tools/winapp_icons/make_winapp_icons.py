"""make_winapp_icons.py - generate Dock's Simple-style space icons for built-in Windows apps.

Usage:  python make_winapp_icons.py [slug ...]      (no args = all)
Writes simple-<slug>.png (512x512, transparent) and simple-<slug>.png.b64 into ./out/ and builds the
contact sheet. Pillow only (build-time tool; nothing is added to the app).
"""
import base64
import math
import os
import sys
from PIL import Image

import iconlib
from iconlib import ICONS
import icons_a
import icons_b
import icons_c

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def save(slug, im):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "simple-%s.png" % slug)
    im.save(p, optimize=True)
    with open(p, "rb") as f, open(p + ".b64", "wb") as g:
        g.write(base64.b64encode(f.read()))
    return p


def main(names):
    for slug, fn in ICONS.items():
        if names and slug not in names:
            continue
        save(slug, fn().render())
        print("wrote", slug)


if __name__ == "__main__":
    main(sys.argv[1:])
