"""Dịch vụ Báo cáo & Phân tích Kết quả Học tập (Report Service).

Cung cấp đầy đủ các tính toán thống kê và phân tích chuyên sâu từ dữ liệu SQLite:
1. Báo cáo điểm từng học sinh (bảng điểm, trung bình, xếp loại, thứ hạng)
2. Báo cáo điểm từng lớp học (điểm trung bình lớp, phổ điểm, tỉ lệ đạt/giỏi)
3. Thống kê kết quả từng bài kiểm tra (phổ điểm, phân tích câu hỏi khó/dễ/thường sai)
4. Biểu đồ tiến bộ theo thời gian (tiến trình điểm số qua các bài thi)
5. Thống kê chuyên cần (tỉ lệ có mặt, nghỉ có phép/không phép, đi muộn)
6. Phân tích kết quả theo 5 Kỹ năng (Vocabulary, Grammar, Reading, Listening, Writing)
7. Phát hiện các nhóm kiến thức học sinh thường làm sai (Error Patterns & Weaknesses)
8. Hồ sơ học tập tổng hợp (Học bạ điện tử - phân biệt rõ điểm số thực tế & nhận xét GV)
9. Xuất báo cáo sang Excel (.xlsx) và PDF
"""

import os
import json
import statistics
from datetime import datetime

from app.config import EXPORTS_DIR
from app.database.connection import get_db
from app.services.student_service import StudentService
from app.services.class_service import ClassService
from app.services.exam_service import ExamService

SKILL_KEYS = [
    "Ngữ pháp",
    "Từ vựng",
    "Đọc hiểu",
    "Nghe hiểu",
    "Viết",
    "Phát âm",
]


