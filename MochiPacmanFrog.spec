# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['frog_screen_pet.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('spritesheet.webp', '.'),
        ('assets/pets/cat/spritesheet.webp', 'assets/pets/cat'),
    ],
    hiddenimports=[],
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
    a.binaries,
    a.datas,
    [],
    name='MochiPacmanFrog',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
