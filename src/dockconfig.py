r"""Dock configuration: %APPDATA%\Dock\config.json"""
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
    "icon_style": "simple",     # "simple" (Dock's themed icons) or "original" (Windows' own icons); an old "detailed" loads as "simple"
    "divider_style": "standard",  # divider look: "standard" or "cosmic"
    "show_clock": True,         # clock at the far end of the dock
    "clock_style": "base",      # base, galaxy, neon or orbit
    "clock_24h": False,         # 24-hour time on the clock
    "window_previews": True,    # hover an icon to see live thumbnails of its windows
    "icon_filter": "none",      # none, tinted, dark, mono or glow
    "neon_color": "#00ebff",    # colour of the Neon clock
    "tint_color": "#6ee6ff",    # colour used by the Tinted filter
    "filter_brightness": 100,   # percent, 50-150 (any filter)
    "filter_saturation": 100,   # percent, 0-200 (any filter)
    "filter_strength": 100,     # percent, 0-100 (Tinted and Dark)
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


def _is_pin(i):
    return isinstance(i, dict) and i.get("kind") != "group" and isinstance(i.get("path"), str) and bool(i["path"])


def _clean_item(i):
    """A pinned app as-is, or a group {"kind": "group", "name": str, "items": [apps]}.

    Groups are the only new shape; configs without them load exactly as before. A group with a
    single valid app becomes that app, and an empty one is dropped.
    """
    if isinstance(i, dict) and i.get("kind") == "group":
        members = [m for m in i.get("items") or [] if _is_pin(m)] if isinstance(i.get("items"), list) else []
        if not members:
            return None
        if len(members) == 1:
            return members[0]
        name = i.get("name") if isinstance(i.get("name"), str) and i["name"].strip() else "Group"
        return {"kind": "group", "name": name, "items": members}
    return i if _is_pin(i) else None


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
    if out["icon_style"] not in ("simple", "original"):
        out["icon_style"] = "simple"      # also maps the removed "detailed" style
    if out["icon_filter"] not in ("none", "tinted", "dark", "mono", "glow"):
        out["icon_filter"] = "none"
    if not (isinstance(out["neon_color"], str) and len(out["neon_color"]) == 7 and out["neon_color"][0] == "#"
            and all(c in "0123456789abcdefABCDEF" for c in out["neon_color"][1:])):
        out["neon_color"] = DEFAULTS["neon_color"]
    if not (isinstance(out["tint_color"], str) and len(out["tint_color"]) == 7 and out["tint_color"][0] == "#"
            and all(c in "0123456789abcdefABCDEF" for c in out["tint_color"][1:])):
        out["tint_color"] = DEFAULTS["tint_color"]
    for key, lo, hi in (("filter_brightness", 50, 150), ("filter_saturation", 0, 200), ("filter_strength", 0, 100)):
        try:
            out[key] = max(lo, min(hi, int(out[key])))
        except (TypeError, ValueError):
            out[key] = DEFAULTS[key]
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
            out["items"] = [c for c in (_clean_item(i) for i in out["items"]) if c is not None]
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
