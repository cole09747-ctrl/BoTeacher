"""Dịch vụ quản lý Ngân hàng câu hỏi (Question Bank Service).

Cung cấp kho câu hỏi dùng chung cho toàn bộ phần mềm:
- Mã định danh riêng (tự động hoặc tùy chỉnh dạng CH0001)
- Phân loại 5 cấp: Khối 6-12, Bộ sách, Unit, Chủ đề, Kỹ năng, Dạng bài, Độ khó, Mức độ nhận thức
- Nhập thủ công, sao chép, lưu trữ, xem trước
- Nhập/xuất Excel hàng loạt theo mẫu
- Liên kết dùng chung cho nhiều bài tập và đề kiểm tra không nhân bản thừa.
"""

import os
import re
import csv
import json
from datetime import datetime

from app.database.connection import get_db

SKILL_CHOICES = [
    "Ngữ pháp (Grammar)",
    "Từ vựng (Vocabulary)",
    "Đọc hiểu (Reading)",
    "Nghe hiểu (Listening)",
    "Viết (Writing)",
    "Phát âm (Pronunciation)",
]

COGNITIVE_LEVELS = [
    "Nhận biết (Recognition)",
    "Thông hiểu (Comprehension)",
    "Vận dụng (Application)",
    "Vận dụng cao (High Application)",
]

QUESTION_TYPES = {
    "multiple_choice": "Trắc nghiệm 4 lựa chọn (A, B, C, D)",
    "fill_blanks": "Điền vào chỗ trống",
    "matching": "Nối cặp tương ứng",
    "rearrangement": "Sắp xếp từ thành câu",
    "verb_conjugation": "Chia động từ trong ngoặc",
    "error_correction": "Tìm và sửa lỗi sai",
    "sentence_transformation": "Viết lại câu",
    "short_answer": "Câu hỏi trả lời ngắn",
    "writing": "Tự luận / Viết đoạn văn",
}


