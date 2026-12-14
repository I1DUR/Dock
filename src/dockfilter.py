"""Icon filters for Dock: Tinted, Dark, Monochrome and Glow, plus brightness / saturation / strength.

Pure Qt (QImage + QPainter composition modes): no extra packages, no per-pixel Python loops.
Every filter runs once per icon on its 256 px source image; the smaller sizes are scaled from
that result and cached per icon (the cache is dropped whenever the settings change, see GEN).
Alpha is never touched by the colour steps: the colours are processed on an opaque copy and the
original alpha is put back at the end, so icon edges stay as crisp as they were.
"""
import math

from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QGridLayout, QLabel, QPushButton, QSlider, QVBoxLayout)

FILTERS = (("none", "None"), ("tinted", "Tinted"), ("dark", "Dark"),
           ("mono", "Monochrome"), ("glow", "Glow"))
TINT_PRESETS = (("Space blue", "#6ee6ff"), ("Nebula purple", "#a678ff"),
                ("Cyan", "#00ebff"), ("Rose", "#ff78aa"))
DEFAULT_TINT = "#6ee6ff"
GLOW_RIM = QColor(110, 230, 255)

CM = QPainter.CompositionMode
FMT_PM = QImage.Format.Format_ARGB32_Premultiplied

GEN = 0                  # bumped whenever the settings change; items drop their cache when it differs
_state = {"name": "none", "tint": QColor(DEFAULT_TINT), "b": 1.0, "s": 1.0, "k": 1.0}


def configure(cfg):
    """Read the filter settings from the config and invalidate every cached image."""
    global GEN
    name = cfg.get("icon_filter", "none")
    _state["name"] = name if name in dict(FILTERS) else "none"
    c = QColor(str(cfg.get("tint_color", DEFAULT_TINT)))
    _state["tint"] = c if c.isValid() else QColor(DEFAULT_TINT)
    _state["b"] = _pct(cfg.get("filter_brightness"), 50, 150) / 100.0
    _state["s"] = _pct(cfg.get("filter_saturation"), 0, 200) / 100.0
    _state["k"] = _pct(cfg.get("filter_strength"), 0, 100) / 100.0
    GEN += 1


def _pct(v, lo, hi):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return 100


def enabled():
    return _state["name"] != "none" or _state["b"] != 1.0 or _state["s"] != 1.0


def uses_strength(name=None):
    return (name or _state["name"]) in ("tinted", "dark")


# ---- the pixel work ------------------------------------------------------------------------
def _opaque(img):
    """The icon's colours without alpha (straight, not premultiplied), as an opaque image."""
    return img.convertToFormat(QImage.Format.Format_ARGB32).convertToFormat(QImage.Format.Format_RGB32)


def _gray(rgb):
    return rgb.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_RGB32)


def _blend(dst, mode, src=None, color=None, opacity=1.0):
    p = QPainter(dst)
    p.setCompositionMode(mode)
    p.setOpacity(opacity)
    if src is not None:
        p.drawImage(0, 0, src)
    else:
        p.fillRect(dst.rect(), color)
    p.end()


def _saturate(rgb, s):
    if s < 1.0:
        out = _gray(rgb)
        _blend(out, CM.CompositionMode_SourceOver, src=rgb, opacity=s)
        return out
    out = rgb.copy()
    _blend(out, CM.CompositionMode_Overlay, src=rgb, opacity=min(1.0, s - 1.0))
    return out


def _tinted(rgb, tint, k):
    g = _gray(rgb)
    _blend(g, CM.CompositionMode_Screen, src=g, opacity=0.85)          # lift the midtones so the hue reads
    _blend(g, CM.CompositionMode_Multiply, color=tint)                 # luminance -> one hue
    if k >= 1.0:
        return g
    out = rgb.copy()
    _blend(out, CM.CompositionMode_SourceOver, src=g, opacity=k)
    return out


def _dark(rgb, k):
    out = rgb.copy()
    _blend(out, CM.CompositionMode_Overlay, src=rgb, opacity=0.35 * k)    # a touch more contrast + colour
    v = int(round(255 * (1.0 - 0.45 * k)))
    _blend(out, CM.CompositionMode_Multiply, color=QColor(v, v, v))      # dim
    return out


def _brightness(rgb, b):
    if b < 1.0:
        v = int(round(255 * b))
        _blend(rgb, CM.CompositionMode_Multiply, color=QColor(v, v, v))
    else:
        v = int(round(255 * (b - 1.0) * 0.45))
        _blend(rgb, CM.CompositionMode_Screen, color=QColor(v, v, v))


def _with_alpha(rgb, src):
    out = rgb.convertToFormat(FMT_PM)
    _blend(out, CM.CompositionMode_DestinationIn, src=src)
    return out


