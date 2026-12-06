# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Reelio — onedir, windowed.

Build:  pyinstaller Reelio.spec --clean --noconfirm
Output: dist/Reelio/Reelio.exe  (ship the whole dist/Reelio/ folder)

tools/bin (ffmpeg, ffprobe, deno) is bundled into _internal/tools/bin,
which is exactly where ui/main_window.py's PATH bootstrap looks for it
in a frozen onedir build.

The Neon Cyber SVG icon set is bundled into _internal/ui/assets, which is
where ui/icons.py resolves Path(__file__).parent / "assets" / "icons".
Without it the frozen app silently falls back to empty (blank) icons.
"""
from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("tools/bin", "tools/bin"),
        ("ui/assets", "ui/assets"),
    ],
    # yt-dlp discovers extractor modules dynamically at runtime, so the
    # static analysis cannot see them — collect them explicitly.
    hiddenimports=collect_submodules("yt_dlp.extractor"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tests"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="Reelio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    # Embeds the brand icon in Reelio.exe itself, which is what Explorer,
    # the taskbar and the installer shortcuts read.
    icon="ui/assets/reelio.ico",
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Reelio",
)
