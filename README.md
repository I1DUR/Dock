<p align="center"><img src="docs/banner.svg" alt="Dock banner"></p>

# Dock

A macOS-style floating dock for Windows 11, made because the Windows 11 taskbar
can't show bigger icons. Dock is a second, separate "taskbar" that you control. It
doesn't touch the real taskbar.

Python + PyQt6 (Fusion style), packaged as a single windowed exe with PyInstaller.

## Screenshots

<table>
  <tr>
    <td><img src="docs/screenshots/dock-detailed.svg" alt="Dock with Detailed icons"></td>
  </tr>
  <tr><td><em>Detailed icon style.</em></td></tr>
  <tr>
    <td><img src="docs/screenshots/dock-simple-standard.svg" alt="Dock with Simple icons and Standard dividers"></td>
  </tr>
  <tr><td><em>Simple icon style with Standard dividers, the running-app section and the clock.</em></td></tr>
  <tr>
    <td><img src="docs/screenshots/dock-cosmic.svg" alt="Dock with Cosmic dividers"></td>
  </tr>
  <tr><td><em>Cosmic dividers, with their sparkle.</em></td></tr>
  <tr>
    <td><img src="docs/screenshots/menu-divider-style.svg" alt="Divider style submenu"></td>
  </tr>
  <tr><td><em>The right-click menu with the Divider style submenu open (Standard or Cosmic).</em></td></tr>
  <tr>
    <td><img src="docs/screenshots/clock-styles.svg" alt="Clock styles"></td>
  </tr>
  <tr><td><em>Clock styles: Base, Galaxy, Neon and Orbit.</em></td></tr>
</table>

## Features

- **No background.** A transparent, frameless, always-on-top window. You only see
  the icons, each with a soft shadow. Outside the icon strip, clicks go straight
  through to whatever is underneath (the window's input region is clipped to the
  icons while idle).
- **Pinned apps | divider | running apps.** Like macOS, apps you've pinned come
  first. After a thin divider come apps that are open but not pinned: any app
  with a normal visible window (tool windows, hidden/cloaked windows, the
  taskbar/desktop and Dock itself are skipped). Apps are matched by exe path, and
  pinned shortcuts are resolved to their targets, so a pinned app never shows up
  twice. Store/UWP apps are resolved to their real process where possible. The
  running section updates every 2 s, icons fade and grow in and out, and the
  divider hides when nothing extra is running.
- **Drag the divider to resize.** The divider is always there (like the macOS
  Trash divider), even when nothing extra is running. Hover it and the cursor
  becomes a resize arrow. Drag it away from the screen edge for bigger icons or
  toward the edge for smaller ones (32–96 px). The magnified size keeps its
  proportion (at least +16 px), and the dock stays anchored to its edge. The new
  size is saved when you let go.
- **Themed icons and your own.** File Explorer gets a black-hole folder, and
  Remote Desktop (msrdc.exe, which hosts Windows App sessions) and Remote Desktop
  Connection (mstsc.exe) get a space monitor with a satellite. Notepad gets a
  space notebook, Brave a cosmic lion shield, and Windows Settings a cosmic gear.
  All are
  transparent PNGs bundled in the exe and applied by exe name, including in the
  running section. Right-click → *Icon style* switches all of them between *Detailed* (default)
  and *Simple*; the choice is saved as "icon_style" and applies right away.
  Right-click a pinned icon → *Change icon…* (png/ico/jpg/bmp),
  *Reset icon*, or *Use Windows icon*. Custom icons are copied to
  %APPDATA%\Dock\icons and stored as "icon" in the item's config entry (set it
  to "system" for the Windows icon).
- **Real windows only.** Background helpers never show up: no hidden or cloaked
  windows, tool windows, no-activate popups or tiny helper windows, no
  Chromium/Electron message or popup windows (only class Chrome_WidgetWin_1
  counts), and no msedgewebview2, Widgets or shell hosts. Minimized windows still
  count, since they're real apps.
- **Mac-style magnification.** Hovering grows the icon under the cursor (56 px →
  96 px by default) and its neighbors on a smooth cosine falloff, across the
  whole row. Labels appear as dark rounded tooltips.
- **Click to focus or launch.** If the app is already running, Dock restores and
  focuses its window. Clicking again cycles through that app's windows. If it isn't
  running, Dock launches it and the icon bounces.
- **Running dots** under every open app.
- **Close / End task.** Right-click any running app (a pinned app with a dot, or
  one in the running section):
  - *Close* politely asks its windows to close (same as clicking their X).
  - *End task…* force-quits that app's processes. Dock only touches processes
    with that exe path that belong to you in your current session, and asks
    first: "End task for X? Unsaved work will be lost." (Cancel is the default.)
  - Neither item shows when the app isn't running. *End task* is never offered
    for Dock itself, Explorer or core Windows processes. For a pinned File
    Explorer, *Close* closes its folder windows.
