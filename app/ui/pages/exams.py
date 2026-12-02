"""Giao diện Phân hệ Tạo Đề kiểm tra (Exams Page).

Cung cấp đầy đủ các công cụ chuyên nghiệp cho giáo viên:
- Tạo đề theo khối lớp 6–12 và các loại đề (15', 45', Giữa kỳ, Cuối kỳ, Ôn tập)
- Phân bổ tự động theo Ma trận đề (Nhận biết, Thông hiểu, Vận dụng, Vận dụng cao)
- Xem trước, chỉnh sửa, thêm/bớt/thay thế câu hỏi từ Ngân hàng câu hỏi
- Trộn đề thi tạo nhiều mã đề (bảo toàn 100% đáp án đúng chuẩn xác)
- Tạo bảng đáp án và hướng dẫn chấm riêng (Rubric)
- Chấm thi tự động trắc nghiệm & chấm thủ công câu tự luận
- Xuất đề thi, đáp án, lời giải sang Word (.docx) và PDF
- Lưu lịch sử và quản lý đề kiểm tra tập trung trong SQLite
"""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QFrame, QAbstractItemView, QMenu, QFileDialog, QSpinBox,
    QDoubleSpinBox, QRadioButton, QButtonGroup, QScrollArea,
    QGridLayout, QGroupBox, QTabWidget, QCheckBox, QDialogButtonBox
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QCursor, QDesktopServices

from app.services.exam_service import ExamService, EXAM_TYPES, DEFAULT_MATRIX
from app.services.question_bank_service import QuestionBankService, QUESTION_TYPES, SKILL_CHOICES, COGNITIVE_LEVELS
from app.services.class_service import ClassService
from app.services.student_service import StudentService


# ────────────────────────────────────────────────────────────
# HỘP THOẠI CHỌN CÂU HỎI TỪ NGÂN HÀNG CÂU HỎI
# ────────────────────────────────────────────────────────────

class QuestionSelectorDialog(QDialog):
    """Hộp thoại duyệt và chọn câu hỏi từ Ngân hàng câu hỏi để thêm vào đề."""

    def __init__(self, parent=None, grade_level: int = 8, exclude_ids: list = None):
        super().__init__(parent)
        self.grade_level = grade_level
        self.exclude_ids = set(exclude_ids or [])
        self.selected_questions = []

        self.setWindowTitle("Chọn câu hỏi từ Ngân hàng câu hỏi")
        self.setMinimumSize(850, 560)
        self.setModal(True)
        self._setup_ui()
        self.load_questions()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        # Thanh lọc nhanh
        filter_box = QHBoxLayout()
        filter_box.setSpacing(8)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo từ khóa, nội dung, mã câu hỏi...")
        self.txt_search.returnPressed.connect(self.load_questions)
        filter_box.addWidget(self.txt_search)

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Tất cả khối", "")
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Lớp {g}", str(g))
        if self.grade_level:
            self.cbo_grade.setCurrentText(f"Lớp {self.grade_level}")
        self.cbo_grade.currentIndexChanged.connect(self.load_questions)
        filter_box.addWidget(self.cbo_grade)

        self.cbo_cog = QComboBox()
        self.cbo_cog.addItem("Tất cả nhận thức", "")
        for c in COGNITIVE_LEVELS:
            self.cbo_cog.addItem(c, c.split(" ")[0])
        self.cbo_cog.currentIndexChanged.connect(self.load_questions)
        filter_box.addWidget(self.cbo_cog)

        btn_find = QPushButton("Tìm")
        btn_find.setStyleSheet("padding: 5px 12px; background: #3949ab; color: white; border-radius: 4px;")
        btn_find.clicked.connect(self.load_questions)
        filter_box.addWidget(btn_find)

        layout.addLayout(filter_box)

        # Bảng câu hỏi
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["Chọn", "Mã CH", "Nội dung câu hỏi", "Dạng bài", "Khối", "Nhận thức", "Điểm"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)

        layout.addWidget(self.table)

        # Nút hành động
        btn_box = QHBoxLayout()
        self.lbl_selected_count = QLabel("Đã chọn: 0 câu hỏi")
        self.lbl_selected_count.setStyleSheet("font-weight: bold; color: #1a237e;")
        btn_box.addWidget(self.lbl_selected_count)
        btn_box.addStretch()

        btn_cancel = QPushButton("Hủy bỏ")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_add = QPushButton("➕ Thêm các câu đã chọn vào đề")
        btn_add.setStyleSheet("padding: 7px 18px; background: #1a237e; color: white; font-weight: bold; border-radius: 4px;")
        btn_add.clicked.connect(self._on_confirm)
        btn_box.addWidget(btn_add)

        layout.addLayout(btn_box)

    def load_questions(self):
        grade = self.cbo_grade.currentData()
        grade_val = int(grade) if grade else None
        cog = self.cbo_cog.currentData()
        q_search = self.txt_search.text().strip()

        all_q = QuestionBankService.get_all_questions(
            search_query=q_search,
            grade_filter=grade_val,
            cognitive_filter=cog,
            status_filter="Hoạt động",
        )

        # Loại bỏ các câu đã có trong đề
        candidates = [q for q in all_q if q["id"] not in self.exclude_ids]
        self.all_candidates = candidates

        self.table.setRowCount(len(candidates))
        for row_idx, q in enumerate(candidates):
            chk = QCheckBox()
            chk.stateChanged.connect(self._update_count)
            self.table.setCellWidget(row_idx, 0, chk)

            it_code = QTableWidgetItem(q.get("question_code") or f"CH{q['id']:04d}")
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setData(Qt.UserRole, q)
            self.table.setItem(row_idx, 1, it_code)

            txt = (q.get("question_text") or "").replace("\n", " ")
            if len(txt) > 80: txt = txt[:80] + "..."
            it_txt = QTableWidgetItem(txt)
            it_txt.setToolTip(q.get("question_text") or "")
            self.table.setItem(row_idx, 2, it_txt)

            it_type = QTableWidgetItem(q.get("question_type") or "")
            it_type.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 3, it_type)

            it_gr = QTableWidgetItem(f"Lớp {q.get('grade_level')}" if q.get("grade_level") else "---")
            it_gr.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 4, it_gr)

            it_cog = QTableWidgetItem(q.get("cognitive_level") or "---")
            it_cog.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 5, it_cog)

            it_pts = QTableWidgetItem(f"{q.get('points', 1.0):g}đ")
            it_pts.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 6, it_pts)

        self._update_count()

    def _update_count(self):
        cnt = 0
        for r in range(self.table.rowCount()):
            w = self.table.cellWidget(r, 0)
            if isinstance(w, QCheckBox) and w.isChecked():
                cnt += 1
        self.lbl_selected_count.setText(f"Đã chọn: {cnt} câu hỏi")

    def _on_confirm(self):
        self.selected_questions = []
        for r in range(self.table.rowCount()):
            w = self.table.cellWidget(r, 0)
            if isinstance(w, QCheckBox) and w.isChecked():
                it = self.table.item(r, 1)
                q_data = it.data(Qt.UserRole)
                if q_data:
                    self.selected_questions.append(q_data)

        if not self.selected_questions:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn ít nhất 1 câu hỏi.")
            return
        self.accept()


# ────────────────────────────────────────────────────────────
# HỘP THOẠI TẠO & BIÊN TẬP ĐỀ THI (EXAM WIZARD)
# ────────────────────────────────────────────────────────────

