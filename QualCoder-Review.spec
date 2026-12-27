# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, copy_metadata, collect_submodules
import sys
from runpy import run_path

release = run_path('src/qualcoder/review_version.py')
version = release['VERSION']
numeric = release['release_number'](release['TAG']) + (0,)
win_version = None
if sys.platform == 'win32':
    from PyInstaller.utils.win32.versioninfo import (
        VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct,
        VarFileInfo, VarStruct)
    win_version = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numeric, prodvers=numeric, fileType=1),
        kids=[
            StringFileInfo([StringTable('040904B0', [
                StringStruct('FileDescription', release['TITLE']),
                StringStruct('FileVersion', version),
                StringStruct('ProductName', 'QualCoder Review'),
                StringStruct('ProductVersion', version),
                StringStruct('OriginalFilename', 'QualCoder-Review.exe'),
            ])]),
            VarFileInfo([VarStruct('Translation', [1033, 1200])]),
        ])
sys.setrecursionlimit(sys.getrecursionlimit() * 5)

block_cipher = None

datas = collect_data_files('langchain')
datas += collect_data_files('langchain_community')
datas += collect_data_files('langchain_core')
datas += collect_data_files('langchain_openai')
datas += collect_data_files('langchain_text_splitters')
datas += [('src/qualcoder/ai_prompts', 'qualcoder/ai_prompts')]
datas += collect_data_files('transformers', include_py_files=True)
datas += collect_data_files('plotly')
# datas += collect_data_files('sentence_transformers')
datas += copy_metadata('tqdm')
datas += copy_metadata('regex')
datas += copy_metadata('requests')
datas += copy_metadata('packaging')
datas += copy_metadata('filelock')
datas += copy_metadata('numpy')
datas += copy_metadata('huggingface-hub')
# datas += copy_metadata('safetensors')
datas += copy_metadata('pyyaml')
datas += copy_metadata('torch')
datas += copy_metadata('tokenizers')
datas += [('src/qualcoder/i18n', 'qualcoder/i18n')]
datas += [('LICENSE.txt', '.')]

hiddenimports = collect_submodules('transformers')
hiddenimports += collect_submodules('pydantic')
hiddenimports += collect_submodules('mcp.server')
hiddenimports += collect_submodules('mcp.client')
hiddenimports += collect_submodules('mcp.types')
hiddenimports += collect_submodules('uvicorn')
hiddenimports += ['scipy._external.array_api_compat.numpy.fft']

hiddenimports += ['qualcoder.review_organiser', 'qualcoder.research']
a = Analysis(
    ['src/qualcoder/__main__.py'],
    pathex=['src'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

#splash = Splash('qualcoder.png',
#                binaries=a.binaries,
#                datas=a.datas,
#                text_pos=(10, 50),
#                text_size=12,
#                text_color='black')

exe = EXE(
    pyz,
#    splash,
    a.scripts,
    [],
    exclude_binaries=True,
    name='QualCoder-Review',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    hide_console='hide-early' if sys.platform == 'win32' else None,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=win_version,
    icon='qualcoder.png'
)

coll = COLLECT(
    exe,
#    splash.binaries,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='QualCoder-Review',
)

if sys.platform == "darwin":
    app = BUNDLE(coll,
             name='QualCoder-Review.app',
             icon='src/qualcoder/GUI/qualcoder.icns',
             version=version,
             info_plist={'CFBundleShortVersionString': version, 'CFBundleVersion': version},
             bundle_identifier='io.github.pancrasding.qualcoderreview')
