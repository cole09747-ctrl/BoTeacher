"""Giao diện Kho học liệu (Materials Page).

Bao gồm:
1. Kho từ vựng: bảng từ vựng, phiên âm, từ loại, nghĩa, ví dụ, phát âm offline (TTS & audio), nhập/xuất Excel.
2. Kho ngữ pháp: chủ điểm, công thức, cách dùng, ví dụ, lỗi thường gặp, bài tập.
3. Kho đọc hiểu: bài đọc, câu hỏi, đáp án, giải thích.
4. Kho nghe: phát file âm thanh MP3/WAV, transcript, câu hỏi, đáp án.
5. Kho tài liệu số: PDF, Word, Hình ảnh, Âm thanh.
6. Kiểm tra tính toàn vẹn đường dẫn và sao lưu ZIP kho học liệu.
"""

import os
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QTextEdit,
    QFrame, QAbstractItemView, QMenu, QFileDialog, QTabWidget,
    QSpinBox
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QCursor, QDesktopServices
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from app.services.material_service import (
    VocabService, GrammarService, ReadingService,
    ListeningService, DocumentService, StorageAuditService,
    TTSManager
)
from app.utils.audio import SharedAudioPlayer


class VocabFormDialog(QDialog):
    """Biểu mẫu thêm/sửa từ vựng."""

    def __init__(self, parent=None, vocab_data: dict = None):
        super().__init__(parent)
        self.vocab_data = vocab_data or {}
        self.is_edit = bool(vocab_data and vocab_data.get("id"))
        self.setWindowTitle("Chỉnh sửa từ vựng" if self.is_edit else "Thêm từ vựng mới")
        self.setMinimumWidth(500)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.vocab_data)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("✏️ Chỉnh sửa từ vựng" if self.is_edit else "➕ Thêm từ vựng mới")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        card = QFrame()
        card.setProperty("class", "card-panel")
        form = QFormLayout(card)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.txt_word = QLineEdit()
        self.txt_word.setPlaceholderText("Ví dụ: environment, independent...")

        self.txt_ipa = QLineEdit()
        self.txt_ipa.setPlaceholderText("Ví dụ: /ɪnˈvaɪrənmənt/")

        self.cbo_pos = QComboBox()
        self.cbo_pos.addItems(["Noun (danh từ)", "Verb (động từ)", "Adjective (tính từ)", "Adverb (trạng từ)", "Preposition (giới từ)", "Phrase / Idiom (cụm từ)", "Conjunction (liên từ)"])

        self.txt_meaning = QLineEdit()
        self.txt_meaning.setPlaceholderText("Nghĩa tiếng Việt (*)")

        self.txt_example = QLineEdit()
        self.txt_example.setPlaceholderText("Ví dụ câu tiếng Anh...")

        self.txt_ex_meaning = QLineEdit()
        self.txt_ex_meaning.setPlaceholderText("Dịch câu ví dụ...")

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Chủ đề (Environment, Family, Technology...)")

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Dùng chung cho các khối", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        # Audio file đính kèm
        audio_layout = QHBoxLayout()
        self.txt_audio = QLineEdit()
        self.txt_audio.setPlaceholderText("Đường dẫn file âm thanh phát âm (nếu có)")
        self.txt_audio.setReadOnly(True)
        btn_browse_audio = QPushButton("Chọn file")
        btn_browse_audio.setProperty("class", "btn-secondary")
        btn_browse_audio.clicked.connect(self._browse_audio)
        audio_layout.addWidget(self.txt_audio)
        audio_layout.addWidget(btn_browse_audio)

        form.addRow("Từ tiếng Anh (*):", self.txt_word)
        form.addRow("Phiên âm IPA:", self.txt_ipa)
        form.addRow("Từ loại:", self.cbo_pos)
        form.addRow("Nghĩa tiếng Việt (*):", self.txt_meaning)
        form.addRow("Ví dụ câu:", self.txt_example)
        form.addRow("Dịch nghĩa ví dụ:", self.txt_ex_meaning)
        form.addRow("Chủ đề (Topic):", self.txt_topic)
        form.addRow("Khối lớp:", self.cbo_grade)
        form.addRow("File phát âm:", audio_layout)

        layout.addWidget(card)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Lưu")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

    def _browse_audio(self):
        f, _ = QFileDialog.getOpenFileName(self, "Chọn file âm thanh", "", "Audio Files (*.mp3 *.wav *.m4a)")
        if f:
            self.txt_audio.setText(f)

    def _fill_data(self, data: dict):
        self.txt_word.setText(data.get("word") or "")
        self.txt_ipa.setText(data.get("ipa") or "")

        pos = data.get("part_of_speech") or ""
        for i in range(self.cbo_pos.count()):
            if pos.lower() in self.cbo_pos.itemText(i).lower():
                self.cbo_pos.setCurrentIndex(i)
                break

        self.txt_meaning.setText(data.get("meaning") or "")
        self.txt_example.setText(data.get("example") or "")
        self.txt_ex_meaning.setText(data.get("example_meaning") or "")
        self.txt_topic.setText(data.get("topic") or "")

        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break

        self.txt_audio.setText(data.get("audio_path") or "")

    def get_data(self) -> dict:
        return {
            "word": self.txt_word.text().strip(),
            "ipa": self.txt_ipa.text().strip(),
            "part_of_speech": self.cbo_pos.currentText().split(" ")[0].lower(),
            "meaning": self.txt_meaning.text().strip(),
            "example": self.txt_example.text().strip(),
            "example_meaning": self.txt_ex_meaning.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "audio_path": self.txt_audio.text().strip(),
        }

    def _on_save(self):
        data = self.get_data()
        if not data["word"] or not data["meaning"]:
            QMessageBox.warning(self, "Lỗi", "Từ tiếng Anh và Nghĩa tiếng Việt không được để trống!")
            return
        self.accept()


