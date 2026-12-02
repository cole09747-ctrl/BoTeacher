"""Giao diện Phân hệ Ngân hàng câu hỏi (Question Bank Page).

Cung cấp kho câu hỏi dùng chung cho toàn bộ phần mềm:
- Mã định danh riêng (tự động hoặc tùy chỉnh)
- Phân loại 5 cấp: Khối 6-12, Bộ sách, Unit, Chủ đề, Kỹ năng, Dạng bài, Độ khó, Mức độ nhận thức
- Nhập thủ công, chỉnh sửa, sao chép, lưu trữ, xem trước tương tác
- Nhập/Xuất Excel hàng loạt theo mẫu chuẩn
- Theo dõi liên kết sử dụng trong các đề thi và bài tập
"""

import os
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QFrame, QAbstractItemView, QMenu, QFileDialog, QDoubleSpinBox,
    QRadioButton, QButtonGroup, QScrollArea, QGridLayout, QGroupBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QCursor

from app.services.question_bank_service import (
    QuestionBankService, SKILL_CHOICES, COGNITIVE_LEVELS, QUESTION_TYPES
)

TEXTBOOK_SUGGESTIONS = [
    "Tất cả bộ sách",
    "Global Success",
    "Friends Plus",
    "i-Learn Smart World",
    "English Discovery",
    "Cánh Diều (Explore English)",
    "Tiếng Anh Hệ 10 năm",
    "Khác",
]


