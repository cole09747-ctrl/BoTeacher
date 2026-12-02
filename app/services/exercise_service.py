"""Dịch vụ quản lý và tạo bài tập tiếng Anh (Exercise Service).

Hỗ trợ đầy đủ 10 dạng bài tập:
1. Multiple Choice (Trắc nghiệm)
2. Fill in the Blanks (Điền vào chỗ trống)
3. Matching (Nối cột A - B)
4. Sentence Rearrangement (Sắp xếp từ thành câu)
5. Verb Conjugation (Chia động từ)
6. Error Correction (Tìm và sửa lỗi sai)
7. Reading Comprehension (Đọc hiểu)
8. Listening Comprehension (Bài nghe)
9. Sentence Transformation (Viết lại câu)
10. Writing (Viết luận / đoạn văn tự luận)

Hỗ trợ chấm điểm tự động, chấm thủ công bài viết, lưu kết quả hồ sơ học sinh,
và xuất đề bài / đáp án ra Word (.docx) và PDF.
"""

import os
import re
import json
from datetime import datetime

from app.database.connection import get_db

EXERCISE_TYPE_LABELS = {
    "multiple_choice": "Trắc nghiệm (Multiple Choice)",
    "fill_blanks": "Điền vào chỗ trống (Fill in the Blanks)",
    "matching": "Nối cặp (Matching)",
    "rearrangement": "Sắp xếp từ thành câu (Sentence Rearrangement)",
    "verb_conjugation": "Chia động từ (Verb Conjugation)",
    "error_correction": "Tìm và sửa lỗi sai (Error Correction)",
    "reading_comprehension": "Đọc hiểu (Reading Comprehension)",
    "listening_comprehension": "Nghe hiểu (Listening Comprehension)",
    "sentence_transformation": "Viết lại câu (Sentence Transformation)",
    "writing": "Viết đoạn văn / Tự luận (Writing)",
    "mixed": "Bài tập Tổng hợp / Hỗn hợp (Mixed Exercise)",
}


class ExerciseGradingHelper:
    """Hỗ trợ chuẩn hóa và chấm điểm tự động đối với các dạng câu hỏi có đáp án xác định."""

    @staticmethod
    def normalize_text(text: str) -> str:
        if not text:
            return ""
        # Bỏ dấu câu ở cuối, chuẩn hóa khoảng trắng và viết thường
        t = text.strip().lower()
        t = re.sub(r"[\.,;!\?]+$", "", t)
        t = re.sub(r"\s+", " ", t)
        return t.strip()

    @staticmethod
    def check_answer(q_type: str, user_ans: str, correct_ans: str, options=None) -> tuple[bool, str]:
        """Kiểm tra câu trả lời của học sinh so với đáp án đúng.

        Trả về (is_correct, feedback_note)
        """
        if q_type == "writing":
            return False, "Cần giáo viên chấm thủ công"

        if not user_ans or not user_ans.strip():
            return False, "Học sinh chưa trả lời"

        u_norm = ExerciseGradingHelper.normalize_text(user_ans)

        # Cho phép nhiều đáp án tương đương ngăn cách bởi '/' hoặc '//' hoặc '|'
        valid_options = [ExerciseGradingHelper.normalize_text(x) for x in re.split(r"\s*(?://|/|\|)\s*", correct_ans) if x.strip()]

        if q_type == "multiple_choice" or q_type in ["reading_comprehension", "listening_comprehension"]:
            # Nếu đáp án dạng 'A' hoặc 'A. ...'
            if u_norm in valid_options:
                return True, "Chính xác"
            for v in valid_options:
                # So khớp chữ cái đầu A, B, C, D
                if len(u_norm) == 1 and v.startswith(u_norm):
                    return True, "Chính xác"
                if len(v) == 1 and u_norm.startswith(v):
                    return True, "Chính xác"
            return False, f"Đáp án đúng: {correct_ans}"

        elif q_type in ["fill_blanks", "verb_conjugation", "error_correction"]:
            if u_norm in valid_options:
                return True, "Chính xác"
            # Kiểm tra bỏ ngoặc đơn
            clean_u = re.sub(r"[\(\)]", "", u_norm)
            clean_vals = [re.sub(r"[\(\)]", "", x) for x in valid_options]
            if clean_u in clean_vals:
                return True, "Chính xác"
            return False, f"Đáp án đúng: {correct_ans}"

        elif q_type in ["rearrangement", "sentence_transformation"]:
            if u_norm in valid_options:
                return True, "Chính xác"
            # Cho phép bỏ dấu phẩy hoặc dấu chấm cuối câu
            u_clean = re.sub(r"[,;'\"]", "", u_norm)
            for v in valid_options:
                v_clean = re.sub(r"[,;'\"]", "", v)
                if u_clean == v_clean:
                    return True, "Chính xác"
            return False, f"Đáp án đúng: {correct_ans}"

        elif q_type == "matching":
            if u_norm in valid_options:
                return True, "Chính xác"
            # Ví dụ '1-b, 2-a' so với '1-B, 2-A'
            clean_u = re.sub(r"[\s\-_]", "", u_norm)
            for v in valid_options:
                clean_v = re.sub(r"[\s\-_]", "", v)
                if clean_u == clean_v:
                    return True, "Chính xác"
            return False, f"Đáp án đúng: {correct_ans}"

        return (u_norm in valid_options), f"Đáp án đúng: {correct_ans}"


