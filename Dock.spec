# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Dock (onefile, windowed). Build with build.ps1.
import os

ROOT = os.path.abspath(SPECPATH)

a = Analysis(
    [os.path.join(ROOT, 'src', 'dock.py')],
    pathex=[os.path.join(ROOT, 'src')],
    binaries=[],
    datas=[
        (os.path.join(ROOT, 'assets', 'dock.ico'), 'assets'),
        (os.path.join(ROOT, 'assets', 'dock.png'), 'assets'),
        (os.path.join(ROOT, 'assets', 'icons'), os.path.join('assets', 'icons')),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Dock never talks to the network; keep Qt's network/QML stacks out of the exe.
    excludes=['tkinter', 'PyQt6.QtNetwork', 'PyQt6.QtQml', 'PyQt6.QtQuick', 'PyQt6.QtWebEngineCore',
              'PyQt6.QtMultimedia', 'PyQt6.QtSql', 'PyQt6.QtTest'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Dock',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[os.path.join(ROOT, 'assets', 'dock.ico')],
)
