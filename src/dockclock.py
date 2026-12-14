"""Clock styles for the clock at the far end of the dock.

Every style is a function that paints into a rectangle with QPainter, so new styles
only need a painter and an entry in STYLES. Nothing here animates: the dock repaints
the clock once a minute (or while the dock itself animates).
"""
import math
from datetime import datetime

from PyQt6.QtCore import Qt, QPointF, QRectF, QLocale, QDate
from PyQt6.QtGui import (QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen,
                         QRadialGradient, QLinearGradient)

STYLES = (("base", "Base"), ("galaxy", "Galaxy"), ("neon", "Neon"), ("orbit", "Orbit rings"))
STYLE_IDS = tuple(s for s, _ in STYLES)

RIM = (110, 230, 255)          # theme blue rim glow


def time_text(now, h24):
    h = now.hour if h24 else (now.hour % 12 or 12)
    return "%02d:%02d" % (h, now.minute)


def ampm(now):
    return "AM" if now.hour < 12 else "PM"


def date_text():
    return QLocale.system().toString(QDate.currentDate(), "ddd MMM d")


def full_date():
    return QLocale.system().toString(QDate.currentDate(), "dddd, MMMM d, yyyy")


def _glow_text(p, path, fill=QColor(255, 255, 255), rim=RIM):
    """Soft shadow, thin blue rim glow, then the fill."""
    p.save()
    p.translate(0, 1.2)
    p.fillPath(path, QColor(0, 0, 0, 120))
    p.restore()
    for wdt, alpha in ((3.2, 26), (2.0, 50), (1.0, 95)):
        p.strokePath(path, QPen(QColor(*rim, alpha), wdt, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.fillPath(path, fill)


def _fit(fonts_sizes, widths_fn, avail):
    pass


# ---- 1. Base ---------------------------------------------------------------------------
def paint_base(p, box, now, h24, dpr):
    across = box.height()
    tstr = time_text(now, h24)
    suffix = "" if h24 else ampm(now)
    dstr = date_text()
    ft = QFont("Segoe UI Semibold")
    ft.setPixelSize(max(8, int(round(across * 0.40))))
    fa = QFont("Segoe UI")
    fa.setPixelSize(max(6, int(round(across * 0.19))))
    fd = QFont("Segoe UI")
    fd.setPixelSize(max(6, int(round(across * 0.20))))
    gapx = max(2.0, across * 0.06) if suffix else 0.0

    def measure():
        mt, ma, md = QFontMetrics(ft), QFontMetrics(fa), QFontMetrics(fd)
        tw = mt.horizontalAdvance(tstr)
        aw = ma.horizontalAdvance(suffix) if suffix else 0
        return mt, ma, md, tw, aw, tw + gapx + aw, md.horizontalAdvance(dstr)

    mt, ma, md, tw, aw, row_w, dw = measure()
    widest = max(row_w, dw)
    avail_w = box.width() * 0.94
    if widest > avail_w:
        k = avail_w / widest
        for f in (ft, fa, fd):
            f.setPixelSize(max(6, int(f.pixelSize() * k)))
        gapx *= k
        mt, ma, md, tw, aw, row_w, dw = measure()
    th, dh = mt.height(), md.height()
    vgap = across * 0.02
    top = box.y() + (box.height() - (th + vgap + dh)) / 2
    cx = box.x() + box.width() / 2
    path = QPainterPath()
    x0 = cx - row_w / 2
    path.addText(QPointF(x0, top + mt.ascent()), ft, tstr)
    if suffix:
        path.addText(QPointF(x0 + tw + gapx, top + mt.ascent()), fa, suffix)
    path.addText(QPointF(cx - dw / 2, top + th + vgap + md.ascent()), fd, dstr)
    _glow_text(p, path)


# ---- 2. Galaxy -------------------------------------------------------------------------
_galaxy_cache = {}


def _galaxy_layer(px):
    """Static galaxy (arms, core, stars, rings) rendered once per pixel size."""
    img = _galaxy_cache.get(px)
    if img is not None:
        return img
    if len(_galaxy_cache) > 24:
        _galaxy_cache.clear()
    img = QImage(px, px, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    g = QPainter(img)
    g.setRenderHints(QPainter.RenderHint.Antialiasing)
    c = px / 2.0
    R = px * 0.47                      # outer ring radius
    # faint haze
    haze = QRadialGradient(QPointF(c, c), R)
    haze.setColorAt(0.0, QColor(90, 60, 170, 120))
    haze.setColorAt(0.55, QColor(30, 30, 100, 90))
    haze.setColorAt(1.0, QColor(10, 10, 40, 0))
    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(haze)
    g.drawEllipse(QPointF(c, c), R, R)
    # spiral arms: soft blobs along logarithmic spirals
    arms = ((QColor(40, 50, 140), 0.0), (QColor(140, 70, 200), math.pi), (QColor(60, 190, 230), math.pi * 0.5))
    for col, off in arms:
        for i in range(34):
            t = i / 33.0
            ang = off + t * 3.6
            rad = R * (0.16 + 0.70 * t)
            x = c + rad * math.cos(ang)
            y = c + rad * math.sin(ang)
            size = px * (0.075 - 0.03 * t)
            blob = QRadialGradient(QPointF(x, y), size)
            a = int(150 * (1 - 0.55 * t))
            blob.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), a))
            blob.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
            g.setBrush(blob)
            g.drawEllipse(QPointF(x, y), size, size)
    # star specks
    stars = ((0.30, 0.22, 1.0), (0.72, 0.27, 0.7), (0.80, 0.66, 1.1), (0.25, 0.74, 0.8),
             (0.55, 0.15, 0.6), (0.16, 0.48, 0.7), (0.66, 0.84, 0.6), (0.86, 0.45, 0.6))
    for sx, sy, ss in stars:
        x, y = sx * px, sy * px
        r = max(0.6, px * 0.012 * ss)
        halo = QRadialGradient(QPointF(x, y), r * 3)
        halo.setColorAt(0.0, QColor(255, 255, 255, 200))
        halo.setColorAt(1.0, QColor(200, 220, 255, 0))
        g.setBrush(halo)
        g.drawEllipse(QPointF(x, y), r * 3, r * 3)
        g.setBrush(QColor(255, 255, 255, 235))
        g.drawEllipse(QPointF(x, y), r, r)
    # glowing star core
    core = QRadialGradient(QPointF(c, c), px * 0.16)
    core.setColorAt(0.0, QColor(255, 255, 255, 255))
    core.setColorAt(0.3, QColor(255, 240, 200, 220))
    core.setColorAt(0.65, QColor(255, 190, 120, 90))
    core.setColorAt(1.0, QColor(255, 170, 100, 0))
    g.setBrush(core)
    g.drawEllipse(QPointF(c, c), px * 0.16, px * 0.16)
    # rings: inner orbit (hour) and outer ring (minute) with the blue rim glow
    g.setBrush(Qt.BrushStyle.NoBrush)
    g.setPen(QPen(QColor(255, 255, 255, 55), max(1.0, px * 0.008)))
    g.drawEllipse(QPointF(c, c), px * 0.27, px * 0.27)
    for wdt, alpha in ((px * 0.05, 30), (px * 0.03, 60), (px * 0.012, 150)):
        g.setPen(QPen(QColor(*RIM, alpha), max(1.0, wdt)))
        g.drawEllipse(QPointF(c, c), R, R)
    g.end()
    _galaxy_cache[px] = img
    return img


