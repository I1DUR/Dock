"""simple_kit.py - tiny Pillow-only drawing kit for Dock's "Simple" space-themed icons.

Draw in 512x512 units. Everything is rendered at 4x and downscaled for crisp edges. Each "part" has a
gradient fill, a thin glowing-blue rim (110,230,255) and contributes to one soft outer glow, matching
assets/icons/simple-*.png (512x512, transparent background, no tile).
Needs only Pillow (build-time tool; nothing is added to the app).
"""
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = 4                      # supersampling
N = 512
RIM = (110, 230, 255)
CYAN = (0, 240, 255)
GR = {
    "deep": ((24, 54, 152), (10, 28, 100)),
    "indigo": ((38, 50, 178), (68, 46, 192)),
    "violet": ((78, 48, 202), (128, 50, 232)),
    "dark": ((12, 18, 62), (5, 9, 34)),
    "night": ((16, 26, 92), (9, 14, 56)),
    "orange": ((255, 196, 64), (255, 122, 12)),
    "cyan": ((130, 255, 255), (0, 214, 255)),
    "pink": ((255, 120, 215), (205, 52, 205)),
    "green": ((130, 255, 175), (22, 190, 120)),
    "lav": ((205, 192, 255), (140, 120, 240)),
    "white": ((245, 252, 255), (175, 205, 255)),
    "red": ((255, 130, 120), (232, 54, 96)),
    "blue": ((90, 190, 255), (30, 100, 240)),
    "teal": ((90, 255, 215), (20, 150, 235)),
    "yellow": ((255, 245, 150), (255, 200, 40)),
    "psblue": ((36, 92, 225), (14, 40, 150)),
    "steel": ((120, 140, 215), (70, 80, 170)),
}
MONO_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "C:/Windows/Fonts/consolab.ttf"]
SANS_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]


def font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, int(size * S))
    return ImageFont.load_default()


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def sparkle_pts(cx, cy, rx, ry=None, pinch=1.0, n=48):
    """4-point star with concave sides (astroid)."""
    ry = ry or rx
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        k = 3 if pinch >= 1 else 2.2
        pts.append((cx + rx * math.copysign(abs(c) ** k, c), cy + ry * math.copysign(abs(s) ** k, s)))
    return pts


class D:
    """Mask drawer in 512-unit coordinates. v = 255 adds, v = 0 cuts a hole."""
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)
        self.v = 255

    def _p(self, pts):
        return [(x * S, y * S) for x, y in pts]

    def hole(self):
        self.v = 0
        return self

    def solid(self):
        self.v = 255
        return self

    def rect(self, b):
        self.d.rectangle([b[0] * S, b[1] * S, b[2] * S, b[3] * S], fill=self.v)

    def rrect(self, b, r):
        self.d.rounded_rectangle([b[0] * S, b[1] * S, b[2] * S, b[3] * S], radius=r * S, fill=self.v)

    def ellipse(self, b):
        self.d.ellipse([b[0] * S, b[1] * S, b[2] * S, b[3] * S], fill=self.v)

    def circle(self, cx, cy, r):
        self.ellipse((cx - r, cy - r, cx + r, cy + r))

    def poly(self, pts):
        self.d.polygon(self._p(pts), fill=self.v)

    def line(self, pts, w, caps=True):
        self.d.line(self._p(pts), fill=self.v, width=int(w * S), joint="curve")
        if caps:
            for x, y in pts:
                self.circle(x, y, w / 2)

    def arc(self, cx, cy, r, a0, a1, w, caps=True):
        """Stroke centred on radius r (units), angles in degrees (0 = right, clockwise)."""
        ro = r + w / 2
        self.d.arc([(cx - ro) * S, (cy - ro) * S, (cx + ro) * S, (cy + ro) * S], a0, a1, fill=self.v, width=int(w * S))
        if caps:
            for a in (a0, a1):
                self.circle(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), w / 2)

    def ring(self, cx, cy, r, w):
        v0 = self.v
        self.circle(cx, cy, r + w / 2)
        self.v = 0 if v0 else 255
        self.circle(cx, cy, r - w / 2)
        self.v = v0

    def sparkle(self, cx, cy, rx, ry=None, pinch=1.0):
        self.poly(sparkle_pts(cx, cy, rx, ry, pinch))

    def text(self, xy, s, fnt, anchor="mm"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=fnt, fill=self.v, anchor=anchor)

    def seg7(self, ch, x, y, w, h, t):
        segs = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
                "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}[ch]
        P = {"a": ((x, y), (x + w, y)), "b": ((x + w, y), (x + w, y + h / 2)), "c": ((x + w, y + h / 2), (x + w, y + h)),
             "d": ((x, y + h), (x + w, y + h)), "e": ((x, y + h / 2), (x, y + h)), "f": ((x, y), (x, y + h / 2)),
             "g": ((x, y + h / 2), (x + w, y + h / 2))}
        for s in segs:
            self.line(list(P[s]), t)


