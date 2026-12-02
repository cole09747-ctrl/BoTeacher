"""Dịch vụ quản lý Kho học liệu (Material Service).

Bao gồm:
1. Kho từ vựng (tra cứu, phát âm offline, nhập/xuất Excel)
2. Kho ngữ pháp (công thức, cách dùng, ví dụ, lỗi thường gặp)
3. Kho đọc hiểu (bài đọc, câu hỏi, đáp án, giải thích)
4. Kho nghe (file MP3/WAV, transcript, câu hỏi)
5. Kho tài liệu số (PDF, Word, Hình ảnh, Âm thanh)
6. Liên kết học liệu với giáo án, bài tập, đề thi
7. Phát âm offline qua pyttsx3 & QMediaPlayer
8. Kiểm tra tính toàn vẹn đường dẫn file và sao lưu ZIP.
"""

import os
import sys
import re
import csv
import json
import shutil
import uuid
import zipfile
import threading
import subprocess
from datetime import datetime

from app.config import DATA_DIR
from app.database.connection import get_db

MATERIALS_DIR = os.path.join(DATA_DIR, "materials")
AUDIO_DIR = os.path.join(MATERIALS_DIR, "audio")
DOCS_DIR = os.path.join(MATERIALS_DIR, "docs")
IMAGES_DIR = os.path.join(MATERIALS_DIR, "images")
BACKUPS_DIR = os.path.join(DATA_DIR, "backups")


# Khởi tạo các thư mục lưu trữ học liệu
for d in [MATERIALS_DIR, AUDIO_DIR, DOCS_DIR, IMAGES_DIR, BACKUPS_DIR]:
    os.makedirs(d, exist_ok=True)


class TTSManager:
    """Quản lý phát âm tiếng Anh offline đa nền tảng.

    - Trên macOS: Ưu tiên dùng lệnh native Apple '/usr/bin/say' (100% offline, giọng đọc tự nhiên, không cần cài pyobjc, không xung đột GUI thread).
    - Trên Windows: Giữ nguyên cơ chế pyttsx3 với SAPI5 ổn định.
    """

    _engine = None
    _lock = threading.Lock()

    @classmethod
    def get_engine(cls):
        if cls._engine is None:
            try:
                import pyttsx3
                cls._engine = pyttsx3.init()
                cls._engine.setProperty("rate", 145)  # Tốc độ đọc vừa phải cho học sinh
                # Ưu tiên giọng đọc tiếng Anh
                voices = cls._engine.getProperty("voices")
                for v in voices:
                    v_id = getattr(v, "id", "").lower()
                    v_name = getattr(v, "name", "").lower()
                    if "en" in v_id or "english" in v_name or "david" in v_name or "zira" in v_name or "samantha" in v_name or "alex" in v_name:
                        cls._engine.setProperty("voice", v.id)
                        break
            except Exception as e:
                # Không in lỗi ồn ào nếu trên macOS đang dùng lệnh say
                if sys.platform != "darwin":
                    print(f"Lỗi khởi tạo TTS Engine: {e}")
                cls._engine = None
        return cls._engine

    @classmethod
    def speak(cls, text: str):
        """Phát âm từ vựng tiếng Anh trong luồng riêng để không đơ giao diện."""
        if not text:
            return

        clean_text = str(text).strip()
        if not clean_text:
            return

        # 1. Trên macOS: Sử dụng lệnh native Apple 'say' (có sẵn 100% trên macOS M1/M2/M3, hoàn toàn offline)
        if sys.platform == "darwin":
            try:
                # Tốc độ 150 từ/phút chuẩn cho học sinh nghe rõ
                subprocess.Popen(["say", "-r", "150", clean_text])
                return
            except Exception as e:
                print(f"Lỗi gọi lệnh say trên macOS: {e}")
                # Fallback tiếp tục thử pyttsx3 nếu có

        # 2. Trên Windows và hệ điều hành khác: Dùng pyttsx3
        def _run():
            with cls._lock:
                try:
                    engine = cls.get_engine()
                    if engine:
                        engine.say(clean_text)
                        engine.runAndWait()
                except Exception as e:
                    print(f"Lỗi phát âm pyttsx3: {e}")

        threading.Thread(target=_run, daemon=True).start()


