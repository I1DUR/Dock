"""Icons part C: Paint, Snipping Tool, Command Prompt, Store, Edge, Mail, Camera, Media Player, Sound Recorder, Maps,
Weather, Xbox, Phone Link, Teams, Clipchamp, Recycle Bin, Security, Copilot, Get Help, Tips, Registry Editor,
Character Map, Magnifier, Sticky Notes, To Do, OneDrive."""
from iconlib import *
from icons_b import dashed_rrect


@icon("paint")
def paint():
    ic = Icon()
    def pal(d):
        d.ellipse((30, 90, 462, 452))
        d.circle(104, 392, 58)
        d.hole()
        d.circle(166, 384, 34)
        d.circle(300, 446, 40)
    ic.part(pal, "violet")
    for (x, y, c) in ((122, 244, "orange"), (200, 168, "cyan"), (302, 150, "pink"), (384, 214, "yellow"), (388, 316, "green")):
        ic.part(lambda d, x=x, y=y: d.circle(x, y, 38), c, rimw=3, rimc=(235, 245, 255), glow=False)
    rot = (-40, 392, 180)
    ic.part(lambda d: d.rrect((370, 24, 414, 206), 20), "lav", rot=rot, rimw=3.5)
    ic.part(lambda d: d.rrect((366, 198, 418, 262), 8), "white", rot=rot, rimw=3, rimc=(170, 190, 255))
    ic.part(lambda d: d.poly([(366, 262), (418, 262), (428, 306), (392, 356), (356, 306)]), "orange", rot=rot, rimw=3, rimc=(255, 225, 160))
    return ic


@icon("snipping")
def snipping():
    ic = Icon()
    ic.part(lambda d: d.rrect((26, 48, 372, 336), 30), "night")
    ic.detail(lambda d: dashed_rrect(d, (62, 84, 336, 300), 14), CYAN)
    stars(ic, [(118, 140, 7), (286, 134, 6), (120, 252, 5)])
    planet(ic, 190, 190, 34, ring=True, tilt=-18)
    px, py, k = 318, 262, 0.82
    rot = (40, px, py)
    def half(s_):
        def f(d):
            P = lambda x, y: (px + x * k, py + y * k)
            d.poly([P(s_ * 14, -205), P(s_ * 62, -26), P(s_ * 36, 22), P(-s_ * 10, 6)])
            d.line([P(s_ * 6, 4), P(-s_ * 62, 112)], 30 * k)
            cx, cy = P(-s_ * 66, 140)
            d.ring(cx, cy, 38 * k, 24 * k)
        return f
    ic.part(half(1), "white", rot=rot, rimw=3.5)
    ic.part(half(-1), "lav", rot=rot, rimw=3.5)
    ic.part(lambda d: d.circle(px, py, 14), "orange", rot=rot, rimw=3, rimc=(255, 225, 160), glow=False)
    return ic


@icon("cmd")
def cmd():
    ic = Icon()
    wm, inn = window(ic, (26, 62, 486, 450), 64, ((16, 18, 40), (4, 6, 18)), "steel")
    ic.detail(lambda d: d.circle(62, 94, 10), (255, 120, 120), clip=inn)
    ic.detail(lambda d: d.line([(364, 94), (396, 94)], 9), (230, 235, 255))
    ic.detail(lambda d: d.rrect((414, 80, 440, 108), 4), (230, 235, 255), clip=inn)
    f = font(MONO_BOLD, 112)
    ic.detail(lambda d: d.text((46, 218), "C:\\>", f, "lm"), (235, 245, 255))
    ic.detail(lambda d: d.rect((352, 166, 392, 266)), "orange")
    ic.detail(lambda d: d.line([(54, 330), (240, 330)], 14), (90, 100, 160))
    ic.detail(lambda d: d.line([(54, 376), (150, 376)], 14), (90, 100, 160))
    return ic


