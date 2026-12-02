"""Dịch vụ Cài đặt, Sao lưu và Quản lý Dữ liệu (Backup & Data Management Service).

Cung cấp đầy đủ các chức năng:
1. Sao lưu toàn diện: Toàn bộ cơ sở dữ liệu SQLite và tất cả tài liệu số (audio, images, docs, attachments)
2. Kiểm tra tính hợp lệ và toàn vẹn của bản sao lưu trước khi khôi phục (Integrity Check)
3. Cơ chế bảo vệ dữ liệu: Tự động chụp snapshot an toàn trước khi khôi phục để không bao giờ mất dữ liệu cũ
4. Cấu hình sao lưu tự động (hàng ngày, hàng tuần, khi khởi động) và tự dọn dẹp bản sao lưu cũ
5. Quản lý cài đặt cấu hình hệ thống (Settings Key-Value)
6. Kiểm tra tính toàn vẹn của cơ sở dữ liệu (PRAGMA integrity_check, foreign_key_check)
7. Hướng dẫn chuyển dữ liệu sang máy tính khác (Data Migration Guide)
"""

import os
import sys
import json
import shutil
import zipfile
import sqlite3
import platform
from datetime import datetime

from app.config import (
    APP_NAME, APP_VERSION, APP_YEAR, DATA_DIR, DB_PATH
)
from app.database.connection import get_db, DatabaseConnection
from app.database.models import create_tables

BACKUPS_DIR = os.path.join(DATA_DIR, "backups")
os.makedirs(BACKUPS_DIR, exist_ok=True)


