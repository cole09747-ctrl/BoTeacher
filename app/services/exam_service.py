"""Dịch vụ quản lý Đề kiểm tra (Exam Service).

Cung cấp đầy đủ các nghiệp vụ:
- Tạo đề theo khối 6–12, loại đề 15', 45', Giữa kỳ, Cuối kỳ, Ôn tập
- Chọn câu hỏi từ Ngân hàng câu hỏi hoặc phân bổ tự động theo Ma trận đề
- Xem trước, biên tập, thay thế câu hỏi, kiểm tra tổng điểm
- Tạo nhiều mã đề (trộn câu hỏi, trộn phương án, giữ nguyên đáp án đúng chuẩn xác)
- Tạo bảng đáp án và hướng dẫn chấm riêng (Rubric)
- Chấm tự động câu hỏi khách quan & chấm thủ công câu tự luận
- Xuất đề, đáp án, lời giải chi tiết sang file Word (.docx) và PDF
- Quản lý và lưu trữ lịch sử đề thi vào SQLite
"""

import os
import re
import json
import random
from datetime import datetime

from app.config import EXPORTS_DIR
from app.database.connection import get_db

EXAM_TYPES = {
    "15_min": {
        "code": "15_min",
        "name": "Kiểm tra 15 phút",
        "duration": 15,
        "default_questions": 10,
        "default_points": 10.0,
        "description": "Kiểm tra thường xuyên đầu giờ hoặc cuối bài học.",
    },
    "45_min": {
        "code": "45_min",
        "name": "Kiểm tra 45 phút (1 tiết)",
        "duration": 45,
        "default_questions": 25,
        "default_points": 10.0,
        "description": "Kiểm tra định kỳ sau 2-3 Unit kiến thức.",
    },
    "mid_term": {
        "code": "mid_term",
        "name": "Kiểm tra Giữa học kỳ",
        "duration": 60,
        "default_questions": 40,
        "default_points": 10.0,
        "description": "Đánh giá giữa kỳ bao quát các kỹ năng và kiến thức nửa học kỳ.",
    },
    "final_term": {
        "code": "final_term",
        "name": "Kiểm tra Cuối học kỳ",
        "duration": 60,
        "default_questions": 40,
        "default_points": 10.0,
        "description": "Đánh giá cuối kỳ chuẩn kiến thức kỹ năng GDPT.",
    },
    "review": {
        "code": "review",
        "name": "Đề thi Ôn tập / Đề mẫu",
        "duration": 45,
        "default_questions": 30,
        "default_points": 10.0,
        "description": "Đề luyện tập, thi thử hoặc củng cố kiến thức trước kỳ thi.",
    },
}

DEFAULT_MATRIX = {
    "Nhận biết": 40,    # 40%
    "Thông hiểu": 30,   # 30%
    "Vận dụng": 20,     # 20%
    "Vận dụng cao": 10, # 10%
}


