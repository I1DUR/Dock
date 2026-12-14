"""Restore the themed icon PNGs in assets/icons/ from their base64 text copies (*.png.b64).

The repo stores binary assets as base64 because the GitHub connector only writes text.
The PNGs are used as-is (transparent, no mask or crop). Run automatically by build.ps1.
"""
import base64
import glob
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "assets", "icons")


def main():
    for b64 in glob.glob(os.path.join(ICONS, "*.png.b64")):
        png = b64[:-4]
        if not os.path.exists(png):
            with open(b64, "rb") as f, open(png, "wb") as out:
                out.write(base64.b64decode(f.read()))
            print("restored", png)


if __name__ == "__main__":
    main()
