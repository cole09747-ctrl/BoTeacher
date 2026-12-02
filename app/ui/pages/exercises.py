"""Giao diện Phân hệ Tạo Bài tập Tiếng Anh (Exercises Page).

Hỗ trợ 10 dạng bài tập:
Multiple Choice, Fill in the Blanks, Matching, Sentence Rearrangement,
Verb Conjugation, Error Correction, Reading Comprehension,
Listening Comprehension, Sentence Transformation, Writing.

Bao gồm:
- Trình tạo và biên tập bài tập trực quan (không cần code)
- Chế độ Trình chiếu tương tác làm bài trên lớp (Live Presentation Mode)
- Chế độ Giáo viên xem đáp án & lời giải
- Chấm điểm tự động & chấm thủ công bài viết
- Ghi nhận kết quả vào hồ sơ học sinh
- Xuất đề thi ra Word và PDF
"""

import os
import json
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QFrame, QAbstractItemView, QMenu, QFileDialog, QTabWidget,
    QSpinBox, QDoubleSpinBox, QRadioButton, QButtonGroup,
    QScrollArea
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QCursor, QDesktopServices

from app.services.exercise_service import (
    ExerciseService, EXERCISE_TYPE_LABELS, ExerciseGradingHelper
)
from app.services.student_service import StudentService
from app.utils.audio import SharedAudioPlayer


class QuestionEditorDialog(QDialog):
    """Hộp thoại trực quan để giáo viên nhập hoặc sửa một câu hỏi."""

    def __init__(self, parent=None, question_type: str = "multiple_choice", q_data: dict = None):
        super().__init__(parent)
        self.question_type = question_type
        self.q_data = q_data or {}
        self.setWindowTitle("Biên tập câu hỏi bài tập")
        self.setMinimumSize(600, 480)
        self.setModal(True)
        self._setup_ui()
        if q_data:
            self._fill_data(q_data)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel(f"Biên tập câu hỏi: {EXERCISE_TYPE_LABELS.get(self.question_type, self.question_type)}")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        card = QFrame()
        card.setProperty("class", "card-panel")
        form = QFormLayout(card)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.cbo_type = QComboBox()
        for k, v in EXERCISE_TYPE_LABELS.items():
            if k != "mixed":
                self.cbo_type.addItem(v, k)
        idx = self.cbo_type.findData(self.question_type)
        if idx >= 0:
            self.cbo_type.setCurrentIndex(idx)
        self.cbo_type.currentIndexChanged.connect(self._on_type_changed)

        self.txt_qtext = QTextEdit()
        self.txt_qtext.setPlaceholderText("Nội dung câu hỏi...")
        self.txt_qtext.setFixedHeight(80)

        # Options input (cho Multiple choice / Matching)
        self.txt_options = QTextEdit()
        self.txt_options.setPlaceholderText("Các phương án lựa chọn (mỗi dòng một phương án: A. ..., B. ..., C. ..., D. ...)")
        self.txt_options.setFixedHeight(75)

        self.txt_answer = QLineEdit()
        self.txt_answer.setPlaceholderText("Đáp án chính xác (VD: A hoặc từ cần điền/sửa)...")

        self.txt_exp = QTextEdit()
        self.txt_exp.setPlaceholderText("Giải thích chi tiết vì sao chọn đáp án này...")
        self.txt_exp.setFixedHeight(60)

        self.spin_pts = QDoubleSpinBox()
        self.spin_pts.setRange(0.25, 20.0)
        self.spin_pts.setSingleStep(0.25)
        self.spin_pts.setValue(1.0)

        self.cbo_diff = QComboBox()
        self.cbo_diff.addItems(["Dễ", "Trung bình", "Khó", "Nâng cao"])
        self.cbo_diff.setCurrentText("Trung bình")

        form.addRow("Dạng câu hỏi:", self.cbo_type)
        form.addRow("Nội dung câu hỏi (*):", self.txt_qtext)
        form.addRow("Các lựa chọn (Options):", self.txt_options)
        form.addRow("Đáp án đúng (*):", self.txt_answer)
        form.addRow("Lời giải thích:", self.txt_exp)
        form.addRow("Điểm số câu:", self.spin_pts)
        form.addRow("Mức độ khó:", self.cbo_diff)

        layout.addWidget(card)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Xác nhận câu hỏi")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

        self._update_hint_for_type()

    def _on_type_changed(self):
        self.question_type = self.cbo_type.currentData()
        self._update_hint_for_type()

    def _update_hint_for_type(self):
        qt = self.question_type
        if qt == "multiple_choice":
            self.txt_options.setPlaceholderText("A. Option 1\nB. Option 2\nC. Option 3\nD. Option 4")
            self.txt_answer.setPlaceholderText("Ví dụ: A (hoặc nội dung đáp án A)")
        elif qt == "fill_blanks":
            self.txt_options.setPlaceholderText("(Không bắt buộc) Có thể nhập gợi ý từ nếu có")
            self.txt_answer.setPlaceholderText("Từ / cụm từ cần điền vào chỗ trống")
        elif qt == "matching":
            self.txt_options.setPlaceholderText("Cột A và Cột B:\n1. A dog - a. barks\n2. A cat - b. meows")
            self.txt_answer.setPlaceholderText("Ví dụ: 1-a, 2-b")
        elif qt == "rearrangement":
            self.txt_options.setPlaceholderText("Từ gợi ý xáo trộn: have / we / lived / five / for / here / years")
            self.txt_answer.setPlaceholderText("We have lived here for five years.")
        elif qt == "verb_conjugation":
            self.txt_options.setPlaceholderText("Động từ nguyên mẫu: (go), (finish)...")
            self.txt_answer.setPlaceholderText("has gone / went")
        elif qt == "error_correction":
            self.txt_options.setPlaceholderText("Câu chứa lỗi sai: She don't like playing soccer.")
            self.txt_answer.setPlaceholderText("don't -> doesn't (hoặc doesn't)")
        elif qt == "sentence_transformation":
            self.txt_options.setPlaceholderText("Từ bắt đầu gợi ý (nếu có): This is the first time...")
            self.txt_answer.setPlaceholderText("I have never eaten sushi before.")
        elif qt == "writing":
            self.txt_options.setPlaceholderText("Yêu cầu bài viết: Viết đoạn văn từ 80-100 từ...")
            self.txt_answer.setPlaceholderText("(Giáo viên chấm thủ công)")

    def _fill_data(self, data: dict):
        self.txt_qtext.setPlainText(data.get("question_text") or "")
        opts = data.get("parsed_options") or data.get("options")
        if isinstance(opts, list):
            self.txt_options.setPlainText("\n".join(str(x) for x in opts))
        elif isinstance(opts, str):
            self.txt_options.setPlainText(opts)

        self.txt_answer.setText(data.get("correct_answer") or "")
        self.txt_exp.setPlainText(data.get("explanation") or "")
        self.spin_pts.setValue(float(data.get("points") or 1.0))
        diff = data.get("difficulty") or "Trung bình"
        idx = self.cbo_diff.findText(diff)
        if idx >= 0:
            self.cbo_diff.setCurrentIndex(idx)

    def get_data(self) -> dict:
        opts_text = self.txt_options.toPlainText().strip()
        opts_list = [line.strip() for line in opts_text.splitlines() if line.strip()] if opts_text else []

        return {
            "question_type": self.cbo_type.currentData(),
            "question_text": self.txt_qtext.toPlainText().strip(),
            "options": opts_list,
            "parsed_options": opts_list,
            "correct_answer": self.txt_answer.text().strip(),
            "explanation": self.txt_exp.toPlainText().strip(),
            "points": self.spin_pts.value(),
            "difficulty": self.cbo_diff.currentText(),
        }

    def _on_save(self):
        data = self.get_data()
        if not data["question_text"]:
            QMessageBox.warning(self, "Lỗi", "Nội dung câu hỏi không được để trống!")
            return
        if not data["correct_answer"] and data["question_type"] != "writing":
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đáp án đúng cho câu hỏi!")
            return
        self.accept()