class GrammarFormDialog(QDialog):
    """Biểu mẫu thêm/sửa chủ điểm ngữ pháp."""

    def __init__(self, parent=None, grammar_data: dict = None):
        super().__init__(parent)
        self.grammar_data = grammar_data or {}
        self.is_edit = bool(grammar_data and grammar_data.get("id"))
        self.setWindowTitle("Chỉnh sửa ngữ pháp" if self.is_edit else "Thêm chủ điểm ngữ pháp mới")
        self.setMinimumSize(620, 560)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.grammar_data)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("✏️ Chỉnh sửa chủ điểm ngữ pháp" if self.is_edit else "➕ Thêm chủ điểm ngữ pháp mới")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        card = QFrame()
        card.setProperty("class", "card-panel")
        form = QFormLayout(card)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Ví dụ: Present Perfect Tense, Conditional Type 1...")

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Chuyên đề: Tenses, Passive Voice, Relative Clauses...")

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Dùng chung", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        self.txt_formula = QTextEdit()
        self.txt_formula.setPlaceholderText("Công thức / Cấu trúc: (+) S + have/has + V3/ed...\n(-) S + have/has + not + V3/ed...")
        self.txt_formula.setFixedHeight(70)

        self.txt_usage = QTextEdit()
        self.txt_usage.setPlaceholderText("Cách sử dụng và quy tắc...")
        self.txt_usage.setFixedHeight(80)

        self.txt_examples = QTextEdit()
        self.txt_examples.setPlaceholderText("Ví dụ minh họa...")
        self.txt_examples.setFixedHeight(70)

        self.txt_mistakes = QTextEdit()
        self.txt_mistakes.setPlaceholderText("Các lỗi học sinh hay mắc phải (Common mistakes)...")
        self.txt_mistakes.setFixedHeight(60)

        self.txt_exercises = QTextEdit()
        self.txt_exercises.setPlaceholderText("Bài tập áp dụng / câu hỏi luyện tập...")
        self.txt_exercises.setFixedHeight(70)

        form.addRow("Tên chủ điểm (*):", self.txt_title)
        form.addRow("Chuyên đề:", self.txt_topic)
        form.addRow("Khối lớp:", self.cbo_grade)
        form.addRow("Công thức:", self.txt_formula)
        form.addRow("Cách sử dụng:", self.txt_usage)
        form.addRow("Ví dụ:", self.txt_examples)
        form.addRow("Lỗi thường gặp:", self.txt_mistakes)
        form.addRow("Bài tập liên quan:", self.txt_exercises)

        layout.addWidget(card)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Lưu")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

    def _fill_data(self, data: dict):
        self.txt_title.setText(data.get("title") or "")
        self.txt_topic.setText(data.get("topic") or "")
        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break
        self.txt_formula.setPlainText(data.get("formula") or "")
        self.txt_usage.setPlainText(data.get("usage_rules") or "")
        self.txt_examples.setPlainText(data.get("examples") or "")
        self.txt_mistakes.setPlainText(data.get("common_mistakes") or "")
        self.txt_exercises.setPlainText(data.get("related_exercises") or "")

    def get_data(self) -> dict:
        return {
            "title": self.txt_title.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "formula": self.txt_formula.toPlainText().strip(),
            "usage_rules": self.txt_usage.toPlainText().strip(),
            "examples": self.txt_examples.toPlainText().strip(),
            "common_mistakes": self.txt_mistakes.toPlainText().strip(),
            "related_exercises": self.txt_exercises.toPlainText().strip(),
        }

    def _on_save(self):
        if not self.txt_title.text().strip():
            QMessageBox.warning(self, "Lỗi", "Tên chủ điểm ngữ pháp không được để trống!")
            return
        self.accept()


class ReadingFormDialog(QDialog):
    """Biểu mẫu thêm/sửa bài đọc hiểu."""

    def __init__(self, parent=None, reading_data: dict = None):
        super().__init__(parent)
        self.reading_data = reading_data or {}
        self.is_edit = bool(reading_data and reading_data.get("id"))
        self.setWindowTitle("Chỉnh sửa bài đọc hiểu" if self.is_edit else "Thêm bài đọc hiểu mới")
        self.setMinimumSize(700, 600)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.reading_data)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("📖 Soạn bài đọc hiểu")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        top_form = QHBoxLayout()
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Tiêu đề bài đọc (*)...")
        top_form.addWidget(self.txt_title, 3)

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Chủ đề...")
        top_form.addWidget(self.txt_topic, 1)

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Khối dùng chung", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)
        top_form.addWidget(self.cbo_grade, 1)
        layout.addLayout(top_form)

        layout.addWidget(QLabel("<b>Nội dung bài đọc (Passage Content):</b>"))
        self.txt_content = QTextEdit()
        self.txt_content.setPlaceholderText("Dán hoặc gõ nội dung bài đọc tiếng Anh tại đây...")
        layout.addWidget(self.txt_content, 2)

        layout.addWidget(QLabel("<b>Câu hỏi đọc hiểu (Questions):</b>"))
        self.txt_questions = QTextEdit()
        self.txt_questions.setPlaceholderText("1. What is the main idea of the passage?\n2. According to paragraph 2...")
        self.txt_questions.setFixedHeight(90)
        layout.addWidget(self.txt_questions, 1)

        bottom_cols = QHBoxLayout()
        v_ans = QVBoxLayout()
        v_ans.addWidget(QLabel("<b>Đáp án (Answers):</b>"))
        self.txt_answers = QTextEdit()
        self.txt_answers.setPlaceholderText("1. A\n2. C...")
        self.txt_answers.setFixedHeight(70)
        v_ans.addWidget(self.txt_answers)
        bottom_cols.addLayout(v_ans, 1)

        v_exp = QVBoxLayout()
        v_exp.addWidget(QLabel("<b>Giải thích chi tiết (Explanation):</b>"))
        self.txt_exp = QTextEdit()
        self.txt_exp.setPlaceholderText("Dòng 3 đoạn 1 chỉ rõ...")
        self.txt_exp.setFixedHeight(70)
        v_exp.addWidget(self.txt_exp)
        bottom_cols.addLayout(v_exp, 2)

        layout.addLayout(bottom_cols)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Lưu bài đọc")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

    def _fill_data(self, data: dict):
        self.txt_title.setText(data.get("title") or "")
        self.txt_topic.setText(data.get("topic") or "")
        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break
        self.txt_content.setPlainText(data.get("content") or "")
        self.txt_questions.setPlainText(data.get("questions") or "")
        self.txt_answers.setPlainText(data.get("answers") or "")
        self.txt_exp.setPlainText(data.get("explanation") or "")

    def get_data(self) -> dict:
        return {
            "title": self.txt_title.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "content": self.txt_content.toPlainText().strip(),
            "questions": self.txt_questions.toPlainText().strip(),
            "answers": self.txt_answers.toPlainText().strip(),
            "explanation": self.txt_exp.toPlainText().strip(),
        }

    def _on_save(self):
        data = self.get_data()
        if not data["title"] or not data["content"]:
            QMessageBox.warning(self, "Lỗi", "Tiêu đề và nội dung bài đọc không được để trống!")
            return
        self.accept()


