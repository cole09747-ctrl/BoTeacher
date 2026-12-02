"""Cửa sổ Trình chiếu & Giảng dạy toàn màn hình (Presentation Window).

Tối ưu cho Máy chiếu & Lớp học:
- Chế độ Toàn màn hình độc lập (Fullscreen)
- Hỗ trợ Màn hình thứ hai / Máy chiếu (Multi-monitor projector support)
- Chữ lớn (28-48pt), độ tương phản cao, dễ nhìn từ khoảng cách 5–10m
- Phát âm thanh từ vựng offline (file MP3/WAV hoặc pyttsx3 TTS)
- Trình chiếu Giáo án, Thẻ từ vựng, Câu hỏi kiểm tra, Đề thi
- Đồng hồ đếm ngược lớp học (15s, 30s, 1m, 2m, 5m)
- Bảng điểm thi đua tương tác (Đội Đỏ vs Đội Xanh)
- Phím tắt đầy đủ (Space, Mũi tên, A, P, T, F11, Esc)
- Cho phép quay lại cửa sổ quản lý chính mà không ngắt quãng buổi học
"""

import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget, QScrollArea,
    QGridLayout, QButtonGroup, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QFont, QColor, QCursor, QGuiApplication, QKeyEvent

from app.utils.audio import SharedAudioPlayer
from app.services.material_service import TTSManager