def _glow(img):
    """A thin glowing rim round the icon's alpha silhouette (the icon shrinks a little to make room)."""
    S = img.width()
    inner = int(S * 0.86)
    off = (S - inner) / 2.0
    canvas = QImage(S, S, FMT_PM)
    canvas.fill(0)
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(QRectF(off, off, inner, inner), img)
    p.end()
    sil = QImage(S, S, FMT_PM)                       # the silhouette, painted in the rim colour
    sil.fill(0)
    p = QPainter(sil)
    p.drawImage(0, 0, canvas)
    p.setCompositionMode(CM.CompositionMode_SourceIn)
    p.fillRect(sil.rect(), GLOW_RIM)
    p.end()
    rim = QImage(S, S, FMT_PM)                       # the silhouette grown outwards = the rim
    rim.fill(0)
    r = max(2.0, S * 0.02)
    p = QPainter(rim)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    for i in range(16):
        a = 2 * math.pi * i / 16
        p.drawImage(QPointF(r * math.cos(a), r * math.sin(a)), sil)
    p.end()
    soft = rim.scaled(S // 10, S // 10, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    soft = soft.scaled(S, S, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    out = QImage(S, S, FMT_PM)
    out.fill(0)
    p = QPainter(out)
    p.setOpacity(0.8)
    p.drawImage(0, 0, soft)
    p.setOpacity(0.95)
    p.drawImage(0, 0, rim)
    p.setOpacity(1.0)
    p.drawImage(0, 0, canvas)
    p.end()
    return out


def apply(src, bundled=False):
    """Filtered copy of a 256 px ARGB32_Premultiplied icon image (alpha kept).

    bundled: the image is one of Dock's own themed icons, which already carry their rim,
    so Glow leaves their silhouette alone (brightness / saturation still apply).
    """
    st = _state
    name = st["name"]
    rgb = _opaque(src)
    if st["s"] != 1.0:
        rgb = _saturate(rgb, st["s"])
    if name == "tinted":
        rgb = _tinted(rgb, st["tint"], st["k"])
    elif name == "dark":
        rgb = _dark(rgb, st["k"])
    elif name == "mono":
        rgb = _gray(rgb)
    if st["b"] != 1.0:
        _brightness(rgb, st["b"])
    out = _with_alpha(rgb, src)
    if name == "glow" and not bundled:
        out = _glow(out)
    return out


# ---- the "Adjust..." dialog ------------------------------------------------------------------
class AdjustDialog(QDialog):
    """Brightness / saturation / strength sliders. 'changed' fires on every move (the dock debounces)."""
    changed = pyqtSignal()

    def __init__(self, cfg, parent=None):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint)
        self.cfg = cfg
        self.setWindowTitle("Adjust icon filter")
        self.setModal(True)
        self.initial = (cfg.get("filter_brightness", 100), cfg.get("filter_saturation", 100),
                        cfg.get("filter_strength", 100))
        lay = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        lay.addLayout(grid)
        self.rows = {}
        for r, (key, label, lo, hi) in enumerate((("filter_brightness", "Brightness", 50, 150),
                                                  ("filter_saturation", "Saturation", 0, 200),
                                                  ("filter_strength", "Tint strength", 0, 100))):
            name = QLabel(label)
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(lo, hi)
            sl.setValue(_pct(cfg.get(key), lo, hi))
            sl.setMinimumWidth(240)
            val = QLabel("%d%%" % sl.value())
            val.setMinimumWidth(42)
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sl.valueChanged.connect(lambda v, key=key, val=val: self._moved(key, val, v))
            grid.addWidget(name, r, 0)
            grid.addWidget(sl, r, 1)
            grid.addWidget(val, r, 2)
            self.rows[key] = (sl, val)
        strength_on = uses_strength(cfg.get("icon_filter", "none"))
        self.rows["filter_strength"][0].setEnabled(strength_on)
        hint = QLabel("Tint strength is used by the Tinted and Dark filters.")
        hint.setStyleSheet("color: #8c8c92;")
        lay.addWidget(hint)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        reset = QPushButton("Reset")
        btns.addButton(reset, QDialogButtonBox.ButtonRole.ResetRole)
        reset.clicked.connect(self._reset)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _moved(self, key, label, v):
        label.setText("%d%%" % v)
        self.cfg[key] = int(v)
        self.changed.emit()

    def _reset(self):
        for key, (sl, _val) in self.rows.items():
            sl.setValue(100)

    def reject(self):
        self.cfg["filter_brightness"], self.cfg["filter_saturation"], self.cfg["filter_strength"] = self.initial
        self.changed.emit()
        super().reject()
