# WardSpire: the PyInstaller build of the desktop app.
#
# Run from the repository root, after installing ./python[build]:
#
#     pyinstaller packaging/wardspire.spec
#
# It makes dist/WardSpire/ (Windows, a folder with WardSpire.exe) or dist/WardSpire.app (macOS).
# The game's art, sounds, and fonts are data files, so they are collected here: PyInstaller only
# follows Python imports. The release workflow then runs the build with --self-test, which plays
# through the real screens and fails if any file is missing.

import os
import sys

from PyInstaller.utils.hooks import collect_data_files

from wardspire import __version__

MAC = sys.platform == "darwin"
# Paths in a spec file are read from the folder it runs in, so these start from the spec's own
ICONS = os.path.join(SPECPATH, "icons")

a = Analysis(
    [os.path.join(SPECPATH, "launch.py")],
    datas=collect_data_files("wardspire"),
    # Never used by WardSpire, and large. The web module runs only in the browser
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "numpy", "wardspire.web"],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WardSpire",
    console=False,
    icon=os.path.join(ICONS, "wardspire.icns" if MAC else "wardspire.ico"),
)

coll = COLLECT(exe, a.binaries, a.datas, name="WardSpire")

if MAC:
    app = BUNDLE(
        coll,
        name="WardSpire.app",
        icon=os.path.join(ICONS, "wardspire.icns"),
        bundle_identifier="com.nm-dev.wardspire",
        version=__version__,
        info_plist={
            "CFBundleDisplayName": "WardSpire",
            "CFBundleShortVersionString": __version__,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
            "LSApplicationCategoryType": "public.app-category.action-games",
        },
    )
