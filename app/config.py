"""Cấu hình ứng dụng English Teaching Center."""

import os
import sys
import shutil

# --- Thông tin ứng dụng ---
APP_NAME = "English Teaching Center"
APP_VERSION = "1.0.0"
APP_YEAR = 2026

# --- Thư mục Bundle/Source (Tài nguyên tĩnh, giao diện, template đi kèm ứng dụng) ---
if getattr(sys, "frozen", False):
    # Đang chạy từ file EXE đóng gói (PyInstaller)
    BUNDLE_DIR = sys._MEIPASS
else:
    # Đang chạy từ mã nguồn Python
    BUNDLE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BASE_DIR = BUNDLE_DIR
RESOURCES_DIR = os.path.join(BUNDLE_DIR, "resources")
DOCS_DIR = os.path.join(BUNDLE_DIR, "docs")

# --- Thư mục Dữ liệu Người dùng (TÁCH BIỆT HOÀN TOÀN KHỎI MÃ NGUỒN VÀ NƠI CÀI ĐẶT) ---
# Theo chuẩn macOS: ~/Library/Application Support/EnglishTeachingCenter
# Theo chuẩn Windows: C:\Users\<Username>\AppData\Roaming\EnglishTeachingCenter
def _determine_data_dir() -> str:
    """Xác định thư mục dữ liệu người dùng trên macOS và Windows.

    - macOS: ~/Library/Application Support/EnglishTeachingCenter
    - Windows: %APPDATA%\\EnglishTeachingCenter
    - Chế độ phát triển (nếu không frozen và không đặt ETC_APPDATA): thư mục data/ trong dự án
    """
    use_user_dir = getattr(sys, "frozen", False) or os.environ.get("ETC_APPDATA") == "1"

    if use_user_dir:
        if sys.platform == "darwin":
            # Chuẩn macOS: Lưu tại thư mục Application Support của người dùng
            target_dir = os.path.expanduser("~/Library/Application Support/EnglishTeachingCenter")
        elif sys.platform == "win32":
            # Chuẩn Windows: Lưu tại AppData\\Roaming của người dùng
            appdata = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
            if appdata:
                target_dir = os.path.join(appdata, "EnglishTeachingCenter")
            else:
                target_dir = os.path.expanduser("~/AppData/Roaming/EnglishTeachingCenter")
        else:
            # Linux hoặc hệ điều hành POSIX khác
            target_dir = os.path.expanduser("~/.local/share/EnglishTeachingCenter")
    else:
        # Chế độ phát triển mặc định lưu trong thư mục data/ của dự án
        target_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

    return os.path.abspath(target_dir)

DATA_DIR = _determine_data_dir()
DB_PATH = os.path.join(DATA_DIR, "english_teaching.db")
EXPORTS_DIR = os.path.join(DATA_DIR, "exports")
BACKUPS_DIR = os.path.join(DATA_DIR, "backups")

# Khởi tạo các thư mục lưu trữ nếu chưa có
for _d in [
    DATA_DIR,
    os.path.join(DATA_DIR, "materials"),
    os.path.join(DATA_DIR, "materials", "audio"),
    os.path.join(DATA_DIR, "materials", "docs"),
    os.path.join(DATA_DIR, "materials", "images"),
    os.path.join(DATA_DIR, "lesson_attachments"),
    BACKUPS_DIR,
    EXPORTS_DIR,
]:
    os.makedirs(_d, exist_ok=True)


def init_runtime_data():
    """Khởi tạo và sao chép dữ liệu mẫu ban đầu nếu lần đầu chạy trên máy người dùng."""
    # Nếu tệp DB chưa có trong AppData, kiểm tra và sao chép từ bản mẫu đi kèm
    bundled_db = os.path.join(BUNDLE_DIR, "data", "english_teaching.db")
    if not os.path.exists(DB_PATH) and os.path.exists(bundled_db):
        try:
            shutil.copy2(bundled_db, DB_PATH)
        except Exception:
            pass

    # Tương tự cho starter materials nếu có
    bundled_materials = os.path.join(BUNDLE_DIR, "data", "materials")
    target_materials = os.path.join(DATA_DIR, "materials")
    if os.path.exists(bundled_materials):
        for root, _, files in os.walk(bundled_materials):
            for f in files:
                src_p = os.path.join(root, f)
                rel_p = os.path.relpath(src_p, bundled_materials)
                dst_p = os.path.join(target_materials, rel_p)
                if not os.path.exists(dst_p):
                    os.makedirs(os.path.dirname(dst_p), exist_ok=True)
                    try:
                        shutil.copy2(src_p, dst_p)
                    except Exception:
                        pass

    bundled_attachments = os.path.join(BUNDLE_DIR, "data", "lesson_attachments")
    target_attachments = os.path.join(DATA_DIR, "lesson_attachments")
    if os.path.exists(bundled_attachments):
        for root, _, files in os.walk(bundled_attachments):
            for f in files:
                src_p = os.path.join(root, f)
                rel_p = os.path.relpath(src_p, bundled_attachments)
                dst_p = os.path.join(target_attachments, rel_p)
                if not os.path.exists(dst_p):
                    os.makedirs(os.path.dirname(dst_p), exist_ok=True)
                    try:
                        shutil.copy2(src_p, dst_p)
                    except Exception:
                        pass

# --- Giao diện ---
MIN_WINDOW_WIDTH = 1024
MIN_WINDOW_HEIGHT = 680
SIDEBAR_WIDTH = 220