def _pos(c, r, ang):
    """ang in radians, 0 = 12 o'clock, clockwise."""
    return QPointF(c.x() + r * math.sin(ang), c.y() - r * math.cos(ang))


def paint_galaxy(p, box, now, h24, dpr):
    side = min(box.width(), box.height())
    px = max(8, int(round(side * dpr)))
    layer = _galaxy_layer(px)
    target = QRectF(box.center().x() - side / 2, box.center().y() - side / 2, side, side)
    p.drawImage(target, layer)
    c = target.center()
    hour = now.hour % 12 + now.minute / 60.0
    ha = hour / 12.0 * 2 * math.pi
    ma = now.minute / 60.0 * 2 * math.pi
    # hour: small orbiting planet on the inner ring
    hp = _pos(c, side * 0.27, ha)
    pr = max(1.6, side * 0.065)
    halo = QRadialGradient(hp, pr * 2.2)
    halo.setColorAt(0.0, QColor(255, 200, 120, 150))
    halo.setColorAt(1.0, QColor(255, 180, 100, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(halo)
    p.drawEllipse(hp, pr * 2.2, pr * 2.2)
    planet = QRadialGradient(QPointF(hp.x() - pr * 0.35, hp.y() - pr * 0.35), pr * 1.4)
    planet.setColorAt(0.0, QColor(255, 226, 170))
    planet.setColorAt(0.6, QColor(240, 150, 70))
    planet.setColorAt(1.0, QColor(150, 70, 40))
    p.setBrush(planet)
    p.setPen(QPen(QColor(255, 255, 255, 170), max(0.6, side * 0.012)))
    p.drawEllipse(hp, pr, pr)
    # minute: bright comet on the outer ring with a short tail
    R = side * 0.47
    for k in range(7, 0, -1):
        a = ma - k * 0.075
        tp = _pos(c, R, a)
        tr = max(0.6, side * 0.035 * (1 - k / 9.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(170, 235, 255, int(150 * (1 - k / 8.0))))
        p.drawEllipse(tp, tr, tr)
    mp = _pos(c, R, ma)
    mr = max(1.8, side * 0.06)
    glow = QRadialGradient(mp, mr * 2.4)
    glow.setColorAt(0.0, QColor(220, 250, 255, 220))
    glow.setColorAt(1.0, QColor(*RIM, 0))
    p.setBrush(glow)
    p.drawEllipse(mp, mr * 2.4, mr * 2.4)
    moon = QRadialGradient(QPointF(mp.x() - mr * 0.3, mp.y() - mr * 0.3), mr * 1.3)
    moon.setColorAt(0.0, QColor(255, 255, 255))
    moon.setColorAt(1.0, QColor(170, 225, 255))
    p.setBrush(moon)
    p.setPen(QPen(QColor(*RIM, 220), max(0.6, side * 0.012)))
    p.drawEllipse(mp, mr, mr)


# ---- 3. Neon ---------------------------------------------------------------------------
# segment order: a top, b upper right, c lower right, d bottom, e lower left, f upper left, g middle
SEGMENTS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg",
}
NEON_PRESETS = (("Electric cyan", "#00ebff"), ("Magenta", "#ff2bd6"), ("Purple", "#a64dff"),
                ("Green", "#39ff6a"), ("Amber", "#ffb000"), ("Red", "#ff3040"))
DEFAULT_NEON = "#00ebff"
NEON = QColor(DEFAULT_NEON)


def set_neon(hexv):
    """Choose the Neon clock colour; the glow, the dim 'off' segments and the AM/PM tint derive from it."""
    global NEON
    c = QColor(str(hexv))
    NEON = c if c.isValid() else QColor(DEFAULT_NEON)


def _neon(alpha=255):
    c = QColor(NEON)
    c.setAlpha(alpha)
    return c


def _neon_light(amount=0.78, alpha=255):
    """The colour lightened toward white (core tint and the AM/PM text fill)."""
    return QColor(*(int(v + (255 - v) * amount) for v in (NEON.red(), NEON.green(), NEON.blue())), alpha)


def _seg_polys(x, y, w, h, t):
    """Polygons for the 7 segments of a digit cell at (x, y) size (w, h), thickness t."""
    hh = h / 2.0
    s = t * 0.5

    def hbar(yy):
        return [QPointF(x + s, yy), QPointF(x + s + s, yy - s), QPointF(x + w - s - s, yy - s),
                QPointF(x + w - s, yy), QPointF(x + w - s - s, yy + s), QPointF(x + s + s, yy + s)]

    def vbar(xx, y0, y1):
        return [QPointF(xx, y0), QPointF(xx + s, y0 + s), QPointF(xx + s, y1 - s),
                QPointF(xx, y1), QPointF(xx - s, y1 - s), QPointF(xx - s, y0 + s)]

    return {
        "a": hbar(y + s), "g": hbar(y + hh), "d": hbar(y + h - s),
        "f": vbar(x + s, y + s, y + hh), "b": vbar(x + w - s, y + s, y + hh),
        "e": vbar(x + s, y + hh, y + h - s), "c": vbar(x + w - s, y + hh, y + h - s),
    }


def _draw_seg(p, pts, on):
    from PyQt6.QtGui import QPolygonF
    poly = QPolygonF(pts)
    p.setPen(Qt.PenStyle.NoPen)
    if not on:
        p.setBrush(_neon(28))
        p.drawPolygon(poly)
        return
    for wdt, alpha in ((5.0, 35), (3.0, 70)):
        p.setPen(QPen(_neon(alpha), wdt, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolygon(poly)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(NEON)
    p.drawPolygon(poly)
    p.setBrush(_neon_light(0.88, 170))
    p.drawPolygon(poly)   # bright core tint
    p.setBrush(NEON)
    p.drawPolygon(poly)


def neon_slot(h24):
    """Clock slot length of the Neon style on a horizontal dock, in icon sizes."""
    return 2.2 if h24 else 2.5


def paint_neon(p, box, now, h24, dpr):
    txt = time_text(now, h24)            # "HH:MM"
    across = box.height()
    suffix = "" if h24 else ampm(now)
    # layout: 4 digits + colon, optional small AM/PM column
    dh = across * 0.84            # digits + their glow fill about the height of an icon
    dw = dh * 0.52
    t = dh * 0.16
    gap = dw * 0.15
    colon_w = dw * 0.36
    suffix_w = dw * 0.5 if suffix else 0.0
    total = 4 * dw + 3 * gap + colon_w + (gap + suffix_w if suffix else 0.0)
    k = min(1.0, box.width() * 0.96 / total)
    dw, dh, t, gap, colon_w, suffix_w, total = (v * k for v in (dw, dh, t, gap, colon_w, suffix_w, total))
    x = box.center().x() - total / 2
    y = box.center().y() - dh / 2
    for ch in txt:
        if ch == "1":
            # a "1" only lights the right-hand segments; centre it in its cell so it
            # reads as a clean upright stroke instead of sitting off to one side
            segs = _seg_polys(x, y, dw, dh, t)
            shift = -(dw / 2.0 - t / 2.0)
            from PyQt6.QtGui import QPolygonF
            for name in "bc":
                pts = [QPointF(q.x() + shift, q.y()) for q in segs[name]]
                _draw_seg(p, pts, True)
            x += dw + gap
            continue
        if ch == ":":
            p.setPen(Qt.PenStyle.NoPen)
            r = t * 0.55
            for fy in (0.32, 0.68):
                cpt = QPointF(x + colon_w / 2, y + dh * fy)
                p.setBrush(_neon(60))
                p.drawEllipse(cpt, r * 2.0, r * 2.0)
                p.setBrush(NEON)
                p.drawEllipse(cpt, r, r)
            x += colon_w + gap
            continue
        segs = _seg_polys(x, y, dw, dh, t)
        on = SEGMENTS[ch]
        for name, pts in segs.items():
            if name not in on:
                _draw_seg(p, pts, False)
        for name, pts in segs.items():
            if name in on:
                _draw_seg(p, pts, True)
        x += dw + gap
    if suffix:
        f = QFont("Segoe UI Semibold")
        f.setPixelSize(max(6, int(round(dh * 0.26))))
        path = QPainterPath()
        fm = QFontMetrics(f)
        for i, ch in enumerate(suffix):
            path.addText(QPointF(x + (suffix_w - fm.horizontalAdvance(ch)) / 2,
                                 y + dh * (0.40 if i == 0 else 0.78) + fm.ascent() * 0.35), f, ch)
        p.setPen(Qt.PenStyle.NoPen)
        for wdt, alpha in ((3.0, 40), (1.5, 80)):
            p.strokePath(path, QPen(_neon(alpha), wdt))
        p.fillPath(path, _neon_light())


# ---- 4. Orbit rings --------------------------------------------------------------------
def paint_orbit(p, box, now, h24, dpr):
    side = min(box.width(), box.height())
    c = box.center()
    outer_w = max(2.0, side * 0.075)
    inner_w = max(1.8, side * 0.065)
    ro = side / 2 - outer_w / 2 - side * 0.03
    ri = ro - outer_w / 2 - inner_w / 2 - side * 0.05
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 38), outer_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawEllipse(c, ro, ro)
    p.setPen(QPen(QColor(255, 255, 255, 38), inner_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawEllipse(c, ri, ri)
    minutes = (now.minute + now.second / 60.0) / 60.0
    if h24:
        hours = (now.hour + now.minute / 60.0) / 24.0
    else:
        hours = (now.hour % 12 + now.minute / 60.0) / 12.0
    # start at 12 o'clock, clockwise (Qt angles: 1/16 degree, 0 = 3 o'clock, positive = counter-clockwise)
    start = 90 * 16
    if minutes > 0.002:
        for wdt, alpha in ((outer_w * 2.0, 45), (outer_w, 255)):
            col = QColor(*RIM, alpha) if alpha < 255 else QColor(0, 225, 255)
            p.setPen(QPen(col, wdt, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(c.x() - ro, c.y() - ro, 2 * ro, 2 * ro), start, -int(minutes * 360 * 16))
    if hours > 0.002:
        for wdt, alpha in ((inner_w * 2.0, 45), (inner_w, 255)):
            col = QColor(190, 120, 255, alpha) if alpha < 255 else QColor(176, 110, 255)
            p.setPen(QPen(col, wdt, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(c.x() - ri, c.y() - ri, 2 * ri, 2 * ri), start, -int(hours * 360 * 16))
    # time in the middle
    txt = time_text(now, h24)
    f = QFont("Segoe UI Semibold")
    f.setPixelSize(max(6, int(round(side * 0.21))))
    fm = QFontMetrics(f)
    avail = ri * 2 - inner_w - side * 0.04
    if fm.horizontalAdvance(txt) > avail:
        f.setPixelSize(max(5, int(f.pixelSize() * avail / fm.horizontalAdvance(txt))))
        fm = QFontMetrics(f)
    path = QPainterPath()
    path.addText(QPointF(c.x() - fm.horizontalAdvance(txt) / 2, c.y() + (fm.ascent() - fm.descent()) / 2), f, txt)
    _glow_text(p, path)


PAINTERS = {"base": paint_base, "galaxy": paint_galaxy, "neon": paint_neon, "orbit": paint_orbit}


def paint(p, box, style, h24, dpr, now=None):
    now = now or datetime.now()
    PAINTERS.get(style, paint_base)(p, box, now, h24, dpr)
