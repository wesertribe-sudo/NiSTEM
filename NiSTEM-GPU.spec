# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('C:/Users/theKi/AppData/Local/Programs/Python/Python313/Lib/tkinter', 'tkinter'), ('C:/Users/theKi/AppData/Local/Programs/Python/Python313/tcl/tcl8.6', 'tcl8.6'), ('C:/Users/theKi/AppData/Local/Programs/Python/Python313/tcl/tk8.6', 'tk8.6'), ('E:/stemExtract/NiSTEM/nistem.ico', '.')]
binaries = [('C:/Users/theKi/AppData/Local/Programs/Python/Python313/DLLs/_tkinter.pyd', '.'), ('C:/Users/theKi/AppData/Local/Programs/Python/Python313/DLLs/tcl86t.dll', '.'), ('C:/Users/theKi/AppData/Local/Programs/Python/Python313/DLLs/tk86t.dll', '.')]
hiddenimports = []
tmp_ret = collect_all('audio_separator')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('imageio_ffmpeg')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['stem_extract.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['E:/stemExtract/NiSTEM/tk_runtime_hook.py'],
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
    name='NiSTEM-GPU',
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
    icon=['E:/stemExtract/NiSTEM/nistem.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='NiSTEM-GPU',
)