class ListeningFormDialog(QDialog):
    """Biểu mẫu thêm/sửa bài nghe."""

    def __init__(self, parent=None, listening_data: dict = None):
        super().__init__(parent)
        self.listening_data = listening_data or {}
        self.is_edit = bool(listening_data and listening_data.get("id"))
        self.selected_audio_file = None
        self.setWindowTitle("Chỉnh sửa bài nghe" if self.is_edit else "Thêm bài nghe mới")
        self.setMinimumSize(680, 580)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(self.listening_data)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("🎧 Soạn bài luyện nghe")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        top_form = QHBoxLayout()
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Tiêu đề bài nghe (*)...")
        top_form.addWidget(self.txt_title, 3)

        self.txt_topic = QLineEdit()
        self.txt_topic.setPlaceholderText("Chủ đề...")
        top_form.addWidget(self.txt_topic, 1)

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Khối dùng chung", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)
        top_form.addWidget(self.cbo_grade, 1)
        layout.addLayout(top_form)

        # File âm thanh
        audio_bar = QHBoxLayout()
        self.txt_audio = QLineEdit()
        self.txt_audio.setPlaceholderText("Chọn file âm thanh (.mp3, .wav)...")
        self.txt_audio.setReadOnly(True)
        btn_browse = QPushButton("Chọn file MP3/WAV (*)")
        btn_browse.setProperty("class", "btn-primary")
        btn_browse.clicked.connect(self._on_browse)
        audio_bar.addWidget(self.txt_audio)
        audio_bar.addWidget(btn_browse)
        layout.addLayout(audio_bar)

        layout.addWidget(QLabel("<b>Transcript (Lời thoại bài nghe):</b>"))
        self.txt_transcript = QTextEdit()
        self.txt_transcript.setPlaceholderText("Nhập lời thoại của bài nghe...")
        layout.addWidget(self.txt_transcript, 2)

        layout.addWidget(QLabel("<b>Câu hỏi nghe (Questions):</b>"))
        self.txt_questions = QTextEdit()
        self.txt_questions.setPlaceholderText("1. Where are they going?\n2. What time does the train leave?")
        self.txt_questions.setFixedHeight(80)
        layout.addWidget(self.txt_questions, 1)

        bottom_cols = QHBoxLayout()
        v_ans = QVBoxLayout()
        v_ans.addWidget(QLabel("<b>Đáp án:</b>"))
        self.txt_answers = QTextEdit()
        self.txt_answers.setFixedHeight(60)
        v_ans.addWidget(self.txt_answers)
        bottom_cols.addLayout(v_ans, 1)

        v_exp = QVBoxLayout()
        v_exp.addWidget(QLabel("<b>Giải thích:</b>"))
        self.txt_exp = QTextEdit()
        self.txt_exp.setFixedHeight(60)
        v_exp.addWidget(self.txt_exp)
        bottom_cols.addLayout(v_exp, 2)
        layout.addLayout(bottom_cols)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾 Lưu bài nghe")
        btn_save.setProperty("class", "btn-primary")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        layout.addLayout(footer)

    def _on_browse(self):
        f, _ = QFileDialog.getOpenFileName(self, "Chọn file âm thanh bài nghe", "", "Audio Files (*.mp3 *.wav)")
        if f:
            self.selected_audio_file = f
            self.txt_audio.setText(f)

    def _fill_data(self, data: dict):
        self.txt_title.setText(data.get("title") or "")
        self.txt_topic.setText(data.get("topic") or "")
        self.txt_audio.setText(data.get("audio_path") or "")
        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break
        self.txt_transcript.setPlainText(data.get("transcript") or "")
        self.txt_questions.setPlainText(data.get("questions") or "")
        self.txt_answers.setPlainText(data.get("answers") or "")
        self.txt_exp.setPlainText(data.get("explanation") or "")

    def get_data(self) -> dict:
        return {
            "title": self.txt_title.text().strip(),
            "topic": self.txt_topic.text().strip(),
            "grade_level": self.cbo_grade.currentData(),
            "audio_path": self.txt_audio.text().strip(),
            "transcript": self.txt_transcript.toPlainText().strip(),
            "questions": self.txt_questions.toPlainText().strip(),
            "answers": self.txt_answers.toPlainText().strip(),
            "explanation": self.txt_exp.toPlainText().strip(),
        }

    def _on_save(self):
        data = self.get_data()
        if not data["title"]:
            QMessageBox.warning(self, "Lỗi", "Tiêu đề bài nghe không được để trống!")
            return
        if not data["audio_path"] and not self.selected_audio_file:
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file âm thanh MP3 hoặc WAV!")
            return
        self.accept()


