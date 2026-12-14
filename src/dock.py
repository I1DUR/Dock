"""Dock - a macOS-style floating dock for Windows 11.

A transparent, frameless, always-on-top window that shows only app icons:
pinned apps, a thin divider, then apps that are running but not pinned.
No admin, no code injection, no network: just PyQt6 + public Win32 APIs.
"""
import json
import math
import os
import sys
import time
from urllib.parse import urlparse

from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, QRect, QPoint, QLocale, QDate
from PyQt6.QtGui import (QActionGroup, QColor, QCursor, QFont, QFontMetrics, QGuiApplication,
                         QBrush, QIcon, QImage, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QRadialGradient, QRegion,
                         QPixmap, QTransform)
from PyQt6.QtWidgets import (QApplication, QColorDialog, QFileDialog, QInputDialog, QLineEdit, QMenu, QMessageBox,
                             QStyle, QWidget)

import dockconfig
import dockfilter
import dockwin
from dockpreview import PreviewPopup
import dockgroup
from dockgroup import GroupItem, GroupPopup
import dockclock

APP_NAME = "Dock"
CLOCK_WIDE = 1.4       # clock slot length, in icon sizes, on a horizontal dock
CLOCK_TALL = 1.15      # ... on a vertical dock
EDGE_PAD = 14          # room between the screen edge and the icons (running dots live here)
PREVIEW_DELAY_MS = 400   # hover time before the window-preview popup appears
POLL_MS = 2000         # running-app / fullscreen poll; the only timer active while idle
FRAME_MS = 16
LEVELS = (256, 192, 128, 96, 72, 48, 32)
SHADOW_PAD = 0.14      # shadow image padding as a fraction of the icon size
DRAG_OUT = 80          # pull a pinned icon this far past the icons (px) to remove it
POOF_SECONDS = 0.45
DROP_SLACK = 18        # extra px above the idle icon strip that still accepts drops

# Themed (Simple style) icons bundled with Dock, applied by exe name unless the item has its own "icon".
# Windows app icons were drawn by tools/winapp_icons/; tools/winapp_icons/MAPPING.md lists every match key.
THEMED_ICONS = {
    "explorer.exe": "simple-folder.png",
    "msrdc.exe": "simple-rdp.png",      # "Remote Desktop" (Windows App sessions)
    "mstsc.exe": "simple-rdp.png",      # Remote Desktop Connection
    "notepad.exe": "simple-notes.png",      # Notepad ("Notes")
    "brave.exe": "simple-brave.png",
    "systemsettings.exe": "simple-settings.png",      # Windows Settings (pinned as a shell item)
    # Windows apps (Edge matches by exe only: its Start id is just 'MSEdge')
    "calculatorapp.exe": "simple-calculator.png",
    "calc.exe": "simple-calculator.png",
    "mspaint.exe": "simple-paint.png",
    "photos.exe": "simple-photos.png",
    "snippingtool.exe": "simple-snipping.png",
    "windowsterminal.exe": "simple-terminal.png",
    "wt.exe": "simple-terminal.png",
    "openconsole.exe": "simple-terminal.png",
    "cmd.exe": "simple-cmd.png",
    "powershell.exe": "simple-powershell.png",
    "pwsh.exe": "simple-powershell.png",
    "taskmgr.exe": "simple-taskmgr.png",
    "control.exe": "simple-controlpanel.png",
    "winstore.app.exe": "simple-store.png",
    "msedge.exe": "simple-edge.png",
    "time.exe": "simple-clock.png",
    "hxcalendarappimm.exe": "simple-calendar.png",
    "olk.exe": "simple-mail.png",
    "hxoutlook.exe": "simple-mail.png",
    "windowscamera.exe": "simple-camera.png",
    "microsoft.media.player.exe": "simple-mediaplayer.png",
    "wmplayer.exe": "simple-mediaplayer.png",
    "soundrecorder.exe": "simple-recorder.png",
    "maps.exe": "simple-maps.png",
    "microsoft.msn.weather.exe": "simple-weather.png",
    "xboxpcapp.exe": "simple-xbox.png",
    "xboxpcappce.exe": "simple-xbox.png",
    "phoneexperiencehost.exe": "simple-phonelink.png",
    "yourphone.exe": "simple-phonelink.png",
    "ms-teams.exe": "simple-teams.png",
    "clipchamp.exe": "simple-clipchamp.png",
    "recyclebin.shell": "simple-recyclebin.png",
    "sechealthui.exe": "simple-security.png",
    "copilot.exe": "simple-copilot.png",
    "gethelp.exe": "simple-gethelp.png",
    "tips.exe": "simple-tips.png",
    "regedit.exe": "simple-regedit.png",
    "charmap.exe": "simple-charmap.png",
    "magnify.exe": "simple-magnifier.png",
    "stickynotes.exe": "simple-stickynotes.png",
    "todos.exe": "simple-todo.png",
    "onedrive.exe": "simple-onedrive.png",
}
# Store/shell ids that identify a themed app when the item has no exe path (substring of the lower-cased path).
# Keep the package-family fragments exact: 'microsoft.copilot_8wekyb3d8bbwe' must not match GitHub Copilot.
AUMID_EXES = (
    ("microsoft.windowsnotepad", "notepad.exe"),
    ("windows.immersivecontrolpanel", "systemsettings.exe"),
    ("microsoftcorporationii.windows365", "windows365.exe"),
    ("microsoft.windows.remotedesktop", "mstsc.exe"),
    ("microsoft.windowscalculator", "calculatorapp.exe"),
    ("microsoft.paint_", "mspaint.exe"),
    ("microsoft.windows.photos", "photos.exe"),
    ("microsoft.screensketch", "snippingtool.exe"),
    ("microsoft.windowsterminal", "windowsterminal.exe"),
    ("microsoft.powershell_", "powershell.exe"),
    ("microsoft.windows.controlpanel", "control.exe"),
    ("microsoft.windowsstore_", "winstore.app.exe"),
    ("microsoft.windowsalarms", "time.exe"),
    ("microsoft.windowslive.calendar", "hxcalendarappimm.exe"),
    ("microsoft.outlookforwindows", "olk.exe"),
    ("microsoft.windowslive.mail", "olk.exe"),
    ("microsoft.windowscamera", "windowscamera.exe"),
    ("microsoft.zunemusic", "microsoft.media.player.exe"),
    ("microsoft.windows.mediaplayer32", "microsoft.media.player.exe"),
    ("microsoft.windowssoundrecorder", "soundrecorder.exe"),
    ("microsoft.windowsmaps", "maps.exe"),
    ("microsoft.bingweather", "microsoft.msn.weather.exe"),
    ("microsoft.gamingapp", "xboxpcapp.exe"),
    ("microsoft.yourphone", "phoneexperiencehost.exe"),
    ("msteams_8wekyb3d8bbwe", "ms-teams.exe"),
    ("clipchamp.clipchamp", "clipchamp.exe"),
    ("shell:recyclebinfolder", "recyclebin.shell"),
    ("645ff040-5081-101b-9f08-00aa002f954e", "recyclebin.shell"),
    ("microsoft.sechealthui", "sechealthui.exe"),
    ("microsoft.copilot_8wekyb3d8bbwe", "copilot.exe"),
    ("microsoft.gethelp", "gethelp.exe"),
    ("microsoft.getstarted", "tips.exe"),
    ("microsoft.microsoftstickynotes", "stickynotes.exe"),
    ("microsoft.todos", "todos.exe"),
    ("microsoft.skydrive.desktop", "onedrive.exe"),
)

ICON_STYLE = "simple"          # current icon style (from config "icon_style"); "original" = no themed icons


def set_icon_style(style):
    global ICON_STYLE
    ICON_STYLE = style if style in ("simple", "original") else "simple"

ICON_USER_DIR = os.path.join(dockconfig.CONFIG_DIR, "icons")
DIV_HIT = 6            # extra px on each side of the divider that still grabs it
MIN_ICON, MAX_ICON = 32, 96
WS_EX_APPWINDOW, WS_EX_NOACTIVATE = 0x40000, 0x08000000

SKIP_EXES = {"msedgewebview2.exe", "crashpad_handler.exe", "widgets.exe", "widgetservice.exe", "webviewhost.exe",
             "backgroundtaskhost.exe", "runtimebroker.exe", "applicationframehost.exe", "textinputhost.exe", "shellexperiencehost.exe", "searchhost.exe",
             "startmenuexperiencehost.exe", "lockapp.exe", "searchapp.exe", "widgets.exe",
             "systemsettingsbroker.exe", "dwm.exe", "ctfmon.exe"}
SKIP_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW", "Windows.UI.Core.CoreWindow",
                "NotifyIconOverflowWindow", "TopLevelWindowForOverflowXamlIsland", "XamlExplorerHostIslandWindow"}


def _debug(msg):
    if os.environ.get("DOCK_DEBUG"):
        print(msg, file=sys.stderr, flush=True)


def resource(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(base, rel)
    if not os.path.exists(path):  # running from src/ during development
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", rel)
    return path


def load_image_file(path):
    """Load a png/jpg/ico/bmp as ARGB32 premultiplied (largest size for .ico), or None."""
    if path.lower().endswith(".ico"):
        img = QIcon(path).pixmap(256, 256).toImage()
    else:
        img = QImage(path)
    if img.isNull():
        return None
    return img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)


def is_url(path):
    return path.lower().startswith(("http://", "https://"))


def is_shell_path(path):
    return path.lower().startswith("shell:") or path.startswith("::")


# ----------------------------------------------------------------------------
# Icons
# ----------------------------------------------------------------------------
_ALPHA_THRESHOLD = bytes(0 if i < 24 else 1 for i in range(256))


def _qimage_from_bits(res, trim):
    w, h, data = res
    if not data[3::4].strip(b"\x00"):
        img = QImage(data, w, h, w * 4, QImage.Format.Format_RGB32).copy()
        return img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    img = QImage(data, w, h, w * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()
    if trim:
        # Apps without a 256px icon come back as a small icon centred on a big
        # transparent canvas; crop to the content so it fills the tile.
        top = bottom = left = right = None
        stride = w * 4
        for y in range(h):
            row = data[y * stride + 3:(y + 1) * stride:4].translate(_ALPHA_THRESHOLD)
            if not row.strip(b"\x00"):
                continue
            l = len(row) - len(row.lstrip(b"\x00"))
            r = len(row.rstrip(b"\x00"))
            top = y if top is None else top
            bottom = y
            left = l if left is None else min(left, l)
            right = r if right is None else max(right, r)
        if top is not None:
            bw, bh = right - left, bottom - top + 1
            if max(bw, bh) < 0.62 * w:
                side = int(max(bw, bh) * 1.08) + 2
                cx, cy = left + bw / 2, top + bh / 2
                img = img.copy(int(cx - side / 2), int(cy - side / 2), side, side)
    return img


def _fallback_icon(kind):
    style = QApplication.style()
    sp = QStyle.StandardPixmap.SP_DirIcon if kind == "dir" else QStyle.StandardPixmap.SP_FileIcon
    return style.standardIcon(sp).pixmap(256, 256).toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)


