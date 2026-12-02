# -*- mode: python ; coding: utf-8 -*-

import os
import sys

block_cipher = None

# Đường dẫn thư mục gốc dự án
project_dir = os.path.abspath(SPECPATH)

# Dữ liệu tĩnh đi kèm (Tài nguyên và bản mẫu dữ liệu ban đầu)
datas = [
    (os.path.join(project_dir, 'resources'), 'resources'),
]

# Nếu có tệp database mẫu và tài liệu, đính kèm vào bundle để tự sinh khi cài đặt trên máy mới
if os.path.exists(os.path.join(project_dir, 'data', 'english_teaching.db')):
    datas.append((os.path.join(project_dir, 'data', 'english_teaching.db'), 'data'))

if os.path.exists(os.path.join(project_dir, 'data', 'materials')):
    datas.append((os.path.join(project_dir, 'data', 'materials'), os.path.join('data', 'materials')))

if os.path.exists(os.path.join(project_dir, 'data', 'lesson_attachments')):
    datas.append((os.path.join(project_dir, 'data', 'lesson_attachments'), os.path.join('data', 'lesson_attachments')))

hidden_imports = [
    'openpyxl',
    'docx',
    'pyttsx3',
    'pyttsx3.drivers',
    'pyttsx3.drivers.sapi5',
    'sqlite3',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtPrintSupport',
    'PySide6.QtMultimedia',
    'PySide6.QtMultimediaWidgets',
]

a = Analysis(
    [os.path.join(project_dir, 'main.py')],
    pathex=[project_dir],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest', 'test'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='EnglishTeachingCenter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_dir, 'resources', 'app_icon.ico') if os.path.exists(os.path.join(project_dir, 'resources', 'app_icon.ico')) else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='EnglishTeachingCenter',
)
