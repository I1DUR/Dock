"""Small Win32 helpers for Dock, built on ctypes.

Only documented, public Windows APIs are used (user32, shell32, ole32, gdi32,
dwmapi, kernel32, version). Nothing is injected into other processes, nothing
needs admin rights, and nothing touches the network.
"""
import ctypes
import os
import struct
import uuid
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32")
ole32 = ctypes.WinDLL("ole32")
gdi32 = ctypes.WinDLL("gdi32")
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
version = ctypes.WinDLL("version")
shlwapi = ctypes.WinDLL("shlwapi")

HRESULT = ctypes.c_long
LRESULT = ctypes.c_ssize_t


class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def of(cls, text):
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wt.DWORD)]


class BITMAP(ctypes.Structure):
    _fields_ = [("bmType", ctypes.c_long), ("bmWidth", ctypes.c_long), ("bmHeight", ctypes.c_long),
                ("bmWidthBytes", ctypes.c_long), ("bmPlanes", wt.WORD), ("bmBitsPixel", wt.WORD),
                ("bmBits", ctypes.c_void_p)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


IID_IShellItem = GUID.of("43826d1e-e718-42ee-bc55-a1e261c37bfe")
IID_IShellItemImageFactory = GUID.of("bcc18b79-ba16-442f-80c4-8a59c30c463b")
CLSID_ShellLink = GUID.of("00021401-0000-0000-C000-000000000046")
IID_IShellLinkW = GUID.of("000214F9-0000-0000-C000-000000000046")
IID_IPersistFile = GUID.of("0000010b-0000-0000-C000-000000000046")

# --- prototypes -------------------------------------------------------------
shell32.SHCreateItemFromParsingName.argtypes = [wt.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
shell32.SHCreateItemFromParsingName.restype = HRESULT
ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wt.DWORD]
ole32.CoInitializeEx.restype = HRESULT
ole32.CoCreateInstance.argtypes = [ctypes.POINTER(GUID), ctypes.c_void_p, wt.DWORD, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
ole32.CoCreateInstance.restype = HRESULT
ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
gdi32.GetObjectW.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p]
gdi32.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.POINTER(BITMAPINFOHEADER), wt.UINT]
gdi32.DeleteObject.argtypes = [wt.HANDLE]
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]

WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsIconic.argtypes = [wt.HWND]
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.GetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetForegroundWindow.restype = wt.HWND
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.MonitorFromWindow.restype = wt.HMONITOR
user32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFO)]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
dwmapi.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
dwmapi.DwmGetWindowAttribute.restype = HRESULT
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
kernel32.CreateMutexW.restype = wt.HANDLE
version.GetFileVersionInfoSizeW.argtypes = [wt.LPCWSTR, ctypes.POINTER(wt.DWORD)]
version.GetFileVersionInfoW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.c_void_p]
version.VerQueryValueW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wt.UINT)]
user32.EnumChildWindows.argtypes = [wt.HWND, WNDENUMPROC, wt.LPARAM]
kernel32.GetApplicationUserModelId.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_uint32), wt.LPWSTR]
kernel32.GetApplicationUserModelId.restype = ctypes.c_long
shell32.ILCombine.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
shell32.ILCombine.restype = ctypes.c_void_p
shell32.ILFree.argtypes = [ctypes.c_void_p]
shell32.SHGetNameFromIDList.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
shell32.SHGetNameFromIDList.restype = HRESULT
shlwapi.AssocQueryStringW.argtypes = [ctypes.c_uint, ctypes.c_uint, wt.LPCWSTR, wt.LPCWSTR, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
shlwapi.AssocQueryStringW.restype = HRESULT


def _method(obj, index, restype, *argtypes):
    """Fetch a COM vtable method as a callable (first argument is 'this')."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[index])


def _release(obj):
    if obj and obj.value:
        _method(obj, 2, ctypes.c_ulong)(obj)


def com_init():
    ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED


def single_instance(name):
    """Return a mutex handle, or None if another Dock is already running."""
    h = kernel32.CreateMutexW(None, False, name)
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        return None
    return h


# --- shell items & icons ----------------------------------------------------
def _shell_item(path, iid):
    obj = ctypes.c_void_p()
    hr = shell32.SHCreateItemFromParsingName(path, None, ctypes.byref(iid), ctypes.byref(obj))
    return obj if hr == 0 and obj.value else None


def shell_item_exists(path):
    obj = _shell_item(path, IID_IShellItem)
    if obj is None:
        return False
    _release(obj)
    return True


def shell_display_name(path):
    obj = _shell_item(path, IID_IShellItem)
    if obj is None:
        return None
    try:
        out = ctypes.c_void_p()
        hr = _method(obj, 5, HRESULT, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(obj, 0, ctypes.byref(out))
        if hr != 0 or not out.value:
            return None
        text = ctypes.wstring_at(out.value)
        ole32.CoTaskMemFree(out)
        return text
    finally:
        _release(obj)


def _hbitmap_bits(hbm):
    bm = BITMAP()
    if not gdi32.GetObjectW(hbm, ctypes.sizeof(bm), ctypes.byref(bm)):
        return None
    w, h = bm.bmWidth, abs(bm.bmHeight)
    if w <= 0 or h <= 0:
        return None
    bih = BITMAPINFOHEADER()
    bih.biSize = ctypes.sizeof(bih)
    bih.biWidth, bih.biHeight, bih.biPlanes, bih.biBitCount = w, -h, 1, 32
    buf = ctypes.create_string_buffer(w * h * 4)
    hdc = user32.GetDC(None)
    try:
        lines = gdi32.GetDIBits(hdc, hbm, 0, h, buf, ctypes.byref(bih), 0)
    finally:
        user32.ReleaseDC(None, hdc)
    if lines != h:
        return None
    return w, h, buf.raw


def shell_image(path, size=256, icon_only=True):
    """High-res shell icon via IShellItemImageFactory.

    Returns (width, height, BGRA premultiplied top-down bytes) or None.
    """
    obj = _shell_item(path, IID_IShellItemImageFactory)
    if obj is None:
        return None
    try:
        hbm = wt.HBITMAP()
        flags = 0x1 | (0x4 if icon_only else 0)  # SIIGBF_BIGGERSIZEOK | SIIGBF_ICONONLY
        get_image = _method(obj, 3, HRESULT, SIZE, ctypes.c_int, ctypes.POINTER(wt.HBITMAP))
        hr = get_image(obj, SIZE(size, size), flags, ctypes.byref(hbm))
        if hr != 0 or not hbm:
            return None
        try:
            return _hbitmap_bits(hbm)
        finally:
            gdi32.DeleteObject(hbm)
    finally:
        _release(obj)


# --- shortcuts (.lnk) ---------------------------------------------------------
def _new_link():
    link = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(CLSID_ShellLink), None, 1, ctypes.byref(IID_IShellLinkW), ctypes.byref(link))
    if hr != 0:
        raise OSError("CoCreateInstance(ShellLink) failed: 0x%08X" % (hr & 0xFFFFFFFF))
    pf = ctypes.c_void_p()
    hr = _method(link, 0, HRESULT, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(
        link, ctypes.byref(IID_IPersistFile), ctypes.byref(pf))
    if hr != 0:
        _release(link)
        raise OSError("QueryInterface(IPersistFile) failed")
    return link, pf


def resolve_shortcut(lnk_path):
    """Return (target, arguments, working_dir) of a .lnk, or None."""
    try:
        link, pf = _new_link()
    except OSError:
        return None
    try:
        if _method(pf, 5, HRESULT, wt.LPCWSTR, wt.DWORD)(pf, lnk_path, 0) != 0:
            return None
        out = []
        for index in (3, 10, 8):  # GetPath, GetArguments, GetWorkingDirectory
            buf = ctypes.create_unicode_buffer(2048)
            if index == 3:
                _method(link, 3, HRESULT, wt.LPWSTR, ctypes.c_int, ctypes.c_void_p, wt.DWORD)(link, buf, 2048, None, 0)
            else:
                _method(link, index, HRESULT, wt.LPWSTR, ctypes.c_int)(link, buf, 2048)
            out.append(buf.value)
        return tuple(out)
    finally:
        _release(pf)
        _release(link)


def create_shortcut(lnk_path, target, arguments="", working_dir="", icon="", description=""):
    link, pf = _new_link()
    try:
        _method(link, 20, HRESULT, wt.LPCWSTR)(link, target)                      # SetPath
        if arguments:
            _method(link, 11, HRESULT, wt.LPCWSTR)(link, arguments)               # SetArguments
        if working_dir:
            _method(link, 9, HRESULT, wt.LPCWSTR)(link, working_dir)              # SetWorkingDirectory
        if icon:
            _method(link, 17, HRESULT, wt.LPCWSTR, ctypes.c_int)(link, icon, 0)   # SetIconLocation
        if description:
            _method(link, 7, HRESULT, wt.LPCWSTR)(link, description)              # SetDescription
        hr = _method(pf, 6, HRESULT, wt.LPCWSTR, wt.BOOL)(pf, lnk_path, True)     # IPersistFile::Save
        if hr != 0:
            raise OSError("Saving shortcut failed: 0x%08X" % (hr & 0xFFFFFFFF))
    finally:
        _release(pf)
        _release(link)


# --- version info -------------------------------------------------------------
def file_description(path):
    try:
        size = version.GetFileVersionInfoSizeW(path, None)
        if not size:
            return None
        buf = ctypes.create_string_buffer(size)
        if not version.GetFileVersionInfoW(path, 0, size, buf):
            return None
        ptr, length = ctypes.c_void_p(), wt.UINT()
        langs = []
        if version.VerQueryValueW(buf, "\\VarFileInfo\\Translation", ctypes.byref(ptr), ctypes.byref(length)) and length.value >= 4:
            arr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_ushort))
            langs = [(arr[i * 2], arr[i * 2 + 1]) for i in range(length.value // 4)]
        langs += [(0x0409, 0x04B0), (0x0409, 0x04E4), (0x0000, 0x04B0)]
        for lang, cp in langs:
            sub = "\\StringFileInfo\\%04x%04x\\FileDescription" % (lang, cp)
            if version.VerQueryValueW(buf, sub, ctypes.byref(ptr), ctypes.byref(length)) and length.value > 1:
                text = ctypes.wstring_at(ptr.value, length.value).rstrip("\0").strip()
                if text:
                    return text
    except Exception:
        pass
    return None


# --- windows & processes ------------------------------------------------------
GW_OWNER = 4
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x80
WS_EX_APPWINDOW = 0x40000
WS_EX_NOACTIVATE = 0x08000000
DWMWA_CLOAKED = 14

_pid_cache = {}


def _class_name(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _window_text(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def process_path(pid):
    """Full exe path of a process (original case), '' if it can't be read."""
    entry = _pid_cache.get(pid)
    if entry is not None:
        return entry[0]
    path, aumid = "", None
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wt.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                path = buf.value
            n = ctypes.c_uint32(512)
            abuf = ctypes.create_unicode_buffer(512)
            if kernel32.GetApplicationUserModelId(h, ctypes.byref(n), abuf) == 0 and abuf.value:
                aumid = abuf.value   # packaged (Store/MSIX) app
        finally:
            kernel32.CloseHandle(h)
    _pid_cache[pid] = (path, aumid)
    return path


def process_aumid(pid):
    process_path(pid)
    return _pid_cache.get(pid, ("", None))[1]


def _frame_child_pid(hwnd, frame_pid):
    """For a UWP ApplicationFrameWindow, the pid of the real app hosted inside it."""
    found = []

    def cb(child, _lp):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(child, ctypes.byref(pid))
        if pid.value and pid.value != frame_pid:
            found.append(pid.value)
            return False
        return True

    user32.EnumChildWindows(hwnd, WNDENUMPROC(cb), 0)
    return found[0] if found else None


def _is_cloaked(hwnd):
    val = ctypes.c_int(0)
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(val), 4) == 0:
        return val.value != 0
    return False