class SettingService:
    """Quản lý các thông số cài đặt hệ thống lưu trong bảng settings."""

    @staticmethod
    def get_setting(key: str, default: str = "") -> str:
        db = get_db()
        row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row and row[0] is not None else default

    @staticmethod
    def set_setting(key: str, value: str) -> bool:
        db = get_db()
        db.execute(
            """
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, datetime('now', 'localtime'))
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (key, str(value)),
        )
        db.commit()
        return True

    @staticmethod
    def get_all_settings() -> dict:
        db = get_db()
        rows = db.execute("SELECT key, value FROM settings").fetchall()
        return {r["key"]: r["value"] for r in rows}


class BackupService:
    """Xử lý toàn bộ logic sao lưu, kiểm tra tính toàn vẹn và khôi phục dữ liệu."""

    # ────────────────────────────────────────────────────────────
    # 1. SAO LƯU DỮ LIỆU TOÀN DIỆN (DATABASE & MEDIA ASSETS)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def create_backup(
        target_filepath: str = None,
        include_media: bool = True,
        note: str = "",
    ) -> dict:
        """Tạo một bản sao lưu nén (.zip) chứa toàn bộ SQLite DB và tài nguyên media."""
        if not os.path.exists(DB_PATH):
            raise FileNotFoundError("Không tìm thấy tệp cơ sở dữ liệu SQLite!")

        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        if not target_filepath:
            backup_dir = SettingService.get_setting("auto_backup_dir", BACKUPS_DIR)
            os.makedirs(backup_dir, exist_ok=True)
            target_filepath = os.path.join(backup_dir, f"ETC_Backup_{now_str}.zip")

        # Thu thập thống kê hiện tại để đưa vào manifest
        db = get_db()
        stu_cnt = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        cls_cnt = db.execute("SELECT COUNT(*) FROM classes").fetchone()[0]
        ex_cnt = db.execute("SELECT COUNT(*) FROM exams").fetchone()[0]
        q_cnt = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        les_cnt = db.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
        voc_cnt = db.execute("SELECT COUNT(*) FROM vocab_repository").fetchone()[0]

        manifest = {
            "app_name": APP_NAME,
            "app_version": APP_VERSION,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": note,
            "include_media": include_media,
            "statistics": {
                "students": stu_cnt,
                "classes": cls_cnt,
                "exams": ex_cnt,
                "questions": q_cnt,
                "lessons": les_cnt,
                "vocabulary": voc_cnt,
            },
            "db_size_bytes": os.path.getsize(DB_PATH),
            "os_info": f"{platform.system()} {platform.release()}",
            "format_version": "2.0",
        }

        # Đóng kết nối tạm thời hoặc flush checkpoint
        try:
            db.execute("PRAGMA wal_checkpoint(FULL)")
        except Exception:
            pass

        media_count = 0
        with zipfile.ZipFile(target_filepath, "w", zipfile.ZIP_DEFLATED) as zipf:
            # 1. Ghi tệp database
            zipf.write(DB_PATH, arcname="database/english_teaching.db")

            # 2. Ghi tài liệu số & đa phương tiện (nếu được chọn)
            if include_media:
                media_dirs = [
                    (os.path.join(DATA_DIR, "materials"), "materials"),
                    (os.path.join(DATA_DIR, "lesson_attachments"), "lesson_attachments"),
                ]
                for src_dir, arc_root in media_dirs:
                    if os.path.exists(src_dir):
                        for root, _, files in os.walk(src_dir):
                            for f in files:
                                full_p = os.path.join(root, f)
                                rel_p = os.path.relpath(full_p, src_dir)
                                arc_name = os.path.join(arc_root, rel_p).replace("\\", "/")
                                zipf.write(full_p, arcname=arc_name)
                                media_count += 1

            manifest["media_files_count"] = media_count

            # 3. Ghi manifest JSON
            zipf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

        # Cập nhật thời gian sao lưu gần nhất
        SettingService.set_setting("last_backup_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        return {
            "success": True,
            "filepath": target_filepath,
            "filesize": os.path.getsize(target_filepath),
            "manifest": manifest,
            "media_count": media_count,
        }

    # ────────────────────────────────────────────────────────────
    # 2. KIỂM TRA TÍNH TOÀN VẸN & HỢP LỆ TRƯỚC KHI KHÔI PHỤC
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def inspect_backup(filepath: str) -> dict:
        """Kiểm tra bản sao lưu có hợp lệ, không bị lỗi, và trích xuất thông tin chi tiết."""
        if not os.path.exists(filepath):
            return {"is_valid": False, "errors": ["Tệp sao lưu không tồn tại!"]}

        errors = []
        manifest = {}
        has_db = False

        try:
            with zipfile.ZipFile(filepath, "r") as zipf:
                # Kiểm tra độ toàn vẹn của file zip (CRC check)
                bad_file = zipf.testzip()
                if bad_file:
                    return {"is_valid": False, "errors": [f"Tệp ZIP bị hỏng tại tệp: {bad_file}"]}

                namelist = zipf.namelist()

                # Kiểm tra có file manifest
                if "manifest.json" in namelist:
                    try:
                        manifest_content = zipf.read("manifest.json").decode("utf-8")
                        manifest = json.loads(manifest_content)
                    except Exception as e:
                        errors.append(f"Không thể đọc thông tin manifest: {e}")

                # Kiểm tra có file database
                db_arcname = None
                for n in namelist:
                    if n in ["database/english_teaching.db", "english_teaching.db"] or n.endswith(".db"):
                        db_arcname = n
                        has_db = True
                        break

                if not has_db:
                    errors.append("Bản sao lưu không chứa tệp cơ sở dữ liệu SQLite (.db) hợp lệ!")
                else:
                    # Trích xuất thử database ra bộ nhớ hoặc file tạm để kiểm tra integrity
                    temp_dir = os.path.join(DATA_DIR, "temp_inspect")
                    os.makedirs(temp_dir, exist_ok=True)
                    temp_db = os.path.join(temp_dir, "test_check.db")
                    try:
                        with open(temp_db, "wb") as f_out:
                            f_out.write(zipf.read(db_arcname))

                        # Mở thử bằng sqlite3
                        con = sqlite3.connect(temp_db)
                        integrity_res = con.execute("PRAGMA integrity_check").fetchone()[0]
                        con.close()

                        if integrity_res.lower() != "ok":
                            errors.append(f"Cơ sở dữ liệu bên trong bị lỗi toàn vẹn: {integrity_res}")
                    except Exception as e:
                        errors.append(f"Tệp database không hợp lệ hoặc bị hỏng: {e}")
                    finally:
                        if os.path.exists(temp_db):
                            try: os.remove(temp_db)
                            except Exception: pass
                        if os.path.exists(temp_dir):
                            try: shutil.rmtree(temp_dir)
                            except Exception: pass

        except zipfile.BadZipFile:
            return {"is_valid": False, "errors": ["Tệp được chọn không phải là định dạng ZIP/Sao lưu hợp lệ!"]}
        except Exception as e:
            return {"is_valid": False, "errors": [f"Lỗi kiểm tra tệp sao lưu: {e}"]}

        is_valid = len(errors) == 0 and has_db
        return {
            "is_valid": is_valid,
            "manifest": manifest,
            "has_db": has_db,
            "errors": errors,
            "filepath": filepath,
            "filesize": os.path.getsize(filepath),
        }

    # ────────────────────────────────────────────────────────────
    # 3. KHÔI PHỤC DỮ LIỆU AN TOÀN (SAFE RESTORE & AUTO-SNAPSHOT)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def restore_backup(filepath: str, create_safety_snapshot: bool = True) -> dict:
        """Khôi phục dữ liệu từ bản sao lưu:

        - Kiểm tra tính hợp lệ trước khi thực hiện.
        - Tự động tạo bản snapshot dự phòng của dữ liệu HIỆN TẠI (đảm bảo không bao giờ mất dữ liệu).
        - Đóng kết nối SQLite hiện tại an toàn.
        - Khôi phục file database và các thư mục tài liệu.
        - Khởi động lại kết nối và chạy kiểm tra migration.
        """
        inspect_res = BackupService.inspect_backup(filepath)
        if not inspect_res.get("is_valid"):
            err_msg = "\n".join(inspect_res.get("errors", ["Bản sao lưu không hợp lệ!"]))
            raise ValueError(f"Không thể khôi phục bản sao lưu không hợp lệ:\n{err_msg}")

        # 1. Chụp snapshot an toàn dữ liệu hiện tại trước khi khôi phục
        snapshot_path = None
        if create_safety_snapshot and os.path.exists(DB_PATH):
            snap_time = datetime.now().strftime("%Y%m%d_%H%M%S")
            snapshot_path = os.path.join(BACKUPS_DIR, f"PreRestore_Snapshot_{snap_time}.zip")
            BackupService.create_backup(target_filepath=snapshot_path, include_media=True, note="Bản lưu an toàn tự động trước khi khôi phục")

        # 2. Đóng kết nối SQLite đang mở
        DatabaseConnection().close()

        # 3. Tiến hành giải nén khôi phục
        with zipfile.ZipFile(filepath, "r") as zipf:
            namelist = zipf.namelist()

            # Khôi phục file SQLite
            db_arcname = None
            for n in namelist:
                if n in ["database/english_teaching.db", "english_teaching.db"] or (n.endswith(".db") and "test" not in n):
                    db_arcname = n
                    break

            if db_arcname:
                os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
                with open(DB_PATH, "wb") as f_db:
                    f_db.write(zipf.read(db_arcname))

            # Khôi phục các thư mục media
            for member in namelist:
                if member.startswith("materials/") or member.startswith("lesson_attachments/"):
                    target_disk_path = os.path.join(DATA_DIR, member)
                    if member.endswith("/"):
                        os.makedirs(target_disk_path, exist_ok=True)
                    else:
                        os.makedirs(os.path.dirname(target_disk_path), exist_ok=True)
                        with open(target_disk_path, "wb") as f_media:
                            f_media.write(zipf.read(member))

        # 4. Mở lại database và kiểm tra cấu trúc/migration an toàn
        db_new = get_db()
        create_tables()

        # 5. Kiểm tra tính toàn vẹn sau khi khôi phục
        chk = db_new.execute("PRAGMA integrity_check").fetchone()[0]
        if chk.lower() != "ok":
            raise RuntimeError(f"Cảnh báo: Cơ sở dữ liệu sau khôi phục kiểm tra có lỗi: {chk}")

        return {
            "success": True,
            "restored_from": filepath,
            "safety_snapshot": snapshot_path,
            "manifest": inspect_res.get("manifest", {}),
        }

    # ────────────────────────────────────────────────────────────
    # 4. KIỂM TRA TÍNH TOÀN VẸN CƠ SỞ DỮ LIỆU HIỆN TẠI
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def check_database_integrity() -> dict:
        """Kiểm tra toàn vẹn cấu trúc SQLite và đếm số lượng bản ghi các bảng."""
        if not os.path.exists(DB_PATH):
            return {"status": "error", "message": "Không tìm thấy tệp cơ sở dữ liệu!"}

        db = get_db()
        integrity_res = db.execute("PRAGMA integrity_check").fetchall()
        fk_res = db.execute("PRAGMA foreign_key_check").fetchall()

        is_ok = len(integrity_res) == 1 and integrity_res[0][0].lower() == "ok"
        fk_ok = len(fk_res) == 0

        # Thống kê bản ghi các bảng
        counts = {}
        tables = [
            ("Học sinh (students)", "students"),
            ("Lớp học (classes)", "classes"),
            ("Giáo án (lessons)", "lessons"),
            ("Kho từ vựng (vocab_repository)", "vocab_repository"),
            ("Kho học liệu (materials)", "materials"),
            ("Ngân hàng câu hỏi (questions)", "questions"),
            ("Bài tập (exercises)", "exercises"),
            ("Đề kiểm tra (exams)", "exams"),
            ("Mã đề thi (exam_variants)", "exam_variants"),
            ("Kết quả làm bài (exam_results)", "exam_results"),
            ("Điểm danh (attendance)", "attendance"),
        ]
        for name, tb in tables:
            try:
                cnt = db.execute(f"SELECT COUNT(*) FROM {tb}").fetchone()[0]
                counts[name] = cnt
            except Exception:
                counts[name] = 0

        db_size = os.path.getsize(DB_PATH)
        return {
            "status": "ok" if (is_ok and fk_ok) else "warning",
            "integrity_message": integrity_res[0][0] if integrity_res else "Lỗi",
            "foreign_key_ok": fk_ok,
            "foreign_key_errors": len(fk_res),
            "table_counts": counts,
            "db_size_bytes": db_size,
            "db_size_formatted": f"{db_size / (1024 * 1024):.2f} MB" if db_size > 1024 * 1024 else f"{db_size / 1024:.1f} KB",
            "db_path": DB_PATH,
        }

    # ────────────────────────────────────────────────────────────
    # 5. LỊCH SỬ SAO LƯU & TỰ ĐỘNG SAO LƯU (AUTO BACKUP)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_backup_history() -> list[dict]:
        """Quét và lấy danh sách các bản sao lưu hiện có trong thư mục sao lưu."""
        backup_dir = SettingService.get_setting("auto_backup_dir", BACKUPS_DIR)
        if not os.path.exists(backup_dir):
            return []

        backups = []
        for f in os.listdir(backup_dir):
            if f.lower().endswith(".zip"):
                fpath = os.path.join(backup_dir, f)
                size_b = os.path.getsize(fpath)
                mtime = os.path.getmtime(fpath)
                dt_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")

                # Đọc nhanh manifest nếu có
                note = ""
                media_cnt = 0
                try:
                    with zipfile.ZipFile(fpath, "r") as z:
                        if "manifest.json" in z.namelist():
                            m_data = json.loads(z.read("manifest.json").decode("utf-8"))
                            note = m_data.get("note", "")
                            media_cnt = m_data.get("media_files_count", 0)
                except Exception:
                    pass

                size_str = f"{size_b / (1024 * 1024):.2f} MB" if size_b > 1024 * 1024 else f"{size_b / 1024:.1f} KB"
                backups.append({
                    "filename": f,
                    "filepath": fpath,
                    "filesize_bytes": size_b,
                    "filesize_str": size_str,
                    "created_at": dt_str,
                    "note": note,
                    "media_count": media_cnt,
                })

        # Sắp xếp mới nhất lên đầu
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups

    @staticmethod
    def check_and_run_auto_backup() -> bool:
        """Kiểm tra điều kiện và tự động sao lưu nếu đến lịch hẹn."""
        enabled = SettingService.get_setting("auto_backup_enabled", "0")
        if enabled != "1":
            return False

        freq = SettingService.get_setting("auto_backup_freq", "daily")
        last_str = SettingService.get_setting("last_backup_time", "")

        should_run = False
        if not last_str:
            should_run = True
        else:
            try:
                last_dt = datetime.strptime(last_str, "%Y-%m-%d %H:%M:%S")
                now = datetime.now()
                delta = now - last_dt
                if freq == "daily" and delta.total_seconds() >= 86400:
                    should_run = True
                elif freq == "weekly" and delta.total_seconds() >= 604800:
                    should_run = True
                elif freq == "on_startup":
                    should_run = True
            except Exception:
                should_run = True

        if should_run:
            try:
                BackupService.create_backup(note="Sao lưu tự động theo lịch hệ thống")
                # Giới hạn số lượng bản sao lưu nếu có cấu hình max_copies
                max_copies = int(SettingService.get_setting("auto_backup_max_copies", "10"))
                history = BackupService.get_backup_history()
                if len(history) > max_copies:
                    for old_b in history[max_copies:]:
                        # Chỉ xóa các bản sao lưu tự động cũ, không xóa snapshot
                        if "PreRestore" not in old_b["filename"]:
                            try:
                                os.remove(old_b["filepath"])
                            except Exception:
                                pass
                return True
            except Exception as e:
                print(f"Lỗi tự động sao lưu: {e}")
                return False

        return False
