"""Giao diện Quản lý Trình chiếu & Giảng dạy (Presentation Page).

Cung cấp trung tâm điều khiển buổi học cho giáo viên:
- Lựa chọn nguồn trình chiếu: Giáo án, Thẻ từ vựng, Đề thi / Bài tập, Trò chơi tương tác
- Cấu hình màn hình phụ & máy chiếu (Dual monitor / Projector)
- Khởi chạy Cửa sổ Trình chiếu toàn màn hình chuyên biệt
- Cho phép quay lại cửa sổ chính quản lý mà không ngắt quãng màn hình chiếu
"""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QMessageBox, QFrame,
    QTabWidget, QGridLayout, QGroupBox, QSpinBox, QCheckBox,
    QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QCursor, QGuiApplication

from app.services.presentation_service import PresentationService
from app.services.lesson_service import LessonService
from app.services.material_service import VocabService
from app.services.exam_service import ExamService
from app.services.exercise_service import ExerciseService
from app.services.question_bank_service import QuestionBankService
from app.ui.presentation_window import PresentationWindow


class PresentationPage(QWidget):
    """Trang Quản lý & Khởi động Chế độ Trình chiếu Giảng dạy."""

    PAGE_TITLE = "Trình chiếu"
    PAGE_SUBTITLE = "Giảng dạy toàn màn hình • Hỗ trợ máy chiếu & màn hình phụ • Từ vựng • Câu hỏi • Trò chơi tương tác"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_presentation_window = None
        self._setup_ui()
        self.load_data()

    def load_data(self):
        self._load_lessons()
        self._load_vocab_topics()
        self._load_exams_and_exercises()
        self._detect_screens()

    def refresh(self):
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(14)

        # ── Header ──
        header_box = QHBoxLayout()
        header_left = QVBoxLayout()
        header_left.setSpacing(2)

        lbl_title = QLabel("CHẾ ĐỘ GIẢNG DẠY & TRÌNH CHIẾU")
        lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1a237e;")
        lbl_sub = QLabel(self.PAGE_SUBTITLE)
        lbl_sub.setStyleSheet("font-size: 12px; color: #666;")

        header_left.addWidget(lbl_title)
        header_left.addWidget(lbl_sub)
        header_box.addLayout(header_left)
        header_box.addStretch()

        self.lbl_screen_status = QLabel("Màn hình: 1 màn hình")
        self.lbl_screen_status.setStyleSheet("""
            background: white;
            border: 1px solid #c5cae9;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #1a237e;
            font-weight: bold;
        """)
        header_box.addWidget(self.lbl_screen_status)
        main_layout.addLayout(header_box)

        # ── Banner Trạng thái Buổi chiếu đang chạy (nếu có) ──
        self.banner_active = QFrame()
        self.banner_active.setStyleSheet("""
            QFrame {
                background-color: #ecfdf5;
                border: 1px solid #10b981;
                border-radius: 6px;
                padding: 10px;
            }
        """)
        banner_layout = QHBoxLayout(self.banner_active)
        banner_layout.setContentsMargins(10, 6, 10, 6)
        self.lbl_banner_text = QLabel("🟢 Buổi trình chiếu đang chạy độc lập trên màn hình chiếu. Bạn có thể tự do làm việc tại đây mà không ảnh hưởng học sinh.")
        self.lbl_banner_text.setStyleSheet("color: #065f46; font-weight: bold; font-size: 13px;")
        banner_layout.addWidget(self.lbl_banner_text)
        banner_layout.addStretch()

        btn_show_win = QPushButton("🔍 Mở cửa sổ chiếu")
        btn_show_win.setStyleSheet("background: #10b981; color: white; font-weight: bold; padding: 4px 12px; border-radius: 4px;")
        btn_show_win.clicked.connect(self._focus_presentation_window)
        banner_layout.addWidget(btn_show_win)

        btn_stop_win = QPushButton("⏹ Kết thúc chiếu")
        btn_stop_win.setStyleSheet("background: #ef4444; color: white; font-weight: bold; padding: 4px 12px; border-radius: 4px;")
        btn_stop_win.clicked.connect(self._stop_presentation_window)
        banner_layout.addWidget(btn_stop_win)

        self.banner_active.setVisible(False)
        main_layout.addWidget(self.banner_active)

        # ── Cấu hình Màn hình chiếu & Máy chiếu ──
        screen_card = QFrame()
        screen_card.setStyleSheet("QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 6px; padding: 10px; }")
        sc_layout = QHBoxLayout(screen_card)
        sc_layout.setContentsMargins(12, 8, 12, 8)
        sc_layout.setSpacing(12)

        sc_layout.addWidget(QLabel("<b>🖥️ Màn hình chiếu đích:</b>"))
        self.cbo_screens = QComboBox()
        self.cbo_screens.setMinimumWidth(260)
        sc_layout.addWidget(self.cbo_screens)

        self.chk_auto_fs = QCheckBox("Tự động mở toàn màn hình (Fullscreen)")
        self.chk_auto_fs.setChecked(True)
        sc_layout.addWidget(self.chk_auto_fs)

        sc_layout.addStretch()

        btn_detect = QPushButton("🔄 Dò máy chiếu")
        btn_detect.clicked.connect(self._detect_screens)
        sc_layout.addWidget(btn_detect)

        main_layout.addWidget(screen_card)

        # ── Tabs chọn Chế độ Trình chiếu ──
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 10px 20px;
                font-weight: bold;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                color: #1a237e;
                border-bottom: 2px solid #1a237e;
            }
        """)

        # ── Tab 1: Trình chiếu Giáo án ──
        tab_lesson = QWidget()
        l_layout = QVBoxLayout(tab_lesson)
        l_layout.setContentsMargins(15, 15, 15, 15)
        l_layout.setSpacing(12)

        l_top = QHBoxLayout()
        l_top.addWidget(QLabel("Lọc khối lớp:"))
        self.cbo_lesson_grade = QComboBox()
        self.cbo_lesson_grade.addItem("Tất cả các khối", "")
        for g in range(6, 13):
            self.cbo_lesson_grade.addItem(f"Khối {g}", g)
        self.cbo_lesson_grade.currentIndexChanged.connect(self._load_lessons)
        l_top.addWidget(self.cbo_lesson_grade)
        l_top.addStretch()
        l_layout.addLayout(l_top)

        self.list_lessons = QListWidget()
        self.list_lessons.setStyleSheet("QListWidget::item { padding: 10px; border-bottom: 1px solid #eee; font-size: 13px; }")
        l_layout.addWidget(self.list_lessons)

        btn_launch_lesson = QPushButton("🚀 BẮT ĐẦU TRÌNH CHIẾU GIÁO ÁN NÀY")
        btn_launch_lesson.setCursor(QCursor(Qt.PointingHandCursor))
        btn_launch_lesson.setStyleSheet("padding: 12px 24px; background: #1a237e; color: white; font-weight: bold; font-size: 14px; border-radius: 6px;")
        btn_launch_lesson.clicked.connect(self._launch_lesson_presentation)
        l_layout.addWidget(btn_launch_lesson)

        self.tabs.addTab(tab_lesson, "📚 1. Trình chiếu Giáo án")

        # ── Tab 2: Thẻ từ vựng & Phát âm ──
        tab_vocab = QWidget()
        v_layout = QVBoxLayout(tab_vocab)
        v_layout.setContentsMargins(15, 15, 15, 15)
        v_layout.setSpacing(12)

        v_top = QGridLayout()
        v_top.setSpacing(10)

        v_top.addWidget(QLabel("Khối lớp:"), 0, 0)
        self.cbo_vocab_grade = QComboBox()
        self.cbo_vocab_grade.addItem("Tất cả khối", None)
        for g in range(6, 13):
            self.cbo_vocab_grade.addItem(f"Lớp {g}", g)
        self.cbo_vocab_grade.currentIndexChanged.connect(self._load_vocab_topics)
        v_top.addWidget(self.cbo_vocab_grade, 0, 1)

        v_top.addWidget(QLabel("Chủ đề từ vựng:"), 0, 2)
        self.cbo_vocab_topic = QComboBox()
        v_top.addWidget(self.cbo_vocab_topic, 0, 3)

        v_top.addWidget(QLabel("Số lượng thẻ từ:"), 1, 0)
        self.spin_vocab_limit = QSpinBox()
        self.spin_vocab_limit.setRange(5, 100)
        self.spin_vocab_limit.setValue(25)
        self.spin_vocab_limit.setSuffix(" từ")
        v_top.addWidget(self.spin_vocab_limit, 1, 1)

        v_layout.addLayout(v_top)

        desc_v = QLabel("Trình chiếu các thẻ từ vựng với chữ cực lớn, phiên âm chuẩn IPA, phát âm offline bằng giọng bản ngữ, ẩn/hiện nghĩa và câu ví dụ minh họa sinh động.")
        desc_v.setWordWrap(True)
        desc_v.setStyleSheet("color: #64748b; font-size: 13px; line-height: 1.4; padding: 10px 0;")
        v_layout.addWidget(desc_v)

        v_layout.addStretch()

        btn_launch_vocab = QPushButton("🔤 BẮT ĐẦU TRÌNH CHIẾU THẺ TỪ VỰNG (FLASHCARDS)")
        btn_launch_vocab.setCursor(QCursor(Qt.PointingHandCursor))
        btn_launch_vocab.setStyleSheet("padding: 12px 24px; background: #0288d1; color: white; font-weight: bold; font-size: 14px; border-radius: 6px;")
        btn_launch_vocab.clicked.connect(self._launch_vocab_presentation)
        v_layout.addWidget(btn_launch_vocab)

        self.tabs.addTab(tab_vocab, "🔤 2. Thẻ Từ vựng & Phát âm")

        # ── Tab 3: Câu hỏi & Đề thi ──
        tab_q = QWidget()
        q_layout = QVBoxLayout(tab_q)
        q_layout.setContentsMargins(15, 15, 15, 15)
        q_layout.setSpacing(12)

        q_form = QHBoxLayout()
        q_form.addWidget(QLabel("Chọn nguồn câu hỏi:"))
        self.cbo_q_source = QComboBox()
        self.cbo_q_source.addItems(["Đề kiểm tra (Exams)", "Bài tập về nhà / Lớp học (Exercises)", "Ngân hàng câu hỏi (Tất cả)"])
        self.cbo_q_source.currentIndexChanged.connect(self._on_q_source_changed)
        q_form.addWidget(self.cbo_q_source)

        self.cbo_q_item = QComboBox()
        self.cbo_q_item.setMinimumWidth(320)
        q_form.addWidget(self.cbo_q_item)
        q_form.addStretch()
        q_layout.addLayout(q_form)

        desc_q = QLabel("Mỗi slide hiển thị một câu hỏi riêng biệt với chữ to rõ ràng, các phương án A, B, C, D. Giáo viên có thể bấm phím A hoặc nút để mở đáp án và giải thích chi tiết.")
        desc_q.setWordWrap(True)
        desc_q.setStyleSheet("color: #64748b; font-size: 13px; padding: 10px 0;")
        q_layout.addWidget(desc_q)
        q_layout.addStretch()

        btn_launch_q = QPushButton("📝 BẮT ĐẦU TRÌNH CHIẾU CÂU HỎI TRẮC NGHIỆM")
        btn_launch_q.setCursor(QCursor(Qt.PointingHandCursor))
        btn_launch_q.setStyleSheet("padding: 12px 24px; background: #2e7d32; color: white; font-weight: bold; font-size: 14px; border-radius: 6px;")
        btn_launch_q.clicked.connect(self._launch_question_presentation)
        q_layout.addWidget(btn_launch_q)

        self.tabs.addTab(tab_q, "📝 3. Câu hỏi & Đề kiểm tra")

        # ── Tab 4: Trò chơi lớp học ──
        tab_games = QWidget()
        g_layout = QVBoxLayout(tab_games)
        g_layout.setContentsMargins(15, 15, 15, 15)
        g_layout.setSpacing(14)

        g_grid = QGridLayout()
        g_grid.setSpacing(14)

        # Card Game 1: Vocab Battle
        card_g1 = QFrame()
        card_g1.setStyleSheet("background: #fdf4ff; border: 2px solid #e879f9; border-radius: 8px; padding: 14px;")
        cg1_layout = QVBoxLayout(card_g1)
        cg1_layout.setSpacing(8)

        lbl_g1_t = QLabel("🎮 ĐỐ VUI TỪ VỰNG (VOCAB BATTLE)")
        lbl_g1_t.setStyleSheet("font-size: 16px; font-weight: bold; color: #86198f;")
        cg1_layout.addWidget(lbl_g1_t)

        lbl_g1_d = QLabel("Thi đấu chia lớp thành Đội Đỏ 🔴 và Đội Xanh 🔵. Mỗi lượt lật thẻ từ vựng đoán nghĩa hoặc phát âm, giáo viên cộng điểm trực tiếp trên màn hình chiếu.")
        lbl_g1_d.setWordWrap(True)
        lbl_g1_d.setStyleSheet("color: #701a75; font-size: 12px;")
        cg1_layout.addWidget(lbl_g1_d)

        btn_g1 = QPushButton("Bắt đầu Đố vui Từ vựng")
        btn_g1.setStyleSheet("background: #c026d3; color: white; font-weight: bold; padding: 8px;")
        btn_g1.clicked.connect(lambda: self._launch_game_presentation("vocab_battle"))
        cg1_layout.addWidget(btn_g1)
        g_grid.addWidget(card_g1, 0, 0)

        # Card Game 2: Speed Quiz
        card_g2 = QFrame()
        card_g2.setStyleSheet("background: #eff6ff; border: 2px solid #60a5fa; border-radius: 8px; padding: 14px;")
        cg2_layout = QVBoxLayout(card_g2)
        cg2_layout.setSpacing(8)

        lbl_g2_t = QLabel("⚡ TRẮC NGHIỆM TỐC ĐỘ (SPEED QUIZ)")
        lbl_g2_t.setStyleSheet("font-size: 16px; font-weight: bold; color: #1e3a8a;")
        cg2_layout.addWidget(lbl_g2_t)

        lbl_g2_d = QLabel("Mỗi câu hỏi có đồng hồ đếm ngược 15 giây. Học sinh suy nghĩ và bấm chuông/giơ tay trả lời nhanh để giành điểm thưởng trước khi hết giờ.")
        lbl_g2_d.setWordWrap(True)
        lbl_g2_d.setStyleSheet("color: #1e40af; font-size: 12px;")
        cg2_layout.addWidget(lbl_g2_d)

        btn_g2 = QPushButton("Bắt đầu Trắc nghiệm Tốc độ")
        btn_g2.setStyleSheet("background: #2563eb; color: white; font-weight: bold; padding: 8px;")
        btn_g2.clicked.connect(lambda: self._launch_game_presentation("speed_quiz"))
        cg2_layout.addWidget(btn_g2)
        g_grid.addWidget(card_g2, 0, 1)

        g_layout.addLayout(g_grid)
        g_layout.addStretch()

        self.tabs.addTab(tab_games, "🎮 4. Trò chơi Tương tác lớp học")

        main_layout.addWidget(self.tabs)

    # ── PHÁT HIỆN & ĐIỀU HƯỚNG MÀN HÌNH / MÁY CHIẾU ──
    def _detect_screens(self):
        self.cbo_screens.clear()
        screens = QGuiApplication.screens()
        count = len(screens)
        self.lbl_screen_status.setText(f"Màn hình: {count} màn hình" if count == 1 else f"Màn hình: {count} màn hình [Đã kết nối Máy chiếu/Phụ]")

        for idx, s in enumerate(screens):
            geo = s.geometry()
            name = s.name()
            desc = f"Màn {idx + 1}: {name} ({geo.width()}x{geo.height()})"
            if idx == 1:
                desc += "  [Khuyên dùng cho Máy chiếu]"
            self.cbo_screens.addItem(desc, idx)

        if count > 1:
            self.cbo_screens.setCurrentIndex(1)  # Tự động chọn màn hình máy chiếu

    def _open_presentation(self, slides: list, title: str):
        if not slides:
            QMessageBox.warning(self, "Thông báo", "Không có nội dung slide nào để trình chiếu!")
            return

        # Nếu đã có cửa sổ chiếu đang chạy, đóng cửa sổ cũ
        if self.active_presentation_window:
            try:
                self.active_presentation_window.close()
            except Exception:
                pass

        win = PresentationWindow(slides=slides, title=title)
        self.active_presentation_window = win

        # Xác định màn hình đích
        screen_idx = self.cbo_screens.currentData()
        screens = QGuiApplication.screens()
        if screen_idx is not None and 0 <= screen_idx < len(screens):
            target_screen = screens[screen_idx]
            win.createWinId()
            if win.windowHandle():
                win.windowHandle().setScreen(target_screen)
            win.setGeometry(target_screen.geometry())

        if self.chk_auto_fs.isChecked():
            win.showFullScreen()
        else:
            win.showMaximized()

        self.banner_active.setVisible(True)
        self.lbl_banner_text.setText(f"🟢 Đang trình chiếu: «{title}» ({len(slides)} slides). Màn hình chính không bị gián đoạn.")

    def _focus_presentation_window(self):
        if self.active_presentation_window:
            self.active_presentation_window.raise_()
            self.active_presentation_window.activateWindow()

    def _stop_presentation_window(self):
        if self.active_presentation_window:
            self.active_presentation_window.close()
            self.active_presentation_window = None
            self.banner_active.setVisible(False)

    # ── TẢI DỮ LIỆU CÁC TAB ──
    def _load_lessons(self):
        self.list_lessons.clear()
        grade = self.cbo_lesson_grade.currentData()
        grade_val = int(grade) if grade else None
        lessons = LessonService.get_all_lessons(grade_filter=grade_val)

        for les in lessons:
            txt = f"📖 Khối {les.get('grade_level', 8)} • {les.get('textbook_name', '')} • {les.get('unit', '')}: {les.get('title', '')}"
            it = QListWidgetItem(txt)
            it.setData(Qt.UserRole, les["id"])
            self.list_lessons.addItem(it)

        if self.list_lessons.count() > 0:
            self.list_lessons.setCurrentRow(0)

    def _load_vocab_topics(self):
        self.cbo_vocab_topic.clear()
        self.cbo_vocab_topic.addItem("Tất cả chủ đề", "")
        grade = self.cbo_vocab_grade.currentData()
        vocabs = VocabService.get_all_vocab(grade_filter=grade)
        topics = sorted(list({v.get("topic") for v in vocabs if v.get("topic")}))
        for t in topics:
            self.cbo_vocab_topic.addItem(t, t)

    def _load_exams_and_exercises(self):
        self._on_q_source_changed()

    def _on_q_source_changed(self):
        self.cbo_q_item.clear()
        src_idx = self.cbo_q_source.currentIndex()

        if src_idx == 0:  # Exams
            exams = ExamService.get_all_exams()
            for e in exams:
                self.cbo_q_item.addItem(f"{e.get('exam_code')} - {e.get('title')}", e["id"])
        elif src_idx == 1:  # Exercises
            exs = ExerciseService.get_all_exercises()
            for ex in exs:
                self.cbo_q_item.addItem(f"{ex.get('title')}", ex["id"])
        else:  # Question bank
            self.cbo_q_item.addItem("Toàn bộ câu hỏi hoạt động", None)

    # ── KHỞI CHẠY TRÌNH CHIẾU ──
    def _launch_lesson_presentation(self):
        cur_item = self.list_lessons.currentItem()
        if not cur_item:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một giáo án trong danh sách.")
            return

        lesson_id = cur_item.data(Qt.UserRole)
        slides = PresentationService.build_lesson_slides(lesson_id)
        lesson_info = LessonService.get_lesson_by_id(lesson_id)
        title = lesson_info.get("title") if lesson_info else "Bài giảng"
        self._open_presentation(slides, title)

    def _launch_vocab_presentation(self):
        grade = self.cbo_vocab_grade.currentData()
        topic = self.cbo_vocab_topic.currentData()
        limit = self.spin_vocab_limit.value()

        slides = PresentationService.build_vocab_slides(grade_level=grade, topic=topic, limit=limit)
        title = f"Thẻ Từ vựng Tiếng Anh {f'- Khối {grade}' if grade else ''} {f'- Chủ đề {topic}' if topic else ''}".strip()
        self._open_presentation(slides, title)

    def _launch_question_presentation(self):
        src_idx = self.cbo_q_source.currentIndex()
        item_id = self.cbo_q_item.currentData()

        if src_idx == 0: # Exams
            if not item_id:
                QMessageBox.information(self, "Thông báo", "Vui lòng chọn đề kiểm tra.")
                return
            slides = PresentationService.build_question_slides(exam_id=item_id)
            title = f"Đề kiểm tra: {self.cbo_q_item.currentText()}"
        elif src_idx == 1: # Exercises
            if not item_id:
                QMessageBox.information(self, "Thông báo", "Vui lòng chọn bài tập.")
                return
            slides = PresentationService.build_question_slides(exercise_id=item_id)
            title = f"Bài tập: {self.cbo_q_item.currentText()}"
        else:
            slides = PresentationService.build_question_slides(limit=30)
            title = "Ngân hàng câu hỏi Tiếng Anh"

        self._open_presentation(slides, title)

    def _launch_game_presentation(self, game_type: str):
        title = "Trò chơi Đố vui Từ vựng" if game_type == "vocab_battle" else "Trò chơi Trắc nghiệm Tốc độ"
        slides = PresentationService.build_game_slides(game_type=game_type, grade_level=8, count=15)
        self._open_presentation(slides, title)