def list_app_windows(exclude_pid=None):
    """Top-level 'taskbar-style' windows in Z order (topmost first).

    Each entry is a dict with hwnd, pid, exe (normcased), exe_raw, aumid, cls and title.
    """
    found = []

    def callback(hwnd, _lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            if user32.GetWindow(hwnd, GW_OWNER):
                return True
            if user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                return True
            title = _window_text(hwnd)
            if not title or _is_cloaked(hwnd):
                return True
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if exclude_pid and pid.value == exclude_pid:
                return True
            r = RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            found.append({"hwnd": hwnd, "pid": pid.value, "cls": _class_name(hwnd), "title": title,
                          "iconic": bool(user32.IsIconic(hwnd)), "w": r.right - r.left, "h": r.bottom - r.top,
                          "ex": user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & 0xFFFFFFFF})
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(callback), 0)
    alive = set()
    for w in found:
        pid = w["pid"]
        if w["cls"] == "ApplicationFrameWindow":
            child = _frame_child_pid(w["hwnd"], pid)
            if child:
                pid = w["pid"] = child   # best effort: the hosted UWP app's own process
        alive.add(pid)
        raw = process_path(pid)
        w["exe_raw"] = raw
        w["exe"] = os.path.normcase(raw) if raw else ""
        w["aumid"] = process_aumid(pid)
    for pid in list(_pid_cache):
        if pid not in alive:
            del _pid_cache[pid]
    return found


