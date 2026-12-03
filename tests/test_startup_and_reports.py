"""Kiểm thử khởi động ứng dụng, Dashboard, Reports và bảo toàn dữ liệu SQLite.

Bao phủ các tình huống bắt buộc:
1. Mở ứng dụng lần đầu khi chưa có database.
2. Mở ứng dụng khi database đã tồn tại.
3. Mở lần đầu thành công, tạo dữ liệu, đóng ứng dụng và mở lại lần thứ 2, thứ 3.
4. Database có 0 học sinh (cả trường hợp 0 lớp học và trường hợp có lớp học trống).
5. Database có dữ liệu học sinh, lớp học, bài kiểm tra.
6. Database phiên bản cũ được nâng cấp lên phiên bản mới mà bảo toàn 100% dữ liệu.
7. Dashboard và Reports hiển thị đúng tổng số học sinh và các thống kê liên quan.
"""

import os
import sys
import sqlite3
import tempfile
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# Chạy Qt ở chế độ offscreen khi kiểm thử tự động không cần hiển thị cửa sổ
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
import app.config as cfg
import app.database.connection as db_conn
import app.services.report_service as report_mod
import app.services.exam_service as exam_mod
import app.services.backup_service as backup_mod
import app.services.material_service as material_mod
from app.database.models import create_tables
from app.services.student_service import StudentService
from app.services.class_service import ClassService
from app.services.report_service import ReportService
from app.ui.main_window import MainWindow