def erode(m, px):
    """Shrink a mask by about px (supersampled pixels) with smooth round corners."""
    if px <= 0:
        return m
    bb = m.getbbox()
    if not bb:
        return m
    pad = int(px * 3 + 4)
    box = (max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, m.width), min(bb[3] + pad, m.height))
    c = m.crop(box)
    b = c.filter(ImageFilter.GaussianBlur(px))
    er = b.point(lambda v: 0 if v < 206 else min(255, (v - 206) * 10))
    er = ImageChops.multiply(er, c)
    full = Image.new("L", m.size, 0)
    full.paste(er, box[:2])
    return full


def grad_layer(size, bb, spec, mode):
    """RGB layer of the given size, gradient spanning bb."""
    if isinstance(spec, tuple) and len(spec) == 3 and isinstance(spec[0], int):
        return Image.new("RGB", size, spec)
    if isinstance(spec, str):
        spec = GR[spec]
    c1, c2 = spec
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    g = Image.linear_gradient("L")
    if mode == "v":
        gl = g.resize((w, h), Image.BILINEAR)
    elif mode == "h":
        gl = g.rotate(90).transpose(Image.FLIP_LEFT_RIGHT).resize((w, h), Image.BILINEAR)
    else:   # diagonal
        gv = g.resize((w, h), Image.BILINEAR)
        gh = g.rotate(90).transpose(Image.FLIP_LEFT_RIGHT).resize((w, h), Image.BILINEAR)
        gl = ImageChops.add(gv, gh, scale=2)
    lay = Image.new("RGB", size, c1)
    lay.paste(Image.composite(Image.new("RGB", (w, h), c2), Image.new("RGB", (w, h), c1), gl), bb[:2])
    return lay


class Icon:
    def __init__(self):
        self.art = Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))
        self.sil = Image.new("L", (N * S, N * S), 0)
        self.shear = None      # (k, cy): slant every following shape (top moves right by k per unit)

    def mask(self, fn, rot=None, flip=False):
        m = Image.new("L", (N * S, N * S), 0)
        fn(D(m))
        if rot:
            ang, cx, cy = rot
            m = m.rotate(ang, center=(cx * S, cy * S), resample=Image.BICUBIC)
        if self.shear:
            k, cy = self.shear
            m = m.transform(m.size, Image.AFFINE, (1, k, -k * cy * S, 0, 1, 0), resample=Image.BICUBIC)
        return m

    def part(self, fn, fill="indigo", rim=True, rimw=5, rimc=RIM, glow=True, clip=None, mode="v", rot=None, grad_bb=None):
        m = fn if isinstance(fn, Image.Image) else self.mask(fn, rot)
        if clip is not None:
            m = ImageChops.multiply(m, clip)
        bb = m.getbbox()
        if not bb:
            return m
        pad = int(rimw * S * 3 + 8)
        box = (max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, m.width), min(bb[3] + pad, m.height))
        mc = m.crop(box)
        tb = mc.getbbox()
        er = erode(mc, rimw * S) if rim else mc
        gb = tb
        if grad_bb:
            gb = (int(grad_bb[0] * S - box[0]), int(grad_bb[1] * S - box[1]), int(grad_bb[2] * S - box[0]), int(grad_bb[3] * S - box[1]))
        lay = grad_layer(mc.size, gb, fill, mode)
        out = Image.new("RGBA", mc.size, rimc + (0,))
        if rim:
            out = Image.new("RGBA", mc.size, rimc + (255,))
            out.putalpha(mc)
        fl = lay.convert("RGBA")
        fl.putalpha(er)
        out.alpha_composite(fl)
        if not rim:
            out.putalpha(mc)
        self.art.alpha_composite(out, box[:2])
        if glow:
            self.sil = ImageChops.lighter(self.sil, m)
        return m

    def detail(self, fn, fill="cyan", **kw):
        kw.setdefault("rim", False)
        kw.setdefault("glow", False)
        return self.part(fn, fill, **kw)

    def inner(self, m, px=5):
        return erode(m, px * S)

    def render(self):
        art = self.art.resize((N, N), Image.LANCZOS)
        sil = self.sil.resize((N, N), Image.LANCZOS)
        g1 = sil.filter(ImageFilter.GaussianBlur(3.5)).point(lambda v: int(v * 0.80))
        g2 = sil.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.60))
        ga = ImageChops.lighter(g1, g2)
        glow = Image.new("RGBA", (N, N), (95, 225, 255, 0))
        glow.putalpha(ga)
        glow.alpha_composite(art)
        return glow