@icon("store")
def store():
    ic = Icon()
    ic.part(lambda d: (d.arc(256, 182, 80, 180, 360, 28)), "lav", rimw=3.5)
    pts = [(104, 170), (408, 170), (436, 438), (76, 438)]
    bag = ic.part(lambda d: rpoly(d, pts, 26), "indigo")
    ic.detail(lambda d: d.line([(60, 220), (452, 220)], 4, caps=False), (110, 100, 240), clip=ic.inner(bag, 5))
    for (x, y, c) in ((190, 270, "orange"), (262, 270, "cyan"), (190, 342, "green"), (262, 342, "pink")):
        ic.part(lambda d, x=x, y=y: d.rrect((x, y, x + 64, y + 64), 8), c, rimw=2.5, rimc=(235, 250, 255), glow=False)
    return ic


@icon("edge")
def edge():
    ic = Icon()
    ic.part(lambda d: d.circle(256, 256, 228), ((30, 60, 175), (14, 20, 90)))
    def e(d):
        d.arc(254, 252, 118, 46, 360, 58)
        d.line([(150, 252), (372, 252)], 44)
    ic.detail(e, "teal", mode="d")
    ic.detail(lambda d: d.poly(bez((84, 336), (170, 452), (340, 470), (432, 340), 30) + bez((432, 340), (350, 420), (190, 414), (84, 336), 30)), "green")
    stars(ic, [(116, 132, 8), (400, 118, 7)])
    return ic


@icon("mail")
def mail():
    ic = Icon()
    body = ic.part(lambda d: d.rrect((28, 96, 470, 410), 40), "indigo")
    inn = ic.inner(body, 5)
    ic.part(lambda d: d.poly([(28, 96), (470, 96), (249, 296)]), "violet", clip=inn, rimw=3.5, rimc=(150, 200, 255), glow=False)
    ic.detail(lambda d: (d.line([(40, 398), (184, 256)], 6), d.line([(458, 398), (314, 256)], 6)), (120, 110, 245), clip=inn)
    ic.part(lambda d: d.circle(394, 374, 96), "deep", rimw=5)
    ic.detail(lambda d: d.ring(394, 374, 44, 30), "cyan")
    ic.detail(lambda d: d.sparkle(456, 70, 24), "orange")
    return ic


@icon("camera")
def camera():
    ic = Icon()
    ic.part(lambda d: d.rrect((166, 70, 346, 160), 28), "indigo")
    body = ic.part(lambda d: d.rrect((24, 120, 488, 438), 54), "deep")
    ic.detail(lambda d: d.circle(420, 178, 16), "orange")
    ic.detail(lambda d: d.rrect((60, 162, 120, 184), 10), (110, 100, 245))
    ic.part(lambda d: d.circle(256, 284, 128), "violet", rimw=4)
    ic.part(lambda d: d.circle(256, 284, 96), "night", rimw=3, rimc=(70, 160, 235), glow=False)
    ic.part(lambda d: d.circle(256, 284, 60), "blue", rimw=3, rimc=(200, 240, 255), glow=False)
    ic.detail(lambda d: d.ellipse((214, 238, 250, 262)), (230, 250, 255))
    ic.detail(lambda d: d.circle(280, 314, 8), (230, 250, 255))
    return ic


