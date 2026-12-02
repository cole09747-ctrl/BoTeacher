"""Kiểm thử cấu hình phát hành macOS Ventura 13.0, import module, xuất Word/Excel và Qt."""

import os
import platform
import re
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


class TestMacosReleaseConfiguration(unittest.TestCase):

    def test_01_requirements_macos_pinned_for_ventura_13(self):
        """Kiểm tra requirements-macos.txt ghim đồng bộ bộ PySide6 6.8.3 hỗ trợ macOS 12/13."""
        req_mac = (BASE_DIR / "requirements-macos.txt").read_text(encoding="utf-8")
        for pkg in ("PySide6==6.8.3", "PySide6-Essentials==6.8.3", "PySide6-Addons==6.8.3", "shiboken6==6.8.3"):
            self.assertIn(pkg, req_mac, f"Thiếu {pkg} trong requirements-macos.txt")

        # Đảm bảo requirements.txt của Windows không bị sửa đổi
        req_win = (BASE_DIR / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("pyttsx3", req_win)
        self.assertNotIn("PySide6==6.8.3", req_win)

    def test_02_macos_spec_and_workflow_consistency(self):
        """Kiểm tra EnglishTeachingCenter-macos.spec và workflow GitHub Actions."""
        spec_text = (BASE_DIR / "EnglishTeachingCenter-macos.spec").read_text(encoding="utf-8")
        self.assertIn("target_arch='arm64'", spec_text)
        self.assertIn("'LSMinimumSystemVersion': '13.0'", spec_text)
        self.assertIn("'PySide6.QtWidgets'", spec_text)
        self.assertIn("'PySide6.QtMultimedia'", spec_text)
        self.assertIn("'PySide6.QtPrintSupport'", spec_text)
        self.assertIn("EnglishTeachingCenter.app", spec_text)

        wf_text = (BASE_DIR / ".github" / "workflows" / "build-macos-arm64.yml").read_text(encoding="utf-8")
        self.assertIn("runs-on: macos-15", wf_text)
        self.assertIn("EnglishTeachingCenter-macos.spec", wf_text)
        # Không được truyền --target-arch khi build bằng .spec
        for line in wf_text.splitlines():
            if "pyinstaller" in line and "EnglishTeachingCenter-macos.spec" in line:
                self.assertNotIn("--target-arch", line)
                self.assertNotIn("--target-architecture", line)

    def test_03_core_imports_and_resources(self):
        """Kiểm tra import toàn bộ module ứng dụng, PySide6 và tài nguyên."""
        import sqlite3
        import openpyxl
        import docx
        from PySide6 import QtCore, QtGui, QtWidgets, QtPrintSupport, QtMultimedia, QtMultimediaWidgets
        import main
        from app.config import RESOURCES_DIR
        from app.utils.audio import SharedAudioPlayer
        from app.services.material_service import TTSManager

        self.assertTrue(callable(main.main))
        self.assertTrue(os.path.isfile(os.path.join(RESOURCES_DIR, "app_icon.png")))
        self.assertIsNotNone(SharedAudioPlayer)
        self.assertIsNotNone(TTSManager)
        self.assertIsNotNone(sqlite3.sqlite_version)
        self.assertIsNotNone(openpyxl.__version__)
        self.assertIsNotNone(docx.__version__)
        self.assertIsNotNone(QtMultimedia.QMediaPlayer)
        self.assertIsNotNone(QtMultimediaWidgets.QVideoWidget)
        self.assertIsNotNone(QtPrintSupport.QPrinter)
        self.assertIsNotNone(QtWidgets.QApplication)
        self.assertIsNotNone(QtGui.QPdfWriter)
        self.assertIsNotNone(QtCore.qVersion())

    def test_04_word_and_excel_exports(self):
        """Kiểm tra chức năng xuất Word (.docx) và Excel (.xlsx) hoạt động bình thường."""
        from app.database.models import create_tables
        from app.services.material_service import VocabService
        from app.services.student_service import StudentService
        from app.services.exam_service import ExamService
        from app.services.question_bank_service import QuestionBankService

        create_tables()

        # Tạo học sinh để kiểm tra xuất Excel danh sách học sinh
        StudentService.add_student({
            "student_code": f"HS_REL_{os.urandom(3).hex().upper()}",
            "full_name": "Học Sinh Kiểm Thử Excel",
            "date_of_birth": "2011-09-01",
            "gender": "Nữ",
            "school": "THCS Trưng Vương",
            "grade_level": 7,
            "parent_name": "Phụ Huynh Test",
            "phone": "0909123456",
            "status": "Đang học",
        })

        # Tạo câu hỏi + đề thi và xuất Word
        q_id = QuestionBankService.add_question({
            "question_code": f"Q_REL_{os.urandom(3).hex().upper()}",
            "grade_level": 8,
            "unit": "Unit 1",
            "skill": "Vocabulary",
            "question_type": "multiple_choice",
            "difficulty": "Nhận biết",
            "question_text": "Choose the best answer.",
            "option_a": "A",
            "option_b": "B",
            "option_c": "C",
            "option_d": "D",
            "correct_answer": "A",
            "explanation": "Test",
        })
        exam_id = ExamService.create_exam(
            {
                "title": "Test Release Export",
                "exam_type": "15_min",
                "grade_level": 8,
                "unit": "Unit 1",
                "duration_minutes": 15,
                "total_marks": 10.0,
                "instructions": "Test",
            },
            questions_list=[{"question_id": q_id, "marks": 10.0, "order_index": 1}],
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            students_xlsx = os.path.join(tmp_dir, "students_export.xlsx")
            ok, msg = StudentService.export_to_excel(students_xlsx)
            self.assertTrue(ok, msg)
            self.assertTrue(os.path.isfile(students_xlsx))
            self.assertGreater(os.path.getsize(students_xlsx), 1000)

            vocab_xlsx = os.path.join(tmp_dir, "vocab_template.xlsx")
            self.assertTrue(VocabService.export_vocab_template(vocab_xlsx))
            self.assertTrue(os.path.isfile(vocab_xlsx))
            self.assertGreater(os.path.getsize(vocab_xlsx), 1000)

            docx_path = os.path.join(tmp_dir, "exam_export.docx")
            ExamService.export_to_word(exam_id=exam_id, filepath=docx_path, mode="full")
            self.assertTrue(os.path.isfile(docx_path))
            self.assertGreater(os.path.getsize(docx_path), 1000)

    @unittest.skipUnless(sys.platform == "darwin", "Chỉ kiểm tra phiên bản PySide6/Qt macOS trên macOS")
    def test_05_macos_qt_version_and_offscreen_mainwindow(self):
        """Trên macOS: xác minh PySide6==6.8.3, Qt 6.8.x, arm64 và khởi tạo MainWindow offscreen."""
        import PySide6
        import shiboken6
        from PySide6.QtCore import qVersion
        from PySide6.QtWidgets import QApplication
        from app.database.models import create_tables
        from app.ui.main_window import MainWindow

        self.assertEqual(platform.machine(), "arm64")
        self.assertEqual(PySide6.__version__, "6.8.3")
        self.assertEqual(shiboken6.__version__, "6.8.3")
        self.assertTrue(re.match(r"^6\.8\.\d+$", qVersion()), f"Qt version không phải 6.8.x: {qVersion()}")

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        create_tables()
        app = QApplication.instance() or QApplication([])
        win = MainWindow()
        self.assertIsNotNone(win)
        win.close()
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