class VocabService:
    """Quản lý Kho từ vựng."""

    @staticmethod
    def add_vocab(data: dict) -> int:
        word = (data.get("word") or "").strip()
        meaning = (data.get("meaning") or "").strip()
        if not word:
            raise ValueError("Từ tiếng Anh không được để trống.")
        if not meaning:
            raise ValueError("Nghĩa tiếng Việt không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO vocab_repository (
                word, ipa, part_of_speech, meaning, example,
                example_meaning, audio_path, topic, grade_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                word,
                (data.get("ipa") or "").strip(),
                (data.get("part_of_speech") or "").strip(),
                meaning,
                (data.get("example") or "").strip(),
                (data.get("example_meaning") or "").strip(),
                (data.get("audio_path") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_vocab(vocab_id: int, data: dict) -> bool:
        word = (data.get("word") or "").strip()
        meaning = (data.get("meaning") or "").strip()
        if not word or not meaning:
            raise ValueError("Từ tiếng Anh và nghĩa không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        db.execute(
            """
            UPDATE vocab_repository SET
                word = ?,
                ipa = ?,
                part_of_speech = ?,
                meaning = ?,
                example = ?,
                example_meaning = ?,
                audio_path = ?,
                topic = ?,
                grade_level = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                word,
                (data.get("ipa") or "").strip(),
                (data.get("part_of_speech") or "").strip(),
                meaning,
                (data.get("example") or "").strip(),
                (data.get("example_meaning") or "").strip(),
                (data.get("audio_path") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
                vocab_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_vocab(vocab_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE material_type = 'vocab' AND material_id = ?", (vocab_id,))
        db.execute("DELETE FROM vocab_repository WHERE id = ?", (vocab_id,))
        db.commit()
        return True

    @staticmethod
    def get_vocab_by_id(vocab_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM vocab_repository WHERE id = ?", (vocab_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_all_vocab(search_query: str = "", grade_filter: int = None, topic_filter: str = None) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(word LIKE ? OR meaning LIKE ? OR topic LIKE ? OR example LIKE ?)")
            params.extend([q, q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if topic_filter and topic_filter not in ["Tất cả", "Tất cả chủ đề", ""]:
            conditions.append("topic = ?")
            params.append(topic_filter)

        sql = "SELECT * FROM vocab_repository"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY word ASC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]

    @staticmethod
    def get_vocab_topics() -> list[str]:
        db = get_db()
        cursor = db.execute("SELECT DISTINCT topic FROM vocab_repository WHERE topic IS NOT NULL AND topic != '' ORDER BY topic ASC")
        return [r[0] for r in cursor.fetchall()]

    @staticmethod
    def export_vocab_template(filepath: str) -> bool:
        """Tạo file Excel mẫu để giáo viên nhập từ vựng hàng loạt."""
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Mau_Nhap_Tu_Vung"

        headers = [
            "Từ tiếng Anh (*)",
            "Phiên âm IPA",
            "Từ loại (noun/verb/adj...)",
            "Nghĩa tiếng Việt (*)",
            "Ví dụ câu",
            "Nghĩa của ví dụ",
            "Chủ đề (Topic)",
            "Khối lớp (6-12)",
        ]
        ws.append(headers)

        header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")

        sample_rows = [
            ["environment", "/ɪnˈvaɪrənmənt/", "noun", "môi trường", "We should protect our environment.", "Chúng ta nên bảo vệ môi trường.", "Environment", 8],
            ["protect", "/prəˈtekt/", "verb", "bảo vệ", "Trees protect the soil from erosion.", "Cây xanh bảo vệ đất khỏi xói mòn.", "Environment", 8],
            ["pollution", "/pəˈluːʃn/", "noun", "sự ô nhiễm", "Air pollution is a serious problem.", "Ô nhiễm không khí là vấn đề nghiêm trọng.", "Environment", 8],
        ]
        for row in sample_rows:
            ws.append(row)

        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 5, 15)

        wb.save(filepath)
        return True

    @staticmethod
    def import_vocab_from_excel(filepath: str) -> dict:
        """Nhập danh sách từ vựng từ file Excel hoặc CSV."""
        if not os.path.exists(filepath):
            return {"total": 0, "success": 0, "errors": ["Không tìm thấy file."]}

        rows_to_process = []
        try:
            if filepath.lower().endswith(".csv"):
                with open(filepath, mode="r", encoding="utf-8-sig") as f:
                    reader = csv.reader(f)
                    all_rows = list(reader)
                    if all_rows:
                        rows_to_process = all_rows[1:]
            else:
                import openpyxl
                wb = openpyxl.load_workbook(filepath, data_only=True)
                ws = wb.active
                all_rows = list(ws.iter_rows(values_only=True))
                if all_rows:
                    for r in all_rows[1:]:
                        if any(c is not None and str(c).strip() for c in r):
                            rows_to_process.append([str(c).strip() if c is not None else "" for c in r])
        except Exception as e:
            return {"total": 0, "success": 0, "errors": [f"Lỗi đọc file: {str(e)}"]}

        success_cnt = 0
        errors = []

        for row_idx, r in enumerate(rows_to_process, start=2):
            if len(r) < 2:
                continue
            word = str(r[0]).strip() if len(r) > 0 else ""
            ipa = str(r[1]).strip() if len(r) > 1 else ""
            pos = str(r[2]).strip() if len(r) > 2 else ""
            meaning = str(r[3]).strip() if len(r) > 3 else ""
            example = str(r[4]).strip() if len(r) > 4 else ""
            ex_meaning = str(r[5]).strip() if len(r) > 5 else ""
            topic = str(r[6]).strip() if len(r) > 6 else ""
            raw_grade = str(r[7]).strip() if len(r) > 7 else ""

            if not word or not meaning:
                errors.append(f"Dòng {row_idx}: Bỏ qua do thiếu từ tiếng Anh hoặc nghĩa tiếng Việt.")
                continue

            grade_val = None
            if raw_grade:
                m = re.search(r"\d+", raw_grade)
                if m:
                    grade_val = int(m.group(0))

            try:
                VocabService.add_vocab({
                    "word": word,
                    "ipa": ipa,
                    "part_of_speech": pos,
                    "meaning": meaning,
                    "example": example,
                    "example_meaning": ex_meaning,
                    "topic": topic,
                    "grade_level": grade_val,
                })
                success_cnt += 1
            except Exception as e:
                errors.append(f"Dòng {row_idx} ({word}): {str(e)}")

        return {"total": len(rows_to_process), "success": success_cnt, "errors": errors}


class GrammarService:
    """Quản lý Kho ngữ pháp."""

    @staticmethod
    def add_grammar(data: dict) -> int:
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("Tên chủ điểm ngữ pháp không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO grammar_repository (
                title, formula, usage_rules, examples, common_mistakes,
                related_exercises, topic, grade_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                (data.get("formula") or "").strip(),
                (data.get("usage_rules") or "").strip(),
                (data.get("examples") or "").strip(),
                (data.get("common_mistakes") or "").strip(),
                (data.get("related_exercises") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_grammar(grammar_id: int, data: dict) -> bool:
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("Tên chủ điểm ngữ pháp không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        db.execute(
            """
            UPDATE grammar_repository SET
                title = ?,
                formula = ?,
                usage_rules = ?,
                examples = ?,
                common_mistakes = ?,
                related_exercises = ?,
                topic = ?,
                grade_level = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                title,
                (data.get("formula") or "").strip(),
                (data.get("usage_rules") or "").strip(),
                (data.get("examples") or "").strip(),
                (data.get("common_mistakes") or "").strip(),
                (data.get("related_exercises") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
                grammar_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_grammar(grammar_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE material_type = 'grammar' AND material_id = ?", (grammar_id,))
        db.execute("DELETE FROM grammar_repository WHERE id = ?", (grammar_id,))
        db.commit()
        return True

    @staticmethod
    def get_grammar_by_id(grammar_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM grammar_repository WHERE id = ?", (grammar_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_all_grammar(search_query: str = "", grade_filter: int = None, topic_filter: str = None) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR formula LIKE ? OR usage_rules LIKE ? OR topic LIKE ?)")
            params.extend([q, q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if topic_filter and topic_filter not in ["Tất cả", "Tất cả chủ đề", ""]:
            conditions.append("topic = ?")
            params.append(topic_filter)

        sql = "SELECT * FROM grammar_repository"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]


class ReadingService:
    """Quản lý Kho đọc hiểu."""

    @staticmethod
    def add_reading(data: dict) -> int:
        title = (data.get("title") or "").strip()
        content = (data.get("content") or "").strip()
        if not title:
            raise ValueError("Tiêu đề bài đọc không được để trống.")
        if not content:
            raise ValueError("Nội dung bài đọc không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None
        word_count = len(re.findall(r"\w+", content))

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO reading_repository (
                title, content, questions, answers, explanation,
                word_count, topic, grade_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                content,
                (data.get("questions") or "").strip(),
                (data.get("answers") or "").strip(),
                (data.get("explanation") or "").strip(),
                word_count,
                (data.get("topic") or "").strip(),
                grade_val,
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_reading(reading_id: int, data: dict) -> bool:
        title = (data.get("title") or "").strip()
        content = (data.get("content") or "").strip()
        if not title or not content:
            raise ValueError("Tiêu đề và nội dung bài đọc không được để trống.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None
        word_count = len(re.findall(r"\w+", content))

        db = get_db()
        db.execute(
            """
            UPDATE reading_repository SET
                title = ?,
                content = ?,
                questions = ?,
                answers = ?,
                explanation = ?,
                word_count = ?,
                topic = ?,
                grade_level = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                title,
                content,
                (data.get("questions") or "").strip(),
                (data.get("answers") or "").strip(),
                (data.get("explanation") or "").strip(),
                word_count,
                (data.get("topic") or "").strip(),
                grade_val,
                reading_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_reading(reading_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE material_type = 'reading' AND material_id = ?", (reading_id,))
        db.execute("DELETE FROM reading_repository WHERE id = ?", (reading_id,))
        db.commit()
        return True

    @staticmethod
    def get_reading_by_id(reading_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM reading_repository WHERE id = ?", (reading_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_all_reading(search_query: str = "", grade_filter: int = None, topic_filter: str = None) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR content LIKE ? OR topic LIKE ?)")
            params.extend([q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if topic_filter and topic_filter not in ["Tất cả", "Tất cả chủ đề", ""]:
            conditions.append("topic = ?")
            params.append(topic_filter)

        sql = "SELECT * FROM reading_repository"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]


class ListeningService:
    """Quản lý Kho bài nghe."""

    @staticmethod
    def add_listening(data: dict, source_audio_file: str = None) -> int:
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("Tiêu đề bài nghe không được để trống.")

        audio_path = (data.get("audio_path") or "").strip()
        if source_audio_file and os.path.exists(source_audio_file):
            filename = os.path.basename(source_audio_file)
            unique_name = f"listen_{uuid.uuid4().hex[:8]}_{filename}"
            dest = os.path.join(AUDIO_DIR, unique_name)
            shutil.copy2(source_audio_file, dest)
            audio_path = dest

        if not audio_path or not os.path.exists(audio_path):
            raise ValueError("Vui lòng chọn file âm thanh MP3 hoặc WAV cho bài nghe.")

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO listening_repository (
                title, audio_path, transcript, questions, answers,
                explanation, duration, topic, grade_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                audio_path,
                (data.get("transcript") or "").strip(),
                (data.get("questions") or "").strip(),
                (data.get("answers") or "").strip(),
                (data.get("explanation") or "").strip(),
                (data.get("duration") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_listening(listening_id: int, data: dict, new_audio_file: str = None) -> bool:
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("Tiêu đề bài nghe không được để trống.")

        audio_path = data.get("audio_path")
        if new_audio_file and os.path.exists(new_audio_file):
            filename = os.path.basename(new_audio_file)
            unique_name = f"listen_{uuid.uuid4().hex[:8]}_{filename}"
            dest = os.path.join(AUDIO_DIR, unique_name)
            shutil.copy2(new_audio_file, dest)
            audio_path = dest

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        db = get_db()
        db.execute(
            """
            UPDATE listening_repository SET
                title = ?,
                audio_path = ?,
                transcript = ?,
                questions = ?,
                answers = ?,
                explanation = ?,
                duration = ?,
                topic = ?,
                grade_level = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                title,
                audio_path,
                (data.get("transcript") or "").strip(),
                (data.get("questions") or "").strip(),
                (data.get("answers") or "").strip(),
                (data.get("explanation") or "").strip(),
                (data.get("duration") or "").strip(),
                (data.get("topic") or "").strip(),
                grade_val,
                listening_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_listening(listening_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE material_type = 'listening' AND material_id = ?", (listening_id,))
        db.execute("DELETE FROM listening_repository WHERE id = ?", (listening_id,))
        db.commit()
        return True

    @staticmethod
    def get_listening_by_id(listening_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM listening_repository WHERE id = ?", (listening_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_all_listening(search_query: str = "", grade_filter: int = None, topic_filter: str = None) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR transcript LIKE ? OR topic LIKE ?)")
            params.extend([q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if topic_filter and topic_filter not in ["Tất cả", "Tất cả chủ đề", ""]:
            conditions.append("topic = ?")
            params.append(topic_filter)

        sql = "SELECT * FROM listening_repository"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]


class DocumentService:
    """Quản lý Kho tài liệu số (PDF, Word, Ảnh, Âm thanh)."""

    @staticmethod
    def add_document(source_file: str, title: str = "", category: str = None, grade_level: int = None, description: str = "", tags: str = "") -> int:
        if not os.path.exists(source_file):
            raise FileNotFoundError(f"Không tìm thấy file: {source_file}")

        filename = os.path.basename(source_file)
        if not title:
            title = os.path.splitext(filename)[0]

        ext = os.path.splitext(filename)[1].lower()
        if not category:
            if ext in [".pdf"]:
                category = "PDF"
            elif ext in [".doc", ".docx"]:
                category = "Word"
            elif ext in [".png", ".jpg", ".jpeg", ".gif"]:
                category = "Hình ảnh"
            elif ext in [".mp3", ".wav", ".m4a"]:
                category = "Âm thanh"
            else:
                category = "Khác"

        # Quyết định thư mục đích
        if category == "Âm thanh":
            dest_dir = AUDIO_DIR
        elif category == "Hình ảnh":
            dest_dir = IMAGES_DIR
        else:
            dest_dir = DOCS_DIR

        unique_name = f"doc_{uuid.uuid4().hex[:8]}_{filename}"
        dest_path = os.path.join(dest_dir, unique_name)
        shutil.copy2(source_file, dest_path)
        file_size = os.path.getsize(dest_path)

        grade_val = int(grade_level) if grade_level not in [None, ""] else None

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO materials (
                title, category, file_path, file_size, description, tags, grade_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, category, dest_path, file_size, description.strip(), tags.strip(), grade_val),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def delete_document(material_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE material_type = 'material' AND material_id = ?", (material_id,))
        db.execute("DELETE FROM materials WHERE id = ?", (material_id,))
        db.commit()
        return True

    @staticmethod
    def get_all_documents(search_query: str = "", category_filter: str = None, grade_filter: int = None) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR description LIKE ? OR tags LIKE ?)")
            params.extend([q, q, q])

        if category_filter and category_filter not in ["Tất cả", "Tất cả định dạng", ""]:
            conditions.append("category = ?")
            params.append(category_filter)

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        sql = "SELECT * FROM materials"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]


class MaterialLinkService:
    """Quản lý liên kết học liệu với giáo án, bài tập, đề kiểm tra."""

    @staticmethod
    def link_material(material_type: str, material_id: int, target_type: str, target_id: int, notes: str = "") -> bool:
        db = get_db()
        db.execute(
            """
            INSERT OR REPLACE INTO material_links (material_type, material_id, target_type, target_id, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (material_type, material_id, target_type, target_id, notes),
        )
        db.commit()
        return True

    @staticmethod
    def unlink_material(link_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM material_links WHERE id = ?", (link_id,))
        db.commit()
        return True

    @staticmethod
    def get_materials_for_target(target_type: str, target_id: int) -> list[dict]:
        db = get_db()
        cursor = db.execute(
            "SELECT * FROM material_links WHERE target_type = ? AND target_id = ?",
            (target_type, target_id),
        )
        return [dict(r) for r in cursor.fetchall()]


class StorageAuditService:
    """Kiểm tra đường dẫn tài liệu và sao lưu kho học liệu."""

    @staticmethod
    def verify_all_attachments() -> dict:
        """Kiểm tra toàn bộ file đính kèm trong hệ thống."""
        db = get_db()
        checked_files = []
        missing_files = []

        # 1. Từ vựng có audio
        for r in db.execute("SELECT id, word, audio_path FROM vocab_repository WHERE audio_path IS NOT NULL AND audio_path != ''"):
            p = r["audio_path"]
            if os.path.exists(p):
                checked_files.append({"type": "Từ vựng (Audio)", "name": r["word"], "path": p, "size": os.path.getsize(p)})
            else:
                missing_files.append({"type": "Từ vựng (Audio)", "name": r["word"], "path": p})

        # 2. Bài nghe
        for r in db.execute("SELECT id, title, audio_path FROM listening_repository"):
            p = r["audio_path"]
            if os.path.exists(p):
                checked_files.append({"type": "Bài nghe", "name": r["title"], "path": p, "size": os.path.getsize(p)})
            else:
                missing_files.append({"type": "Bài nghe", "name": r["title"], "path": p})

        # 3. Tài liệu số (Materials)
        for r in db.execute("SELECT id, title, file_path FROM materials"):
            p = r["file_path"]
            if os.path.exists(p):
                checked_files.append({"type": "Tài liệu", "name": r["title"], "path": p, "size": os.path.getsize(p)})
            else:
                missing_files.append({"type": "Tài liệu", "name": r["title"], "path": p})

        total_bytes = sum(f.get("size", 0) for f in checked_files)
        total_mb = round(total_bytes / (1024 * 1024), 2)

        return {
            "total_count": len(checked_files) + len(missing_files),
            "valid_count": len(checked_files),
            "missing_count": len(missing_files),
            "missing_list": missing_files,
            "total_size_mb": total_mb,
        }

    @staticmethod
    def backup_materials_to_zip(output_zip_path: str) -> tuple[bool, str]:
        """Nén toàn bộ dữ liệu học liệu và tài liệu đính kèm thành file ZIP."""
        try:
            with zipfile.ZipFile(output_zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                # Nén thư mục materials
                if os.path.exists(MATERIALS_DIR):
                    for root, dirs, files in os.walk(MATERIALS_DIR):
                        for f in files:
                            full_path = os.path.join(root, f)
                            rel_path = os.path.relpath(full_path, DATA_DIR)
                            zipf.write(full_path, rel_path)

                # Nén thư mục lesson_attachments nếu có
                les_att_dir = os.path.join(DATA_DIR, "lesson_attachments")
                if os.path.exists(les_att_dir):
                    for root, dirs, files in os.walk(les_att_dir):
                        for f in files:
                            full_path = os.path.join(root, f)
                            rel_path = os.path.relpath(full_path, DATA_DIR)
                            zipf.write(full_path, rel_path)

            file_size_mb = round(os.path.getsize(output_zip_path) / (1024 * 1024), 2)
            return True, f"Sao lưu thành công! File lưu tại:\n{output_zip_path}\nDung lượng: {file_size_mb} MB"
        except Exception as e:
            return False, f"Lỗi khi sao lưu: {str(e)}"
