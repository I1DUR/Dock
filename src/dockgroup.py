"""App groups for Dock: iPhone-style folders of pinned apps.

A group is one slot in the dock that shows tiny previews of the apps inside it (2x2 for up to
four, 3x3 for more) inside a thin glowing rim. Clicking it opens a small popup grid. Everything
here is plain Qt painting: no extra packages, no network, and no timers run while it's idle.

Config: a group is stored in "items" as {"kind": "group", "name": "...", "items": [pins...]}.
"""
import math

from PyQt6.QtCore import Qt, QPointF, QRectF, QSize
from PyQt6.QtGui import QColor, QCursor, QFont, QFontMetrics, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QMenu, QWidget

import dockfilter

RIM = (110, 230, 255)            # theme blue
LEVELS = (256, 192, 128, 96, 72, 48, 32)
make_shadow = None               # set by dock.py (shared drop-shadow maker)
DEFAULT_NAME = "Group"


def rim_path(r, radius):
    path = QPainterPath()
    path.addRoundedRect(r, radius, radius)
    return path


def paint_rim(p, r, S, fill=True):
    """The group's transparent tile: a faint glass wash and a thin glowing blue rim."""
    path = rim_path(r, r.width() * 0.24)
    if fill:
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor(RIM[0], RIM[1], RIM[2], 30))
        g.setColorAt(1.0, QColor(16, 36, 72, 44))
        p.fillPath(path, g)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for w, a in ((S * 0.055, 22), (S * 0.032, 46), (S * 0.017, 100)):
        p.setPen(QPen(QColor(RIM[0], RIM[1], RIM[2], a), max(1.0, w)))
        p.drawPath(path)
    p.setPen(QPen(QColor(200, 246, 255, 235), max(1.0, S * 0.0085)))
    p.drawPath(path)


