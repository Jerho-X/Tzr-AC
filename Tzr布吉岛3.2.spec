# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 打包脚本（单文件、无控制台）
#   在源码目录下执行： pyinstaller "Tzr布吉岛3.2.spec"
# 产物： dist/Tzr布吉岛3.2.exe

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('诗句清单.txt', '.'),
        ('起床战争阴阳金句100条_长句版_无序号.txt', '.'),
        ('齐静春.txt', '.'),
        ('大爱仙尊.txt', '.'),
        ('icon.ico', '.'),
    ],
    hiddenimports=['cv2', 'mss'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'tensorflow', 'scipy', 'matplotlib', 'pandas', 'IPython'],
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
    name='Tzr布吉岛3.2',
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
    icon=['icon.ico'],
)