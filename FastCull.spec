# -*- mode: python ; coding: utf-8 -*-
# FastCull PyInstaller Spec - 单文件打包配置

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# 项目根目录（使用绝对路径避免 SPECPATH 解析问题）
PROJECT_ROOT = '/home/sd1dft026/work/FastCull'

# 前端 dist 目录路径
frontend_dist = os.path.join(PROJECT_ROOT, 'frontend', 'dist')

# 收集所有需要的数据文件
datas = [
    (frontend_dist, os.path.join('frontend', 'dist')),
]

# 收集 pillow-heif 的数据文件
datas += collect_data_files('pillow_heif')

# 收集 rawpy 的数据文件
datas += collect_data_files('rawpy')

# 隐藏导入 - uvicorn/fastapi/starlette 的异步模块
hiddenimports = [
    'uvicorn',
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
    'uvicorn.lifespan.off',
    'starlette',
    'starlette.middleware',
    'starlette.middleware.cors',
    'starlette.staticfiles',
    'starlette.responses',
    'starlette.routing',
    'fastapi',
    'fastapi.middleware',
    'fastapi.middleware.cors',
    'fastapi.responses',
    'fastapi.staticfiles',
    'anyio',
    'anyio._backends',
    'anyio._backends._asyncio',
    'h11',
    'httptools',
    'websockets',
    'uvloop',
    'pillow_heif',
    'rawpy',
    'numpy',
    'PIL',
    'PIL._imaging',
    'PIL._imagingtk',
    'PIL._tkinter_finder',
    'PIL.Image',
    'PIL.ImageDraw',
    'PIL.ImageFilter',
    'multiprocessing',
    'multiprocessing.pool',
    'email_validator',
    'pydantic',
    'pydantic_core',
    'annotated_types',
]

# 收集 uvicorn 子模块
hiddenimports += collect_submodules('uvicorn')
hiddenimports += collect_submodules('starlette')
hiddenimports += collect_submodules('fastapi')

a = Analysis(
    [os.path.join('backend', 'main.py')],
    pathex=[os.path.join(PROJECT_ROOT, 'backend')],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'scipy',
        'pandas',
        'IPython',
        'notebook',
        'pytest',
        'setuptools',
        'pip',
        'wheel',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='FastCull',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