def _make_shadow(img):
    size = 128
    pad = int(size * SHADOW_PAD)
    canvas = QImage(size + 2 * pad, size + 2 * pad, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(0)
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(QRectF(pad, pad + size * 0.04, size, size), img)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(canvas.rect(), QColor(0, 0, 0, 120))
    p.end()
    small = canvas.scaled(canvas.width() // 9, canvas.height() // 9, Qt.AspectRatioMode.IgnoreAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
    return small.scaled(canvas.width(), canvas.height(), Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)


dockgroup.make_shadow = _make_shadow
MERGE_MS = 420         # rest a dragged icon on another icon's centre this long to make a group
MERGE_ZONE = 0.24      # ... within this fraction of the icon size from its centre


def is_group(it):
    return getattr(it, "is_group", False)


def make_item(d):
    """A pinned entry from the config: a DockItem, or a GroupItem for {"kind": "group", ...}."""
    if isinstance(d, dict) and d.get("kind") == "group":
        return GroupItem(d.get("name"), [DockItem(m) for m in d.get("items") or []])
    return DockItem(d)


class Slot:
    """A non-icon entry in the row: an insertion gap or the divider."""

    def __init__(self, kind, index=0, p=0.0, target=1.0):
        self.kind = kind
        self.index = index
        self.p = p
        self.target = target


class ClockSlot:
    """The clock at the far end of the dock: not an app, can't be moved or removed."""
    kind = "clock"
    p = 1.0
    target = 1.0
    bounce_start = None
    running = False
    hwnds = ()
    missing = False


class DockItem:
    def __init__(self, data, kind="pin", hint_exe=None):
        self.data = dict(data)
        self.hint_exe = (hint_exe or "").lower()
        self.title = ""
        self.default_icon = False
        self.kind = kind            # "pin" (in config) or "run" (running, not pinned)
        self.key = None             # running items: normcased exe path
        self.path = data["path"]
        self.launch = data.get("launch")
        self.args = data.get("args", "")
        self.match = dict(data.get("match") or {})
        self.exe = None
        self.running = False
        self.hwnds = []
        self.proc_exes = set()
        self.bounce_start = None
        self.p = 1.0
        self.target = 1.0
        self.levels = []
        self.shadow = None
        self.bundled = False        # showing one of Dock's own themed icons (they already have a rim)
        self._fgen = -1             # icon filter cache: settings generation, 256 px result, sizes
        self._fbase = None
        self._flv = {}
        self._prepare()

    def _prepare(self):
        path = self.path
        url = is_url(path)
        is_shell = is_shell_path(path)
        ext = "" if url else os.path.splitext(path)[1].lower()
        self.is_dir = (not is_shell) and (not url) and os.path.isdir(path)
        if url:
            self.missing = False
        else:
            self.missing = not (dockwin.shell_item_exists(path) if is_shell else os.path.exists(path))
        target = None
        if ext == ".lnk" and not self.missing:
            res = dockwin.resolve_shortcut(path)
            if res and res[0]:
                target = res[0]
        elif ext == ".exe":
            target = path
        if target and target.lower().endswith(".exe"):
            self.exe = os.path.normcase(target)
            if os.path.basename(self.exe) == "explorer.exe" and not self.match:
                self.match = {"class": "CabinetWClass"}

        name = self.data.get("name")
        if not name:
            if url:
                name = urlparse(path).hostname or path
            elif is_shell:
                name = dockwin.shell_display_name(path)
            elif ext in (".lnk", ".url"):
                name = os.path.splitext(os.path.basename(path))[0]
            elif ext == ".exe":
                name = dockwin.file_description(path) or os.path.splitext(os.path.basename(path))[0]
            else:
                name = os.path.basename(path.rstrip("\\/")) or path
            self.data["name"] = name or os.path.basename(path) or path
        self.name = self.data["name"]

        img = self._themed_icon()
        if img is not None:
            pass
        elif url:
            browser = dockwin.default_browser_exe()
            res = dockwin.shell_image(browser, 256, icon_only=True) if browser else None
            if res:
                img = _qimage_from_bits(res, trim=True)
        elif not self.missing:
            icon_like = is_shell or ext in (".exe", ".lnk", ".ico", ".url") or self.is_dir
            res = dockwin.shell_image(path, 256, icon_only=icon_like)
            if res:
                img = _qimage_from_bits(res, trim=ext in (".exe", ".lnk") or is_shell)
        if img is None or img.isNull():
            img = _fallback_icon("dir" if self.is_dir else "file")
        base = img if img.width() == 256 else img.scaled(256, 256, Qt.AspectRatioMode.KeepAspectRatio,
                                                           Qt.TransformationMode.SmoothTransformation)
        self.levels = [(256, base)] + [
            (s, base.scaled(s, s, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            for s in LEVELS[1:]]
        self.shadow = _make_shadow(base)

    def _theme_key(self):
        """The exe name used to pick a themed icon, however this item is stored.

        Pinned items can be an .exe, a .lnk, or a Store/shell id such as
        shell:AppsFolder\\Microsoft.WindowsNotepad_...!App (what "Keep in Dock" saves for
        Store apps); running items also carry hint_exe / match.exe.
        """
        cands = []
        if self.exe:
            cands.append(os.path.basename(self.exe))
        cands.append(self.hint_exe)
        m = self.match.get("exe") if isinstance(self.match, dict) else None
        if isinstance(m, str):
            cands.append(os.path.basename(m.replace("/", "\\")).lower())
        low = self.path.lower()
        if not is_url(self.path):
            cands.append(os.path.basename(low.replace("/", "\\")))
        for c in cands:
            if c and c in THEMED_ICONS:
                return c
        # Store app ids / shell paths without an exe
        for frag, exe in AUMID_EXES:
            if frag in low:
                return exe
        return cands[0] if cands else ""

    def _themed_icon(self):
        """Custom icon from the config, else a bundled themed default for this exe, else None."""
        ic = self.data.get("icon")
        key = self._theme_key()
        default = THEMED_ICONS.get(key)
        self.default_icon = bool(default) and ICON_STYLE != "original"
        if ic == "system":
            return None
        if ic:
            p = ic if os.path.isabs(ic) else os.path.join(ICON_USER_DIR, ic)
            if os.path.exists(p):
                img = load_image_file(p)
                if img is not None:
                    return img
        if ICON_STYLE == "original":
            return None                 # no themed replacements: the real Windows icon (custom icons above still win)
        if default:
            img = load_image_file(resource(os.path.join("assets", "icons", default)))
            self.bundled = img is not None
            return img
        return None

    def image_for(self, px):
        size, best = self.levels[0]
        for s, img in self.levels:
            if s >= px:
                size, best = s, img
        if not dockfilter.enabled() or self.data.get("no_filter"):
            return best
        # filtered: computed once per icon (256 px) and per size, until the settings change
        if self._fgen != dockfilter.GEN:
            self._fgen, self._fbase, self._flv = dockfilter.GEN, None, {}
        got = self._flv.get(size)
        if got is None:
            if self._fbase is None:
                self._fbase = dockfilter.apply(self.levels[0][1], self.bundled)
            got = self._fbase if size == self.levels[0][0] else self._fbase.scaled(
                size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._flv[size] = got
        return got


# ----------------------------------------------------------------------------
# The dock window
# ----------------------------------------------------------------------------
class Dock(QWidget):
    def __init__(self, cfg):
        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                 Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint |
                 # WS_EX_NOACTIVATE: clicking the dock never steals focus from your app
                 Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setWindowTitle(APP_NAME)
        self.cfg = cfg
        self.items = [make_item(d) for d in cfg["items"]]   # pinned (apps and groups)
        self.running = []                                   # running, not pinned
        self.run_cache = {}                                 # exe -> DockItem (icons are cached)
        self.gaps = []                                      # insertion gaps (Slot)
        self.divider = Slot("div", p=1.0, target=1.0)   # like the macOS Trash divider: always there
        self.divider2 = Slot("div", p=1.0, target=1.0)  # between the running apps and the clock
        self.clock = ClockSlot()
        self.clock_timer = QTimer(self)
        self.clock_timer.setSingleShot(True)
        self.clock_timer.timeout.connect(self._clock_tick)
        self.clock_text = None
        self.poofs = []
        self.hover = 0.0
        self.hover_target = 0.0
        self.mouse_u = None
        self.press = None
        self.drag = None          # internal icon drag: {"item", "src", "u", "v", "out"}
        self.drag_gap = None
        self.ext_drag = None      # external (Explorer) drag: list of paths
        self.moving = False
        self.div_hot = False
        self.cosmic_cache = {}
        self.hidden_for_fullscreen = False
        self.geom_pending = False
        self.label_font = QFont("Segoe UI", 10)
        self.L = self.T = 100
        self.winmap = {}                      # hwnd -> window info from the last scan (for previews)
        self.pv_target = None                 # icon the cursor is resting on, waiting for the hover delay
        self.pv_timer = QTimer(self)
        self.pv_timer.setSingleShot(True)
        self.pv_timer.setInterval(PREVIEW_DELAY_MS)
        self.pv_timer.timeout.connect(self._show_preview)
        self.preview = PreviewPopup(self)
        self.group_popup = GroupPopup(self)
        self.merge_timer = QTimer(self)               # dwell before a drop on an icon makes a group
        self.merge_timer.setSingleShot(True)
        self.merge_timer.setInterval(MERGE_MS)
        self.merge_timer.timeout.connect(self._arm_merge)
        self._filter_timer = QTimer(self)           # debounces live icon-filter previews (sliders, colour picker)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(35)
        self._filter_timer.timeout.connect(self._apply_filter)

        self.anim = QTimer(self)
        self.anim.setInterval(FRAME_MS)
        self.anim.timeout.connect(self._tick)
        self.poll = QTimer(self)
        self.poll.setInterval(POLL_MS)
        self.poll.timeout.connect(self._poll)
        self.poll.start()

        app = QGuiApplication.instance()
        app.screenAdded.connect(self._screens_changed)
        app.screenRemoved.connect(self._screens_changed)
        for s in QGuiApplication.screens():
            self._watch_screen(s)
        self._apply_geometry()
        QTimer.singleShot(300, self._poll)

    # ---- sizes & geometry -------------------------------------------------
    @property
    def edge(self):
        return self.cfg["edge"]

    @property
    def vertical(self):
        return self.edge in ("left", "right")

    @property
    def B(self):
        return self.cfg["icon_size"]

    @property
    def M(self):
        return max(self.B, self.cfg["magnified_size"])

    @property
    def gap(self):
        return max(6.0, self.B * 0.14)

    @property
    def div_w(self):
        return max(8.0, self.B * 0.2)

    def _radius(self):
        return 2.6 * (self.B + self.gap)

    def _falloff(self, d):
        r = self._radius()
        if d >= r:
            return 0.0
        return (math.cos(math.pi * d / r) + 1.0) / 2.0

    def _max_growth(self, n):
        if self.M <= self.B:
            return 0.0
        slot = self.B + self.gap
        centers = [self.B / 2 + i * slot for i in range(n)]
        best = 0.0
        for k in range(n * 4 + 1):
            x = k * slot / 4
            best = max(best, sum((self.M - self.B) * self._falloff(abs(x - c)) for c in centers))
        return best

    def _label_room(self):
        if not self.vertical:
            return max(44, int(self.B * 0.55))
        fm = QFontMetrics(self.label_font)
        names = [self._label_text(i) for i in self.items + self.running]
        widest = max([fm.horizontalAdvance(n) for n in names] + [80])
        return min(300, widest + 44)

    @staticmethod
    def _label_text(e):
        t = e.name
        if e.kind == "run" and e.title and e.title.lower() != e.name.lower():
            t += " \u2014 " + (e.title if len(e.title) <= 40 else e.title[:39] + "\u2026")
        return t

    def _bounce_height(self):
        return min(self.B * 0.5, self._label_room() + 4)

    def _screen(self):
        name = self.cfg.get("screen")
        for s in QGuiApplication.screens():
            if s.name() == name:
                return s
        return QGuiApplication.primaryScreen()

    def _request_geometry(self):
        if self.drag or self.ext_drag is not None or self.press or self.moving:
            self.geom_pending = True
        else:
            self._apply_geometry()

    def _apply_geometry(self):
        self.geom_pending = False
        scr = self._screen()
        avail = scr.availableGeometry()
        length = avail.height() if self.vertical else avail.width()
        nrun = sum(1 for r in self.running if r.target > 0)
        n = len(self.items) + nrun + 1          # +1 spare slot for an insertion gap
        content = n * (self.B + self.gap) + self.div_w + self.gap
        if self._clock_on():
            content += self.div_w + self.gap + self._clock_len() + self.gap
        L = int(content + 2 * self._max_growth(n) + 2 * 40)
        L = min(L, length)
        L -= L & 1                  # even: (screen - L) // 2 centres exactly, whatever the size
        T = int(EDGE_PAD + self.M + 12 + self._label_room())
        self.L, self.T = L, T
        e = self.edge
        if e == "bottom":
            g = QRect(avail.x() + (avail.width() - L) // 2, avail.y() + avail.height() - T, L, T)
        elif e == "top":
            g = QRect(avail.x() + (avail.width() - L) // 2, avail.y(), L, T)
        elif e == "left":
            g = QRect(avail.x(), avail.y() + (avail.height() - L) // 2, T, L)
        else:
            g = QRect(avail.x() + avail.width() - T, avail.y() + (avail.height() - L) // 2, T, L)
        if self.windowHandle() is not None and self.windowHandle().screen() is not scr:
            self.windowHandle().setScreen(scr)
        self.setGeometry(g)
        self._update_mask()
        self.update()

    def _watch_screen(self, s):
        s.availableGeometryChanged.connect(self._screens_changed)
        s.geometryChanged.connect(self._screens_changed)

    def _screens_changed(self, *args):
        for s in QGuiApplication.screens():
            try:
                s.availableGeometryChanged.disconnect(self._screens_changed)
                s.geometryChanged.disconnect(self._screens_changed)
            except TypeError:
                pass
            self._watch_screen(s)
        QTimer.singleShot(400, self._apply_geometry)

    # ---- coordinates: u = along the dock, v = away from the screen edge ----
    def _uv(self, pos):
        x, y = pos.x(), pos.y()
        e = self.edge
        if e == "bottom":
            return x, self.height() - y
        if e == "top":
            return x, y
        if e == "left":
            return y, x
        return y, self.width() - x

    def _rect(self, u, v, along, across):
        e = self.edge
        if e == "bottom":
            return QRectF(u, self.height() - v - across, along, across)
        if e == "top":
            return QRectF(u, v, along, across)
        if e == "left":
            return QRectF(v, u, across, along)
        return QRectF(self.width() - v - across, u, across, along)

    # ---- the row: pinned (+ gaps), divider, running -----------------------------
    def _entries(self):
        out = []
        n = len(self.items)
        for k in range(n + 1):
            out.extend(g for g in self.gaps if min(g.index, n) == k)
            if k < n:
                out.append(self.items[k])
        out.append(self.divider)
        out.extend(self.running)
        if self._clock_on():
            out.append(self.divider2)
            out.append(self.clock)
        return out

    def _clock_on(self):
        return bool(self.cfg.get("show_clock", True))

    def _clock_style(self):
        st = self.cfg.get("clock_style", "base")
        return st if st in dockclock.STYLE_IDS else "base"

    def _clock_round(self):
        return self._clock_style() in ("galaxy", "orbit")

    def _clock_len(self):
        if self._clock_round():
            return self.B * 1.08
        if self._clock_style() == "neon" and not self.vertical:
            return self.B * dockclock.neon_slot(bool(self.cfg.get("clock_24h", False)))
        return self.B * (CLOCK_WIDE if not self.vertical else CLOCK_TALL)

    def _base_len(self, e):
        if e.kind == "div":
            return self.div_w
        if e.kind == "clock":
            return self._clock_len()
        return self.B

    def _w(self, e):
        return self._base_len(e) * e.p

    def _base(self, entries):
        starts, u = [], 0.0
        for e in entries:
            starts.append(u)
            u += self._w(e) + self.gap * e.p
        total = u - (self.gap * entries[-1].p if entries else 0.0)
        off = (self.L - total) / 2
        return [off + s for s in starts], total, off

    def _layout(self):
        """(entries, [(u_start, size)]) for the current hover/animation state."""
        entries = self._entries()
        if not entries:
            return [], []
        bstarts, btotal, boff = self._base(entries)
        h = 0.0 if (self.moving or self._resizing()) else self.hover
        magnify = h > 0 and self.mouse_u is not None and self.M > self.B
        sizes = []
        for e, bs in zip(entries, bstarts):
            bw = self._w(e)
            if magnify and e.kind != "div":
                f = self._falloff(abs(self.mouse_u - (bs + bw / 2)))
                sizes.append(bw + (self.M - self.B) * f * h * e.p * (self._base_len(e) / self.B))
            else:
                sizes.append(bw)
        starts, u = [], 0.0
        for e, s in zip(entries, sizes):
            starts.append(u)
            u += s + self.gap * e.p
        total = u - self.gap * entries[-1].p
        if magnify:
            # keep the point under the cursor fixed while neighbours grow around it
            x = min(max(self.mouse_u, boff), boff + btotal)
            new = starts[-1] + sizes[-1]
            for i, e in enumerate(entries):
                seg_b = self._w(e) + self.gap * e.p
                if x <= bstarts[i] + seg_b:
                    seg_n = sizes[i] + self.gap * e.p
                    frac = (x - bstarts[i]) / seg_b if seg_b > 0 else 0.0
                    new = starts[i] + frac * seg_n
                    break
            offset = x - new
        else:
            offset = (self.L - total) / 2
        offset = min(max(offset, 2.0), max(2.0, self.L - total - 2.0))
        if not magnify:
            # at rest (and while resizing) put every slot on a whole pixel, so icons stay
            # crisp and never alternate between two sub-pixel positions from frame to frame
            return entries, [(float(round(offset + st)), sz) for st, sz in zip(starts, sizes)]
        return entries, [(offset + st, sz) for st, sz in zip(starts, sizes)]

    def _resizing(self):
        return bool(self.press and self.press.get("resize"))

    def _on_divider(self, u, v):
        entries, lay = self._layout()
        for e, (st, sz) in zip(entries, lay):
            if e.kind == "div" and st - DIV_HIT <= u <= st + sz + DIV_HIT and v <= EDGE_PAD + self.B + 6:
                return True
        return False

    def _entry_at(self, u, v):
        entries, lay = self._layout()
        half = self.gap / 2
        for e, (st, sz) in zip(entries, lay):
            if e.kind in ("pin", "run") and st - half <= u <= st + sz + half and v <= EDGE_PAD + sz + 6:
                return e
            if e.kind == "clock" and st - half <= u <= st + sz + half and v <= EDGE_PAD + self.B * sz / self._base_len(e) + 6:
                return e
        return None

    def _insert_index(self, u):
        entries = self._entries()
        if not entries:
            return 0
        bstarts, _, _ = self._base(entries)
        k = 0
        for e, bs in zip(entries, bstarts):
            if e.kind == "pin" and bs + self._w(e) / 2 < u:
                k += 1
        return k

    def _pinned_zone_end(self):
        entries = self._entries()
        if not entries:
            return 1e9
        bstarts, _, _ = self._base(entries)
        for e, bs in zip(entries, bstarts):
            if e.kind in ("div", "run"):
                return bs + (self._w(e) / 2 if e.kind == "div" else 0)
        return 1e9

    def _extent(self):
        entries, lay = self._layout()
        if not lay:
            s = (self.L - self.B) / 2
            return s, s + self.B
        return lay[0][0], lay[-1][0] + lay[-1][1]

    def _in_band(self, u, v):
        lo, hi = self._extent()
        grow = (self.M - self.B) * max(self.hover, self.hover_target)
        return lo - self.gap <= u <= hi + self.gap and v <= EDGE_PAD + self.B + grow + 8

    # ---- gaps -----------------------------------------------------------------
    def _open_gap(self, index):
        if self.drag_gap is not None and self.drag_gap.index == index and self.drag_gap.target > 0:
            return
        self._close_gap()
        self.drag_gap = Slot("gap", index=index, p=0.0, target=1.0)
        self.gaps.append(self.drag_gap)
        self._ensure_anim()

    def _close_gap(self):
        if self.drag_gap is not None:
            self.drag_gap.target = 0.0
            self.drag_gap = None
            self._ensure_anim()

    def _take_gap(self):
        """Remove the open gap and return (index, presence) so an item can take its place."""
        g = self.drag_gap
        self.drag_gap = None
        if g is None:
            return None, 0.0
        if g in self.gaps:
            self.gaps.remove(g)
        return min(g.index, len(self.items)), g.p

    # ---- click-through mask ----------------------------------------------------
    def _animating(self):
        if self.hover != self.hover_target or self.poofs:
            return True
        for e in self.items + self.running + self.gaps + [self.divider, self.divider2]:
            if e.p != e.target:
                return True
        return any(i.bounce_start for i in self.items)

    def _busy(self):
        return (self.hover > 0 or self.hover_target > 0 or self.moving or self.drag is not None
                or self.ext_drag is not None or self.press is not None or self._animating())

    def _update_mask(self):
        if self._busy():
            self.clearMask()
            return
        lo, hi = self._extent()
        r = self._rect(lo - 8, 0, hi - lo + 16, EDGE_PAD + self.B + DROP_SLACK).toAlignedRect()
        self.setMask(QRegion(r))

    # ---- animation -------------------------------------------------------------
    def _set_hover(self, target):
        if target == self.hover_target:
            return
        self.hover_target = target
        if target > 0:
            self.clearMask()
        self._ensure_anim()

    def _ensure_anim(self):
        self.clearMask()
        if not self.anim.isActive():
            self.anim.start()

    def _bounce_offset(self, item, now):
        if not item.bounce_start:
            return 0.0
        dur = 1.1
        t = now - item.bounce_start
        if t >= dur:
            item.bounce_start = None
            return 0.0
        return self._bounce_height() * abs(math.sin(2 * math.pi * t / dur)) * (1 - 0.45 * t / dur)

    @staticmethod
    def _approach(e, rate=0.25):
        d = e.target - e.p
        if abs(d) < 0.02:
            e.p = e.target
        else:
            e.p += d * rate

    def _tick(self):
        diff = self.hover_target - self.hover
        self.hover = self.hover_target if abs(diff) < 0.01 else self.hover + diff * 0.28
        for e in self.items + self.running + self.gaps + [self.divider, self.divider2]:
            self._approach(e)
        self.gaps = [g for g in self.gaps if g.p > 0 or g.target > 0]
        gone = [r for r in self.running if r.p <= 0 and r.target <= 0]
        if gone:
            self.running = [r for r in self.running if r not in gone]
        now = time.monotonic()
        self.poofs = [pf for pf in self.poofs if now - pf[0] < POOF_SECONDS]
        for it in self.items:
            self._bounce_offset(it, now)
        if not self._animating():
            self.anim.stop()
            self._update_mask()
        self.update()

    # ---- painting --------------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform |
                         QPainter.RenderHint.TextAntialiasing)
        # Layered windows let input fall through fully transparent pixels. Give the whole
        # (masked) window an invisible 1/255 alpha so hovering, clicks and Explorer drops
        # land on the dock everywhere the mask allows, including the gaps between icons.
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))
        dpr = self.devicePixelRatioF()
        now = time.monotonic()
        entries, lay = self._layout()
        if not any(e.kind in ("pin", "run") for e in entries) and self.drag is None:
            self._paint_placeholder(p)
        hovered = None
        for e, (u, s) in zip(entries, lay):
            if e.kind == "div":
                self._paint_divider(p, u + s / 2, e.p, self.div_hot or self._resizing())
                continue
            if e.kind == "gap" or s <= 0.5:
                continue
            if e.kind == "clock":
                self._paint_clock(p, u, s)
                if self.mouse_u is not None and u - self.gap / 2 <= self.mouse_u <= u + s + self.gap / 2:
                    hovered = (e, u, s)
                continue
            ghost = self.drag is not None and self.drag["item"] is e
            p.setOpacity(min(1.0, e.p) * (0.35 if ghost else 1.0))
            self._paint_icon(p, e, u, s, EDGE_PAD + self._bounce_offset(e, now), dpr)
            if self.drag is not None and self.drag.get("armed") and self.drag.get("mt") is e:
                self._paint_merge_ring(p, u, s)
            if e.running or e.kind == "run":
                self._paint_dot(p, u + s / 2)
            p.setOpacity(1.0)
            if self.mouse_u is not None and u - self.gap / 2 <= self.mouse_u <= u + s + self.gap / 2:
                hovered = (e, u, s)
        for t0, pt in self.poofs:
            self._paint_poof(p, pt, (now - t0) / POOF_SECONDS)
        if self.drag is not None:
            self._paint_dragged(p, dpr)
        elif (hovered is not None and self.hover > 0.5 and self.hover_target > 0 and not self.moving
              and not self._resizing() and self.ext_drag is None and not self.preview.isVisible()
              and not (self._previews_on() and hovered[0].hwnds)):
            e, u, s = hovered
            if e.kind == "clock":
                self._paint_label(p, self._clock_full_date(), u + s / 2, EDGE_PAD + self.B * s / self._clock_len() + 10)
            else:
                self._paint_label(p, self._label_text(e), u + s / 2, EDGE_PAD + s + 10 + self._bounce_offset(e, now))

    # ---- clock ---------------------------------------------------------------------
    @staticmethod
    def _clock_full_date():
        return dockclock.full_date()

    def _paint_clock(self, p, u, s):
        across = self.B * s / self._clock_len()
        box = self._rect(u, EDGE_PAD, s, across)
        dockclock.paint(p, box, self._clock_style(), bool(self.cfg.get("clock_24h", False)),
                        self.devicePixelRatioF())

    def _clock_tick(self):
        self._clock_sync()
        self._arm_clock()

    def _arm_clock(self):
        if not self._clock_on():
            self.clock_timer.stop()
            return
        now = datetime.now()
        ms = (60 - now.second) * 1000 - now.microsecond // 1000 + 40
        self.clock_timer.start(max(250, ms))

    def _clock_sync(self):
        """Redraw if the displayed minute changed (also catches sleep/resume and clock changes)."""
        if not self._clock_on():
            return
        now = datetime.now()
        key = (now.hour, now.minute, now.date())
        if key != self.clock_text:
            self.clock_text = key
            self.update()
        # keep the minute alignment after sleep or a clock change
        if not self.clock_timer.isActive():
            self._arm_clock()

    def _set_clock(self, on):
        self.cfg["show_clock"] = on
        self._save()
        self._arm_clock()
        self._apply_geometry()

    def _set_clock_style(self, style):
        self.cfg["clock_style"] = style
        self._save()
        self._apply_geometry()          # round styles use a narrower slot
        self.update()

    def _set_neon(self, hexv):
        self.cfg["neon_color"] = hexv.lower()
        dockclock.set_neon(self.cfg["neon_color"])
        self._save()
        self.update()

    def _custom_neon(self):
        old = self.cfg.get("neon_color", dockclock.DEFAULT_NEON)
        dlg = QColorDialog(QColor(old))
        dlg.setWindowTitle("Neon color")
        dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        dlg.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, True)

        def live(c):                      # the clock follows the picker while you drag
            dockclock.set_neon(c.name())
            self.update()
        dlg.currentColorChanged.connect(live)
        dlg.move(self._dialog_pos(dlg))
        if dlg.exec():
            self._set_neon(dlg.selectedColor().name())
        else:
            dockclock.set_neon(old)
            self.update()

    def _set_clock_24h(self, on):
        self.cfg["clock_24h"] = bool(on)
        self._save()
        self._apply_geometry()          # the Neon style's slot is narrower without AM/PM
        self.update()

    def _paint_icon(self, p, it, u, s, v, dpr):
        r = self._rect(u, v, s, s)
        pad = s * SHADOW_PAD
        p.drawImage(r.adjusted(-pad, -pad, pad, pad), it.shadow)
        if it.missing:
            p.setOpacity(p.opacity() * 0.45)
        p.drawImage(r, it.image_for(s * dpr))

    def _drag_center(self, d=None):
        d = d or self.drag
        B = self.B
        u = min(max(d["u"], B / 2 + 2), self.L - B / 2 - 2)
        v = min(max(d["v"], EDGE_PAD + B / 2), self.T - B / 2 - 2)
        return u, v

    def _paint_dragged(self, p, dpr):
        d = self.drag
        u, v = self._drag_center()
        B = self.B
        p.setOpacity(0.55 if d["out"] else 0.92)
        self._paint_icon(p, d["item"], u - B / 2, B, v - B / 2, dpr)
        p.setOpacity(1.0)
        text = None
        if d["out"]:
            text = "Remove"
        elif d.get("armed") and d.get("mt") is not None:
            text = ("Add to “%s”" % d["mt"].name) if is_group(d["mt"]) else "Make group"
        if text:
            self._paint_label(p, text, u, max(2.0, v - B / 2 - QFontMetrics(self.label_font).height() - 16))

    def _paint_merge_ring(self, p, u, s):
        r = self._rect(u, EDGE_PAD, s, s).adjusted(-s * 0.06, -s * 0.06, s * 0.06, s * 0.06)
        path = QPainterPath()
        path.addRoundedRect(r, s * 0.26, s * 0.26)
        p.setBrush(QColor(110, 230, 255, 26))
        for w, a in ((6.0, 40), (3.0, 90)):
            p.setPen(QPen(QColor(110, 230, 255, a), w))
            p.drawPath(path)
            p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(210, 248, 255, 230), 1.4))
        p.drawPath(path)

    def _paint_dot(self, p, u):
        d = 5.0
        r = self._rect(u - d / 2, EDGE_PAD / 2 - d / 2, d, d)
        p.setPen(QPen(QColor(0, 0, 0, 110), 1.0))
        p.setBrush(QColor(245, 245, 245, 235))
        p.drawEllipse(r)

    def _divider_style(self):
        st = self.cfg.get("divider_style", "standard")
        return st if st in ("standard", "cosmic") else "standard"

    def _set_divider_style(self, style):
        self.cfg["divider_style"] = style
        self._save()
        self.update()

    def _cosmic_divider(self, hot):
        # Cosmic divider image (vertical streak), cached per size / dpr / hover state.
        dpr = self.devicePixelRatioF()
        key = (round(self.B, 1), dpr, bool(hot))
        img = self.cosmic_cache.get(key)
        if img is not None:
            return img
        if len(self.cosmic_cache) > 16:
            self.cosmic_cache.clear()
        B = float(self.B)
        length = B * 0.92
        across = B * 0.62                      # room for the glow and the sparkle
        pad = 2.0
        W, H = across + 2 * pad, length + 2 * pad
        img = QImage(max(1, int(math.ceil(W * dpr))), max(1, int(math.ceil(H * dpr))),
                     QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        img.setDevicePixelRatio(dpr)
        q = QPainter(img)
        q.setRenderHints(QPainter.RenderHint.Antialiasing)
        cx = W / 2
        top = pad
        boost = 1.35 if hot else 1.0

        def grad(alpha_scale):
            # transparent tips, purple ends, cyan middle
            g = QLinearGradient(QPointF(0, top), QPointF(0, top + length))
            a = lambda v: int(min(255, v * alpha_scale))
            g.setColorAt(0.0, QColor(150, 90, 230, 0))
            g.setColorAt(0.14, QColor(150, 90, 230, a(200)))
            g.setColorAt(0.5, QColor(110, 230, 255, a(255)))
            g.setColorAt(0.86, QColor(150, 90, 230, a(200)))
            g.setColorAt(1.0, QColor(150, 90, 230, 0))
            return g

        core = max(1.6, B * 0.038)
        q.setPen(Qt.PenStyle.NoPen)
        for mult, alpha in ((5.0, 16), (3.4, 26), (2.2, 42)):
            w = core * mult
            q.setBrush(QBrush(grad(alpha / 255.0 * boost * 1.6)))
            q.drawRoundedRect(QRectF(cx - w / 2, top, w, length), w / 2, w / 2)
        q.setBrush(QBrush(grad(min(1.0, 0.95 * boost))))
        q.drawRoundedRect(QRectF(cx - core / 2, top, core, length), core / 2, core / 2)
        wi = core * 0.45
        q.setBrush(QColor(235, 250, 255, int(min(255, 150 * boost))))
        q.drawRoundedRect(QRectF(cx - wi / 2, top + length * 0.3, wi, length * 0.4), wi / 2, wi / 2)

        def sparkle(x, y, r):
            glow = QRadialGradient(QPointF(x, y), r * 2.2)
            glow.setColorAt(0.0, QColor(110, 230, 255, int(min(255, 150 * boost))))
            glow.setColorAt(1.0, QColor(110, 230, 255, 0))
            q.setPen(Qt.PenStyle.NoPen)
            q.setBrush(glow)
            q.drawEllipse(QPointF(x, y), r * 2.2, r * 2.2)
            path = QPainterPath()
            k = r * 0.22
            path.moveTo(x, y - r)
            path.quadTo(x + k, y - k, x + r, y)
            path.quadTo(x + k, y + k, x, y + r)
            path.quadTo(x - k, y + k, x - r, y)
            path.quadTo(x - k, y - k, x, y - r)
            q.fillPath(path, QColor(255, 255, 255, 255))

        mid = top + length / 2
        sparkle(cx, mid, max(3.0, B * 0.13))
        for dx, dy, rr in ((-B * 0.16, -length * 0.22, B * 0.035), (B * 0.17, length * 0.24, B * 0.028)):
            q.setBrush(QColor(200, 230, 255, 150))
            q.drawEllipse(QPointF(cx + dx, mid + dy), max(0.6, rr), max(0.6, rr))
        q.end()
        self.cosmic_cache[key] = img
        return img

    def _paint_divider(self, p, u, presence, hot=False):
        if self._divider_style() == "cosmic":
            img = self._cosmic_divider(hot)
            dpr = img.devicePixelRatio()
            w, h = img.width() / dpr, img.height() / dpr
            center_v = EDGE_PAD + self.B / 2
            r = self._rect(u - w / 2, center_v - h / 2, w, h)
            p.setOpacity(min(1.0, presence))
            p.drawImage(r, img)
            p.setOpacity(1.0)
            return
        top = EDGE_PAD + self.B * 0.08
        length = self.B * 0.84
        w = 4.0 if hot else 3.0
        p.setOpacity(min(1.0, presence))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 90 if hot else 70))
        p.drawRoundedRect(self._rect(u - w / 2, top, w, length), w / 2, w / 2)
        p.setBrush(QColor(255, 255, 255, 210 if hot else 120))
        p.drawRoundedRect(self._rect(u - (w - 2) / 2, top + 1, w - 2, length - 2), (w - 2) / 2, (w - 2) / 2)
        p.setOpacity(1.0)

    def _paint_poof(self, p, pt, t):
        t = min(max(t, 0.0), 1.0)
        p.setPen(Qt.PenStyle.NoPen)
        for k in range(7):
            a = k * 2 * math.pi / 7 + 0.4
            dist = 6 + 26 * t
            r = 9 * (1 - 0.6 * t)
            p.setBrush(QColor(235, 235, 240, int(210 * (1 - t))))
            p.drawEllipse(QPointF(pt.x() + math.cos(a) * dist, pt.y() + math.sin(a) * dist), r, r)
        p.setBrush(QColor(255, 255, 255, int(160 * (1 - t))))
        p.drawEllipse(pt, 12 * (1 - t) + 2, 12 * (1 - t) + 2)

    def _paint_label(self, p, text, center_u, v):
        fm = QFontMetrics(self.label_font)
        tw, th = fm.horizontalAdvance(text) + 22, fm.height() + 10
        along, across = (th, tw) if self.vertical else (tw, th)
        u0 = min(max(center_u - along / 2, 4), self.L - along - 4)
        r = self._rect(u0, v, along, across)
        path = QPainterPath()
        path.addRoundedRect(r, 7, 7)
        p.setPen(QPen(QColor(255, 255, 255, 45), 1.0))
        p.setBrush(QColor(34, 34, 38, 232))
        p.drawPath(path)
        p.setFont(self.label_font)
        p.setPen(QColor(245, 245, 245))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)

    def _paint_placeholder(self, p):
        r = self._rect((self.L - self.B) / 2, EDGE_PAD, self.B, self.B).adjusted(2, 2, -2, -2)
        p.setPen(QPen(QColor(255, 255, 255, 150), 2, Qt.PenStyle.DashLine))
        p.setBrush(QColor(0, 0, 0, 70))
        p.drawRoundedRect(r, self.B * 0.22, self.B * 0.22)
        p.setPen(QColor(255, 255, 255, 200))
        p.setFont(QFont("Segoe UI", max(10, int(self.B * 0.3))))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, "+")

    # ---- mouse --------------------------------------------------------------------
    def mousePressEvent(self, e):
        self._cancel_preview()
        if e.button() != Qt.MouseButton.LeftButton:
            return
        u, v = self._uv(e.position())
        mods = e.modifiers()
        entry = self._entry_at(u, v)
        if (not mods & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.AltModifier)
                and self._on_divider(u, v)):
            self.press = {"resize": True, "entry": None, "move": False, "gp": e.globalPosition(),
                          "B0": self.B, "M0": self.M}
            self.setCursor(Qt.CursorShape.SizeHorCursor if self.vertical else Qt.CursorShape.SizeVerCursor)
            self.clearMask()
            self._resize_begin()
            return
        if entry is not None and entry.kind == "clock":
            self.press = {"entry": None, "u": u, "v": v, "move": False, "gp": e.globalPosition(), "clock": True}
            self.clearMask()
            return
        move = bool(mods & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.AltModifier)) or entry is None
        self.press = {"entry": None if move else entry, "u": u, "v": v, "move": move, "gp": e.globalPosition()}
        self.clearMask()

    def _start_drag(self, item):
        if item.kind == "pin":
            i = self.items.index(item)
            del self.items[i]
            self.drag_gap = Slot("gap", index=i, p=1.0, target=1.0)   # keep its slot open
            self.gaps.append(self.drag_gap)
        self.drag = {"item": item, "src": item.kind, "u": 0.0, "v": 0.0, "out": False}
        self._ensure_anim()

    def _merge_target(self, u, v):
        """The pinned icon (or group) whose centre the dragged icon is resting on, if any."""
        entries, lay = self._layout()
        for e, (st, sz) in zip(entries, lay):
            if e.kind == "pin" and sz > 1 and abs(u - (st + sz / 2)) <= sz * MERGE_ZONE and v <= EDGE_PAD + sz + 8:
                return e
        return None

    def _arm_merge(self):
        d = self.drag
        if d is not None and d.get("mt") is not None:
            d["armed"] = True
            self.update()

    def _update_drag(self, u, v):
        d = self.drag
        d["u"], d["v"] = u, v
        if d["src"] == "pin":
            d["out"] = (v - EDGE_PAD - self.B) > DRAG_OUT and not is_group(d["item"])
            mt = None if (d["out"] or is_group(d["item"])) else self._merge_target(u, v)
            if mt is not None:
                if d.get("mt") is not mt:            # resting on an icon: keep the gap where it is
                    d["mt"], d["armed"] = mt, False
                    self.merge_timer.start()
            else:
                if d.get("mt") is not None:
                    d["mt"], d["armed"] = None, False
                    self.merge_timer.stop()
            if d["out"]:
                self._close_gap()
            elif mt is None:
                self._open_gap(self._insert_index(u))
        else:  # running item: a gap opens only over the pinned section
            if u < self._pinned_zone_end() and (v - EDGE_PAD - self.B) <= DRAG_OUT:
                self._open_gap(self._insert_index(u))
            else:
                self._close_gap()
        self.update()

    def _finish_drag(self):
        d, self.drag = self.drag, None
        item = d["item"]
        self.merge_timer.stop()
        if d["src"] == "pin" and not d["out"] and d.get("armed") and d.get("mt") in self.items:
            self._close_gap()
            item.p, item.target = 1.0, 1.0
            self._merge(d["mt"], item)
        elif d["src"] == "pin":
            if d["out"]:
                self._close_gap()
                u, v = self._drag_center(d)
                self.poofs.append((time.monotonic(), self._rect(u, v, 0, 0).center()))
                self._save()
            else:
                index, presence = self._take_gap()
                index = len(self.items) if index is None else index
                item.p, item.target = presence or 1.0, 1.0
                self.items.insert(index, item)
                self._save()
        else:
            if self.drag_gap is not None:
                index, presence = self._take_gap()
                self._pin_running(item, index, presence)
            else:
                self._close_gap()
        self._ensure_anim()
        self._request_geometry()

    def _resize_sizes(self, B):
        pr = self.press
        if pr["M0"] <= pr["B0"]:
            return B, B                              # magnification was off: keep it off
        return B, int(min(256, max(B + 16, round(B * pr["M0"] / pr["B0"]))))

    def _resize_begin(self):
        """Size the window once for the biggest icons this drag can reach.

        While the divider is dragged only the painting changes; the window keeps one fixed
        size and position, so nothing is resized or moved per mouse event (that is what made
        the icons shake). The real, tight geometry is applied again on release.
        """
        pr = self.press
        saved = (self.cfg["icon_size"], self.cfg["magnified_size"])
        B, M = self._resize_sizes(MAX_ICON)
        self.cfg["icon_size"], self.cfg["magnified_size"] = B, M
        try:
            self._apply_geometry()
        finally:
            self.cfg["icon_size"], self.cfg["magnified_size"] = saved
        self.update()

    def _resize_drag(self, gp):
        pr = self.press
        # always measured from the press point in screen coordinates, so it cannot feed back
        # from the dock moving or resizing under the cursor
        d = {"bottom": pr["gp"].y() - gp.y(), "top": gp.y() - pr["gp"].y(),
             "left": gp.x() - pr["gp"].x(), "right": pr["gp"].x() - gp.x()}[self.edge]
        B = int(max(MIN_ICON, min(MAX_ICON, round(pr["B0"] + d))))
        old = (self.cfg["icon_size"], self.cfg["magnified_size"])
        while True:
            self.cfg["icon_size"], self.cfg["magnified_size"] = self._resize_sizes(B)
            if B <= MIN_ICON or self._base(self._entries())[1] <= self.L - 8:
                break
            B -= 1                      # a fast drag can jump past what fits: stop at the biggest that does
        if (self.cfg["icon_size"], self.cfg["magnified_size"]) != old:
            self.update()

    def mouseMoveEvent(self, e):
        u, v = self._uv(e.position())
        if self._resizing():
            self._resize_drag(e.globalPosition())
            return
        if self.press is not None:
            gp = e.globalPosition()
            dist = abs(gp.x() - self.press["gp"].x()) + abs(gp.y() - self.press["gp"].y())
            if self.press["move"]:
                if self.moving or dist > 8:
                    self.moving = True
                    self._move_to(gp.toPoint())
                return
            if self.drag is None and dist > 6 and self.press["entry"] is not None:
                self._start_drag(self.press["entry"])
            if self.drag is not None:
                self._update_drag(u, v)
                return
        self.mouse_u = u
        hot = self._on_divider(u, v)
        if hot != self.div_hot:
            self.div_hot = hot
            if hot:
                self.setCursor(Qt.CursorShape.SizeHorCursor if self.vertical else Qt.CursorShape.SizeVerCursor)
            else:
                self.unsetCursor()
        inband = self._in_band(u, v)
        if inband:
            self._clock_sync()
        self._hover_entry(self._entry_at(u, v) if inband else None)
        self._set_hover(1.0 if inband else 0.0)
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        press, self.press = self.press, None
        if press and press.get("resize"):
            self.div_hot = False
            self.unsetCursor()
            self._save()
            self._apply_geometry()
            self._recheck_hover()
            return
        if self.moving:
            self.moving = False
            self._save()
            self._apply_geometry()
        elif self.drag is not None:
            self._finish_drag()
        elif press and press["entry"] is not None:
            u, v = self._uv(e.position())
            if self._entry_at(u, v) is press["entry"]:
                self._activate(press["entry"])
        if self.geom_pending:
            self._apply_geometry()
        self._recheck_hover()
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self._clock_sync()
        self._arm_clock()

    def leaveEvent(self, e):
        if self.press is None:
            self.div_hot = False
            self.unsetCursor()
            self.pv_timer.stop()
            self.pv_target = None
            if self.preview.isVisible():
                self.preview.schedule_hide()       # the cursor may be heading into the popup
            else:
                self._set_hover(0.0)
            self.update()

    def _recheck_hover(self):
        pos = self.mapFromGlobal(QCursor.pos())
        if self.rect().contains(pos):
            u, v = self._uv(QPointF(pos))
            self.mouse_u = u
            self._set_hover(1.0 if self._in_band(u, v) else 0.0)
        else:
            self._set_hover(0.0)
        self._ensure_anim()

    def _move_to(self, gp):
        scr = QGuiApplication.screenAt(gp) or self._screen()
        g = scr.geometry()
        d = {"left": gp.x() - g.left(), "right": g.right() - gp.x(),
             "top": gp.y() - g.top(), "bottom": g.bottom() - gp.y()}
        edge = min(d, key=d.get)
        if edge != self.cfg["edge"] or scr.name() != (self.cfg.get("screen") or QGuiApplication.primaryScreen().name()):
            self.cfg["edge"] = edge
            self.cfg["screen"] = scr.name()
            self._apply_geometry()

    # ---- window previews -----------------------------------------------------------------
    def _previews_on(self):
        return bool(self.cfg.get("window_previews", True))

    def _wins_for(self, it):
        out = []
        for h in sorted(it.hwnds):
            w = self.winmap.get(h)
            if w:
                out.append({"hwnd": h, "title": w["title"], "iconic": w["iconic"]})
        return out

    def _hover_entry(self, e):
        if (not self._previews_on() or self.press is not None or self.drag is not None or self.moving
                or self.ext_drag is not None or self.hidden_for_fullscreen):
            e = None
        if e is not None and not e.hwnds:
            e = None
        visible = self.preview.isVisible()
        if e is None:
            self.pv_timer.stop()
            self.pv_target = None
            if visible:
                self.preview.schedule_hide()
            return
        self.preview.cancel_hide()
        if visible:
            if e is not self.preview.entry:
                self.pv_target = e
                self._show_preview()               # sliding along the dock: switch straight away
        elif e is not self.pv_target:
            self.pv_target = e
            self.pv_timer.start()

    def _show_preview(self):
        e = self.pv_target
        if e is None or not self._previews_on() or not e.hwnds:
            return
        if self.press is not None or self.drag is not None or self.moving or self.ext_drag is not None:
            return
        wins = self._wins_for(e)
        if not wins:
            return
        entries, lay = self._layout()
        for en, (st, sz) in zip(entries, lay):
            if en is e:
                r = self._rect(st, EDGE_PAD, sz, self.M).toRect()      # icon at its fully magnified size
                anchor = QRect(self.mapToGlobal(r.topLeft()), r.size())
                self.preview.show_for(e, anchor, self.edge, self._screen().availableGeometry(), wins)
                return

    def _refresh_preview(self):
        # live update while the popup is open (its timer only runs then)
        pv = self.preview
        e = pv.entry
        if not pv.isVisible() or e is None:
            return
        self._poll()
        if e.target <= 0 or not e.hwnds:
            pv.hide_popup()
            return
        wins = self._wins_for(e)
        if wins:
            pv.set_windows(wins)
        else:
            pv.hide_popup()

    def _on_preview_hidden(self):
        self.pv_target = None
        self._recheck_hover()
        self.update()

    def _cancel_preview(self):
        self.pv_timer.stop()
        self.pv_target = None
        if self.preview.isVisible():
            self.preview.hide_popup()

    # ---- windows & running apps ------------------------------------------------------
    @staticmethod
    def _match(it, w):
        m = it.match
        if m:
            if m.get("class") and w["cls"] != m["class"]:
                return False
            if m.get("title") and w["title"] != m["title"]:
                return False
            if m.get("exe") and os.path.basename(w["exe"]) != m["exe"].lower():
                return False
            return True
        return bool(it.exe) and w["exe"] == it.exe

    @staticmethod
    def _skip_window(w):
        """True for windows that are not a real app window (helpers, hosts, popups, shell)."""
        exe, cls = w["exe"], w["cls"]
        if not exe or cls in SKIP_CLASSES:
            return True
        base = os.path.basename(exe)
        if base in SKIP_EXES:
            return True
        if base == "explorer.exe" and cls != "CabinetWClass":
            return True
        # Chromium/Electron: only the main window class is a real window (_0 = hidden message
        # window, other numbers = popups/tooltips); this is what filters Edge background hosts.
        if cls.startswith("Chrome_WidgetWin_") and cls != "Chrome_WidgetWin_1":
            return True
        if cls.startswith(("Chrome_RenderWidgetHost", "Intermediate D3D")):
            return True
        if not w.get("iconic", False) and (w.get("w", 999) < 100 or w.get("h", 999) < 40):
            return True                      # a minimized window is tiny but real; otherwise tiny = helper
        ex = w.get("ex", 0)
        if ex & WS_EX_NOACTIVATE and not ex & WS_EX_APPWINDOW:
            return True
        return False

    def _scan(self):
        """Assign open windows to pinned items; return {exe: info} for the rest."""
        wins = dockwin.list_app_windows(os.getpid())
        self.winmap = {w["hwnd"]: w for w in wins}
        pins = self._all_pins()
        assigned = {id(it): [] for it in pins}
        exes = {id(it): set() for it in pins}
        rest = {}
        for w in wins:
            if self._skip_window(w):
                continue
            owner = next((it for it in pins if self._match(it, w)), None)
            if owner is not None:
                assigned[id(owner)].append(w["hwnd"])
                exes[id(owner)].add(w["exe_raw"])
                continue
            info = rest.setdefault(w["exe"], {"hwnds": [], "title": w["title"], "raw": w["exe_raw"],
                                              "aumid": w.get("aumid")})
            info["hwnds"].append(w["hwnd"])
        changed = False
        for it in pins:
            it.hwnds = assigned[id(it)]
            it.proc_exes = exes[id(it)]
            running = bool(it.hwnds)
            if running != it.running:
                it.running = running
                changed = True
        for g in self.items:
            if is_group(g) and g.update_running():
                changed = True
        if changed and self.group_popup.isVisible():
            self.group_popup.update()
        return rest, changed

    def _all_pins(self):
        """Every pinned app, including the apps inside groups."""
        out = []
        for it in self.items:
            out.extend(it.members if is_group(it) else [it])
        return out

    def _group_of(self, it):
        for g in self.items:
            if is_group(g) and it in g.members:
                return g
        return None

    def _running_item(self, key, info):
        it = self.run_cache.get(key)
        if it is None:
            aumid = info.get("aumid")
            if aumid:
                data = {"path": "shell:AppsFolder\\" + aumid, "match": {"exe": os.path.basename(key)}}
            else:
                data = {"path": info["raw"]}
            try:
                it = DockItem(data, kind="run", hint_exe=os.path.basename(key))
                if it.missing and aumid and info["raw"]:
                    # the process reports an app ID that has no Start entry; use the exe instead
                    it = DockItem({"path": info["raw"]}, kind="run", hint_exe=os.path.basename(key))
                fd = dockwin.file_description(info["raw"]) if info["raw"] else None
                if fd:
                    it.data["name"] = it.name = fd
            except Exception:
                return None
            if it.missing or not it.name:
                it.data["name"] = it.name = info["title"] or os.path.basename(key)
            it.key = key
            self.run_cache[key] = it
        return it

    def _poll(self):
        try:
            rest, changed = self._scan()
        except Exception:
            return
        structure = False
        current = {r.key: r for r in self.running}
        for key, info in rest.items():
            it = current.get(key)
            if it is None:
                it = self._running_item(key, info)
                if it is None:
                    continue
                it.p, it.target = 0.0, 1.0
                self.running.append(it)
                structure = True
            elif it.target <= 0:
                it.target = 1.0
                structure = True
            it.hwnds = info["hwnds"]
            it.title = info["title"]
            it.proc_exes = {info["raw"]}
            it.running = True
        for it in self.running:
            if it.key not in rest and it.target > 0:
                if self.drag is not None and self.drag["item"] is it:
                    continue
                it.target = 0.0
                structure = True
        if structure:
            self._ensure_anim()
            self._request_geometry()
        self._fullscreen_check()
        self._clock_sync()
        if changed or structure:
            self.update()

    def _fullscreen_check(self):
        hwnd = int(self.winId())
        try:
            full = dockwin.fullscreen_app_on_monitor_of(hwnd, os.getpid())
        except Exception:
            full = False
        if full and self.isVisible():
            self._cancel_preview()
            self.hidden_for_fullscreen = True
            self.hide()
        elif not full and self.hidden_for_fullscreen:
            self.hidden_for_fullscreen = False
            self.show()
        elif self.isVisible():
            dockwin.set_topmost(hwnd)
            if self.preview.isVisible():
                dockwin.set_topmost(int(self.preview.winId()))     # keep the popup above the dock

    # ---- launching ---------------------------------------------------------------------
    def _activate(self, it):
        if is_group(it):
            self._open_group(it)
            return
        if it.missing:
            if it.kind == "pin":
                ans = QMessageBox.question(None, APP_NAME, "Can't find:\n%s\n\nRemove it from the dock?" % it.path)
                # (works inside a group too: _remove takes it out of its group)
                if ans == QMessageBox.StandardButton.Yes:
                    self._remove(it)
            return
        try:
            self._scan()
        except Exception:
            pass
        wins = it.hwnds
        if it.kind == "run" and not wins:
            return
        if wins:
            fg = dockwin.foreground_window()
            target = wins[-1] if (fg in wins and len(wins) > 1) else wins[0]
            dockwin.focus_window(target)
            return
        try:
            if it.launch:
                os.startfile(it.launch)
            elif is_shell_path(it.path):
                os.startfile(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "explorer.exe"),
                             arguments=it.path)
            elif it.exe and os.path.splitext(it.path)[1].lower() == ".exe":
                if it.args:
                    os.startfile(it.path, arguments=it.args, cwd=os.path.dirname(it.path))
                else:
                    os.startfile(it.path, cwd=os.path.dirname(it.path))
            else:
                os.startfile(it.path)
        except OSError as ex:
            QMessageBox.warning(None, APP_NAME, "Couldn't open %s:\n%s" % (it.name, ex))
            return
        it.bounce_start = time.monotonic()
        self._ensure_anim()
        QTimer.singleShot(1500, self._poll)

    # ---- items ------------------------------------------------------------------------
    def _save(self):
        self.cfg["items"] = [it.data for it in self.items]
        try:
            dockconfig.save(self.cfg)
        except OSError as ex:
            QMessageBox.warning(None, APP_NAME, "Couldn't save settings:\n%s" % ex)

    def _known(self, path):
        key = path if (is_url(path) or is_shell_path(path)) else os.path.normcase(os.path.normpath(path))
        for it in self._all_pins():
            p = it.path
            other = p if (is_url(p) or is_shell_path(p)) else os.path.normcase(os.path.normpath(p))
            if other.lower() == key.lower():
                return True
        return False

    def _add_paths(self, paths, index=None, presence=0.0):
        index = len(self.items) if index is None else max(0, min(index, len(self.items)))
        added = 0
        for p in paths:
            if not (is_url(p) or is_shell_path(p)):
                p = os.path.normpath(p)
                if not os.path.exists(p):
                    continue
            if self._known(p):
                continue
            try:
                it = DockItem({"path": p})
            except Exception:
                continue
            it.p, it.target = (presence if added == 0 and presence > 0 else 0.0), 1.0
            self.items.insert(index + added, it)
            added += 1
        if added:
            self._save()
            self._ensure_anim()
            self._request_geometry()
            QTimer.singleShot(200, self._poll)
        return added

    def _pin_running(self, it, index=None, presence=0.0):
        data = {"path": it.path, "name": it.name}
        if it.match:
            data["match"] = dict(it.match)
        new = DockItem(data)
        index = len(self.items) if index is None else max(0, min(index, len(self.items)))
        new.p, new.target = (presence if presence > 0 else 0.0), 1.0
        new.running, new.hwnds = it.running, list(it.hwnds)
        self.items.insert(index, new)
        it.target = 0.0
        self._save()
        self._ensure_anim()
        self._request_geometry()

    def _remove(self, it):
        g = self._group_of(it)
        if g is not None:
            g.members.remove(it)
            self._group_changed(g)
            return
        if it not in self.items:
            return
        i = self.items.index(it)
        del self.items[i]
        self.gaps.append(Slot("gap", index=i, p=1.0, target=0.0))   # close the slot smoothly
        self._save()
        self._ensure_anim()
        self._request_geometry()
        QTimer.singleShot(200, self._poll)

    # ---- drag & drop from Explorer / desktop / Start --------------------------------
    @staticmethod
    def _mime_paths(mime):
        paths = []
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and url.toLocalFile():
                    paths.append(url.toLocalFile())
                elif url.scheme() in ("http", "https"):
                    paths.append(url.toString())
        if not paths:
            for fmt in mime.formats():
                if "Shell IDList Array" in fmt:
                    try:
                        paths = dockwin.parse_shell_idlist(bytes(mime.data(fmt)))
                    except Exception:
                        paths = []
                    break
        return paths

    @staticmethod
    def _accept(e):
        # Never accept a "move": Explorer would delete the original file.
        if e.possibleActions() & Qt.DropAction.LinkAction:
            e.setDropAction(Qt.DropAction.LinkAction)
        else:
            e.setDropAction(Qt.DropAction.CopyAction)
        e.accept()

    def dragEnterEvent(self, e):
        paths = self._mime_paths(e.mimeData())
        _debug("dragEnter formats=%s paths=%s actions=%s" % (e.mimeData().formats(), paths, e.possibleActions()))
        if not paths:
            e.ignore()
            return
        self.ext_drag = paths
        self._accept(e)
        self._drag_over(e)

    def _drag_over(self, e):
        u, v = self._uv(e.position())
        self.mouse_u = u
        self._set_hover(1.0)
        self._open_gap(self._insert_index(u))
        self.update()

    def dragMoveEvent(self, e):
        if self.ext_drag is None:
            e.ignore()
            return
        self._accept(e)
        self._drag_over(e)

    def dragLeaveEvent(self, e):
        _debug("dragLeave")
        self.ext_drag = None
        self._close_gap()
        if self.geom_pending:
            self._apply_geometry()
        self._recheck_hover()

    def dropEvent(self, e):
        paths = self.ext_drag or self._mime_paths(e.mimeData())
        _debug("drop paths=%s gap=%s" % (paths, self.drag_gap and self.drag_gap.index))
        self.ext_drag = None
        self._accept(e)
        index, presence = self._take_gap()
        if index is None:
            u, v = self._uv(e.position())
            index = self._insert_index(u)
        if not self._add_paths(paths, index, presence):
            self._ensure_anim()
        if self.geom_pending:
            self._apply_geometry()
        self._recheck_hover()

    # ---- context menu ---------------------------------------------------------------
    def contextMenuEvent(self, e):
        self._cancel_preview()
        u, v = self._uv(QPointF(e.pos()))
        it = self._entry_at(u, v)
        if it is not None and it.kind == "clock":
            it = None                      # the clock gets the plain dock menu
        menu = QMenu(self)
        if it is not None:
            if is_group(it):
                self._group_menu(menu, it)
            else:
                self._item_menu(menu, it)
            menu.addSeparator()
        menu.addAction("Add app…").triggered.connect(self._add_app_dialog)
        menu.addAction("Add folder…").triggered.connect(self._add_folder_dialog)
        menu.addSeparator()

        pos_menu = menu.addMenu("Position")
        group = QActionGroup(pos_menu)
        cur_screen = self._screen()
        for n, s in enumerate(QGuiApplication.screens(), 1):
            g = s.geometry()
            label = "Monitor %d  (%d×%d%s)" % (n, g.width(), g.height(),
                                               ", primary" if s is QGuiApplication.primaryScreen() else "")
            sub = pos_menu.addMenu(label)
            for edge in dockconfig.EDGES:
                a = sub.addAction(edge.capitalize())
                a.setCheckable(True)
                a.setChecked(s is cur_screen and edge == self.edge)
                group.addAction(a)
                a.triggered.connect(lambda _c=False, s=s, edge=edge: self._set_position(s, edge))
        pos_menu.addSeparator()
        pos_menu.addAction("Tip: Shift+drag the dock to move it").setEnabled(False)

        size_menu = menu.addMenu("Icon size")
        g1 = QActionGroup(size_menu)
        for sz in dockconfig.ICON_SIZES:
            a = size_menu.addAction("%d px" % sz)
            a.setCheckable(True)
            a.setChecked(sz == self.B)
            g1.addAction(a)
            a.triggered.connect(lambda _c=False, sz=sz: self._set_cfg("icon_size", sz))

        style_menu = menu.addMenu("Icon style")
        gs = QActionGroup(style_menu)
        for value, label in (("simple", "Simple"), ("original", "Original")):
            a = style_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(ICON_STYLE == value)
            gs.addAction(a)
            a.triggered.connect(lambda _c=False, value=value: self._set_icon_style(value))

        flt_menu = menu.addMenu("Icon filter")
        gf = QActionGroup(flt_menu)
        cur_filter = self.cfg.get("icon_filter", "none")
        for value, label in dockfilter.FILTERS:
            a = flt_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(cur_filter == value)
            gf.addAction(a)
            a.triggered.connect(lambda _c=False, value=value: self._set_filter(value))
        flt_menu.addSeparator()
        tint_menu = flt_menu.addMenu("Tint color")
        gt = QActionGroup(tint_menu)
        cur_tint = str(self.cfg.get("tint_color", dockfilter.DEFAULT_TINT)).lower()
        for label, hexv in dockfilter.TINT_PRESETS:
            a = tint_menu.addAction(self._swatch(hexv), label)
            a.setCheckable(True)
            a.setChecked(cur_tint == hexv)
            gt.addAction(a)
            a.triggered.connect(lambda _c=False, hexv=hexv: self._set_tint(hexv))
        is_custom = cur_tint not in [h for _l, h in dockfilter.TINT_PRESETS]
        a = tint_menu.addAction(self._swatch(cur_tint) if is_custom else QIcon(), "Custom…")
        a.setCheckable(True)
        a.setChecked(is_custom)
        gt.addAction(a)
        a.triggered.connect(lambda _c=False: self._custom_tint())
        flt_menu.addSeparator()
        flt_menu.addAction("Adjust…").triggered.connect(self._adjust_filter)

        ds_menu = menu.addMenu("Divider style")
        gd = QActionGroup(ds_menu)
        for value, label in (("standard", "Standard"), ("cosmic", "Cosmic")):
            a = ds_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(self._divider_style() == value)
            gd.addAction(a)
            a.triggered.connect(lambda _c=False, value=value: self._set_divider_style(value))

        ck = menu.addAction("Show clock")
        ck.setCheckable(True)
        ck.setChecked(self._clock_on())
        ck.triggered.connect(lambda on: self._set_clock(bool(on)))

        cs_menu = menu.addMenu("Clock style")
        gc = QActionGroup(cs_menu)
        for value, label in dockclock.STYLES:
            a = cs_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(self._clock_style() == value)
            gc.addAction(a)
            a.triggered.connect(lambda _c=False, value=value: self._set_clock_style(value))
        nc_menu = menu.addMenu("Neon color")
        nc_menu.setEnabled(self._clock_style() == "neon")      # only the Neon clock uses it
        gn = QActionGroup(nc_menu)
        cur_neon = str(self.cfg.get("neon_color", dockclock.DEFAULT_NEON)).lower()
        for label, hexv in dockclock.NEON_PRESETS:
            a = nc_menu.addAction(self._swatch(hexv), label)
            a.setCheckable(True)
            a.setChecked(cur_neon == hexv)
            gn.addAction(a)
            a.triggered.connect(lambda _c=False, hexv=hexv: self._set_neon(hexv))
        neon_custom = cur_neon not in [h for _l, h in dockclock.NEON_PRESETS]
        a = nc_menu.addAction(self._swatch(cur_neon) if neon_custom else QIcon(), "Custom…")
        a.setCheckable(True)
        a.setChecked(neon_custom)
        gn.addAction(a)
        a.triggered.connect(lambda _c=False: self._custom_neon())
        h24 = menu.addAction("24-hour time")
        h24.setCheckable(True)
        h24.setChecked(bool(self.cfg.get("clock_24h", False)))
        h24.triggered.connect(lambda on: self._set_clock_24h(bool(on)))

        pv = menu.addAction("Window previews")
        pv.setCheckable(True)
        pv.setChecked(self._previews_on())
        pv.triggered.connect(lambda on: self._set_previews(bool(on)))

        mag_menu = menu.addMenu("Magnified size")
        g2 = QActionGroup(mag_menu)
        off = mag_menu.addAction("Off")
        off.setCheckable(True)
        off.setChecked(self.M <= self.B)
        g2.addAction(off)
        off.triggered.connect(lambda: self._set_cfg("magnified_size", self.B))
        for sz in dockconfig.MAGNIFIED_SIZES:
            a = mag_menu.addAction("%d px" % sz)
            a.setCheckable(True)
            a.setChecked(sz == self.M and self.M > self.B)
            a.setEnabled(sz > self.B)
            g2.addAction(a)
            a.triggered.connect(lambda _c=False, sz=sz: self._set_cfg("magnified_size", sz))

        menu.addSeparator()
        startup = menu.addAction("Start with Windows")
        startup.setCheckable(True)
        startup.setChecked(os.path.exists(dockconfig.STARTUP_LNK))
        startup.triggered.connect(self._toggle_startup)
        menu.addSeparator()
        menu.addAction("Quit Dock").triggered.connect(QApplication.instance().quit)

        self._set_hover(0.0)
        menu.exec(self._menu_pos(menu, u))
        self._recheck_hover()

    def _item_menu(self, menu, it):
        """The per-app part of the right-click menu (also used inside a group's popup)."""
        title = menu.addAction(it.name)
        title.setEnabled(False)
        if it.kind == "run":
            menu.addAction("Keep in Dock").triggered.connect(lambda: self._pin_running(it))
            if not is_shell_path(it.path):
                menu.addAction("Show in Explorer").triggered.connect(lambda: self._reveal(it.path))
        else:
            menu.addAction("Open").triggered.connect(lambda: self._activate(it))
            if not is_shell_path(it.path) and not is_url(it.path):
                menu.addAction("Show in Explorer").triggered.connect(lambda: self._reveal(it.path))
            menu.addAction("Remove from Dock").triggered.connect(lambda: self._remove(it))
            if self._group_of(it) is not None:
                menu.addAction("Move out of group").triggered.connect(lambda: self._move_out_of_group(it))
            menu.addSeparator()
            menu.addAction("Change icon…").triggered.connect(lambda: self._change_icon(it))
            if it.data.get("icon") and it.data.get("icon") != "system":
                menu.addAction("Reset icon").triggered.connect(lambda: self._set_icon(it, None))
            if it.default_icon and it.data.get("icon") != "system":
                menu.addAction("Use Windows icon").triggered.connect(lambda: self._set_icon(it, "system"))
            skip = menu.addAction("Skip filter")
            skip.setCheckable(True)
            skip.setChecked(bool(it.data.get("no_filter")))
            skip.triggered.connect(lambda on, it=it: self._set_skip_filter(it, bool(on)))
        if it.hwnds:
            menu.addSeparator()
            menu.addAction("Close").triggered.connect(lambda: self._close_app(it))
            killable = sorted(x for x in it.proc_exes if dockwin.can_end_task(x))
            if killable:
                menu.addAction("End task…").triggered.connect(lambda: self._end_task(it, killable))

    # ---- groups ----------------------------------------------------------------------
    def _group_menu(self, menu, g):
        title = menu.addAction("%s  (%d apps)" % (g.name, len(g.members)))
        title.setEnabled(False)
        menu.addAction("Open").triggered.connect(lambda: self._open_group(g))
        menu.addAction("Rename group…").triggered.connect(lambda: self._rename_group(g))
        menu.addAction("Ungroup").triggered.connect(lambda: self._ungroup(g))
        menu.addAction("Remove group…").triggered.connect(lambda: self._remove_group(g))

    def _entry_u(self, it):
        entries, lay = self._layout()
        for e, (st, sz) in zip(entries, lay):
            if e is it:
                return st + sz / 2
        return self.L / 2

    def _open_group(self, g):
        if g not in self.items:
            return
        self._cancel_preview()
        self._set_hover(0.0)
        self.group_popup.open_for(g, self._entry_u(g))

    def _on_group_popup_hidden(self):
        self._recheck_hover()
        self.update()

    def _activate_member(self, g, m):
        self._activate(m)
        if m.bounce_start and g in self.items:
            g.bounce_start = m.bounce_start          # the group's icon bounces in the dock
            self._ensure_anim()

    def _new_group_name(self):
        names = {g.name for g in self.items if is_group(g)}
        n, name = 1, dockgroup.DEFAULT_NAME
        while name in names:
            n += 1
            name = "%s %d" % (dockgroup.DEFAULT_NAME, n)
        return name

    def _merge(self, target, item):
        """Drop item onto target: add it to target's group, or make a new group of the two."""
        if is_group(target):
            target.members.append(item)
            self._group_changed(target)
            return
        i = self.items.index(target)
        g = GroupItem(self._new_group_name(), [target, item])
        g.p, g.target = target.p, 1.0
        g.update_running()
        self.items[i] = g
        self._save()
        self._ensure_anim()
        self._request_geometry()

    def _group_changed(self, g):
        """Members changed: redraw, save, and dissolve a group left with one app (or none)."""
        if g in self.items:
            i = self.items.index(g)
            if len(g.members) == 1:
                m = g.members[0]
                m.p, m.target = 1.0, 1.0
                self.items[i] = m
            elif not g.members:
                del self.items[i]
                self.gaps.append(Slot("gap", index=i, p=1.0, target=0.0))
            else:
                g.invalidate()
                g.update_running()
        self._save()
        self._ensure_anim()
        self._request_geometry()
        self.group_popup.refresh()
        self.update()

    def _ungroup(self, g):
        if g not in self.items:
            return
        if self.group_popup.isVisible():
            self.group_popup.close()
        i = self.items.index(g)
        for m in g.members:
            m.p, m.target = 1.0, 1.0
        self.items[i:i + 1] = g.members
        self._save()
        self._ensure_anim()
        self._request_geometry()

    def _remove_group(self, g):
        if g not in self.items:
            return
        box = QMessageBox(QMessageBox.Icon.Question, APP_NAME,
                          "Remove the group “%s” and its %d apps from the dock?\n\n"
                          "(The apps themselves aren't touched.)" % (g.name, len(g.members)),
                          QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        box.button(QMessageBox.StandardButton.Ok).setText("Remove")
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        box.setEscapeButton(QMessageBox.StandardButton.Cancel)
        box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        if box.exec() != QMessageBox.StandardButton.Ok or g not in self.items:
            return
        if self.group_popup.isVisible():
            self.group_popup.close()
        i = self.items.index(g)
        del self.items[i]
        self.gaps.append(Slot("gap", index=i, p=1.0, target=0.0))
        self._save()
        self._ensure_anim()
        self._request_geometry()

    def _rename_group(self, g):
        dlg = QInputDialog()
        dlg.setWindowTitle("Rename group")
        dlg.setLabelText("Group name:")
        dlg.setTextValue(g.name)
        dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        dlg.move(self._dialog_pos(dlg))
        if not dlg.exec():
            return
        name = dlg.textValue().strip()
        if name and g in self.items:
            g.name = name[:60]
            self._save()
            self.group_popup.refresh()
            self.update()

    def _move_out_of_group(self, m):
        g = self._group_of(m)
        if g is None:
            return
        g.members.remove(m)
        m.p, m.target = 0.0, 1.0
        self.items.insert(self.items.index(g) + 1, m)
        self._group_changed(g)

    def _group_drag_over(self, gpos):
        """An app dragged out of a group's popup: open a gap in the pinned section under it."""
        if gpos is None:
            self._close_gap()
            return
        pos = self.mapFromGlobal(gpos.toPoint())
        if not self.rect().contains(pos):
            self._close_gap()
            return
        u, v = self._uv(QPointF(pos))
        if v <= EDGE_PAD + self.M + DROP_SLACK and u < self._pinned_zone_end():
            self._open_gap(self._insert_index(u))
        else:
            self._close_gap()

    def _group_drop_out(self, g, m, gpos):
        self._group_drag_over(gpos)
        if self.drag_gap is None or g not in self.items or m not in g.members:
            self._close_gap()
            return
        index, presence = self._take_gap()
        g.members.remove(m)
        m.p, m.target = presence or 1.0, 1.0
        self.items.insert(index, m)
        self._group_changed(g)

    def _menu_pos(self, menu, u):
        """Top-left for the context menu so it opens fully outside the dock's band
        (magnified icons included), aligned with the clicked spot along the dock."""
        menu.ensurePolished()
        return self._outside_pos(menu.sizeHint(), u)

    def _outside_pos(self, sz, u):
        """Top-left for a popup of size sz just outside the dock's band (8 px gap), centred on u."""
        gap = 8
        extent = EDGE_PAD + self.M + gap          # distance from the screen edge to the menu
        g = self.geometry()
        pt = self.mapToGlobal(self._rect(u, 0, 0, 0).topLeft().toPoint())
        along = pt.x() if not self.vertical else pt.y()
        avail = self._screen().availableGeometry()
        if not self.vertical:
            x = along - sz.width() // 2
            x = max(avail.left(), min(x, avail.right() - sz.width() + 1))
            if self.edge == "top":
                y = g.top() + extent
            else:
                y = g.bottom() + 1 - extent - sz.height()
            return QPoint(int(x), int(y))
        y = along - sz.height() // 2
        y = max(avail.top(), min(y, avail.bottom() - sz.height() + 1))
        if self.edge == "left":
            x = g.left() + extent
        else:
            x = g.right() + 1 - extent - sz.width()
        return QPoint(int(x), int(y))

    def _change_icon(self, it):
        start = os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(None, "Choose an icon for %s" % it.name, start,
                                              "Images (*.png *.ico *.jpg *.jpeg *.bmp);;All files (*)")
        if not path:
            return
        img = load_image_file(path)
        if img is None:
            QMessageBox.warning(None, APP_NAME, "Couldn't read that image.")
            return
        if max(img.width(), img.height()) > 512:
            img = img.scaled(512, 512, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        os.makedirs(ICON_USER_DIR, exist_ok=True)
        slug = "".join(c if c.isalnum() else "-" for c in it.name.lower())[:24] or "icon"
        name = "%s-%d.png" % (slug, int(time.time()))
        if not img.save(os.path.join(ICON_USER_DIR, name), "PNG"):
            QMessageBox.warning(None, APP_NAME, "Couldn't save the icon.")
            return
        self._set_icon(it, name)

    def _set_icon(self, it, value):
        """value: a file name in %APPDATA%\\Dock\\icons, 'system' (Windows icon), or None (default)."""
        g = self._group_of(it)
        if it not in self.items and g is None:
            return
        data = dict(it.data)
        if value is None:
            data.pop("icon", None)
        else:
            data["icon"] = value
        new = DockItem(data)
        new.p, new.target = it.p, it.target
        new.running, new.hwnds, new.proc_exes = it.running, it.hwnds, it.proc_exes
        if g is not None:
            g.members[g.members.index(it)] = new
            self._group_changed(g)
            return
        self.items[self.items.index(it)] = new
        self._save()
        self.update()

    def _close_app(self, it):
        dockwin.close_windows(list(it.hwnds))
        QTimer.singleShot(1200, self._poll)

    def _end_task(self, it, exes):
        box = QMessageBox()
        box.setWindowFlags(box.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        box.setWindowTitle("End task")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText("End task for %s?" % it.name)
        box.setInformativeText("Unsaved work will be lost.")
        end = box.addButton("End task", QMessageBox.ButtonRole.DestructiveRole)
        cancel = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() is not end:
            return
        for exe in exes:
            dockwin.end_task(exe)
        QTimer.singleShot(600, self._poll)

    def _reveal(self, path):
        try:
            os.startfile(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "explorer.exe"),
                         arguments='/select,"%s"' % path)
        except OSError:
            pass

    def _set_position(self, screen, edge):
        self.cfg["screen"] = screen.name()
        self.cfg["edge"] = edge
        self._save()
        self._apply_geometry()

    def _set_icon_style(self, style):
        self.cfg["icon_style"] = style
        set_icon_style(style)
        self._reload_icons()
        self._save()

    # ---- icon filters -------------------------------------------------------------------
    @staticmethod
    def _swatch(hexv):
        pm = QPixmap(14, 14)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 90), 1))
        p.setBrush(QColor(hexv))
        p.drawEllipse(1, 1, 12, 12)
        p.end()
        return QIcon(pm)

    def _apply_filter(self):
        """Re-read the filter settings (drops every cached filtered image) and repaint."""
        dockfilter.configure(self.cfg)
        self.update()
        if self.preview.isVisible():
            self.preview.update()

    def _set_filter(self, name):
        self.cfg["icon_filter"] = name
        self._apply_filter()
        self._save()

    def _set_tint(self, hexv):
        self.cfg["tint_color"] = hexv.lower()
        self.cfg["icon_filter"] = "tinted"       # picking a colour means you want it to show
        self._apply_filter()
        self._save()

    def _custom_tint(self):
        old = (self.cfg.get("tint_color"), self.cfg.get("icon_filter"))
        dlg = QColorDialog(QColor(self.cfg.get("tint_color", dockfilter.DEFAULT_TINT)))
        dlg.setWindowTitle("Tint color")
        dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        dlg.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, True)

        def live(c):
            self.cfg["tint_color"] = c.name()
            self.cfg["icon_filter"] = "tinted"
            self._filter_timer.start()
        dlg.currentColorChanged.connect(live)
        dlg.move(self._dialog_pos(dlg))
        if dlg.exec():
            self._set_tint(dlg.selectedColor().name())
        else:
            self.cfg["tint_color"], self.cfg["icon_filter"] = old
            self._apply_filter()

    def _adjust_filter(self):
        dlg = dockfilter.AdjustDialog(self.cfg)
        dlg.changed.connect(self._filter_timer.start)      # debounced live preview on the dock
        dlg.adjustSize()
        dlg.move(self._dialog_pos(dlg))
        ok = dlg.exec()
        self._filter_timer.stop()
        self._apply_filter()
        if ok:
            self._save()

    def _dialog_pos(self, dlg):
        """Next to the dock (not on top of it) so the live preview stays visible."""
        dlg.adjustSize()
        sz = dlg.sizeHint()
        g = self.geometry()
        avail = self._screen().availableGeometry()
        gap = 16
        if not self.vertical:
            x = g.center().x() - sz.width() // 2
            y = g.top() + EDGE_PAD + self.M + gap if self.edge == "top" else g.bottom() - EDGE_PAD - self.M - gap - sz.height()
        else:
            y = g.center().y() - sz.height() // 2
            x = g.left() + EDGE_PAD + self.M + gap if self.edge == "left" else g.right() - EDGE_PAD - self.M - gap - sz.width()
        x = max(avail.left(), min(x, avail.right() - sz.width()))
        y = max(avail.top(), min(y, avail.bottom() - sz.height()))
        return QPoint(int(x), int(y))

    def _set_skip_filter(self, it, on):
        g = self._group_of(it)
        if it not in self.items and g is None:
            return                      # only pinned items can be saved
        if on:
            it.data["no_filter"] = True
        else:
            it.data.pop("no_filter", None)
        it._fgen = -1
        if g is not None:
            self._group_changed(g)
            return
        self._save()
        self.update()

    def _reload_icons(self):
        """Rebuild every item's images for the current style (custom icons keep priority)."""
        def rebuild(old):
            new = DockItem(old.data, kind=old.kind, hint_exe=old.hint_exe)
            new.key, new.p, new.target = old.key, old.p, old.target
            new.running, new.hwnds, new.proc_exes = old.running, old.hwnds, old.proc_exes
            new.title, new.bounce_start = old.title, old.bounce_start
            return new
        def rebuild_any(old):
            if not is_group(old):
                return rebuild(old)
            g = GroupItem(old.name, [rebuild(m) for m in old.members])
            g.p, g.target, g.bounce_start = old.p, old.target, old.bounce_start
            g.update_running()
            return g
        pressed = self.press.get("entry") if self.press else None
        if self.group_popup.isVisible():
            self.group_popup.close()
        self.items = [rebuild_any(it) for it in self.items]
        self.running = [rebuild(it) for it in self.running]
        self.run_cache.clear()
        for r in self.running:
            if r.key:
                self.run_cache[r.key] = r
        if pressed is not None or self.drag is not None:
            self.press = None
            self.drag = None
        self.update()

    def _set_previews(self, on):
        self.cfg["window_previews"] = on
        self._save()
        if not on:
            self._cancel_preview()

    def _set_cfg(self, key, value):
        self.cfg[key] = value
        self._save()
        self._apply_geometry()

    def _add_app_dialog(self):
        start = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), r"Microsoft\Windows\Start Menu\Programs")
        files, _ = QFileDialog.getOpenFileNames(None, "Add app to Dock", start,
                                                "Apps and shortcuts (*.exe *.lnk *.url);;All files (*)")
        if files:
            self._add_paths(files)

    def _add_folder_dialog(self):
        folder = QFileDialog.getExistingDirectory(None, "Add folder to Dock", os.path.expanduser("~"))
        if folder:
            self._add_paths([folder])

    def _toggle_startup(self, checked):
        try:
            if checked:
                if getattr(sys, "frozen", False):
                    target, args, wd = sys.executable, "", os.path.dirname(sys.executable)
                else:
                    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                    script = os.path.abspath(__file__)
                    target, args, wd = pyw, '"%s"' % script, os.path.dirname(script)
                os.makedirs(dockconfig.STARTUP_DIR, exist_ok=True)
                dockwin.create_shortcut(dockconfig.STARTUP_LNK, target, args, wd,
                                        icon=target if getattr(sys, "frozen", False) else "",
                                        description="Dock")
            elif os.path.exists(dockconfig.STARTUP_LNK):
                os.remove(dockconfig.STARTUP_LNK)
        except OSError as ex:
            QMessageBox.warning(None, APP_NAME, "Couldn't change the startup setting:\n%s" % ex)


