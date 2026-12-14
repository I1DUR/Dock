"""iconlib.py - registry and shared motifs (planet, sparkles, window) for the Simple icons."""
import math
import os
from PIL import Image
from simple_kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = {}


def icon(slug):
    def deco(f):
        ICONS[slug] = f
        return f
    return deco


def stars(ic, pts, c=(210, 245, 255)):
    for x, y, r in pts:
        ic.detail(lambda d, x=x, y=y, r=r: d.sparkle(x, y, r, pinch=1.0), c)


def planet(ic, cx, cy, r, ring=True, tilt=-20, fill="orange", rimc=(255, 225, 160)):
    """Orange ringed planet (accent). Ring back half, sphere, ring front half."""
    if ring:
        rx, ry = r * 1.75, r * 0.5
        def half(a0, a1):
            def f(d):
                pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
                       for a in [a0 + (a1 - a0) * i / 60 for i in range(61)]]
                d.line(pts, max(r * 0.17, 4))
            return f
        ic.detail(half(180, 360), (150, 120, 255), rot=(tilt, cx, cy))
    ic.part(lambda d: d.circle(cx, cy, r), fill, rimw=max(2.5, r * 0.07), rimc=rimc, glow=False)
    ic.detail(lambda d: d.ellipse((cx - r * 0.62, cy - r * 0.72, cx - r * 0.1, cy - r * 0.38)), (255, 235, 190))
    if ring:
        ic.detail(half(0, 180), (190, 170, 255), rot=(tilt, cx, cy))


def window(ic, box, bar_h, body="dark", bar="violet", r=34):
    wm = ic.part(lambda d: d.rrect(box, r), body)
    inn = ic.inner(wm, 5)
    ic.detail(lambda d: d.rect((box[0], box[1], box[2], box[1] + bar_h)), bar, clip=inn)
    return wm, inn




def taper(d, p0, p1, w0, w1):
    """Tapered limb from p0 (width w0) to p1 (width w1)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    d.poly([(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2), (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
            (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2), (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)])


def rpoly(d, pts, r):
    """Polygon with rounded corners: pts are already inset by r."""
    d.poly(pts)
    d.line(list(pts) + [pts[0]], 2 * r)


def cloud(d, ox=0, oy=0, k=1.0):
    def P(x, y):
        return ox + x * k, oy + y * k
    x0, y0 = P(70, 300)
    x1, y1 = P(450, 420)
    d.rrect((x0, y0, x1, y1), 60 * k)
    for cx, cy, r in ((190, 300, 84), (300, 262, 104), (394, 330, 74)):
        px, py = P(cx, cy)
        d.circle(px, py, r * k)


def cube(ic, cx, cy, r, tops=("cyan", "blue", "indigo")):
    a = 0.866 * r
    T, UR, LR, B, LL, UL, C = (cx, cy - r), (cx + a, cy - r / 2), (cx + a, cy + r / 2), (cx, cy + r), (cx - a, cy + r / 2), (cx - a, cy - r / 2), (cx, cy)
    for pts, f in (([T, UR, C, UL], tops[0]), ([UL, C, B, LL], tops[1]), ([C, UR, LR, B], tops[2])):
        ic.part(lambda d, pts=pts: d.poly(pts), f, rimw=3, rimc=(170, 235, 255))