class ExerciseEditorDialog(QDialog):
    """Trình soạn bài tập hoàn chỉnh với danh sách câu hỏi động."""

    def __init__(self, parent=None, ex_data: dict = None):
        super().__init__(parent)
        self.ex_data = ex_data or {}
        self.is_edit = bool(ex_data and ex_data.get("id"))
        self.setWindowTitle("Chỉnh sửa bài tập" if self.is_edit else "Tạo bài tập mới")
        self.setMinimumSize(920, 680)
        self.setModal(True)
        self._questions = list(self.ex_data.get("questions", []))
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.ex_data)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        title = QLabel("✏️ Chỉnh sửa bài tập" if self.is_edit else "➕ Tạo bài tập tiếng Anh mới")
        title.setObjectName("dialog_title")
        main_layout.addWidget(title)

        # Thông tin chung bài tập
        info_card = QFrame()
        info_card.setProperty("class", "card-panel")
        form = QFormLayout(info_card)
        form.setContentsMargins(15, 12, 15, 12)
        form.setSpacing(8)
        form.setLabelAlignment(Qt.AlignRight)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Tiêu đề bài tập (*)...")

        row_meta = QHBoxLayout()
        self.cbo_type = QComboBox()
        for k, v in EXERCISE_TYPE_LABELS.items():
            self.cbo_type.addItem(v, k)

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Tất cả khối", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        self.cbo_diff = QComboBox()
        self.cbo_diff.addItems(["Dễ", "Trung bình", "Khó", "Nâng cao"])
        self.cbo_diff.setCurrentText("Trung bình")

        row_meta.addWidget(self.cbo_type, 2)
        row_meta.addWidget(self.cbo_grade, 1)
        row_meta.addWidget(self.cbo_diff, 1)

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Chủ đề (Environment, Tenses, Communication...)")

        self.txt_inst = QLineEdit()
        self.txt_inst.setPlaceholderText("Hướng dẫn làm bài cho học sinh...")

        form.addRow("Tiêu đề bài tập (*):", self.txt_title)
        form.addRow("Dạng bài & Khối:", row_meta)
        form.addRow("Chủ đề (Topic):", self.txt_topic)
        form.addRow("Hướng dẫn làm bài:", self.txt_inst)

        main_layout.addWidget(info_card)

        # Vùng câu hỏi
        q_header = QHBoxLayout()
        self.lbl_qcount = QLabel("Danh sách câu hỏi (0 câu - 0 điểm):")
        self.lbl_qcount.setStyleSheet("font-weight: bold; color: #1a237e; font-size: 13px;")
        q_header.addWidget(self.lbl_qcount)
        q_header.addStretch()

        btn_add_q = QPushButton("➕ Thêm câu hỏi")
        btn_add_q.setProperty("class", "btn-primary")
        btn_add_q.clicked.connect(self._on_add_question)
        q_header.addWidget(btn_add_q)

        btn_edit_q = QPushButton("✏️ Sửa câu")
        btn_edit_q.setProperty("class", "btn-secondary")
        btn_edit_q.clicked.connect(self._on_edit_question)
        q_header.addWidget(btn_edit_q)

        btn_del_q = QPushButton("🗑️ Xóa câu")
        btn_del_q.setProperty("class", "btn-danger")
        btn_del_q.clicked.connect(self._on_delete_question)
        q_header.addWidget(btn_del_q)

        main_layout.addLayout(q_header)

        self.table_q = QTableWidget()
        self.table_q.setColumnCount(6)
        self.table_q.setHorizontalHeaderLabels(["Câu số", "Dạng câu hỏi", "Nội dung câu hỏi", "Đáp án đúng", "Điểm", "Độ khó"])
        self.table_q.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_q.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_q.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_q.verticalHeader().setVisible(False)
        self.table_q.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_q.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_q.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table_q.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_q.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_q.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table_q.doubleClicked.connect(self._on_edit_question)
        main_layout.addWidget(self.table_q)

        # Footer
        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Lưu bài tập")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        main_layout.addLayout(footer)

        self._refresh_questions_table()

    def _fill_data(self, data: dict):
        self.txt_title.setText(data.get("title") or "")
        t = data.get("exercise_type") or "mixed"
        idx = self.cbo_type.findData(t)
        if idx >= 0:
            self.cbo_type.setCurrentIndex(idx)

        g = data.get("grade_level")
        if g:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == g:
                    self.cbo_grade.setCurrentIndex(i)
                    break

        d = data.get("difficulty") or "Trung bình"
        idx_d = self.cbo_diff.findText(d)
        if idx_d >= 0:
            self.cbo_diff.setCurrentIndex(idx_d)

        self.txt_topic.setText(data.get("topic") or "")
        self.txt_inst.setText(data.get("instructions") or "")

        self._questions = list(data.get("questions", []))
        self._refresh_questions_table()

    def _refresh_questions_table(self):
        self.table_q.setRowCount(len(self._questions))
        total_pts = 0.0

        for idx, q in enumerate(self._questions):
            pts = float(q.get("points") or 1.0)
            total_pts += pts

            it_num = QTableWidgetItem(f"Câu {idx + 1}")
            it_num.setTextAlignment(Qt.AlignCenter)

            q_type = q.get("question_type") or self.cbo_type.currentData()
            it_type = QTableWidgetItem(EXERCISE_TYPE_LABELS.get(q_type, q_type).split(" ")[0])
            it_type.setTextAlignment(Qt.AlignCenter)

            it_txt = QTableWidgetItem(q.get("question_text") or "")
            it_ans = QTableWidgetItem(q.get("correct_answer") or "")
            it_ans.setTextAlignment(Qt.AlignCenter)
            it_ans.setForeground(QColor("#2e7d32"))
            it_ans.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_pts = QTableWidgetItem(f"{pts} đ")
            it_pts.setTextAlignment(Qt.AlignCenter)

            it_diff = QTableWidgetItem(q.get("difficulty") or "Trung bình")
            it_diff.setTextAlignment(Qt.AlignCenter)

            self.table_q.setItem(idx, 0, it_num)
            self.table_q.setItem(idx, 1, it_type)
            self.table_q.setItem(idx, 2, it_txt)
            self.table_q.setItem(idx, 3, it_ans)
            self.table_q.setItem(idx, 4, it_pts)
            self.table_q.setItem(idx, 5, it_diff)

        self.lbl_qcount.setText(f"Danh sách câu hỏi: {len(self._questions)} câu  •  Tổng điểm: {round(total_pts, 2)} điểm")

    def _on_add_question(self):
        curr_type = self.cbo_type.currentData()
        if curr_type == "mixed":
            curr_type = "multiple_choice"
        dlg = QuestionEditorDialog(self, question_type=curr_type)
        if dlg.exec() == QDialog.Accepted:
            self._questions.append(dlg.get_data())
            self._refresh_questions_table()

    def _on_edit_question(self):
        row = self.table_q.currentRow()
        if row < 0 or row >= len(self._questions):
            QMessageBox.warning(self, "Chưa chọn câu", "Vui lòng chọn câu hỏi muốn chỉnh sửa.")
            return
        q = self._questions[row]
        dlg = QuestionEditorDialog(self, question_type=q.get("question_type", "multiple_choice"), q_data=q)
        if dlg.exec() == QDialog.Accepted:
            self._questions[row] = dlg.get_data()
            self._refresh_questions_table()

    def _on_delete_question(self):
        row = self.table_q.currentRow()
        if row < 0 or row >= len(self._questions):
            return
        del self._questions[row]
        self._refresh_questions_table()

    def get_data(self) -> tuple[dict, list[dict]]:
        ex = {
            "title": self.txt_title.text().strip(),
            "exercise_type": self.cbo_type.currentData(),
            "grade_level": self.cbo_grade.currentData(),
            "topic": self.txt_topic.text().strip(),
            "instructions": self.txt_inst.text().strip(),
            "difficulty": self.cbo_diff.currentText(),
            "status": "Hoàn thành",
        }
        return ex, self._questions

    def _on_save(self):
        ex_data, q_list = self.get_data()
        if not ex_data["title"]:
            QMessageBox.warning(self, "Lỗi", "Tiêu đề bài tập không được để trống!")
            return
        if not q_list:
            QMessageBox.warning(self, "Lỗi", "Vui lòng thêm ít nhất một câu hỏi vào bài tập!")
            return
        self.accept()