MENU_QSS = """
QMenu { background: #2a2a2e; color: #f2f2f2; border: 1px solid #45454b; padding: 5px; }
QMenu::item { padding: 6px 26px 6px 26px; border-radius: 4px; }
QMenu::item:selected { background: #3a6fd8; color: white; }
QMenu::item:disabled { color: #8c8c92; }
QMenu::separator { height: 1px; background: #45454b; margin: 5px 8px; }
QMenu::indicator { width: 14px; height: 14px; left: 6px; }
QMessageBox { background: #2a2a2e; }
QMessageBox QLabel { color: #f2f2f2; font-size: 10pt; }
QMessageBox QPushButton { background: #3a3a40; color: #f2f2f2; border: 1px solid #55555c; border-radius: 5px;
                          padding: 5px 16px; min-width: 70px; }
QMessageBox QPushButton:hover { background: #47474e; }
QMessageBox QPushButton:default { border: 1px solid #3a6fd8; }
"""


def _log_exception(etype, value, tb):
    # Keep running after an unexpected error instead of letting PyQt abort; log it locally.
    import traceback
    text = "".join(traceback.format_exception(etype, value, tb))
    if sys.stderr:
        print(text, file=sys.stderr, flush=True)
    try:
        os.makedirs(dockconfig.CONFIG_DIR, exist_ok=True)
        with open(os.path.join(dockconfig.CONFIG_DIR, "error.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def main():
    sys.excepthook = _log_exception
    dockwin.com_init()
    mutex = dockwin.single_instance("Local\\meisterluke.Dock.single-instance")
    if mutex is None:
        return 0
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    ico = resource(os.path.join("assets", "dock.ico"))
    if os.path.exists(ico):
        app.setWindowIcon(QIcon(ico))
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(42, 42, 46))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(242, 242, 242))
    pal.setColor(QPalette.ColorRole.Base, QColor(30, 30, 34))
    pal.setColor(QPalette.ColorRole.Text, QColor(242, 242, 242))
    pal.setColor(QPalette.ColorRole.Button, QColor(52, 52, 58))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(242, 242, 242))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(58, 111, 216))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(pal)
    app.setStyleSheet(MENU_QSS)
    cfg = dockconfig.load()
    set_icon_style(cfg.get("icon_style", "simple"))
    dockfilter.configure(cfg)
    dockclock.set_neon(cfg.get("neon_color", dockclock.DEFAULT_NEON))
    try:   # add the new key once, leaving everything else as it was
        with open(dockconfig.CONFIG_PATH, encoding="utf-8-sig") as f:
            raw = json.load(f)
        if not isinstance(raw, dict) or any(k not in raw for k in dockconfig.DEFAULTS):
            dockconfig.save(cfg)
    except Exception:
        pass
    dock = Dock(cfg)
    dock.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
