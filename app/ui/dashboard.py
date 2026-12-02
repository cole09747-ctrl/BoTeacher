"""Trang Tổng quan (Dashboard)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QSizePolicy
)
from PySide6.QtCore import Qt


class DashboardCard(QFrame):
    """Ô thống kê trên Dashboard."""

    def __init__(self, title, value="0", icon="📊", color="#1a237e", parent=None):
        super().__init__(parent)
        self.setObjectName("dashboard_card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(130)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(5)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 28px;")

        self.value_label = QLabel(str(value))
        self.value_label.setStyleSheet(
            f"font-size: 32px; font-weight: bold; color: {color};"
        )

        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 13px; color: #757575;")

        layout.addWidget(icon_label)
        layout.addWidget(self.value_label)
        layout.addWidget(title_label)

    def set_value(self, val):
        self.value_label.setText(str(val))


class DashboardPage(QWidget):
    """Trang Tổng quan - hiển thị thống kê tổng hợp."""

    PAGE_TITLE = "Tổng quan"
    PAGE_SUBTITLE = "Bảng điều khiển chính của trung tâm"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(25, 25, 25, 25)

        # ── Hàng thẻ thống kê ──
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)

        stats = self._get_stats()

        cards_data = [
            ("students", "Học sinh",     stats["students"], "👨‍🎓", "#1565c0"),
            ("classes",  "Lớp học",      stats["classes"],  "🏫",  "#2e7d32"),
            ("lessons",  "Giáo án",      stats["lessons"],  "📋",  "#e65100"),
            ("exams",    "Bài kiểm tra", stats["exams"],    "📝",  "#6a1b9a"),
        ]

        for key, title, value, icon, color in cards_data:
            card = DashboardCard(title, value, icon, color)
            self._cards[key] = card
            cards_layout.addWidget(card)

        layout.addLayout(cards_layout)

        # ── Thông báo chào mừng ──
        welcome_frame = QFrame()
        welcome_frame.setObjectName("dashboard_card")
        welcome_layout = QVBoxLayout(welcome_frame)
        welcome_layout.setContentsMargins(20, 20, 20, 20)
        welcome_layout.setSpacing(8)

        welcome_title = QLabel("👋  Chào mừng đến với English Teaching Center!")
        welcome_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #1a237e;"
        )

        self._welcome_msg = QLabel("")
        self._welcome_msg.setStyleSheet("font-size: 13px; color: #757575;")
        self._welcome_msg.setWordWrap(True)

        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(self._welcome_msg)
        layout.addWidget(welcome_frame)

        self._update_welcome_text(stats)

        # ── Hướng dẫn nhanh ──
        tips_frame = QFrame()
        tips_frame.setObjectName("dashboard_card")
        tips_layout = QVBoxLayout(tips_frame)
        tips_layout.setContentsMargins(20, 20, 20, 20)
        tips_layout.setSpacing(8)

        tips_title = QLabel("📌  Hướng dẫn nhanh")
        tips_title.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #1a237e;"
        )

        tips = [
            "•  Sử dụng menu bên trái để chuyển giữa các chức năng",
            "•  Phân hệ Học sinh: Thêm, sửa, xóa, tìm kiếm, lọc khối lớp, xuất/nhập Excel",
            "•  Dữ liệu được lưu trữ trực tiếp và an toàn trong cơ sở dữ liệu SQLite",
        ]
        tips_label = QLabel("\n".join(tips))
        tips_label.setStyleSheet("font-size: 13px; color: #616161;")
        tips_label.setWordWrap(True)

        tips_layout.addWidget(tips_title)
        tips_layout.addWidget(tips_label)
        layout.addWidget(tips_frame)

        layout.addStretch()

    def _update_welcome_text(self, stats):
        if stats["students"] == 0 and stats["classes"] == 0:
            welcome_text = (
                "Hệ thống chưa có dữ liệu.\n"
                "Hãy bắt đầu bằng cách thêm học sinh và tạo lớp học "
                "trong các mục ở menu bên trái."
            )
        else:
            welcome_text = (
                f"Hệ thống đang hoạt động với {stats['students']} học sinh "
                f"và {stats['classes']} lớp học."
            )
        self._welcome_msg.setText(welcome_text)

    def refresh(self):
        """Làm mới dữ liệu thống kê khi quay lại dashboard."""
        stats = self._get_stats()
        for key, val in stats.items():
            if key in self._cards:
                self._cards[key].set_value(val)
        self._update_welcome_text(stats)

    def _get_stats(self):
        """Lấy số liệu thống kê từ database."""
        stats = {"students": 0, "classes": 0, "lessons": 0, "exams": 0}
        try:
            from app.database.connection import get_db
            db = get_db()
            for key in stats:
                cursor = db.execute(f"SELECT COUNT(*) FROM {key}")
                stats[key] = cursor.fetchone()[0]
        except Exception:
            pass  # Database chưa sẵn sàng → giữ giá trị 0
        return stats