class ReportService:
    """Xử lý toàn bộ logic tính toán báo cáo và phân tích kết quả học tập."""

    # ────────────────────────────────────────────────────────────
    # 1. BÁO CÁO ĐIỂM TỪNG HỌC SINH
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_student_grade_report(
        student_id: int,
        from_date: str = None,
        to_date: str = None,
        class_id: int = None,
    ) -> dict:
        """Lấy bảng điểm chi tiết và các chỉ số học tập của một học sinh."""
        db = get_db()
        student = StudentService.get_student_by_id(student_id)
        if not student:
            return None

        conditions = ["er.student_id = ?"]
        params = [student_id]

        if from_date:
            conditions.append("e.exam_date >= ?")
            params.append(from_date)
        if to_date:
            conditions.append("e.exam_date <= ?")
            params.append(to_date)
        if class_id:
            conditions.append("e.class_id = ?")
            params.append(class_id)

        sql_exams = f"""
            SELECT er.*, e.title as exam_title, e.exam_code, e.exam_type,
                   e.exam_date, e.total_marks as max_possible, c.class_name
            FROM exam_results er
            JOIN exams e ON er.exam_id = e.id
            LEFT JOIN classes c ON e.class_id = c.id
            WHERE {' AND '.join(conditions)}
            ORDER BY e.exam_date ASC, er.id ASC
        """
        exam_rows = [dict(r) for r in db.execute(sql_exams, params).fetchall()]

        # Tính toán điểm trung bình quy đổi hệ 10
        scores_10 = []
        for r in exam_rows:
            raw_score = r.get("score") or 0.0
            max_m = r.get("max_possible") or 10.0
            pct = (raw_score / max_m * 10.0) if max_m > 0 else raw_score
            r["score_on_10"] = round(pct, 2)
            scores_10.append(pct)

        avg_score = round(statistics.mean(scores_10), 2) if scores_10 else None
        max_score = round(max(scores_10), 2) if scores_10 else None
        min_score = round(min(scores_10), 2) if scores_10 else None

        # Xếp loại học lực
        academic_rank = "Chưa có dữ liệu"
        if avg_score is not None:
            if avg_score >= 9.0:
                academic_rank = "Xuất sắc"
            elif avg_score >= 8.0:
                academic_rank = "Giỏi"
            elif avg_score >= 6.5:
                academic_rank = "Khá"
            elif avg_score >= 5.0:
                academic_rank = "Trung bình"
            else:
                academic_rank = "Yếu"

        # Tính thứ hạng trong lớp nếu có thông tin lớp
        class_rank_str = "—"
        target_class_id = class_id or student.get("class_id")
        if target_class_id and avg_score is not None:
            class_students = ClassService.get_students_in_class(target_class_id)
            if class_students:
                student_averages = []
                for s in class_students:
                    sid = s["student_id"]
                    q_avg = db.execute(
                        """
                        SELECT AVG(er.score / e.total_marks * 10.0)
                        FROM exam_results er
                        JOIN exams e ON er.exam_id = e.id
                        WHERE er.student_id = ? AND e.class_id = ?
                        """,
                        (sid, target_class_id),
                    ).fetchone()[0]
                    if q_avg is not None:
                        student_averages.append((sid, q_avg))

                student_averages.sort(key=lambda x: x[1], reverse=True)
                for rank_idx, (sid, _) in enumerate(student_averages, start=1):
                    if sid == student_id:
                        class_rank_str = f"{rank_idx} / {len(class_students)}"
                        break

        # Bài tập về nhà
        sql_ex = """
            SELECT es.*, ex.title as exercise_title, ex.due_date
            FROM exercise_submissions es
            JOIN exercises ex ON es.exercise_id = ex.id
            WHERE es.student_id = ?
            ORDER BY es.submitted_date DESC
        """
        exercise_rows = [dict(r) for r in db.execute(sql_ex, (student_id,)).fetchall()]

        return {
            "student": student,
            "exam_history": exam_rows,
            "exercise_history": exercise_rows,
            "total_exams": len(exam_rows),
            "average_score": avg_score,
            "highest_score": max_score,
            "lowest_score": min_score,
            "academic_rank": academic_rank,
            "class_rank": class_rank_str,
        }

    # ────────────────────────────────────────────────────────────
    # 2. BÁO CÁO ĐIỂM TỪNG LỚP HỌC
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_class_grade_report(
        class_id: int,
        from_date: str = None,
        to_date: str = None,
    ) -> dict:
        """Lấy báo cáo tổng hợp kết quả học tập của toàn bộ một lớp học."""
        db = get_db()
        class_info = ClassService.get_class_by_id(class_id)
        if not class_info:
            return None

        students = ClassService.get_students_in_class(class_id)
        if not students:
            return {
                "class_info": class_info,
                "student_rows": [],
                "class_average": None,
                "pass_rate": 0.0,
                "excellent_rate": 0.0,
                "distribution": {"Xuất sắc": 0, "Giỏi": 0, "Khá": 0, "Trung bình": 0, "Yếu": 0},
            }

        student_rows = []
        class_all_scores = []
        distribution = {"Xuất sắc": 0, "Giỏi": 0, "Khá": 0, "Trung bình": 0, "Yếu": 0}

        for s in students:
            sid = s["student_id"]
            # Thống kê điểm học sinh trong lớp này
            conditions = ["er.student_id = ?", "e.class_id = ?"]
            params = [sid, class_id]
            if from_date:
                conditions.append("e.exam_date >= ?")
                params.append(from_date)
            if to_date:
                conditions.append("e.exam_date <= ?")
                params.append(to_date)

            sql = f"""
                SELECT er.score, e.total_marks
                FROM exam_results er
                JOIN exams e ON er.exam_id = e.id
                WHERE {' AND '.join(conditions)}
            """
            rows = db.execute(sql, params).fetchall()
            scores_10 = []
            for r in rows:
                sc = r[0] or 0.0
                tot = r[1] or 10.0
                sc_10 = (sc / tot * 10.0) if tot > 0 else sc
                scores_10.append(sc_10)
                class_all_scores.append(sc_10)

            avg_s = round(statistics.mean(scores_10), 2) if scores_10 else None
            max_s = round(max(scores_10), 2) if scores_10 else None
            min_s = round(min(scores_10), 2) if scores_10 else None

            rank_str = "Chưa có điểm"
            if avg_s is not None:
                if avg_s >= 9.0:
                    rank_str = "Xuất sắc"
                    distribution["Xuất sắc"] += 1
                elif avg_s >= 8.0:
                    rank_str = "Giỏi"
                    distribution["Giỏi"] += 1
                elif avg_s >= 6.5:
                    rank_str = "Khá"
                    distribution["Khá"] += 1
                elif avg_s >= 5.0:
                    rank_str = "Trung bình"
                    distribution["Trung bình"] += 1
                else:
                    rank_str = "Yếu"
                    distribution["Yếu"] += 1

            # Thống kê chuyên cần của học sinh này
            att_sql = """
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN status IN ('Có mặt', 'Đi muộn') THEN 1 ELSE 0 END) as attended
                FROM attendance
                WHERE student_id = ? AND class_id = ?
            """
            att_row = db.execute(att_sql, (sid, class_id)).fetchone()
            att_total = att_row[0] or 0
            att_present = att_row[1] or 0
            att_rate = round(att_present / att_total * 100.0, 1) if att_total > 0 else None

            student_rows.append({
                "student_id": sid,
                "student_code": s.get("student_code") or "",
                "full_name": s.get("full_name") or "",
                "exam_count": len(scores_10),
                "average_score": avg_s,
                "highest_score": max_s,
                "lowest_score": min_s,
                "attendance_rate": att_rate,
                "academic_rank": rank_str,
            })

        # Sắp xếp học sinh theo điểm trung bình giảm dần
        student_rows.sort(key=lambda x: (x["average_score"] is not None, x["average_score"] or 0.0), reverse=True)

        class_avg = round(statistics.mean(class_all_scores), 2) if class_all_scores else None
        pass_count = sum(1 for sc in class_all_scores if sc >= 5.0)
        pass_rate = round(pass_count / len(class_all_scores) * 100.0, 1) if class_all_scores else 0.0
        good_count = sum(1 for sc in class_all_scores if sc >= 8.0)
        excellent_rate = round(good_count / len(class_all_scores) * 100.0, 1) if class_all_scores else 0.0

        return {
            "class_info": class_info,
            "student_rows": student_rows,
            "class_average": class_avg,
            "pass_rate": pass_rate,
            "excellent_rate": excellent_rate,
            "distribution": distribution,
            "total_students": len(students),
        }

    # ────────────────────────────────────────────────────────────
    # 3. THỐNG KÊ KẾT QUẢ TỪNG BÀI KIỂM TRA
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_exam_statistics(exam_id: int) -> dict:
        """Lấy phân tích toàn diện kết quả của một bài kiểm tra cụ thể."""
        db = get_db()
        exam = ExamService.get_exam_by_id(exam_id)
        if not exam:
            return None

        # Danh sách bài làm
        submissions = ExamService.get_exam_submissions(exam_id)
        scores = [s.get("score") or 0.0 for s in submissions]
        total_m = exam.get("total_marks") or 10.0

        scores_on_10 = [(sc / total_m * 10.0) if total_m > 0 else sc for sc in scores]

        avg_score = round(statistics.mean(scores), 2) if scores else None
        median_score = round(statistics.median(scores), 2) if scores else None
        max_score = max(scores) if scores else None
        min_score = min(scores) if scores else None

        # Phân phối điểm số hệ 10
        dist = {
            "< 5.0": 0,
            "5.0 - 6.4": 0,
            "6.5 - 7.9": 0,
            "8.0 - 8.9": 0,
            "9.0 - 10.0": 0,
        }
        pass_cnt = 0
        dist_cnt = 0
        for sc in scores_on_10:
            if sc >= 5.0:
                pass_cnt += 1
            if sc >= 8.0:
                dist_cnt += 1

            if sc < 5.0:
                dist["< 5.0"] += 1
            elif sc < 6.5:
                dist["5.0 - 6.4"] += 1
            elif sc < 8.0:
                dist["6.5 - 7.9"] += 1
            elif sc < 9.0:
                dist["8.0 - 8.9"] += 1
            else:
                dist["9.0 - 10.0"] += 1

        pass_rate = round(pass_cnt / len(scores) * 100.0, 1) if scores else 0.0
        dist_rate = round(dist_cnt / len(scores) * 100.0, 1) if scores else 0.0

        # Phân tích từng câu hỏi (Item Difficulty & Accuracy)
        exam_questions = ExamService.get_exam_questions(exam_id)
        question_stats = []

        if exam_questions and submissions:
            # Thu thập câu trả lời từng học sinh
            for q in exam_questions:
                qid = q["question_id"]
                ord_num = str(q["order_num"])
                q_text = q.get("question_text") or ""
                correct_count = 0
                total_attempts = 0

                for sub in submissions:
                    ans_json_str = sub.get("answers_json")
                    if ans_json_str:
                        try:
                            ans_pack = json.loads(ans_json_str)
                            # Kiểm tra trong detail
                            detail = ans_pack.get("detail", [])
                            matched_detail = [d for d in detail if str(d.get("order_num")) == ord_num or d.get("question_id") == qid]
                            if matched_detail:
                                total_attempts += 1
                                if matched_detail[0].get("is_correct"):
                                    correct_count += 1
                            else:
                                # Kiểm tra answers
                                raw_ans = ans_pack.get("answers", {}).get(ord_num)
                                if raw_ans is not None:
                                    total_attempts += 1
                                    if str(raw_ans).strip().upper() == str(q.get("correct_answer")).strip().upper():
                                        correct_count += 1
                        except Exception:
                            pass

                acc_rate = round(correct_count / total_attempts * 100.0, 1) if total_attempts > 0 else None
                conclusion = "Chưa có lượt làm"
                if acc_rate is not None:
                    if acc_rate >= 80:
                        conclusion = "Dễ (HS nắm vững)"
                    elif acc_rate >= 50:
                        conclusion = "Trung bình (Vừa sức)"
                    elif acc_rate >= 30:
                        conclusion = "Khó (Nhiều HS phân vân)"
                    else:
                        conclusion = "⚠️ Thường sai (Cần ôn lại)"

                question_stats.append({
                    "order_num": q["order_num"],
                    "question_code": q.get("question_code") or f"CH{qid:04d}",
                    "question_text": q_text[:75] + ("..." if len(q_text) > 75 else ""),
                    "question_type": q.get("question_type"),
                    "skill": q.get("skill") or "Chung",
                    "correct_answer": q.get("correct_answer"),
                    "total_attempts": total_attempts,
                    "correct_count": correct_count,
                    "accuracy_rate": acc_rate,
                    "conclusion": conclusion,
                })

        return {
            "exam": exam,
            "submissions": submissions,
            "submission_count": len(submissions),
            "average_score": avg_score,
            "median_score": median_score,
            "highest_score": max_score,
            "lowest_score": min_score,
            "pass_rate": pass_rate,
            "distinction_rate": dist_rate,
            "distribution": dist,
            "question_stats": question_stats,
        }

    # ────────────────────────────────────────────────────────────
    # 4. BIỂU ĐỒ TIẾN BỘ THEO THỜI GIAN
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_student_progress_trend(student_id: int) -> list[dict]:
        """Lấy chuỗi điểm số theo thời gian để vẽ biểu đồ tiến bộ học tập."""
        db = get_db()
        sql = """
            SELECT e.exam_date, e.title as exam_title, e.exam_type,
                   er.score, e.total_marks, er.graded_at
            FROM exam_results er
            JOIN exams e ON er.exam_id = e.id
            WHERE er.student_id = ?
            ORDER BY e.exam_date ASC, er.id ASC
        """
        rows = db.execute(sql, (student_id,)).fetchall()
        trend = []
        for r in rows:
            sc = r["score"] or 0.0
            tot = r["total_marks"] or 10.0
            sc_10 = round((sc / tot * 10.0) if tot > 0 else sc, 2)
            d_str = r["exam_date"] or r["graded_at"] or ""
            trend.append({
                "date": d_str.split(" ")[0],
                "title": r["exam_title"],
                "exam_type": r["exam_type"] or "Kiểm tra",
                "score_on_10": sc_10,
                "raw_score": sc,
                "total_marks": tot,
            })
        return trend

    # ────────────────────────────────────────────────────────────
    # 5. THỐNG KÊ CHUYÊN CẦN
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_attendance_report(
        class_id: int = None,
        student_id: int = None,
        from_date: str = None,
        to_date: str = None,
    ) -> dict:
        """Thống kê chuyên cần từ bảng attendance."""
        db = get_db()
        conditions = []
        params = []

        if class_id:
            conditions.append("a.class_id = ?")
            params.append(class_id)
        if student_id:
            conditions.append("a.student_id = ?")
            params.append(student_id)
        if from_date:
            conditions.append("a.attendance_date >= ?")
            params.append(from_date)
        if to_date:
            conditions.append("a.attendance_date <= ?")
            params.append(to_date)

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT a.*, s.full_name as student_name, s.student_code, c.class_name
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            LEFT JOIN classes c ON a.class_id = c.id
            {where_clause}
            ORDER BY a.attendance_date DESC, s.full_name ASC
        """
        records = [dict(r) for r in db.execute(sql, params).fetchall()]

        total = len(records)
        present_cnt = sum(1 for r in records if r.get("status") == "Có mặt")
        late_cnt = sum(1 for r in records if r.get("status") == "Đi muộn")
        excused_cnt = sum(1 for r in records if r.get("status") == "Vắng có phép")
        unexcused_cnt = sum(1 for r in records if r.get("status") == "Vắng không phép")

        rate = round((present_cnt + late_cnt) / total * 100.0, 1) if total > 0 else None

        return {
            "records": records,
            "total_sessions": total,
            "present_count": present_cnt,
            "late_count": late_cnt,
            "excused_absent": excused_cnt,
            "unexcused_absent": unexcused_cnt,
            "attendance_rate": rate,
        }

    # ────────────────────────────────────────────────────────────
    # 6. PHÂN TÍCH THEO 5 KỸ NĂNG (VOCAB, GRAMMAR, READING...)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_skill_analysis(student_id: int = None, class_id: int = None) -> dict:
        """Phân tích tỉ lệ làm đúng theo 5 kỹ năng chính:

        - Ngữ pháp (Grammar)
        - Từ vựng (Vocabulary)
        - Đọc hiểu (Reading)
        - Nghe hiểu (Listening)
        - Viết (Writing)
        - Phát âm (Pronunciation)

        LƯU Ý: Chỉ thống kê từ dữ liệu thực tế câu hỏi trong bài kiểm tra.
        Không tự suy diễn nếu chưa có câu hỏi thuộc kỹ năng đó.
        """
        db = get_db()
        conditions = []
        params = []

        if student_id:
            conditions.append("er.student_id = ?")
            params.append(student_id)
        if class_id:
            conditions.append("e.class_id = ?")
            params.append(class_id)

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT er.answers_json
            FROM exam_results er
            JOIN exams e ON er.exam_id = e.id
            {where_clause}
        """
        rows = db.execute(sql, params).fetchall()

        # Thu thập các question_id đã làm
        skill_counters = {
            sk: {"possible_points": 0.0, "awarded_points": 0.0, "question_count": 0}
            for sk in SKILL_KEYS
        }

        # Cache thông tin câu hỏi
        q_cache = {}

        for r in rows:
            ans_str = r[0]
            if not ans_str:
                continue
            try:
                pack = json.loads(ans_str)
                detail = pack.get("detail", [])
                for d in detail:
                    qid = d.get("question_id")
                    if not qid:
                        continue
                    if qid not in q_cache:
                        q_row = db.execute("SELECT skill FROM questions WHERE id = ?", (qid,)).fetchone()
                        q_cache[qid] = q_row[0] if q_row else "Ngữ pháp"

                    raw_skill = q_cache[qid] or "Ngữ pháp"
                    matched_skill = "Ngữ pháp"
                    for sk in SKILL_KEYS:
                        if sk.lower() in raw_skill.lower():
                            matched_skill = sk
                            break

                    pts_pos = float(d.get("marks_possible") or 1.0)
                    pts_awd = float(d.get("marks_awarded") or (pts_pos if d.get("is_correct") else 0.0))

                    skill_counters[matched_skill]["possible_points"] += pts_pos
                    skill_counters[matched_skill]["awarded_points"] += pts_awd
                    skill_counters[matched_skill]["question_count"] += 1
            except Exception:
                pass

        results = {}
        for sk in SKILL_KEYS:
            sc = skill_counters[sk]
            q_cnt = sc["question_count"]
            if q_cnt == 0:
                results[sk] = {
                    "question_count": 0,
                    "accuracy_rate": None,
                    "status_text": "Chưa đủ dữ liệu thống kê",
                }
            else:
                pos = sc["possible_points"]
                awd = sc["awarded_points"]
                rate = round(awd / pos * 100.0, 1) if pos > 0 else 0.0
                results[sk] = {
                    "question_count": q_cnt,
                    "accuracy_rate": rate,
                    "awarded_points": round(awd, 2),
                    "possible_points": round(pos, 2),
                    "status_text": f"Đạt {rate}% ({q_cnt} câu đã làm)",
                }

        return results

    # ────────────────────────────────────────────────────────────
    # 7. PHÁT HIỆN CÁC NHÓM KIẾN THỨC HỌC SINH THƯỜNG LÀM SAI
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_weakness_and_error_patterns(student_id: int = None, class_id: int = None) -> list[dict]:
        """Phát hiện các chủ đề / chuyên đề kiến thức có tỉ lệ làm sai cao nhất."""
        db = get_db()
        conditions = []
        params = []

        if student_id:
            conditions.append("er.student_id = ?")
            params.append(student_id)
        if class_id:
            conditions.append("e.class_id = ?")
            params.append(class_id)

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT er.answers_json
            FROM exam_results er
            JOIN exams e ON er.exam_id = e.id
            {where_clause}
        """
        rows = db.execute(sql, params).fetchall()

        topic_stats = {}
        q_cache = {}

        for r in rows:
            ans_str = r[0]
            if not ans_str:
                continue
            try:
                pack = json.loads(ans_str)
                detail = pack.get("detail", [])
                for d in detail:
                    qid = d.get("question_id")
                    if not qid:
                        continue
                    if qid not in q_cache:
                        q_row = db.execute("SELECT topic, skill FROM questions WHERE id = ?", (qid,)).fetchone()
                        q_cache[qid] = {
                            "topic": q_row[0] if (q_row and q_row[0]) else "Kiến thức chung",
                            "skill": q_row[1] if (q_row and q_row[1]) else "Ngữ pháp",
                        }

                    topic = q_cache[qid]["topic"]
                    skill = q_cache[qid]["skill"]

                    if topic not in topic_stats:
                        topic_stats[topic] = {
                            "topic": topic,
                            "skill": skill,
                            "total_attempts": 0,
                            "wrong_count": 0,
                        }

                    topic_stats[topic]["total_attempts"] += 1
                    if not d.get("is_correct"):
                        topic_stats[topic]["wrong_count"] += 1
            except Exception:
                pass

        weak_list = []
        for topic, stat in topic_stats.items():
            tot = stat["total_attempts"]
            wrg = stat["wrong_count"]
            if tot >= 2:  # Cần ít nhất 2 câu thuộc chủ đề để kết luận
                wrg_rate = round(wrg / tot * 100.0, 1)
                weak_list.append({
                    "topic": topic,
                    "skill": stat["skill"],
                    "total_attempts": tot,
                    "wrong_count": wrg,
                    "error_rate": wrg_rate,
                    "severity": "Cao (Thường xuyên sai)" if wrg_rate >= 50 else "Trung bình (Thỉnh thoảng sai)",
                })

        # Sắp xếp tỉ lệ sai giảm dần
        weak_list.sort(key=lambda x: (x["error_rate"], x["wrong_count"]), reverse=True)
        return weak_list

    # ────────────────────────────────────────────────────────────
    # 8. HỒ SƠ HỌC TẬP TỔNG HỢP (HỌC BẠ ĐIỆN TỬ HỌC SINH)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_comprehensive_student_profile(student_id: int) -> dict:
        """Tổng hợp toàn bộ học bạ điện tử của học sinh:

        - Phân biệt rõ điểm thực tế và nhận xét giáo viên
        - Chuyên cần
        - Kỹ năng & Lỗ hổng kiến thức
        """
        grade_rep = ReportService.get_student_grade_report(student_id)
        if not grade_rep:
            return None

        att_rep = ReportService.get_attendance_report(student_id=student_id)
        skills = ReportService.get_skill_analysis(student_id=student_id)
        weaknesses = ReportService.get_weakness_and_error_patterns(student_id=student_id)
        trend = ReportService.get_student_progress_trend(student_id)

        # Thu thập toàn bộ nhận xét của giáo viên
        feedbacks = []
        for exam in grade_rep.get("exam_history", []):
            fb = (exam.get("teacher_feedback") or exam.get("notes") or "").strip()
            if fb:
                feedbacks.append({
                    "source": f"Bài thi: {exam.get('exam_title')}",
                    "date": exam.get("exam_date") or exam.get("graded_at"),
                    "feedback": fb,
                })

        for ex in grade_rep.get("exercise_history", []):
            fb = (ex.get("teacher_feedback") or "").strip()
            if fb:
                feedbacks.append({
                    "source": f"Bài tập: {ex.get('exercise_title')}",
                    "date": ex.get("submitted_date"),
                    "feedback": fb,
                })

        return {
            "student": grade_rep["student"],
            "grade_summary": {
                "average_score": grade_rep["average_score"],
                "highest_score": grade_rep["highest_score"],
                "lowest_score": grade_rep["lowest_score"],
                "academic_rank": grade_rep["academic_rank"],
                "class_rank": grade_rep["class_rank"],
                "total_exams": grade_rep["total_exams"],
            },
            "exam_history": grade_rep["exam_history"],
            "attendance": att_rep,
            "skills": skills,
            "weaknesses": weaknesses,
            "trend": trend,
            "teacher_feedbacks": feedbacks,
        }

    # ────────────────────────────────────────────────────────────
    # 9. XUẤT BÁO CÁO RA EXCEL (.XLSX)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_class_report_to_excel(class_id: int, filepath: str = None) -> str:
        """Xuất Bảng tổng hợp điểm và xếp loại cả lớp ra Excel."""
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        data = ReportService.get_class_grade_report(class_id)
        if not data:
            raise ValueError("Không tìm thấy dữ liệu lớp học!")

        cls = data["class_info"]
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Bang_Diem_Lop"

        # Tiêu đề trường/trung tâm
        ws.merge_cells("A1:I1")
        ws["A1"] = "TRUNG TÂM TIẾNG ANH - ENGLISH TEACHING CENTER"
        ws["A1"].font = Font(name="Segoe UI", size=11, bold=True, color="1A237E")

        ws.merge_cells("A2:I2")
        ws["A2"] = f"BẢNG TỔNG HỢP ĐIỂM VÀ XẾP LOẠI HỌC TẬP - LỚP: {cls.get('class_name', '')}"
        ws["A2"].font = Font(name="Segoe UI", size=14, bold=True, color="1A237E")
        ws["A2"].alignment = Alignment(horizontal="center")

        ws.merge_cells("A3:I3")
        avg_str = f"{data['class_average']}đ" if data['class_average'] is not None else "—"
        ws["A3"] = f"Khối: {cls.get('grade_level', '')}  |  Sĩ số: {data['total_students']} học sinh  |  Điểm TB lớp: {avg_str}  |  Tỉ lệ đạt: {data['pass_rate']}%"
        ws["A3"].font = Font(name="Segoe UI", size=10, italic=True)
        ws["A3"].alignment = Alignment(horizontal="center")

        headers = [
            "STT", "Mã học sinh", "Họ và tên", "Số bài thi",
            "Điểm trung bình", "Điểm cao nhất", "Điểm thấp nhất", "Chuyên cần", "Xếp loại học lực"
        ]
        ws.append([])
        ws.append(headers)

        header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=5, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")

        thin_border = Border(
            left=Side(style='thin', color='CCCCCC'),
            right=Side(style='thin', color='CCCCCC'),
            top=Side(style='thin', color='CCCCCC'),
            bottom=Side(style='thin', color='CCCCCC')
        )

        for idx, row in enumerate(data["student_rows"], start=1):
            avg_val = f"{row['average_score']:.2f}" if row['average_score'] is not None else "—"
            max_val = f"{row['highest_score']:.2f}" if row['highest_score'] is not None else "—"
            min_val = f"{row['lowest_score']:.2f}" if row['lowest_score'] is not None else "—"
            att_val = f"{row['attendance_rate']}%" if row['attendance_rate'] is not None else "—"

            row_data = [
                idx,
                row["student_code"],
                row["full_name"],
                row["exam_count"],
                avg_val,
                max_val,
                min_val,
                att_val,
                row["academic_rank"],
            ]
            ws.append(row_data)

            # Style row
            r_num = 5 + idx
            for c_idx in range(1, 10):
                c = ws.cell(row=r_num, column=c_idx)
                c.border = thin_border
                c.font = Font(name="Segoe UI", size=10)
                if c_idx in [1, 2, 4, 5, 6, 7, 8, 9]:
                    c.alignment = Alignment(horizontal="center")

        from openpyxl.utils import get_column_letter

        # Auto fit column widths
        for col_idx in range(1, len(headers) + 1):
            col_letter = get_column_letter(col_idx)
            max_len = max(len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(5, ws.max_row + 1))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        if not filepath:
            out_dir = EXPORTS_DIR
            os.makedirs(out_dir, exist_ok=True)
            filepath = os.path.join(out_dir, f"Bang_Diem_Lop_{cls.get('class_code', 'LH')}.xlsx")

        wb.save(filepath)
        return filepath

    # ────────────────────────────────────────────────────────────
    # 10. XUẤT HỌC BẠ ĐIỆN TỬ HỌC SINH SANG PDF
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def export_student_profile_to_pdf(student_id: int, filepath: str = None) -> str:
        """Xuất Hồ sơ học tập tổng hợp (Học bạ điện tử) của học sinh ra file PDF."""
        from PySide6.QtGui import QTextDocument
        from PySide6.QtPrintSupport import QPrinter

        profile = ReportService.get_comprehensive_student_profile(student_id)
        if not profile:
            raise ValueError("Không tìm thấy dữ liệu học sinh!")

        stu = profile["student"]
        g_sum = profile["grade_summary"]
        att = profile["attendance"]

        html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; color: #111; line-height: 1.4; }}
                table.header-tb {{ width: 100%; border-bottom: 2px solid #1a237e; margin-bottom: 12px; }}
                .center {{ text-align: center; }}
                .right {{ text-align: right; }}
                .title {{ font-size: 14pt; color: #1a237e; font-weight: bold; }}
                .box-summary {{ background-color: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; margin-bottom: 14px; }}
                table.data-tb {{ width: 100%; border-collapse: collapse; margin-top: 8px; margin-bottom: 14px; }}
                table.data-tb th, table.data-tb td {{ border: 1px solid #cbd5e1; padding: 6px 8px; font-size: 10pt; }}
                table.data-tb th {{ background-color: #e8eaf6; text-align: center; font-weight: bold; color: #1a237e; }}
                .badge {{ font-weight: bold; padding: 2px 6px; border-radius: 4px; }}
                .section-title {{ color: #1a237e; font-size: 11.5pt; font-weight: bold; margin-top: 14px; margin-bottom: 4px; border-bottom: 1px solid #e2e8f0; padding-bottom: 2px; }}
            </style>
        </head>
        <body>
            <table class="header-tb">
                <tr>
                    <td style="width: 50%;">
                        <b>TRUNG TÂM TIẾNG ANH</b><br>
                        <b>ENGLISH TEACHING CENTER</b>
                    </td>
                    <td class="right" style="width: 50%;">
                        <span class="title">HỒ SƠ HỌC TẬP TỔNG HỢP</span><br>
                        <i>(Học bạ điện tử cá nhân)</i>
                    </td>
                </tr>
            </table>

            <div class="box-summary">
                <table style="width: 100%; border: none;">
                    <tr>
                        <td style="width: 50%;"><b>Họ và tên:</b> {stu.get('full_name')}</td>
                        <td style="width: 50%;"><b>Mã học sinh:</b> {stu.get('student_code')}</td>
                    </tr>
                    <tr>
                        <td><b>Ngày sinh:</b> {stu.get('date_of_birth') or '—'} ({stu.get('gender') or '—'})</td>
                        <td><b>Khối lớp:</b> Lớp {stu.get('grade_level') or '—'}  |  <b>Trường:</b> {stu.get('school') or '—'}</td>
                    </tr>
                    <tr>
                        <td><b>Điểm trung bình thực tế:</b> <b style="color: #1a237e; font-size: 12pt;">{f"{g_sum['average_score']:.2f}đ" if g_sum['average_score'] is not None else '—'}</b></td>
                        <td><b>Xếp loại học lực:</b> <b style="color: #2e7d32;">{g_sum['academic_rank']}</b> (Thứ hạng: {g_sum['class_rank']})</td>
                    </tr>
                    <tr>
                        <td><b>Chuyên cần:</b> {f"{att['attendance_rate']}%" if att['attendance_rate'] is not None else 'Chưa có điểm danh'}</td>
                        <td><b>Tổng số bài kiểm tra đã làm:</b> {g_sum['total_exams']} bài</td>
                    </tr>
                </table>
            </div>

            <div class="section-title">1. BẢNG ĐIỂM CÁC BÀI KIỂM TRA THỰC TẾ</div>
            <table class="data-tb">
                <tr>
                    <th style="width: 8%;">STT</th>
                    <th style="width: 16%;">Ngày thi</th>
                    <th>Tên bài kiểm tra</th>
                    <th style="width: 14%;">Loại đề</th>
                    <th style="width: 12%;">Điểm số</th>
                    <th style="width: 14%;">Quy đổi hệ 10</th>
                </tr>
        """

        for idx, ex in enumerate(profile.get("exam_history", []), start=1):
            raw_s = ex.get("score") or 0.0
            tot_s = ex.get("max_possible") or 10.0
            s10 = ex.get("score_on_10", 0.0)
            html += f"""
                <tr>
                    <td class="center">{idx}</td>
                    <td class="center">{ex.get('exam_date') or '—'}</td>
                    <td>{ex.get('exam_title')}</td>
                    <td class="center">{ex.get('exam_type')}</td>
                    <td class="center">{raw_s:g} / {tot_s:g}</td>
                    <td class="center"><b>{s10:.2f}đ</b></td>
                </tr>
            """

        html += """
            </table>

            <div class="section-title">2. PHÂN TÍCH ĐÁNH GIÁ 5 KỸ NĂNG CHÍNH</div>
            <table class="data-tb">
                <tr>
                    <th style="width: 25%;">Kỹ năng</th>
                    <th style="width: 20%;">Số câu đã làm</th>
                    <th style="width: 25%;">Điểm tích lũy</th>
                    <th>Đánh giá mức độ nắm vững</th>
                </tr>
        """
        for sk, info in profile.get("skills", {}).items():
            acc_str = f"<b>{info['accuracy_rate']}%</b>" if info['accuracy_rate'] is not None else "—"
            html += f"""
                <tr>
                    <td><b>{sk}</b></td>
                    <td class="center">{info['question_count']} câu</td>
                    <td class="center">{info.get('awarded_points', 0):g} / {info.get('possible_points', 0):g}đ</td>
                    <td class="center">{info['status_text']}</td>
                </tr>
            """

        html += """
            </table>

            <div class="section-title">3. NHẬN XÉT CỦA GIÁO VIÊN & ĐỊNH HƯỚNG ÔN TẬP</div>
        """
        fbs = profile.get("teacher_feedbacks", [])
        if fbs:
            html += "<ul>"
            for fb in fbs:
                html += f"<li><b>[{fb.get('date')}] ({fb.get('source')}):</b> {fb.get('feedback')}</li>"
            html += "</ul>"
        else:
            html += "<p><i>(Chưa có ghi chú nhận xét đặc biệt của giáo viên)</i></p>"

        # Lỗ hổng kiến thức nếu có
        weaknesses = profile.get("weaknesses", [])
        if weaknesses:
            html += """
            <div style="margin-top: 10px; background: #fffbeb; border: 1px solid #fef3c7; padding: 8px; border-radius: 4px;">
                <b style="color: #b45309;">⚠️ CÁC CHỦ ĐỀ CẦN TẬP TRUNG ÔN LUYỆN THÊM:</b>
                <ul>
            """
            for w in weaknesses[:4]:
                html += f"<li><b>{w['topic']}</b> ({w['skill']}): Tỉ lệ làm sai {w['error_rate']}% ({w['wrong_count']}/{w['total_attempts']} câu sai)</li>"
            html += "</ul></div>"

        html += """
            <br><br>
            <table style="width: 100%; border: none; margin-top: 20px;">
                <tr>
                    <td class="center" style="width: 50%;">
                        <b>PHỤ HUYNH HỌC SINH</b><br>
                        <i>(Ký và ghi rõ họ tên)</i>
                    </td>
                    <td class="center" style="width: 50%;">
                        <b>GIÁO VIÊN PHỤ TRÁCH</b><br>
                        <i>(Ký và ghi rõ họ tên)</i>
                    </td>
                </tr>
            </table>
        </body></html>
        """

        if not filepath:
            out_dir = EXPORTS_DIR
            os.makedirs(out_dir, exist_ok=True)
            filepath = os.path.join(out_dir, f"Hoc_Ba_{stu.get('student_code', 'HS')}_{stu.get('full_name', '')}.pdf")

        doc = QTextDocument()
        doc.setHtml(html)
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(filepath)
        doc.print_(printer)

        return filepath