@icon("mediaplayer")
def mediaplayer():
    ic = Icon()
    cx, cy, rx, ry, tilt = 256, 262, 232, 66, -22
    def half(a0, a1):
        def f(d):
            d.line([(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in [a0 + (a1 - a0) * i / 80 for i in range(81)]], 24)
        return f
    ic.detail(half(180, 360), (150, 120, 255), rot=(tilt, cx, cy))
    ic.part(lambda d: d.circle(cx, cy, 156), "violet", mode="d")
    ic.detail(half(0, 180), "cyan", rot=(tilt, cx, cy))
    tri = [(214, 192), (214, 332), (322, 262)]
    ic.part(lambda d: rpoly(d, [(224, 206), (224, 318), (312, 262)], 12), "orange", rimw=3, rimc=(255, 235, 190), glow=False)
    stars(ic, [(96, 110, 9), (430, 400, 8), (70, 400, 6)])
    return ic


@icon("recorder")
def recorder():
    ic = Icon()
    cap = ic.part(lambda d: d.rrect((184, 30, 328, 272), 72), "violet")
    inn = ic.inner(cap, 4)
    for y in (88, 132, 176, 220):
        ic.detail(lambda d, y=y: d.line([(150, y), (362, y)], 9, caps=False), (30, 20, 110), clip=inn)
    ic.part(lambda d: d.arc(256, 216, 118, 8, 172, 28), "cyan", rimw=3, glow=True)
    ic.part(lambda d: d.line([(256, 340), (256, 420)], 28), "cyan", rimw=3)
    ic.part(lambda d: d.line([(168, 444), (344, 444)], 32), "cyan", rimw=3)
    for a0, a1, c in ((155, 205, "orange"), (-25, 25, "orange")):
        ic.detail(lambda d, a0=a0, a1=a1: d.arc(256, 150, 196, a0, a1, 16), c)
    for a0, a1, c in ((165, 195, "pink"), (-15, 15, "pink")):
        ic.detail(lambda d, a0=a0, a1=a1: d.arc(256, 150, 232, a0, a1, 12), c)
    return ic


@icon("maps")
def maps():
    ic = Icon()
    P = [([(30, 140), (172, 100), (172, 408), (30, 450)], "deep"),
         ([(172, 100), (340, 142), (340, 450), (172, 408)], "indigo"),
         ([(340, 142), (482, 104), (482, 412), (340, 450)], "deep")]
    for pts, f in P:
        ic.part(lambda d, pts=pts: d.poly(pts), f, rimw=3.5)
    route = [(64, 380), (130, 330), (210, 350), (270, 310), (330, 372), (400, 330), (450, 280)]
    for a, b in zip(route[:-1], route[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = int(L // 34)
        for i in range(n):
            t0, t1 = i / n, (i + 0.55) / n
            ic.detail(lambda d, a=a, b=b, t0=t0, t1=t1: d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], 11), CYAN)
    def pin(d):
        d.circle(262, 168, 70)
        d.poly(bez((196, 200), (210, 250), (240, 280), (262, 332), 14) + bez((262, 332), (290, 280), (316, 250), (328, 200), 14))
    ic.part(pin, "orange", rimc=(255, 235, 190))
    ic.detail(lambda d: d.circle(262, 168, 28), (60, 20, 110))
    return ic


@icon("weather")
def weather():
    ic = Icon()
    for a in range(0, 360, 45):
        r0, r1 = 118, 152
        ic.detail(lambda d, a=a: d.line([(168 + r0 * math.cos(math.radians(a)), 168 + r0 * math.sin(math.radians(a))),
                                         (168 + r1 * math.cos(math.radians(a)), 168 + r1 * math.sin(math.radians(a)))], 16), (255, 190, 70))
    ic.part(lambda d: d.circle(168, 168, 92), "orange", rimc=(255, 235, 190))
    ic.part(lambda d: cloud(d, 14, 40, 1.0), "lav", rimw=5)
    stars(ic, [(430, 110, 10), (470, 190, 6)])
    return ic


@icon("xbox")
def xbox():
    ic = Icon()
    ic.part(lambda d: d.circle(256, 256, 226), ((60, 205, 110), (10, 80, 70)))
    ic.detail(lambda d: d.ring(256, 256, 184, 10), (190, 255, 215))
    cl = ic.mask(lambda d: d.circle(256, 256, 176))
    ic.detail(lambda d: (d.line([(110, 110), (402, 402)], 62, caps=False), d.line([(402, 110), (110, 402)], 62, caps=False)), "white", clip=cl)
    return ic


@icon("phonelink")
def phonelink():
    ic = Icon()
    mon = ic.part(lambda d: d.rrect((24, 70, 370, 336), 28), "deep")
    ic.part(lambda d: d.rrect((50, 96, 344, 310), 14), ((14, 24, 100), (110, 50, 200)), rimw=3, rimc=(70, 160, 235), glow=False)
    planet(ic, 190, 205, 34, ring=True, tilt=-18)
    ic.part(lambda d: d.poly([(150, 336), (244, 336), (262, 392), (132, 392)]), "indigo", rimw=3.5)
    ic.part(lambda d: d.rrect((84, 384, 310, 414), 15), "lav", rimw=3.5)
    ph = ic.part(lambda d: d.rrect((296, 150, 468, 482), 40), "violet")
    ic.part(lambda d: d.rrect((314, 182, 450, 440), 18), "night", rimw=3, rimc=(70, 160, 235), glow=False)
    ic.detail(lambda d: d.line([(358, 164), (406, 164)], 9), (220, 215, 255))
    ic.detail(lambda d: d.sparkle(382, 311, 36), "cyan")
    ic.detail(lambda d: d.arc(430, 100, 40, 190, 340, 12), (255, 190, 70))
    ic.detail(lambda d: d.arc(430, 100, 76, 190, 340, 12), (255, 150, 50))
    return ic


@icon("teams")
def teams():
    ic = Icon()
    ic.part(lambda d: (d.circle(398, 110, 56), d.rrect((296, 180, 494, 396), 80)), "lav")
    ic.part(lambda d: d.rrect((26, 126, 338, 450), 46), ((120, 66, 240), (66, 40, 190)))
    ic.detail(lambda d: (d.line([(98, 214), (266, 214)], 54), d.line([(182, 214), (182, 380)], 54)), "white")
    ic.detail(lambda d: d.circle(398, 110, 20), (110, 60, 220))
    return ic


@icon("clipchamp")
def clipchamp():
    ic = Icon()
    base = ic.part(lambda d: d.rrect((44, 208, 468, 462), 38), "violet")
    clap = ic.part(lambda d: d.rrect((44, 90, 468, 186), 24), "night", rot=(7, 44, 190))
    cm = ic.mask(lambda d: d.rrect((44, 90, 468, 186), 24), rot=(7, 44, 190))
    ic.detail(lambda d: [d.poly([(x, 60), (x + 50, 60), (x + 14, 240), (x - 36, 240)]) for x in range(70, 520, 110)], "cyan", clip=ic.inner(cm, 5))
    ic.detail(lambda d: [d.poly([(x + 50, 60), (x + 110, 60), (x + 74, 240), (x + 14, 240)]) for x in range(70, 520, 110)], "pink", clip=ic.inner(cm, 5))
    ic.part(lambda d: rpoly(d, [(212, 282), (212, 392), (316, 337)], 14), "white", rimw=3, rimc=(180, 220, 255), glow=False)
    return ic


@icon("recyclebin")
def recyclebin():
    ic = Icon()
    ic.part(lambda d: d.rrect((190, 40, 322, 104), 22), "lav", rimw=3.5)
    ic.part(lambda d: rpoly(d, [(112, 168), (400, 168), (372, 450), (140, 450)], 18), "deep")
    ic.part(lambda d: d.rrect((60, 100, 452, 160), 26), "indigo")
    cx, cy, r = 256, 312, 68
    for s in (270, 30, 150):
        e = s + 92
        ic.detail(lambda d, s=s: d.arc(cx, cy, r, s + 12, s + 92, 24, caps=False), "green")
        px, py = cx + r * math.cos(math.radians(e)), cy + r * math.sin(math.radians(e))
        tx, ty = -math.sin(math.radians(e)), math.cos(math.radians(e))
        nx, ny = math.cos(math.radians(e)), math.sin(math.radians(e))
        ic.detail(lambda d, px=px, py=py, tx=tx, ty=ty, nx=nx, ny=ny: d.poly([(px + tx * 38, py + ty * 38), (px + nx * 32, py + ny * 32), (px - nx * 32, py - ny * 32)]), "green")
    return ic


@icon("security")
def security():
    ic = Icon()
    def shield(k, cy0=0):
        def f(d):
            right = bez((256, 36), (310, 84), (380, 104), (450, 104), 14) + bez((450, 104), (456, 310), (370, 420), (256, 482), 20)
            pts = right + [(512 - x, y) for x, y in reversed(right)]
            d.poly([(256 + (x - 256) * k, 259 + (y - 259) * k + cy0) for x, y in pts])
        return f
    ic.part(shield(1.0), "deep")
    ic.part(shield(0.8, 6), "psblue", rimw=3, rimc=(120, 190, 255), glow=False)
    ic.detail(lambda d: d.line([(168, 262), (234, 328), (350, 190)], 40), "cyan")
    ic.detail(lambda d: d.sparkle(398, 70, 22), "orange")
    return ic


@icon("copilot")
def copilot():
    ic = Icon()
    ic.part(lambda d: (d.rrect((30, 50, 482, 390), 96), d.poly([(110, 372), (96, 476), (216, 386)])), "indigo")
    cp = ((90, 235, 255), (200, 90, 255))
    ic.detail(lambda d: d.sparkle(262, 214, 118, 128), cp, mode="d")
    ic.detail(lambda d: d.sparkle(398, 108, 36), "orange")
    ic.detail(lambda d: d.sparkle(120, 300, 26), "pink")
    return ic


@icon("gethelp")
def gethelp():
    ic = Icon()
    ic.part(lambda d: (d.rrect((30, 44, 482, 388), 86), d.poly([(110, 370), (92, 476), (222, 386)])), "violet")
    def q(d):
        d.arc(256, 176, 58, 170, 360, 34)
        d.arc(256, 176, 58, 0, 70, 34)
        d.line([(300, 214), (256, 252), (256, 270)], 34)
        d.circle(256, 324, 20)
    ic.detail(q, "cyan")
    stars(ic, [(98, 100, 8), (410, 320, 7)])
    return ic


@icon("tips")
def tips():
    ic = Icon()
    for a in (200, 235, 270, 305, 340):
        r0, r1 = 168, 214
        ic.detail(lambda d, a=a: d.line([(256 + r0 * math.cos(math.radians(a)), 214 + r0 * math.sin(math.radians(a))),
                                         (256 + r1 * math.cos(math.radians(a)), 214 + r1 * math.sin(math.radians(a)))], 16), (255, 190, 70))
    def bulb(d):
        d.circle(256, 214, 130)
        d.poly(bez((150, 290), (170, 330), (190, 340), (192, 372), 10) + [(322, 372)] + bez((322, 372), (324, 340), (344, 330), (362, 290), 10))
    ic.part(bulb, "yellow", rimc=(255, 250, 200))
    ic.detail(lambda d: d.line([(224, 318), (224, 238), (256, 204), (288, 238), (288, 318)], 12), (255, 120, 20))
    ic.part(lambda d: d.rrect((190, 372, 322, 414), 18), "lav", rimw=3.5)
    ic.part(lambda d: d.rrect((214, 416, 298, 462), 22), "lav", rimw=3.5)
    return ic


@icon("regedit")
def regedit():
    ic = Icon()
    for a, b in (((256, 174), (256, 250)), ((78, 250), (434, 250)), ((78, 250), (78, 310)), ((256, 250), (256, 310)), ((434, 250), (434, 310))):
        ic.part(lambda d, a=a, b=b: d.line([a, b], 12), (120, 110, 245), rimw=2.5)
    cube(ic, 256, 108, 70)
    for x in (78, 256, 434):
        cube(ic, x, 394, 66, ("lav", "violet", "indigo") if x != 256 else ("orange", "pink", "violet"))
    return ic


@icon("charmap")
def charmap():
    ic = Icon()
    wm = ic.part(lambda d: d.rrect((26, 48, 486, 464), 40), "deep")
    inn = ic.inner(wm, 5)
    ic.detail(lambda d: d.rect((26, 48, 486, 108)), "violet", clip=inn)
    ic.detail(lambda d: d.line([(60, 78), (180, 78)], 12), CYAN)
    f = font(SANS_BOLD, 40)
    glyphs = "\u03b1\u03b2\u03c0\u03a3\u00a9\u00e4\u221e\u2665\u00b6\u00a7\u00f1\u03a9"
    k = 0
    for r_ in range(3):
        for c_ in range(4):
            x, y = 50 + c_ * 104, 132 + r_ * 108
            ic.detail(lambda d, x=x, y=y: d.rrect((x, y, x + 88, y + 92), 14), "indigo")
            ic.detail(lambda d, x=x, y=y, g=glyphs[k]: d.text((x + 44, y + 48), g, f, "mm"), (205, 200, 255))
            k += 1
    ic.part(lambda d: d.rrect((190, 196, 358, 392), 24), "violet", rimw=4)
    f2 = font(SANS_BOLD, 140)
    ic.detail(lambda d: d.text((274, 296), "\u03a9", f2, "mm"), CYAN)
    return ic


@icon("magnifier")
def magnifier():
    ic = Icon()
    ic.part(lambda d: d.line([(330, 330), (440, 440)], 66), "orange", rimc=(255, 225, 160))
    ic.part(lambda d: d.circle(206, 206, 150), ((16, 26, 100), (90, 46, 190)), rimw=3, rimc=(70, 160, 235), glow=False)
    ic.part(lambda d: d.ring(206, 206, 150, 44), "cyan", rimw=4)
    ic.detail(lambda d: (d.line([(146, 206), (266, 206)], 26), d.line([(206, 146), (206, 266)], 26)), (240, 250, 255))
    stars(ic, [(118, 120, 8), (292, 118, 6), (130, 290, 6)])
    return ic


@icon("stickynotes")
def stickynotes():
    ic = Icon()
    note = ic.part(lambda d: rpoly(d, [(76, 76), (436, 76), (436, 320), (320, 436), (76, 436)], 22), "yellow")
    inn = ic.inner(note, 5)
    ic.detail(lambda d: d.poly([(310, 446), (310, 330), (446, 330)]), ((255, 170, 50), (230, 110, 20)), clip=ic.inner(ic.mask(lambda d: rpoly(d, [(76, 76), (436, 76), (436, 320), (320, 436), (76, 436)], 22)), 0))
    for y, x1 in ((150, 360), (218, 360), (286, 240)):
        ic.detail(lambda d, y=y, x1=x1: d.line([(130, y), (x1, y)], 18), (150, 100, 40))
    ic.detail(lambda d: d.line([(130, 354), (200, 354)], 18), (150, 100, 40))
    return ic


@icon("todo")
def todo():
    ic = Icon()
    ic.part(lambda d: d.circle(256, 256, 226), "indigo")
    ic.detail(lambda d: d.line([(126, 266), (222, 358), (396, 160)], 60), "cyan")
    ic.detail(lambda d: d.sparkle(392, 392, 30), "orange")
    ic.detail(lambda d: d.sparkle(120, 130, 22), (230, 245, 255))
    return ic


@icon("onedrive")
def onedrive():
    ic = Icon()
    ic.part(lambda d: cloud(d, 14, 6, 1.0), "blue", rimw=5)
    ic.detail(lambda d: d.line([(262, 396), (262, 322)], 28), "white")
    ic.detail(lambda d: d.poly([(208, 336), (316, 336), (262, 270)]), "white")
    stars(ic, [(410, 124, 10), (96, 190, 7)])
    return ic