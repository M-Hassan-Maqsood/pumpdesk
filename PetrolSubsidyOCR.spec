# -*- mode: python ; coding: utf-8 -*-
import os

# Bundle system Tesseract so recipients do not need apt install
_TESS_BIN = "/usr/bin/tesseract"
_TESSDATA = "/usr/share/tesseract-ocr/5/tessdata"
_LIB_DIR = "/lib/x86_64-linux-gnu"

_tess_binaries = [
    (_TESS_BIN, "tesseract"),
]
for _name in (
    "libtesseract.so.5",
    "liblept.so.5",
    "libgomp.so.1",
    "libgif.so.7",
    "libwebp.so.7",
    "libwebpmux.so.3",
    "libopenjp2.so.7",
    "libLerc.so.4",
    "libjbig.so.0",
    "libdeflate.so.0",
):
    _src = os.path.join(_LIB_DIR, _name)
    if os.path.exists(_src):
        _tess_binaries.append((_src, "tesseract/lib"))

_tess_datas = []
_eng = os.path.join(_TESSDATA, "eng.traineddata")
if os.path.exists(_eng):
    _tess_datas.append((_eng, "tesseract/tessdata"))
# Optional but useful for orientation / configs
for _extra in ("osd.traineddata",):
    _p = os.path.join(_TESSDATA, _extra)
    if os.path.exists(_p):
        _tess_datas.append((_p, "tesseract/tessdata"))
_configs = os.path.join(_TESSDATA, "configs")
if os.path.isdir(_configs):
    _tess_datas.append((_configs, "tesseract/tessdata/configs"))


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=_tess_binaries,
    datas=[
        ('/home/dev/Music/ocr/.venv/lib/python3.12/site-packages/customtkinter', 'customtkinter'),
        ('/home/dev/Music/ocr/assets/app_icon.png', 'assets'),
        ('/home/dev/Music/ocr/assets/app_icon.ico', 'assets'),
        ('/home/dev/Music/ocr/assets/HOW_TO_USE.txt', '.'),
    ] + _tess_datas,
    hiddenimports=[
        'PIL._tkinter_finder',
        'PIL.ImageTk',
        'PIL.Image',
        'PIL.ImageDraw',
        'pytesseract',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PetrolSubsidyOCR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='/home/dev/Music/ocr/assets/app_icon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='PetrolSubsidyOCR',
)
