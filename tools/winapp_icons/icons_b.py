"""Icons part B: Paint, Snipping Tool, Command Prompt, PowerShell, Task Manager, Control Panel, Store, Edge, Calendar, Mail."""
from iconlib import *


def dashed_rrect(d, box, r, dash=26, gap=16, w=9):
    x0, y0, x1, y1 = box
    # perimeter as straight segments only (corners drawn as small arcs)
    segs = [((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)), ((x1 - r, y1), (x0 + r, y1)), ((x0, y1 - r), (x0, y0 + r))]
    for (ax, ay), (bx, by) in segs:
        L = math.hypot(bx - ax, by - ay)
        t = 0
        while t < L:
            t2 = min(t + dash, L)
            d.line([(ax + (bx - ax) * t / L, ay + (by - ay) * t / L), (ax + (bx - ax) * t2 / L, ay + (by - ay) * t2 / L)], w)
            t = t2 + gap
    for cx, cy, a0 in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)):
        d.arc(cx, cy, r, a0 + 8, a0 + 82, w)


@icon("powershell")
def powershell():
    ic = Icon()
    ic.shear = (0.17, 256)
    ic.part(lambda d: d.rrect((70, 70, 446, 442), 40), "psblue", rimw=5.5)
    ic.detail(lambda d: d.line([(150, 170), (270, 256), (150, 342)], 44), (240, 250, 255))
    ic.detail(lambda d: d.line([(262, 382), (370, 382)], 38), CYAN)
    ic.shear = None
    stars(ic, [(430, 110, 9), (92, 60, 6)])
    return ic


@icon("taskmgr")
def taskmgr():
    ic = Icon()
    wm = ic.part(lambda d: d.rrect((26, 62, 486, 450), 36), "deep")
    inn = ic.inner(wm, 5)
    ic.detail(lambda d: d.rect((26, 62, 486, 128)), "indigo", clip=inn)
    for i, c in enumerate([(255, 170, 40), CYAN, (255, 110, 210)]):
        ic.detail(lambda d, i=i: d.circle(70 + i * 34, 95, 9), c)
    g = ic.part(lambda d: d.rrect((54, 152, 458, 424), 18), "dark", rimw=3, rimc=(70, 150, 230), glow=False)
    gi = ic.inner(g, 3)
    for x in range(54 + 50, 458, 50):
        ic.detail(lambda d, x=x: d.line([(x, 152), (x, 424)], 2.5, caps=False), (30, 54, 130), clip=gi)
    for y in (220, 288, 356):
        ic.detail(lambda d, y=y: d.line([(54, y), (458, y)], 2.5, caps=False), (30, 54, 130), clip=gi)
    pts = [(54, 380), (110, 340), (160, 360), (216, 280), (270, 316), (322, 214), (378, 252), (430, 182), (458, 170)]
    ic.detail(lambda d: d.poly(pts + [(458, 424), (54, 424)]), ((150, 60, 230), (60, 30, 140)), clip=gi)
    ic.detail(lambda d: d.line(pts, 14), CYAN, clip=gi)
    ic.detail(lambda d: d.circle(430, 182, 15), "orange")
    return ic


@icon("controlpanel")
def controlpanel():
    ic = Icon()
    wm = ic.part(lambda d: d.rrect((30, 56, 482, 456), 40), "deep")
    inn = ic.inner(wm, 5)
    ic.detail(lambda d: d.rect((30, 56, 482, 124)), "violet", clip=inn)
    ic.detail(lambda d: d.line([(66, 90), (196, 90)], 12), CYAN)
    for y, kx, c in ((196, 340, "orange"), (286, 190, "cyan"), (376, 290, "pink")):
        ic.part(lambda d, y=y: d.rrect((70, y - 11, 442, y + 11), 11), "dark", rimw=2.5, rimc=(70, 150, 230), glow=False)
        ic.detail(lambda d, y=y, kx=kx: d.rrect((74, y - 7, kx, y + 7), 7), (90, 70, 235))
        ic.part(lambda d, y=y, kx=kx: d.circle(kx, y, 34), c, rimw=3.5, rimc=(235, 245, 255), glow=False)
    return ic


@icon("calendar")
def calendar():
    ic = Icon()
    wm = ic.part(lambda d: d.rrect((40, 70, 472, 470), 44), "deep")
    inn = ic.inner(wm, 5)
    ic.detail(lambda d: d.rect((40, 70, 472, 178)), "orange", clip=inn)
    for x in (140, 372):
        ic.part(lambda d, x=x: d.rrect((x - 16, 30, x + 16, 120), 16), "lav", rimw=3.5)
    ic.detail(lambda d: d.line([(110, 140), (230, 140)], 14), (120, 40, 10))
    cols, rows = 5, 3
    x0, y0, cw, ch, gap = 76, 212, 62, 62, 12
    for r_ in range(rows):
        for c_ in range(cols):
            x, y = x0 + c_ * (cw + gap), y0 + r_ * (ch + gap)
            today = (r_ == 1 and c_ == 2)
            if today:
                ic.part(lambda d, x=x, y=y: d.rrect((x, y, x + cw, y + ch), 14), "cyan", rimw=3, rimc=(235, 250, 255), glow=False)
                ic.detail(lambda d, x=x, y=y: d.sparkle(x + cw / 2, y + ch / 2, 20), (20, 30, 120))
            else:
                ic.detail(lambda d, x=x, y=y: d.rrect((x, y, x + cw, y + ch), 14), "violet" if r_ != 2 or c_ < 4 else ((60, 50, 160), (60, 50, 160)))
    return ic