class QuestionFormDialog(QDialog):
    """Hộp thoại Thêm / Sửa câu hỏi trong Ngân hàng câu hỏi."""

    def __init__(self, parent=None, question_data: dict = None):
        super().__init__(parent)
        self.question_data = question_data or {}
        self.is_edit = bool(self.question_data.get("id"))
        self.setWindowTitle("Chỉnh sửa câu hỏi" if self.is_edit else "Thêm câu hỏi mới vào Ngân hàng")
        self.setMinimumSize(780, 680)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.question_data)
        else:
            self._on_grade_changed()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # Tiêu đề
        title_text = "✏️ CHỈNH SỬA CÂU HỎI" if self.is_edit else "➕ THÊM CÂU HỎI MỚI VÀO NGÂN HÀNG"
        lbl_title = QLabel(title_text)
        lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #1a237e;")
        main_layout.addWidget(lbl_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(12)

        # ── Group 1: Định danh & Phân loại chung ──
        grp_meta = QGroupBox("1. Thông tin định danh & Phân loại phân cấp")
        grp_meta.setStyleSheet("QGroupBox { font-weight: bold; color: #283593; }")
        grid_meta = QGridLayout(grp_meta)
        grid_meta.setSpacing(10)

        # Mã câu hỏi
        grid_meta.addWidget(QLabel("Mã câu hỏi:"), 0, 0)
        code_box = QHBoxLayout()
        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText("VD: CH0801 (Để trống hệ thống sẽ tự sinh)")
        btn_gen_code = QPushButton("⚡ Tự sinh mã")
        btn_gen_code.setCursor(QCursor(Qt.PointingHandCursor))
        btn_gen_code.setStyleSheet("padding: 4px 8px; font-size: 11px; background: #e8eaf6; color: #1a237e; border: 1px solid #c5cae9; border-radius: 4px;")
        btn_gen_code.clicked.connect(self._auto_gen_code)
        code_box.addWidget(self.txt_code)
        code_box.addWidget(btn_gen_code)
        grid_meta.addLayout(code_box, 0, 1)

        # Khối lớp
        grid_meta.addWidget(QLabel("Khối lớp (*):"), 0, 2)
        self.cbo_grade = QComboBox()
        self.cbo_grade.addItems(["Lớp 6", "Lớp 7", "Lớp 8", "Lớp 9", "Lớp 10", "Lớp 11", "Lớp 12"])
        self.cbo_grade.setCurrentText("Lớp 8")
        self.cbo_grade.currentIndexChanged.connect(self._on_grade_changed)
        grid_meta.addWidget(self.cbo_grade, 0, 3)

        # Bộ sách
        grid_meta.addWidget(QLabel("Bộ sách:"), 1, 0)
        self.cbo_textbook = QComboBox()
        self.cbo_textbook.setEditable(True)
        for tb in TEXTBOOK_SUGGESTIONS[1:]:
            self.cbo_textbook.addItem(tb)
        self.cbo_textbook.setCurrentText("Global Success")
        grid_meta.addWidget(self.cbo_textbook, 1, 1)

        # Unit
        grid_meta.addWidget(QLabel("Unit / Bài:"), 1, 2)
        self.cbo_unit = QComboBox()
        self.cbo_unit.setEditable(True)
        self.cbo_unit.addItems([f"Unit {i}" for i in range(1, 13)] + ["Review 1", "Review 2", "Review 3", "Review 4"])
        grid_meta.addWidget(self.cbo_unit, 1, 3)

        # Chủ đề
        grid_meta.addWidget(QLabel("Chủ đề (Topic):"), 2, 0)
        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("VD: Tenses, Leisure Activities, Passive Voice...")
        grid_meta.addWidget(self.txt_topic, 2, 1)

        # Kỹ năng
        grid_meta.addWidget(QLabel("Kỹ năng (*):"), 2, 2)
        self.cbo_skill = QComboBox()
        self.cbo_skill.addItems(SKILL_CHOICES)
        grid_meta.addWidget(self.cbo_skill, 2, 3)

        # Mức độ nhận thức
        grid_meta.addWidget(QLabel("Mức độ nhận thức:"), 3, 0)
        self.cbo_cognitive = QComboBox()
        self.cbo_cognitive.addItems(COGNITIVE_LEVELS)
        self.cbo_cognitive.setCurrentIndex(1)  # Thông hiểu
        grid_meta.addWidget(self.cbo_cognitive, 3, 1)

        # Độ khó
        grid_meta.addWidget(QLabel("Độ khó:"), 3, 2)
        self.cbo_difficulty = QComboBox()
        self.cbo_difficulty.addItems(["Dễ", "Trung bình", "Khó", "Nâng cao"])
        self.cbo_difficulty.setCurrentText("Trung bình")
        grid_meta.addWidget(self.cbo_difficulty, 3, 3)

        # Dạng bài & Điểm số
        grid_meta.addWidget(QLabel("Dạng câu hỏi (*):"), 4, 0)
        self.cbo_type = QComboBox()
        for k, v in QUESTION_TYPES.items():
            self.cbo_type.addItem(v, k)
        self.cbo_type.currentIndexChanged.connect(self._on_type_changed)
        grid_meta.addWidget(self.cbo_type, 4, 1)

        pts_status_box = QHBoxLayout()
        self.spin_points = QDoubleSpinBox()
        self.spin_points.setRange(0.25, 20.0)
        self.spin_points.setSingleStep(0.25)
        self.spin_points.setValue(1.0)
        self.spin_points.setSuffix(" điểm")

        self.cbo_status = QComboBox()
        self.cbo_status.addItems(["Hoạt động", "Đã lưu trữ"])
        pts_status_box.addWidget(self.spin_points)
        pts_status_box.addWidget(QLabel("Trạng thái:"))
        pts_status_box.addWidget(self.cbo_status)

        grid_meta.addWidget(QLabel("Điểm / Trạng thái:"), 4, 2)
        grid_meta.addLayout(pts_status_box, 4, 3)

        layout.addWidget(grp_meta)

        # ── Group 2: Nội dung câu hỏi ──
        grp_content = QGroupBox("2. Nội dung câu hỏi (*)")
        grp_content.setStyleSheet("QGroupBox { font-weight: bold; color: #283593; }")
        vbox_content = QVBoxLayout(grp_content)
        vbox_content.setSpacing(6)

        self.txt_question = QTextEdit()
        self.txt_question.setPlaceholderText("Nhập câu hỏi tại đây... (Ví dụ: She has lived in London _____ 2020.)")
        self.txt_question.setFixedHeight(95)
        vbox_content.addWidget(self.txt_question)
        layout.addWidget(grp_content)

        # ── Group 3: Các phương án trả lời ──
        self.grp_options = QGroupBox("3. Các phương án trả lời (Dành cho Trắc nghiệm / Lựa chọn)")
        self.grp_options.setStyleSheet("QGroupBox { font-weight: bold; color: #283593; }")
        grid_opts = QGridLayout(self.grp_options)
        grid_opts.setSpacing(8)

        grid_opts.addWidget(QLabel("Lựa chọn A:"), 0, 0)
        self.txt_opt_a = QLineEdit()
        self.txt_opt_a.setPlaceholderText("Phương án A")
        grid_opts.addWidget(self.txt_opt_a, 0, 1)

        grid_opts.addWidget(QLabel("Lựa chọn B:"), 0, 2)
        self.txt_opt_b = QLineEdit()
        self.txt_opt_b.setPlaceholderText("Phương án B")
        grid_opts.addWidget(self.txt_opt_b, 0, 3)

        grid_opts.addWidget(QLabel("Lựa chọn C:"), 1, 0)
        self.txt_opt_c = QLineEdit()
        self.txt_opt_c.setPlaceholderText("Phương án C")
        grid_opts.addWidget(self.txt_opt_c, 1, 1)

        grid_opts.addWidget(QLabel("Lựa chọn D:"), 1, 2)
        self.txt_opt_d = QLineEdit()
        self.txt_opt_d.setPlaceholderText("Phương án D")
        grid_opts.addWidget(self.txt_opt_d, 1, 3)

        layout.addWidget(self.grp_options)

        # ── Group 4: Đáp án đúng & Lời giải thích ──
        grp_ans = QGroupBox("4. Đáp án chuẩn xác & Lời giải thích chi tiết (*)")
        grp_ans.setStyleSheet("QGroupBox { font-weight: bold; color: #283593; }")
        grid_ans = QGridLayout(grp_ans)
        grid_ans.setSpacing(8)

        grid_ans.addWidget(QLabel("Đáp án đúng (*):"), 0, 0)
        ans_layout = QHBoxLayout()
        self.txt_answer = QLineEdit()
        self.txt_answer.setPlaceholderText("VD: A hoặc since hoặc we are learning...")
        ans_layout.addWidget(self.txt_answer)

        # Quick A/B/C/D buttons for convenience
        self.btn_ans_a = QPushButton("A")
        self.btn_ans_b = QPushButton("B")
        self.btn_ans_c = QPushButton("C")
        self.btn_ans_d = QPushButton("D")
        for btn in [self.btn_ans_a, self.btn_ans_b, self.btn_ans_c, self.btn_ans_d]:
            btn.setFixedWidth(32)
            btn.setCursor(QCursor(Qt.PointingHandCursor))
            btn.setStyleSheet("font-weight: bold; background: #e0e0e0; border-radius: 3px;")
            btn.clicked.connect(lambda _, b=btn.text(): self.txt_answer.setText(b))
            ans_layout.addWidget(btn)

        grid_ans.addLayout(ans_layout, 0, 1)

        grid_ans.addWidget(QLabel("Lời giải thích chi tiết:"), 1, 0)
        self.txt_explanation = QTextEdit()
        self.txt_explanation.setPlaceholderText("Giải thích vì sao chọn đáp án này, kiến thức ngữ pháp/từ vựng liên quan...")
        self.txt_explanation.setFixedHeight(80)
        grid_ans.addWidget(self.txt_explanation, 1, 1)

        layout.addWidget(grp_ans)

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

        # ── Bottom action buttons ──
        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Hủy bỏ")
        self.btn_cancel.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_cancel.setStyleSheet("padding: 8px 18px; border-radius: 4px; background: #e0e0e0; color: #333; font-weight: bold;")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("💾 Lưu câu hỏi vào Ngân hàng")
        self.btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_save.setStyleSheet("padding: 8px 24px; border-radius: 4px; background: #1a237e; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self._on_save)

        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_save)
        main_layout.addLayout(btn_box)

    def _get_grade_number(self) -> int:
        txt = self.cbo_grade.currentText()
        try:
            return int(txt.replace("Lớp", "").strip())
        except Exception:
            return 8

    def _auto_gen_code(self):
        g = self._get_grade_number()
        code = QuestionBankService.generate_question_code(g)
        self.txt_code.setText(code)

    def _on_grade_changed(self):
        if not self.is_edit and not self.txt_code.text().strip():
            self._auto_gen_code()

    def _on_type_changed(self):
        q_type = self.cbo_type.currentData()
        is_mc = q_type in ["multiple_choice"]
        self.grp_options.setVisible(is_mc)
        self.btn_ans_a.setVisible(is_mc)
        self.btn_ans_b.setVisible(is_mc)
        self.btn_ans_c.setVisible(is_mc)
        self.btn_ans_d.setVisible(is_mc)

    def _fill_data(self, data: dict):
        self.txt_code.setText(data.get("question_code") or "")
        g = data.get("grade_level")
        if g:
            self.cbo_grade.setCurrentText(f"Lớp {g}")
        self.cbo_textbook.setCurrentText(data.get("textbook_name") or "Global Success")
        self.cbo_unit.setCurrentText(data.get("unit") or "Unit 1")
        self.txt_topic.setText(data.get("topic") or "")

        skill = data.get("skill") or ""
        for i in range(self.cbo_skill.count()):
            if skill and skill.lower() in self.cbo_skill.itemText(i).lower():
                self.cbo_skill.setCurrentIndex(i)
                break

        cog = data.get("cognitive_level") or ""
        for i in range(self.cbo_cognitive.count()):
            if cog and cog.lower() in self.cbo_cognitive.itemText(i).lower():
                self.cbo_cognitive.setCurrentIndex(i)
                break

        self.cbo_difficulty.setCurrentText(data.get("difficulty") or "Trung bình")
        idx = self.cbo_type.findData(data.get("question_type") or "multiple_choice")
        if idx >= 0:
            self.cbo_type.setCurrentIndex(idx)

        self.spin_points.setValue(float(data.get("points") or 1.0))
        self.cbo_status.setCurrentText(data.get("status") or "Hoạt động")

        self.txt_question.setPlainText(data.get("question_text") or "")
        self.txt_opt_a.setText(data.get("option_a") or "")
        self.txt_opt_b.setText(data.get("option_b") or "")
        self.txt_opt_c.setText(data.get("option_c") or "")
        self.txt_opt_d.setText(data.get("option_d") or "")

        self.txt_answer.setText(data.get("correct_answer") or "")
        self.txt_explanation.setPlainText(data.get("explanation") or "")

        self._on_type_changed()

    def _on_save(self):
        text = self.txt_question.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Thiếu dữ liệu", "Vui lòng nhập nội dung câu hỏi.")
            self.txt_question.setFocus()
            return

        ans = self.txt_answer.text().strip()
        q_type = self.cbo_type.currentData()
        if not ans and q_type != "writing":
            QMessageBox.warning(self, "Thiếu dữ liệu", "Vui lòng nhập đáp án đúng của câu hỏi.")
            self.txt_answer.setFocus()
            return

        oa = self.txt_opt_a.text().strip()
        ob = self.txt_opt_b.text().strip()
        oc = self.txt_opt_c.text().strip()
        od = self.txt_opt_d.text().strip()
        opts_list = [x for x in [oa, ob, oc, od] if x]

        skill_text = self.cbo_skill.currentText().split(" (")[0]
        cog_text = self.cbo_cognitive.currentText().split(" (")[0]

        data = {
            "question_code": self.txt_code.text().strip(),
            "question_text": text,
            "question_type": q_type,
            "grade_level": self._get_grade_number(),
            "textbook_name": self.cbo_textbook.currentText().strip(),
            "unit": self.cbo_unit.currentText().strip(),
            "topic": self.txt_topic.text().strip(),
            "skill": skill_text,
            "cognitive_level": cog_text,
            "difficulty": self.cbo_difficulty.currentText(),
            "option_a": oa,
            "option_b": ob,
            "option_c": oc,
            "option_d": od,
            "options": opts_list,
            "correct_answer": ans,
            "explanation": self.txt_explanation.toPlainText().strip(),
            "points": self.spin_points.value(),
            "status": self.cbo_status.currentText(),
        }

        try:
            if self.is_edit:
                QuestionBankService.update_question(self.question_data["id"], data)
                QMessageBox.information(self, "Thành công", "Đã cập nhật câu hỏi thành công!")
            else:
                new_id = QuestionBankService.add_question(data)
                QMessageBox.information(self, "Thành công", f"Đã thêm câu hỏi mới thành công! (ID: {new_id})")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi lưu dữ liệu", f"Không thể lưu câu hỏi:\n{str(e)}")


class QuestionPreviewDialog(QDialog):
    """Hộp thoại Xem trước câu hỏi trực quan và kiểm tra đáp án."""

    def __init__(self, parent=None, question_id: int = None):
        super().__init__(parent)
        self.question_id = question_id
        self.q_data = QuestionBankService.get_question_by_id(question_id)
        self.setWindowTitle("Xem trước câu hỏi")
        self.setMinimumSize(700, 560)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        if not self.q_data:
            layout = QVBoxLayout(self)
            layout.addWidget(QLabel("Không tìm thấy dữ liệu câu hỏi!"))
            return

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # Card container
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #c5cae9;
                border-radius: 8px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(12)

        # Header metadata badges
        badges_layout = QHBoxLayout()
        badges_layout.setSpacing(8)

        code_lbl = QLabel(f"🏷️ Mã: <b>{self.q_data.get('question_code') or 'CH----'}</b>")
        code_lbl.setStyleSheet("background: #e8eaf6; color: #1a237e; padding: 4px 10px; border-radius: 4px; font-size: 12px;")
        badges_layout.addWidget(code_lbl)

        grade_lbl = QLabel(f"🎓 Lớp {self.q_data.get('grade_level') or '---'}")
        grade_lbl.setStyleSheet("background: #e0f2f1; color: #004d40; padding: 4px 10px; border-radius: 4px; font-size: 12px;")
        badges_layout.addWidget(grade_lbl)

        tb_lbl = QLabel(f"📚 {self.q_data.get('textbook_name') or '---'} • {self.q_data.get('unit') or '---'}")
        tb_lbl.setStyleSheet("background: #f3e5f5; color: #4a148c; padding: 4px 10px; border-radius: 4px; font-size: 12px;")
        badges_layout.addWidget(tb_lbl)

        skill_lbl = QLabel(f"🎯 {self.q_data.get('skill') or '---'}")
        skill_lbl.setStyleSheet("background: #fff3e0; color: #e65100; padding: 4px 10px; border-radius: 4px; font-size: 12px;")
        badges_layout.addWidget(skill_lbl)

        diff_lbl = QLabel(f"⚡ {self.q_data.get('difficulty') or 'Trung bình'}")
        diff_lbl.setStyleSheet("background: #fbe9e7; color: #bf360c; padding: 4px 10px; border-radius: 4px; font-size: 12px;")
        badges_layout.addWidget(diff_lbl)

        badges_layout.addStretch()
        card_layout.addLayout(badges_layout)

        # Question type & points
        type_str = QUESTION_TYPES.get(self.q_data.get("question_type"), self.q_data.get("question_type"))
        sub_lbl = QLabel(f"Dạng: <b>{type_str}</b> | Mức độ: <b>{self.q_data.get('cognitive_level') or '---'}</b> | Điểm: <b>{self.q_data.get('points', 1.0)}đ</b>")
        sub_lbl.setStyleSheet("color: #555; font-size: 12px;")
        card_layout.addWidget(sub_lbl)

        # Question text
        q_text = QLabel(self.q_data.get("question_text") or "")
        q_text.setWordWrap(True)
        q_font = QFont()
        q_font.setPointSize(13)
        q_font.setBold(True)
        q_text.setFont(q_font)
        q_text.setStyleSheet("color: #111; padding: 10px 0; line-height: 1.4;")
        card_layout.addWidget(q_text)

        # Options if multiple choice
        opts = []
        for k in ["option_a", "option_b", "option_c", "option_d"]:
            if self.q_data.get(k):
                opts.append((k[-1].upper(), self.q_data[k]))

        if opts:
            opts_frame = QFrame()
            opts_frame.setStyleSheet("background: #fafafa; border: 1px solid #eee; border-radius: 6px; padding: 8px;")
            opts_layout = QVBoxLayout(opts_frame)
            opts_layout.setSpacing(8)

            self.opt_btn_group = QButtonGroup(self)
            for key, val in opts:
                rb = QRadioButton(f"{key}. {val}")
                rb.setStyleSheet("font-size: 12px; color: #333; padding: 2px;")
                self.opt_btn_group.addButton(rb)
                opts_layout.addWidget(rb)
            card_layout.addWidget(opts_frame)

        # Toggle Answer & Explanation
        self.ans_frame = QFrame()
        self.ans_frame.setStyleSheet("""
            QFrame {
                background-color: #e8f5e9;
                border: 1px solid #a5d6a7;
                border-radius: 6px;
                padding: 10px;
            }
        """)
        ans_layout = QVBoxLayout(self.ans_frame)
        ans_layout.setSpacing(6)

        correct_ans = self.q_data.get("correct_answer") or ""
        lbl_corr = QLabel(f"✅ <b>Đáp án chuẩn xác:</b> <span style='color: #2e7d32; font-size: 14px; font-weight: bold;'>{correct_ans}</span>")
        ans_layout.addWidget(lbl_corr)

        exp = self.q_data.get("explanation") or "(Chưa có lời giải thích chi tiết)"
        lbl_exp = QLabel(f"💡 <b>Lời giải thích:</b><br>{exp}")
        lbl_exp.setWordWrap(True)
        lbl_exp.setStyleSheet("color: #2e7d32; font-size: 12px; line-height: 1.4;")
        ans_layout.addWidget(lbl_exp)

        self.ans_frame.setVisible(False)
        card_layout.addWidget(self.ans_frame)

        # Linked Exams status
        exams = QuestionBankService.get_exams_using_question(self.question_id)
        if exams:
            exam_titles = ", ".join([f"«{e['title']}»" for e in exams[:3]])
            if len(exams) > 3:
                exam_titles += f" và {len(exams) - 3} đề khác"
            lbl_exams = QLabel(f"📋 <b>Đang được dùng trong {len(exams)} đề kiểm tra:</b> {exam_titles}")
            lbl_exams.setStyleSheet("color: #1565c0; font-size: 11px;")
            card_layout.addWidget(lbl_exams)

        card_layout.addStretch()
        main_layout.addWidget(card)

        # Bottom buttons
        btn_layout = QHBoxLayout()

        self.btn_toggle_ans = QPushButton("👁️ Hiện đáp án & Lời giải")
        self.btn_toggle_ans.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_toggle_ans.setStyleSheet("padding: 8px 16px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_toggle_ans.clicked.connect(self._toggle_answer)

        self.btn_close = QPushButton("Đóng")
        self.btn_close.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_close.setStyleSheet("padding: 8px 20px; background: #e0e0e0; color: #333; font-weight: bold; border-radius: 4px;")
        self.btn_close.clicked.connect(self.accept)

        btn_layout.addWidget(self.btn_toggle_ans)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _toggle_answer(self):
        cur = self.ans_frame.isVisible()
        self.ans_frame.setVisible(not cur)
        self.btn_toggle_ans.setText("🙈 Ẩn đáp án & Lời giải" if not cur else "👁️ Hiện đáp án & Lời giải")


class QuestionBankPage(QWidget):
    """Trang Quản lý Ngân hàng câu hỏi tiếng Anh tập trung."""

    PAGE_TITLE = "Ngân hàng câu hỏi"
    PAGE_SUBTITLE = "Kho câu hỏi tập trung • Phân loại 5 cấp • Nhập/Xuất Excel • Tái sử dụng đề thi linh hoạt"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_questions()

    def load_data(self):
        self.load_questions()

    def refresh(self):
        self.load_questions()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(14)

        # ── Header ──
        header_layout = QHBoxLayout()
        header_left = QVBoxLayout()
        header_left.setSpacing(2)

        lbl_title = QLabel("NGÂN HÀNG CÂU HỎI TIẾNG ANH")
        lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1a237e;")
        lbl_sub = QLabel(self.PAGE_SUBTITLE)
        lbl_sub.setStyleSheet("font-size: 12px; color: #666;")

        header_left.addWidget(lbl_title)
        header_left.addWidget(lbl_sub)
        header_layout.addLayout(header_left)
        header_layout.addStretch()

        # Stats Counter Badges
        self.lbl_stats = QLabel("Đang tải thống kê...")
        self.lbl_stats.setStyleSheet("""
            background: white;
            border: 1px solid #c5cae9;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #1a237e;
            font-weight: bold;
        """)
        header_layout.addWidget(self.lbl_stats)
        main_layout.addLayout(header_layout)

        # ── Filter Panel ──
        filter_card = QFrame()
        filter_card.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 6px;
            }
        """)
        f_layout = QVBoxLayout(filter_card)
        f_layout.setContentsMargins(12, 10, 12, 10)
        f_layout.setSpacing(8)

        # Filter Row 1: Search, Grade, Textbook, Skill
        r1 = QHBoxLayout()
        r1.setSpacing(8)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo mã CH, nội dung, chủ đề, từ khóa...")
        self.txt_search.setMinimumWidth(260)
        self.txt_search.returnPressed.connect(self.load_questions)
        r1.addWidget(self.txt_search)

        self.cbo_filter_grade = QComboBox()
        self.cbo_filter_grade.addItem("Tất cả các khối", "")
        for g in range(6, 13):
            self.cbo_filter_grade.addItem(f"Khối {g}", str(g))
        self.cbo_filter_grade.currentIndexChanged.connect(self.load_questions)
        r1.addWidget(self.cbo_filter_grade)

        self.cbo_filter_tb = QComboBox()
        self.cbo_filter_tb.addItems(TEXTBOOK_SUGGESTIONS)
        self.cbo_filter_tb.currentIndexChanged.connect(self.load_questions)
        r1.addWidget(self.cbo_filter_tb)

        self.cbo_filter_skill = QComboBox()
        self.cbo_filter_skill.addItem("Tất cả kỹ năng", "")
        for sk in SKILL_CHOICES:
            self.cbo_filter_skill.addItem(sk, sk.split(" ")[0])
        self.cbo_filter_skill.currentIndexChanged.connect(self.load_questions)
        r1.addWidget(self.cbo_filter_skill)

        f_layout.addLayout(r1)

        # Filter Row 2: Type, Cognitive Level, Difficulty, Status, Search buttons
        r2 = QHBoxLayout()
        r2.setSpacing(8)

        self.cbo_filter_type = QComboBox()
        self.cbo_filter_type.addItem("Tất cả dạng bài", "")
        for k, v in QUESTION_TYPES.items():
            self.cbo_filter_type.addItem(v, k)
        self.cbo_filter_type.currentIndexChanged.connect(self.load_questions)
        r2.addWidget(self.cbo_filter_type)

        self.cbo_filter_cog = QComboBox()
        self.cbo_filter_cog.addItem("Tất cả mức độ nhận thức", "")
        for cg in COGNITIVE_LEVELS:
            self.cbo_filter_cog.addItem(cg, cg.split(" ")[0])
        self.cbo_filter_cog.currentIndexChanged.connect(self.load_questions)
        r2.addWidget(self.cbo_filter_cog)

        self.cbo_filter_diff = QComboBox()
        self.cbo_filter_diff.addItem("Tất cả độ khó", "")
        for df in ["Dễ", "Trung bình", "Khó", "Nâng cao"]:
            self.cbo_filter_diff.addItem(df, df)
        self.cbo_filter_diff.currentIndexChanged.connect(self.load_questions)
        r2.addWidget(self.cbo_filter_diff)

        self.cbo_filter_status = QComboBox()
        self.cbo_filter_status.addItem("Tất cả trạng thái", "")
        self.cbo_filter_status.addItem("Hoạt động", "Hoạt động")
        self.cbo_filter_status.addItem("Đã lưu trữ", "Đã lưu trữ")
        self.cbo_filter_status.currentIndexChanged.connect(self.load_questions)
        r2.addWidget(self.cbo_filter_status)

        btn_find = QPushButton("🔍 Tìm kiếm")
        btn_find.setCursor(QCursor(Qt.PointingHandCursor))
        btn_find.setStyleSheet("padding: 5px 12px; background: #3949ab; color: white; font-weight: bold; border-radius: 4px;")
        btn_find.clicked.connect(self.load_questions)
        r2.addWidget(btn_find)

        btn_reset = QPushButton("↺ Đặt lại")
        btn_reset.setCursor(QCursor(Qt.PointingHandCursor))
        btn_reset.setStyleSheet("padding: 5px 10px; background: #e0e0e0; color: #333; border-radius: 4px;")
        btn_reset.clicked.connect(self._reset_filters)
        r2.addWidget(btn_reset)

        f_layout.addLayout(r2)
        main_layout.addWidget(filter_card)

        # ── Action Bar: Add, Excel Import/Export, Refresh ──
        act_bar = QHBoxLayout()
        act_bar.setSpacing(8)

        self.btn_add = QPushButton("➕ Thêm câu hỏi mới")
        self.btn_add.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_add.setStyleSheet("""
            QPushButton {
                background-color: #1a237e;
                color: white;
                font-weight: bold;
                padding: 7px 16px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #283593;
            }
        """)
        self.btn_add.clicked.connect(self._on_add_question)
        act_bar.addWidget(self.btn_add)

        self.btn_import_excel = QPushButton("📥 Nhập từ Excel")
        self.btn_import_excel.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_import_excel.setStyleSheet("padding: 7px 14px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_import_excel.clicked.connect(self._on_import_excel)
        act_bar.addWidget(self.btn_import_excel)

        self.btn_template_excel = QPushButton("📤 Tải file mẫu Excel")
        self.btn_template_excel.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_template_excel.setStyleSheet("padding: 7px 14px; background: #f5f5f5; color: #1a237e; border: 1px solid #c5cae9; font-weight: bold; border-radius: 4px;")
        self.btn_template_excel.clicked.connect(self._on_export_template)
        act_bar.addWidget(self.btn_template_excel)

        act_bar.addStretch()

        self.btn_refresh = QPushButton("🔄 Làm mới")
        self.btn_refresh.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_refresh.setStyleSheet("padding: 7px 14px; background: #ffffff; border: 1px solid #ccc; border-radius: 4px;")
        self.btn_refresh.clicked.connect(self.load_questions)
        act_bar.addWidget(self.btn_refresh)

        main_layout.addLayout(act_bar)

        # ── Table ──
        self.table = QTableWidget()
        self.table.setColumnCount(11)
        self.table.setHorizontalHeaderLabels([
            "STT", "Mã CH", "Nội dung câu hỏi", "Dạng bài",
            "Khối", "Kỹ năng", "Nhận thức", "Độ khó", "Điểm", "Sử dụng", "Trạng thái"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.doubleClicked.connect(self._on_preview_question)

        # Column widths
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # STT
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Mã CH
        h.setSectionResizeMode(2, QHeaderView.Stretch)           # Nội dung
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Dạng bài
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Khối
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Kỹ năng
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # Nhận thức
        h.setSectionResizeMode(7, QHeaderView.ResizeToContents)  # Độ khó
        h.setSectionResizeMode(8, QHeaderView.ResizeToContents)  # Điểm
        h.setSectionResizeMode(9, QHeaderView.ResizeToContents)  # Sử dụng
        h.setSectionResizeMode(10, QHeaderView.ResizeToContents) # Trạng thái

        main_layout.addWidget(self.table)

        # ── Bottom Action Toolbar ──
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        self.btn_preview = QPushButton("👁️ Xem trước câu hỏi")
        self.btn_preview.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_preview.setStyleSheet("padding: 7px 14px; background: #0288d1; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_preview.clicked.connect(self._on_preview_question)
        bottom_bar.addWidget(self.btn_preview)

        self.btn_edit = QPushButton("✏️ Sửa câu hỏi")
        self.btn_edit.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_edit.setStyleSheet("padding: 7px 14px; background: #ff9800; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_edit.clicked.connect(self._on_edit_question)
        bottom_bar.addWidget(self.btn_edit)

        self.btn_duplicate = QPushButton("📋 Nhân bản (Sao chép)")
        self.btn_duplicate.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_duplicate.setStyleSheet("padding: 7px 14px; background: #673ab7; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_duplicate.clicked.connect(self._on_duplicate_question)
        bottom_bar.addWidget(self.btn_duplicate)

        self.btn_archive = QPushButton("📦 Lưu trữ / Khôi phục")
        self.btn_archive.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_archive.setStyleSheet("padding: 7px 14px; background: #607d8b; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_archive.clicked.connect(self._on_toggle_archive)
        bottom_bar.addWidget(self.btn_archive)

        bottom_bar.addStretch()

        self.btn_delete = QPushButton("🗑️ Xóa câu hỏi")
        self.btn_delete.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_delete.setStyleSheet("padding: 7px 14px; background: #d32f2f; color: white; font-weight: bold; border-radius: 4px;")
        self.btn_delete.clicked.connect(self._on_delete_question)
        bottom_bar.addWidget(self.btn_delete)

        main_layout.addLayout(bottom_bar)

    def _reset_filters(self):
        self.txt_search.clear()
        self.cbo_filter_grade.setCurrentIndex(0)
        self.cbo_filter_tb.setCurrentIndex(0)
        self.cbo_filter_skill.setCurrentIndex(0)
        self.cbo_filter_type.setCurrentIndex(0)
        self.cbo_filter_cog.setCurrentIndex(0)
        self.cbo_filter_diff.setCurrentIndex(0)
        self.cbo_filter_status.setCurrentIndex(0)
        self.load_questions()

    def load_questions(self):
        """Tải danh sách câu hỏi theo các tiêu chí tìm kiếm và lọc."""
        query = self.txt_search.text().strip()
        grade = self.cbo_filter_grade.currentData()
        tb = self.cbo_filter_tb.currentText()
        skill = self.cbo_filter_skill.currentData()
        q_type = self.cbo_filter_type.currentData()
        cog = self.cbo_filter_cog.currentData()
        diff = self.cbo_filter_diff.currentData()
        status = self.cbo_filter_status.currentData()

        questions = QuestionBankService.get_all_questions(
            search_query=query,
            grade_filter=grade,
            textbook_filter=tb,
            skill_filter=skill,
            type_filter=q_type,
            cognitive_filter=cog,
            difficulty_filter=diff,
            status_filter=status,
        )

        self.table.setRowCount(len(questions))
        total_mc = 0
        total_active = 0

        for row_idx, q in enumerate(questions):
            qid = q["id"]
            if q.get("question_type") == "multiple_choice":
                total_mc += 1
            if q.get("status") == "Hoạt động":
                total_active += 1

            # STT
            it_stt = QTableWidgetItem(str(row_idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)
            it_stt.setData(Qt.UserRole, qid)
            self.table.setItem(row_idx, 0, it_stt)

            # Mã CH
            code = q.get("question_code") or f"CH{qid:04d}"
            it_code = QTableWidgetItem(code)
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_code.setForeground(QColor("#1a237e"))
            self.table.setItem(row_idx, 1, it_code)

            # Nội dung câu hỏi
            text = q.get("question_text") or ""
            # Truncate text for clean row display
            preview_text = text.replace("\n", " ")
            if len(preview_text) > 85:
                preview_text = preview_text[:85] + "..."
            it_text = QTableWidgetItem(preview_text)
            it_text.setToolTip(text)
            self.table.setItem(row_idx, 2, it_text)

            # Dạng bài
            type_key = q.get("question_type") or "multiple_choice"
            short_type = QUESTION_TYPES.get(type_key, type_key).split(" (")[0]
            it_type = QTableWidgetItem(short_type)
            it_type.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 3, it_type)

            # Khối lớp
            grade_val = f"Lớp {q.get('grade_level')}" if q.get("grade_level") else "---"
            it_grade = QTableWidgetItem(grade_val)
            it_grade.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 4, it_grade)

            # Kỹ năng
            it_skill = QTableWidgetItem(q.get("skill") or "---")
            it_skill.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 5, it_skill)

            # Mức độ nhận thức
            it_cog = QTableWidgetItem(q.get("cognitive_level") or "---")
            it_cog.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 6, it_cog)

            # Độ khó
            diff_val = q.get("difficulty") or "Trung bình"
            it_diff = QTableWidgetItem(diff_val)
            it_diff.setTextAlignment(Qt.AlignCenter)
            if diff_val == "Dễ":
                it_diff.setForeground(QColor("#2e7d32"))
            elif diff_val in ["Khó", "Nâng cao"]:
                it_diff.setForeground(QColor("#c62828"))
            self.table.setItem(row_idx, 7, it_diff)

            # Điểm
            pts = q.get("points", 1.0)
            it_pts = QTableWidgetItem(f"{pts:g}đ")
            it_pts.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 8, it_pts)

            # Số đề thi sử dụng
            use_cnt = q.get("exam_usage_count", 0)
            it_use = QTableWidgetItem(f"{use_cnt} đề" if use_cnt > 0 else "—")
            it_use.setTextAlignment(Qt.AlignCenter)
            if use_cnt > 0:
                it_use.setForeground(QColor("#1565c0"))
                it_use.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table.setItem(row_idx, 9, it_use)

            # Trạng thái
            st = q.get("status") or "Hoạt động"
            it_st = QTableWidgetItem(st)
            it_st.setTextAlignment(Qt.AlignCenter)
            if st == "Đã lưu trữ":
                it_st.setForeground(QColor("#757575"))
            else:
                it_st.setForeground(QColor("#2e7d32"))
            self.table.setItem(row_idx, 10, it_st)

        # Update stats
        total = len(questions)
        self.lbl_stats.setText(f"📊 Tổng: {total} câu hỏi | 🎯 Trắc nghiệm: {total_mc} | 🟢 Hoạt động: {total_active} | 📦 Lưu trữ: {total - total_active}")

    def _get_selected_question_id(self) -> int:
        cur_row = self.table.currentRow()
        if cur_row < 0:
            return None
        it = self.table.item(cur_row, 0)
        return it.data(Qt.UserRole) if it else None

    def _on_add_question(self):
        dlg = QuestionFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            self.load_questions()

    def _on_edit_question(self):
        qid = self._get_selected_question_id()
        if not qid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một câu hỏi để chỉnh sửa.")
            return
        q_data = QuestionBankService.get_question_by_id(qid)
        if not q_data:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy câu hỏi!")
            return
        dlg = QuestionFormDialog(self, question_data=q_data)
        if dlg.exec() == QDialog.Accepted:
            self.load_questions()

    def _on_preview_question(self):
        qid = self._get_selected_question_id()
        if not qid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một câu hỏi để xem trước.")
            return
        dlg = QuestionPreviewDialog(self, question_id=qid)
        dlg.exec()

    def _on_duplicate_question(self):
        qid = self._get_selected_question_id()
        if not qid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một câu hỏi để nhân bản.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận nhân bản",
            "Bạn có chắc chắn muốn nhân bản (sao chép) câu hỏi này thành một câu hỏi mới?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply == QMessageBox.Yes:
            try:
                new_id = QuestionBankService.duplicate_question(qid)
                QMessageBox.information(self, "Thành công", f"Đã nhân bản câu hỏi thành công! (Mã ID mới: {new_id})")
                self.load_questions()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể nhân bản câu hỏi:\n{str(e)}")

    def _on_toggle_archive(self):
        qid = self._get_selected_question_id()
        if not qid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một câu hỏi.")
            return
        q_data = QuestionBankService.get_question_by_id(qid)
        if not q_data:
            return

        cur_status = q_data.get("status") or "Hoạt động"
        new_status = "Hoạt động" if cur_status == "Đã lưu trữ" else "Đã lưu trữ"
        action_name = "khôi phục" if new_status == "Hoạt động" else "lưu trữ"

        reply = QMessageBox.question(
            self,
            f"Xác nhận {action_name}",
            f"Bạn có muốn chuyển câu hỏi sang trạng thái «{new_status}» không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply == QMessageBox.Yes:
            QuestionBankService.archive_question(qid, new_status)
            self.load_questions()

    def _on_delete_question(self):
        qid = self._get_selected_question_id()
        if not qid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn câu hỏi cần xóa.")
            return

        exams = QuestionBankService.get_exams_using_question(qid)
        warn_msg = ""
        if exams:
            warn_msg = f"\n⚠️ Lưu ý: Câu hỏi này đang được sử dụng trong {len(exams)} đề kiểm tra! Xóa sẽ gỡ liên kết khỏi các đề thi này."

        reply = QMessageBox.question(
            self,
            "Xác nhận xóa câu hỏi",
            f"Bạn có chắc chắn muốn xóa vĩnh viễn câu hỏi này khỏi Ngân hàng?{warn_msg}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                QuestionBankService.delete_question(qid)
                QMessageBox.information(self, "Thành công", "Đã xóa câu hỏi khỏi Ngân hàng.")
                self.load_questions()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xóa câu hỏi:\n{str(e)}")

    def _on_export_template(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu file mẫu Excel nhập Ngân hàng câu hỏi",
            "Mau_Nhap_Ngan_Hang_Cau_Hoi.xlsx",
            "Excel Files (*.xlsx)",
        )
        if not filepath:
            return

        try:
            QuestionBankService.export_question_template(filepath)
            QMessageBox.information(self, "Thành công", f"Đã tạo file mẫu Excel thành công tại:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể tạo file mẫu:\n{str(e)}")

    def _on_import_excel(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file Excel hoặc CSV chứa danh sách câu hỏi",
            "",
            "Excel / CSV Files (*.xlsx *.csv)",
        )
        if not filepath:
            return

        res = QuestionBankService.import_questions_from_excel(filepath)
        total = res.get("total", 0)
        success = res.get("success", 0)
        errors = res.get("errors", [])

        if success > 0:
            err_str = ("\nMột số lỗi gặp phải:\n" + "\n".join(errors[:5])) if errors else ""
            QMessageBox.information(
                self,
                "Nhập Excel hoàn tất",
                f"Đã nhập thành công {success}/{total} câu hỏi vào Ngân hàng!{err_str}",
            )
            self.load_questions()
        else:
            err_str = "\n".join(errors[:10]) if errors else "Không có dòng dữ liệu hợp lệ!"
            QMessageBox.warning(self, "Nhập thất bại", f"Không nhập được câu hỏi nào:\n{err_str}")

    def _show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return

        menu = QMenu(self)
        act_preview = menu.addAction("👁️ Xem trước câu hỏi")
        act_edit = menu.addAction("✏️ Chỉnh sửa câu hỏi")
        act_dup = menu.addAction("📋 Nhân bản (Sao chép)")
        act_archive = menu.addAction("📦 Lưu trữ / Khôi phục")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Xóa vĩnh viễn")

        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen == act_preview:
            self._on_preview_question()
        elif chosen == act_edit:
            self._on_edit_question()
        elif chosen == act_dup:
            self._on_duplicate_question()
        elif chosen == act_archive:
            self._on_toggle_archive()
        elif chosen == act_del:
            self._on_delete_question()
