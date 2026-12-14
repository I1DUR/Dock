"""Dock configuration: %APPDATA%\Dock\config.json"""
import json
import os

APPDATA = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
CONFIG_DIR = os.path.join(APPDATA, "Dock")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
STARTUP_DIR = os.path.join(APPDATA, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
STARTUP_LNK = os.path.join(STARTUP_DIR, "Dock.lnk")

EDGES = ("bottom", "top", "left", "right")
ICON_SIZES = (32, 40, 48, 56, 64, 72, 80, 96, 112, 128)
MAGNIFIED_SIZES = (64, 72, 80, 96, 112, 128, 144, 160)

DEFAULTS = {
    "version": 1,
    "icon_size": 56,
    "magnified_size": 96,
    "screen": None,      # QScreen.name(), e.g. "\\\\.\\DISPLAY1"; None = primary
    "edge": "bottom",
    "items": None,       # None = seed with defaults on first run
    "icon_style": "detailed",   # themed icon set: "detailed" or "simple"
    "divider_style": "standard",  # divider look: "standard" or "cosmic"
    "show_clock": True,         # clock at the far end of the dock
    "clock_style": "base",      # base, galaxy, neon or orbit
    "clock_24h": False,         # 24-hour time on the clock
    "window_previews": True,    # hover an icon to see live thumbnails of its windows
}

SETTINGS_APP = "shell:AppsFolder\\windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel"


def seed_items():
    windir = os.environ.get("WINDIR", r"C:\Windows")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")
    items = []
    explorer = os.path.join(windir, "explorer.exe")
    if os.path.exists(explorer):
        items.append({"path": explorer, "name": "File Explorer", "match": {"class": "CabinetWClass"}})
    for base in (pf, pf86, local):
        brave = os.path.join(base, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")
        if base and os.path.exists(brave):
            items.append({"path": brave, "name": "Brave"})
            break
    try:
        import dockwin
        if dockwin.shell_item_exists(SETTINGS_APP):
            items.append({"path": SETTINGS_APP, "name": "Settings", "launch": "ms-settings:",
                          "match": {"class": "ApplicationFrameWindow", "title": "Settings"}})
    except Exception:
        pass
    return items


def _clean(cfg):
    out = dict(DEFAULTS)
    out.update({k: v for k, v in cfg.items() if k in DEFAULTS})
    try:
        out["icon_size"] = max(24, min(160, int(out["icon_size"])))
    except (TypeError, ValueError):
        out["icon_size"] = DEFAULTS["icon_size"]
    try:
        out["magnified_size"] = max(24, min(256, int(out["magnified_size"])))
    except (TypeError, ValueError):
        out["magnified_size"] = DEFAULTS["magnified_size"]
    if out["icon_style"] not in ("detailed", "simple"):
        out["icon_style"] = "detailed"
    out["window_previews"] = bool(out["window_previews"])
    out["show_clock"] = bool(out["show_clock"])
    if out["divider_style"] not in ("standard", "cosmic"):
        out["divider_style"] = "standard"
    if out["clock_style"] not in ("base", "galaxy", "neon", "orbit"):
        out["clock_style"] = "base"
    out["clock_24h"] = bool(out["clock_24h"])
    if out["edge"] not in EDGES:
        out["edge"] = "bottom"
    if not isinstance(out["screen"], str):
        out["screen"] = None
    if out["items"] is not None:
        if isinstance(out["items"], list):
            out["items"] = [i for i in out["items"] if isinstance(i, dict) and isinstance(i.get("path"), str) and i["path"]]
        else:
            out["items"] = None
    return out


def load():
    data = {}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            data = {}
    except FileNotFoundError:
        pass
    except Exception:
        try:
            os.replace(CONFIG_PATH, CONFIG_PATH + ".bad")
        except OSError:
            pass
        data = {}
    cfg = _clean(data)
    if cfg["items"] is None:
        cfg["items"] = seed_items()
        save(cfg)
    return cfg


def save(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.replace(tmp, CONFIG_PATH)
