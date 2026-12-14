"""Turn assets/dock-icon-source.jpg into assets/dock.png + assets/dock.ico.

The source is a 1024x1024 rounded-square artwork with black corners; this masks
those corners with an anti-aliased rounded-rect alpha mask (radius ~22%).
Uses Pillow (already in the build venv).
"""
import base64
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "dock-icon-source.jpg")
PNG = os.path.join(ROOT, "assets", "dock.png")
ICO = os.path.join(ROOT, "assets", "dock.ico")
SIZES = [16, 24, 32, 48, 64, 128, 256]


def main():
    if not os.path.exists(SRC) and os.path.exists(SRC + ".b64"):
        # the repo stores binary assets as base64 text (see README)
        with open(SRC + ".b64", "rb") as f, open(SRC, "wb") as out:
            out.write(base64.b64decode(f.read()))
    src = Image.open(SRC).convert("RGB")
    size = min(src.size)
    src = src.crop((0, 0, size, size))
    ss = 4  # supersample the mask for smooth edges
    big = Image.new("L", (size * ss, size * ss), 0)
    inset = 1 * ss
    ImageDraw.Draw(big).rounded_rectangle(
        (inset, inset, size * ss - 1 - inset, size * ss - 1 - inset), radius=int(size * ss * 0.22), fill=255)
    mask = big.resize((size, size), Image.LANCZOS)
    rgba = src.convert("RGBA")
    rgba.putalpha(mask)
    rgba.resize((512, 512), Image.LANCZOS).save(PNG)
    frames = [rgba.resize((s, s), Image.LANCZOS) for s in SIZES]
    frames[-1].save(ICO, format="ICO", sizes=[(s, s) for s in SIZES], append_images=frames[:-1])
    print("wrote", PNG, "and", ICO)


if __name__ == "__main__":
    main()