class ExamWizardDialog(QDialog):
    """Trình tạo và biên tập đề kiểm tra (Hỗ trợ Ma trận tự động)."""

    def __init__(self, parent=None, exam_id: int = None):
        super().__init__(parent)
        self.exam_id = exam_id
        self.is_edit = bool(exam_id)
        self.exam_data = ExamService.get_exam_by_id(exam_id) if self.is_edit else {}
        self.questions_list = ExamService.get_exam_questions(exam_id) if self.is_edit else []

        self.setWindowTitle("Chỉnh sửa bài kiểm tra" if self.is_edit else "Tạo đề kiểm tra mới (Hỗ trợ Ma trận chuẩn)")
        self.setMinimumSize(920, 680)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data()
        else:
            self._auto_gen_code()
            self._apply_default_type()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(10)

        # Tab widget chính
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 8px 18px;
                font-weight: bold;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                color: #1a237e;
                border-bottom: 2px solid #1a237e;
            }
        """)

        # ── Tab 1: Thông tin đề thi & Cấu hình ──
        tab_info = QWidget()
        form_info = QGridLayout(tab_info)
        form_info.setContentsMargins(15, 15, 15, 15)
        form_info.setSpacing(12)

        # Tiêu đề đề thi
        form_info.addWidget(QLabel("Tiêu đề bài kiểm tra (*):"), 0, 0)
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("VD: Đề kiểm tra 1 tiết Tiếng Anh 8 - Giữa Học Kỳ 1")
        form_info.addWidget(self.txt_title, 0, 1, 1, 3)

        # Mã đề chính
        form_info.addWidget(QLabel("Mã đề chính:"), 1, 0)
        code_box = QHBoxLayout()
        self.txt_exam_code = QLineEdit()
        self.txt_exam_code.setPlaceholderText("VD: DE08_GK1_01")
        btn_gen = QPushButton("⚡ Tự sinh mã")
        btn_gen.clicked.connect(self._auto_gen_code)
        btn_gen.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        code_box.addWidget(self.txt_exam_code)
        code_box.addWidget(btn_gen)
        form_info.addLayout(code_box, 1, 1)

        # Khối lớp
        form_info.addWidget(QLabel("Khối lớp (*):"), 1, 2)
        self.cbo_grade = QComboBox()
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Lớp {g}", g)
        self.cbo_grade.setCurrentIndex(2)  # Lớp 8
        self.cbo_grade.currentIndexChanged.connect(self._on_grade_changed)
        form_info.addWidget(self.cbo_grade, 1, 3)

        # Loại đề kiểm tra
        form_info.addWidget(QLabel("Loại đề thi (*):"), 2, 0)
        self.cbo_type = QComboBox()
        for k, v in EXAM_TYPES.items():
            self.cbo_type.addItem(v["name"], k)
        self.cbo_type.currentIndexChanged.connect(self._on_type_changed)
        form_info.addWidget(self.cbo_type, 2, 1)

        # Học kỳ
        form_info.addWidget(QLabel("Học kỳ:"), 2, 2)
        self.cbo_semester = QComboBox()
        self.cbo_semester.addItems(["Học kỳ 1", "Học kỳ 2", "Cả năm"])
        form_info.addWidget(self.cbo_semester, 2, 3)

        # Thời gian làm bài & Tổng điểm
        form_info.addWidget(QLabel("Thời gian làm bài:"), 3, 0)
        dur_box = QHBoxLayout()
        self.spin_duration = QSpinBox()
        self.spin_duration.setRange(5, 180)
        self.spin_duration.setValue(45)
        self.spin_duration.setSuffix(" phút")
        dur_box.addWidget(self.spin_duration)
        form_info.addLayout(dur_box, 3, 1)

        form_info.addWidget(QLabel("Tổng điểm chuẩn:"), 3, 2)
        self.spin_total_marks = QDoubleSpinBox()
        self.spin_total_marks.setRange(1.0, 100.0)
        self.spin_total_marks.setValue(10.0)
        self.spin_total_marks.setSuffix(" điểm")
        form_info.addWidget(self.spin_total_marks, 3, 3)

        # Lớp học áp dụng
        form_info.addWidget(QLabel("Áp dụng cho Lớp:"), 4, 0)
        self.cbo_class = QComboBox()
        self.cbo_class.addItem("— Dùng chung / Không gán cố định —", None)
        classes = ClassService.get_all_classes()
        for c in classes:
            self.cbo_class.addItem(f"{c.get('class_name', '')} (Khối {c.get('grade_level', '')})", c["id"])
        form_info.addWidget(self.cbo_class, 4, 1)

        # Chủ đề & Bộ sách
        form_info.addWidget(QLabel("Bộ sách / Unit:"), 4, 2)
        self.txt_textbook = QLineEdit()
        self.txt_textbook.setPlaceholderText("VD: Global Success - Unit 1, 2, 3")
        form_info.addWidget(self.txt_textbook, 4, 3)

        # Chủ đề kiến thức
        form_info.addWidget(QLabel("Chủ đề kiến thức:"), 5, 0)
        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("VD: Tenses, Modals, Conditionals...")
        form_info.addWidget(self.txt_topic, 5, 1, 1, 3)

        # Ghi chú
        form_info.addWidget(QLabel("Ghi chú đề thi:"), 6, 0)
        self.txt_notes = QTextEdit()
        self.txt_notes.setPlaceholderText("Ghi chú nội bộ hoặc hướng dẫn dành cho giám thị...")
        self.txt_notes.setFixedHeight(65)
        form_info.addWidget(self.txt_notes, 6, 1, 1, 3)

        self.tabs.addTab(tab_info, "1. Thông tin chung")

        # ── Tab 2: Phân bổ tự động theo Ma trận đề ──
        tab_matrix = QWidget()
        vbox_mat = QVBoxLayout(tab_matrix)
        vbox_mat.setContentsMargins(15, 15, 15, 15)
        vbox_mat.setSpacing(12)

        desc_mat = QLabel("Thiết lập tỉ lệ phân bổ câu hỏi theo 4 mức độ nhận thức (chuẩn Bộ GD&ĐT). Hệ thống sẽ tự động bốc câu hỏi từ Ngân hàng câu hỏi khớp với ma trận:")
        desc_mat.setWordWrap(True)
        desc_mat.setStyleSheet("color: #555; font-size: 12px;")
        vbox_mat.addWidget(desc_mat)

        card_mat = QFrame()
        card_mat.setStyleSheet("QFrame { background: #fdfdfd; border: 1px solid #e0e0e0; border-radius: 6px; padding: 12px; }")
        grid_mat = QGridLayout(card_mat)
        grid_mat.setSpacing(10)

        grid_mat.addWidget(QLabel("<b>Tổng số câu hỏi mong muốn:</b>"), 0, 0)
        self.spin_num_q = QSpinBox()
        self.spin_num_q.setRange(5, 100)
        self.spin_num_q.setValue(25)
        self.spin_num_q.setSuffix(" câu")
        grid_mat.addWidget(self.spin_num_q, 0, 1)

        # 4 mức độ nhận thức
        grid_mat.addWidget(QLabel("Nhận biết (Recognition):"), 1, 0)
        self.spin_mat_rec = QSpinBox()
        self.spin_mat_rec.setRange(0, 100)
        self.spin_mat_rec.setValue(40)
        self.spin_mat_rec.setSuffix(" %")
        grid_mat.addWidget(self.spin_mat_rec, 1, 1)

        grid_mat.addWidget(QLabel("Thông hiểu (Comprehension):"), 1, 2)
        self.spin_mat_comp = QSpinBox()
        self.spin_mat_comp.setRange(0, 100)
        self.spin_mat_comp.setValue(30)
        self.spin_mat_comp.setSuffix(" %")
        grid_mat.addWidget(self.spin_mat_comp, 1, 3)

        grid_mat.addWidget(QLabel("Vận dụng (Application):"), 2, 0)
        self.spin_mat_app = QSpinBox()
        self.spin_mat_app.setRange(0, 100)
        self.spin_mat_app.setValue(20)
        self.spin_mat_app.setSuffix(" %")
        grid_mat.addWidget(self.spin_mat_app, 2, 1)

        grid_mat.addWidget(QLabel("Vận dụng cao (High Application):"), 2, 2)
        self.spin_mat_high = QSpinBox()
        self.spin_mat_high.setRange(0, 100)
        self.spin_mat_high.setValue(10)
        self.spin_mat_high.setSuffix(" %")
        grid_mat.addWidget(self.spin_mat_high, 2, 3)

        vbox_mat.addWidget(card_mat)

        btn_run_matrix = QPushButton("⚡ BỐC CÂU HỎI TỰ ĐỘNG THEO MA TRẬN NÀY")
        btn_run_matrix.setCursor(QCursor(Qt.PointingHandCursor))
        btn_run_matrix.setStyleSheet("padding: 10px 18px; background: #2e7d32; color: white; font-weight: bold; font-size: 13px; border-radius: 4px;")
        btn_run_matrix.clicked.connect(self._on_generate_by_matrix)
        vbox_mat.addWidget(btn_run_matrix)
        vbox_mat.addStretch()

        self.tabs.addTab(tab_matrix, "2. Ma trận đề tự động")

        # ── Tab 3: Danh sách câu hỏi trong đề & Biên tập ──
        tab_qs = QWidget()
        vbox_qs = QVBoxLayout(tab_qs)
        vbox_qs.setContentsMargins(12, 12, 12, 12)
        vbox_qs.setSpacing(8)

        # Toolbar biên tập câu hỏi
        bar_qs = QHBoxLayout()
        self.lbl_q_count = QLabel("Tổng số câu: 0 câu | Tổng điểm: 0.0đ")
        self.lbl_q_count.setStyleSheet("font-weight: bold; color: #1a237e;")
        bar_qs.addWidget(self.lbl_q_count)
        bar_qs.addStretch()

        btn_add_q = QPushButton("➕ Thêm từ Ngân hàng")
        btn_add_q.setStyleSheet("padding: 5px 12px; background: #1a237e; color: white; border-radius: 4px;")
        btn_add_q.clicked.connect(self._on_add_questions_from_bank)
        bar_qs.addWidget(btn_add_q)

        btn_remove_q = QPushButton("➖ Bớt câu")
        btn_remove_q.clicked.connect(self._on_remove_question)
        bar_qs.addWidget(btn_remove_q)

        btn_up = QPushButton("⬆ Lên")
        btn_up.clicked.connect(lambda: self._move_question(-1))
        bar_qs.addWidget(btn_up)

        btn_down = QPushButton("⬇ Xuống")
        btn_down.clicked.connect(lambda: self._move_question(1))
        bar_qs.addWidget(btn_down)

        btn_balance = QPushButton("⚖ Cân bằng điểm đều")
        btn_balance.setToolTip("Chia đều tổng điểm đề thi cho tất cả câu hỏi")
        btn_balance.clicked.connect(self._on_balance_points)
        bar_qs.addWidget(btn_balance)

        vbox_qs.addLayout(bar_qs)

        # Bảng câu hỏi trong đề
        self.table_qs = QTableWidget()
        self.table_qs.setColumnCount(8)
        self.table_qs.setHorizontalHeaderLabels(["STT", "Mã CH", "Nội dung câu hỏi", "Dạng bài", "Kỹ năng", "Nhận thức", "Đáp án", "Điểm số"])
        self.table_qs.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_qs.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_qs.verticalHeader().setVisible(False)
        self.table_qs.setAlternatingRowColors(True)

        hq = self.table_qs.horizontalHeader()
        hq.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(2, QHeaderView.Stretch)
        hq.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        hq.setSectionResizeMode(7, QHeaderView.ResizeToContents)

        vbox_qs.addWidget(self.table_qs)
        self.tabs.addTab(tab_qs, "3. Danh sách câu hỏi trong đề (*)")

        # ── Tab 4: Tiêu chí chấm tự luận (Rubric) ──
        tab_rubric = QWidget()
        vbox_rub = QVBoxLayout(tab_rubric)
        vbox_rub.setContentsMargins(15, 15, 15, 15)
        vbox_rub.setSpacing(10)

        lbl_rub = QLabel("Hướng dẫn chấm chi tiết & Thang điểm (Rubric) cho các câu hỏi tự luận, viết đoạn văn hoặc bài tập về câu:")
        lbl_rub.setWordWrap(True)
        lbl_rub.setStyleSheet("color: #555;")
        vbox_rub.addWidget(lbl_rub)

        self.txt_rubric = QTextEdit()
        self.txt_rubric.setPlaceholderText("VD:\n- Viết đúng ngữ pháp và cấu trúc câu: 0.5 điểm\n- Sử dụng từ vựng phong phú, đúng ngữ cảnh: 0.5 điểm\n- Đúng chính tả và dấu câu: 0.25 điểm...")
        vbox_rub.addWidget(self.txt_rubric)
        self.tabs.addTab(tab_rubric, "4. Tiêu chí chấm tự luận (Rubric)")

        main_layout.addWidget(self.tabs)

        # ── Nút lưu đề thi ──
        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(10)
        btn_bar.addStretch()

        btn_cancel = QPushButton("Hủy bỏ")
        btn_cancel.clicked.connect(self.reject)
        btn_cancel.setStyleSheet("padding: 8px 18px; border-radius: 4px; background: #e0e0e0;")

        btn_save = QPushButton("💾 Lưu Đề kiểm tra vào Hệ thống")
        btn_save.setStyleSheet("padding: 8px 24px; border-radius: 4px; background: #1a237e; color: white; font-weight: bold;")
        btn_save.clicked.connect(self._on_save_exam)

        btn_bar.addWidget(btn_cancel)
        btn_bar.addWidget(btn_save)
        main_layout.addLayout(btn_bar)

    def _auto_gen_code(self):
        g = self.cbo_grade.currentData() or 8
        t = self.cbo_type.currentData() or "45_min"
        self.txt_exam_code.setText(ExamService.generate_exam_code(g, t))

    def _apply_default_type(self):
        t = self.cbo_type.currentData()
        cfg = EXAM_TYPES.get(t, EXAM_TYPES["45_min"])
        self.spin_duration.setValue(cfg["duration"])
        self.spin_total_marks.setValue(cfg["default_points"])
        self.spin_num_q.setValue(cfg["default_questions"])

    def _on_grade_changed(self):
        if not self.is_edit:
            self._auto_gen_code()

    def _on_type_changed(self):
        if not self.is_edit:
            self._apply_default_type()
            self._auto_gen_code()

    def _fill_data(self):
        self.txt_title.setText(self.exam_data.get("title") or "")
        self.txt_exam_code.setText(self.exam_data.get("exam_code") or "")
        g = self.exam_data.get("grade_level", 8)
        idx_g = self.cbo_grade.findData(g)
        if idx_g >= 0: self.cbo_grade.setCurrentIndex(idx_g)

        t = self.exam_data.get("exam_type", "45_min")
        idx_t = self.cbo_type.findData(t)
        if idx_t >= 0: self.cbo_type.setCurrentIndex(idx_t)

        self.cbo_semester.setCurrentText(self.exam_data.get("semester") or "Học kỳ 1")
        self.spin_duration.setValue(int(self.exam_data.get("duration") or 45))
        self.spin_total_marks.setValue(float(self.exam_data.get("total_marks") or 10.0))

        cid = self.exam_data.get("class_id")
        idx_c = self.cbo_class.findData(cid)
        if idx_c >= 0: self.cbo_class.setCurrentIndex(idx_c)

        self.txt_textbook.setText(self.exam_data.get("textbook_name") or "")
        self.txt_topic.setText(self.exam_data.get("topic") or "")
        self.txt_notes.setPlainText(self.exam_data.get("notes") or "")
        self.txt_rubric.setPlainText(self.exam_data.get("rubric_guide") or "")

        self._refresh_questions_table()

    def _refresh_questions_table(self):
        self.table_qs.setRowCount(len(self.questions_list))
        total_pts = 0.0
        for row_idx, q in enumerate(self.questions_list):
            q["order_num"] = row_idx + 1
            pts = float(q.get("marks") or 1.0)
            total_pts += pts

            it_stt = QTableWidgetItem(str(row_idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)
            self.table_qs.setItem(row_idx, 0, it_stt)

            code = q.get("question_code") or f"CH{q.get('question_id', 0):04d}"
            it_code = QTableWidgetItem(code)
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_qs.setItem(row_idx, 1, it_code)

            txt = (q.get("question_text") or "").replace("\n", " ")
            if len(txt) > 85: txt = txt[:85] + "..."
            it_txt = QTableWidgetItem(txt)
            it_txt.setToolTip(q.get("question_text") or "")
            self.table_qs.setItem(row_idx, 2, it_txt)

            it_type = QTableWidgetItem(q.get("question_type") or "")
            it_type.setTextAlignment(Qt.AlignCenter)
            self.table_qs.setItem(row_idx, 3, it_type)

            it_sk = QTableWidgetItem(q.get("skill") or "")
            it_sk.setTextAlignment(Qt.AlignCenter)
            self.table_qs.setItem(row_idx, 4, it_sk)

            it_cog = QTableWidgetItem(q.get("cognitive_level") or "")
            it_cog.setTextAlignment(Qt.AlignCenter)
            self.table_qs.setItem(row_idx, 5, it_cog)

            it_ans = QTableWidgetItem(str(q.get("correct_answer") or ""))
            it_ans.setTextAlignment(Qt.AlignCenter)
            it_ans.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_ans.setForeground(QColor("#2e7d32"))
            self.table_qs.setItem(row_idx, 6, it_ans)

            # Spinbox cho điểm số từng câu
            spin_p = QDoubleSpinBox()
            spin_p.setRange(0.1, 20.0)
            spin_p.setSingleStep(0.25)
            spin_p.setValue(pts)
            spin_p.valueChanged.connect(lambda val, idx=row_idx: self._on_point_changed(idx, val))
            self.table_qs.setCellWidget(row_idx, 7, spin_p)

        self.lbl_q_count.setText(f"Tổng số: {len(self.questions_list)} câu | Tổng điểm: {total_pts:.2f}đ / {self.spin_total_marks.value():.2f}đ")

    def _on_point_changed(self, row_idx: int, val: float):
        if 0 <= row_idx < len(self.questions_list):
            self.questions_list[row_idx]["marks"] = val
            total_pts = sum(float(q.get("marks") or 1.0) for q in self.questions_list)
            self.lbl_q_count.setText(f"Tổng số: {len(self.questions_list)} câu | Tổng điểm: {total_pts:.2f}đ / {self.spin_total_marks.value():.2f}đ")

    def _on_balance_points(self):
        """Chia đều tổng điểm đề thi cho số lượng câu hỏi."""
        if not self.questions_list:
            return
        total = self.spin_total_marks.value()
        each = round(total / len(self.questions_list), 2)
        for q in self.questions_list:
            q["marks"] = each
        self._refresh_questions_table()

    def _on_generate_by_matrix(self):
        """Thực hiện bốc câu hỏi tự động theo ma trận đề."""
        total_q = self.spin_num_q.value()
        grade = self.cbo_grade.currentData() or 8
        cog_ratio = {
            "Nhận biết": self.spin_mat_rec.value(),
            "Thông hiểu": self.spin_mat_comp.value(),
            "Vận dụng": self.spin_mat_app.value(),
            "Vận dụng cao": self.spin_mat_high.value(),
        }

        # Check % sum
        if sum(cog_ratio.values()) != 100:
            QMessageBox.warning(self, "Lưu ý", "Tổng tỉ lệ 4 mức độ nhận thức nên bằng 100%. Hệ thống sẽ tự chuẩn hóa tỉ lệ.")

        q_ids = ExamService.generate_questions_by_matrix(
            grade_level=grade,
            total_questions=total_q,
            cognitive_ratio=cog_ratio,
        )

        if not q_ids:
            QMessageBox.warning(self, "Ngân hàng trống", "Không tìm thấy câu hỏi phù hợp trong Ngân hàng câu hỏi!")
            return

        # Lấy chi tiết từng câu hỏi
        new_q_list = []
        pts_per_q = round(self.spin_total_marks.value() / len(q_ids), 2)
        for qid in q_ids:
            q_info = QuestionBankService.get_question_by_id(qid)
            if q_info:
                q_info["marks"] = pts_per_q
                q_info["question_id"] = qid
                new_q_list.append(q_info)

        self.questions_list = new_q_list
        self._refresh_questions_table()
        self.tabs.setCurrentIndex(2)  # Chuyển sang tab danh sách câu hỏi
        QMessageBox.information(self, "Thành công", f"Đã phân bổ tự động thành công {len(new_q_list)} câu hỏi theo ma trận đề!")

    def _on_add_questions_from_bank(self):
        exclude = [q.get("question_id") or q.get("id") for q in self.questions_list]
        dlg = QuestionSelectorDialog(self, grade_level=self.cbo_grade.currentData(), exclude_ids=exclude)
        if dlg.exec() == QDialog.Accepted and dlg.selected_questions:
            pts_default = round(self.spin_total_marks.value() / max(1, len(self.questions_list) + len(dlg.selected_questions)), 2)
            for q in dlg.selected_questions:
                q["marks"] = pts_default
                q["question_id"] = q["id"]
                self.questions_list.append(q)
            self._refresh_questions_table()

    def _on_remove_question(self):
        row = self.table_qs.currentRow()
        if row < 0:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một câu hỏi để bớt khỏi đề.")
            return
        del self.questions_list[row]
        self._refresh_questions_table()

    def _move_question(self, direction: int):
        row = self.table_qs.currentRow()
        if row < 0:
            return
        new_row = row + direction
        if 0 <= new_row < len(self.questions_list):
            self.questions_list[row], self.questions_list[new_row] = self.questions_list[new_row], self.questions_list[row]
            self._refresh_questions_table()
            self.table_qs.selectRow(new_row)

    def _on_save_exam(self):
        title = self.txt_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Thiếu dữ liệu", "Vui lòng nhập Tiêu đề bài kiểm tra.")
            self.txt_title.setFocus()
            return

        if not self.questions_list:
            QMessageBox.warning(self, "Thiếu dữ liệu", "Đề kiểm tra phải có ít nhất 1 câu hỏi.")
            self.tabs.setCurrentIndex(2)
            return

        # Cập nhật điểm từ widget
        for r in range(self.table_qs.rowCount()):
            w = self.table_qs.cellWidget(r, 7)
            if isinstance(w, QDoubleSpinBox):
                self.questions_list[r]["marks"] = w.value()

        matrix_config = {
            "Nhận biết": self.spin_mat_rec.value(),
            "Thông hiểu": self.spin_mat_comp.value(),
            "Vận dụng": self.spin_mat_app.value(),
            "Vận dụng cao": self.spin_mat_high.value(),
        }

        exam_data = {
            "title": title,
            "exam_code": self.txt_exam_code.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "exam_type": self.cbo_type.currentData(),
            "semester": self.cbo_semester.currentText(),
            "duration": self.spin_duration.value(),
            "total_marks": self.spin_total_marks.value(),
            "class_id": self.cbo_class.currentData(),
            "textbook_name": self.txt_textbook.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "matrix_json": matrix_config,
            "notes": self.txt_notes.toPlainText().strip(),
            "rubric_guide": self.txt_rubric.toPlainText().strip(),
            "status": "Chính thức",
        }

        try:
            if self.is_edit:
                ExamService.update_exam(self.exam_id, exam_data, self.questions_list)
                QMessageBox.information(self, "Thành công", "Đã cập nhật bài kiểm tra thành công!")
            else:
                new_id = ExamService.create_exam(exam_data, self.questions_list)
                QMessageBox.information(self, "Thành công", f"Đã tạo bài kiểm tra mới thành công! (ID: {new_id})")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi lưu đề thi", f"Không thể lưu đề kiểm tra:\n{str(e)}")


# ────────────────────────────────────────────────────────────
# HỘP THOẠI TRỘN ĐỀ & TẠO NHIỀU MÃ ĐỀ (SHUFFLE DIALOG)
# ────────────────────────────────────────────────────────────

class ShuffleVariantsDialog(QDialog):
    """Hộp thoại trộn đề thi tạo nhiều mã đề (bảo toàn đáp án đúng)."""

    def __init__(self, parent=None, exam_id: int = None):
        super().__init__(parent)
        self.exam_id = exam_id
        self.exam = ExamService.get_exam_by_id(exam_id)
        self.setWindowTitle(f"Trộn đề & Tạo mã đề thi - «{self.exam.get('title')}»")
        self.setMinimumSize(540, 380)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        lbl_desc = QLabel("Hệ thống sẽ xáo trộn thứ tự câu hỏi và phương án để tạo các mã đề thi khác nhau. Đáp án đúng được tự động cập nhật khớp chuẩn xác 100%:")
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #444; font-size: 12px;")
        layout.addWidget(lbl_desc)

        card = QFrame()
        card.setStyleSheet("QFrame { background: white; border: 1px solid #c5cae9; border-radius: 6px; padding: 12px; }")
        grid = QGridLayout(card)
        grid.setSpacing(12)

        grid.addWidget(QLabel("Số lượng mã đề cần tạo:"), 0, 0)
        self.spin_num = QSpinBox()
        self.spin_num.setRange(1, 8)
        self.spin_num.setValue(4)
        self.spin_num.valueChanged.connect(self._on_num_changed)
        grid.addWidget(self.spin_num, 0, 1)

        grid.addWidget(QLabel("Các mã đề (phân cách bằng dấu phẩy):"), 1, 0)
        self.txt_codes = QLineEdit()
        self.txt_codes.setText("101, 102, 103, 104")
        grid.addWidget(self.txt_codes, 1, 1)

        self.chk_shuffle_q = QCheckBox("Trộn ngẫu nhiên thứ tự câu hỏi")
        self.chk_shuffle_q.setChecked(True)
        grid.addWidget(self.chk_shuffle_q, 2, 0, 1, 2)

        self.chk_shuffle_opts = QCheckBox("Trộn ngẫu nhiên thứ tự các phương án A, B, C, D (Trắc nghiệm)")
        self.chk_shuffle_opts.setChecked(True)
        grid.addWidget(self.chk_shuffle_opts, 3, 0, 1, 2)

        layout.addWidget(card)

        # Trạng thái mã đề hiện có
        existing_vars = ExamService.get_variants(self.exam_id)
        if existing_vars:
            v_codes = ", ".join([v["variant_code"] for v in existing_vars])
            lbl_cur = QLabel(f"ℹ️ Đề thi hiện đã có {len(existing_vars)} mã đề: <b>{v_codes}</b> (Trộn lại sẽ ghi đè).")
            lbl_cur.setStyleSheet("color: #1565c0; font-size: 11px;")
            layout.addWidget(lbl_cur)

        layout.addStretch()

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_run = QPushButton("🔀 Thực hiện trộn đề")
        btn_run.setStyleSheet("padding: 8px 20px; background: #673ab7; color: white; font-weight: bold; border-radius: 4px;")
        btn_run.clicked.connect(self._on_shuffle)
        btn_box.addWidget(btn_run)

        layout.addLayout(btn_box)

    def _on_num_changed(self, n: int):
        base = 100
        codes = [str(base + i + 1) for i in range(n)]
        self.txt_codes.setText(", ".join(codes))

    def _on_shuffle(self):
        codes = [c.strip() for c in self.txt_codes.text().split(",") if c.strip()]
        if not codes:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập ít nhất một mã đề.")
            return

        try:
            vars_res = ExamService.generate_variants(
                exam_id=self.exam_id,
                num_variants=len(codes),
                variant_codes=codes,
                shuffle_questions=self.chk_shuffle_q.isChecked(),
                shuffle_options=self.chk_shuffle_opts.isChecked(),
            )
            QMessageBox.information(self, "Thành công", f"Đã trộn và tạo thành công {len(vars_res)} mã đề: {', '.join(codes)}!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi trộn đề", f"Không thể trộn mã đề:\n{str(e)}")


# ────────────────────────────────────────────────────────────
# HỘP THOẠI XUẤT ĐỀ THI, ĐÁP ÁN (WORD / PDF)
# ────────────────────────────────────────────────────────────

class ExamExportDialog(QDialog):
    """Hộp thoại xuất đề thi sang Word và PDF theo chuẩn Bộ GD&ĐT."""

    def __init__(self, parent=None, exam_id: int = None):
        super().__init__(parent)
        self.exam_id = exam_id
        self.exam = ExamService.get_exam_by_id(exam_id)
        self.variants = ExamService.get_variants(exam_id)
        self.setWindowTitle("Xuất Đề thi & Đáp án sang Word / PDF")
        self.setMinimumSize(540, 360)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        card = QFrame()
        card.setStyleSheet("QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 6px; padding: 12px; }")
        grid = QGridLayout(card)
        grid.setSpacing(10)

        # Chọn mã đề
        grid.addWidget(QLabel("Chọn mã đề cần xuất:"), 0, 0)
        self.cbo_var = QComboBox()
        self.cbo_var.addItem("Đề gốc (Thứ tự gốc ban đầu)", None)
        for v in self.variants:
            self.cbo_var.addItem(f"Mã đề {v['variant_code']} ({v.get('question_count', 0)} câu)", v["id"])
        grid.addWidget(self.cbo_var, 0, 1)

        # Chế độ xuất
        grid.addWidget(QLabel("Nội dung xuất:"), 1, 0)
        self.cbo_mode = QComboBox()
        self.cbo_mode.addItem("📄 Đề thi cho học sinh (Student Test Paper)", "exam")
        self.cbo_mode.addItem("🔑 Bảng đáp án & Hướng dẫn chấm (Answer Key)", "key")
        self.cbo_mode.addItem("📑 Đề thi kèm Lời giải chi tiết (Teacher Edition)", "full")
        grid.addWidget(self.cbo_mode, 1, 1)

        # Định dạng xuất
        grid.addWidget(QLabel("Định dạng file:"), 2, 0)
        fmt_box = QHBoxLayout()
        self.rad_docx = QRadioButton("Microsoft Word (.docx)")
        self.rad_docx.setChecked(True)
        self.rad_pdf = QRadioButton("Adobe PDF (.pdf)")
        fmt_box.addWidget(self.rad_docx)
        fmt_box.addWidget(self.rad_pdf)
        grid.addLayout(fmt_box, 2, 1)

        layout.addWidget(card)
        layout.addStretch()

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Đóng")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_export = QPushButton("📤 Xuất file ngay")
        btn_export.setStyleSheet("padding: 8px 20px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        btn_export.clicked.connect(self._on_export)
        btn_box.addWidget(btn_export)

        layout.addLayout(btn_box)

    def _on_export(self):
        var_id = self.cbo_var.currentData()
        mode = self.cbo_mode.currentData()
        is_word = self.rad_docx.isChecked()

        ext = ".docx" if is_word else ".pdf"
        filter_str = "Word Files (*.docx)" if is_word else "PDF Files (*.pdf)"

        code_suffix = "goc" if not var_id else "made"
        default_name = f"De_Kiem_Tra_{self.exam.get('exam_code')}_{mode}{ext}"

        filepath, _ = QFileDialog.getSaveFileName(self, "Lưu file đề thi", default_name, filter_str)
        if not filepath:
            return

        try:
            if is_word:
                out = ExamService.export_to_word(self.exam_id, variant_id=var_id, filepath=filepath, mode=mode)
            else:
                out = ExamService.export_to_pdf(self.exam_id, variant_id=var_id, filepath=filepath, mode=mode)

            QMessageBox.information(self, "Thành công", f"Đã xuất file thành công tại:\n{out}")
            # Mở file
            try:
                QDesktopServices.openUrl(QUrl.fromLocalFile(out))
            except Exception:
                pass
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất file", f"Không thể xuất file đề thi:\n{str(e)}")


# ────────────────────────────────────────────────────────────
# HỘP THOẠI CHẤM ĐIỂM BÀI KIỂM TRA (GRADING DIALOG)
# ────────────────────────────────────────────────────────────

class ExamGradingDialog(QDialog):
    """Hộp thoại chấm điểm bài kiểm tra: Chấm tự động trắc nghiệm & thủ công tự luận."""

    def __init__(self, parent=None, exam_id: int = None):
        super().__init__(parent)
        self.exam_id = exam_id
        self.exam = ExamService.get_exam_by_id(exam_id)
        self.variants = ExamService.get_variants(exam_id)
        self.setWindowTitle(f"Chấm điểm bài kiểm tra - «{self.exam.get('title')}»")
        self.setMinimumSize(880, 620)
        self.setModal(True)
        self._setup_ui()
        self.load_submissions()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        # Tab 1: Danh sách bài đã chấm / Tab 2: Chấm bài mới
        self.tabs = QTabWidget()

        # Tab Danh sách
        tab_list = QWidget()
        vbox_list = QVBoxLayout(tab_list)
        vbox_list.setContentsMargins(10, 10, 10, 10)

        self.table_sub = QTableWidget()
        self.table_sub.setColumnCount(8)
        self.table_sub.setHorizontalHeaderLabels(["STT", "Mã HS", "Họ và tên", "Lớp", "Mã đề", "Điểm trắc nghiệm", "Điểm tự luận", "Tổng điểm"])
        self.table_sub.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_sub.setAlternatingRowColors(True)
        self.table_sub.verticalHeader().setVisible(False)

        hs = self.table_sub.horizontalHeader()
        hs.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(2, QHeaderView.Stretch)
        hs.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        hs.setSectionResizeMode(7, QHeaderView.ResizeToContents)

        vbox_list.addWidget(self.table_sub)
        self.tabs.addTab(tab_list, "📋 Danh sách bài đã chấm")

        # Tab Chấm bài học sinh
        tab_grade = QWidget()
        vbox_gr = QVBoxLayout(tab_grade)
        vbox_gr.setContentsMargins(12, 12, 12, 12)
        vbox_gr.setSpacing(10)

        top_form = QHBoxLayout()
        top_form.addWidget(QLabel("Chọn học sinh (*):"))
        self.cbo_student = QComboBox()
        self._load_students()
        top_form.addWidget(self.cbo_student)

        top_form.addWidget(QLabel("Mã đề thi (*):"))
        self.cbo_variant = QComboBox()
        self.cbo_variant.addItem("Đề gốc", None)
        for v in self.variants:
            self.cbo_variant.addItem(f"Mã đề {v['variant_code']}", v["id"])
        self.cbo_variant.currentIndexChanged.connect(self._load_grading_grid)
        top_form.addWidget(self.cbo_variant)

        vbox_gr.addLayout(top_form)

        # Lưới nhập đáp án
        self.table_inputs = QTableWidget()
        self.table_inputs.setColumnCount(6)
        self.table_inputs.setHorizontalHeaderLabels(["Câu", "Nội dung câu hỏi", "Đáp án chuẩn", "Bài làm của học sinh", "Điểm câu", "Kết quả"])
        self.table_inputs.verticalHeader().setVisible(False)

        hi = self.table_inputs.horizontalHeader()
        hi.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(1, QHeaderView.Stretch)
        hi.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        vbox_gr.addWidget(self.table_inputs)

        # Bottom result
        bot_box = QHBoxLayout()
        self.lbl_score_preview = QLabel("Tổng điểm: — / 10.0đ")
        self.lbl_score_preview.setStyleSheet("font-size: 14px; font-weight: bold; color: #1a237e;")
        bot_box.addWidget(self.lbl_score_preview)
        bot_box.addStretch()

        btn_auto_calc = QPushButton("⚡ Chấm điểm ngay")
        btn_auto_calc.setStyleSheet("padding: 7px 16px; background: #3949ab; color: white; font-weight: bold; border-radius: 4px;")
        btn_auto_calc.clicked.connect(self._on_auto_grade)
        bot_box.addWidget(btn_auto_calc)

        btn_save_grade = QPushButton("💾 Lưu kết quả bài thi")
        btn_save_grade.setStyleSheet("padding: 7px 20px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        btn_save_grade.clicked.connect(self._on_save_grade)
        bot_box.addWidget(btn_save_grade)

        vbox_gr.addLayout(bot_box)
        self.tabs.addTab(tab_grade, "✏️ Nhập bài & Chấm điểm")

        layout.addWidget(self.tabs)
        self._load_grading_grid()

    def _load_students(self):
        class_id = self.exam.get("class_id")
        if class_id:
            students = ClassService.get_students_in_class(class_id)
        else:
            students = StudentService.get_all_students()
        for s in students:
            self.cbo_student.addItem(f"{s['full_name']} ({s.get('student_code', '')})", s.get("student_id") or s["id"])

    def load_submissions(self):
        subs = ExamService.get_exam_submissions(self.exam_id)
        self.table_sub.setRowCount(len(subs))
        for r_idx, s in enumerate(subs):
            self.table_sub.setItem(r_idx, 0, QTableWidgetItem(str(r_idx + 1)))
            self.table_sub.setItem(r_idx, 1, QTableWidgetItem(s.get("student_code") or ""))
            self.table_sub.setItem(r_idx, 2, QTableWidgetItem(s.get("student_name") or ""))
            self.table_sub.setItem(r_idx, 3, QTableWidgetItem(s.get("class_name") or "—"))
            self.table_sub.setItem(r_idx, 4, QTableWidgetItem(s.get("variant_code") or "Gốc"))
            self.table_sub.setItem(r_idx, 5, QTableWidgetItem(f"{s.get('objective_score', 0):g}đ"))
            self.table_sub.setItem(r_idx, 6, QTableWidgetItem(f"{s.get('essay_score', 0):g}đ"))

            it_tot = QTableWidgetItem(f"{s.get('score', 0):g}đ")
            it_tot.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_tot.setForeground(QColor("#1a237e"))
            self.table_sub.setItem(r_idx, 7, it_tot)

    def _load_grading_grid(self):
        var_id = self.cbo_variant.currentData()
        if var_id:
            qs = ExamService.get_variant_questions(var_id)
        else:
            qs = ExamService.get_exam_questions(self.exam_id)

        self.cur_grading_questions = qs
        self.table_inputs.setRowCount(len(qs))

        for r_idx, q in enumerate(qs):
            it_c = QTableWidgetItem(str(q["order_num"]))
            it_c.setTextAlignment(Qt.AlignCenter)
            self.table_inputs.setItem(r_idx, 0, it_c)

            txt = (q.get("question_text") or "").replace("\n", " ")
            if len(txt) > 70: txt = txt[:70] + "..."
            self.table_inputs.setItem(r_idx, 1, QTableWidgetItem(txt))

            it_ca = QTableWidgetItem(str(q.get("correct_answer") or ""))
            it_ca.setTextAlignment(Qt.AlignCenter)
            it_ca.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_inputs.setItem(r_idx, 2, it_ca)

            # Ô nhập bài làm của học sinh
            txt_in = QLineEdit()
            txt_in.setPlaceholderText("VD: A hoặc since...")
            txt_in.setStyleSheet("padding: 2px 4px; font-weight: bold;")
            self.table_inputs.setCellWidget(r_idx, 3, txt_in)

            # Điểm câu
            pts = q.get("marks", 1.0)
            it_pts = QTableWidgetItem(f"{pts:g}đ")
            it_pts.setTextAlignment(Qt.AlignCenter)
            self.table_inputs.setItem(r_idx, 4, it_pts)

            it_res = QTableWidgetItem("—")
            it_res.setTextAlignment(Qt.AlignCenter)
            self.table_inputs.setItem(r_idx, 5, it_res)

    def _on_auto_grade(self):
        answers = {}
        essay_scores = {}
        for r in range(self.table_inputs.rowCount()):
            ord_num = str(r + 1)
            w = self.table_inputs.cellWidget(r, 3)
            if isinstance(w, QLineEdit):
                ans = w.text().strip()
                answers[ord_num] = ans
                # Kiểm tra đúng sai
                q = self.cur_grading_questions[r]
                ca = str(q.get("correct_answer") or "").strip()
                pts = float(q.get("marks") or 1.0)
                it_res = self.table_inputs.item(r, 5)

                if q.get("question_type") == "writing":
                    # Tự luận -> mặc định lấy điểm giáo viên cho
                    try:
                        pts_awarded = float(ans)
                    except ValueError:
                        pts_awarded = pts if ans else 0.0
                    essay_scores[ord_num] = pts_awarded
                    it_res.setText(f"+{pts_awarded:g}đ")
                    it_res.setForeground(QColor("#2e7d32"))
                else:
                    if ans.upper() == ca.upper():
                        it_res.setText(f"✓ Đúng (+{pts:g}đ)")
                        it_res.setForeground(QColor("#2e7d32"))
                    else:
                        it_res.setText("✗ Sai (0đ)")
                        it_res.setForeground(QColor("#d32f2f"))

        stu_id = self.cbo_student.currentData()
        if not stu_id:
            return

        res = ExamService.grade_submission(
            exam_id=self.exam_id,
            student_id=stu_id,
            variant_id=self.cbo_variant.currentData(),
            answers=answers,
            essay_scores=essay_scores,
        )

        self.lbl_score_preview.setText(f"Tổng điểm: {res['total_score']} / {self.exam.get('total_marks', 10.0)}đ (TN: {res['objective_score']}đ | TL: {res['essay_score']}đ)")
        return res

    def _on_save_grade(self):
        res = self._on_auto_grade()
        if res:
            QMessageBox.information(self, "Thành công", f"Đã lưu kết quả bài thi! Điểm tổng kết: {res['total_score']} điểm.")
            self.load_submissions()
            self.tabs.setCurrentIndex(0)


# ────────────────────────────────────────────────────────────
# TRANG CHÍNH: QUẢN LÝ ĐỀ KIỂM TRA (EXAMS PAGE)
# ────────────────────────────────────────────────────────────

class ExamsPage(QWidget):
    """Trang Quản lý Đề kiểm tra & Đánh giá kết quả học tập."""

    PAGE_TITLE = "Kiểm tra"
    PAGE_SUBTITLE = "Tạo đề theo khối 6–12 • Ma trận đề tự động • Trộn mã đề • Chấm thi • Xuất Word & PDF"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_exams()

    def load_data(self):
        self.load_exams()

    def refresh(self):
        self.load_exams()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(14)

        # ── Header ──
        header_box = QHBoxLayout()
        header_left = QVBoxLayout()
        header_left.setSpacing(2)

        lbl_title = QLabel("QUẢN LÝ ĐỀ KIỂM TRA & ĐÁNH GIÁ")
        lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1a237e;")
        lbl_sub = QLabel(self.PAGE_SUBTITLE)
        lbl_sub.setStyleSheet("font-size: 12px; color: #666;")

        header_left.addWidget(lbl_title)
        header_left.addWidget(lbl_sub)
        header_box.addLayout(header_left)
        header_box.addStretch()

        self.lbl_stats = QLabel("Đang tải dữ liệu...")
        self.lbl_stats.setStyleSheet("""
            background: white;
            border: 1px solid #c5cae9;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #1a237e;
            font-weight: bold;
        """)
        header_box.addWidget(self.lbl_stats)
        main_layout.addLayout(header_box)

        # ── Bộ lọc ──
        filter_card = QFrame()
        filter_card.setStyleSheet("QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 6px; }")
        fl = QHBoxLayout(filter_card)
        fl.setContentsMargins(12, 10, 12, 10)
        fl.setSpacing(8)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên đề, mã đề, chủ đề...")
        self.txt_search.returnPressed.connect(self.load_exams)
        fl.addWidget(self.txt_search)

        self.cbo_filter_grade = QComboBox()
        self.cbo_filter_grade.addItem("Tất cả các khối", "")
        for g in range(6, 13):
            self.cbo_filter_grade.addItem(f"Khối {g}", str(g))
        self.cbo_filter_grade.currentIndexChanged.connect(self.load_exams)
        fl.addWidget(self.cbo_filter_grade)

        self.cbo_filter_type = QComboBox()
        self.cbo_filter_type.addItem("Tất cả loại đề", "")
        for k, v in EXAM_TYPES.items():
            self.cbo_filter_type.addItem(v["name"], k)
        self.cbo_filter_type.currentIndexChanged.connect(self.load_exams)
        fl.addWidget(self.cbo_filter_type)

        btn_find = QPushButton("Tìm")
        btn_find.setStyleSheet("padding: 5px 12px; background: #3949ab; color: white; border-radius: 4px;")
        btn_find.clicked.connect(self.load_exams)
        fl.addWidget(btn_find)

        btn_reset = QPushButton("Đặt lại")
        btn_reset.clicked.connect(self._reset_filters)
        fl.addWidget(btn_reset)

        main_layout.addWidget(filter_card)

        # ── Action Bar: Tạo đề, Trộn đề, Chấm thi ──
        act_bar = QHBoxLayout()
        act_bar.setSpacing(8)

        self.btn_create = QPushButton("➕ Tạo đề kiểm tra mới")
        self.btn_create.setStyleSheet("padding: 7px 18px; background: #1a237e; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_create.clicked.connect(self._on_create_exam)
        act_bar.addWidget(self.btn_create)

        self.btn_shuffle = QPushButton("🔀 Trộn mã đề")
        self.btn_shuffle.setStyleSheet("padding: 7px 14px; background: #673ab7; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_shuffle.clicked.connect(self._on_shuffle_variants)
        act_bar.addWidget(self.btn_shuffle)

        self.btn_grade = QPushButton("📝 Chấm điểm bài thi")
        self.btn_grade.setStyleSheet("padding: 7px 14px; background: #0288d1; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_grade.clicked.connect(self._on_grade_exam)
        act_bar.addWidget(self.btn_grade)

        self.btn_export = QPushButton("📤 Xuất Word / PDF")
        self.btn_export.setStyleSheet("padding: 7px 14px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_export.clicked.connect(self._on_export_exam)
        act_bar.addWidget(self.btn_export)

        act_bar.addStretch()

        btn_refresh = QPushButton("🔄 Làm mới")
        btn_refresh.clicked.connect(self.load_exams)
        act_bar.addWidget(btn_refresh)

        main_layout.addLayout(act_bar)

        # ── Bảng danh sách đề thi ──
        self.table = QTableWidget()
        self.table.setColumnCount(11)
        self.table.setHorizontalHeaderLabels([
            "STT", "Mã đề", "Tên bài kiểm tra", "Khối",
            "Loại đề", "Thời gian", "Số câu", "Tổng điểm", "Mã đề con", "Đã nộp", "Lớp học"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.doubleClicked.connect(self._on_edit_exam)

        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(8, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(9, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(10, QHeaderView.ResizeToContents)

        main_layout.addWidget(self.table)

        # ── Bottom Bar ──
        bot_bar = QHBoxLayout()
        bot_bar.setSpacing(10)

        btn_edit = QPushButton("✏️ Sửa đề thi")
        btn_edit.clicked.connect(self._on_edit_exam)
        bot_bar.addWidget(btn_edit)

        bot_bar.addStretch()

        btn_del = QPushButton("🗑️ Xóa đề thi")
        btn_del.setStyleSheet("padding: 7px 14px; background: #d32f2f; color: white; border-radius: 4px;")
        btn_del.clicked.connect(self._on_delete_exam)
        bot_bar.addWidget(btn_del)

        main_layout.addLayout(bot_bar)

    def _reset_filters(self):
        self.txt_search.clear()
        self.cbo_filter_grade.setCurrentIndex(0)
        self.cbo_filter_type.setCurrentIndex(0)
        self.load_exams()

    def load_exams(self):
        q = self.txt_search.text().strip()
        gr = self.cbo_filter_grade.currentData()
        t = self.cbo_filter_type.currentData()

        exams = ExamService.get_all_exams(
            search_query=q,
            grade_filter=gr,
            type_filter=t,
        )

        self.table.setRowCount(len(exams))
        total_sub = 0

        for r_idx, e in enumerate(exams):
            eid = e["id"]
            total_sub += e.get("submission_count", 0)

            it_stt = QTableWidgetItem(str(r_idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)
            it_stt.setData(Qt.UserRole, eid)
            self.table.setItem(r_idx, 0, it_stt)

            it_code = QTableWidgetItem(e.get("exam_code") or f"DE{eid:04d}")
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_code.setForeground(QColor("#1a237e"))
            self.table.setItem(r_idx, 1, it_code)

            it_title = QTableWidgetItem(e.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table.setItem(r_idx, 2, it_title)

            it_gr = QTableWidgetItem(f"Lớp {e.get('grade_level')}" if e.get("grade_level") else "---")
            it_gr.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 3, it_gr)

            type_name = EXAM_TYPES.get(e.get("exam_type"), {}).get("name", e.get("exam_type", ""))
            it_tp = QTableWidgetItem(type_name)
            it_tp.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 4, it_tp)

            it_dur = QTableWidgetItem(f"{e.get('duration', 45)}'")
            it_dur.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 5, it_dur)

            it_qc = QTableWidgetItem(f"{e.get('question_count', 0)} câu")
            it_qc.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 6, it_qc)

            it_pts = QTableWidgetItem(f"{e.get('total_marks', 10.0):g}đ")
            it_pts.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 7, it_pts)

            var_cnt = e.get("variant_count", 0)
            it_vc = QTableWidgetItem(f"{var_cnt} mã" if var_cnt > 0 else "1 (Gốc)")
            it_vc.setTextAlignment(Qt.AlignCenter)
            if var_cnt > 1:
                it_vc.setForeground(QColor("#673ab7"))
                it_vc.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table.setItem(r_idx, 8, it_vc)

            sub_cnt = e.get("submission_count", 0)
            it_sub = QTableWidgetItem(f"{sub_cnt} bài" if sub_cnt > 0 else "—")
            it_sub.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 9, it_sub)

            it_cls = QTableWidgetItem(e.get("class_name") or "Dùng chung")
            it_cls.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r_idx, 10, it_cls)

        self.lbl_stats.setText(f"📊 Tổng: {len(exams)} đề kiểm tra | 📝 {total_sub} bài nộp đã chấm")

    def _get_selected_exam_id(self) -> int:
        r = self.table.currentRow()
        if r < 0:
            return None
        it = self.table.item(r, 0)
        return it.data(Qt.UserRole) if it else None

    def _on_create_exam(self):
        dlg = ExamWizardDialog(self)
        if dlg.exec() == QDialog.Accepted:
            self.load_exams()

    def _on_edit_exam(self):
        eid = self._get_selected_exam_id()
        if not eid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một bài kiểm tra để chỉnh sửa.")
            return
        dlg = ExamWizardDialog(self, exam_id=eid)
        if dlg.exec() == QDialog.Accepted:
            self.load_exams()

    def _on_shuffle_variants(self):
        eid = self._get_selected_exam_id()
        if not eid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn bài kiểm tra cần trộn mã đề.")
            return
        dlg = ShuffleVariantsDialog(self, exam_id=eid)
        if dlg.exec() == QDialog.Accepted:
            self.load_exams()

    def _on_grade_exam(self):
        eid = self._get_selected_exam_id()
        if not eid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn bài kiểm tra cần chấm thi.")
            return
        dlg = ExamGradingDialog(self, exam_id=eid)
        dlg.exec()
        self.load_exams()

    def _on_export_exam(self):
        eid = self._get_selected_exam_id()
        if not eid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn bài kiểm tra cần xuất.")
            return
        dlg = ExamExportDialog(self, exam_id=eid)
        dlg.exec()

    def _on_delete_exam(self):
        eid = self._get_selected_exam_id()
        if not eid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn bài kiểm tra cần xóa.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận xóa đề kiểm tra",
            "Bạn có chắc chắn muốn xóa bài kiểm tra này cùng toàn bộ các mã đề và kết quả chấm liên quan?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                ExamService.delete_exam(eid)
                QMessageBox.information(self, "Thành công", "Đã xóa bài kiểm tra.")
                self.load_exams()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xóa đề thi:\n{str(e)}")
