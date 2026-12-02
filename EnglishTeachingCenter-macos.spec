# -*- mode: python ; coding: utf-8 -*-
"""Cấu hình đóng gói PyInstaller cho English Teaching Center trên macOS (Apple Silicon ARM64).

Xuất gói: EnglishTeachingCenter.app
Kiến trúc mục tiêu: Apple Silicon ARM64 (M1/M2/M3/M4)
"""

import os
import sys

block_cipher = None

# Đường dẫn thư mục gốc dự án
project_dir = os.path.abspath(SPECPATH)

# Dữ liệu tĩnh đi kèm (Tài nguyên và bản mẫu dữ liệu ban đầu)
datas = [
    (os.path.join(project_dir, 'resources'), 'resources'),
]

# Đính kèm bản mẫu database và tài liệu starter để tự khởi tạo tại ~/Library/Application Support/EnglishTeachingCenter
if os.path.exists(os.path.join(project_dir, 'data', 'english_teaching.db')):
    datas.append((os.path.join(project_dir, 'data', 'english_teaching.db'), 'data'))

if os.path.exists(os.path.join(project_dir, 'data', 'materials')):
    datas.append((os.path.join(project_dir, 'data', 'materials'), os.path.join('data', 'materials')))

if os.path.exists(os.path.join(project_dir, 'data', 'lesson_attachments')):
    datas.append((os.path.join(project_dir, 'data', 'lesson_attachments'), os.path.join('data', 'lesson_attachments')))

hidden_imports = [
    'openpyxl',
    'docx',
    'lxml',
    'lxml.etree',
    'sqlite3',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtPrintSupport',
    'PySide6.QtMultimedia',
    'PySide6.QtMultimediaWidgets',
    'PySide6.QtSvg',
    'PySide6.QtNetwork',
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

# Ưu tiên icon .icns trên macOS, fallback sang .png nếu chưa tạo
icon_file = None
icns_path = os.path.join(project_dir, 'resources', 'app_icon.icns')
png_path = os.path.join(project_dir, 'resources', 'app_icon.png')
if os.path.exists(icns_path):
    icon_file = icns_path
elif os.path.exists(png_path):
    icon_file = png_path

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
    target_arch='arm64',
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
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

app = BUNDLE(
    coll,
    name='EnglishTeachingCenter.app',
    icon=icon_file,
    bundle_identifier='com.englishteachingcenter.app',
    info_plist={
        'CFBundleName': 'EnglishTeachingCenter',
        'CFBundleDisplayName': 'English Teaching Center',
        'CFBundleIdentifier': 'com.englishteachingcenter.app',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'CFBundlePackageType': 'APPL',
        'CFBundleExecutable': 'EnglishTeachingCenter',
        'LSMinimumSystemVersion': '13.0',
        'NSHighResolutionCapable': True,
        'NSRequiresAquaSystemAppearance': False,
        'NSHumanReadableCopyright': 'Copyright © 2026 English Teaching Center. All rights reserved.',
        'NSSpeechSynthesisUsageDescription': 'Ứng dụng sử dụng giọng đọc tiếng Anh offline để phát âm từ vựng.',
    },
)