class LivePresentationDialog(QDialog):
    """Chế độ trình chiếu tương tác trên lớp cho học sinh làm bài trực tiếp."""

    def __init__(self, parent=None, exercise_id: int = None):
        super().__init__(parent)
        self.exercise_id = exercise_id
        self.ex = ExerciseService.get_exercise_by_id(exercise_id)
        self.questions = self.ex.get("questions", [])
        self.current_idx = 0
        self.setWindowTitle(f"Trình chiếu bài tập: {self.ex.get('title', '')}")
        self.setMinimumSize(960, 650)
        self.setModal(True)
        self._setup_ui()
        self._show_question(0)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(15)

        # Header bar
        header = QHBoxLayout()
        lbl_badge = QLabel("🖥️ CHẾ ĐỘ TRÌNH CHIẾU TƯƠNG TÁC TRÊN LỚP")
        lbl_badge.setStyleSheet("font-size: 13px; font-weight: bold; color: #1a237e; background-color: #E8EAF6; padding: 6px 12px; border-radius: 4px;")
        header.addWidget(lbl_badge)

        header.addStretch()

        self.lbl_progress = QLabel("Câu 1 / 10")
        self.lbl_progress.setStyleSheet("font-size: 14px; font-weight: bold; color: #546e7a;")
        header.addWidget(self.lbl_progress)
        layout.addLayout(header)

        # Question Presentation Card
        self.q_card = QFrame()
        self.q_card.setProperty("class", "card-panel")
        q_layout = QVBoxLayout(self.q_card)
        q_layout.setContentsMargins(25, 20, 25, 20)
        q_layout.setSpacing(15)

        self.lbl_qtitle = QLabel("")
        self.lbl_qtitle.setStyleSheet("font-size: 18px; font-weight: bold; color: #0d47a1;")
        self.lbl_qtitle.setWordWrap(True)
        q_layout.addWidget(self.lbl_qtitle)

        # Options Container
        self.opt_container = QVBoxLayout()
        self.opt_container.setSpacing(10)
        q_layout.addLayout(self.opt_container)

        # Answer input for free-text types
        self.txt_user_input = QLineEdit()
        self.txt_user_input.setStyleSheet("font-size: 16px; padding: 10px;")
        self.txt_user_input.setPlaceholderText("Nhập câu trả lời của học sinh tại đây...")
        q_layout.addWidget(self.txt_user_input)

        # Action test answer button
        ans_action_bar = QHBoxLayout()
        self.btn_check_answer = QPushButton("✅ Kiểm tra kết quả")
        self.btn_check_answer.setProperty("class", "btn-primary")
        self.btn_check_answer.setStyleSheet("font-size: 14px; padding: 8px 18px;")
        self.btn_check_answer.clicked.connect(self._on_check_answer)
        ans_action_bar.addWidget(self.btn_check_answer)

        self.btn_reveal_answer = QPushButton("👁️ Hiện đáp án & Lời giải")
        self.btn_reveal_answer.setProperty("class", "btn-secondary")
        self.btn_reveal_answer.setStyleSheet("font-size: 14px; padding: 8px 18px;")
        self.btn_reveal_answer.clicked.connect(self._toggle_reveal_answer)
        ans_action_bar.addWidget(self.btn_reveal_answer)

        ans_action_bar.addStretch()
        q_layout.addLayout(ans_action_bar)

        # Result Banner
        self.lbl_result_banner = QLabel("")
        self.lbl_result_banner.setStyleSheet("font-size: 15px; font-weight: bold; padding: 10px; border-radius: 6px;")
        self.lbl_result_banner.setVisible(False)
        q_layout.addWidget(self.lbl_result_banner)

        # Explanation box
        self.lbl_explanation = QLabel("")
        self.lbl_explanation.setStyleSheet("font-size: 14px; color: #37474f; background-color: #FAFAFA; border: 1px solid #ECEFF1; border-radius: 6px; padding: 10px;")
        self.lbl_explanation.setWordWrap(True)
        self.lbl_explanation.setVisible(False)
        q_layout.addWidget(self.lbl_explanation)

        layout.addWidget(self.q_card, 1)

        # Navigation Bar
        nav_bar = QHBoxLayout()
        self.btn_prev = QPushButton("◀️ Câu trước")
        self.btn_prev.setProperty("class", "btn-secondary")
        self.btn_prev.clicked.connect(self._on_prev)
        nav_bar.addWidget(self.btn_prev)

        nav_bar.addStretch()

        self.btn_next = QPushButton("Câu tiếp theo ▶️")
        self.btn_next.setProperty("class", "btn-secondary")
        self.btn_next.clicked.connect(self._on_next)
        nav_bar.addWidget(self.btn_next)

        btn_close = QPushButton("Thoát trình chiếu")
        btn_close.setProperty("class", "btn-danger")
        btn_close.clicked.connect(self.accept)
        nav_bar.addWidget(btn_close)

        layout.addLayout(nav_bar)

    def _show_question(self, index: int):
        if not self.questions or index < 0 or index >= len(self.questions):
            return
        self.current_idx = index
        q = self.questions[index]

        self.lbl_progress.setText(f"Câu {index + 1} / {len(self.questions)}  ({q.get('points', 1.0)} điểm)")
        self.lbl_qtitle.setText(f"Câu {index + 1}: {q['question_text']}")

        # Clear old option buttons
        while self.opt_container.count():
            item = self.opt_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.lbl_result_banner.setVisible(False)
        self.lbl_explanation.setVisible(False)
        self.lbl_explanation.setText(f"💡 <b>Đáp án:</b> {q['correct_answer']}<br><b>Giải thích:</b> {q.get('explanation') or 'Không có giải thích thêm.'}")

        opts = q.get("parsed_options")
        self._radio_group = None
        self._radio_buttons = []

        if isinstance(opts, list) and opts:
            self.txt_user_input.setVisible(False)
            self._radio_group = QButtonGroup(self)
            for opt_idx, opt in enumerate(opts):
                rb = QRadioButton(str(opt))
                rb.setStyleSheet("font-size: 15px; padding: 6px 10px;")
                self._radio_group.addButton(rb, opt_idx)
                self.opt_container.addWidget(rb)
                self._radio_buttons.append(rb)
        else:
            self.txt_user_input.setVisible(True)
            self.txt_user_input.clear()

        self.btn_prev.setEnabled(index > 0)
        self.btn_next.setEnabled(index < len(self.questions) - 1)

    def _get_current_user_answer(self) -> str:
        q = self.questions[self.current_idx]
        if self._radio_group and self._radio_buttons:
            btn = self._radio_group.checkedButton()
            if btn:
                return btn.text().strip()
            return ""
        return self.txt_user_input.text().strip()

    def _on_check_answer(self):
        q = self.questions[self.current_idx]
        user_ans = self._get_current_user_answer()
        is_correct, feedback = ExerciseGradingHelper.check_answer(
            q["question_type"],
            user_ans,
            q["correct_answer"],
            options=q.get("parsed_options"),
        )

        self.lbl_result_banner.setVisible(True)
        if is_correct:
            self.lbl_result_banner.setText("🎉 CHÍNH XÁC! Tuyệt vời!")
            self.lbl_result_banner.setStyleSheet("font-size: 15px; font-weight: bold; color: white; background-color: #2E7D32; padding: 10px; border-radius: 6px;")
        else:
            self.lbl_result_banner.setText(f"❌ CHƯA CHÍNH XÁC! ({feedback})")
            self.lbl_result_banner.setStyleSheet("font-size: 15px; font-weight: bold; color: white; background-color: #C62828; padding: 10px; border-radius: 6px;")

    def _toggle_reveal_answer(self):
        vis = not self.lbl_explanation.isVisible()
        self.lbl_explanation.setVisible(vis)

    def _on_prev(self):
        if self.current_idx > 0:
            self._show_question(self.current_idx - 1)

    def _on_next(self):
        if self.current_idx < len(self.questions) - 1:
            self._show_question(self.current_idx + 1)