class ExamService:
    """Xử lý toàn bộ logic nghiệp vụ của Phân hệ Tạo Đề kiểm tra."""

    # ────────────────────────────────────────────────────────────
    # 1. ĐỊNH DANH & MÃ ĐỀ THI
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def generate_exam_code(grade_level: int = 8, exam_type: str = "45_min") -> str:
        """Sinh mã đề thi chính tự động dạng DE08_GK1_01 hoặc DE09_15P_01."""
        db = get_db()
        prefix_type = "KT"
        if "15" in exam_type:
            prefix_type = "15P"
        elif "45" in exam_type:
            prefix_type = "45P"
        elif "mid" in exam_type or "giữa" in exam_type.lower():
            prefix_type = "GK"
        elif "final" in exam_type or "cuối" in exam_type.lower():
            prefix_type = "CK"
        elif "review" in exam_type:
            prefix_type = "OT"

        prefix = f"DE{grade_level:02d}_{prefix_type}"
        cursor = db.execute("SELECT exam_code FROM exams WHERE exam_code LIKE ?", (f"{prefix}%",))
        rows = cursor.fetchall()
        max_num = 0
        pattern = re.compile(rf"^{prefix}_(\d+)$")
        for r in rows:
            c = r["exam_code"] or ""
            m = pattern.match(c)
            if m:
                try:
                    num = int(m.group(1))
                    if num > max_num:
                        max_num = num
                except ValueError:
                    pass

        if max_num == 0:
            count_row = db.execute("SELECT COUNT(*) FROM exams").fetchone()
            if count_row and count_row[0]:
                max_num = count_row[0]

        return f"{prefix}_{max_num + 1:02d}"

    # ────────────────────────────────────────────────────────────
    # 2. PHÂN BỔ CÂU HỎI TỰ ĐỘNG THEO MA TRẬN ĐỀ (MATRIX SAMPLING)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def generate_questions_by_matrix(
        grade_level: int,
        total_questions: int = 40,
        textbook_name: str = None,
        topic: str = None,
        cognitive_ratio: dict = None,
        skill_distribution: dict = None,
        preferred_types: list = None,
        exclude_question_ids: list = None,
    ) -> list[int]:
        """Tự động chọn các câu hỏi từ Ngân hàng câu hỏi khớp với ma trận đề.

        Đảm bảo:
        - Không trùng lặp câu hỏi trong cùng một đề thi.
        - Khớp tỉ lệ mức độ nhận thức (Nhận biết, Thông hiểu, Vận dụng, Vận dụng cao).
        - Đảm bảo đủ số lượng câu hỏi yêu cầu (fallback tự động nếu ngân hàng thiếu câu ở mức độ cụ thể).
        """
        db = get_db()
        cog_ratio = cognitive_ratio or DEFAULT_MATRIX

        # Tính số câu cho từng mức độ nhận thức
        # Ví dụ: Nhận biết 40% của 40 câu = 16 câu
        target_counts = {}
        allocated = 0
        cog_keys = ["Nhận biết", "Thông hiểu", "Vận dụng", "Vận dụng cao"]
        for key in cog_keys:
            pct = cog_ratio.get(key, 25)
            cnt = int(round(total_questions * (pct / 100.0)))
            target_counts[key] = cnt
            allocated += cnt

        # Điều chỉnh chênh lệch làm tròn
        diff = total_questions - sum(target_counts.values())
        if diff != 0:
            target_counts["Thông hiểu"] = max(0, target_counts.get("Thông hiểu", 0) + diff)

        selected_ids = []
        excluded = set(exclude_question_ids or [])

        # Truy vấn ứng viên theo từng mức độ nhận thức
        for cog_level, count_needed in target_counts.items():
            if count_needed <= 0:
                continue

            conditions = ["status = 'Hoạt động'"]
            params = []

            if grade_level:
                conditions.append("grade_level = ?")
                params.append(grade_level)

            clean_cog = cog_level.split(" ")[0]
            conditions.append("cognitive_level LIKE ?")
            params.append(f"{clean_cog}%")

            if textbook_name and textbook_name not in ["Tất cả", "Tất cả bộ sách", ""]:
                conditions.append("textbook_name = ?")
                params.append(textbook_name)

            if topic and topic.strip():
                conditions.append("topic LIKE ?")
                params.append(f"%{topic.strip()}%")

            if preferred_types and len(preferred_types) > 0:
                placeholders = ",".join(["?"] * len(preferred_types))
                conditions.append(f"question_type IN ({placeholders})")
                params.extend(preferred_types)

            sql = f"SELECT id FROM questions WHERE {' AND '.join(conditions)}"
            cursor = db.execute(sql, params)
            candidates = [r["id"] for r in cursor.fetchall() if r["id"] not in excluded]

            random.shuffle(candidates)
            picked = candidates[:count_needed]
            selected_ids.extend(picked)
            excluded.update(picked)

        # Fallback 1: Nếu chưa đủ số lượng, bốc thêm từ cùng khối lớp
        if len(selected_ids) < total_questions:
            needed = total_questions - len(selected_ids)
            sql_fallback = "SELECT id FROM questions WHERE status = 'Hoạt động'"
            params_fb = []
            if grade_level:
                sql_fallback += " AND grade_level = ?"
                params_fb.append(grade_level)
            cursor_fb = db.execute(sql_fallback, params_fb)
            fb_candidates = [r["id"] for r in cursor_fb.fetchall() if r["id"] not in excluded]
            random.shuffle(fb_candidates)
            picked_fb = fb_candidates[:needed]
            selected_ids.extend(picked_fb)
            excluded.update(picked_fb)

        # Fallback 2: Nếu ngân hàng chưa đủ câu của khối đó, bốc từ toàn bộ ngân hàng
        if len(selected_ids) < total_questions:
            needed = total_questions - len(selected_ids)
            cursor_all = db.execute("SELECT id FROM questions WHERE status = 'Hoạt động'")
            all_candidates = [r["id"] for r in cursor_all.fetchall() if r["id"] not in excluded]
            random.shuffle(all_candidates)
            selected_ids.extend(all_candidates[:needed])

        return selected_ids

    # ────────────────────────────────────────────────────────────
    # 3. QUẢN LÝ ĐỀ THI (CRUD & VALIDATION)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def validate_exam(data: dict, questions_list: list[dict], allow_duplicates: bool = False) -> list[str]:
        """Kiểm tra tính hợp lệ của đề thi trước khi lưu."""
        errors = []
        title = (data.get("title") or "").strip()
        if not title:
            errors.append("Tiêu đề bài kiểm tra không được để trống.")

        if not questions_list or len(questions_list) == 0:
            errors.append("Đề kiểm tra phải có ít nhất 1 câu hỏi.")

        # Kiểm tra trùng câu hỏi
        if not allow_duplicates:
            q_ids = [q.get("question_id") or q.get("id") for q in questions_list if q.get("question_id") or q.get("id")]
            if len(q_ids) != len(set(q_ids)):
                errors.append("Đề thi đang có câu hỏi bị trùng lặp. Vui lòng kiểm tra lại danh sách câu hỏi.")

        # Kiểm tra tổng điểm
        total_marks = float(data.get("total_marks") or 10.0)
        calc_marks = sum(float(q.get("marks") or 1.0) for q in questions_list)
        # Cho phép sai số nhỏ do làm tròn số thực
        if abs(total_marks - calc_marks) > 0.1:
            errors.append(f"Tổng điểm các câu hỏi ({calc_marks:.2f}đ) chưa khớp với Tổng điểm đề thi ({total_marks:.2f}đ).")

        return errors

    @staticmethod
    def create_exam(exam_data: dict, questions_list: list[dict], allow_duplicates: bool = False) -> int:
        """Tạo mới một bài kiểm tra và lưu vào cơ sở dữ liệu SQLite."""
        errors = ExamService.validate_exam(exam_data, questions_list, allow_duplicates=allow_duplicates)
        if errors:
            raise ValueError("\n".join(errors))

        db = get_db()
        grade = exam_data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else 8

        exam_code = (exam_data.get("exam_code") or "").strip()
        if not exam_code:
            exam_code = ExamService.generate_exam_code(grade_val, exam_data.get("exam_type", "45_min"))

        matrix_json = exam_data.get("matrix_json")
        matrix_str = json.dumps(matrix_json, ensure_ascii=False) if isinstance(matrix_json, dict) else (matrix_json or "")

        cursor = db.execute(
            """
            INSERT INTO exams (
                title, exam_code, grade_level, exam_type, semester,
                textbook_name, topic, class_id, exam_date, duration,
                total_marks, status, matrix_json, notes, rubric_guide
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exam_data.get("title", "").strip(),
                exam_code,
                grade_val,
                exam_data.get("exam_type") or "45_min",
                exam_data.get("semester") or "Học kỳ 1",
                (exam_data.get("textbook_name") or "").strip(),
                (exam_data.get("topic") or "").strip(),
                exam_data.get("class_id"),
                exam_data.get("exam_date") or datetime.now().strftime("%Y-%m-%d"),
                int(exam_data.get("duration") or 45),
                float(exam_data.get("total_marks") or 10.0),
                exam_data.get("status") or "Chính thức",
                matrix_str,
                (exam_data.get("notes") or "").strip(),
                (exam_data.get("rubric_guide") or "").strip(),
            ),
        )
        exam_id = cursor.lastrowid

        # Lưu danh sách câu hỏi gốc vào exam_questions
        for idx, q in enumerate(questions_list, start=1):
            qid = q.get("question_id") or q.get("id")
            marks = float(q.get("marks") or 1.0)
            db.execute(
                "INSERT INTO exam_questions (exam_id, question_id, marks, order_num) VALUES (?, ?, ?, ?)",
                (exam_id, qid, marks, idx),
            )

        db.commit()

        # Tự động sinh mã đề gốc (Mã 101) mặc định
        try:
            ExamService.generate_variants(exam_id, num_variants=1, variant_codes=["101"], shuffle_questions=False, shuffle_options=False)
        except Exception:
            pass

        return exam_id

    @staticmethod
    def update_exam(exam_id: int, exam_data: dict, questions_list: list[dict] = None) -> bool:
        """Cập nhật thông tin bài kiểm tra và cập nhật lại câu hỏi (nếu có)."""
        db = get_db()
        grade = exam_data.get("grade_level")
        grade_val = int(grade) if grade not in [None, ""] else 8

        matrix_json = exam_data.get("matrix_json")
        matrix_str = json.dumps(matrix_json, ensure_ascii=False) if isinstance(matrix_json, dict) else (matrix_json or "")

        db.execute(
            """
            UPDATE exams SET
                title = ?,
                exam_code = ?,
                grade_level = ?,
                exam_type = ?,
                semester = ?,
                textbook_name = ?,
                topic = ?,
                class_id = ?,
                exam_date = ?,
                duration = ?,
                total_marks = ?,
                status = ?,
                matrix_json = ?,
                notes = ?,
                rubric_guide = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                exam_data.get("title", "").strip(),
                exam_data.get("exam_code", "").strip(),
                grade_val,
                exam_data.get("exam_type") or "45_min",
                exam_data.get("semester") or "Học kỳ 1",
                (exam_data.get("textbook_name") or "").strip(),
                (exam_data.get("topic") or "").strip(),
                exam_data.get("class_id"),
                exam_data.get("exam_date"),
                int(exam_data.get("duration") or 45),
                float(exam_data.get("total_marks") or 10.0),
                exam_data.get("status") or "Chính thức",
                matrix_str,
                (exam_data.get("notes") or "").strip(),
                (exam_data.get("rubric_guide") or "").strip(),
                exam_id,
            ),
        )

        if questions_list is not None:
            # Xóa các câu hỏi cũ của đề này và ghi mới
            db.execute("DELETE FROM exam_questions WHERE exam_id = ?", (exam_id,))
            for idx, q in enumerate(questions_list, start=1):
                qid = q.get("question_id") or q.get("id")
                marks = float(q.get("marks") or 1.0)
                db.execute(
                    "INSERT INTO exam_questions (exam_id, question_id, marks, order_num) VALUES (?, ?, ?, ?)",
                    (exam_id, qid, marks, idx),
                )

        db.commit()
        return True

    @staticmethod
    def delete_exam(exam_id: int) -> bool:
        """Xóa bài kiểm tra và toàn bộ liên kết câu hỏi, mã đề con, kết quả thi."""
        db = get_db()
        # Lấy danh sách variant_id để xóa sạch exam_variant_questions
        var_rows = db.execute("SELECT id FROM exam_variants WHERE exam_id = ?", (exam_id,)).fetchall()
        for v in var_rows:
            db.execute("DELETE FROM exam_variant_questions WHERE variant_id = ?", (v["id"],))
        db.execute("DELETE FROM exam_variants WHERE exam_id = ?", (exam_id,))
        db.execute("DELETE FROM exam_questions WHERE exam_id = ?", (exam_id,))
        db.execute("DELETE FROM exam_results WHERE exam_id = ?", (exam_id,))
        db.execute("DELETE FROM exams WHERE id = ?", (exam_id,))
        db.commit()
        return True

    @staticmethod
    def get_exam_by_id(exam_id: int) -> dict:
        """Lấy thông tin chi tiết của bài kiểm tra."""
        db = get_db()
        sql = """
            SELECT e.*, c.class_name
            FROM exams e
            LEFT JOIN classes c ON e.class_id = c.id
            WHERE e.id = ?
        """
        row = db.execute(sql, (exam_id,)).fetchone()
        if not row:
            return None
        res = dict(row)
        if res.get("matrix_json"):
            try:
                res["parsed_matrix"] = json.loads(res["matrix_json"])
            except Exception:
                res["parsed_matrix"] = {}
        else:
            res["parsed_matrix"] = {}
        return res

    @staticmethod
    def get_exam_questions(exam_id: int) -> list[dict]:
        """Lấy danh sách các câu hỏi của bài kiểm tra kèm thứ tự và điểm số."""
        db = get_db()
        sql = """
            SELECT eq.id as eq_id, eq.marks, eq.order_num,
                   q.id as question_id, q.question_code, q.question_text,
                   q.question_type, q.grade_level, q.textbook_name, q.unit,
                   q.topic, q.skill, q.cognitive_level, q.difficulty,
                   q.option_a, q.option_b, q.option_c, q.option_d,
                   q.options, q.correct_answer, q.explanation
            FROM exam_questions eq
            JOIN questions q ON eq.question_id = q.id
            WHERE eq.exam_id = ?
            ORDER BY eq.order_num ASC
        """
        rows = db.execute(sql, (exam_id,)).fetchall()
        results = []
        for r in rows:
            item = dict(r)
            results.append(item)
        return results

    @staticmethod
    def get_all_exams(
        search_query: str = "",
        grade_filter: int = None,
        type_filter: str = None,
        class_filter: int = None,
        status_filter: str = None,
    ) -> list[dict]:
        """Lấy danh sách tất cả các bài kiểm tra có bộ lọc và thống kê số câu hỏi."""
        db = get_db()
        conditions = []
        params = []

        if search_query:
            q = f"%{search_query.strip()}%"
            conditions.append("(e.title LIKE ? OR e.exam_code LIKE ? OR e.topic LIKE ?)")
            params.extend([q, q, q])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("e.grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if type_filter and type_filter not in ["Tất cả", "Tất cả loại đề", ""]:
            conditions.append("e.exam_type = ?")
            params.append(type_filter)

        if class_filter:
            conditions.append("e.class_id = ?")
            params.append(class_filter)

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("e.status = ?")
            params.append(status_filter)

        sql = """
            SELECT e.*, c.class_name,
                   (SELECT COUNT(*) FROM exam_questions eq WHERE eq.exam_id = e.id) as question_count,
                   (SELECT COUNT(*) FROM exam_variants ev WHERE ev.exam_id = e.id) as variant_count,
                   (SELECT COUNT(*) FROM exam_results er WHERE er.exam_id = e.id) as submission_count
            FROM exams e
            LEFT JOIN classes c ON e.class_id = c.id
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY e.id DESC"

        cursor = db.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]

    # ────────────────────────────────────────────────────────────
    # 4. TẠO NHIỀU MÃ ĐỀ & TRỘN CÂU HỎI / PHƯƠNG ÁN (SHUFFLE ALGORITHM)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def generate_variants(
        exam_id: int,
        num_variants: int = 4,
        variant_codes: list[str] = None,
        shuffle_questions: bool = True,
        shuffle_options: bool = True,
    ) -> list[dict]:
        """Tạo nhiều mã đề thi bằng cách xáo trộn câu hỏi và phương án trả lời.

        NGUYÊN TẮC BẢO TOÀN ĐÁP ÁN:
        - Tuyệt đối không thay đổi bản chất đáp án đúng khi trộn phương án.
        - Tìm nội dung text của phương án đúng ban đầu (VD: nếu đáp án là 'A' và option_a='banana').
        - Xáo trộn danh sách các phương án A, B, C, D.
        - Xác định vị trí chữ cái mới (A, B, C, D) mà 'banana' rơi vào.
        - Cập nhật correct_answer mới của câu hỏi trong mã đề đó = chữ cái mới.
        """
        db = get_db()
        orig_questions = ExamService.get_exam_questions(exam_id)
        if not orig_questions:
            raise ValueError("Đề thi chưa có câu hỏi nào để trộn mã đề!")

        if not variant_codes:
            # Tự sinh mã: 101, 102, 103, 104...
            base = 100
            variant_codes = [str(base + i + 1) for i in range(num_variants)]
        else:
            variant_codes = variant_codes[:num_variants]

        created_variants = []

        for code in variant_codes:
            # Xóa mã đề cũ nếu trùng code
            existing = db.execute(
                "SELECT id FROM exam_variants WHERE exam_id = ? AND variant_code = ?",
                (exam_id, code),
            ).fetchone()
            if existing:
                db.execute("DELETE FROM exam_variant_questions WHERE variant_id = ?", (existing["id"],))
                db.execute("DELETE FROM exam_variants WHERE id = ?", (existing["id"],))

            # Tạo record exam_variants
            cursor_v = db.execute(
                "INSERT INTO exam_variants (exam_id, variant_code, title) VALUES (?, ?, ?)",
                (exam_id, code, f"Mã đề {code}"),
            )
            variant_id = cursor_v.lastrowid

            # Bản sao danh sách câu hỏi để xáo trộn
            q_list = list(orig_questions)
            if shuffle_questions:
                # Xáo trộn thứ tự các câu hỏi
                random.shuffle(q_list)

            # Lưu từng câu hỏi vào exam_variant_questions
            for order_idx, q in enumerate(q_list, start=1):
                qid = q["question_id"]
                marks = q["marks"]
                q_text = q["question_text"]
                q_type = q["question_type"]
                explanation = q["explanation"] or ""
                orig_ans = (q["correct_answer"] or "").strip()

                oa = (q["option_a"] or "").strip()
                ob = (q["option_b"] or "").strip()
                oc = (q["option_c"] or "").strip()
                od = (q["option_d"] or "").strip()

                final_ans = orig_ans
                final_oa, final_ob, final_oc, final_od = oa, ob, oc, od

                # Xáo trộn phương án cho câu hỏi trắc nghiệm (nếu có từ 2 phương án trở lên)
                if shuffle_options and q_type == "multiple_choice" and (oa or ob):
                    options_map = {"A": oa, "B": ob, "C": oc, "D": od}
                    clean_orig_ans = orig_ans.upper()

                    # Xác định nội dung văn bản đúng
                    if clean_orig_ans in options_map and options_map[clean_orig_ans]:
                        correct_text = options_map[clean_orig_ans]
                    else:
                        # Có thể correct_answer đã lưu trực tiếp text
                        correct_text = orig_ans

                    # Lấy danh sách các phương án thực sự có dữ liệu
                    active_opts = [x for x in [oa, ob, oc, od] if x]
                    # Xáo trộn nội dung
                    random.shuffle(active_opts)

                    final_oa = active_opts[0] if len(active_opts) > 0 else ""
                    final_ob = active_opts[1] if len(active_opts) > 1 else ""
                    final_oc = active_opts[2] if len(active_opts) > 2 else ""
                    final_od = active_opts[3] if len(active_opts) > 3 else ""

                    # Định vị lại chữ cái đáp án đúng mới
                    new_ans_letter = None
                    if final_oa == correct_text:
                        new_ans_letter = "A"
                    elif final_ob == correct_text:
                        new_ans_letter = "B"
                    elif final_oc == correct_text:
                        new_ans_letter = "C"
                    elif final_od == correct_text:
                        new_ans_letter = "D"

                    if new_ans_letter:
                        final_ans = new_ans_letter
                    else:
                        final_ans = orig_ans

                db.execute(
                    """
                    INSERT INTO exam_variant_questions (
                        variant_id, question_id, order_num, marks,
                        question_text, question_type, option_a, option_b,
                        option_c, option_d, correct_answer, explanation
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        variant_id, qid, order_idx, marks,
                        q_text, q_type, final_oa, final_ob,
                        final_oc, final_od, final_ans, explanation
                    ),
                )

            created_variants.append({
                "id": variant_id,
                "variant_code": code,
                "title": f"Mã đề {code}",
                "question_count": len(q_list),
            })

        db.commit()
        return created_variants

    @staticmethod
    def get_variants(exam_id: int) -> list[dict]:
        """Lấy danh sách các mã đề con của một bài kiểm tra."""
        db = get_db()
        sql = """
            SELECT ev.*,
                   (SELECT COUNT(*) FROM exam_variant_questions evq WHERE evq.variant_id = ev.id) as question_count
            FROM exam_variants ev
            WHERE ev.exam_id = ?
            ORDER BY ev.variant_code ASC
        """
        return [dict(r) for r in db.execute(sql, (exam_id,)).fetchall()]

    @staticmethod
    def get_variant_questions(variant_id: int) -> list[dict]:
        """Lấy danh sách câu hỏi của một mã đề con đã trộn."""
        db = get_db()
        sql = """
            SELECT evq.*, q.question_code, q.skill, q.cognitive_level, q.difficulty
            FROM exam_variant_questions evq
            LEFT JOIN questions q ON evq.question_id = q.id
            WHERE evq.variant_id = ?
            ORDER BY evq.order_num ASC
        """
        return [dict(r) for r in db.execute(sql, (variant_id,)).fetchall()]

    # ────────────────────────────────────────────────────────────
    # 5. TẠO ĐÁP ÁN & HƯỚNG DẪN CHẤM (ANSWER KEY & RUBRIC)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_answer_key(exam_id: int, variant_id: int = None) -> list[dict]:
        """Lấy bảng đáp án chuẩn kèm điểm số và giải thích."""
        if variant_id:
            questions = ExamService.get_variant_questions(variant_id)
        else:
            questions = ExamService.get_exam_questions(exam_id)

        answer_key = []
        for q in questions:
            answer_key.append({
                "order_num": q["order_num"],
                "question_code": q.get("question_code") or f"CH{q['question_id']:04d}",
                "question_type": q.get("question_type"),
                "correct_answer": q.get("correct_answer"),
                "marks": q.get("marks", 1.0),
                "explanation": q.get("explanation") or "",
            })
        return answer_key

    @staticmethod
    def get_matrix_comparison_table(exam_id: int) -> dict:
        """Tạo bảng đối chiếu đáp án nhanh giữa các mã đề (Quick Grading Table).

        Ví dụ:
        Câu 1: Mã 101 là A, Mã 102 là C, Mã 103 là D, Mã 104 là B...
        Rất tiện lợi cho giáo viên so đáp án chấm bài thi trên lớp.
        """
        variants = ExamService.get_variants(exam_id)
        if not variants:
            return {"headers": [], "rows": []}

        headers = ["Câu"] + [f"Mã {v['variant_code']}" for v in variants]
        # Lấy câu hỏi từng mã đề
        var_data = {}
        max_q = 0
        for v in variants:
            v_qs = ExamService.get_variant_questions(v["id"])
            var_data[v["variant_code"]] = {q["order_num"]: q["correct_answer"] for q in v_qs}
            if len(v_qs) > max_q:
                max_q = len(v_qs)

        rows = []
        for q_idx in range(1, max_q + 1):
            row = [str(q_idx)]
            for v in variants:
                row.append(var_data.get(v["variant_code"], {}).get(q_idx, "—"))
            rows.append(row)

        return {"headers": headers, "rows": rows}

    # ────────────────────────────────────────────────────────────
    # 6. CHẤM ĐIỂM TỰ ĐỘNG & CHẤM THỦ CÔNG
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def grade_submission(
        exam_id: int,
        student_id: int,
        variant_id: int = None,
        answers: dict = None,
        essay_scores: dict = None,
        teacher_feedback: str = "",
    ) -> dict:
        """Chấm bài kiểm tra:

        - Tự động chấm câu hỏi trắc nghiệm / khách quan.
        - Cộng điểm tự luận do giáo viên chấm thủ công.
        - Lưu kết quả vào bảng exam_results.
        """
        db = get_db()
        answers = answers or {}
        essay_scores = essay_scores or {}

        # Lấy danh sách câu hỏi của mã đề hoặc đề gốc
        if variant_id:
            questions = ExamService.get_variant_questions(variant_id)
        else:
            questions = ExamService.get_exam_questions(exam_id)

        obj_score = 0.0
        manual_score = 0.0
        total_possible = 0.0
        results_detail = []

        for q in questions:
            ord_num = str(q["order_num"])
            q_type = q["question_type"]
            marks = float(q.get("marks") or 1.0)
            total_possible += marks

            student_ans = (answers.get(ord_num) or "").strip()
            correct_ans = (q.get("correct_answer") or "").strip()

            is_correct = False
            awarded = 0.0

            # Câu hỏi khách quan (trắc nghiệm, điền từ, matching, sắp xếp, biến đổi câu...)
            if q_type in [
                "multiple_choice", "fill_blanks", "matching", "rearrangement",
                "verb_conjugation", "error_correction", "sentence_transformation", "short_answer"
            ]:
                if student_ans and student_ans.strip().upper() == correct_ans.strip().upper():
                    is_correct = True
                    awarded = marks
                    obj_score += marks
                elif ord_num in essay_scores:
                    # Giáo viên có thể chấm tay cho điểm thành phần
                    try:
                        awarded = float(essay_scores[ord_num])
                    except (ValueError, TypeError):
                        awarded = 0.0
                    manual_score += awarded
                    if awarded > 0:
                        is_correct = True
            else:
                # Câu hỏi tự luận / writing
                if ord_num in essay_scores:
                    try:
                        awarded = float(essay_scores[ord_num])
                    except (ValueError, TypeError):
                        awarded = 0.0
                    manual_score += awarded
                    if awarded >= marks * 0.5:
                        is_correct = True

            results_detail.append({
                "order_num": q["order_num"],
                "question_id": q.get("question_id") or q.get("id"),
                "question_type": q_type,
                "student_answer": student_ans,
                "correct_answer": correct_ans,
                "marks_possible": marks,
                "marks_awarded": awarded,
                "is_correct": is_correct,
            })

        total_score = round(obj_score + manual_score, 2)

        # Lưu hoặc cập nhật vào exam_results
        existing = db.execute(
            "SELECT id FROM exam_results WHERE exam_id = ? AND student_id = ?",
            (exam_id, student_id),
        ).fetchone()

        full_submission_json = json.dumps({
            "answers": answers,
            "essay_scores": essay_scores,
            "detail": results_detail,
        }, ensure_ascii=False)

        if existing:
            db.execute(
                """
                UPDATE exam_results SET
                    variant_id = ?,
                    score = ?,
                    objective_score = ?,
                    essay_score = ?,
                    answers_json = ?,
                    notes = ?,
                    teacher_feedback = ?,
                    graded_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (
                    variant_id, total_score, obj_score, manual_score,
                    full_submission_json, teacher_feedback, teacher_feedback,
                    existing["id"],
                ),
            )
            result_id = existing["id"]
        else:
            cur = db.execute(
                """
                INSERT INTO exam_results (
                    exam_id, student_id, variant_id, score,
                    objective_score, essay_score, answers_json,
                    notes, teacher_feedback
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exam_id, student_id, variant_id, total_score,
                    obj_score, manual_score, full_submission_json,
                    teacher_feedback, teacher_feedback,
                ),
            )
            result_id = cur.lastrowid

        db.commit()

        return {
            "result_id": result_id,
            "total_score": total_score,
            "objective_score": obj_score,
            "essay_score": manual_score,
            "total_possible": total_possible,
            "detail": results_detail,
        }

    @staticmethod
    def get_exam_submissions(exam_id: int) -> list[dict]:
        """Lấy danh sách điểm số và kết quả bài làm của học sinh trong đề thi."""
        db = get_db()
        sql = """
            SELECT er.*, s.student_code, s.full_name as student_name,
                   c.class_name, ev.variant_code
            FROM exam_results er
            JOIN students s ON er.student_id = s.id
            LEFT JOIN class_students cs ON s.id = cs.student_id AND cs.status = 'Đang học'
            LEFT JOIN classes c ON cs.class_id = c.id
            LEFT JOIN exam_variants ev ON er.variant_id = ev.id
            WHERE er.exam_id = ?
            ORDER BY s.full_name ASC
        """
        return [dict(r) for r in db.execute(sql, (exam_id,)).fetchall()]

    # ────────────────────────────────────────────────────────────
    # 7. XUẤT ĐỀ THI, ĐÁP ÁN & HƯỚNG DẪN CHẤM SANG WORD (.DOCX)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_to_word(
        exam_id: int,
        variant_id: int = None,
        filepath: str = None,
        mode: str = "exam",  # "exam": Đề thi HS | "key": Đáp án | "full": Đề thi kèm lời giải GV
    ) -> str:
        """Xuất đề thi chuẩn sang định dạng Microsoft Word (.docx)."""
        import docx
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT

        doc = Document()

        # Cấu hình lề trang chuẩn A4 (Lề trái 2.5cm, phải 2cm, trên/dưới 2cm)
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.9)
            section.right_margin = Inches(0.8)

        exam = ExamService.get_exam_by_id(exam_id)
        if not exam:
            raise ValueError("Không tìm thấy thông tin bài kiểm tra!")

        if variant_id:
            variant_obj = [v for v in ExamService.get_variants(exam_id) if v["id"] == variant_id]
            variant_code = variant_obj[0]["variant_code"] if variant_obj else "101"
            questions = ExamService.get_variant_questions(variant_id)
        else:
            variant_code = "GỐC"
            questions = ExamService.get_exam_questions(exam_id)

        # ── Header Đề thi chuẩn Bộ Giáo Dục ──
        table_hdr = doc.add_table(rows=2, cols=2)
        table_hdr.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_hdr.autofit = False

        # Cột trái
        c00 = table_hdr.cell(0, 0)
        p00 = c00.paragraphs[0]
        p00.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p00.add_run("TRUNG TÂM TIẾNG ANH\nENGLISH TEACHING CENTER")
        r.bold = True
        r.font.size = Pt(10)
        r.font.name = "Segoe UI"

        # Cột phải
        c01 = table_hdr.cell(0, 1)
        p01 = c01.paragraphs[0]
        p01.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p01.add_run(f"BÀI KIỂM TRA {exam.get('exam_type', 'ĐỊNH KỲ').upper()}\nNĂM HỌC 2026 - 2027")
        r.bold = True
        r.font.size = Pt(10)
        r.font.name = "Segoe UI"

        # Dòng 2 tiêu đề
        c10 = table_hdr.cell(1, 0)
        p10 = c10.paragraphs[0]
        p10.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p10.add_run(f"Môn: Tiếng Anh - Khối {exam.get('grade_level', 8)}\nThời gian làm bài: {exam.get('duration', 45)} phút")
        r.font.size = Pt(9.5)
        r.font.italic = True
        r.font.name = "Segoe UI"

        c11 = table_hdr.cell(1, 1)
        p11 = c11.paragraphs[0]
        p11.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = p11.add_run(f"MÃ ĐỀ THI: {variant_code}\n(Đề thi gồm có {len(questions)} câu)")
        r.bold = True
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(26, 35, 126)  # Deep Navy Blue
        r.font.name = "Segoe UI"

        doc.add_paragraph()  # khoảng cách

        # Khung điền thông tin thí sinh (nếu chế độ exam)
        if mode in ["exam", "full"]:
            p_stu = doc.add_paragraph()
            p_stu.paragraph_format.space_after = Pt(8)
            r = p_stu.add_run("Họ và tên thí sinh: ..............................................................  Lớp: ...................  SBD: ...................")
            r.font.size = Pt(10)
            r.font.italic = True
            r.font.name = "Segoe UI"

            line_p = doc.add_paragraph()
            line_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r_line = line_p.add_run("------------------------ ❖ ------------------------")
            r_line.font.size = Pt(8)
            r_line.font.color.rgb = RGBColor(150, 150, 150)

        # ── NỘI DUNG CÂU HỎI ──
        if mode in ["exam", "full"]:
            p_sec = doc.add_paragraph()
            r_sec = p_sec.add_run("I. QUESTIONS / NỘI DUNG CÂU HỎI")
            r_sec.bold = True
            r_sec.font.size = Pt(11)
            r_sec.font.name = "Segoe UI"

            for q in questions:
                p_q = doc.add_paragraph()
                p_q.paragraph_format.space_before = Pt(6)
                p_q.paragraph_format.space_after = Pt(3)

                r_num = p_q.add_run(f"Câu {q['order_num']}: ")
                r_num.bold = True
                r_num.font.size = Pt(10)
                r_num.font.name = "Segoe UI"

                r_text = p_q.add_run(q.get("question_text") or "")
                r_text.font.size = Pt(10)
                r_text.font.name = "Segoe UI"

                # Điểm
                pts = q.get("marks", 1.0)
                r_pts = p_q.add_run(f"  ({pts:g}đ)")
                r_pts.font.size = Pt(9)
                r_pts.font.italic = True
                r_pts.font.color.rgb = RGBColor(100, 100, 100)

                # Các phương án A, B, C, D
                oa = q.get("option_a")
                ob = q.get("option_b")
                oc = q.get("option_c")
                od = q.get("option_d")

                if oa or ob or oc or od:
                    p_opts = doc.add_paragraph()
                    p_opts.paragraph_format.left_indent = Inches(0.25)
                    p_opts.paragraph_format.space_after = Pt(4)

                    opts_text = []
                    if oa: opts_text.append(f"A. {oa}")
                    if ob: opts_text.append(f"B. {ob}")
                    if oc: opts_text.append(f"C. {oc}")
                    if od: opts_text.append(f"D. {od}")

                    # Trình bày ngang cách đều
                    r_opts = p_opts.add_run("       ".join(opts_text))
                    r_opts.font.size = Pt(9.5)
                    r_opts.font.name = "Segoe UI"

                # Nếu là full (kèm đáp án và giải thích cho GV)
                if mode == "full":
                    p_ans = doc.add_paragraph()
                    p_ans.paragraph_format.left_indent = Inches(0.25)
                    p_ans.paragraph_format.space_after = Pt(6)

                    r_ca = p_ans.add_run(f"➔ Đáp án: {q.get('correct_answer')}  ")
                    r_ca.bold = True
                    r_ca.font.color.rgb = RGBColor(46, 125, 50)  # Green
                    r_ca.font.size = Pt(9.5)

                    if q.get("explanation"):
                        r_exp = p_ans.add_run(f"| Lời giải: {q.get('explanation')}")
                        r_exp.font.italic = True
                        r_exp.font.size = Pt(9)
                        r_exp.font.color.rgb = RGBColor(80, 80, 80)

            p_end = doc.add_paragraph()
            p_end.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_end.paragraph_format.space_before = Pt(14)
            r_end = p_end.add_run("---------- HẾT ----------\n(Cán bộ coi thi không giải thích gì thêm)")
            r_end.font.italic = True
            r_end.font.size = Pt(9)

        # ── BẢNG ĐÁP ÁN & THANG ĐIỂM (Mode key hoặc full) ──
        if mode in ["key", "full"]:
            if mode == "full":
                doc.add_page_break()

            p_key_title = doc.add_paragraph()
            p_key_title.paragraph_format.space_before = Pt(10)
            p_key_title.paragraph_format.space_after = Pt(6)
            r_kt = p_key_title.add_run(f"ĐÁP ÁN & HƯỚNG DẪN CHẤM - MÃ ĐỀ: {variant_code}")
            r_kt.bold = True
            r_kt.font.size = Pt(12)
            r_kt.font.color.rgb = RGBColor(26, 35, 126)

            # Bảng đáp án nhanh
            table_key = doc.add_table(rows=1, cols=4)
            table_key.style = "Table Grid"
            hdr_cells = table_key.rows[0].cells
            hdr_cells[0].text = "Câu"
            hdr_cells[1].text = "Đáp án"
            hdr_cells[2].text = "Điểm"
            hdr_cells[3].text = "Hướng dẫn chấm / Giải thích"

            for cell in hdr_cells:
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.bold = True
                        r.font.size = Pt(9.5)

            for q in questions:
                row_cells = table_key.add_row().cells
                row_cells[0].text = str(q["order_num"])
                row_cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                row_cells[1].text = str(q.get("correct_answer") or "")
                row_cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                row_cells[1].paragraphs[0].runs[0].bold = True

                row_cells[2].text = f"{q.get('marks', 1.0):g}"
                row_cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                row_cells[3].text = q.get("explanation") or "(Theo đáp án chuẩn)"

            # Rubric tự luận nếu có
            if exam.get("rubric_guide"):
                p_rub = doc.add_paragraph()
                p_rub.paragraph_format.space_before = Pt(12)
                r_rub = p_rub.add_run("II. TIÊU CHÍ CHẤM ĐIỂM TỰ LUẬN (RUBRIC):\n")
                r_rub.bold = True
                r_rub.font.size = Pt(10.5)
                r_rub_content = p_rub.add_run(exam.get("rubric_guide"))
                r_rub_content.font.size = Pt(9.5)

        if not filepath:
            out_dir = EXPORTS_DIR
            os.makedirs(out_dir, exist_ok=True)
            fname = f"De_Kiem_Tra_{exam.get('exam_code')}_{variant_code}_{mode}.docx"
            filepath = os.path.join(out_dir, fname)

        doc.save(filepath)
        return filepath

    # ────────────────────────────────────────────────────────────
    # 8. XUẤT ĐỀ THI SANG FILE PDF (OFFLINE QPRINTER / HTML)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_to_pdf(
        exam_id: int,
        variant_id: int = None,
        filepath: str = None,
        mode: str = "exam",
    ) -> str:
        """Xuất đề thi ra PDF định dạng đẹp mắt thông qua Qt Printing / HTML."""
        from PySide6.QtGui import QTextDocument
        from PySide6.QtPrintSupport import QPrinter

        exam = ExamService.get_exam_by_id(exam_id)
        if not exam:
            raise ValueError("Không tìm thấy thông tin bài kiểm tra!")

        if variant_id:
            variant_obj = [v for v in ExamService.get_variants(exam_id) if v["id"] == variant_id]
            variant_code = variant_obj[0]["variant_code"] if variant_obj else "101"
            questions = ExamService.get_variant_questions(variant_id)
        else:
            variant_code = "GỐC"
            questions = ExamService.get_exam_questions(exam_id)

        html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 11pt; color: #111; line-height: 1.4; }}
                table.header-tb {{ width: 100%; border-bottom: 2px solid #1a237e; margin-bottom: 12px; }}
                .center {{ text-align: center; }}
                .right {{ text-align: right; }}
                .bold {{ font-weight: bold; }}
                .title {{ font-size: 13pt; color: #1a237e; font-weight: bold; }}
                .code-box {{ font-size: 12pt; color: #1a237e; font-weight: bold; }}
                .question-title {{ font-weight: bold; margin-top: 10px; margin-bottom: 4px; }}
                .options-box {{ margin-left: 20px; margin-bottom: 8px; }}
                .ans-key {{ color: #2e7d32; font-weight: bold; margin-left: 20px; }}
                table.key-tb {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
                table.key-tb th, table.key-tb td {{ border: 1px solid #999; padding: 6px; text-align: left; }}
                table.key-tb th {{ background-color: #e8eaf6; text-align: center; font-weight: bold; }}
            </style>
        </head>
        <body>
            <table class="header-tb">
                <tr>
                    <td class="center" style="width: 45%;">
                        <b>TRUNG TÂM TIẾNG ANH</b><br>
                        <b>ENGLISH TEACHING CENTER</b>
                    </td>
                    <td class="center" style="width: 55%;">
                        <span class="title">BÀI KIỂM TRA {exam.get('exam_type', 'ĐỊNH KỲ').upper()}</span><br>
                        <b>Môn: Tiếng Anh - Khối {exam.get('grade_level', 8)}</b>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 6px 0;">
                        <i>Thời gian làm bài: {exam.get('duration', 45)} phút</i>
                    </td>
                    <td class="right" style="padding: 6px 0;">
                        <span class="code-box">MÃ ĐỀ: {variant_code}</span> (Gồm {len(questions)} câu)
                    </td>
                </tr>
            </table>
        """

        if mode in ["exam", "full"]:
            html += """
            <p><i>Họ và tên thí sinh: .............................................................. Lớp: ................... SBD: ...................</i></p>
            <hr style="border: none; border-top: 1px dashed #ccc; margin: 8px 0 14px 0;">
            <p style="font-weight: bold; font-size: 11.5pt; color: #1a237e;">I. CÂU HỎI TRẮC NGHIỆM & TỰ LUẬN</p>
            """

            for q in questions:
                pts = q.get("marks", 1.0)
                html += f"""
                <div class="question-title">
                    Câu {q['order_num']}: {q.get('question_text')}
                    <span style="font-size: 9pt; color: #666; font-weight: normal;">({pts:g}đ)</span>
                </div>
                """
                oa, ob, oc, od = q.get("option_a"), q.get("option_b"), q.get("option_c"), q.get("option_d")
                if oa or ob or oc or od:
                    opts_str = ""
                    if oa: opts_str += f"<b>A.</b> {oa}&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
                    if ob: opts_str += f"<b>B.</b> {ob}&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
                    if oc: opts_str += f"<b>C.</b> {oc}&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
                    if od: opts_str += f"<b>D.</b> {od}"
                    html += f'<div class="options-box">{opts_str}</div>'

                if mode == "full":
                    exp = q.get("explanation") or "(Chưa có lời giải)"
                    html += f"""
                    <div class="ans-key">
                        ➔ Đáp án: {q.get('correct_answer')} | <i>Lời giải: {exp}</i>
                    </div>
                    """

            html += '<p class="center" style="margin-top: 25px;"><i>---------- HẾT ----------</i></p>'

        if mode in ["key", "full"]:
            if mode == "full":
                html += '<div style="page-break-before: always;"></div>'

            html += f"""
            <h3 style="color: #1a237e; text-align: center;">ĐÁP ÁN & HƯỚNG DẪN CHẤM - MÃ ĐỀ: {variant_code}</h3>
            <table class="key-tb">
                <tr>
                    <th style="width: 10%;">Câu</th>
                    <th style="width: 15%;">Đáp án</th>
                    <th style="width: 12%;">Điểm</th>
                    <th>Hướng dẫn chấm / Lời giải thích</th>
                </tr>
            """
            for q in questions:
                html += f"""
                <tr>
                    <td class="center">{q['order_num']}</td>
                    <td class="center"><b>{q.get('correct_answer')}</b></td>
                    <td class="center">{q.get('marks', 1.0):g}đ</td>
                    <td>{q.get('explanation') or 'Theo đáp án chuẩn'}</td>
                </tr>
                """
            html += "</table>"

            if exam.get("rubric_guide"):
                html += f"""
                <div style="margin-top: 15px;">
                    <b style="color: #1a237e;">TIÊU CHÍ CHẤM ĐIỂM TỰ LUẬN (RUBRIC):</b>
                    <p style="white-space: pre-wrap;">{exam.get('rubric_guide')}</p>
                </div>
                """

        html += "</body></html>"

        if not filepath:
            out_dir = EXPORTS_DIR
            os.makedirs(out_dir, exist_ok=True)
            fname = f"De_Kiem_Tra_{exam.get('exam_code')}_{variant_code}_{mode}.pdf"
            filepath = os.path.join(out_dir, fname)

        doc = QTextDocument()
        doc.setHtml(html)
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(filepath)
        doc.print_(printer)

        return filepath
