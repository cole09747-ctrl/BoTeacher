"""Dịch vụ quản lý giáo án và bộ sách giáo khoa (Lesson Service).

Xử lý toàn bộ logic nghiệp vụ cho giáo án, bộ sách giáo khoa,
lưu trữ tệp đính kèm, sao chép giáo án, xuất Word (.docx) và PDF.
"""

import os
import json
import shutil
import uuid
from datetime import datetime
from app.config import DATA_DIR
from app.database.connection import get_db

LESSON_ATTACHMENTS_DIR = os.path.join(DATA_DIR, "lesson_attachments")


class TextbookService:
    """Quản lý các bộ sách giáo khoa."""

    @staticmethod
    def get_all_textbooks() -> list[dict]:
        db = get_db()
        cursor = db.execute("SELECT * FROM textbooks ORDER BY name ASC")
        return [dict(r) for r in cursor.fetchall()]

    @staticmethod
    def add_textbook(name: str, publisher: str = "", description: str = "") -> int:
        name = name.strip()
        if not name:
            raise ValueError("Tên bộ sách không được để trống.")
        db = get_db()
        check = db.execute("SELECT id FROM textbooks WHERE name = ?", (name,)).fetchone()
        if check:
            raise ValueError(f"Bộ sách «{name}» đã tồn tại trong hệ thống.")

        cursor = db.execute(
            "INSERT INTO textbooks (name, publisher, description) VALUES (?, ?, ?)",
            (name, publisher.strip(), description.strip()),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_textbook(textbook_id: int, name: str, publisher: str = "", description: str = "") -> bool:
        name = name.strip()
        if not name:
            raise ValueError("Tên bộ sách không được để trống.")
        db = get_db()
        check = db.execute("SELECT id FROM textbooks WHERE name = ? AND id != ?", (name, textbook_id)).fetchone()
        if check:
            raise ValueError(f"Bộ sách «{name}» đã trùng với một bộ sách khác.")

        db.execute(
            "UPDATE textbooks SET name = ?, publisher = ?, description = ? WHERE id = ?",
            (name, publisher.strip(), description.strip(), textbook_id),
        )
        db.commit()
        return True

    @staticmethod
    def delete_textbook(textbook_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM textbooks WHERE id = ?", (textbook_id,))
        db.commit()
        return True


class LessonService:
    """Dịch vụ quản lý giáo án."""

    @staticmethod
    def validate_lesson(data: dict) -> list[str]:
        errors = []
        title = (data.get("title") or "").strip()
        if not title:
            errors.append("Tên bài học không được để trống.")

        grade = data.get("grade_level")
        if grade is not None and str(grade).strip() not in ["", "0", "None"]:
            try:
                g = int(grade)
                if g < 6 or g > 12:
                    errors.append("Khối lớp phải từ lớp 6 đến lớp 12.")
            except (ValueError, TypeError):
                errors.append("Khối lớp không hợp lệ.")

        return errors

    @staticmethod
    def add_lesson(data: dict) -> int:
        errors = LessonService.validate_lesson(data)
        if errors:
            raise ValueError("\n".join(errors))

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        attachments = data.get("attachments")
        att_json = json.dumps(attachments, ensure_ascii=False) if isinstance(attachments, list) else (attachments or "[]")

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO lessons (
                title, grade_level, textbook_id, textbook_name, semester,
                unit, lesson_number, topic, objectives, vocabulary,
                grammar, content, examples, exercises, homework,
                teacher_notes, attachments, status, class_id, lesson_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("title", "").strip(),
                grade_val,
                data.get("textbook_id") or None,
                (data.get("textbook_name") or "").strip(),
                data.get("semester") or "Học kỳ 1",
                (data.get("unit") or "").strip(),
                (data.get("lesson_number") or "").strip(),
                (data.get("topic") or "").strip(),
                (data.get("objectives") or "").strip(),
                (data.get("vocabulary") or "").strip(),
                (data.get("grammar") or "").strip(),
                (data.get("content") or "").strip(),
                (data.get("examples") or "").strip(),
                (data.get("exercises") or "").strip(),
                (data.get("homework") or "").strip(),
                (data.get("teacher_notes") or "").strip(),
                att_json,
                data.get("status") or "Đang soạn",
                data.get("class_id") or None,
                data.get("lesson_date") or None,
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_lesson(lesson_id: int, data: dict) -> bool:
        errors = LessonService.validate_lesson(data)
        if errors:
            raise ValueError("\n".join(errors))

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        attachments = data.get("attachments")
        att_json = json.dumps(attachments, ensure_ascii=False) if isinstance(attachments, list) else (attachments or "[]")

        db = get_db()
        db.execute(
            """
            UPDATE lessons SET
                title = ?,
                grade_level = ?,
                textbook_id = ?,
                textbook_name = ?,
                semester = ?,
                unit = ?,
                lesson_number = ?,
                topic = ?,
                objectives = ?,
                vocabulary = ?,
                grammar = ?,
                content = ?,
                examples = ?,
                exercises = ?,
                homework = ?,
                teacher_notes = ?,
                attachments = ?,
                status = ?,
                class_id = ?,
                lesson_date = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                data.get("title", "").strip(),
                grade_val,
                data.get("textbook_id") or None,
                (data.get("textbook_name") or "").strip(),
                data.get("semester") or "Học kỳ 1",
                (data.get("unit") or "").strip(),
                (data.get("lesson_number") or "").strip(),
                (data.get("topic") or "").strip(),
                (data.get("objectives") or "").strip(),
                (data.get("vocabulary") or "").strip(),
                (data.get("grammar") or "").strip(),
                (data.get("content") or "").strip(),
                (data.get("examples") or "").strip(),
                (data.get("exercises") or "").strip(),
                (data.get("homework") or "").strip(),
                (data.get("teacher_notes") or "").strip(),
                att_json,
                data.get("status") or "Đang soạn",
                data.get("class_id") or None,
                data.get("lesson_date") or None,
                lesson_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def duplicate_lesson(lesson_id: int) -> int:
        """Tạo bản sao từ một giáo án có sẵn."""
        original = LessonService.get_lesson_by_id(lesson_id)
        if not original:
            raise ValueError("Không tìm thấy giáo án cần sao chép!")

        new_data = dict(original)
        new_data["title"] = f"[Bản sao] {original['title']}"
        new_data["status"] = "Đang soạn"
        new_data.pop("id", None)
        new_data.pop("created_at", None)
        new_data.pop("updated_at", None)

        return LessonService.add_lesson(new_data)

    @staticmethod
    def delete_lesson(lesson_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM lessons WHERE id = ?", (lesson_id,))
        db.commit()
        return True

    @staticmethod
    def archive_lesson(lesson_id: int) -> bool:
        db = get_db()
        db.execute(
            "UPDATE lessons SET status = 'Đã lưu trữ', updated_at = datetime('now', 'localtime') WHERE id = ?",
            (lesson_id,),
        )
        db.commit()
        return True

    @staticmethod
    def get_lesson_by_id(lesson_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,))
        row = cursor.fetchone()
        if not row:
            return None
        res = dict(row)
        # Parse attachments JSON
        att_str = res.get("attachments") or "[]"
        try:
            res["attachments_list"] = json.loads(att_str) if isinstance(att_str, str) else []
        except Exception:
            res["attachments_list"] = []
        return res

    @staticmethod
    def get_all_lessons(
        search_query: str = "",
        grade_filter: int = None,
        textbook_filter: str = None,
        unit_filter: str = None,
        status_filter: str = None,
    ) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR topic LIKE ? OR unit LIKE ? OR lesson_number LIKE ?)")
            params.extend([q, q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if textbook_filter and textbook_filter not in ["Tất cả", "Tất cả bộ sách", ""]:
            conditions.append("textbook_name = ?")
            params.append(textbook_filter)

        if unit_filter and unit_filter not in ["Tất cả", "Tất cả các Unit", ""]:
            conditions.append("unit = ?")
            params.append(unit_filter)

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("status = ?")
            params.append(status_filter)

        sql = "SELECT * FROM lessons"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        results = []
        for row in cursor.fetchall():
            item = dict(row)
            att_str = item.get("attachments") or "[]"
            try:
                item["attachments_list"] = json.loads(att_str) if isinstance(att_str, str) else []
            except Exception:
                item["attachments_list"] = []
            results.append(item)
        return results

    @staticmethod
    def get_distinct_units(grade_level: int = None, textbook_name: str = None) -> list[str]:
        db = get_db()
        sql = "SELECT DISTINCT unit FROM lessons WHERE unit IS NOT NULL AND unit != ''"
        params = []
        if grade_level:
            sql += " AND grade_level = ?"
            params.append(grade_level)
        if textbook_name:
            sql += " AND textbook_name = ?"
            params.append(textbook_name)
        sql += " ORDER BY unit ASC"
        cursor = db.execute(sql, params)
        return [r[0] for r in cursor.fetchall()]

    @staticmethod
    def save_attachment_file(file_path: str) -> dict:
        """Sao chép tệp đính kèm vào kho lưu trữ nội bộ của phần mềm."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Không tìm thấy file: {file_path}")

        os.makedirs(LESSON_ATTACHMENTS_DIR, exist_ok=True)
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()

        # Xác định loại file
        if ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"]:
            f_type = "image"
        elif ext in [".mp3", ".wav", ".m4a", ".aac", ".ogg"]:
            f_type = "audio"
        elif ext == ".pdf":
            f_type = "pdf"
        elif ext in [".doc", ".docx"]:
            f_type = "doc"
        elif ext in [".ppt", ".pptx"]:
            f_type = "ppt"
        else:
            f_type = "other"

        # Tên file duy nhất
        unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
        dest_path = os.path.join(LESSON_ATTACHMENTS_DIR, unique_name)
        shutil.copy2(file_path, dest_path)

        file_size = os.path.getsize(dest_path)
        return {
            "name": filename,
            "saved_name": unique_name,
            "path": dest_path,
            "type": f_type,
            "size": file_size,
        }

    # ────────────────────────────────────────────────────────────
    # XUẤT GIÁO ÁN RA WORD (.DOCX) VÀ PDF (.PDF)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_to_docx(lesson_id: int, output_path: str) -> bool:
        """Xuất giáo án ra tài liệu Microsoft Word (.docx) chuyên nghiệp."""
        lesson = LessonService.get_lesson_by_id(lesson_id)
        if not lesson:
            raise ValueError("Không tìm thấy giáo án!")

        import docx
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        doc = docx.Document()

        # Đặt lề trang 2cm
        sections = doc.sections
        for s in sections:
            s.top_margin = Inches(0.8)
            s.bottom_margin = Inches(0.8)
            s.left_margin = Inches(0.8)
            s.right_margin = Inches(0.8)

        # Tiêu đề trung tâm / tổ bộ môn
        p_sub = doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_center = p_sub.add_run("ENGLISH TEACHING CENTER - GIÁO ÁN GIẢNG DẠY")
        r_center.font.name = "Segoe UI"
        r_center.font.size = Pt(11)
        r_center.font.bold = True
        r_center.font.color.rgb = RGBColor(0x1A, 0x23, 0x7E)

        # Tiêu đề bài học
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_title = p_title.add_run(lesson.get("title", "GIÁO ÁN TIẾNG ANH").upper())
        r_title.font.name = "Segoe UI"
        r_title.font.size = Pt(16)
        r_title.font.bold = True
        r_title.font.color.rgb = RGBColor(0x0D, 0x47, 0xA1)

        # Bảng thông tin bài học (Khối, Bộ sách, Học kỳ, Unit, Lesson, Chủ đề)
        grade_str = f"Lớp {lesson.get('grade_level')}" if lesson.get("grade_level") else "Chưa phân khối"
        tb_str = lesson.get("textbook_name") or "Chung"
        sem_str = lesson.get("semester") or "Học kỳ 1"
        unit_str = lesson.get("unit") or "---"
        les_num_str = lesson.get("lesson_number") or "---"
        topic_str = lesson.get("topic") or "---"

        table = doc.add_table(rows=3, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        info_rows = [
            [f"Khối lớp: {grade_str}", f"Bộ sách: {tb_str}"],
            [f"Học kỳ: {sem_str}", f"Chủ đề (Topic): {topic_str}"],
            [f"Unit: {unit_str}", f"Tiết / Bài (Lesson): {les_num_str}"],
        ]

        for r_idx, row_data in enumerate(info_rows):
            for c_idx, cell_text in enumerate(row_data):
                cell = table.cell(r_idx, c_idx)
                cell.text = cell_text
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(3)
                    p.paragraph_format.space_after = Pt(3)
                    for r in p.runs:
                        r.font.name = "Segoe UI"
                        r.font.size = Pt(10)
                        r.font.color.rgb = RGBColor(0x37, 0x47, 0x4F)

        doc.add_paragraph()

        # Các mục nội dung giáo án
        sections_data = [
            ("I. MỤC TIÊU BÀI HỌC (OBJECTIVES)", lesson.get("objectives")),
            ("II. TỪ VỰNG (VOCABULARY)", lesson.get("vocabulary")),
            ("III. NGỮ PHÁP (GRAMMAR)", lesson.get("grammar")),
            ("IV. TIẾN TRÌNH BÀI GIẢNG (PROCEDURES / LESSON CONTENT)", lesson.get("content")),
            ("V. VÍ DỤ MINH HỌA (EXAMPLES)", lesson.get("examples")),
            ("VI. BÀI TẬP VẬN DỤNG (EXERCISES)", lesson.get("exercises")),
            ("VII. BÀI TẬP VỀ NHÀ (HOMEWORK)", lesson.get("homework")),
            ("VIII. GHI CHÚ CỦA GIÁO VIÊN (TEACHER'S NOTES)", lesson.get("teacher_notes")),
        ]

        for heading_title, content_text in sections_data:
            if content_text and content_text.strip():
                h_p = doc.add_paragraph()
                h_p.paragraph_format.space_before = Pt(10)
                h_p.paragraph_format.space_after = Pt(4)
                h_r = h_p.add_run(heading_title)
                h_r.font.name = "Segoe UI"
                h_r.font.size = Pt(12)
                h_r.font.bold = True
                h_r.font.color.rgb = RGBColor(0x15, 0x65, 0xC0)

                # Nội dung
                c_p = doc.add_paragraph()
                c_p.paragraph_format.space_before = Pt(2)
                c_p.paragraph_format.space_after = Pt(6)
                c_p.paragraph_format.line_spacing = 1.15
                c_r = c_p.add_run(content_text.strip())
                c_r.font.name = "Segoe UI"
                c_r.font.size = Pt(10.5)

        doc.save(output_path)
        return True

    @staticmethod
    def export_to_pdf(lesson_id: int, output_path: str) -> bool:
        """Xuất giáo án ra tài liệu PDF với font tiếng Việt sắc nét qua PySide6."""
        lesson = LessonService.get_lesson_by_id(lesson_id)
        if not lesson:
            raise ValueError("Không tìm thấy giáo án!")

        from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout
        from PySide6.QtCore import QMarginsF

        grade_str = f"Khối {lesson.get('grade_level')}" if lesson.get("grade_level") else "Chưa phân khối"
        tb_str = lesson.get("textbook_name") or "Chung"
        sem_str = lesson.get("semester") or "Học kỳ 1"
        unit_str = lesson.get("unit") or "---"
        les_num_str = lesson.get("lesson_number") or "---"
        topic_str = lesson.get("topic") or "---"

        def fmt_text(t):
            if not t:
                return ""
            return t.strip().replace("\n", "<br>")

        sections_html = ""
        sections_data = [
            ("I. MỤC TIÊU BÀI HỌC (OBJECTIVES)", lesson.get("objectives")),
            ("II. TỪ VỰNG (VOCABULARY)", lesson.get("vocabulary")),
            ("III. NGỮ PHÁP (GRAMMAR)", lesson.get("grammar")),
            ("IV. TIẾN TRÌNH BÀI GIẢNG (PROCEDURES)", lesson.get("content")),
            ("V. VÍ DỤ MINH HỌA (EXAMPLES)", lesson.get("examples")),
            ("VI. BÀI TẬP VẬN DỤNG (EXERCISES)", lesson.get("exercises")),
            ("VII. BÀI TẬP VỀ NHÀ (HOMEWORK)", lesson.get("homework")),
            ("VIII. GHI CHÚ CỦA GIÁO VIÊN (TEACHER'S NOTES)", lesson.get("teacher_notes")),
        ]

        for title_sec, content_sec in sections_data:
            if content_sec and content_sec.strip():
                sections_html += f"""
                <div style="margin-top: 14px; margin-bottom: 4px;">
                    <span style="font-size: 13pt; font-weight: bold; color: #1565C0;">{title_sec}</span>
                </div>
                <div style="font-size: 10.5pt; line-height: 1.4; color: #263238; margin-left: 5px; margin-bottom: 10px;">
                    {fmt_text(content_sec)}
                </div>
                """

        html_content = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: 'Segoe UI', Arial, sans-serif;
                    color: #212121;
                    padding: 10px;
                }}
                table.info-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-top: 15px;
                    margin-bottom: 15px;
                }}
                table.info-table td {{
                    padding: 6px 12px;
                    border: 1px solid #CFD8DC;
                    font-size: 10pt;
                    color: #37474F;
                }}
            </style>
        </head>
        <body>
            <div style="text-align: center; color: #1A237E; font-size: 11pt; font-weight: bold; margin-bottom: 5px;">
                ENGLISH TEACHING CENTER - GIÁO ÁN GIẢNG DẠY
            </div>
            <div style="text-align: center; color: #0D47A1; font-size: 16pt; font-weight: bold; margin-bottom: 15px;">
                {lesson.get('title', 'GIÁO ÁN TIẾNG ANH').upper()}
            </div>

            <table class="info-table">
                <tr>
                    <td width="50%"><b>Khối lớp:</b> {grade_str}</td>
                    <td width="50%"><b>Bộ sách:</b> {tb_str}</td>
                </tr>
                <tr>
                    <td><b>Học kỳ:</b> {sem_str}</td>
                    <td><b>Chủ đề:</b> {topic_str}</td>
                </tr>
                <tr>
                    <td><b>Unit:</b> {unit_str}</td>
                    <td><b>Tiết / Bài:</b> {les_num_str}</td>
                </tr>
            </table>

            {sections_html}
        </body>
        </html>
        """

        doc = QTextDocument()
        doc.setHtml(html_content)

        writer = QPdfWriter(output_path)
        writer.setPageSize(QPageSize(QPageSize.A4))
        layout = QPageLayout()
        layout.setPageSize(QPageSize(QPageSize.A4))
        layout.setMargins(QMarginsF(15, 15, 15, 15))
        writer.setPageLayout(layout)

        doc.print_(writer)
        return True