- **Crisp icons.** Icons come from the shell at 256 px (IShellItemImageFactory),
  shortcuts are resolved to their targets, and a mipmap set keeps them sharp at
  every size.
- **Any edge, any monitor.** Right-click → *Position → Monitor N → Bottom/Top/Left/Right*,
  or **Shift+drag** (or Alt+drag) the dock to the edge you want. Left and right
  edges use a vertical layout, and the divider turns horizontal.
- **Adjustable sizes.** Right-click → *Icon size* and *Magnified size* (or *Off*).
- **Stays out of the way.** Dock has no taskbar button and doesn't appear in
  Alt+Tab (tool window). Clicking it doesn't take focus from your app, and it hides
  while another app is fullscreen on the same monitor.
- **Start with Windows** toggle (adds or removes a shortcut in your Startup
  folder), plus *Quit Dock*.
- **Light on resources.** While idle, the only timer is the 2 s window poll.
  Animations run only while you hover, drag, or something animates in or out.

## Window previews

Rest the cursor on an icon (about 0.4 s) and, if the app has open windows, a
taskbar-style popup appears next to the dock on the side facing the screen
(below a top dock, above a bottom dock, beside a side dock):

- One card per window: app icon + title on top, a **live thumbnail** below.
- Hover a card to highlight it; the **X** (or a middle-click) asks that window to
  close politely (same as the right-click **Close**, never a force-kill).
- Click a card to restore (if minimized) and focus that window.
- Moving from the icon into the popup keeps it open; it closes about 0.3 s after
  you leave both. It updates live as windows open and close.
- Many windows wrap into rows (up to 6 per row, 4 rows, then "+N more windows").
- Turn it off or on with right-click, **Window previews** (saved in the config).

The thumbnails are drawn by Windows itself (the documented DWM thumbnail API), so
Dock never captures or reads your screen. Minimized windows have no live image to
show, so their card shows the app's icon instead. Nothing runs while the popup is
hidden.

## Clock

The dock ends with a clock, after the running (unpinned) apps and a second
divider, so the layout is: pinned apps, divider, running apps, divider, clock.
The clock is always at the far right end (the bottom end on a vertical dock).

- Hover the clock to see the full date ("Sunday, December 13, 2026"). Clicking it does nothing.
- Right-click the clock for the normal dock menu.
- Right-click, **Show clock** turns it (and its divider) off or on.
- Right-click, **Clock style**:
  - **Base** (default): digital time as 08:12 PM with a small date line.
  - **Galaxy**: a tiny analog galaxy; the hour is a small planet on an inner orbit
    and the minute is a comet on the outer ring.
  - **Neon**: a glowing seven-segment readout.
  - **Orbit rings**: two progress arcs (minutes and hours) with the time in the middle.
- Right-click, **24-hour time** switches every digital style to 20:12 (no AM/PM).
- The clock updates once a minute and uses no CPU in between. It catches up after
  sleep or a clock change.
- The clock and its divider can't be moved or removed, and dropping apps ignores them.

## Clock styles

<p align="center"><img src="docs/clock-styles.svg" alt="Dock clock styles" width="900"></p>

| Style | Description |
|---|---|
| <img src="docs/clock-styles/base.svg" alt="Base" width="150"> | **Base** (default): digital time as 10:08 PM with a small date line. |
| <img src="docs/clock-styles/base-24h.svg" alt="Base 24-hour" width="150"> | **Base, 24-hour**: the same, as 22:08 with no AM/PM. |
| <img src="docs/clock-styles/galaxy.svg" alt="Galaxy" width="110"> | **Galaxy**: a tiny analog galaxy; the hour is a small planet on an inner orbit and the minute is a comet on the outer ring. |
| <img src="docs/clock-styles/neon.svg" alt="Neon" width="160"> | **Neon**: a glowing seven-segment readout in electric cyan. |
| <img src="docs/clock-styles/orbit.svg" alt="Orbit rings" width="110"> | **Orbit rings**: two progress arcs (minutes and hours) with the time in the middle. |

These pictures are rendered offscreen by the real clock code (src/dockclock.py) at 10:08 PM,
Sun Dec 13. They are not screenshots. Each one is a PNG embedded in an SVG.

The right-click menu opens just past the dock (below a top dock), so it never covers the icons.

## Divider styles

Right-click the dock and open **Divider style** to choose how both dividers look:

- **Standard** (default): the plain thin divider.
- **Cosmic**: a glowing streak that fades from cyan in the middle to purple at the
  ends, with a small four-point star sparkle. It brightens a little when you hover it.

Both styles drag the same way to resize the icons.

<p align="center"><img src="docs/divider-styles.svg" alt="Standard and Cosmic divider styles" width="520"></p>

This picture is rendered offscreen by the dock's own drawing code, not a screenshot.

## Adding and removing apps