class QuestionBankService:
    """Xử lý toàn bộ logic nghiệp vụ của Ngân hàng câu hỏi."""

    @staticmethod
    def generate_question_code(grade_level: int = None, prefix: str = "CH") -> str:
        """Tự động sinh mã câu hỏi dạng CH0001 hoặc CH0801."""
        db = get_db()
        pfx = f"{prefix}{grade_level:02d}" if grade_level else prefix
        cursor = db.execute(
            "SELECT question_code FROM questions WHERE question_code LIKE ?",
            (f"{pfx}%",),
        )
        rows = cursor.fetchall()

        max_num = 0
        pattern = re.compile(rf"^{pfx}(\d+)$")
        for row in rows:
            code = row["question_code"] or ""
            match = pattern.match(code)
            if match:
                try:
                    num = int(match.group(1))
                    if num > max_num:
                        max_num = num
                except ValueError:
                    pass

        if max_num == 0:
            row_id = db.execute("SELECT MAX(id) FROM questions").fetchone()
            if row_id and row_id[0]:
                max_num = row_id[0]

        next_num = max_num + 1
        return f"{pfx}{next_num:04d}"

    @staticmethod
    def validate_question(data: dict, question_id: int = None) -> list[str]:
        errors = []
        text = (data.get("question_text") or "").strip()
        if not text:
            errors.append("Nội dung câu hỏi không được để trống.")

        ans = (data.get("correct_answer") or "").strip()
        if not ans and data.get("question_type") != "writing":
            errors.append("Đáp án đúng không được để trống.")

        code = (data.get("question_code") or "").strip()
        if code:
            db = get_db()
            if question_id:
                check = db.execute("SELECT id FROM questions WHERE question_code = ? AND id != ?", (code, question_id)).fetchone()
            else:
                check = db.execute("SELECT id FROM questions WHERE question_code = ?", (code,)).fetchone()
            if check:
                errors.append(f"Mã câu hỏi «{code}» đã tồn tại trong hệ thống.")

        return errors

    @staticmethod
    def add_question(data: dict) -> int:
        errors = QuestionBankService.validate_question(data)
        if errors:
            raise ValueError("\n".join(errors))

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        code = (data.get("question_code") or "").strip()
        if not code:
            code = QuestionBankService.generate_question_code(grade_val)

        opts = data.get("options")
        opts_str = json.dumps(opts, ensure_ascii=False) if isinstance(opts, (list, dict)) else (opts or "")

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO questions (
                question_code, question_text, question_type, grade_level,
                textbook_name, unit, topic, skill, cognitive_level,
                difficulty, option_a, option_b, option_c, option_d,
                options, correct_answer, explanation, points, audio_path,
                image_path, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                data.get("question_text", "").strip(),
                data.get("question_type") or "multiple_choice",
                grade_val,
                (data.get("textbook_name") or "").strip(),
                (data.get("unit") or "").strip(),
                (data.get("topic") or "").strip(),
                data.get("skill") or "Ngữ pháp",
                data.get("cognitive_level") or "Thông hiểu",
                data.get("difficulty") or "Trung bình",
                (data.get("option_a") or "").strip(),
                (data.get("option_b") or "").strip(),
                (data.get("option_c") or "").strip(),
                (data.get("option_d") or "").strip(),
                opts_str,
                data.get("correct_answer", "").strip(),
                (data.get("explanation") or "").strip(),
                float(data.get("points") or 1.0),
                (data.get("audio_path") or "").strip(),
                (data.get("image_path") or "").strip(),
                data.get("status") or "Hoạt động",
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_question(question_id: int, data: dict) -> bool:
        errors = QuestionBankService.validate_question(data, question_id=question_id)
        if errors:
            raise ValueError("\n".join(errors))

        grade = data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        opts = data.get("options")
        opts_str = json.dumps(opts, ensure_ascii=False) if isinstance(opts, (list, dict)) else (opts or "")

        db = get_db()
        db.execute(
            """
            UPDATE questions SET
                question_code = ?,
                question_text = ?,
                question_type = ?,
                grade_level = ?,
                textbook_name = ?,
                unit = ?,
                topic = ?,
                skill = ?,
                cognitive_level = ?,
                difficulty = ?,
                option_a = ?,
                option_b = ?,
                option_c = ?,
                option_d = ?,
                options = ?,
                correct_answer = ?,
                explanation = ?,
                points = ?,
                audio_path = ?,
                image_path = ?,
                status = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                data.get("question_code", "").strip(),
                data.get("question_text", "").strip(),
                data.get("question_type") or "multiple_choice",
                grade_val,
                (data.get("textbook_name") or "").strip(),
                (data.get("unit") or "").strip(),
                (data.get("topic") or "").strip(),
                data.get("skill") or "Ngữ pháp",
                data.get("cognitive_level") or "Thông hiểu",
                data.get("difficulty") or "Trung bình",
                (data.get("option_a") or "").strip(),
                (data.get("option_b") or "").strip(),
                (data.get("option_c") or "").strip(),
                (data.get("option_d") or "").strip(),
                opts_str,
                data.get("correct_answer", "").strip(),
                (data.get("explanation") or "").strip(),
                float(data.get("points") or 1.0),
                (data.get("audio_path") or "").strip(),
                (data.get("image_path") or "").strip(),
                data.get("status") or "Hoạt động",
                question_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def duplicate_question(question_id: int) -> int:
        """Nhân bản câu hỏi sang một bản ghi mới với mã câu hỏi mới."""
        orig = QuestionBankService.get_question_by_id(question_id)
        if not orig:
            raise ValueError("Không tìm thấy câu hỏi!")

        new_data = dict(orig)
        new_data.pop("id", None)
        new_data["question_code"] = QuestionBankService.generate_question_code(orig.get("grade_level"))
        new_data["question_text"] = f"[Bản sao] {orig['question_text']}"
        new_data["status"] = "Hoạt động"

        return QuestionBankService.add_question(new_data)

    @staticmethod
    def delete_question(question_id: int) -> bool:
        db = get_db()
        # Xóa các liên kết trong đề thi trước
        db.execute("DELETE FROM exam_questions WHERE question_id = ?", (question_id,))
        db.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        db.commit()
        return True

    @staticmethod
    def archive_question(question_id: int, status: str = "Đã lưu trữ") -> bool:
        db = get_db()
        db.execute("UPDATE questions SET status = ?, updated_at = datetime('now', 'localtime') WHERE id = ?", (status, question_id))
        db.commit()
        return True

    @staticmethod
    def get_question_by_id(question_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM questions WHERE id = ?", (question_id,))
        row = cursor.fetchone()
        if not row:
            return None
        res = dict(row)
        # Parse options
        opt_str = res.get("options")
        if opt_str:
            try:
                res["parsed_options"] = json.loads(opt_str)
            except Exception:
                res["parsed_options"] = opt_str
        else:
            # Fallback A, B, C, D
            opts = []
            for k in ["option_a", "option_b", "option_c", "option_d"]:
                if res.get(k):
                    opts.append(res[k])
            res["parsed_options"] = opts
        return res

    @staticmethod
    def get_all_questions(
        search_query: str = "",
        grade_filter: int = None,
        textbook_filter: str = None,
        unit_filter: str = None,
        skill_filter: str = None,
        type_filter: str = None,
        difficulty_filter: str = None,
        cognitive_filter: str = None,
        status_filter: str = None,
    ) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(question_code LIKE ? OR question_text LIKE ? OR topic LIKE ? OR correct_answer LIKE ?)")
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

        if skill_filter and skill_filter not in ["Tất cả", "Tất cả kỹ năng", ""]:
            clean_s = skill_filter.split(" ")[0]
            conditions.append("skill LIKE ?")
            params.append(f"{clean_s}%")

        if type_filter and type_filter not in ["Tất cả", "Tất cả dạng bài", ""]:
            conditions.append("question_type = ?")
            params.append(type_filter)

        if difficulty_filter and difficulty_filter not in ["Tất cả", "Tất cả độ khó", ""]:
            conditions.append("difficulty = ?")
            params.append(difficulty_filter)

        if cognitive_filter and cognitive_filter not in ["Tất cả", "Tất cả mức độ", ""]:
            clean_c = cognitive_filter.split(" ")[0]
            conditions.append("cognitive_level LIKE ?")
            params.append(f"{clean_c}%")

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("status = ?")
            params.append(status_filter)

        sql = """
            SELECT q.*,
                   (SELECT COUNT(*) FROM exam_questions eq WHERE eq.question_id = q.id) as exam_usage_count
            FROM questions q
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY q.id DESC"

        cursor = db.execute(sql, params)
        results = []
        for r in cursor.fetchall():
            item = dict(r)
            opt_str = item.get("options")
            if opt_str:
                try:
                    item["parsed_options"] = json.loads(opt_str)
                except Exception:
                    item["parsed_options"] = opt_str
            else:
                opts = []
                for k in ["option_a", "option_b", "option_c", "option_d"]:
                    if item.get(k):
                        opts.append(item[k])
                item["parsed_options"] = opts
            results.append(item)

        return results

    # ────────────────────────────────────────────────────────────
    # LIÊN KẾT CÂU HỎI VỚI ĐỀ KIỂM TRA (EXAMS) & BÀI TẬP
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def link_question_to_exam(exam_id: int, question_id: int, marks: float = 1.0, order_num: int = None) -> bool:
        """Gắn câu hỏi từ ngân hàng vào một đề kiểm tra (Many-to-Many)."""
        db = get_db()
        check = db.execute("SELECT id FROM exam_questions WHERE exam_id = ? AND question_id = ?", (exam_id, question_id)).fetchone()
        if check:
            db.execute("UPDATE exam_questions SET marks = ? WHERE id = ?", (marks, check["id"]))
        else:
            if order_num is None:
                max_order = db.execute("SELECT MAX(order_num) FROM exam_questions WHERE exam_id = ?", (exam_id,)).fetchone()[0] or 0
                order_num = max_order + 1
            db.execute(
                "INSERT INTO exam_questions (exam_id, question_id, marks, order_num) VALUES (?, ?, ?, ?)",
                (exam_id, question_id, marks, order_num),
            )
        db.commit()
        return True

    @staticmethod
    def get_exams_using_question(question_id: int) -> list[dict]:
        """Xem các đề kiểm tra đang sử dụng câu hỏi này."""
        db = get_db()
        sql = """
            SELECT e.id, e.title, e.exam_date, eq.marks, eq.order_num
            FROM exam_questions eq
            JOIN exams e ON eq.exam_id = e.id
            WHERE eq.question_id = ?
            ORDER BY e.id DESC
        """
        cursor = db.execute(sql, (question_id,))
        return [dict(r) for r in cursor.fetchall()]

    # ────────────────────────────────────────────────────────────
    # NHẬP & XUẤT CÂU HỎI QUA EXCEL THEO MẪU
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_question_template(filepath: str) -> bool:
        """Tạo file mẫu Excel để giáo viên soạn và nhập câu hỏi hàng loạt."""
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Mau_Nhap_Ngan_Hang_Cau_Hoi"

        headers = [
            "Mã câu hỏi (để trống tự sinh)",
            "Nội dung câu hỏi (*)",
            "Dạng câu hỏi (multiple_choice/fill_blanks/rearrangement...)",
            "Khối lớp (6-12)",
            "Bộ sách (Global Success, Friends Plus...)",
            "Unit",
            "Chủ đề (Topic)",
            "Kỹ năng (Ngữ pháp/Từ vựng/Đọc/Nghe/Viết/Phát âm)",
            "Mức độ nhận thức (Nhận biết/Thông hiểu/Vận dụng/Vận dụng cao)",
            "Độ khó (Dễ/Trung bình/Khó/Nâng cao)",
            "Lựa chọn A",
            "Lựa chọn B",
            "Lựa chọn C",
            "Lựa chọn D",
            "Đáp án đúng (*)",
            "Lời giải thích chi tiết",
            "Điểm số",
        ]
        ws.append(headers)

        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[1].height = 32

        sample_rows = [
            [
                "",
                "She has lived in London _____ three years.",
                "multiple_choice",
                8,
                "Global Success",
                "Unit 1",
                "Tenses",
                "Ngữ pháp",
                "Nhận biết",
                "Dễ",
                "A. for",
                "B. since",
                "C. in",
                "D. at",
                "A",
                "Dùng 'for' với khoảng thời gian.",
                1.0,
            ],
            [
                "",
                "Rearrange: English / learning / we / are / now",
                "rearrangement",
                8,
                "Global Success",
                "Unit 1",
                "Tenses",
                "Ngữ pháp",
                "Thông hiểu",
                "Trung bình",
                "",
                "",
                "",
                "",
                "We are learning English now",
                "Cấu trúc HTTD: S + be + V-ing.",
                1.0,
            ],
        ]
        for r in sample_rows:
            ws.append(r)

        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

        wb.save(filepath)
        return True

    @staticmethod
    def import_questions_from_excel(filepath: str) -> dict:
        """Nhập danh sách câu hỏi từ file Excel hoặc CSV."""
        if not os.path.exists(filepath):
            return {"total": 0, "success": 0, "errors": ["Không tìm thấy file!"]}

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

            def val(idx, def_val=""):
                if idx < len(r) and r[idx] is not None and str(r[idx]).strip() != "None":
                    return str(r[idx]).strip()
                return def_val

            code = val(0)
            text = val(1)
            q_type = val(2, "multiple_choice")
            raw_grade = val(3)
            tb = val(4)
            unit = val(5)
            topic = val(6)
            skill = val(7, "Ngữ pháp")
            cog = val(8, "Thông hiểu")
            diff = val(9, "Trung bình")
            oa = val(10)
            ob = val(11)
            oc = val(12)
            od = val(13)
            ans = val(14)
            exp = val(15)
            raw_pts = val(16, "1.0")

            if not text or not ans:
                errors.append(f"Dòng {row_idx}: Thiếu nội dung câu hỏi hoặc đáp án đúng.")
                continue

            grade_val = None
            if raw_grade:
                m = re.search(r"\d+", raw_grade)
                if m:
                    grade_val = int(m.group(0))

            pts_val = 1.0
            try:
                pts_val = float(raw_pts)
            except Exception:
                pass

            opts_list = [x for x in [oa, ob, oc, od] if x]

            try:
                QuestionBankService.add_question({
                    "question_code": code,
                    "question_text": text,
                    "question_type": q_type,
                    "grade_level": grade_val,
                    "textbook_name": tb,
                    "unit": unit,
                    "topic": topic,
                    "skill": skill,
                    "cognitive_level": cog,
                    "difficulty": diff,
                    "option_a": oa,
                    "option_b": ob,
                    "option_c": oc,
                    "option_d": od,
                    "options": opts_list,
                    "correct_answer": ans,
                    "explanation": exp,
                    "points": pts_val,
                    "status": "Hoạt động",
                })
                success_cnt += 1
            except Exception as e:
                errors.append(f"Dòng {row_idx}: {str(e)}")

        return {"total": len(rows_to_process), "success": success_cnt, "errors": errors}