def focus_window(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)


def foreground_window():
    return user32.GetForegroundWindow()


def set_topmost(hwnd):
    # HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
    user32.SetWindowPos(hwnd, wt.HWND(-1), 0, 0, 0, 0, 0x0002 | 0x0001 | 0x0010 | 0x0200)


_SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", ""}


def fullscreen_app_on_monitor_of(own_hwnd, own_pid):
    """True if the foreground window of another app covers the whole monitor Dock is on."""
    fg = user32.GetForegroundWindow()
    if not fg or fg == own_hwnd:
        return False
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    if pid.value == own_pid or _class_name(fg) in _SHELL_CLASSES:
        return False
    mon = user32.MonitorFromWindow(fg, 2)
    if not mon or mon != user32.MonitorFromWindow(own_hwnd, 2):
        return False
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(mi)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return False
    r = RECT()
    if not user32.GetWindowRect(fg, ctypes.byref(r)):
        return False
    m = mi.rcMonitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom


# --- drag & drop helpers ---------------------------------------------------------
SIGDN_DESKTOPABSOLUTEPARSING = 0x80028000
APPS_FOLDER = "::{4234D49B-0245-4DF3-B780-3893943456E1}\\"


def parse_shell_idlist(data):
    """Decode a 'Shell IDList Array' (CIDA) drag payload into parsing names/paths.

    Start-menu app entries become 'shell:AppsFolder\\<AppUserModelID>'.
    """
    data = bytes(data)
    if len(data) < 12:
        return []
    cidl = struct.unpack_from("<I", data, 0)[0]
    if cidl == 0 or 4 + 4 * (cidl + 1) > len(data):
        return []
    offsets = struct.unpack_from("<%dI" % (cidl + 1), data, 4)
    buf = ctypes.create_string_buffer(data, len(data))
    base = ctypes.addressof(buf)
    if offsets[0] >= len(data):
        return []
    out = []
    for off in offsets[1:]:
        if off >= len(data):
            continue
        full = shell32.ILCombine(base + offsets[0], base + off)
        if not full:
            continue
        try:
            name = ctypes.c_void_p()
            if shell32.SHGetNameFromIDList(full, SIGDN_DESKTOPABSOLUTEPARSING, ctypes.byref(name)) == 0 and name.value:
                text = ctypes.wstring_at(name.value)
                ole32.CoTaskMemFree(name)
                if text.upper().startswith(APPS_FOLDER):
                    text = "shell:AppsFolder\\" + text[len(APPS_FOLDER):]
                out.append(text)
        finally:
            shell32.ILFree(full)
    return out