class TeacherKeyDialog(QDialog):
    """Chế độ Giáo viên xem đáp án, giải thích chi tiết và bảng điểm."""

    def __init__(self, parent=None, exercise_id: int = None):
        super().__init__(parent)
        self.ex = ExerciseService.get_exercise_by_id(exercise_id)
        self.setWindowTitle(f"Đáp án & Lời giải: {self.ex.get('title', '')}")
        self.setMinimumSize(820, 560)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel(f"📖 Đáp án & Lời giải chi tiết: {self.ex.get('title', '')}")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        table = QTableWidget()
        questions = self.ex.get("questions", [])
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(["Câu", "Nội dung câu hỏi", "Đáp án chính xác", "Điểm", "Giải thích chi tiết"])
        table.setRowCount(len(questions))
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)

        for idx, q in enumerate(questions):
            it_num = QTableWidgetItem(f"Câu {q['question_number']}")
            it_num.setTextAlignment(Qt.AlignCenter)

            it_txt = QTableWidgetItem(q["question_text"])

            it_ans = QTableWidgetItem(q["correct_answer"])
            it_ans.setTextAlignment(Qt.AlignCenter)
            it_ans.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_ans.setForeground(QColor("#2e7d32"))

            it_pts = QTableWidgetItem(f"{q.get('points', 1.0)} đ")
            it_pts.setTextAlignment(Qt.AlignCenter)

            it_exp = QTableWidgetItem(q.get("explanation") or "---")

            table.setItem(idx, 0, it_num)
            table.setItem(idx, 1, it_txt)
            table.setItem(idx, 2, it_ans)
            table.setItem(idx, 3, it_pts)
            table.setItem(idx, 4, it_exp)

        layout.addWidget(table)

        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignRight)


