# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['launcher\\start_server.py'],
    pathex=[],
    binaries=[],
    datas=[('manage.py', '.'), ('ota_power_gym', 'ota_power_gym'), ('gym', 'gym'), ('templates', 'templates'), ('static', 'static'), ('database', 'database'), ('backups', 'backups')],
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
    name='OTA_Power_Gym',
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