def default_browser_exe():
    """Path of the program registered for https links (used only for its icon)."""
    size = wt.DWORD(1024)
    buf = ctypes.create_unicode_buffer(1024)
    # ASSOCF_NONE, ASSOCSTR_EXECUTABLE
    if shlwapi.AssocQueryStringW(0, 2, "https", "open", buf, ctypes.byref(size)) == 0 and buf.value:
        return buf.value
    return None


# --- closing / ending apps ----------------------------------------------------------
class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE
kernel32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.ProcessIdToSessionId.argtypes = [wt.DWORD, ctypes.POINTER(wt.DWORD)]
kernel32.TerminateProcess.argtypes = [wt.HANDLE, wt.UINT]
kernel32.GetCurrentProcess.restype = wt.HANDLE
advapi32.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
advapi32.GetTokenInformation.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
advapi32.EqualSid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]

# Never offered "End task" for these (shell, Dock itself, core Windows processes).
PROTECTED_EXES = {"explorer.exe", "dock.exe", "csrss.exe", "winlogon.exe", "wininit.exe", "services.exe",
                  "lsass.exe", "smss.exe", "svchost.exe", "dwm.exe", "sihost.exe", "ctfmon.exe", "fontdrvhost.exe",
                  "taskhostw.exe", "runtimebroker.exe", "applicationframehost.exe", "shellexperiencehost.exe",
                  "startmenuexperiencehost.exe", "searchhost.exe", "textinputhost.exe", "conhost.exe",
                  "securityhealthsystray.exe", "lockapp.exe", "logonui.exe", "userinit.exe", "system"}


def close_windows(hwnds):
    """Politely ask windows to close (WM_CLOSE), like clicking their X button."""
    for h in hwnds:
        user32.PostMessageW(h, 0x0010, 0, 0)


def _token_user(hproc):
    tok = wt.HANDLE()
    if not advapi32.OpenProcessToken(hproc, 0x0008, ctypes.byref(tok)):  # TOKEN_QUERY
        return None
    try:
        need = wt.DWORD()
        advapi32.GetTokenInformation(tok, 1, None, 0, ctypes.byref(need))  # TokenUser
        if not need.value:
            return None
        buf = ctypes.create_string_buffer(need.value)
        if not advapi32.GetTokenInformation(tok, 1, buf, need, ctypes.byref(need)):
            return None
        return buf
    finally:
        kernel32.CloseHandle(tok)


def _sid_ptr(token_user_buf):
    return ctypes.c_void_p.from_buffer(token_user_buf).value  # TOKEN_USER.User.Sid


_own_user = None


def _is_own_process(pid):
    """True if pid runs as the current user in the current session (never other users / SYSTEM)."""
    global _own_user
    own_session, session = wt.DWORD(), wt.DWORD()
    if not kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(own_session)):
        return False
    if not kernel32.ProcessIdToSessionId(pid, ctypes.byref(session)) or session.value != own_session.value:
        return False
    if _own_user is None:
        _own_user = _token_user(kernel32.GetCurrentProcess())
        if _own_user is None:
            return False
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    try:
        tu = _token_user(h)
        return bool(tu) and bool(advapi32.EqualSid(_sid_ptr(tu), _sid_ptr(_own_user)))
    finally:
        kernel32.CloseHandle(h)


def can_end_task(exe):
    if not exe:
        return False
    base = os.path.basename(exe).lower()
    if base in PROTECTED_EXES:
        return False
    own = process_path(os.getpid())
    return not (own and os.path.normcase(own) == os.path.normcase(exe))