class MaterialsPage(QWidget):
    """Trang Quản lý Kho học liệu trung tâm."""

    PAGE_TITLE = "Kho học liệu"
    PAGE_SUBTITLE = "Kho từ vựng, ngữ pháp, bài đọc, bài nghe và tài liệu số giảng dạy"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_current_tab_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(12)

        # Top Bar: Audit & Backup
        top_bar = QHBoxLayout()
        lbl_info = QLabel("📚 Kho học liệu giảng dạy tiếng Anh (Hoạt động hoàn toàn Offline)")
        lbl_info.setStyleSheet("font-size: 13px; font-weight: bold; color: #1a237e;")
        top_bar.addWidget(lbl_info)

        top_bar.addStretch()

        btn_audit = QPushButton("🛡️ Kiểm tra tài liệu")
        btn_audit.setProperty("class", "btn-secondary")
        btn_audit.clicked.connect(self._on_audit_storage)
        top_bar.addWidget(btn_audit)

        btn_backup = QPushButton("💾 Sao lưu ZIP")
        btn_backup.setProperty("class", "btn-secondary")
        btn_backup.clicked.connect(self._on_backup_zip)
        top_bar.addWidget(btn_backup)

        main_layout.addLayout(top_bar)

        # Main 5 Tabs
        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self.load_current_tab_data)

        # Tab 1: Từ vựng
        self.tab_vocab = self._build_vocab_tab()
        self.tabs.addTab(self.tab_vocab, "🔤 Kho từ vựng")

        # Tab 2: Ngữ pháp
        self.tab_grammar = self._build_grammar_tab()
        self.tabs.addTab(self.tab_grammar, "📚 Kho ngữ pháp")

        # Tab 3: Đọc hiểu
        self.tab_reading = self._build_reading_tab()
        self.tabs.addTab(self.tab_reading, "📖 Kho đọc hiểu")

        # Tab 4: Bài nghe
        self.tab_listening = self._build_listening_tab()
        self.tabs.addTab(self.tab_listening, "🎧 Kho bài nghe")

        # Tab 5: Tài liệu số
        self.tab_docs = self._build_docs_tab()
        self.tabs.addTab(self.tab_docs, "📁 Kho tài liệu số")

        main_layout.addWidget(self.tabs)

    # ────────────────────────────────────────────────────────────
    # 1. TAB KHO TỪ VỰNG
    # ────────────────────────────────────────────────────────────
    def _build_vocab_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.txt_vocab_search = QLineEdit()
        self.txt_vocab_search.setPlaceholderText("🔍 Tìm từ, nghĩa tiếng Việt, ví dụ...")
        self.txt_vocab_search.textChanged.connect(self._load_vocab)
        bar.addWidget(self.txt_vocab_search, 3)

        self.cbo_vocab_grade = QComboBox()
        self.cbo_vocab_grade.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_vocab_grade.addItem(f"Khối {g}", g)
        self.cbo_vocab_grade.currentIndexChanged.connect(self._load_vocab)
        bar.addWidget(self.cbo_vocab_grade, 1)

        btn_add = QPushButton("➕ Thêm từ vựng")
        btn_add.setProperty("class", "btn-primary")
        btn_add.clicked.connect(self._on_add_vocab)
        bar.addWidget(btn_add)

        btn_speak = QPushButton("🔊 Phát âm")
        btn_speak.setProperty("class", "btn-secondary")
        btn_speak.clicked.connect(self._on_speak_vocab)
        bar.addWidget(btn_speak)

        btn_import = QPushButton("📥 Nhập Excel")
        btn_import.setProperty("class", "btn-secondary")
        btn_import.clicked.connect(self._on_import_vocab_excel)
        bar.addWidget(btn_import)

        btn_template = QPushButton("📤 Mẫu Excel")
        btn_template.setProperty("class", "btn-secondary")
        btn_template.clicked.connect(self._on_export_vocab_template)
        bar.addWidget(btn_template)

        layout.addLayout(bar)

        self.table_vocab = QTableWidget()
        self.table_vocab.setColumnCount(8)
        self.table_vocab.setHorizontalHeaderLabels(["STT", "Từ tiếng Anh", "Phiên âm IPA", "Từ loại", "Nghĩa tiếng Việt", "Ví dụ", "Chủ đề", "Khối"])
        self.table_vocab.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_vocab.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_vocab.verticalHeader().setVisible(False)
        self.table_vocab.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_vocab.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_vocab.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_vocab.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_vocab.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table_vocab.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.table_vocab.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table_vocab.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table_vocab.doubleClicked.connect(self._on_speak_vocab)
        layout.addWidget(self.table_vocab)

        bot = QHBoxLayout()
        self.lbl_vocab_cnt = QLabel("0 từ vựng")
        bot.addWidget(self.lbl_vocab_cnt)
        bot.addStretch()
        btn_edit = QPushButton("✏️ Sửa")
        btn_edit.setProperty("class", "btn-secondary")
        btn_edit.clicked.connect(self._on_edit_vocab)
        btn_del = QPushButton("🗑️ Xóa")
        btn_del.setProperty("class", "btn-danger")
        btn_del.clicked.connect(self._on_delete_vocab)
        bot.addWidget(btn_edit)
        bot.addWidget(btn_del)
        layout.addLayout(bot)

        return widget

    def _load_vocab(self):
        q = self.txt_vocab_search.text().strip()
        g = self.cbo_vocab_grade.currentData()
        self._vocab_list = VocabService.get_all_vocab(search_query=q, grade_filter=g)
        self.table_vocab.setRowCount(len(self._vocab_list))

        for idx, v in enumerate(self._vocab_list):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_word = QTableWidgetItem(v.get("word") or "")
            it_word.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_ipa = QTableWidgetItem(v.get("ipa") or "")
            it_pos = QTableWidgetItem(v.get("part_of_speech") or "")
            it_pos.setTextAlignment(Qt.AlignCenter)

            it_mean = QTableWidgetItem(v.get("meaning") or "")
            it_ex = QTableWidgetItem(v.get("example") or "")
            it_top = QTableWidgetItem(v.get("topic") or "")

            gr = v.get("grade_level")
            it_gr = QTableWidgetItem(f"Khối {gr}" if gr else "Chung")
            it_gr.setTextAlignment(Qt.AlignCenter)

            self.table_vocab.setItem(idx, 0, it_stt)
            self.table_vocab.setItem(idx, 1, it_word)
            self.table_vocab.setItem(idx, 2, it_ipa)
            self.table_vocab.setItem(idx, 3, it_pos)
            self.table_vocab.setItem(idx, 4, it_mean)
            self.table_vocab.setItem(idx, 5, it_ex)
            self.table_vocab.setItem(idx, 6, it_top)
            self.table_vocab.setItem(idx, 7, it_gr)

        self.lbl_vocab_cnt.setText(f"Hiển thị: {len(self._vocab_list)} từ vựng")

    def _on_add_vocab(self):
        dlg = VocabFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            VocabService.add_vocab(dlg.get_data())
            self._load_vocab()

    def _on_edit_vocab(self):
        row = self.table_vocab.currentRow()
        if row < 0 or row >= len(self._vocab_list):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn từ vựng muốn sửa.")
            return
        v = self._vocab_list[row]
        dlg = VocabFormDialog(self, vocab_data=v)
        if dlg.exec() == QDialog.Accepted:
            VocabService.update_vocab(v["id"], dlg.get_data())
            self._load_vocab()

    def _on_delete_vocab(self):
        row = self.table_vocab.currentRow()
        if row < 0 or row >= len(self._vocab_list):
            return
        v = self._vocab_list[row]
        reply = QMessageBox.question(self, "Xóa từ vựng", f"Bạn có chắc muốn xóa từ «{v['word']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            VocabService.delete_vocab(v["id"])
            self._load_vocab()

    def _on_speak_vocab(self):
        row = self.table_vocab.currentRow()
        if row < 0 or row >= len(self._vocab_list):
            return
        v = self._vocab_list[row]
        audio_p = v.get("audio_path")
        if audio_p and os.path.exists(audio_p):
            SharedAudioPlayer.play(audio_p)
        else:
            TTSManager.speak(v["word"])

    def _on_import_vocab_excel(self):
        f, _ = QFileDialog.getOpenFileName(self, "Nhập từ vựng từ Excel/CSV", "", "Excel / CSV (*.xlsx *.csv)")
        if not f:
            return
        res = VocabService.import_vocab_from_excel(f)
        msg = f"Đã nhập thành công {res['success']}/{res['total']} từ vựng."
        if res["errors"]:
            msg += "\n\nLỗi:\n" + "\n".join(res["errors"][:5])
        QMessageBox.information(self, "Kết quả nhập", msg)
        self._load_vocab()

    def _on_export_vocab_template(self):
        f, _ = QFileDialog.getSaveFileName(self, "Tải file mẫu Excel", "Mau_Nhap_Tu_Vung.xlsx", "Excel Files (*.xlsx)")
        if f:
            VocabService.export_vocab_template(f)
            QMessageBox.information(self, "Thành công", f"Đã lưu file mẫu tại:\n{f}")

    # ────────────────────────────────────────────────────────────
    # 2. TAB KHO NGỮ PHÁP
    # ────────────────────────────────────────────────────────────
    def _build_grammar_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.txt_grammar_search = QLineEdit()
        self.txt_grammar_search.setPlaceholderText("🔍 Tìm chủ điểm, công thức, cách dùng...")
        self.txt_grammar_search.textChanged.connect(self._load_grammar)
        bar.addWidget(self.txt_grammar_search, 3)

        self.cbo_grammar_grade = QComboBox()
        self.cbo_grammar_grade.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_grammar_grade.addItem(f"Khối {g}", g)
        self.cbo_grammar_grade.currentIndexChanged.connect(self._load_grammar)
        bar.addWidget(self.cbo_grammar_grade, 1)

        btn_add = QPushButton("➕ Thêm chủ điểm")
        btn_add.setProperty("class", "btn-primary")
        btn_add.clicked.connect(self._on_add_grammar)
        bar.addWidget(btn_add)

        layout.addLayout(bar)

        self.table_grammar = QTableWidget()
        self.table_grammar.setColumnCount(5)
        self.table_grammar.setHorizontalHeaderLabels(["STT", "Chủ điểm ngữ pháp", "Công thức chính", "Chuyên đề", "Khối"])
        self.table_grammar.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_grammar.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_grammar.verticalHeader().setVisible(False)
        self.table_grammar.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_grammar.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_grammar.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table_grammar.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_grammar.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_grammar.doubleClicked.connect(self._on_edit_grammar)
        layout.addWidget(self.table_grammar)

        bot = QHBoxLayout()
        self.lbl_grammar_cnt = QLabel("0 chủ điểm")
        bot.addWidget(self.lbl_grammar_cnt)
        bot.addStretch()
        btn_edit = QPushButton("✏️ Sửa / Xem chi tiết")
        btn_edit.setProperty("class", "btn-secondary")
        btn_edit.clicked.connect(self._on_edit_grammar)
        btn_del = QPushButton("🗑️ Xóa")
        btn_del.setProperty("class", "btn-danger")
        btn_del.clicked.connect(self._on_delete_grammar)
        bot.addWidget(btn_edit)
        bot.addWidget(btn_del)
        layout.addLayout(bot)

        return widget

    def _load_grammar(self):
        q = self.txt_grammar_search.text().strip()
        g = self.cbo_grammar_grade.currentData()
        self._grammar_list = GrammarService.get_all_grammar(search_query=q, grade_filter=g)
        self.table_grammar.setRowCount(len(self._grammar_list))

        for idx, gr in enumerate(self._grammar_list):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(gr.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_form = QTableWidgetItem(gr.get("formula") or "")
            it_top = QTableWidgetItem(gr.get("topic") or "")

            grade_val = gr.get("grade_level")
            it_gr = QTableWidgetItem(f"Khối {grade_val}" if grade_val else "Chung")
            it_gr.setTextAlignment(Qt.AlignCenter)

            self.table_grammar.setItem(idx, 0, it_stt)
            self.table_grammar.setItem(idx, 1, it_title)
            self.table_grammar.setItem(idx, 2, it_form)
            self.table_grammar.setItem(idx, 3, it_top)
            self.table_grammar.setItem(idx, 4, it_gr)

        self.lbl_grammar_cnt.setText(f"Hiển thị: {len(self._grammar_list)} chủ điểm ngữ pháp")

    def _on_add_grammar(self):
        dlg = GrammarFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            GrammarService.add_grammar(dlg.get_data())
            self._load_grammar()

    def _on_edit_grammar(self):
        row = self.table_grammar.currentRow()
        if row < 0 or row >= len(self._grammar_list):
            return
        g = self._grammar_list[row]
        dlg = GrammarFormDialog(self, grammar_data=g)
        if dlg.exec() == QDialog.Accepted:
            GrammarService.update_grammar(g["id"], dlg.get_data())
            self._load_grammar()

    def _on_delete_grammar(self):
        row = self.table_grammar.currentRow()
        if row < 0 or row >= len(self._grammar_list):
            return
        g = self._grammar_list[row]
        reply = QMessageBox.question(self, "Xóa chủ điểm", f"Bạn có chắc muốn xóa «{g['title']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            GrammarService.delete_grammar(g["id"])
            self._load_grammar()

    # ────────────────────────────────────────────────────────────
    # 3. TAB KHO ĐỌC HIỂU
    # ────────────────────────────────────────────────────────────
    def _build_reading_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.txt_reading_search = QLineEdit()
        self.txt_reading_search.setPlaceholderText("🔍 Tìm bài đọc hiểu, chủ đề...")
        self.txt_reading_search.textChanged.connect(self._load_reading)
        bar.addWidget(self.txt_reading_search, 3)

        self.cbo_reading_grade = QComboBox()
        self.cbo_reading_grade.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_reading_grade.addItem(f"Khối {g}", g)
        self.cbo_reading_grade.currentIndexChanged.connect(self._load_reading)
        bar.addWidget(self.cbo_reading_grade, 1)

        btn_add = QPushButton("➕ Thêm bài đọc")
        btn_add.setProperty("class", "btn-primary")
        btn_add.clicked.connect(self._on_add_reading)
        bar.addWidget(btn_add)
        layout.addLayout(bar)

        self.table_reading = QTableWidget()
        self.table_reading.setColumnCount(5)
        self.table_reading.setHorizontalHeaderLabels(["STT", "Tiêu đề bài đọc", "Số từ", "Chủ đề", "Khối"])
        self.table_reading.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_reading.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_reading.verticalHeader().setVisible(False)
        self.table_reading.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_reading.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table_reading.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_reading.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_reading.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_reading.doubleClicked.connect(self._on_edit_reading)
        layout.addWidget(self.table_reading)

        bot = QHBoxLayout()
        self.lbl_reading_cnt = QLabel("0 bài đọc")
        bot.addWidget(self.lbl_reading_cnt)
        bot.addStretch()
        btn_edit = QPushButton("✏️ Sửa / Xem chi tiết")
        btn_edit.setProperty("class", "btn-secondary")
        btn_edit.clicked.connect(self._on_edit_reading)
        btn_del = QPushButton("🗑️ Xóa")
        btn_del.setProperty("class", "btn-danger")
        btn_del.clicked.connect(self._on_delete_reading)
        bot.addWidget(btn_edit)
        bot.addWidget(btn_del)
        layout.addLayout(bot)

        return widget

    def _load_reading(self):
        q = self.txt_reading_search.text().strip()
        g = self.cbo_reading_grade.currentData()
        self._reading_list = ReadingService.get_all_reading(search_query=q, grade_filter=g)
        self.table_reading.setRowCount(len(self._reading_list))

        for idx, r in enumerate(self._reading_list):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(r.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_words = QTableWidgetItem(f"{r.get('word_count', 0)} từ")
            it_words.setTextAlignment(Qt.AlignCenter)

            it_top = QTableWidgetItem(r.get("topic") or "")

            gr = r.get("grade_level")
            it_gr = QTableWidgetItem(f"Khối {gr}" if gr else "Chung")
            it_gr.setTextAlignment(Qt.AlignCenter)

            self.table_reading.setItem(idx, 0, it_stt)
            self.table_reading.setItem(idx, 1, it_title)
            self.table_reading.setItem(idx, 2, it_words)
            self.table_reading.setItem(idx, 3, it_top)
            self.table_reading.setItem(idx, 4, it_gr)

        self.lbl_reading_cnt.setText(f"Hiển thị: {len(self._reading_list)} bài đọc hiểu")

    def _on_add_reading(self):
        dlg = ReadingFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            ReadingService.add_reading(dlg.get_data())
            self._load_reading()

    def _on_edit_reading(self):
        row = self.table_reading.currentRow()
        if row < 0 or row >= len(self._reading_list):
            return
        r = self._reading_list[row]
        dlg = ReadingFormDialog(self, reading_data=r)
        if dlg.exec() == QDialog.Accepted:
            ReadingService.update_reading(r["id"], dlg.get_data())
            self._load_reading()

    def _on_delete_reading(self):
        row = self.table_reading.currentRow()
        if row < 0 or row >= len(self._reading_list):
            return
        r = self._reading_list[row]
        reply = QMessageBox.question(self, "Xóa bài đọc", f"Bạn có chắc muốn xóa «{r['title']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            ReadingService.delete_reading(r["id"])
            self._load_reading()

    # ────────────────────────────────────────────────────────────
    # 4. TAB KHO BÀI NGHE
    # ────────────────────────────────────────────────────────────
    def _build_listening_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.txt_listen_search = QLineEdit()
        self.txt_listen_search.setPlaceholderText("🔍 Tìm bài nghe, chủ đề, transcript...")
        self.txt_listen_search.textChanged.connect(self._load_listening)
        bar.addWidget(self.txt_listen_search, 3)

        self.cbo_listen_grade = QComboBox()
        self.cbo_listen_grade.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_listen_grade.addItem(f"Khối {g}", g)
        self.cbo_listen_grade.currentIndexChanged.connect(self._load_listening)
        bar.addWidget(self.cbo_listen_grade, 1)

        btn_add = QPushButton("➕ Thêm bài nghe")
        btn_add.setProperty("class", "btn-primary")
        btn_add.clicked.connect(self._on_add_listening)
        bar.addWidget(btn_add)

        btn_play = QPushButton("▶️ Phát bài nghe")
        btn_play.setProperty("class", "btn-secondary")
        btn_play.clicked.connect(self._on_play_listening)
        bar.addWidget(btn_play)

        layout.addLayout(bar)

        self.table_listen = QTableWidget()
        self.table_listen.setColumnCount(5)
        self.table_listen.setHorizontalHeaderLabels(["STT", "Tiêu đề bài nghe", "Tệp âm thanh", "Chủ đề", "Khối"])
        self.table_listen.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_listen.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_listen.verticalHeader().setVisible(False)
        self.table_listen.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_listen.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table_listen.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_listen.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_listen.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_listen.doubleClicked.connect(self._on_play_listening)
        layout.addWidget(self.table_listen)

        bot = QHBoxLayout()
        self.lbl_listen_cnt = QLabel("0 bài nghe")
        bot.addWidget(self.lbl_listen_cnt)
        bot.addStretch()
        btn_edit = QPushButton("✏️ Sửa / Xem Transcript")
        btn_edit.setProperty("class", "btn-secondary")
        btn_edit.clicked.connect(self._on_edit_listening)
        btn_del = QPushButton("🗑️ Xóa")
        btn_del.setProperty("class", "btn-danger")
        btn_del.clicked.connect(self._on_delete_listening)
        bot.addWidget(btn_edit)
        bot.addWidget(btn_del)
        layout.addLayout(bot)

        return widget

    def _load_listening(self):
        q = self.txt_listen_search.text().strip()
        g = self.cbo_listen_grade.currentData()
        self._listen_list = ListeningService.get_all_listening(search_query=q, grade_filter=g)
        self.table_listen.setRowCount(len(self._listen_list))

        for idx, l in enumerate(self._listen_list):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(l.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            filename = os.path.basename(l.get("audio_path") or "")
            it_file = QTableWidgetItem(f"🎵 {filename}")

            it_top = QTableWidgetItem(l.get("topic") or "")

            gr = l.get("grade_level")
            it_gr = QTableWidgetItem(f"Khối {gr}" if gr else "Chung")
            it_gr.setTextAlignment(Qt.AlignCenter)

            self.table_listen.setItem(idx, 0, it_stt)
            self.table_listen.setItem(idx, 1, it_title)
            self.table_listen.setItem(idx, 2, it_file)
            self.table_listen.setItem(idx, 3, it_top)
            self.table_listen.setItem(idx, 4, it_gr)

        self.lbl_listen_cnt.setText(f"Hiển thị: {len(self._listen_list)} bài nghe")

    def _on_add_listening(self):
        dlg = ListeningFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            ListeningService.add_listening(dlg.get_data(), source_audio_file=dlg.selected_audio_file)
            self._load_listening()

    def _on_edit_listening(self):
        row = self.table_listen.currentRow()
        if row < 0 or row >= len(self._listen_list):
            return
        l = self._listen_list[row]
        dlg = ListeningFormDialog(self, listening_data=l)
        if dlg.exec() == QDialog.Accepted:
            ListeningService.update_listening(l["id"], dlg.get_data(), new_audio_file=dlg.selected_audio_file)
            self._load_listening()

    def _on_delete_listening(self):
        row = self.table_listen.currentRow()
        if row < 0 or row >= len(self._listen_list):
            return
        l = self._listen_list[row]
        reply = QMessageBox.question(self, "Xóa bài nghe", f"Bạn có chắc muốn xóa «{l['title']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            ListeningService.delete_listening(l["id"])
            self._load_listening()

    def _on_play_listening(self):
        row = self.table_listen.currentRow()
        if row < 0 or row >= len(self._listen_list):
            return
        l = self._listen_list[row]
        SharedAudioPlayer.play(l.get("audio_path"))

    # ────────────────────────────────────────────────────────────
    # 5. TAB KHO TÀI LIỆU SỐ
    # ────────────────────────────────────────────────────────────
    def _build_docs_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        self.txt_doc_search = QLineEdit()
        self.txt_doc_search.setPlaceholderText("🔍 Tìm tài liệu số...")
        self.txt_doc_search.textChanged.connect(self._load_docs)
        bar.addWidget(self.txt_doc_search, 3)

        self.cbo_doc_cat = QComboBox()
        self.cbo_doc_cat.addItems(["Tất cả định dạng", "PDF", "Word", "Hình ảnh", "Âm thanh", "Khác"])
        self.cbo_doc_cat.currentIndexChanged.connect(self._load_docs)
        bar.addWidget(self.cbo_doc_cat, 1)

        self.cbo_doc_grade = QComboBox()
        self.cbo_doc_grade.addItem("Tất cả khối", 0)
        for g in range(6, 13):
            self.cbo_doc_grade.addItem(f"Khối {g}", g)
        self.cbo_doc_grade.currentIndexChanged.connect(self._load_docs)
        bar.addWidget(self.cbo_doc_grade, 1)

        btn_upload = QPushButton("➕ Tải lên tài liệu")
        btn_upload.setProperty("class", "btn-primary")
        btn_upload.clicked.connect(self._on_upload_doc)
        bar.addWidget(btn_upload)

        btn_open = QPushButton("👁️ Mở tệp")
        btn_open.setProperty("class", "btn-secondary")
        btn_open.clicked.connect(self._on_open_doc)
        bar.addWidget(btn_open)

        layout.addLayout(bar)

        self.table_docs = QTableWidget()
        self.table_docs.setColumnCount(6)
        self.table_docs.setHorizontalHeaderLabels(["STT", "Tên tài liệu", "Định dạng", "Dung lượng", "Khối", "Mô tả / Thẻ"])
        self.table_docs.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_docs.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_docs.verticalHeader().setVisible(False)
        self.table_docs.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_docs.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table_docs.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_docs.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_docs.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_docs.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.table_docs.doubleClicked.connect(self._on_open_doc)
        layout.addWidget(self.table_docs)

        bot = QHBoxLayout()
        self.lbl_doc_cnt = QLabel("0 tài liệu")
        bot.addWidget(self.lbl_doc_cnt)
        bot.addStretch()
        btn_del = QPushButton("🗑️ Xóa tài liệu")
        btn_del.setProperty("class", "btn-danger")
        btn_del.clicked.connect(self._on_delete_doc)
        bot.addWidget(btn_del)
        layout.addLayout(bot)

        return widget

    def _load_docs(self):
        q = self.txt_doc_search.text().strip()
        cat = self.cbo_doc_cat.currentText()
        g = self.cbo_doc_grade.currentData()
        self._doc_list = DocumentService.get_all_documents(search_query=q, category_filter=cat, grade_filter=g)
        self.table_docs.setRowCount(len(self._doc_list))

        cat_icons = {"PDF": "📄 PDF", "Word": "📝 Word", "Hình ảnh": "🖼️ Ảnh", "Âm thanh": "🎵 Audio", "Khác": "📁 Khác"}

        for idx, d in enumerate(self._doc_list):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_title = QTableWidgetItem(d.get("title") or "")
            it_title.setFont(QFont("Segoe UI", 9, QFont.Bold))

            c_name = d.get("category") or "Khác"
            it_cat = QTableWidgetItem(cat_icons.get(c_name, c_name))
            it_cat.setTextAlignment(Qt.AlignCenter)

            sz = round((d.get("file_size") or 0) / 1024, 1)
            it_sz = QTableWidgetItem(f"{sz} KB")
            it_sz.setTextAlignment(Qt.AlignCenter)

            gr = d.get("grade_level")
            it_gr = QTableWidgetItem(f"Khối {gr}" if gr else "Chung")
            it_gr.setTextAlignment(Qt.AlignCenter)

            it_desc = QTableWidgetItem(d.get("description") or d.get("tags") or "")

            self.table_docs.setItem(idx, 0, it_stt)
            self.table_docs.setItem(idx, 1, it_title)
            self.table_docs.setItem(idx, 2, it_cat)
            self.table_docs.setItem(idx, 3, it_sz)
            self.table_docs.setItem(idx, 4, it_gr)
            self.table_docs.setItem(idx, 5, it_desc)

        self.lbl_doc_cnt.setText(f"Hiển thị: {len(self._doc_list)} tài liệu")

    def _on_upload_doc(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Tải lên tài liệu", "", "Tài liệu (*.pdf *.docx *.doc *.png *.jpg *.mp3 *.wav);;Tất cả (*.*)")
        if not files:
            return
        for f in files:
            DocumentService.add_document(f)
        self._load_docs()

    def _on_open_doc(self):
        row = self.table_docs.currentRow()
        if row < 0 or row >= len(self._doc_list):
            return
        d = self._doc_list[row]
        p = d.get("file_path")
        if p and os.path.exists(p):
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))
        else:
            QMessageBox.warning(self, "Không tìm thấy", "Tệp tin không tồn tại!")

    def _on_delete_doc(self):
        row = self.table_docs.currentRow()
        if row < 0 or row >= len(self._doc_list):
            return
        d = self._doc_list[row]
        reply = QMessageBox.question(self, "Xóa tài liệu", f"Bạn có chắc muốn xóa «{d['title']}»?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            DocumentService.delete_document(d["id"])
            self._load_docs()

    # ────────────────────────────────────────────────────────────
    # 6. SAO LƯU & KIỂM TRA TÀI LIỆU
    # ────────────────────────────────────────────────────────────
    def _on_audit_storage(self):
        res = StorageAuditService.verify_all_attachments()
        msg = (
            f"📊 KẾT QUẢ KIỂM TRA ĐƯỜNG DẪN TÀI LIỆU:\n\n"
            f"• Tổng số tệp tin tham chiếu: {res['total_count']}\n"
            f"• Tệp tin hợp lệ trên máy: {res['valid_count']}\n"
            f"• Tệp tin bị thất lạc: {res['missing_count']}\n"
            f"• Tổng dung lượng lưu trữ: {res['total_size_mb']} MB"
        )
        if res["missing_count"] > 0:
            msg += "\n\n⚠️ Danh sách tệp bị thiếu:\n"
            for m in res["missing_list"][:5]:
                msg += f"- [{m['type']}] {m['name']}\n"
        QMessageBox.information(self, "Kiểm tra tài liệu", msg)

    def _on_backup_zip(self):
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_zip = f"Sao_luu_Hoc_lieu_{now_str}.zip"
        filepath, _ = QFileDialog.getSaveFileName(self, "Sao lưu kho học liệu dạng ZIP", default_zip, "ZIP Files (*.zip)")
        if not filepath:
            return
        ok, msg = StorageAuditService.backup_materials_to_zip(filepath)
        if ok:
            QMessageBox.information(self, "Sao lưu thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi sao lưu", msg)

    def load_current_tab_data(self):
        idx = self.tabs.currentIndex()
        if idx == 0:
            self._load_vocab()
        elif idx == 1:
            self._load_grammar()
        elif idx == 2:
            self._load_reading()
        elif idx == 3:
            self._load_listening()
        elif idx == 4:
            self._load_docs()
