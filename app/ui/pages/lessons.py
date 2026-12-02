"""Giao diện Quản lý Giáo án (Lessons Page).

Bao gồm danh sách giáo án, bộ lọc khối 6-12, bộ sách, Unit,
trình soạn thảo trực quan đa tab, quản lý bộ sách giáo khoa,
đính kèm hình ảnh/âm thanh/PDF, sao chép giáo án, xuất Word (.docx) và PDF.
"""

import os
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QFrame, QAbstractItemView, QMenu, QFileDialog, QTabWidget,
    QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QCursor, QDesktopServices

from app.services.lesson_service import LessonService, TextbookService


class TextbookManagerDialog(QDialog):
    """Cửa sổ quản lý các bộ sách giáo khoa."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Quản lý bộ sách giáo khoa")
        self.setMinimumSize(520, 400)
        self.setModal(True)
        self._setup_ui()
        self.load_textbooks()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("📚 Danh sách bộ sách giáo khoa")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Tên bộ sách", "Nhà xuất bản", "Mô tả"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_bar = QHBoxLayout()
        self.btn_add = QPushButton("➕ Thêm bộ sách")
        self.btn_add.setProperty("class", "btn-primary")
        self.btn_add.clicked.connect(self._on_add)

        self.btn_delete = QPushButton("🗑️ Xóa")
        self.btn_delete.setProperty("class", "btn-danger")
        self.btn_delete.clicked.connect(self._on_delete)

        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)

        btn_bar.addWidget(self.btn_add)
        btn_bar.addWidget(self.btn_delete)
        btn_bar.addStretch()
        btn_bar.addWidget(btn_close)
        layout.addLayout(btn_bar)

    def load_textbooks(self):
        self._items = TextbookService.get_all_textbooks()
        self.table.setRowCount(len(self._items))
        for idx, tb in enumerate(self._items):
            it_name = QTableWidgetItem(tb.get("name") or "")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_pub = QTableWidgetItem(tb.get("publisher") or "")
            it_desc = QTableWidgetItem(tb.get("description") or "")

            self.table.setItem(idx, 0, it_name)
            self.table.setItem(idx, 1, it_pub)
            self.table.setItem(idx, 2, it_desc)

    def _on_add(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Thêm bộ sách giáo khoa mới")
        dlg.setMinimumWidth(380)
        dlg_layout = QFormLayout(dlg)

        txt_name = QLineEdit()
        txt_pub = QLineEdit()
        txt_desc = QLineEdit()

        dlg_layout.addRow("Tên bộ sách (*):", txt_name)
        dlg_layout.addRow("Nhà xuất bản:", txt_pub)
        dlg_layout.addRow("Mô tả:", txt_desc)

        btn_box = QHBoxLayout()
        btn_save = QPushButton("Lưu")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(dlg.accept)
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(dlg.reject)
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        dlg_layout.addRow(btn_box)

        if dlg.exec() == QDialog.Accepted:
            name = txt_name.text().strip()
            if not name:
                QMessageBox.warning(self, "Lỗi", "Tên bộ sách không được để trống!")
                return
            try:
                TextbookService.add_textbook(name, txt_pub.text().strip(), txt_desc.text().strip())
                self.load_textbooks()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_delete(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._items):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn bộ sách muốn xóa.")
            return
        tb = self._items[row]
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa",
            f"Bạn có chắc muốn xóa bộ sách «{tb['name']}» không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            TextbookService.delete_textbook(tb["id"])
            self.load_textbooks()


class LessonEditorDialog(QDialog):
    """Trình soạn thảo giáo án chuyên nghiệp, trực quan đa tab."""

    def __init__(self, parent=None, lesson_data: dict = None):
        super().__init__(parent)
        self.lesson_data = lesson_data or {}
        self.is_edit = bool(lesson_data and lesson_data.get("id"))
        self.setWindowTitle("Chỉnh sửa giáo án" if self.is_edit else "Soạn giáo án mới")
        self.setMinimumSize(880, 640)
        self.setModal(True)
        self._attachments = list(self.lesson_data.get("attachments_list", []))
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.lesson_data)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # Header
        title_text = "✏️ Chỉnh sửa giáo án" if self.is_edit else "➕ Soạn giáo án mới"
        title_lbl = QLabel(title_text)
        title_lbl.setObjectName("dialog_title")
        main_layout.addWidget(title_lbl)

        # Multi-tab layout
        self.tabs = QTabWidget()

        # ── Tab 1: Thông tin chung ──
        tab_info = QWidget()
        info_layout = QFormLayout(tab_info)
        info_layout.setContentsMargins(15, 15, 15, 15)
        info_layout.setSpacing(12)
        info_layout.setLabelAlignment(Qt.AlignRight)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Ví dụ: Unit 1: A Closer Look 1 - Vocabulary & Pronunciation")

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Chưa chọn khối", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        self.cbo_textbook = QComboBox()
        self.cbo_textbook.addItem("--- Chọn bộ sách ---", "")
        for tb in TextbookService.get_all_textbooks():
            self.cbo_textbook.addItem(tb["name"], tb["name"])

        self.cbo_semester = QComboBox()
        self.cbo_semester.addItems(["Học kỳ 1", "Học kỳ 2", "Học kỳ Hè / Cả năm"])

        self.txt_unit = QLineEdit()
        self.txt_unit.setPlaceholderText("Ví dụ: Unit 1: Life on Earth, Review 1...")

        self.txt_lesson_number = QLineEdit()
        self.txt_lesson_number.setPlaceholderText("Ví dụ: Lesson 1, Getting Started, Skills 1...")

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Ví dụ: Environment, Technology, Daily Routine...")

        self.cbo_status = QComboBox()
        self.cbo_status.addItems(["Đang soạn", "Hoàn thành", "Đã lưu trữ"])

        info_layout.addRow("Tên bài học (*):", self.txt_title)
        info_layout.addRow("Khối lớp:", self.cbo_grade)
        info_layout.addRow("Bộ sách giáo khoa:", self.cbo_textbook)
        info_layout.addRow("Học kỳ:", self.cbo_semester)
        info_layout.addRow("Unit:", self.txt_unit)
        info_layout.addRow("Tiết / Bài:", self.txt_lesson_number)
        info_layout.addRow("Chủ đề (Topic):", self.txt_topic)
        info_layout.addRow("Trạng thái giáo án:", self.cbo_status)

        self.tabs.addTab(tab_info, "📌 Thông tin chung")

        # ── Tab 2: Mục tiêu bài học ──
        tab_obj = QWidget()
        obj_layout = QVBoxLayout(tab_obj)
        obj_layout.setContentsMargins(15, 15, 15, 15)
        obj_layout.addWidget(QLabel("Mục tiêu bài học (Kiến thức, Kỹ năng, Phẩm chất):"))
        self.txt_objectives = QTextEdit()
        self.txt_objectives.setPlaceholderText(
            "1. Về kiến thức (Knowledge):\n"
            "- Nắm vững các từ vựng liên quan đến chủ đề...\n"
            "- Hiểu và sử dụng được cấu trúc thì Hiện tại hoàn thành...\n\n"
            "2. Về kỹ năng (Competences):\n"
            "- Phát triển kỹ năng nghe, nói trong tình huống giao tiếp...\n\n"
            "3. Về phẩm chất / thái độ (Attributes):\n"
            "- Tích cực, tự giác tham gia các hoạt động nhóm..."
        )
        obj_layout.addWidget(self.txt_objectives)
        self.tabs.addTab(tab_obj, "🎯 Mục tiêu (Objectives)")

        # ── Tab 3: Từ vựng & Ngữ pháp ──
        tab_vocab = QWidget()
        vocab_layout = QVBoxLayout(tab_vocab)
        vocab_layout.setContentsMargins(15, 15, 15, 15)
        vocab_layout.setSpacing(10)

        vocab_layout.addWidget(QLabel("<b>1. Từ vựng trọng tâm (Vocabulary):</b>"))
        self.txt_vocabulary = QTextEdit()
        self.txt_vocabulary.setPlaceholderText("• environment (n) /ɪnˈvaɪrənmənt/: môi trường\n• protect (v) /prəˈtekt/: bảo vệ\n• pollution (n) /pəˈluːʃn/: sự ô nhiễm...")
        vocab_layout.addWidget(self.txt_vocabulary, 1)

        vocab_layout.addWidget(QLabel("<b>2. Ngữ pháp & Cấu trúc (Grammar):</b>"))
        self.txt_grammar = QTextEdit()
        self.txt_grammar.setPlaceholderText("• Cấu trúc: S + have/has + V3/ed...\n• Cách dùng: Diễn tả hành động bắt đầu trong quá khứ và kéo dài đến hiện tại.\n• Dấu hiệu: since, for, already, yet...")
        vocab_layout.addWidget(self.txt_grammar, 1)

        self.tabs.addTab(tab_vocab, "📖 Từ vựng & Ngữ pháp")

        # ── Tab 4: Tiến trình bài giảng & Ví dụ ──
        tab_content = QWidget()
        content_layout = QVBoxLayout(tab_content)
        content_layout.setContentsMargins(15, 15, 15, 15)
        content_layout.setSpacing(10)

        content_layout.addWidget(QLabel("<b>Tiến trình giảng dạy (Lesson Procedures: Warm-up, Presentation, Practice, Production):</b>"))
        self.txt_content = QTextEdit()
        self.txt_content.setPlaceholderText(
            "1. WARM-UP (5 mins):\n"
            "- Trò chơi khởi động đoán từ (Word Guessing Game)...\n\n"
            "2. PRESENTATION (15 mins):\n"
            "- Giới thiệu từ vựng mới qua hình ảnh minh họa.\n"
            "- Hướng dẫn phát âm và nhấn trọng âm.\n\n"
            "3. PRACTICE (15 mins):\n"
            "- Học sinh làm bài tập số 1 & 2 theo cặp...\n\n"
            "4. PRODUCTION / CONSOLIDATION (10 mins):\n"
            "- Học sinh thực hành đóng vai và tóm tắt nội dung bài học..."
        )
        content_layout.addWidget(self.txt_content, 2)

        content_layout.addWidget(QLabel("<b>Ví dụ minh họa (Examples):</b>"))
        self.txt_examples = QTextEdit()
        self.txt_examples.setPlaceholderText("Ví dụ 1: We have lived here for five years.\nVí dụ 2: She has already finished her homework.")
        self.txt_examples.setFixedHeight(80)
        content_layout.addWidget(self.txt_examples, 1)

        self.tabs.addTab(tab_content, "📝 Tiến trình & Ví dụ")

        # ── Tab 5: Bài tập & Về nhà ──
        tab_hw = QWidget()
        hw_layout = QVBoxLayout(tab_hw)
        hw_layout.setContentsMargins(15, 15, 15, 15)
        hw_layout.setSpacing(10)

        hw_layout.addWidget(QLabel("<b>Bài tập vận dụng trên lớp (Exercises):</b>"))
        self.txt_exercises = QTextEdit()
        self.txt_exercises.setPlaceholderText("Bài tập 1: Chia động từ trong ngoặc...\nBài tập 2: Chọn đáp án đúng A, B, C hoặc D...")
        hw_layout.addWidget(self.txt_exercises, 1)

        hw_layout.addWidget(QLabel("<b>Bài tập về nhà (Homework):</b>"))
        self.txt_homework = QTextEdit()
        self.txt_homework.setPlaceholderText("1. Học thuộc từ vựng và cấu trúc ngữ pháp.\n2. Làm bài tập 1, 2 trang 15 trong sách bài tập (Workbook).")
        hw_layout.addWidget(self.txt_homework, 1)

        hw_layout.addWidget(QLabel("<b>Ghi chú của giáo viên (Teacher's Notes):</b>"))
        self.txt_notes = QTextEdit()
        self.txt_notes.setPlaceholderText("Lưu ý những học sinh cần hỗ trợ thêm, phân bổ thời gian...")
        self.txt_notes.setFixedHeight(70)
        hw_layout.addWidget(self.txt_notes)

        self.tabs.addTab(tab_hw, "✏️ Bài tập & Về nhà")

        # ── Tab 6: Tệp đính kèm ──
        tab_att = QWidget()
        att_layout = QVBoxLayout(tab_att)
        att_layout.setContentsMargins(15, 15, 15, 15)
        att_layout.setSpacing(10)

        att_top = QHBoxLayout()
        att_top.addWidget(QLabel("<b>Tài liệu học liệu đính kèm (Hình ảnh, Âm thanh MP3, PDF, Word):</b>"))
        att_top.addStretch()

        btn_add_att = QPushButton("➕ Đính kèm tệp")
        btn_add_att.setProperty("class", "btn-primary")
        btn_add_att.clicked.connect(self._on_add_attachment)
        att_top.addWidget(btn_add_att)

        btn_open_att = QPushButton("👁️ Mở tệp")
        btn_open_att.setProperty("class", "btn-secondary")
        btn_open_att.clicked.connect(self._on_open_attachment)
        att_top.addWidget(btn_open_att)

        btn_del_att = QPushButton("➖ Xóa tệp")
        btn_del_att.setProperty("class", "btn-danger")
        btn_del_att.clicked.connect(self._on_delete_attachment)
        att_top.addWidget(btn_del_att)

        att_layout.addLayout(att_top)

        self.table_att = QTableWidget()
        self.table_att.setColumnCount(4)
        self.table_att.setHorizontalHeaderLabels(["Loại", "Tên tệp", "Kích thước", "Đường dẫn lưu trữ"])
        self.table_att.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_att.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_att.verticalHeader().setVisible(False)
        self.table_att.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_att.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_att.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_att.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table_att.doubleClicked.connect(self._on_open_attachment)
        att_layout.addWidget(self.table_att)

        self.tabs.addTab(tab_att, "📎 Tệp đính kèm")

        main_layout.addWidget(self.tabs)

        # Footer Buttons
        footer = QHBoxLayout()
        footer.addStretch()

        btn_cancel = QPushButton("Hủy bỏ")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("💾 Lưu giáo án")
        self.btn_save.setProperty("class", "btn-primary")
        self.btn_save.clicked.connect(self._on_save)

        footer.addWidget(btn_cancel)
        footer.addWidget(self.btn_save)
        main_layout.addLayout(footer)

        self._refresh_attachments_table()

    def _fill_data(self, data: dict):
        self.txt_title.setText(data.get("title") or "")

        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break

        tb_name = data.get("textbook_name") or ""
        idx = self.cbo_textbook.findText(tb_name)
        if idx >= 0:
            self.cbo_textbook.setCurrentIndex(idx)

        sem = data.get("semester") or "Học kỳ 1"
        idx = self.cbo_semester.findText(sem)
        if idx >= 0:
            self.cbo_semester.setCurrentIndex(idx)

        self.txt_unit.setText(data.get("unit") or "")
        self.txt_lesson_number.setText(data.get("lesson_number") or "")
        self.txt_topic.setText(data.get("topic") or "")

        st = data.get("status") or "Đang soạn"
        idx = self.cbo_status.findText(st)
        if idx >= 0:
            self.cbo_status.setCurrentIndex(idx)

        self.txt_objectives.setPlainText(data.get("objectives") or "")
        self.txt_vocabulary.setPlainText(data.get("vocabulary") or "")
        self.txt_grammar.setPlainText(data.get("grammar") or "")
        self.txt_content.setPlainText(data.get("content") or "")
        self.txt_examples.setPlainText(data.get("examples") or "")
        self.txt_exercises.setPlainText(data.get("exercises") or "")
        self.txt_homework.setPlainText(data.get("homework") or "")
        self.txt_notes.setPlainText(data.get("teacher_notes") or "")

        self._attachments = list(data.get("attachments_list", []))
        self._refresh_attachments_table()

    def _refresh_attachments_table(self):
        self.table_att.setRowCount(len(self._attachments))
        icons_map = {
            "image": "🖼️ Ảnh",
            "audio": "🎵 Audio",
            "pdf": "📄 PDF",
            "doc": "📝 Word",
            "ppt": "📊 Slide",
            "other": "📁 File",
        }
        for idx, att in enumerate(self._attachments):
            type_txt = icons_map.get(att.get("type"), "📁 File")
            it_type = QTableWidgetItem(type_txt)
            it_type.setTextAlignment(Qt.AlignCenter)

            it_name = QTableWidgetItem(att.get("name") or "")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            size_kb = round(att.get("size", 0) / 1024, 1)
            it_size = QTableWidgetItem(f"{size_kb} KB")
            it_size.setTextAlignment(Qt.AlignCenter)

            it_path = QTableWidgetItem(att.get("path") or "")

            self.table_att.setItem(idx, 0, it_type)
            self.table_att.setItem(idx, 1, it_name)
            self.table_att.setItem(idx, 2, it_size)
            self.table_att.setItem(idx, 3, it_path)

    def _on_add_attachment(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Chọn tệp đính kèm",
            "",
            "Tất cả tệp hợp lệ (*.png *.jpg *.jpeg *.mp3 *.wav *.pdf *.docx *.doc *.pptx);;Hình ảnh (*.png *.jpg *.jpeg);;Âm thanh (*.mp3 *.wav);;Tài liệu PDF (*.pdf);;Tất cả tệp (*.*)",
        )
        if not file_paths:
            return

        for fp in file_paths:
            try:
                info = LessonService.save_attachment_file(fp)
                self._attachments.append(info)
            except Exception as e:
                QMessageBox.warning(self, "Lỗi đính kèm", f"Không thể lưu {os.path.basename(fp)}:\n{e}")

        self._refresh_attachments_table()

    def _on_open_attachment(self):
        row = self.table_att.currentRow()
        if row < 0 or row >= len(self._attachments):
            QMessageBox.warning(self, "Chưa chọn tệp", "Vui lòng chọn tệp trong bảng để mở.")
            return

        att = self._attachments[row]
        fpath = att.get("path")
        if fpath and os.path.exists(fpath):
            QDesktopServices.openUrl(QUrl.fromLocalFile(fpath))
        else:
            QMessageBox.warning(self, "Không tìm thấy", "Tệp tin này không tồn tại trên máy tính!")

    def _on_delete_attachment(self):
        row = self.table_att.currentRow()
        if row < 0 or row >= len(self._attachments):
            return
        del self._attachments[row]
        self._refresh_attachments_table()

    def get_data(self) -> dict:
        return {
            "title": self.txt_title.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "textbook_name": self.cbo_textbook.currentText() if self.cbo_textbook.currentIndex() > 0 else "",
            "semester": self.cbo_semester.currentText(),
            "unit": self.txt_unit.text().strip(),
            "lesson_number": self.txt_lesson_number.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "status": self.cbo_status.currentText(),
            "objectives": self.txt_objectives.toPlainText().strip(),
            "vocabulary": self.txt_vocabulary.toPlainText().strip(),
            "grammar": self.txt_grammar.toPlainText().strip(),
            "content": self.txt_content.toPlainText().strip(),
            "examples": self.txt_examples.toPlainText().strip(),
            "exercises": self.txt_exercises.toPlainText().strip(),
            "homework": self.txt_homework.toPlainText().strip(),
            "teacher_notes": self.txt_notes.toPlainText().strip(),
            "attachments": self._attachments,
        }

    def _on_save(self):
        data = self.get_data()
        errors = LessonService.validate_lesson(data)
        if errors:
            QMessageBox.warning(self, "Thông tin chưa hợp lệ", "\n".join(errors))
            return
        self.accept()


class LessonDetailDialog(QDialog):
    """Cửa sổ xem chi tiết giáo án dạng Preview & Xuất tài liệu."""

    def __init__(self, parent=None, lesson_id: int = None):
        super().__init__(parent)
        self.lesson_id = lesson_id
        self.lesson = LessonService.get_lesson_by_id(lesson_id)
        self.setWindowTitle(f"Chi tiết giáo án: {self.lesson.get('title', '')}")
        self.setMinimumSize(850, 600)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header card
        card = QFrame()
        card.setProperty("class", "card-panel")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(15, 12, 15, 12)

        title = QLabel(self.lesson.get("title", ""))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a237e;")

        grade_txt = f"Khối {self.lesson.get('grade_level')}" if self.lesson.get("grade_level") else "Chưa phân khối"
        tb_txt = self.lesson.get("textbook_name") or "Bộ sách chung"
        unit_txt = self.lesson.get("unit") or "---"
        topic_txt = self.lesson.get("topic") or "---"
        sub = QLabel(f"{grade_txt}  •  {tb_txt}  •  {unit_txt}  •  Chủ đề: {topic_txt}  •  Trạng thái: {self.lesson.get('status')}")
        sub.setStyleSheet("font-size: 12px; color: #546e7a;")

        c_layout.addWidget(title)
        c_layout.addWidget(sub)
        layout.addWidget(card)

        # Preview Viewer (QTextEdit ReadOnly)
        self.viewer = QTextEdit()
        self.viewer.setReadOnly(True)
        self._build_preview_html()
        layout.addWidget(self.viewer)

        # Attachments preview bar
        att_list = self.lesson.get("attachments_list", [])
        if att_list:
            att_box = QHBoxLayout()
            att_box.addWidget(QLabel(f"📎 <b>Tệp đính kèm ({len(att_list)}):</b>"))
            for att in att_list[:4]:
                btn_file = QPushButton(f"📄 {att.get('name')}")
                btn_file.setProperty("class", "btn-secondary")
                btn_file.clicked.connect(lambda ch, p=att.get("path"): self._open_file(p))
                att_box.addWidget(btn_file)
            att_box.addStretch()
            layout.addLayout(att_box)

        # Actions bar
        actions_bar = QHBoxLayout()

        btn_docx = QPushButton("📤 Xuất file Word (.docx)")
        btn_docx.setProperty("class", "btn-primary")
        btn_docx.clicked.connect(self._on_export_docx)
        actions_bar.addWidget(btn_docx)

        btn_pdf = QPushButton("📄 Xuất file PDF")
        btn_pdf.setProperty("class", "btn-primary")
        btn_pdf.clicked.connect(self._on_export_pdf)
        actions_bar.addWidget(btn_pdf)

        actions_bar.addStretch()

        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)
        actions_bar.addWidget(btn_close)

        layout.addLayout(actions_bar)

    def _open_file(self, path):
        if path and os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else:
            QMessageBox.warning(self, "Không tìm thấy", "Tệp tin không tồn tại!")

    def _build_preview_html(self):
        def fmt(t):
            return (t or "").strip().replace("\n", "<br>")

        sec_list = [
            ("I. MỤC TIÊU BÀI HỌC (OBJECTIVES)", self.lesson.get("objectives")),
            ("II. TỪ VỰNG TRỌNG TÂM (VOCABULARY)", self.lesson.get("vocabulary")),
            ("III. NGỮ PHÁP & CẤU TRÚC (GRAMMAR)", self.lesson.get("grammar")),
            ("IV. TIẾN TRÌNH GIẢNG DẠY (PROCEDURES)", self.lesson.get("content")),
            ("V. VÍ DỤ MINH HỌA (EXAMPLES)", self.lesson.get("examples")),
            ("VI. BÀI TẬP TRÊN LỚP (EXERCISES)", self.lesson.get("exercises")),
            ("VII. BÀI TẬP VỀ NHÀ (HOMEWORK)", self.lesson.get("homework")),
            ("VIII. GHI CHÚ CỦA GIÁO VIÊN (TEACHER'S NOTES)", self.lesson.get("teacher_notes")),
        ]

        body = ""
        for title, content in sec_list:
            if content and content.strip():
                body += f"""
                <div style="margin-top: 15px; margin-bottom: 5px;">
                    <b style="color: #1565C0; font-size: 12pt;">{title}</b>
                </div>
                <div style="background-color: #FAFAFA; border: 1px solid #ECEFF1; border-radius: 6px; padding: 10px; font-size: 11pt; color: #263238; line-height: 1.5;">
                    {fmt(content)}
                </div>
                """

        html = f"""
        <html>
        <body style="font-family: 'Segoe UI', Arial, sans-serif; padding: 10px;">
            {body}
        </body>
        </html>
        """
        self.viewer.setHtml(html)

    def _on_export_docx(self):
        title_slug = self.lesson.get("title", "Giao_an").replace(" ", "_")
        default_name = f"{title_slug}.docx"
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất giáo án ra Word", default_name, "Word Documents (*.docx)")
        if not filepath:
            return

        try:
            LessonService.export_to_docx(self.lesson_id, filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất giáo án ra file Word:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Word", str(e))

    def _on_export_pdf(self):
        title_slug = self.lesson.get("title", "Giao_an").replace(" ", "_")
        default_name = f"{title_slug}.pdf"
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất giáo án ra PDF", default_name, "PDF Documents (*.pdf)")
        if not filepath:
            return

        try:
            LessonService.export_to_pdf(self.lesson_id, filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất giáo án ra file PDF:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))


class LessonsPage(QWidget):
    """Trang Quản lý Giáo án chính."""

    PAGE_TITLE = "Giáo án"
    PAGE_SUBTITLE = "Soạn thảo, quản lý giáo án bài giảng theo khối lớp và bộ sách"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_lessons = []
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        # ── Toolbar 1: Tìm kiếm & Lọc ──
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên bài học, Unit, Lesson, chủ đề...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.txt_search, 3)

        self.cbo_grade_filter = QComboBox()
        self.cbo_grade_filter.addItem("Tất cả các khối", 0)
        for g in range(6, 13):
            self.cbo_grade_filter.addItem(f"Khối {g}", g)
        self.cbo_grade_filter.currentIndexChanged.connect(self._on_grade_changed)
        toolbar.addWidget(self.cbo_grade_filter, 1)

        self.cbo_tb_filter = QComboBox()
        self.cbo_tb_filter.addItem("Tất cả bộ sách", "")
        for tb in TextbookService.get_all_textbooks():
            self.cbo_tb_filter.addItem(tb["name"], tb["name"])
        self.cbo_tb_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_tb_filter, 1)

        self.cbo_unit_filter = QComboBox()
        self.cbo_unit_filter.addItem("Tất cả các Unit", "")
        self.cbo_unit_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_unit_filter, 1)

        self.cbo_status_filter = QComboBox()
        self.cbo_status_filter.addItems(["Tất cả trạng thái", "Đang soạn", "Hoàn thành", "Đã lưu trữ"])
        self.cbo_status_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_status_filter, 1)

        main_layout.addLayout(toolbar)

        # ── Toolbar 2: Nút hành động ──
        act_bar = QHBoxLayout()
        act_bar.setSpacing(10)

        self.btn_new = QPushButton("➕ Soạn giáo án mới")
        self.btn_new.setProperty("class", "btn-primary")
        self.btn_new.setCursor(Qt.PointingHandCursor)
        self.btn_new.clicked.connect(self.on_add_lesson)
        act_bar.addWidget(self.btn_new)

        self.btn_textbooks = QPushButton("📚 Bộ sách giáo khoa")
        self.btn_textbooks.setProperty("class", "btn-secondary")
        self.btn_textbooks.setCursor(Qt.PointingHandCursor)
        self.btn_textbooks.clicked.connect(self.on_manage_textbooks)
        act_bar.addWidget(self.btn_textbooks)

        act_bar.addStretch()

        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setFixedWidth(40)
        self.btn_refresh.setProperty("class", "btn-secondary")
        self.btn_refresh.clicked.connect(self.load_data)
        act_bar.addWidget(self.btn_refresh)

        main_layout.addLayout(act_bar)

        # ── Bảng danh sách giáo án ──
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "STT", "Tên bài học", "Khối", "Bộ sách",
            "Unit", "Tiết / Bài", "Chủ đề", "Đính kèm", "Trạng thái"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.on_view_detail)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)

        main_layout.addWidget(self.table)

        # ── Thanh dưới: Thống kê & Nút thao tác ──
        bottom_layout = QHBoxLayout()

        self.lbl_count = QLabel("Đang tải dữ liệu...")
        self.lbl_count.setStyleSheet("color: #78909c; font-size: 12px; font-weight: bold;")
        bottom_layout.addWidget(self.lbl_count)

        bottom_layout.addStretch()

        self.btn_view = QPushButton("👁️ Xem chi tiết")
        self.btn_view.setProperty("class", "btn-secondary")
        self.btn_view.clicked.connect(self.on_view_detail)

        self.btn_edit = QPushButton("✏️ Chỉnh sửa")
        self.btn_edit.setProperty("class", "btn-secondary")
        self.btn_edit.clicked.connect(self.on_edit_lesson)

        self.btn_clone = QPushButton("📋 Sao chép")
        self.btn_clone.setProperty("class", "btn-secondary")
        self.btn_clone.clicked.connect(self.on_duplicate_lesson)

        self.btn_export_word = QPushButton("📤 Xuất Word")
        self.btn_export_word.setProperty("class", "btn-secondary")
        self.btn_export_word.clicked.connect(self.on_export_word)

        self.btn_export_pdf = QPushButton("📄 Xuất PDF")
        self.btn_export_pdf.setProperty("class", "btn-secondary")
        self.btn_export_pdf.clicked.connect(self.on_export_pdf)

        self.btn_delete = QPushButton("🗑️ Xóa")
        self.btn_delete.setProperty("class", "btn-danger")
        self.btn_delete.clicked.connect(self.on_delete_lesson)

        bottom_layout.addWidget(self.btn_view)
        bottom_layout.addWidget(self.btn_edit)
        bottom_layout.addWidget(self.btn_clone)
        bottom_layout.addWidget(self.btn_export_word)
        bottom_layout.addWidget(self.btn_export_pdf)
        bottom_layout.addWidget(self.btn_delete)

        main_layout.addLayout(bottom_layout)

    def load_data(self):
        search_txt = self.txt_search.text().strip()
        grade_filter = self.cbo_grade_filter.currentData()
        tb_filter = self.cbo_tb_filter.currentText()
        unit_filter = self.cbo_unit_filter.currentText()
        st_filter = self.cbo_status_filter.currentText()

        self._all_lessons = LessonService.get_all_lessons(
            search_query=search_txt,
            grade_filter=grade_filter,
            textbook_filter=tb_filter,
            unit_filter=unit_filter,
            status_filter=st_filter,
        )

        self.table.setRowCount(len(self._all_lessons))

        for row_idx, les in enumerate(self._all_lessons):
            it_stt = QTableWidgetItem(str(row_idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(les.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            grade_val = les.get("grade_level")
            grade_txt = f"Khối {grade_val}" if grade_val else "---"
            it_grade = QTableWidgetItem(grade_txt)
            it_grade.setTextAlignment(Qt.AlignCenter)

            it_tb = QTableWidgetItem(les.get("textbook_name") or "---")
            it_tb.setTextAlignment(Qt.AlignCenter)

            it_unit = QTableWidgetItem(les.get("unit") or "---")
            it_unit.setTextAlignment(Qt.AlignCenter)

            it_lesson_num = QTableWidgetItem(les.get("lesson_number") or "---")
            it_lesson_num.setTextAlignment(Qt.AlignCenter)

            it_topic = QTableWidgetItem(les.get("topic") or "---")

            att_cnt = len(les.get("attachments_list", []))
            att_txt = f"📎 {att_cnt}" if att_cnt > 0 else "-"
            it_att = QTableWidgetItem(att_txt)
            it_att.setTextAlignment(Qt.AlignCenter)

            st = les.get("status") or "Đang soạn"
            it_st = QTableWidgetItem(st)
            it_st.setTextAlignment(Qt.AlignCenter)
            if st == "Hoàn thành":
                it_st.setForeground(QColor("#2e7d32"))
                it_st.setFont(QFont("Segoe UI", 9, QFont.Bold))
            elif st == "Đang soạn":
                it_st.setForeground(QColor("#1565c0"))
            elif st == "Đã lưu trữ":
                it_st.setForeground(QColor("#757575"))

            self.table.setItem(row_idx, 0, it_stt)
            self.table.setItem(row_idx, 1, it_title)
            self.table.setItem(row_idx, 2, it_grade)
            self.table.setItem(row_idx, 3, it_tb)
            self.table.setItem(row_idx, 4, it_unit)
            self.table.setItem(row_idx, 5, it_lesson_num)
            self.table.setItem(row_idx, 6, it_topic)
            self.table.setItem(row_idx, 7, it_att)
            self.table.setItem(row_idx, 8, it_st)

        self.lbl_count.setText(f"Tổng số: {len(self._all_lessons)} giáo án")

    def _on_grade_changed(self):
        # Cập nhật danh sách Unit theo khối
        grade = self.cbo_grade_filter.currentData()
        units = LessonService.get_distinct_units(grade_level=grade)
        cur_u = self.cbo_unit_filter.currentText()

        self.cbo_unit_filter.blockSignals(True)
        self.cbo_unit_filter.clear()
        self.cbo_unit_filter.addItem("Tất cả các Unit", "")
        for u in units:
            self.cbo_unit_filter.addItem(u, u)

        idx = self.cbo_unit_filter.findText(cur_u)
        if idx >= 0:
            self.cbo_unit_filter.setCurrentIndex(idx)
        self.cbo_unit_filter.blockSignals(False)

        self.on_filter_changed()

    def on_filter_changed(self):
        self.load_data()

    def _get_selected_lesson(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self._all_lessons):
            return self._all_lessons[row]
        return None

    def on_add_lesson(self):
        dlg = LessonEditorDialog(self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                new_id = LessonService.add_lesson(data)
                QMessageBox.information(self, "Thành công", f"Đã lưu giáo án «{data['title']}» thành công!")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi lưu giáo án", str(e))

    def on_edit_lesson(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để chỉnh sửa.")
            return

        full_lesson = LessonService.get_lesson_by_id(les["id"])
        dlg = LessonEditorDialog(self, lesson_data=full_lesson)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                LessonService.update_lesson(les["id"], data)
                QMessageBox.information(self, "Thành công", f"Đã cập nhật giáo án «{data['title']}»!")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi cập nhật", str(e))

    def on_view_detail(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để xem chi tiết.")
            return
        dlg = LessonDetailDialog(self, lesson_id=les["id"])
        dlg.exec()

    def on_duplicate_lesson(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để nhân bản/sao chép.")
            return

        try:
            new_id = LessonService.duplicate_lesson(les["id"])
            QMessageBox.information(self, "Sao chép thành công", f"Đã tạo bản sao mới cho giáo án «{les['title']}»!")
            self.load_data()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi sao chép", str(e))

    def on_delete_lesson(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để xóa.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận xóa giáo án",
            f"Bạn có chắc muốn xóa vĩnh viễn giáo án «{les['title']}»?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            LessonService.delete_lesson(les["id"])
            QMessageBox.information(self, "Đã xóa", "Đã xóa giáo án thành công.")
            self.load_data()

    def on_export_word(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để xuất Word.")
            return

        title_slug = les.get("title", "Giao_an").replace(" ", "_")
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất giáo án ra Word", f"{title_slug}.docx", "Word Documents (*.docx)")
        if not filepath:
            return

        try:
            LessonService.export_to_docx(les["id"], filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất giáo án ra file Word:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Word", str(e))

    def on_export_pdf(self):
        les = self._get_selected_lesson()
        if not les:
            QMessageBox.warning(self, "Chưa chọn giáo án", "Vui lòng chọn một giáo án để xuất PDF.")
            return

        title_slug = les.get("title", "Giao_an").replace(" ", "_")
        filepath, _ = QFileDialog.getSaveFileName(self, "Xuất giáo án ra PDF", f"{title_slug}.pdf", "PDF Documents (*.pdf)")
        if not filepath:
            return

        try:
            LessonService.export_to_pdf(les["id"], filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất giáo án ra file PDF:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))

    def on_manage_textbooks(self):
        dlg = TextbookManagerDialog(self)
        dlg.exec()
        # Nạp lại bộ lọc sách
        cur_tb = self.cbo_tb_filter.currentText()
        self.cbo_tb_filter.blockSignals(True)
        self.cbo_tb_filter.clear()
        self.cbo_tb_filter.addItem("Tất cả bộ sách", "")
        for tb in TextbookService.get_all_textbooks():
            self.cbo_tb_filter.addItem(tb["name"], tb["name"])
        idx = self.cbo_tb_filter.findText(cur_tb)
        if idx >= 0:
            self.cbo_tb_filter.setCurrentIndex(idx)
        self.cbo_tb_filter.blockSignals(False)

    def _show_context_menu(self, pos):
        les = self._get_selected_lesson()
        if not les:
            return

        menu = QMenu(self)
        act_view = menu.addAction("👁️ Xem chi tiết")
        act_edit = menu.addAction("✏️ Chỉnh sửa")
        act_clone = menu.addAction("📋 Sao chép giáo án")
        menu.addSeparator()
        act_word = menu.addAction("📤 Xuất file Word (.docx)")
        act_pdf = menu.addAction("📄 Xuất file PDF")
        menu.addSeparator()
        act_del = menu.addAction("🗑️ Xóa giáo án")

        action = menu.exec(QCursor.pos())
        if action == act_view:
            self.on_view_detail()
        elif action == act_edit:
            self.on_edit_lesson()
        elif action == act_clone:
            self.on_duplicate_lesson()
        elif action == act_word:
            self.on_export_word()
        elif action == act_pdf:
            self.on_export_pdf()
        elif action == act_del:
            self.on_delete_lesson()
