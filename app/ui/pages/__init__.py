"""Các trang chức năng của ứng dụng.

Trang nào chưa được triển khai sẽ kế thừa PlaceholderPage,
hiển thị thông báo "Chức năng đang phát triển".
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class PlaceholderPage(QWidget):
    """Trang chưa triển khai - hiển thị thông báo 'Đang phát triển'.

    Cách sử dụng:
        class MyPage(PlaceholderPage):
            PAGE_TITLE = "Tên trang"
            PAGE_SUBTITLE = "Mô tả ngắn"
            FEATURES = "Tính năng A • Tính năng B • Tính năng C"

    Khi triển khai thật, thay PlaceholderPage bằng QWidget và
    viết giao diện riêng cho trang đó.
    """

    PAGE_TITLE = "Chưa đặt tên"
    PAGE_SUBTITLE = ""
    FEATURES = ""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(10)

        layout.addStretch(1)

        # Biểu tượng cảnh báo
        icon_label = QLabel("🚧")
        icon_label.setStyleSheet("font-size: 48px;")
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        # Tiêu đề
        title = QLabel("Chức năng đang phát triển")
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #616161;"
        )
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Mô tả
        desc = QLabel(
            f"Trang «{self.PAGE_TITLE}» sẽ được triển khai\n"
            f"trong giai đoạn tiếp theo."
        )
        desc.setStyleSheet("font-size: 13px; color: #9e9e9e;")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Tính năng dự kiến
        if self.FEATURES:
            features = QLabel(f"Dự kiến: {self.FEATURES}")
            features.setStyleSheet(
                "font-size: 12px; color: #bdbdbd; margin-top: 10px;"
            )
            features.setAlignment(Qt.AlignCenter)
            features.setWordWrap(True)
            layout.addWidget(features)

        layout.addStretch(1)