class _IsolatedAppEnv:
    """Chuyển hướng đường dẫn dữ liệu sang thư mục tạm để không đụng vào DB thật."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.db_path = os.path.join(self.root, "english_teaching.db")
        self.exports_dir = os.path.join(self.root, "exports")
        self.backups_dir = os.path.join(self.root, "backups")
        os.makedirs(self.exports_dir, exist_ok=True)
        os.makedirs(self.backups_dir, exist_ok=True)

        self._orig = {
            "cfg_DATA_DIR": cfg.DATA_DIR,
            "cfg_DB_PATH": cfg.DB_PATH,
            "cfg_EXPORTS_DIR": cfg.EXPORTS_DIR,
            "cfg_BACKUPS_DIR": cfg.BACKUPS_DIR,
            "conn_DATA_DIR": db_conn.DATA_DIR,
            "conn_DB_PATH": db_conn.DB_PATH,
            "rep_EXPORTS_DIR": report_mod.EXPORTS_DIR,
            "exam_EXPORTS_DIR": exam_mod.EXPORTS_DIR,
            "bak_DATA_DIR": backup_mod.DATA_DIR,
            "bak_DB_PATH": backup_mod.DB_PATH,
            "bak_BACKUPS_DIR": backup_mod.BACKUPS_DIR,
            "mat_DATA_DIR": material_mod.DATA_DIR,
        }

    def __enter__(self):
        db_conn.DatabaseConnection().close()
        cfg.DATA_DIR = self.root
        cfg.DB_PATH = self.db_path
        cfg.EXPORTS_DIR = self.exports_dir
        cfg.BACKUPS_DIR = self.backups_dir
        db_conn.DATA_DIR = self.root
        db_conn.DB_PATH = self.db_path
        report_mod.EXPORTS_DIR = self.exports_dir
        exam_mod.EXPORTS_DIR = self.exports_dir
        backup_mod.DATA_DIR = self.root
        backup_mod.DB_PATH = self.db_path
        backup_mod.BACKUPS_DIR = self.backups_dir
        material_mod.DATA_DIR = self.root
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        db_conn.DatabaseConnection().close()
        cfg.DATA_DIR = self._orig["cfg_DATA_DIR"]
        cfg.DB_PATH = self._orig["cfg_DB_PATH"]
        cfg.EXPORTS_DIR = self._orig["cfg_EXPORTS_DIR"]
        cfg.BACKUPS_DIR = self._orig["cfg_BACKUPS_DIR"]
        db_conn.DATA_DIR = self._orig["conn_DATA_DIR"]
        db_conn.DB_PATH = self._orig["conn_DB_PATH"]
        report_mod.EXPORTS_DIR = self._orig["rep_EXPORTS_DIR"]
        exam_mod.EXPORTS_DIR = self._orig["exam_EXPORTS_DIR"]
        backup_mod.DATA_DIR = self._orig["bak_DATA_DIR"]
        backup_mod.DB_PATH = self._orig["bak_DB_PATH"]
        backup_mod.BACKUPS_DIR = self._orig["bak_BACKUPS_DIR"]
        material_mod.DATA_DIR = self._orig["mat_DATA_DIR"]
        self._tmp.cleanup()


class TestStartupAndReports(unittest.TestCase):
    """Kiểm thử toàn diện luồng khởi động và thống kê báo cáo."""

    @classmethod
    def setUpClass(cls):
        cls.qapp = QApplication.instance() or QApplication([])

    def _simulate_app_launch(self) -> MainWindow:
        """Mô phỏng đúng trình tự khởi động trong main.py."""
        create_tables()
        window = MainWindow()
        return window

    def test_01_first_launch_without_database_and_zero_students(self):
        """1 & 4a. Mở ứng dụng lần đầu khi chưa có database (0 học sinh, 0 lớp)."""
        with _IsolatedAppEnv() as env:
            self.assertFalse(os.path.exists(env.db_path))

            window = self._simulate_app_launch()
            try:
                self.assertTrue(os.path.exists(env.db_path))

                dash = window._pages["dashboard"]
                self.assertEqual(dash._cards["students"].value_label.text(), "0")
                self.assertEqual(dash._cards["classes"].value_label.text(), "0")
                self.assertEqual(dash._cards["lessons"].value_label.text(), "0")
                self.assertEqual(dash._cards["exams"].value_label.text(), "0")

                rep = window._pages["reports"]
                self.assertEqual(rep.card_cls_total.findChild(type(dash._cards["students"].value_label), "metric_val").text(), "0")
            finally:
                window.close()
                window.deleteLater()
                self.qapp.processEvents()

    def test_02_relaunch_after_creating_empty_class_reproduces_and_passes(self):
        """2, 3 & 4b. Mở lần đầu OK -> tạo lớp học (0 học sinh) -> thoát -> mở lại nhiều lần."""
        with _IsolatedAppEnv() as env:
            # Lần mở thứ nhất: DB trống hoàn toàn
            win1 = self._simulate_app_launch()
            win1.close()
            win1.deleteLater()
            self.qapp.processEvents()

            # Người dùng tạo một lớp học mới khi chưa có học sinh nào
            cls_id = ClassService.add_class({
                "class_name": "IELTS Foundation 1",
                "grade_level": 8,
                "max_students": 20,
            })
            self.assertIsNotNone(cls_id)

            # Kiểm tra trực tiếp hàm tạo dữ liệu thống kê lớp trống
            report = ReportService.get_class_grade_report(cls_id)
            self.assertIsNotNone(report)
            self.assertIn("total_students", report)
            self.assertEqual(report["total_students"], 0)
            self.assertEqual(report["student_rows"], [])
            self.assertIsNone(report["class_average"])
            self.assertEqual(report["pass_rate"], 0.0)
            self.assertEqual(report["excellent_rate"], 0.0)

            # Đóng kết nối DB như khi thoát ứng dụng
            db_conn.DatabaseConnection().close()

            # Mở lại lần thứ 2 và lần thứ 3
            for _ in range(2):
                win_reopen = self._simulate_app_launch()
                try:
                    dash = win_reopen._pages["dashboard"]
                    self.assertEqual(dash._cards["students"].value_label.text(), "0")
                    self.assertEqual(dash._cards["classes"].value_label.text(), "1")

                    rep = win_reopen._pages["reports"]
                    lbl_total = rep.card_cls_total.findChild(type(dash._cards["students"].value_label), "metric_val")
                    self.assertEqual(lbl_total.text(), "0")
                finally:
                    win_reopen.close()
                    win_reopen.deleteLater()
                    self.qapp.processEvents()
                    db_conn.DatabaseConnection().close()

    def test_03_database_with_students_and_dashboard_stats(self):
        """5 & 7. Database có học sinh, lớp học: Dashboard và Reports hiển thị đúng số lượng."""
        with _IsolatedAppEnv():
            create_tables()

            cls_id = ClassService.add_class({
                "class_name": "English 9A",
                "grade_level": 9,
                "max_students": 25,
            })
            s1 = StudentService.add_student({
                "full_name": "Trần Minh Anh",
                "grade_level": 9,
                "school": "THCS Lê Quý Đôn",
            })
            s2 = StudentService.add_student({
                "full_name": "Lê Hoàng Nam",
                "grade_level": 9,
                "school": "THCS Chu Văn An",
            })
            ClassService.add_student_to_class(cls_id, s1)
            ClassService.add_student_to_class(cls_id, s2)

            report = ReportService.get_class_grade_report(cls_id)
            self.assertEqual(report["total_students"], 2)
            self.assertEqual(len(report["student_rows"]), 2)

            # Kiểm tra xuất Excel cho cả lớp có học sinh và lớp 0 học sinh
            empty_cls_id = ClassService.add_class({"class_name": "Empty Class", "grade_level": 7})
            xlsx_populated = ReportService.export_class_report_to_excel(cls_id)
            xlsx_empty = ReportService.export_class_report_to_excel(empty_cls_id)
            self.assertTrue(os.path.exists(xlsx_populated))
            self.assertTrue(os.path.exists(xlsx_empty))

            db_conn.DatabaseConnection().close()

            window = self._simulate_app_launch()
            try:
                dash = window._pages["dashboard"]
                self.assertEqual(dash._cards["students"].value_label.text(), "2")
                self.assertEqual(dash._cards["classes"].value_label.text(), "2")
                self.assertIn("2 học sinh", dash._welcome_msg.text())

                rep = window._pages["reports"]
                # Chuyển sang lớp có 2 học sinh trong combo box
                idx = rep.cbo_class.findData(cls_id)
                self.assertGreater(idx, 0)
                rep.cbo_class.setCurrentIndex(idx)
                lbl_total = rep.card_cls_total.findChild(type(dash._cards["students"].value_label), "metric_val")
                self.assertEqual(lbl_total.text(), "2")
            finally:
                window.close()
                window.deleteLater()
                self.qapp.processEvents()

    def test_04_legacy_database_upgrade_preserves_all_data(self):
        """6. Database phiên bản cũ được nâng cấp an toàn, không mất dữ liệu cũ và khởi động bình thường."""
        with _IsolatedAppEnv() as env:
            # Tạo DB cũ tối giản thiếu nhiều cột mới
            raw = sqlite3.connect(env.db_path)
            raw.executescript(
                """
                CREATE TABLE students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    date_of_birth TEXT,
                    gender TEXT,
                    parent_name TEXT,
                    phone TEXT,
                    parent_phone TEXT,
                    email TEXT,
                    address TEXT,
                    notes TEXT
                );
                CREATE TABLE classes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_name TEXT NOT NULL,
                    level TEXT,
                    schedule TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    max_students INTEGER DEFAULT 30,
                    status TEXT DEFAULT 'Đang học',
                    notes TEXT
                );
                CREATE TABLE class_students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    enrolled_date TEXT,
                    status TEXT DEFAULT 'Đang học'
                );
                CREATE TABLE exams (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    class_id INTEGER,
                    exam_date TEXT,
                    duration INTEGER,
                    total_marks REAL,
                    status TEXT DEFAULT 'draft',
                    notes TEXT
                );
                CREATE TABLE exam_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    score REAL,
                    notes TEXT
                );
                INSERT INTO students (id, full_name, phone) VALUES (1, 'Nguyễn Thị Bảo Toàn', '0901234567');
                INSERT INTO classes (id, class_name) VALUES (1, 'Lớp Cũ 7A');
                INSERT INTO class_students (class_id, student_id) VALUES (1, 1);
                INSERT INTO exams (id, title, class_id, exam_date, total_marks) VALUES (1, 'Kiểm tra cũ', 1, '2026-01-15', 10.0);
                INSERT INTO exam_results (exam_id, student_id, score, notes) VALUES (1, 1, 8.5, 'Tốt');
                """
            )
            raw.commit()
            raw.close()

            window = self._simulate_app_launch()
            try:
                # Dữ liệu cũ phải được giữ nguyên 100%
                students = StudentService.get_all_students()
                self.assertEqual(len(students), 1)
                self.assertEqual(students[0]["full_name"], "Nguyễn Thị Bảo Toàn")
                self.assertEqual(students[0]["phone"], "0901234567")

                classes = ClassService.get_all_classes()
                self.assertEqual(len(classes), 1)
                self.assertEqual(classes[0]["class_name"], "Lớp Cũ 7A")

                # Snapshot trước nâng cấp phải được tạo trong thư mục backups
                snaps = [f for f in os.listdir(env.backups_dir) if f.startswith("PreUpgrade_Snapshot_")]
                self.assertGreaterEqual(len(snaps), 1)

                dash = window._pages["dashboard"]
                self.assertEqual(dash._cards["students"].value_label.text(), "1")
                self.assertEqual(dash._cards["classes"].value_label.text(), "1")

                rep = window._pages["reports"]
                lbl_total = rep.card_cls_total.findChild(type(dash._cards["students"].value_label), "metric_val")
                self.assertEqual(lbl_total.text(), "1")

                # Kiểm tra phiên bản schema đã được ghi nhận an toàn
                ver = db_conn.get_db().execute("PRAGMA user_version").fetchone()[0]
                self.assertEqual(ver, 2)

                # Kiểm tra chuyển qua toàn bộ các trang trên MainWindow đều hoạt động
                for key in list(window._pages.keys()):
                    window._on_menu_clicked(key)
            finally:
                window.close()
                window.deleteLater()
                self.qapp.processEvents()

    def test_05_macos_and_windows_path_resolution_preserved(self):
        """Kiểm tra đường dẫn Application Support trên macOS Ventura / ARM64 và AppData trên Windows."""
        orig_platform = sys.platform
        orig_frozen = getattr(sys, "frozen", False)
        try:
            sys.platform = "darwin"
            sys.frozen = True
            target = cfg._determine_data_dir()
            expected = os.path.abspath(os.path.expanduser("~/Library/Application Support/EnglishTeachingCenter"))
            self.assertEqual(target, expected)

            sys.platform = "win32"
            sys.frozen = True
            win_target = cfg._determine_data_dir()
            self.assertTrue(win_target.endswith("EnglishTeachingCenter"))
        finally:
            sys.platform = orig_platform
            if orig_frozen:
                sys.frozen = orig_frozen
            elif hasattr(sys, "frozen"):
                delattr(sys, "frozen")


if __name__ == "__main__":
    unittest.main()