class RecordSubmissionDialog(QDialog):
    """Hộp thoại chấm điểm bài tập và ghi nhận kết quả vào hồ sơ học sinh."""

    def __init__(self, parent=None, exercise_id: int = None):
        super().__init__(parent)
        self.exercise_id = exercise_id
        self.ex = ExerciseService.get_exercise_by_id(exercise_id)
        self.setWindowTitle(f"Ghi nhận kết quả làm bài: {self.ex.get('title', '')}")
        self.setMinimumSize(780, 580)
        self.setModal(True)
        self._answer_edits = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel(f"📝 Chấm điểm & Ghi nhận kết quả làm bài")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        # Chọn học sinh
        top_card = QFrame()
        top_card.setProperty("class", "card-panel")
        top_form = QFormLayout(top_card)
        top_form.setContentsMargins(15, 10, 15, 10)

        self.cbo_student = QComboBox()
        students = StudentService.get_all_students()
        for s in students:
            self.cbo_student.addItem(f"{s['full_name']} ({s.get('student_code')})", s["id"])

        top_form.addRow("Chọn học sinh (*):", self.cbo_student)
        layout.addWidget(top_card)

        # Danh sách câu trả lời
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.setSpacing(12)

        for q in self.ex.get("questions", []):
            qid = q["id"]
            q_box = QFrame()
            q_box.setStyleSheet("background-color: white; border: 1px solid #E0E0E0; border-radius: 6px; padding: 8px;")
            q_v = QVBoxLayout(q_box)

            lbl_txt = QLabel(f"<b>Câu {q['question_number']} ({q.get('points', 1.0)} đ):</b> {q['question_text']}")
            lbl_txt.setWordWrap(True)
            q_v.addWidget(lbl_txt)

            txt_ans = QLineEdit()
            txt_ans.setPlaceholderText("Nhập câu trả lời của học sinh...")
            q_v.addWidget(txt_ans)
            self._answer_edits[qid] = txt_ans

            inner_layout.addWidget(q_box)

        scroll.setWidget(inner)
        layout.addWidget(scroll, 1)

        # Nhận xét giáo viên
        self.txt_feedback = QLineEdit()
        self.txt_feedback.setPlaceholderText("Lời nhận xét / Đánh giá của giáo viên...")
        layout.addWidget(self.txt_feedback)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Chấm điểm & Lưu vào hồ sơ")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_submit)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

    def _on_submit(self):
        stu_id = self.cbo_student.currentData()
        if not stu_id:
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn học sinh!")
            return

        answers_map = {qid: edit.text().strip() for qid, edit in self._answer_edits.items()}
        try:
            res = ExerciseService.submit_and_grade_exercise(
                self.exercise_id,
                stu_id,
                answers_map,
                teacher_feedback=self.txt_feedback.text().strip(),
            )
            QMessageBox.information(
                self,
                "Kết quả chấm điểm",
                f"Đã ghi nhận kết quả vào hồ sơ học sinh!\n\n"
                f"• Điểm số đạt được: {res['total_score']} / {res['max_score']} điểm\n"
                f"• Trạng thái: {res['status']}",
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi chấm điểm", str(e))


class ExercisesPage(QWidget):
    """Trang Quản lý & Tạo bài tập chính."""

    PAGE_TITLE = "Bài tập"
    PAGE_SUBTITLE = "Tạo và quản lý 10 dạng bài tập tiếng Anh, làm bài trình chiếu và chấm điểm"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_exercises = []
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(12)

        # Toolbar Lọc
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên bài tập, chủ đề, hướng dẫn...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.load_data)
        filter_bar.addWidget(self.txt_search, 3)

        self.cbo_type_filter = QComboBox()
        self.cbo_type_filter.addItem("Tất cả dạng bài", "")
        for k, v in EXERCISE_TYPE_LABELS.items():
            self.cbo_type_filter.addItem(v, k)
        self.cbo_type_filter.currentIndexChanged.connect(self.load_data)
        filter_bar.addWidget(self.cbo_type_filter, 2)

        self.cbo_grade_filter = QComboBox()
        self.cbo_grade_filter.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_grade_filter.addItem(f"Khối {g}", g)
        self.cbo_grade_filter.currentIndexChanged.connect(self.load_data)
        filter_bar.addWidget(self.cbo_grade_filter, 1)

        self.cbo_diff_filter = QComboBox()
        self.cbo_diff_filter.addItems(["Tất cả độ khó", "Dễ", "Trung bình", "Khó", "Nâng cao"])
        self.cbo_diff_filter.currentIndexChanged.connect(self.load_data)
        filter_bar.addWidget(self.cbo_diff_filter, 1)

        main_layout.addLayout(filter_bar)

        # Action bar
        act_bar = QHBoxLayout()
        act_bar.setSpacing(10)

        self.btn_new = QPushButton("➕ Tạo bài tập mới")
        self.btn_new.setProperty("class", "btn-primary")
        self.btn_new.clicked.connect(self.on_add_exercise)
        act_bar.addWidget(self.btn_new)

        self.btn_live = QPushButton("🖥️ Trình chiếu tương tác")
        self.btn_live.setProperty("class", "btn-secondary")
        self.btn_live.clicked.connect(self.on_live_presentation)
        act_bar.addWidget(self.btn_live)

        self.btn_key = QPushButton("📖 Xem đáp án & Lời giải")
        self.btn_key.setProperty("class", "btn-secondary")
        self.btn_key.clicked.connect(self.on_view_teacher_key)
        act_bar.addWidget(self.btn_key)

        self.btn_grade = QPushButton("📝 Chấm điểm học sinh")
        self.btn_grade.setProperty("class", "btn-secondary")
        self.btn_grade.clicked.connect(self.on_record_submission)
        act_bar.addWidget(self.btn_grade)

        act_bar.addStretch()

        btn_refresh = QPushButton("🔄")
        btn_refresh.setFixedWidth(40)
        btn_refresh.setProperty("class", "btn-secondary")
        btn_refresh.clicked.connect(self.load_data)
        act_bar.addWidget(btn_refresh)

        main_layout.addLayout(act_bar)

        # Bảng danh sách bài tập
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "STT", "Tiêu đề bài tập", "Dạng bài", "Khối",
            "Chủ đề", "Số câu", "Thang điểm", "Độ khó"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.on_live_presentation)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeToContents)

        main_layout.addWidget(self.table)

        # Footer
        bottom = QHBoxLayout()
        self.lbl_count = QLabel("0 bài tập")
        self.lbl_count.setStyleSheet("font-weight: bold; color: #546e7a;")
        bottom.addWidget(self.lbl_count)

        bottom.addStretch()

        self.btn_edit = QPushButton("✏️ Sửa bài tập")
        self.btn_edit.setProperty("class", "btn-secondary")
        self.btn_edit.clicked.connect(self.on_edit_exercise)
        bottom.addWidget(self.btn_edit)

        self.btn_clone = QPushButton("📋 Sao chép")
        self.btn_clone.setProperty("class", "btn-secondary")
        self.btn_clone.clicked.connect(self.on_duplicate_exercise)
        bottom.addWidget(self.btn_clone)

        self.btn_word = QPushButton("📤 Xuất Word")
        self.btn_word.setProperty("class", "btn-secondary")
        self.btn_word.clicked.connect(self.on_export_word)
        bottom.addWidget(self.btn_word)

        self.btn_pdf = QPushButton("📄 Xuất PDF")
        self.btn_pdf.setProperty("class", "btn-secondary")
        self.btn_pdf.clicked.connect(self.on_export_pdf)
        bottom.addWidget(self.btn_pdf)

        self.btn_del = QPushButton("🗑️ Xóa")
        self.btn_del.setProperty("class", "btn-danger")
        self.btn_del.clicked.connect(self.on_delete_exercise)
        bottom.addWidget(self.btn_del)

        main_layout.addLayout(bottom)

    def load_data(self):
        q = self.txt_search.text().strip()
        t = self.cbo_type_filter.currentData()
        g = self.cbo_grade_filter.currentData()
        d = self.cbo_diff_filter.currentText()

        self._all_exercises = ExerciseService.get_all_exercises(
            search_query=q,
            grade_filter=g,
            type_filter=t,
            difficulty_filter=d,
        )

        self.table.setRowCount(len(self._all_exercises))

        for idx, ex in enumerate(self._all_exercises):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(ex.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            t_val = ex.get("exercise_type") or "mixed"
            it_type = QTableWidgetItem(EXERCISE_TYPE_LABELS.get(t_val, t_val).split(" ")[0])
            it_type.setTextAlignment(Qt.AlignCenter)

            g_val = ex.get("grade_level")
            it_grade = QTableWidgetItem(f"Khối {g_val}" if g_val else "Chung")
            it_grade.setTextAlignment(Qt.AlignCenter)

            it_top = QTableWidgetItem(ex.get("topic") or "---")

            it_cnt = QTableWidgetItem(f"{ex.get('question_count', 0)} câu")
            it_cnt.setTextAlignment(Qt.AlignCenter)

            it_pts = QTableWidgetItem(f"{ex.get('total_points', 10)} đ")
            it_pts.setTextAlignment(Qt.AlignCenter)

            it_diff = QTableWidgetItem(ex.get("difficulty") or "Trung bình")
            it_diff.setTextAlignment(Qt.AlignCenter)

            self.table.setItem(idx, 0, it_stt)
            self.table.setItem(idx, 1, it_title)
            self.table.setItem(idx, 2, it_type)
            self.table.setItem(idx, 3, it_grade)
            self.table.setItem(idx, 4, it_top)
            self.table.setItem(idx, 5, it_cnt)
            self.table.setItem(idx, 6, it_pts)
            self.table.setItem(idx, 7, it_diff)

        self.lbl_count.setText(f"Hiển thị: {len(self._all_exercises)} bài tập")

    def _get_selected(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self._all_exercises):
            return self._all_exercises[row]
        return None

    def on_add_exercise(self):
        dlg = ExerciseEditorDialog(self)
        if dlg.exec() == QDialog.Accepted:
            ex_data, q_list = dlg.get_data()
            ExerciseService.add_exercise(ex_data, q_list)
            self.load_data()

    def on_edit_exercise(self):
        ex = self._get_selected()
        if not ex:
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn bài tập muốn chỉnh sửa.")
            return
        full_ex = ExerciseService.get_exercise_by_id(ex["id"])
        dlg = ExerciseEditorDialog(self, ex_data=full_ex)
        if dlg.exec() == QDialog.Accepted:
            ex_data, q_list = dlg.get_data()
            ExerciseService.update_exercise(ex["id"], ex_data, q_list)
            self.load_data()

    def on_live_presentation(self):
        ex = self._get_selected()
        if not ex:
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn bài tập để vào chế độ Trình chiếu tương tác.")
            return
        dlg = LivePresentationDialog(self, exercise_id=ex["id"])
        dlg.exec()

    def on_view_teacher_key(self):
        ex = self._get_selected()
        if not ex:
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn bài tập để xem đáp án và lời giải.")
            return
        dlg = TeacherKeyDialog(self, exercise_id=ex["id"])
        dlg.exec()

    def on_record_submission(self):
        ex = self._get_selected()
        if not ex:
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn bài tập để chấm điểm học sinh.")
            return
        dlg = RecordSubmissionDialog(self, exercise_id=ex["id"])
        dlg.exec()

    def on_duplicate_exercise(self):
        ex = self._get_selected()
        if not ex:
            return
        ExerciseService.duplicate_exercise(ex["id"])
        QMessageBox.information(self, "Thành công", f"Đã nhân bản bài tập «{ex['title']}»!")
        self.load_data()

    def on_delete_exercise(self):
        ex = self._get_selected()
        if not ex:
            return
        reply = QMessageBox.question(self, "Xóa bài tập", f"Bạn có chắc muốn xóa bài tập «{ex['title']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            ExerciseService.delete_exercise(ex["id"])
            self.load_data()

    def on_export_word(self):
        ex = self._get_selected()
        if not ex:
            return

        box = QMessageBox(self)
        box.setWindowTitle("Tùy chọn xuất Word")
        box.setText(f"Bạn muốn xuất đề bài «{ex['title']}» theo hình thức nào?")
        btn_no_ans = box.addButton("Chỉ xuất đề bài (Cho HS làm)", QMessageBox.ActionRole)
        btn_with_ans = box.addButton("Xuất đề bài kèm Đáp án", QMessageBox.ActionRole)
        box.addButton("Hủy", QMessageBox.RejectRole)
        box.exec()

        if box.clickedButton() not in [btn_no_ans, btn_with_ans]:
            return
        include_ans = (box.clickedButton() == btn_with_ans)

        fname = ex.get("title", "Bai_tap").replace(" ", "_") + ("_DapAn" if include_ans else "") + ".docx"
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất bài tập ra Word", fname, "Word Documents (*.docx)")
        if filepath:
            ExerciseService.export_to_docx(ex["id"], filepath, include_answers=include_ans)
            QMessageBox.information(self, "Thành công", f"Đã xuất file Word:\n{filepath}")

    def on_export_pdf(self):
        ex = self._get_selected()
        if not ex:
            return

        box = QMessageBox(self)
        box.setWindowTitle("Tùy chọn xuất PDF")
        box.setText(f"Bạn muốn xuất đề bài «{ex['title']}» theo hình thức nào?")
        btn_no_ans = box.addButton("Chỉ xuất đề bài (Cho HS làm)", QMessageBox.ActionRole)
        btn_with_ans = box.addButton("Xuất đề bài kèm Đáp án", QMessageBox.ActionRole)
        box.addButton("Hủy", QMessageBox.RejectRole)
        box.exec()

        if box.clickedButton() not in [btn_no_ans, btn_with_ans]:
            return
        include_ans = (box.clickedButton() == btn_with_ans)

        fname = ex.get("title", "Bai_tap").replace(" ", "_") + ("_DapAn" if include_ans else "") + ".pdf"
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất bài tập ra PDF", fname, "PDF Documents (*.pdf)")
        if filepath:
            ExerciseService.export_to_pdf(ex["id"], filepath, include_answers=include_ans)
            QMessageBox.information(self, "Thành công", f"Đã xuất file PDF:\n{filepath}")

    def _show_context_menu(self, pos):
        ex = self._get_selected()
        if not ex:
            return

        menu = QMenu(self)
        act_live = menu.addAction("🖥️ Trình chiếu làm bài trên lớp")
        act_key = menu.addAction("📖 Xem đáp án & Lời giải")
        act_grade = menu.addAction("📝 Chấm điểm học sinh")
        menu.addSeparator()
        act_edit = menu.addAction("✏️ Chỉnh sửa bài tập")
        act_clone = menu.addAction("📋 Sao chép bài tập")
        menu.addSeparator()
        act_word = menu.addAction("📤 Xuất file Word (.docx)")
        act_pdf = menu.addAction("📄 Xuất file PDF")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Xóa bài tập")

        action = menu.exec(QCursor.pos())
        if action == act_live:
            self.on_live_presentation()
        elif action == act_key:
            self.on_view_teacher_key()
        elif action == act_grade:
            self.on_record_submission()
        elif action == act_edit:
            self.on_edit_exercise()
        elif action == act_clone:
            self.on_duplicate_exercise()
        elif action == act_word:
            self.on_export_word()
        elif action == act_pdf:
            self.on_export_pdf()
        elif action == act_del:
            self.on_delete_exercise()
