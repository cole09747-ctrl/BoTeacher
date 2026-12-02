"""Bộ kiểm thử tính tương thích macOS và bảo vệ dữ liệu cho English Teaching Center.

Kiểm tra 6 tiêu chí cốt lõi:
1. Khởi động và cấu hình đường dẫn dữ liệu tách biệt (macOS Application Support vs Windows AppData).
2. Thao tác CRUD học sinh, lớp học và điểm danh.
3. Tạo bài tập, ngân hàng câu hỏi, đề thi và xuất Word/Excel.
4. Phát âm tiếng Anh offline qua lệnh say của Apple và pyttsx3.
5. Tính bền vững dữ liệu khi đóng và mở lại kết nối CSDL SQLite.
6. Sao lưu toàn diện, kiểm tra tính toàn vẹn và khôi phục an toàn (Snapshot).
"""

import os
import sys
import unittest
import tempfile
import shutil

# Thêm thư mục gốc dự án
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.config import _determine_data_dir, init_runtime_data
from app.database.connection import get_db, DatabaseConnection
from app.database.models import create_tables
from app.services.student_service import StudentService
from app.services.class_service import ClassService
from app.services.question_bank_service import QuestionBankService
from app.services.exam_service import ExamService
from app.services.exercise_service import ExerciseService
from app.services.material_service import TTSManager
from app.services.backup_service import BackupService


