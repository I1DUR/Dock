"""Window-preview popup for Dock: a row of live DWM thumbnails, like the Windows 11 taskbar.

Only documented DWM APIs are used (DwmRegisterThumbnail & co via ctypes). Nothing is captured
or injected: DWM itself draws each thumbnail into this popup. No timers run while it's hidden.
"""
import math

from PyQt6.QtCore import Qt, QPointF, QRect, QRectF, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import QWidget

import dockwin

CARD_W, CARD_H = 224, 178
THUMB_W, THUMB_H = 200, 120
PAD, GAP, SHADOW = 12, 10, 20
MAX_COLS, MAX_ROWS = 6, 4
HIDE_MS = 300
LIVE_MS = 700
ICON_GAP = 10          # space between the dock icon and the popup


class PreviewPopup(QWidget):
    def __init__(self, dock):
        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint |
                 Qt.WindowType.NoDropShadowWindowHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.dock = dock
        self.entry = None
        self.wins = []          # windows being shown (dicts with hwnd/title/iconic)
        self.more = 0
        self.thumbs = {}        # hwnd -> DWM thumbnail handle
        self.cards = []         # QRect per shown window, in widget coordinates
        self.hover_i = None
        self.hover_x = False
        self.anchor = QRect()
        self.edge = "bottom"
        self.avail = QRect()
        self.cols = 1
        self.font = QFont("Segoe UI", 9)
        self.more_font = QFont("Segoe UI", 8)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.setInterval(HIDE_MS)
        self.hide_timer.timeout.connect(self.hide_popup)
        self.live_timer = QTimer(self)          # only runs while the popup is visible
        self.live_timer.setInterval(LIVE_MS)
        self.live_timer.timeout.connect(dock._refresh_preview)

    # ---- public ---------------------------------------------------------------
    def show_for(self, entry, anchor, edge, avail, wins):
        self.hide_timer.stop()
        self.entry, self.anchor, self.edge, self.avail = entry, QRect(anchor), edge, QRect(avail)
        self.hover_i, self.hover_x = None, False
        self.set_windows(wins)
        if not self.isVisible():
            self.show()
            dockwin.set_topmost(int(self.winId()))
            self._sync_thumbs()
            self.live_timer.start()

    def set_windows(self, wins):
        if not wins:
            self.hide_popup()
            return
        cap_cols = max(1, min(MAX_COLS, (self.avail.width() - 2 * PAD - 8 + GAP) // (CARD_W + GAP)))
        cap_rows = max(1, min(MAX_ROWS, (self.avail.height() - 2 * PAD - 40 + GAP) // (CARD_H + GAP)))
        n = len(wins)
        self.cols = min(n, cap_cols)
        rows = min(math.ceil(n / self.cols), cap_rows)
        self.wins = [dict(w) for w in wins[:self.cols * rows]]
        self.more = n - len(self.wins)
        rows = math.ceil(len(self.wins) / self.cols)
        pw = PAD * 2 + self.cols * CARD_W + (self.cols - 1) * GAP
        ph = PAD * 2 + rows * CARD_H + (rows - 1) * GAP + (22 if self.more else 0)
        self.cards = []
        for i in range(len(self.wins)):
            r, c = divmod(i, self.cols)
            self.cards.append(QRect(SHADOW + PAD + c * (CARD_W + GAP), SHADOW + PAD + r * (CARD_H + GAP), CARD_W, CARD_H))
        self._panel = QRect(SHADOW, SHADOW, pw, ph)
        self._place(pw, ph)
        if self.isVisible():
            self._sync_thumbs()
        self.update()

    def schedule_hide(self):
        if self.isVisible():
            self.hide_timer.start()

    def cancel_hide(self):
        self.hide_timer.stop()

    def hide_popup(self):
        self.hide_timer.stop()
        self.live_timer.stop()
        self._drop_thumbs()
        was = self.isVisible()
        self.hide()
        self.entry, self.wins, self.cards = None, [], []
        if was:
            self.dock._on_preview_hidden()

    def hideEvent(self, e):
        self.live_timer.stop()
        self._drop_thumbs()
        super().hideEvent(e)

    # ---- layout ---------------------------------------------------------------
    def _place(self, pw, ph):
        a, av = self.anchor, self.avail
        if self.edge == "top":
            x, y = a.center().x() - pw // 2, a.bottom() + ICON_GAP
        elif self.edge == "bottom":
            x, y = a.center().x() - pw // 2, a.top() - ICON_GAP - ph
        elif self.edge == "left":
            x, y = a.right() + ICON_GAP, a.center().y() - ph // 2
        else:
            x, y = a.left() - ICON_GAP - pw, a.center().y() - ph // 2
        x = max(av.left() + 4, min(x, av.right() - pw - 4))
        y = max(av.top() + 4, min(y, av.bottom() - ph - 4))
        self.setGeometry(x - SHADOW, y - SHADOW, pw + 2 * SHADOW, ph + 2 * SHADOW)

    def _thumb_area(self, card):
        return QRect(card.x() + (CARD_W - THUMB_W) // 2, card.y() + 44, THUMB_W, THUMB_H)

    def _x_rect(self, card):
        return QRect(card.right() - 32, card.y() + 8, 24, 24)

    # ---- DWM thumbnails ---------------------------------------------------------
    def _sync_thumbs(self):
        hwnd = int(self.winId())
        dpr = self.devicePixelRatioF()
        keep = set()
        for w, card in zip(self.wins, self.cards):
            sh = w["hwnd"]
            area = self._thumb_area(card)
            handle = self.thumbs.get(sh)
            w["thumb"] = False
            if w.get("iconic"):
                if handle:
                    dockwin.thumb_unregister(handle)
                    self.thumbs.pop(sh, None)
                continue
            if handle is None:
                handle = dockwin.thumb_register(hwnd, sh)
                if handle is None:
                    continue
                self.thumbs[sh] = handle
            keep.add(sh)
            sw, sh_h = dockwin.thumb_size(handle)
            if sw <= 0 or sh_h <= 0:
                continue
            scale = min(area.width() / sw, area.height() / sh_h, 1.0 if max(sw, sh_h) < 100 else 99)
            tw, th = max(1, int(sw * scale)), max(1, int(sh_h * scale))
            left = area.x() + (area.width() - tw) // 2
            top = area.y() + (area.height() - th) // 2
            if dockwin.thumb_update(handle, left * dpr, top * dpr, (left + tw) * dpr, (top + th) * dpr):
                w["thumb"] = True
                w["trect"] = QRect(left, top, tw, th)
        for sh in list(self.thumbs):
            if sh not in keep:
                dockwin.thumb_unregister(self.thumbs.pop(sh))

    def _drop_thumbs(self):
        for handle in self.thumbs.values():
            dockwin.thumb_unregister(handle)
        self.thumbs.clear()

    # ---- painting ----------------------------------------------------------------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        panel = QRectF(self._panel)
        for i in range(SHADOW):                     # soft shadow
            a = int(46 * (1 - i / SHADOW) ** 2.2)
            p.setPen(QPen(QColor(0, 0, 0, a), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(panel.adjusted(-i, -i + 4, i, i + 4), 14 + i, 14 + i)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(QColor(28, 28, 34, 238))
        p.drawRoundedRect(panel.adjusted(.5, .5, -.5, -.5), 14, 14)
        dpr = self.devicePixelRatioF()
        fm = QFontMetrics(self.font)
        for i, (w, card) in enumerate(zip(self.wins, self.cards)):
            hot = i == self.hover_i
            if hot:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 30))
                p.drawRoundedRect(QRectF(card), 9, 9)
            if self.entry is not None:
                p.drawImage(QRectF(card.x() + 10, card.y() + 10, 18, 18), self.entry.image_for(18 * dpr))
            tw = CARD_W - 10 - 18 - 8 - 40
            p.setFont(self.font)
            p.setPen(QColor(245, 245, 245))
            p.drawText(QRect(card.x() + 36, card.y() + 8, tw, 22), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                       fm.elidedText(w["title"] or (self.entry.name if self.entry else ""), Qt.TextElideMode.ElideRight, tw))
            area = self._thumb_area(card)
            if not w.get("thumb"):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, 70))
                p.drawRoundedRect(QRectF(area), 6, 6)
                if self.entry is not None:
                    s = 64
                    p.drawImage(QRectF(area.center().x() - s / 2, area.center().y() - s / 2, s, s), self.entry.image_for(s * dpr))
            if hot:
                xr = self._x_rect(card)
                if self.hover_x:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(255, 255, 255, 55))
                    p.drawEllipse(QRectF(xr))
                p.setPen(QPen(QColor(255, 255, 255, 235), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                c = QPointF(xr.center().x() + .5, xr.center().y() + .5)
                p.drawLine(QPointF(c.x() - 4.5, c.y() - 4.5), QPointF(c.x() + 4.5, c.y() + 4.5))
                p.drawLine(QPointF(c.x() - 4.5, c.y() + 4.5), QPointF(c.x() + 4.5, c.y() - 4.5))
        if self.more:
            p.setFont(self.more_font)
            p.setPen(QColor(200, 200, 210))
            p.drawText(QRect(self._panel.x(), self._panel.bottom() - 24, self._panel.width(), 20), Qt.AlignmentFlag.AlignCenter,
                       "+%d more window%s" % (self.more, "" if self.more == 1 else "s"))

    # ---- mouse -------------------------------------------------------------------
    def _card_at(self, pos):
        for i, c in enumerate(self.cards):
            if c.contains(pos):
                return i
        return None

    def enterEvent(self, e):
        self.hide_timer.stop()

    def leaveEvent(self, e):
        if self.hover_i is not None:
            self.hover_i, self.hover_x = None, False
            self.update()
        self.hide_timer.start()

    def mouseMoveEvent(self, e):
        self.hide_timer.stop()
        pos = e.position().toPoint()
        i = self._card_at(pos)
        hx = i is not None and self._x_rect(self.cards[i]).contains(pos)
        if i != self.hover_i or hx != self.hover_x:
            self.hover_i, self.hover_x = i, hx
            self.update()

    def mousePressEvent(self, e):
        pos = e.position().toPoint()
        i = self._card_at(pos)
        if i is None:
            return
        hw = self.wins[i]["hwnd"]
        if e.button() == Qt.MouseButton.MiddleButton or (
                e.button() == Qt.MouseButton.LeftButton and self._x_rect(self.cards[i]).contains(pos)):
            dockwin.close_windows([hw])          # polite WM_CLOSE, never a force-kill
            QTimer.singleShot(500, self.dock._refresh_preview)
        elif e.button() == Qt.MouseButton.LeftButton:
            self.hide_popup()
            dockwin.focus_window(hw)
