"""Thanh menu bên trái (Sidebar)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFrame
)
from PySide6.QtCore import Qt, Signal


class SidebarButton(QPushButton):
    """Nút menu trong sidebar."""

    def __init__(self, text, icon="", parent=None):
        display = f"  {icon}   {text}" if icon else f"    {text}"
        super().__init__(display, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(42)
        self.setProperty("active", "false")

    def set_active(self, active):
        """Đánh dấu nút đang được chọn."""
        self.setProperty("active", "true" if active else "false")
        # Cập nhật giao diện ngay lập tức
        self.style().unpolish(self)
        self.style().polish(self)


class Sidebar(QWidget):
    """Thanh menu bên trái của ứng dụng.

    Phát tín hiệu menu_clicked(key) khi người dùng chọn một mục.
    """

    menu_clicked = Signal(str)

    MENU_ITEMS = [
        ("dashboard",     "Tổng quan",          "📊"),
        ("students",      "Học sinh",           "👨‍🎓"),
        ("classes",       "Lớp học",            "🏫"),
        ("lessons",       "Giáo án",            "📋"),
        ("materials",     "Kho học liệu",       "📚"),
        ("exercises",     "Bài tập",            "✏️"),
        ("question_bank", "Ngân hàng câu hỏi",  "❓"),
        ("exams",         "Kiểm tra",           "📝"),
        ("presentation",  "Trình chiếu",         "🖥️"),
        ("reports",       "Báo cáo",            "📈"),
        ("settings",      "Cài đặt",            "⚙️"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(220)
        self._buttons = {}
        self._current = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Tiêu đề ứng dụng ──
        title = QLabel("  ENGLISH TEACHING")
        title.setObjectName("sidebar_title")
        layout.addWidget(title)

        subtitle = QLabel("  CENTER")
        subtitle.setObjectName("sidebar_subtitle")
        layout.addWidget(subtitle)

        # Đường kẻ phân cách
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #2A4068; max-height: 1px;")
        layout.addWidget(line)

        layout.addSpacing(5)

        # ── Các nút menu ──
        for key, text, icon in self.MENU_ITEMS:
            btn = SidebarButton(text, icon)
            btn.clicked.connect(lambda checked, k=key: self._on_click(k))
            self._buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # Phiên bản
        version = QLabel("  v1.0.0")
        version.setStyleSheet(
            "color: rgba(197,209,224,0.4); font-size: 10px; padding: 10px;"
        )
        layout.addWidget(version)

    def _on_click(self, key):
        """Xử lý khi người dùng nhấn một nút menu."""
        if self._current == key:
            return
        # Bỏ chọn nút cũ
        if self._current and self._current in self._buttons:
            self._buttons[self._current].set_active(False)
        # Chọn nút mới
        self._current = key
        self._buttons[key].set_active(True)
        self.menu_clicked.emit(key)

    def set_active(self, key):
        """Chọn một mục menu (gọi từ bên ngoài)."""
        if key in self._buttons:
            self._on_click(key)
