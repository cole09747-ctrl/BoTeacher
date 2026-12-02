"""English Teaching Center - Phần mềm quản lý trung tâm dạy tiếng Anh."""

import sys
import os

# Thêm thư mục gốc dự án vào đường dẫn tìm kiếm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QFont, QIcon


def main():
    """Khởi chạy ứng dụng."""
    app = QApplication(sys.argv)
    app.setApplicationName("English Teaching Center")
    app.setOrganizationName("EnglishTeachingCenter")

    # Font mặc định tối ưu theo từng hệ điều hành hỗ trợ tốt tiếng Việt & Retina
    if sys.platform == "darwin":
        font = QFont(".AppleSystemUIFont", 11)
        if not font.exactMatch():
            font = QFont("Arial", 11)
    else:
        font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Đặt icon ứng dụng nếu có
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "app_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    try:
        # Khởi tạo dữ liệu người dùng tại AppData (nếu chạy bản đóng gói)
        from app.config import init_runtime_data
        init_runtime_data()

        # Khởi tạo cơ sở dữ liệu
        from app.database.models import create_tables
        create_tables()

        # Áp dụng giao diện
        from app.ui.styles import MAIN_STYLE
        app.setStyleSheet(MAIN_STYLE)

        # Tạo và hiển thị cửa sổ chính
        from app.ui.main_window import MainWindow
        window = MainWindow()
        window.showMaximized()

        sys.exit(app.exec())

    except Exception as e:
        QMessageBox.critical(
            None,
            "Lỗi khởi động",
            f"Không thể khởi động ứng dụng:\n\n{str(e)}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
