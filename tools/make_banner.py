"""Compose docs/banner.png: an illustrative mock of the dock on a space background.

Uses only the repo's own bundled themed icons (Simple set) and the app icon.
Run on any machine with Pillow; nothing is captured from a desktop.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "assets", "icons")
OUT = os.path.join(ROOT, "docs", "banner.png")
W, H = 1600, 400
SS = 2  # supersample the background art


def font(size, weight="Regular"):
    for p in ("/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            try:
                f.set_variation_by_name(weight)
            except Exception:
                pass
            return f
    return ImageFont.load_default()


def background():
    w, h = W * SS, H * SS
    bg = Image.new("RGB", (w, h))
    px = bg.load()
    c0, c1, c2 = (6, 10, 34), (28, 18, 74), (74, 32, 120)
    for y in range(h):
        for_x_t = y / h
        for x in range(w):
            t = 0.65 * (x / w) + 0.35 * for_x_t
            if t < 0.55:
                k = t / 0.55
                c = tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))
            else:
                k = (t - 0.55) / 0.45
                c = tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))
            px[x, y] = c
    # soft nebula glows
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((w * 0.55, -h * 0.6, w * 1.15, h * 0.9), fill=(70, 40, 150))
    g.ellipse((-w * 0.2, h * 0.5, w * 0.35, h * 1.5), fill=(20, 60, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(120 * SS))
    from PIL import ImageChops
    bg = ImageChops.add(bg, glow.point(lambda v: int(v * 0.45)))
    # stars
    rnd = random.Random(7)
    st = ImageDraw.Draw(bg)
    for _ in range(260):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.choice([0.6, 0.8, 1.0, 1.3, 1.8]) * SS
        b = rnd.randint(110, 235)
        st.ellipse((x - r, y - r, x + r, y + r), fill=(b, b, min(255, b + 15)))
    for _ in range(9):  # a few brighter stars with a tiny cross glint
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.6)
        L = 7 * SS
        st.line((x - L, y, x + L, y), fill=(200, 205, 255), width=SS)
        st.line((x, y - L, x, y + L), fill=(200, 205, 255), width=SS)
    return bg.resize((W, H), Image.LANCZOS).convert("RGBA")


def load(name):
    return Image.open(os.path.join(ICONS, name)).convert("RGBA")


def shadow_of(icon, size):
    pad = int(size * 0.25)
    c = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    a = icon.resize((size, size), Image.LANCZOS).getchannel("A")
    sh = Image.new("RGBA", a.size, (0, 0, 0, 150))
    sh.putalpha(a.point(lambda v: int(v * 0.6)))
    c.paste(sh, (pad, pad + int(size * 0.06)), sh)
    return c.filter(ImageFilter.GaussianBlur(size * 0.07)), pad


def main():
    banner = background()
    # ---- header: app icon + title + tagline
    app = Image.open(os.path.join(ROOT, "assets", "dock.png")).convert("RGBA").resize((104, 104), Image.LANCZOS)
    title_f = font(74, "Bold")
    tag_f = font(30, "Regular")
    d = ImageDraw.Draw(banner)
    title, tag = "Dock", "A macOS-style floating dock for Windows 11"
    tw = d.textlength(title, font=title_f)
    gw = d.textlength(tag, font=tag_f)
    block_w = 104 + 28 + max(tw, gw)
    x0 = (W - block_w) / 2
    banner.alpha_composite(app, (int(x0), 26))
    tx = x0 + 104 + 28
    d.text((tx, 22), title, font=title_f, fill=(255, 255, 255, 255))
    d.text((tx + 3, 106), tag, font=tag_f, fill=(205, 205, 235, 255))

    # ---- mock dock row: pinned | divider | running, with mac-style magnification
    pinned = ["simple-folder.png", "simple-notes.png", "simple-brave.png", "simple-settings.png"]
    running = ["simple-rdp.png"]
    base, gap, div_w = 112, 20, 22
    hover_index = 2  # Brave is magnified
    slots = [("pin", n) for n in pinned] + [("div", None)] + [("run", n) for n in running]
    centers_base = []
    u = 0.0
    for kind, _ in slots:
        wdt = div_w if kind == "div" else base
        centers_base.append(u + wdt / 2)
        u += wdt + gap
    radius = 2.6 * (base + gap)
    hc = centers_base[hover_index]

    def size_for(i, kind):
        if kind == "div":
            return div_w
        dist = abs(centers_base[i] - hc)
        f = (math.cos(math.pi * dist / radius) + 1) / 2 if dist < radius else 0.0
        return base + (base * 0.42) * f

    sizes = [size_for(i, k) for i, (k, _) in enumerate(slots)]
    widths = [s if k != "div" else div_w for s, (k, _) in zip(sizes, slots)]
    total = sum(widths) + gap * (len(slots) - 1)
    x = (W - total) / 2
    baseline = 372  # bottom of the icons (dots go below)
    centers = []
    for i, ((kind, name), s) in enumerate(zip(slots, sizes)):
        cx = x + widths[i] / 2
        centers.append(cx)
        if kind == "div":
            top = baseline - base * 0.92
            d.rounded_rectangle((cx - 1.5, top, cx + 1.5, baseline - base * 0.08), radius=1.5, fill=(255, 255, 255, 120))
        else:
            size = int(round(s))
            icon = load(name).resize((size, size), Image.LANCZOS)
            sh, pad = shadow_of(load(name), size)
            top = baseline - size
            banner.alpha_composite(sh, (int(cx - size / 2 - pad), int(top - pad)))
            banner.alpha_composite(icon, (int(round(cx - size / 2)), int(top)))
            if kind == "pin" and i in (0, 2) or kind == "run":
                r = 4.5
                d.ellipse((cx - r, baseline + 12 - r, cx + r, baseline + 12 + r), fill=(240, 240, 245, 235))
        x += widths[i] + gap

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    banner.convert("RGB").save(OUT, "PNG", optimize=True)
    print("wrote", OUT, banner.size)


if __name__ == "__main__":
    main()
