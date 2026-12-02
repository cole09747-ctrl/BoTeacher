"""Cửa sổ chính của ứng dụng."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QLabel
)
from app.config import APP_NAME, APP_VERSION, MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
from app.ui.sidebar import Sidebar
from app.ui.dashboard import DashboardPage
from app.ui.pages.students import StudentsPage
from app.ui.pages.classes import ClassesPage
from app.ui.pages.lessons import LessonsPage
from app.ui.pages.materials import MaterialsPage
from app.ui.pages.exercises import ExercisesPage
from app.ui.pages.question_bank import QuestionBankPage
from app.ui.pages.exams import ExamsPage
from app.ui.pages.presentation import PresentationPage
from app.ui.pages.reports import ReportsPage
from app.ui.pages.settings import SettingsPage


class MainWindow(QMainWindow):
    """Cửa sổ chính của English Teaching Center."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self._pages = {}
        self._setup_ui()
        # Mặc định hiển thị trang Tổng quan
        self._sidebar.set_active("dashboard")

    def _setup_ui(self):
        """Thiết lập toàn bộ giao diện cửa sổ chính."""
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Sidebar (bên trái) ──
        self._sidebar = Sidebar()
        self._sidebar.menu_clicked.connect(self._on_menu_clicked)
        main_layout.addWidget(self._sidebar)

        # ── Vùng nội dung (bên phải) ──
        right_panel = QWidget()
        right_panel.setObjectName("content_area")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Header (tiêu đề trang)
        header = QWidget()
        header.setObjectName("page_header")
        header.setFixedHeight(70)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(25, 12, 25, 12)
        header_layout.setSpacing(2)

        self._page_title = QLabel("Tổng quan")
        self._page_title.setObjectName("page_title")

        self._page_subtitle = QLabel("Bảng điều khiển chính của trung tâm")
        self._page_subtitle.setObjectName("page_subtitle")

        header_layout.addWidget(self._page_title)
        header_layout.addWidget(self._page_subtitle)
        right_layout.addWidget(header)

        # Stacked widget chứa các trang
        self._stack = QStackedWidget()
        right_layout.addWidget(self._stack)

        # Footer
        footer = QLabel(
            f"  {APP_NAME} v{APP_VERSION}  •  © 2026  •  "
            f"Phần mềm quản lý trung tâm dạy tiếng Anh"
        )
        footer.setObjectName("statusbar")
        footer.setFixedHeight(28)
        right_layout.addWidget(footer)

        main_layout.addWidget(right_panel)

        # Tạo các trang
        self._create_pages()

    def _create_pages(self):
        """Tạo tất cả các trang và thêm vào stack."""
        page_list = [
            ("dashboard",     DashboardPage()),
            ("students",      StudentsPage()),
            ("classes",       ClassesPage()),
            ("lessons",       LessonsPage()),
            ("materials",     MaterialsPage()),
            ("exercises",     ExercisesPage()),
            ("question_bank", QuestionBankPage()),
            ("exams",         ExamsPage()),
            ("presentation",  PresentationPage()),
            ("reports",       ReportsPage()),
            ("settings",      SettingsPage()),
        ]

        for key, page in page_list:
            self._stack.addWidget(page)
            self._pages[key] = page

    def _on_menu_clicked(self, key):
        """Chuyển trang khi người dùng chọn mục trong menu."""
        if key in self._pages:
            page = self._pages[key]
            self._stack.setCurrentWidget(page)
            self._page_title.setText(page.PAGE_TITLE)
            self._page_subtitle.setText(page.PAGE_SUBTITLE)
            if hasattr(page, "load_data"):
                page.load_data()
            elif hasattr(page, "refresh"):
                page.refresh()