- **Drag it onto the dock.** Drag a .exe, .lnk shortcut, .url, folder, file or
  web link from Explorer, the desktop or the Start menu over the icons. The
  neighbors slide apart to show where it will go. Drop it and it's pinned there.
  Dock only ever accepts a drop as a *link/copy*, so the original file is never
  moved. Start-menu entries that only provide a shell item (Store apps) are pinned
  as shell:AppsFolder entries.
- **Keep a running app.** Drag an icon from the running section into the pinned
  section (a gap opens where it will land), or right-click it → *Keep in Dock*.
- **Menu.** Right-click → *Add app…* or *Add folder…*.
- **Reorder.** Drag pinned icons left or right.
- **Remove.** Drag a pinned icon well off the dock (about 80 px away from the
  edge). A *Remove* tag appears, and letting go removes it with a little poof.
  Letting go anywhere closer just puts it back. Or right-click → *Remove from Dock*.

Changes are saved to the config right away.

## Privacy & security

- Dock never uses the network. Qt's network modules are left out of the build.
- No admin rights, no code injection into Explorer or any other process, and no
  hooks. Dock only calls documented Win32/COM APIs through `ctypes` (see
  `src/dockwin.py`).
- Window previews use the documented DWM thumbnail API (DwmRegisterThumbnail): Windows draws the
  thumbnails itself, so Dock doesn't capture, store or read any window contents.
- It doesn't modify the Windows taskbar or any system settings.

## Config

Settings live in `%APPDATA%\Dock\config.json`: icon size, magnified size,
monitor, edge, icon style, divider style, window previews on/off, clock on/off, clock style, 24-hour time and pinned items. Delete the file to go back to the defaults (File
Explorer, Brave if installed, Settings). Items can have optional `launch` (URI or
path to open instead), `args`, and `match` (`class`/`title`/`exe`
rules for detecting the app's windows), for example:

```json
{"path": "C:\Windows\explorer.exe", "name": "File Explorer", "match": {"class": "CabinetWClass"}}
```

## Hiding the real taskbar (optional)

Dock never changes the taskbar. If you want only the dock on screen, turn on
Windows' own auto-hide: **Settings → Personalization → Taskbar → Taskbar
behaviors → Automatically hide the taskbar**. Dock follows the monitor's work
area, so it moves down to the screen edge when the taskbar is hidden.

## Building

Requirements: Python 3.11 with PyQt6 6.12 and PyInstaller 6.22, plus Pillow
(used only at build time to make the icon).

```powershell
# from the repo folder
.\build.ps1            # makes assets\dock.ico/.png and dist\Dock.exe
.\install.ps1 -Launch  # copies to %USERPROFILE%\Apps\Dock, creates Start menu + desktop shortcuts
```

`build.ps1` picks its Python interpreter in this order: `$env:DOCK_PYTHON` if set,
then `.venv` in the repo folder, then `..\.venv-build` next to it, then `python`
on PATH. To run from source: `python src\dock.py`.

### Binary assets

The GitHub connector that created this repo can only write text files, so binary
assets are stored as base64 text:

- `assets/dock-icon-source.jpg.b64`: the 1024×1024 app icon artwork
- `assets/dock.ico.b64`: the multi-size app icon (16–256 px, rounded transparent corners)
- `assets/icons/*.png.b64`: the themed dock icons (transparent 512 px PNGs, used as-is)

`build.ps1` runs `tools/make_icon.py` (decodes the artwork if the .jpg is missing, then
regenerates `dock.ico` and `dock.png`) and `tools/restore_icons.py` (decodes the themed PNGs
if they're missing).

## Layout

```
src/dock.py         app + dock window (layout, magnification, menus, drag & drop)
src/dockpreview.py  window-preview popup (cards + DWM live thumbnails)
src/dockclock.py    clock styles (Base, Galaxy, Neon, Orbit rings)
src/dockwin.py      ctypes helpers: shell icons, .lnk read/write, window/process list, DWM thumbnails
src/dockconfig.py   config load/save, defaults, startup shortcut path
tools/make_icon.py  builds assets/dock.ico + dock.png from the source artwork
tools/restore_icons.py  decodes assets/icons/*.png.b64 into the themed PNGs
Dock.spec           PyInstaller spec (onefile, windowed)
build.ps1 / install.ps1
```

## Known limitations

- Click-through works by clipping the window's input region to the icon strip.
  While you hover (or an icon bounces), the whole dock window takes input until
  the animation settles, so a thin area just above the icons can't be clicked
  through during that time.
- Running-app detection works from top-level windows, so apps that only live in
  the tray don't get a dot or a running-section icon. Minimized UWP apps whose
  hosted process can't be resolved are skipped.
- Window previews: minimized windows show the app icon instead of a live image, and a few
  apps (some games/protected content) can show a blank thumbnail. Hovering an app with no
  open windows just shows its name.
- Drops are accepted over the visible icon strip (plus a small margin). Drag onto
  the icons, not into empty space above them.
- Dock writes unexpected errors to %APPDATA%\Dock\error.log (local only) and keeps
  running.
- Windows grants focus changes only under certain conditions. Dock asks right after
  your click, which normally works.