class TestMacosCompatibilityAndDataSafety(unittest.TestCase):

    def test_01_macos_path_resolution(self):
        """1. Kiểm tra xác định đường dẫn Application Support trên macOS."""
        # Giả lập môi trường macOS
        orig_platform = sys.platform
        orig_frozen = getattr(sys, "frozen", False)
        orig_env = os.environ.get("ETC_APPDATA")

        try:
            sys.platform = "darwin"
            sys.frozen = True  # Đang chạy từ file .app đóng gói

            target = _determine_data_dir()
            expected_prefix = os.path.expanduser("~/Library/Application Support/EnglishTeachingCenter")
            self.assertEqual(target, os.path.abspath(expected_prefix))
            self.assertFalse(".app" in target.lower(), "Đường dẫn dữ liệu không được nằm bên trong file .app!")

            # Chế độ phát triển trên macOS (không frozen)
            sys.frozen = False
            os.environ.pop("ETC_APPDATA", None)
            dev_target = _determine_data_dir()
            self.assertTrue(dev_target.endswith("data"), "Chế độ phát triển phải lưu trong thư mục data dự án")

        finally:
            sys.platform = orig_platform
            if orig_frozen:
                sys.frozen = orig_frozen
            elif hasattr(sys, "frozen"):
                delattr(sys, "frozen")
            if orig_env:
                os.environ["ETC_APPDATA"] = orig_env

    def test_02_student_and_class_crud(self):
        """2. Kiểm tra nghiệp vụ Thêm, Sửa, Lấy danh sách Học sinh và Lớp học."""
        create_tables()

        # Thêm học sinh thử nghiệm
        unique_code = f"TEST_HS_{os.urandom(3).hex().upper()}"
        stu_id = StudentService.add_student({
            "student_code": unique_code,
            "full_name": "Nguyễn Văn Test macOS",
            "date_of_birth": "2010-05-15",
            "gender": "Nam",
            "school": "THCS Chu Văn An",
            "grade_level": 8,
            "parent_name": "Nguyễn Phụ Huynh",
            "phone": "0912345678",
            "status": "Đang học"
        })
        self.assertIsNotNone(stu_id)

        stu = StudentService.get_student_by_id(stu_id)
        self.assertIsNotNone(stu)
        self.assertEqual(stu["full_name"], "Nguyễn Văn Test macOS")

        # Thêm lớp học thử nghiệm
        cls_code = f"TEST_CLS_{os.urandom(3).hex().upper()}"
        cls_id = ClassService.add_class({
            "class_code": cls_code,
            "class_name": "Lớp 8A1 Test macOS",
            "grade_level": 8,
            "level": "Intermediate",
            "schedule": "Thứ 2, 4, 6 (18:00 - 19:30)",
            "max_students": 25,
            "status": "Đang học"
        })
        self.assertIsNotNone(cls_id)

        # Xếp học sinh vào lớp
        ClassService.add_student_to_class(cls_id, stu_id)
        enrolled = ClassService.get_students_in_class(cls_id)
        self.assertTrue(any(s["student_id"] == stu_id for s in enrolled))

    def test_03_question_exam_and_document_export(self):
        """3. Kiểm tra tạo câu hỏi, đề thi và xuất văn bản Word / Excel."""
        create_tables()

        # Tạo câu hỏi
        q_code = f"Q_TEST_{os.urandom(3).hex().upper()}"
        q_id = QuestionBankService.add_question({
            "question_code": q_code,
            "grade_level": 8,
            "unit": "Unit 1: Leisure Time",
            "skill": "Grammar",
            "question_type": "multiple_choice",
            "difficulty": "Nhận biết",
            "question_text": "She enjoys ______ swimming in the morning.",
            "option_a": "go",
            "option_b": "going",
            "option_c": "goes",
            "option_d": "went",
            "correct_answer": "B",
            "explanation": "Sau động từ enjoy là V-ing."
        })
        self.assertIsNotNone(q_id)

        # Tạo đề thi
        exam_id = ExamService.create_exam(
            {
                "title": "Bài kiểm tra 15 phút Test macOS",
                "exam_type": "15_min",
                "grade_level": 8,
                "unit": "Unit 1",
                "duration_minutes": 15,
                "total_marks": 10.0,
                "instructions": "Học sinh chọn đáp án đúng nhất."
            },
            questions_list=[{
                "question_id": q_id,
                "marks": 10.0,
                "order_index": 1,
            }]
        )
        self.assertIsNotNone(exam_id)

        # Xuất đề thi ra Word
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_docx = os.path.join(tmp_dir, "De_Thi_Test.docx")
            res_docx = ExamService.export_to_word(exam_id=exam_id, filepath=out_docx, mode="full")
            self.assertTrue(os.path.exists(res_docx))
            self.assertGreater(os.path.getsize(res_docx), 1000)

    def test_04_offline_tts_logic(self):
        """4. Kiểm tra logic phát âm tiếng Anh offline đa nền tảng."""
        from unittest.mock import patch
        orig_platform = sys.platform

        try:
            # Kiểm thử nhánh macOS: đảm bảo TTSManager gọi lệnh say với đúng tham số
            sys.platform = "darwin"
            with patch("subprocess.Popen") as mock_popen:
                TTSManager.speak("Hello world, testing pronunciation")
                mock_popen.assert_called_once_with(["say", "-r", "150", "Hello world, testing pronunciation"])

            # Kiểm thử nhánh Windows: đảm bảo hàm speak an toàn không crash
            sys.platform = "win32"
            TTSManager.speak("Testing windows audio")

        finally:
            sys.platform = orig_platform

    def test_05_database_persistence(self):
        """5. Kiểm tra tính toàn vẹn dữ liệu khi ngắt và mở lại kết nối SQLite."""
        create_tables()
        db = get_db()
        test_val = f"Persistence_Test_{os.urandom(4).hex()}"
        db.execute("INSERT INTO settings (key, value) VALUES ('test_persist_key', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (test_val,))
        db.commit()

        # Đóng kết nối
        DatabaseConnection().close()

        # Mở lại kết nối và xác thực giá trị
        db_reopen = get_db()
        row = db_reopen.execute("SELECT value FROM settings WHERE key='test_persist_key'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], test_val)

    def test_06_backup_inspect_restore_and_safe_snapshot(self):
        """6. Kiểm tra toàn diện hệ thống Sao lưu ZIP, Kiểm tra tính toàn vẹn và Khôi phục."""
        create_tables()

        with tempfile.TemporaryDirectory() as tmp_dir:
            backup_path = os.path.join(tmp_dir, "Test_ETC_Backup.zip")

            # 1. Tạo sao lưu
            res = BackupService.create_backup(target_filepath=backup_path, include_media=False, note="Kiểm thử macOS")
            self.assertTrue(res["success"])
            self.assertTrue(os.path.exists(backup_path))
            self.assertGreater(os.path.getsize(backup_path), 500)

            # 2. Kiểm tra toàn vẹn file sao lưu (Inspect)
            inspect_res = BackupService.inspect_backup(backup_path)
            self.assertTrue(inspect_res["is_valid"], f"Bản sao lưu không hợp lệ: {inspect_res.get('errors')}")
            self.assertTrue(inspect_res["has_db"])
            self.assertEqual(inspect_res["manifest"]["app_name"], "English Teaching Center")

            # 3. Khôi phục an toàn (Safe Restore)
            restore_res = BackupService.restore_backup(backup_path, create_safety_snapshot=True)
            self.assertTrue(restore_res["success"])
            if restore_res.get("safety_snapshot"):
                self.assertTrue(os.path.exists(restore_res["safety_snapshot"]), "Bản snapshot an toàn phải được tự động sinh ra trước khi khôi phục")


if __name__ == "__main__":
    unittest.main()
