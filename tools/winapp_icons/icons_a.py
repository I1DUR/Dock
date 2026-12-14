"""Icons part A: Calculator, Photos, Terminal, Clock."""
from iconlib import *


# ---------------------------------------------------------------- Calculator
@icon("calculator")
def calculator():
    ic = Icon()
    ic.part(lambda d: d.rrect((92, 22, 420, 490), 46), "deep")
    ic.part(lambda d: d.rrect((124, 58, 388, 158), 20), "dark", rimw=3, rimc=(70, 150, 230), glow=False)
    for ch, x in zip("3142", (144, 210, 262, 316)):
        ic.detail(lambda d, ch=ch, x=x: d.seg7(ch, x, 84, 30, 48, 8), CYAN)
    ic.detail(lambda d: d.circle(190, 131, 5.5), CYAN)
    kx0, ky0, kw, kh, gap = 124, 184, 56, 58, 12
    rows = ["789+", "456-", "123x", "0.%="]
    for r_, row in enumerate(rows):
        for c_, ch in enumerate(row):
            x = kx0 + c_ * (kw + gap)
            y = ky0 + r_ * (kh + gap)
            op = c_ == 3
            fill = "orange" if (r_ == 3 and c_ == 3) else ("indigo" if op else "violet")
            ic.part(lambda d, x=x, y=y: d.rrect((x, y, x + kw, y + kh), 14), fill, rimw=2.5, rimc=(150, 200, 255) if not op else RIM, glow=False)
            cx, cy = x + kw / 2, y + kh / 2
            if ch.isdigit():
                ic.detail(lambda d, ch=ch, cx=cx, cy=cy: d.seg7(ch, cx - 8, cy - 14, 16, 28, 5), (225, 220, 255))
            elif ch == ".":
                ic.detail(lambda d, cx=cx, cy=cy: d.circle(cx, cy + 12, 5), (225, 220, 255))
            elif ch == "+":
                ic.detail(lambda d, cx=cx, cy=cy: (d.line([(cx - 12, cy), (cx + 12, cy)], 6), d.line([(cx, cy - 12), (cx, cy + 12)], 6)), CYAN)
            elif ch == "-":
                ic.detail(lambda d, cx=cx, cy=cy: d.line([(cx - 12, cy), (cx + 12, cy)], 6), CYAN)
            elif ch == "x":
                ic.detail(lambda d, cx=cx, cy=cy: (d.line([(cx - 10, cy - 10), (cx + 10, cy + 10)], 6), d.line([(cx - 10, cy + 10), (cx + 10, cy - 10)], 6)), CYAN)
            elif ch == "=":
                ic.detail(lambda d, cx=cx, cy=cy: (d.line([(cx - 12, cy - 7), (cx + 12, cy - 7)], 6), d.line([(cx - 12, cy + 7), (cx + 12, cy + 7)], 6)), (60, 20, 90))
            elif ch == "%":
                ic.detail(lambda d, cx=cx, cy=cy: (d.line([(cx - 10, cy + 12), (cx + 10, cy - 12)], 5), d.circle(cx - 8, cy - 9, 5), d.circle(cx + 8, cy + 9, 5)), CYAN)
    return ic


# ---------------------------------------------------------------- Photos
@icon("photos")
def photos():
    ic = Icon()
    fm = ic.part(lambda d: d.rrect((30, 70, 482, 442), 46), "deep")
    win = ic.part(lambda d: d.rrect((62, 102, 450, 410), 24), ((20, 28, 110), (110, 50, 200)), rimw=3, rimc=(70, 160, 235), glow=False)
    inn = ic.inner(win, 3)
    stars(ic, [(120, 150, 7), (200, 130, 5), (330, 160, 6), (398, 220, 5)])
    planet(ic, 345, 195, 40, ring=False)
    ic.part(lambda d: d.poly([(62, 410), (62, 330), (150, 235), (215, 310), (280, 262), (360, 340), (450, 280), (450, 410)]),
            "violet", rimw=3, clip=inn, rimc=(150, 140, 255), glow=False)
    ic.part(lambda d: d.poly([(62, 410), (62, 372), (130, 322), (230, 400), (270, 410)]), "indigo", rimw=3, clip=inn, rimc=RIM, glow=False)
    ic.part(lambda d: d.poly([(240, 410), (330, 345), (450, 392), (450, 410)]), "indigo", rimw=3, clip=inn, rimc=RIM, glow=False)
    return ic


# ---------------------------------------------------------------- Windows Terminal
@icon("terminal")
def terminal():
    ic = Icon()
    wm, inn = window(ic, (26, 62, 486, 450), 78, "dark", "violet")
    # tabs
    ic.detail(lambda d: d.rrect((50, 76, 190, 130), 14), (30, 22, 90), clip=inn)
    ic.detail(lambda d: d.line([(72, 103), (110, 103)], 8), CYAN)
    ic.detail(lambda d: (d.line([(212, 103), (240, 103)], 7), d.line([(226, 89), (226, 117)], 7)), (225, 210, 255))
    for i, c in enumerate([(255, 170, 40), CYAN, (255, 110, 210)]):
        ic.detail(lambda d, i=i: d.circle(380 + i * 34, 103, 9), c)
    ic.detail(lambda d: d.line([(100, 200), (200, 268), (100, 336)], 38), CYAN)
    ic.detail(lambda d: d.line([(236, 372), (352, 372)], 34), "orange")
    stars(ic, [(400, 200, 8), (440, 300, 6), (330, 250, 5)])
    return ic


# ---------------------------------------------------------------- Alarm clock
@icon("clock")
def clock():
    ic = Icon()
    for cx in (118, 394):
        ic.part(lambda d, cx=cx: d.circle(cx, 118, 66), "orange", rimc=(255, 225, 160))
    ic.detail(lambda d: d.line([(256, 20), (256, 64)], 14), (170, 150, 255))
    ic.part(lambda d: (d.line([(150, 440), (96, 492)], 30), d.line([(362, 440), (416, 492)], 30)), "lav", rimw=3)
    ic.part(lambda d: d.circle(256, 284, 196), "violet")
    face = ic.part(lambda d: d.circle(256, 284, 156), "night", rimw=3, rimc=(70, 160, 235), glow=False)
    for a in range(0, 360, 90):
        ic.detail(lambda d, a=a: d.circle(256 + 128 * math.cos(math.radians(a)), 284 + 128 * math.sin(math.radians(a)), 8), CYAN)
    for a in range(0, 360, 30):
        if a % 90:
            ic.detail(lambda d, a=a: d.circle(256 + 128 * math.cos(math.radians(a)), 284 + 128 * math.sin(math.radians(a)), 4.5), (160, 220, 255))
    ic.detail(lambda d: d.line([(256, 284), (212, 222)], 18), CYAN)
    ic.detail(lambda d: d.line([(256, 284), (330, 214)], 14), (210, 250, 255))
    ic.detail(lambda d: d.circle(256, 284, 14), "orange")
    return ic