class PresentationWindow(QMainWindow):
    """Cửa sổ trình chiếu bài giảng toàn màn hình riêng biệt."""

    def __init__(self, slides: list = None, title: str = "Bài giảng Tiếng Anh", parent=None):
        super().__init__(parent)
        self.slides = slides or []
        self.deck_title = title
        self.current_index = 0
        self.show_answer_state = False

        # Scoreboard
        self.team_red_score = 0
        self.team_blue_score = 0

        # Timer
        self.timer_seconds = 60
        self.timer_running = False
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._on_timer_tick)

        self.setWindowTitle(f"Chế độ Giảng dạy & Trình chiếu - {self.deck_title}")
        self.setMinimumSize(1024, 680)

        self._setup_ui()
        self._load_slide(0)

    def _setup_ui(self):
        # Nền tối tương phản cao cho máy chiếu (Dark Slate theme)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0f172a;
            }
            QWidget {
                color: #f8fafc;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                color: #f8fafc;
                font-weight: bold;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748b;
            }
            QPushButton:pressed {
                background-color: #475569;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(20, 15, 20, 15)
        main_layout.setSpacing(12)

        # ── 1. Top Control Bar ──
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)

        # Tiêu đề & Chỉ số slide
        self.lbl_deck_title = QLabel(self.deck_title)
        self.lbl_deck_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #38bdf8;")
        top_bar.addWidget(self.lbl_deck_title)

        self.lbl_slide_counter = QLabel("Slide 1 / 1")
        self.lbl_slide_counter.setStyleSheet("font-size: 13px; color: #94a3b8; background: #1e293b; padding: 4px 10px; border-radius: 4px;")
        top_bar.addWidget(self.lbl_slide_counter)

        top_bar.addStretch()

        # ── Đồng hồ đếm ngược ──
        timer_frame = QFrame()
        timer_frame.setStyleSheet("background: #1e293b; border-radius: 6px; border: 1px solid #334155;")
        timer_box = QHBoxLayout(timer_frame)
        timer_box.setContentsMargins(8, 4, 8, 4)
        timer_box.setSpacing(6)

        self.lbl_timer = QLabel("⏱️ 01:00")
        self.lbl_timer.setStyleSheet("font-size: 16px; font-weight: bold; color: #f59e0b; min-width: 75px; border: none;")
        timer_box.addWidget(self.lbl_timer)

        self.btn_timer_toggle = QPushButton("▶")
        self.btn_timer_toggle.setFixedSize(32, 28)
        self.btn_timer_toggle.setToolTip("Bắt đầu / Tạm dừng đếm ngược (Phím T)")
        self.btn_timer_toggle.clicked.connect(self._toggle_timer)
        timer_box.addWidget(self.btn_timer_toggle)

        btn_t30 = QPushButton("30s")
        btn_t30.setFixedSize(38, 28)
        btn_t30.clicked.connect(lambda: self._set_timer(30))
        timer_box.addWidget(btn_t30)

        btn_t1m = QPushButton("1p")
        btn_t1m.setFixedSize(34, 28)
        btn_t1m.clicked.connect(lambda: self._set_timer(60))
        timer_box.addWidget(btn_t1m)

        btn_t2m = QPushButton("2p")
        btn_t2m.setFixedSize(34, 28)
        btn_t2m.clicked.connect(lambda: self._set_timer(120))
        timer_box.addWidget(btn_t2m)

        top_bar.addWidget(timer_frame)

        # ── Bảng điểm thi đua Đội Đỏ vs Đội Xanh ──
        score_frame = QFrame()
        score_frame.setStyleSheet("background: #1e293b; border-radius: 6px; border: 1px solid #334155;")
        score_box = QHBoxLayout(score_frame)
        score_box.setContentsMargins(8, 4, 8, 4)
        score_box.setSpacing(6)

        # Team Red
        btn_red_minus = QPushButton("-")
        btn_red_minus.setFixedSize(24, 26)
        btn_red_minus.clicked.connect(lambda: self._change_score("red", -1))
        self.lbl_red_score = QLabel("🔴 Đỏ: 0")
        self.lbl_red_score.setStyleSheet("font-weight: bold; color: #f87171; font-size: 13px; border: none;")
        btn_red_plus = QPushButton("+")
        btn_red_plus.setFixedSize(24, 26)
        btn_red_plus.clicked.connect(lambda: self._change_score("red", 1))

        score_box.addWidget(self.lbl_red_score)
        score_box.addWidget(btn_red_minus)
        score_box.addWidget(btn_red_plus)

        sep = QLabel("|")
        sep.setStyleSheet("color: #64748b; margin: 0 4px; border: none;")
        score_box.addWidget(sep)

        # Team Blue
        btn_blue_minus = QPushButton("-")
        btn_blue_minus.setFixedSize(24, 26)
        btn_blue_minus.clicked.connect(lambda: self._change_score("blue", -1))
        self.lbl_blue_score = QLabel("🔵 Xanh: 0")
        self.lbl_blue_score.setStyleSheet("font-weight: bold; color: #60a5fa; font-size: 13px; border: none;")
        btn_blue_plus = QPushButton("+")
        btn_blue_plus.setFixedSize(24, 26)
        btn_blue_plus.clicked.connect(lambda: self._change_score("blue", 1))

        score_box.addWidget(self.lbl_blue_score)
        score_box.addWidget(btn_blue_minus)
        score_box.addWidget(btn_blue_plus)

        top_bar.addWidget(score_frame)
        score_box.addWidget(btn_blue_plus)

        top_bar.addLayout(score_box)

        # Nút chuyển màn hình máy chiếu
        self.cbo_screen = QComboBox()
        self.cbo_screen.setStyleSheet("background: #1e293b; border: 1px solid #334155; padding: 4px 8px; font-size: 11px;")
        self._populate_screens()
        top_bar.addWidget(self.cbo_screen)

        btn_proj = QPushButton("🖥️ Chiếu")
        btn_proj.setToolTip("Chiếu lên màn hình máy chiếu được chọn")
        btn_proj.setStyleSheet("background: #0288d1; color: white;")
        btn_proj.clicked.connect(self._project_to_selected_screen)
        top_bar.addWidget(btn_proj)

        # Nút toàn màn hình
        self.btn_fs = QPushButton("⛶ F11")
        self.btn_fs.setToolTip("Bật / Tắt chế độ toàn màn hình")
        self.btn_fs.clicked.connect(self._toggle_fullscreen)
        top_bar.addWidget(self.btn_fs)

        # Nút thu nhỏ / quay lại cửa sổ chính
        btn_back = QPushButton("🗗 Quản lý")
        btn_back.setToolTip("Thu nhỏ cửa sổ chiếu để xem màn hình quản lý chính (không mất nội dung đang chiếu)")
        btn_back.clicked.connect(self.showNormal)
        top_bar.addWidget(btn_back)

        main_layout.addLayout(top_bar)

        # ── 2. Vùng hiển thị Slide trung tâm ──
        self.card_canvas = QFrame()
        self.card_canvas.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 2px solid #334155;
                border-radius: 12px;
            }
        """)
        self.canvas_layout = QVBoxLayout(self.card_canvas)
        self.canvas_layout.setContentsMargins(40, 30, 40, 30)
        self.canvas_layout.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.card_canvas, 1)

        # ── 3. Bottom Navigation Bar ──
        bot_bar = QHBoxLayout()
        bot_bar.setSpacing(14)

        self.btn_prev = QPushButton("⬅ Câu trước (Phím ←)")
        self.btn_prev.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_prev.setStyleSheet("padding: 10px 22px; font-size: 14px; background: #334155;")
        self.btn_prev.clicked.connect(self.prev_slide)
        bot_bar.addWidget(self.btn_prev)

        bot_bar.addStretch()

        self.btn_audio = QPushButton("🔊 Phát âm (Phím P)")
        self.btn_audio.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_audio.setStyleSheet("padding: 10px 20px; font-size: 14px; background: #0288d1; color: white;")
        self.btn_audio.clicked.connect(self._on_play_audio)
        bot_bar.addWidget(self.btn_audio)

        self.btn_answer = QPushButton("👁️ Đáp án / Nghĩa (Phím A)")
        self.btn_answer.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_answer.setStyleSheet("padding: 10px 22px; font-size: 14px; background: #10b981; color: white;")
        self.btn_answer.clicked.connect(self.toggle_answer)
        bot_bar.addWidget(self.btn_answer)

        bot_bar.addStretch()

        self.btn_next = QPushButton("Câu tiếp ➡ (Phím → / Space)")
        self.btn_next.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_next.setStyleSheet("padding: 10px 24px; font-size: 14px; background: #4f46e5; color: white;")
        self.btn_next.clicked.connect(self.next_slide)
        bot_bar.addWidget(self.btn_next)

        main_layout.addLayout(bot_bar)

    def _populate_screens(self):
        self.cbo_screen.clear()
        screens = QGuiApplication.screens()
        for idx, s in enumerate(screens):
            geo = s.geometry()
            name = s.name()
            desc = f"Màn {idx + 1}: {name} ({geo.width()}x{geo.height()})"
            if idx == 1:
                desc += " [Máy chiếu]"
            self.cbo_screen.addItem(desc, idx)
        if len(screens) > 1:
            self.cbo_screen.setCurrentIndex(1)

    def _project_to_selected_screen(self):
        screen_idx = self.cbo_screen.currentData()
        screens = QGuiApplication.screens()
        if 0 <= screen_idx < len(screens):
            target_screen = screens[screen_idx]
            self.createWinId()
            if self.windowHandle():
                self.windowHandle().setScreen(target_screen)
            self.setGeometry(target_screen.geometry())
            self.showFullScreen()

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.btn_fs.setText("⛶ F11")
        else:
            self.showFullScreen()
            self.btn_fs.setText("🗗 Thu nhỏ")

    # ── ĐIỀU KHIỂN ĐỒNG HỒ ĐẾM NGƯỢC ──
    def _set_timer(self, seconds: int):
        self.timer_seconds = seconds
        self.timer_running = False
        self.timer.stop()
        self.btn_timer_toggle.setText("▶")
        self._update_timer_display()

    def _toggle_timer(self):
        if self.timer_running:
            self.timer.stop()
            self.timer_running = False
            self.btn_timer_toggle.setText("▶")
        else:
            if self.timer_seconds <= 0:
                self.timer_seconds = 60
            self.timer.start()
            self.timer_running = True
            self.btn_timer_toggle.setText("⏸")
            self._update_timer_display()

    def _on_timer_tick(self):
        if self.timer_seconds > 0:
            self.timer_seconds -= 1
            self._update_timer_display()
        else:
            self.timer.stop()
            self.timer_running = False
            self.btn_timer_toggle.setText("▶")
            self.lbl_timer.setStyleSheet("font-size: 16px; font-weight: bold; color: #ef4444; background: #fee2e2; padding: 2px 6px; border-radius: 4px;")
            self.lbl_timer.setText("⏱️ HẾT GIỜ!")

    def _update_timer_display(self):
        mins = self.timer_seconds // 60
        secs = self.timer_seconds % 60
        color = "#ef4444" if self.timer_seconds <= 10 else "#f59e0b"
        self.lbl_timer.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {color}; min-width: 75px;")
        self.lbl_timer.setText(f"⏱️ {mins:02d}:{secs:02d}")

    # ── ĐIỀU KHIỂN BẢNG ĐIỂM THI ĐUA ──
    def _change_score(self, team: str, delta: int):
        if team == "red":
            self.team_red_score = max(0, self.team_red_score + delta)
            self.lbl_red_score.setText(f"🔴 Đỏ: {self.team_red_score}")
        else:
            self.team_blue_score = max(0, self.team_blue_score + delta)
            self.lbl_blue_score.setText(f"🔵 Xanh: {self.team_blue_score}")

    # ── HIỂN THỊ NỘI DUNG SLIDE ──
    def _clear_canvas(self):
        while self.canvas_layout.count():
            item = self.canvas_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _load_slide(self, index: int):
        if not self.slides or index < 0 or index >= len(self.slides):
            return

        self.current_index = index
        self.show_answer_state = False
        self._clear_canvas()

        total = len(self.slides)
        self.lbl_slide_counter.setText(f"Slide {index + 1} / {total}")
        slide = self.slides[index]
        stype = slide.get("type", "content")

        self.btn_prev.setEnabled(index > 0)
        self.btn_next.setEnabled(index < total - 1)

        # Cấu hình hiển thị nút âm thanh và nút đáp án
        self.btn_audio.setVisible(stype in ["vocab_card", "game_vocab", "game_quiz", "question"])
        self.btn_answer.setVisible(stype in ["vocab_card", "question", "exercise", "game_vocab", "game_quiz"])
        self.btn_answer.setText("👁️ Hiện đáp án / Nghĩa (A)")

        if stype == "cover":
            self._render_cover_slide(slide)
        elif stype == "vocab_card":
            self._render_vocab_card_slide(slide)
        elif stype == "question":
            self._render_question_slide(slide)
        elif stype == "vocab_list":
            self._render_vocab_list_slide(slide)
        elif stype == "grammar":
            self._render_grammar_slide(slide)
        elif stype == "game_vocab":
            self._render_game_vocab_slide(slide)
        elif stype == "game_quiz":
            self._render_game_quiz_slide(slide)
        elif stype == "game_intro":
            self._render_game_intro_slide(slide)
        else:
            self._render_generic_content_slide(slide)

    def _render_cover_slide(self, s: dict):
        v = QVBoxLayout()
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(18)

        if s.get("badge"):
            badge = QLabel(s["badge"])
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet("font-size: 16px; font-weight: bold; background: #4f46e5; color: white; padding: 6px 18px; border-radius: 20px; max-width: 140px;")
            v.addWidget(badge, alignment=Qt.AlignCenter)

        title = QLabel(s.get("title", ""))
        title.setAlignment(Qt.AlignCenter)
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 42px; font-weight: bold; color: #f8fafc; line-height: 1.3;")
        v.addWidget(title)

        sub = QLabel(s.get("subtitle", ""))
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("font-size: 22px; color: #38bdf8;")
        v.addWidget(sub)

        if s.get("topic"):
            tp = QLabel(f"Topic: {s['topic']}")
            tp.setAlignment(Qt.AlignCenter)
            tp.setStyleSheet("font-size: 18px; color: #94a3b8; font-style: italic;")
            v.addWidget(tp)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_vocab_card_slide(self, s: dict):
        v = QVBoxLayout()
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(14)

        # Từ vựng cỡ chữ lớn (Giant English word)
        word_lbl = QLabel(s.get("word", ""))
        word_lbl.setAlignment(Qt.AlignCenter)
        word_lbl.setStyleSheet("font-size: 52px; font-weight: bold; color: #38bdf8; letter-spacing: 1px;")
        v.addWidget(word_lbl)

        # Phiên âm & Từ loại
        sub_box = QHBoxLayout()
        sub_box.setAlignment(Qt.AlignCenter)
        sub_box.setSpacing(12)

        if s.get("ipa"):
            ipa_lbl = QLabel(f"/{s['ipa'].strip('/')}/")
            ipa_lbl.setStyleSheet("font-size: 24px; color: #cbd5e1; font-style: italic;")
            sub_box.addWidget(ipa_lbl)

        if s.get("part_of_speech"):
            pos_lbl = QLabel(s["part_of_speech"].upper())
            pos_lbl.setStyleSheet("font-size: 14px; font-weight: bold; background: #4338ca; color: white; padding: 3px 10px; border-radius: 12px;")
            sub_box.addWidget(pos_lbl)

        v.addLayout(sub_box)

        # Nghĩa tiếng Việt (Ẩn / Hiện)
        self.w_meaning = QLabel(f"💡 Nghĩa: {s.get('meaning', '')}")
        self.w_meaning.setAlignment(Qt.AlignCenter)
        self.w_meaning.setStyleSheet("font-size: 28px; font-weight: bold; color: #34d399; background: #064e3b; padding: 10px 24px; border-radius: 8px;")
        self.w_meaning.setVisible(False)
        v.addWidget(self.w_meaning)

        # Câu ví dụ minh họa
        if s.get("example"):
            ex_box = QFrame()
            ex_box.setStyleSheet("background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 14px;")
            ex_v = QVBoxLayout(ex_box)
            ex_v.setSpacing(6)

            ex_en = QLabel(f"“{s['example']}”")
            ex_en.setAlignment(Qt.AlignCenter)
            ex_en.setWordWrap(True)
            ex_en.setStyleSheet("font-size: 20px; color: #f1f5f9; font-style: italic;")
            ex_v.addWidget(ex_en)

            if s.get("example_meaning"):
                self.ex_vi = QLabel(f"➔ {s['example_meaning']}")
                self.ex_vi.setAlignment(Qt.AlignCenter)
                self.ex_vi.setWordWrap(True)
                self.ex_vi.setStyleSheet("font-size: 16px; color: #94a3b8;")
                self.ex_vi.setVisible(False)
                ex_v.addWidget(self.ex_vi)

            v.addWidget(ex_box)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_question_slide(self, s: dict):
        v = QVBoxLayout()
        v.setSpacing(16)

        # Header câu hỏi & Badge điểm
        hdr = QHBoxLayout()
        q_num = QLabel(f"CÂU HỎI {s.get('order_num', 1)} / {s.get('total', 1)}")
        q_num.setStyleSheet("font-size: 16px; font-weight: bold; color: #38bdf8;")
        hdr.addWidget(q_num)

        if s.get("skill") or s.get("cognitive_level"):
            badge_txt = f"{s.get('skill', '')} • {s.get('cognitive_level', '')}".strip(" •")
            bdg = QLabel(badge_txt)
            bdg.setStyleSheet("background: #334155; color: #94a3b8; padding: 2px 8px; border-radius: 4px; font-size: 12px;")
            hdr.addWidget(bdg)

        hdr.addStretch()
        pts_lbl = QLabel(f"Điểm: {s.get('points', 1.0):g}đ")
        pts_lbl.setStyleSheet("font-weight: bold; color: #f59e0b; font-size: 14px;")
        hdr.addWidget(pts_lbl)
        v.addLayout(hdr)

        # Nội dung câu hỏi chữ lớn
        q_text = QLabel(s.get("question_text", ""))
        q_text.setWordWrap(True)
        q_text.setStyleSheet("font-size: 26px; font-weight: bold; color: #f8fafc; line-height: 1.4; padding: 8px 0;")
        v.addWidget(q_text)

        # Các phương án lựa chọn A, B, C, D
        opts = s.get("options", [])
        if opts:
            grid = QGridLayout()
            grid.setSpacing(12)
            for idx, (letter, text) in enumerate(opts):
                btn_opt = QPushButton(f"  {letter}.  {text}")
                btn_opt.setCursor(QCursor(Qt.PointingHandCursor))
                btn_opt.setStyleSheet("""
                    QPushButton {
                        text-align: left;
                        font-size: 20px;
                        font-weight: normal;
                        padding: 12px 18px;
                        background: #0f172a;
                        border: 1px solid #334155;
                        border-radius: 8px;
                    }
                    QPushButton:hover {
                        background: #1e293b;
                        border-color: #38bdf8;
                    }
                """)
                row = idx // 2
                col = idx % 2
                grid.addWidget(btn_opt, row, col)
            v.addLayout(grid)

        # Khung Đáp án & Lời giải thích (Ẩn ban đầu)
        self.w_ans_box = QFrame()
        self.w_ans_box.setStyleSheet("background: #064e3b; border: 1px solid #10b981; border-radius: 8px; padding: 12px;")
        ans_v = QVBoxLayout(self.w_ans_box)
        ans_v.setSpacing(6)

        lbl_corr = QLabel(f"✅ ĐÁP ÁN CHÍNH XÁC: {s.get('correct_answer', '')}")
        lbl_corr.setStyleSheet("font-size: 22px; font-weight: bold; color: #34d399;")
        ans_v.addWidget(lbl_corr)

        if s.get("explanation"):
            lbl_exp = QLabel(f"💡 Lời giải chi tiết: {s['explanation']}")
            lbl_exp.setWordWrap(True)
            lbl_exp.setStyleSheet("font-size: 17px; color: #a7f3d0; line-height: 1.3;")
            ans_v.addWidget(lbl_exp)

        self.w_ans_box.setVisible(False)
        v.addWidget(self.w_ans_box)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_vocab_list_slide(self, s: dict):
        v = QVBoxLayout()
        v.setSpacing(12)

        title = QLabel(s.get("title", "TỪ VỰNG"))
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #38bdf8;")
        v.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        sc_layout = QVBoxLayout(scroll_content)
        sc_layout.setSpacing(8)

        for line in s.get("items", []):
            item_lbl = QLabel(f"•  {line}")
            item_lbl.setWordWrap(True)
            item_lbl.setStyleSheet("font-size: 22px; color: #f1f5f9; padding: 4px 0;")
            sc_layout.addWidget(item_lbl)

        scroll.setWidget(scroll_content)
        v.addWidget(scroll)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_grammar_slide(self, s: dict):
        v = QVBoxLayout()
        v.setSpacing(14)

        title = QLabel(s.get("title", "NGỮ PHÁP"))
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #f59e0b;")
        v.addWidget(title)

        card = QFrame()
        card.setStyleSheet("background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 20px;")
        cv = QVBoxLayout(card)

        txt = QLabel(s.get("content", ""))
        txt.setWordWrap(True)
        txt.setStyleSheet("font-size: 22px; color: #f8fafc; line-height: 1.5;")
        cv.addWidget(txt)

        v.addWidget(card)
        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_generic_content_slide(self, s: dict):
        v = QVBoxLayout()
        v.setSpacing(14)

        title = QLabel(s.get("title", "NỘI DUNG"))
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #38bdf8;")
        v.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        c_widget = QWidget()
        cv = QVBoxLayout(c_widget)

        txt = QLabel(s.get("content", ""))
        txt.setWordWrap(True)
        txt.setStyleSheet("font-size: 22px; color: #f1f5f9; line-height: 1.5; padding: 10px 0;")
        cv.addWidget(txt)

        scroll.setWidget(c_widget)
        v.addWidget(scroll)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_game_intro_slide(self, s: dict):
        v = QVBoxLayout()
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(18)

        t = QLabel(s.get("title", ""))
        t.setAlignment(Qt.AlignCenter)
        t.setStyleSheet("font-size: 38px; font-weight: bold; color: #f59e0b;")
        v.addWidget(t)

        card = QFrame()
        card.setStyleSheet("background: #0f172a; border: 2px dashed #f59e0b; border-radius: 10px; padding: 20px; max-width: 750px;")
        cv = QVBoxLayout(card)
        r_lbl = QLabel(s.get("rules", ""))
        r_lbl.setWordWrap(True)
        r_lbl.setStyleSheet("font-size: 20px; color: #f8fafc; line-height: 1.6;")
        cv.addWidget(r_lbl)
        v.addWidget(card, alignment=Qt.AlignCenter)

        w = QWidget()
        w.setLayout(v)
        self.canvas_layout.addWidget(w)

    def _render_game_vocab_slide(self, s: dict):
        # Tương tự vocab card nhưng có huy hiệu lượt đấu
        self._render_vocab_card_slide(s)

    def _render_game_quiz_slide(self, s: dict):
        # Tương tự question slide
        self._render_question_slide(s)

    # ── ĐIỀU HƯỚNG SLIDE ──
    def next_slide(self):
        if self.current_index < len(self.slides) - 1:
            self._load_slide(self.current_index + 1)

    def prev_slide(self):
        if self.current_index > 0:
            self._load_slide(self.current_index - 1)

    def toggle_answer(self):
        """Bật / Tắt hiển thị đáp án hoặc nghĩa của thẻ từ vựng."""
        self.show_answer_state = not self.show_answer_state
        self.btn_answer.setText("🙈 Ẩn đáp án / Nghĩa (A)" if self.show_answer_state else "👁️ Hiện đáp án / Nghĩa (A)")

        # Kiểm tra các widget đáp án hiện có
        if hasattr(self, "w_meaning") and self.w_meaning:
            self.w_meaning.setVisible(self.show_answer_state)
        if hasattr(self, "ex_vi") and self.ex_vi:
            self.ex_vi.setVisible(self.show_answer_state)
        if hasattr(self, "w_ans_box") and self.w_ans_box:
            self.w_ans_box.setVisible(self.show_answer_state)

    def _on_play_audio(self):
        """Phát âm thanh từ file đã lưu hoặc phát qua TTS offline."""
        if not self.slides or self.current_index >= len(self.slides):
            return
        s = self.slides[self.current_index]

        # 1. Thử phát từ audio_path lưu sẵn
        audio_path = s.get("audio_path")
        if audio_path and os.path.exists(audio_path):
            SharedAudioPlayer.play(audio_path)
            return

        # 2. Phát âm text tiếng Anh qua TTS offline
        word_to_speak = s.get("word") or s.get("question_text") or ""
        if word_to_speak:
            TTSManager.speak(word_to_speak)

    # ── PHÍM TẮT ĐIỀU KHIỂN (KEYBOARD SHORTCUTS) ──
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()

        # Tiến slide
        if key in [Qt.Key_Right, Qt.Key_Space, Qt.Key_Down, Qt.Key_PageDown, Qt.Key_Return]:
            self.next_slide()
            event.accept()
        # Lùi slide
        elif key in [Qt.Key_Left, Qt.Key_Up, Qt.Key_PageUp, Qt.Key_Backspace]:
            self.prev_slide()
            event.accept()
        # Bật/tắt đáp án (Phím A)
        elif key == Qt.Key_A:
            self.toggle_answer()
            event.accept()
        # Phát âm (Phím P hoặc S)
        elif key in [Qt.Key_P, Qt.Key_S]:
            self._on_play_audio()
            event.accept()
        # Đếm ngược (Phím T)
        elif key == Qt.Key_T:
            self._toggle_timer()
            event.accept()
        # Toàn màn hình (F11 hoặc F)
        elif key in [Qt.Key_F11, Qt.Key_F]:
            self._toggle_fullscreen()
            event.accept()
        # Phím Esc: Thoát toàn màn hình về cửa sổ bình thường (không tắt trình chiếu)
        elif key == Qt.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
                self.btn_fs.setText("⛶ F11")
                event.accept()
            else:
                super().keyPressEvent(event)
        else:
            super().keyPressEvent(event)