class GroupItem:
    """Duck-types DockItem (kind "pin") so the dock lays it out, drags and magnifies it like an icon."""
    kind = "pin"
    is_group = True

    def __init__(self, name, members):
        self.name = (name or "").strip() or DEFAULT_NAME
        self.members = list(members)
        self.hint_exe = ""
        self.title = ""
        self.default_icon = False
        self.key = None
        self.path = ""
        self.launch = None
        self.args = ""
        self.match = {}
        self.exe = None
        self.running = False
        self.hwnds = []          # never: a group has no windows of its own (so no window previews)
        self.proc_exes = set()
        self.bounce_start = None
        self.p = 1.0
        self.target = 1.0
        self.missing = False
        self.is_dir = False
        self.bundled = False
        self.levels = []
        self.shadow = None
        self._cache = {}
        self._gen = None
        self.invalidate()

    @property
    def data(self):
        return {"kind": "group", "name": self.name, "items": [dict(m.data) for m in self.members]}

    def grid(self):
        return 2 if len(self.members) <= 4 else 3

    def invalidate(self):
        """Drop cached pictures (members, their icons or their filter settings changed)."""
        self._cache = {}
        self._gen = None
        base = self._compose(256, filtered=False)
        self.levels = [(256, base)]
        if make_shadow is not None:
            self.shadow = make_shadow(base)

    def update_running(self):
        running = any(m.running for m in self.members)
        changed = running != self.running
        self.running = running
        return changed

    def _compose(self, S, filtered=True):
        img = QImage(S, S, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        inset = S * 0.07
        r = QRectF(inset, inset, S - 2 * inset, S - 2 * inset)
        paint_rim(p, r, S)
        n = self.grid()
        pad = r.width() * (0.13 if n == 2 else 0.10)
        gap = r.width() * (0.07 if n == 2 else 0.045)
        cell = (r.width() - 2 * pad - (n - 1) * gap) / n
        for i, m in enumerate(self.members[:n * n]):
            row, col = divmod(i, n)
            box = QRectF(r.left() + pad + col * (cell + gap), r.top() + pad + row * (cell + gap), cell, cell)
            px = cell * 1.0
            if filtered:
                src = m.image_for(px)
            else:
                src = m.levels[0][1]
                for s, im in m.levels:
                    if s >= px:
                        src = im
            p.drawImage(box, src)
        p.end()
        return img

    def image_for(self, px):
        size = LEVELS[0]
        for s in LEVELS:
            if s >= px:
                size = s
        gen = dockfilter.GEN if dockfilter.enabled() else -1
        if gen != self._gen:
            self._cache, self._gen = {}, gen
        got = self._cache.get(size)
        if got is None:
            got = self._compose(size, filtered=True)
            self._cache[size] = got
        return got


# ---------------------------------------------------------------------------------------
# The popup grid (like an iPhone folder)
# ---------------------------------------------------------------------------------------
PAD = 16
TITLE_H = 34
RADIUS = 18


class GroupPopup(QWidget):
    def __init__(self, dock):
        flags = (Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.dock = dock
        self.group = None
        self.u = 0.0
        self.cells = []          # QRectF per member (display order)
        self.order = []          # member indices in display order (changes while dragging)
        self.hover_i = None
        self.press = None
        self.drag = None
        self.title_font = QFont("Segoe UI Semibold", 11)
        self.label_font = QFont("Segoe UI", 9)
        self.icon = 56
        self.cols = 1

    # ---- public --------------------------------------------------------------------
    def open_for(self, group, u):
        self.group, self.u = group, u
        self.press = self.drag = None
        self.hover_i = None
        self._relayout()
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def refresh(self):
        g = self.group
        if g is None or not self.isVisible():
            return
        if g not in self.dock.items:
            self.close()
            return
        self._relayout()
        self.update()

    # ---- layout --------------------------------------------------------------------
    def _metrics(self):
        self.icon = int(max(44, min(64, self.dock.B)))
        return self.icon + 40, self.icon + 34

    def _relayout(self):
        g = self.group
        n = len(g.members)
        self.cols = n if n <= 3 else (3 if n <= 9 else 4)
        rows = max(1, math.ceil(n / self.cols))
        cw, ch = self._metrics()
        fm = QFontMetrics(self.title_font)
        w = max(PAD * 2 + self.cols * cw, fm.horizontalAdvance(g.name) + PAD * 2 + 24)
        h = PAD + TITLE_H + rows * ch + PAD - 6
        self.order = list(range(n))
        self._place_cells(w)
        self.resize(int(w), int(h))
        self.move(self.dock._outside_pos(QSize(int(w), int(h)), self.u))

    def _place_cells(self, w):
        cw, ch = self._metrics()
        x0 = (w - self.cols * cw) / 2
        self.cells = []
        for k in range(len(self.group.members)):
            row, col = divmod(k, self.cols)
            self.cells.append(QRectF(x0 + col * cw, PAD + TITLE_H + row * ch, cw, ch))

    def _slot_at(self, pos, nearest=False):
        best, bd = None, 1e18
        for k, r in enumerate(self.cells):
            if r.contains(pos):
                return k
            d = (r.center().x() - pos.x()) ** 2 + (r.center().y() - pos.y()) ** 2
            if d < bd:
                best, bd = k, d
        return best if nearest else None

    # ---- painting --------------------------------------------------------------------
    def paintEvent(self, e):
        g = self.group
        if g is None:
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform |
                         QPainter.RenderHint.TextAntialiasing)
        dpr = self.devicePixelRatioF()
        r = QRectF(self.rect()).adjusted(2.5, 2.5, -2.5, -2.5)
        path = QPainterPath()
        path.addRoundedRect(r, RADIUS, RADIUS)
        p.fillPath(path, QColor(16, 20, 32, 232))
        for w, a in ((5.0, 26), (3.0, 52)):
            p.setPen(QPen(QColor(RIM[0], RIM[1], RIM[2], a), w))
            p.drawPath(path)
        p.setPen(QPen(QColor(RIM[0], RIM[1], RIM[2], 170), 1.0))
        p.drawPath(path)
        p.setFont(self.title_font)
        p.setPen(QColor(236, 246, 255))
        p.drawText(QRectF(PAD, PAD - 4, r.width() - 2 * PAD, TITLE_H - 4), Qt.AlignmentFlag.AlignCenter, g.name)
        fm = QFontMetrics(self.label_font)
        p.setFont(self.label_font)
        dragged = self.drag["m"] if self.drag else None
        for slot, mi in enumerate(self.order):
            if mi >= len(g.members):
                continue
            m = g.members[mi]
            cell = self.cells[slot]
            if self.hover_i == slot and self.drag is None:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(RIM[0], RIM[1], RIM[2], 34))
                p.drawRoundedRect(cell.adjusted(4, 2, -4, -2), 10, 10)
            ir = QRectF(cell.center().x() - self.icon / 2, cell.top() + 6, self.icon, self.icon)
            if m is dragged and self.drag.get("inside", True):
                p.setOpacity(0.25)
            if m is dragged and not self.drag.get("inside", True):
                p.setOpacity(0.12)
            p.drawImage(ir, m.image_for(self.icon * dpr))
            p.setOpacity(1.0)
            if m.running:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(245, 245, 245, 235))
                p.drawEllipse(QPointF(cell.center().x(), ir.bottom() + 5), 2.2, 2.2)
            p.setPen(QColor(232, 238, 248))
            text = fm.elidedText(m.name, Qt.TextElideMode.ElideRight, int(cell.width() - 8))
            p.drawText(QRectF(cell.left() + 4, ir.bottom() + 8, cell.width() - 8, fm.height() + 2),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, text)
        if self.drag is not None and self.drag.get("inside", True):
            pos = self.drag["pos"]
            p.setOpacity(0.92)
            p.drawImage(QRectF(pos.x() - self.icon / 2, pos.y() - self.icon / 2, self.icon, self.icon),
                        dragged.image_for(self.icon * dpr))
            p.setOpacity(1.0)

    # ---- mouse & keys ----------------------------------------------------------------
    def mouseMoveEvent(self, e):
        pos = e.position()
        if self.press is not None and e.buttons() & Qt.MouseButton.LeftButton:
            if self.drag is None and (abs(pos.x() - self.press["pos"].x()) + abs(pos.y() - self.press["pos"].y())) > 6:
                mi = self.order[self.press["slot"]]
                self.drag = {"m": self.group.members[mi], "pos": pos, "inside": True}
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
            if self.drag is not None:
                self._drag_move(pos, e.globalPosition())
                return
        slot = self._slot_at(pos)
        if slot != self.hover_i:
            self.hover_i = slot
            self.update()

    def _drag_move(self, pos, gpos):
        d = self.drag
        d["pos"] = pos
        inside = QRectF(self.rect()).contains(pos)
        d["inside"] = inside
        g = self.group
        if inside:
            self.dock._group_drag_over(None)
            target = self._slot_at(pos, nearest=True)
            src = g.members.index(d["m"])
            order = [i for i in range(len(g.members)) if i != src]
            order.insert(min(target, len(order)), src)
            self.order = order
        else:
            self.order = list(range(len(g.members)))
            self.dock._group_drag_over(gpos)
        self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        pos = e.position()
        if not QRectF(self.rect()).contains(pos):
            self.close()
            return
        slot = self._slot_at(pos)
        self.press = {"slot": slot, "pos": pos} if slot is not None else None

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        press, self.press = self.press, None
        d, self.drag = self.drag, None
        self.unsetCursor()
        g = self.group
        if d is not None:
            if d["inside"]:
                order = self.order
                g.members = [g.members[i] for i in order]
                self.order = list(range(len(g.members)))
                self.dock._group_changed(g)
            else:
                self.order = list(range(len(g.members)))
                self.dock._group_drop_out(g, d["m"], e.globalPosition())
            self.update()
            return
        if press is not None and self._slot_at(e.position()) == press["slot"]:
            m = g.members[self.order[press["slot"]]]
            self.close()
            self.dock._activate_member(g, m)

    def contextMenuEvent(self, e):
        g = self.group
        slot = self._slot_at(QPointF(e.pos()))
        menu = QMenu(self)
        if slot is not None:
            m = g.members[self.order[slot]]
            self.dock._item_menu(menu, m)
        else:
            self.dock._group_menu(menu, g)
        menu.exec(e.globalPos())
        self.refresh()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(e)

    def leaveEvent(self, e):
        if self.hover_i is not None and self.drag is None:
            self.hover_i = None
            self.update()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.press = self.drag = None
        self.dock._group_drag_over(None)
        self.dock._on_group_popup_hidden()