def processes_for_exe(exe):
    """PIDs of the current user's processes (this session) whose image is exe."""
    want = os.path.normcase(exe)
    pids = []
    snap = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == wt.HANDLE(-1).value:
        return pids
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(pe)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            pid = pe.th32ProcessID
            if pid and pid != os.getpid() and pe.szExeFile.lower() == os.path.basename(want):
                path = process_path(pid)
                if path and os.path.normcase(path) == want and _is_own_process(pid):
                    pids.append(pid)
            ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        kernel32.CloseHandle(snap)
    return pids


def end_task(exe):
    """Force-quit (TerminateProcess) every process of exe owned by the current user. Returns count."""
    if not can_end_task(exe):
        return 0
    n = 0
    for pid in processes_for_exe(exe):
        h = kernel32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
        if h:
            try:
                if kernel32.TerminateProcess(h, 1):
                    n += 1
            finally:
                kernel32.CloseHandle(h)
        _pid_cache.pop(pid, None)
    return n


# --- DWM live thumbnails (window previews) ------------------------------------------
class DWM_THUMBNAIL_PROPERTIES(ctypes.Structure):
    _fields_ = [("dwFlags", wt.DWORD), ("rcDestination", RECT), ("rcSource", RECT),
                ("opacity", ctypes.c_ubyte), ("fVisible", wt.BOOL), ("fSourceClientAreaOnly", wt.BOOL)]


dwmapi.DwmRegisterThumbnail.argtypes = [wt.HWND, wt.HWND, ctypes.POINTER(ctypes.c_void_p)]
dwmapi.DwmRegisterThumbnail.restype = HRESULT
dwmapi.DwmUnregisterThumbnail.argtypes = [ctypes.c_void_p]
dwmapi.DwmUnregisterThumbnail.restype = HRESULT
dwmapi.DwmUpdateThumbnailProperties.argtypes = [ctypes.c_void_p, ctypes.POINTER(DWM_THUMBNAIL_PROPERTIES)]
dwmapi.DwmUpdateThumbnailProperties.restype = HRESULT
dwmapi.DwmQueryThumbnailSourceSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(SIZE)]
dwmapi.DwmQueryThumbnailSourceSize.restype = HRESULT


def thumb_register(dest_hwnd, src_hwnd):
    """Register a DWM live thumbnail of src drawn inside dest. Returns a handle or None."""
    h = ctypes.c_void_p()
    if dwmapi.DwmRegisterThumbnail(dest_hwnd, src_hwnd, ctypes.byref(h)) != 0 or not h.value:
        return None
    return h.value


def thumb_size(handle):
    sz = SIZE()
    if dwmapi.DwmQueryThumbnailSourceSize(handle, ctypes.byref(sz)) != 0:
        return 0, 0
    return sz.cx, sz.cy


def thumb_update(handle, left, top, right, bottom, visible=True):
    props = DWM_THUMBNAIL_PROPERTIES()
    props.dwFlags = 0x1 | 0x4 | 0x8       # RECTDESTINATION | OPACITY | VISIBLE
    props.rcDestination = RECT(int(left), int(top), int(right), int(bottom))
    props.opacity = 255
    props.fVisible = bool(visible)
    props.fSourceClientAreaOnly = False
    return dwmapi.DwmUpdateThumbnailProperties(handle, ctypes.byref(props)) == 0


def thumb_unregister(handle):
    if handle:
        dwmapi.DwmUnregisterThumbnail(handle)


dwmapi.DwmSetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
dwmapi.DwmSetWindowAttribute.restype = HRESULT


def set_window_attr(hwnd, attr, value):
    v = ctypes.c_int(value)
    return dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4) == 0


def round_corners(hwnd):
    """Windows 11 rounded corners (DWMWA_WINDOW_CORNER_PREFERENCE = ROUND)."""
    return set_window_attr(hwnd, 33, 2)