class ExerciseService:
    """Quản lý các bài tập và ngân hàng câu hỏi."""

    @staticmethod
    def add_exercise(ex_data: dict, questions: list[dict]) -> int:
        title = (ex_data.get("title") or "").strip()
        if not title:
            raise ValueError("Tiêu đề bài tập không được để trống.")

        grade = ex_data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None

        total_pts = sum(float(q.get("points") or 1.0) for q in questions) if questions else float(ex_data.get("total_points") or 10.0)

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO exercises (
                title, exercise_type, grade_level, topic, instructions,
                difficulty, total_points, audio_path, reading_passage,
                class_id, due_date, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                ex_data.get("exercise_type") or "mixed",
                grade_val,
                (ex_data.get("topic") or "").strip(),
                (ex_data.get("instructions") or "").strip(),
                ex_data.get("difficulty") or "Trung bình",
                total_pts,
                (ex_data.get("audio_path") or "").strip(),
                (ex_data.get("reading_passage") or "").strip(),
                ex_data.get("class_id") or None,
                ex_data.get("due_date") or None,
                ex_data.get("status") or "Hoàn thành",
            ),
        )
        new_id = cursor.lastrowid

        # Thêm từng câu hỏi
        for idx, q in enumerate(questions, 1):
            opts = q.get("options")
            opts_str = json.dumps(opts, ensure_ascii=False) if isinstance(opts, (list, dict)) else (opts or "")
            pts = float(q.get("points") or 1.0)

            db.execute(
                """
                INSERT INTO exercise_questions (
                    exercise_id, question_number, question_type, question_text,
                    options, correct_answer, explanation, points, difficulty
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id,
                    idx,
                    q.get("question_type") or ex_data.get("exercise_type") or "multiple_choice",
                    (q.get("question_text") or "").strip(),
                    opts_str,
                    (q.get("correct_answer") or "").strip(),
                    (q.get("explanation") or "").strip(),
                    pts,
                    q.get("difficulty") or ex_data.get("difficulty") or "Trung bình",
                ),
            )

        db.commit()
        return new_id

    @staticmethod
    def update_exercise(exercise_id: int, ex_data: dict, questions: list[dict]) -> bool:
        title = (ex_data.get("title") or "").strip()
        if not title:
            raise ValueError("Tiêu đề bài tập không được để trống.")

        grade = ex_data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else None
        total_pts = sum(float(q.get("points") or 1.0) for q in questions) if questions else float(ex_data.get("total_points") or 10.0)

        db = get_db()
        db.execute(
            """
            UPDATE exercises SET
                title = ?,
                exercise_type = ?,
                grade_level = ?,
                topic = ?,
                instructions = ?,
                difficulty = ?,
                total_points = ?,
                audio_path = ?,
                reading_passage = ?,
                class_id = ?,
                due_date = ?,
                status = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                title,
                ex_data.get("exercise_type") or "mixed",
                grade_val,
                (ex_data.get("topic") or "").strip(),
                (ex_data.get("instructions") or "").strip(),
                ex_data.get("difficulty") or "Trung bình",
                total_pts,
                (ex_data.get("audio_path") or "").strip(),
                (ex_data.get("reading_passage") or "").strip(),
                ex_data.get("class_id") or None,
                ex_data.get("due_date") or None,
                ex_data.get("status") or "Hoàn thành",
                exercise_id,
            ),
        )

        # Xóa câu hỏi cũ và ghi lại câu hỏi mới
        db.execute("DELETE FROM exercise_questions WHERE exercise_id = ?", (exercise_id,))
        for idx, q in enumerate(questions, 1):
            opts = q.get("options")
            opts_str = json.dumps(opts, ensure_ascii=False) if isinstance(opts, (list, dict)) else (opts or "")
            pts = float(q.get("points") or 1.0)

            db.execute(
                """
                INSERT INTO exercise_questions (
                    exercise_id, question_number, question_type, question_text,
                    options, correct_answer, explanation, points, difficulty
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exercise_id,
                    idx,
                    q.get("question_type") or "multiple_choice",
                    (q.get("question_text") or "").strip(),
                    opts_str,
                    (q.get("correct_answer") or "").strip(),
                    (q.get("explanation") or "").strip(),
                    pts,
                    q.get("difficulty") or "Trung bình",
                ),
            )

        db.commit()
        return True

    @staticmethod
    def duplicate_exercise(exercise_id: int) -> int:
        """Tạo bản sao bài tập để tái sử dụng."""
        orig = ExerciseService.get_exercise_by_id(exercise_id)
        if not orig:
            raise ValueError("Không tìm thấy bài tập để sao chép!")

        new_ex_data = dict(orig)
        new_ex_data["title"] = f"[Bản sao] {orig['title']}"
        new_ex_data["status"] = "Hoàn thành"

        new_questions = list(orig.get("questions", []))
        return ExerciseService.add_exercise(new_ex_data, new_questions)

    @staticmethod
    def delete_exercise(exercise_id: int) -> bool:
        db = get_db()
        db.execute("DELETE FROM exercise_submissions WHERE exercise_id = ?", (exercise_id,))
        db.execute("DELETE FROM exercise_questions WHERE exercise_id = ?", (exercise_id,))
        db.execute("DELETE FROM exercises WHERE id = ?", (exercise_id,))
        db.commit()
        return True

    @staticmethod
    def get_exercise_by_id(exercise_id: int) -> dict:
        db = get_db()
        cursor = db.execute("SELECT * FROM exercises WHERE id = ?", (exercise_id,))
        row = cursor.fetchone()
        if not row:
            return None
        res = dict(row)

        # Lấy danh sách câu hỏi
        q_cursor = db.execute(
            "SELECT * FROM exercise_questions WHERE exercise_id = ? ORDER BY question_number ASC",
            (exercise_id,),
        )
        questions = []
        for qr in q_cursor.fetchall():
            q_dict = dict(qr)
            # Parse options JSON
            opt_str = q_dict.get("options")
            if opt_str:
                try:
                    q_dict["parsed_options"] = json.loads(opt_str)
                except Exception:
                    q_dict["parsed_options"] = opt_str
            else:
                q_dict["parsed_options"] = []
            questions.append(q_dict)

        res["questions"] = questions
        return res

    @staticmethod
    def get_all_exercises(
        search_query: str = "",
        grade_filter: int = None,
        type_filter: str = None,
        difficulty_filter: str = None,
        status_filter: str = None,
    ) -> list[dict]:
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(title LIKE ? OR topic LIKE ? OR instructions LIKE ?)")
            params.extend([q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if type_filter and type_filter not in ["Tất cả", "Tất cả dạng bài", ""]:
            conditions.append("exercise_type = ?")
            params.append(type_filter)

        if difficulty_filter and difficulty_filter not in ["Tất cả", "Tất cả độ khó", ""]:
            conditions.append("difficulty = ?")
            params.append(difficulty_filter)

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("status = ?")
            params.append(status_filter)

        sql = """
            SELECT e.*,
                   (SELECT COUNT(*) FROM exercise_questions eq WHERE eq.exercise_id = e.id) as question_count,
                   (SELECT COUNT(*) FROM exercise_submissions es WHERE es.exercise_id = e.id) as submission_count
            FROM exercises e
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY e.id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]

    # ────────────────────────────────────────────────────────────
    # CHẤM ĐIỂM & LƯU HỒ SƠ HỌC SINH (GRADING & SUBMISSIONS)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def submit_and_grade_exercise(
        exercise_id: int,
        student_id: int,
        student_answers: dict,  # {question_id: answer_str}
        teacher_feedback: str = "",
    ) -> dict:
        """Chấm điểm bài tập (tự động với câu hỏi khách quan) và lưu vào hồ sơ học sinh."""
        ex = ExerciseService.get_exercise_by_id(exercise_id)
        if not ex:
            raise ValueError("Không tìm thấy bài tập!")

        questions = ex.get("questions", [])
        total_earned = 0.0
        max_possible = 0.0
        results_detail = []
        has_manual = False

        for q in questions:
            qid = str(q["id"])
            q_pts = float(q.get("points") or 1.0)
            max_possible += q_pts

            user_ans = student_answers.get(qid) or student_answers.get(int(qid)) or ""
            is_correct, feedback = ExerciseGradingHelper.check_answer(
                q["question_type"],
                user_ans,
                q["correct_answer"],
                options=q.get("parsed_options"),
            )

            if q["question_type"] == "writing":
                has_manual = True
                earned = 0.0
            else:
                earned = q_pts if is_correct else 0.0
                total_earned += earned

            results_detail.append({
                "question_id": q["id"],
                "question_number": q["question_number"],
                "question_type": q["question_type"],
                "question_text": q["question_text"],
                "user_answer": user_ans,
                "correct_answer": q["correct_answer"],
                "explanation": q.get("explanation") or "",
                "is_correct": is_correct,
                "feedback": feedback,
                "points_earned": earned,
                "max_points": q_pts,
            })

        status_str = "Chờ chấm tự luận" if has_manual else "Đã chấm"
        final_score = round(total_earned, 2)

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO exercise_submissions (
                exercise_id, student_id, total_score, max_score,
                answers_json, teacher_feedback, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exercise_id,
                student_id,
                final_score,
                max_possible,
                json.dumps(results_detail, ensure_ascii=False),
                teacher_feedback,
                status_str,
            ),
        )
        submission_id = cursor.lastrowid
        db.commit()

        return {
            "submission_id": submission_id,
            "total_score": final_score,
            "max_score": max_possible,
            "status": status_str,
            "results_detail": results_detail,
        }

    @staticmethod
    def manual_grade_writing(submission_id: int, new_score: float, teacher_feedback: str = "") -> bool:
        """Giáo viên chấm điểm thủ công cho bài viết và cập nhật kết quả."""
        db = get_db()
        db.execute(
            """
            UPDATE exercise_submissions SET
                total_score = ?,
                teacher_feedback = ?,
                status = 'Đã chấm',
                graded_by = 'Giáo viên'
            WHERE id = ?
            """,
            (new_score, teacher_feedback, submission_id),
        )
        db.commit()
        return True

    @staticmethod
    def get_submissions_for_exercise(exercise_id: int) -> list[dict]:
        db = get_db()
        sql = """
            SELECT es.*, s.student_code, s.full_name, s.gender, s.phone
            FROM exercise_submissions es
            JOIN students s ON es.student_id = s.id
            WHERE es.exercise_id = ?
            ORDER BY es.id DESC
        """
        cursor = db.execute(sql, (exercise_id,))
        return [dict(r) for r in cursor.fetchall()]

    @staticmethod
    def get_submissions_for_student(student_id: int) -> list[dict]:
        db = get_db()
        sql = """
            SELECT es.*, e.title as exercise_title, e.exercise_type, e.grade_level
            FROM exercise_submissions es
            JOIN exercises e ON es.exercise_id = e.id
            WHERE es.student_id = ?
            ORDER BY es.id DESC
        """
        cursor = db.execute(sql, (student_id,))
        return [dict(r) for r in cursor.fetchall()]

    # ────────────────────────────────────────────────────────────
    # XUẤT ĐỀ BÀI VÀ ĐÁP ÁN RA WORD (.DOCX) VÀ PDF (.PDF)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_to_docx(exercise_id: int, output_path: str, include_answers: bool = False) -> bool:
        """Xuất bài tập ra file Word chuẩn đẹp (có tùy chọn kèm đáp án)."""
        ex = ExerciseService.get_exercise_by_id(exercise_id)
        if not ex:
            raise ValueError("Không tìm thấy bài tập!")

        import docx
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = docx.Document()
        for s in doc.sections:
            s.top_margin = Inches(0.8)
            s.bottom_margin = Inches(0.8)
            s.left_margin = Inches(0.8)
            s.right_margin = Inches(0.8)

        # Header
        p_hd = doc.add_paragraph()
        p_hd.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_hd = p_hd.add_run("ENGLISH TEACHING CENTER - BÀI TẬP VẬN DỤNG")
        r_hd.font.name = "Segoe UI"
        r_hd.font.size = Pt(11)
        r_hd.font.bold = True
        r_hd.font.color.rgb = RGBColor(0x1A, 0x23, 0x7E)

        p_t = doc.add_paragraph()
        p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_t = p_t.add_run(ex.get("title", "ENGLISH EXERCISE").upper())
        r_t.font.name = "Segoe UI"
        r_t.font.size = Pt(15)
        r_t.font.bold = True
        r_t.font.color.rgb = RGBColor(0x0D, 0x47, 0xA1)

        grade_txt = f"Khối {ex.get('grade_level')}" if ex.get("grade_level") else "Chung"
        type_txt = EXERCISE_TYPE_LABELS.get(ex.get("exercise_type"), ex.get("exercise_type"))
        p_sub = doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_sub = p_sub.add_run(f"{grade_txt}  •  Dạng bài: {type_txt}  •  Thời gian / Thang điểm: {ex.get('total_points', 10)} điểm")
        r_sub.font.name = "Segoe UI"
        r_sub.font.size = Pt(10)
        r_sub.font.italic = True

        if ex.get("instructions"):
            p_inst = doc.add_paragraph()
            r_inst = p_inst.add_run(f"📌 Hướng dẫn làm bài: {ex['instructions']}")
            r_inst.font.name = "Segoe UI"
            r_inst.font.size = Pt(10.5)
            r_inst.font.bold = True

        # Nếu có bài đọc
        if ex.get("reading_passage"):
            p_rp = doc.add_paragraph()
            p_rp.paragraph_format.space_before = Pt(8)
            r_rp_title = p_rp.add_run("READING PASSAGE:\n")
            r_rp_title.font.bold = True
            r_rp = p_rp.add_run(ex["reading_passage"])
            r_rp.font.size = Pt(10)

        # Danh sách câu hỏi
        questions = ex.get("questions", [])
        for q in questions:
            num = q["question_number"]
            pts = q.get("points", 1.0)
            p_q = doc.add_paragraph()
            p_q.paragraph_format.space_before = Pt(8)
            p_q.paragraph_format.space_after = Pt(2)

            r_qnum = p_q.add_run(f"Question {num} ({pts} pts): ")
            r_qnum.font.bold = True
            r_qnum.font.color.rgb = RGBColor(0x15, 0x65, 0xC0)

            p_q.add_run(q["question_text"])

            # Options nếu có
            opts = q.get("parsed_options")
            if isinstance(opts, list) and opts:
                for opt in opts:
                    p_opt = doc.add_paragraph()
                    p_opt.paragraph_format.left_indent = Inches(0.4)
                    p_opt.paragraph_format.space_before = Pt(1)
                    p_opt.paragraph_format.space_after = Pt(1)
                    p_opt.add_run(str(opt))

            # Nếu xuất kèm đáp án
            if include_answers:
                p_ans = doc.add_paragraph()
                p_ans.paragraph_format.left_indent = Inches(0.4)
                r_ans = p_ans.add_run(f"👉 Đáp án: {q['correct_answer']}")
                r_ans.font.bold = True
                r_ans.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32)
                if q.get("explanation"):
                    p_ans.add_run(f" | Giải thích: {q['explanation']}")

        doc.save(output_path)
        return True

    @staticmethod
    def export_to_pdf(exercise_id: int, output_path: str, include_answers: bool = False) -> bool:
        """Xuất bài tập ra file PDF có hỗ trợ tiếng Việt qua PySide6."""
        ex = ExerciseService.get_exercise_by_id(exercise_id)
        if not ex:
            raise ValueError("Không tìm thấy bài tập!")

        from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout
        from PySide6.QtCore import QMarginsF

        grade_txt = f"Khối {ex.get('grade_level')}" if ex.get("grade_level") else "Chung"
        type_txt = EXERCISE_TYPE_LABELS.get(ex.get("exercise_type"), ex.get("exercise_type"))

        questions_html = ""
        for q in ex.get("questions", []):
            num = q["question_number"]
            pts = q.get("points", 1.0)

            opts_html = ""
            opts = q.get("parsed_options")
            if isinstance(opts, list) and opts:
                opts_html = "<div style='margin-left: 20px; margin-top: 4px;'>"
                for opt in opts:
                    opts_html += f"<div style='margin-bottom: 2px;'>{opt}</div>"
                opts_html += "</div>"

            ans_html = ""
            if include_answers:
                ans_html = f"""
                <div style='margin-left: 20px; color: #2E7D32; font-weight: bold; margin-top: 4px;'>
                    👉 Đáp án: {q['correct_answer']}
                    {"<span style='color: #555; font-weight: normal;'> | Giải thích: " + q.get('explanation') + "</span>" if q.get('explanation') else ""}
                </div>
                """

            questions_html += f"""
            <div style="margin-top: 12px; margin-bottom: 6px;">
                <b style="color: #1565C0;">Question {num} ({pts} pts):</b> {q['question_text']}
                {opts_html}
                {ans_html}
            </div>
            """

        rp_html = ""
        if ex.get("reading_passage"):
            rp_html = f"""
            <div style="background-color: #F8F9FA; border: 1px solid #ECEFF1; padding: 10px; margin-top: 10px; border-radius: 6px;">
                <b>READING PASSAGE:</b><br>{ex['reading_passage'].replace(chr(10), '<br>')}
            </div>
            """

        html_content = f"""
        <html>
        <body style="font-family: 'Segoe UI', Arial, sans-serif; padding: 10px; color: #212121;">
            <div style="text-align: center; color: #1A237E; font-size: 11pt; font-weight: bold;">
                ENGLISH TEACHING CENTER - BÀI TẬP VẬN DỤNG
            </div>
            <div style="text-align: center; color: #0D47A1; font-size: 16pt; font-weight: bold; margin-top: 5px;">
                {ex.get('title', 'ENGLISH EXERCISE').upper()}
            </div>
            <div style="text-align: center; font-size: 10pt; color: #546E7A; margin-bottom: 15px;">
                {grade_txt}  •  Dạng bài: {type_txt}  •  Thang điểm: {ex.get('total_points', 10)} điểm
            </div>

            {f"<div style='font-size: 10.5pt; font-weight: bold; margin-bottom: 8px;'>📌 Hướng dẫn làm bài: {ex['instructions']}</div>" if ex.get('instructions') else ""}
            {rp_html}
            {questions_html}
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
