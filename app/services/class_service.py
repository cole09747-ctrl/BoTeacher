"""Dịch vụ quản lý lớp học (Class Service).

Xử lý toàn bộ logic nghiệp vụ cho lớp học, phân lớp học sinh,
chuyển lớp, điểm danh từng buổi và thống kê chuyên cần trong SQLite.
"""

import re
from datetime import datetime
from app.database.connection import get_db


class ClassService:
    """Service xử lý dữ liệu lớp học, học viên trong lớp và điểm danh."""

    @staticmethod
    def generate_class_code(grade_level: int = None, prefix: str = "LH") -> str:
        """Tự động sinh mã lớp học dạng LH0601, LH1001 hoặc LH0001."""
        db = get_db()
        grade_prefix = f"{prefix}{grade_level:02d}" if grade_level else prefix
        cursor = db.execute(
            "SELECT class_code FROM classes WHERE class_code LIKE ?",
            (f"{grade_prefix}%",),
        )
        rows = cursor.fetchall()

        max_num = 0
        pattern = re.compile(rf"^{grade_prefix}(\d+)$")
        for row in rows:
            code = row["class_code"] or ""
            match = pattern.match(code)
            if match:
                try:
                    num = int(match.group(1))
                    if num > max_num:
                        max_num = num
                except ValueError:
                    pass

        if max_num == 0:
            cursor_id = db.execute("SELECT MAX(id) FROM classes")
            row_id = cursor_id.fetchone()
            if row_id and row_id[0]:
                max_num = row_id[0]

        next_num = max_num + 1
        return f"{grade_prefix}{next_num:02d}"

    @staticmethod
    def validate_class(data: dict, class_id: int = None) -> list[str]:
        """Kiểm tra tính hợp lệ của thông tin lớp học."""
        errors = []

        class_name = (data.get("class_name") or "").strip()
        if not class_name:
            errors.append("Tên lớp học không được để trống.")

        grade_level = data.get("grade_level")
        if grade_level is not None and grade_level != "":
            try:
                g = int(grade_level)
                if g < 6 or g > 12:
                    errors.append("Khối lớp phải từ lớp 6 đến lớp 12.")
            except (ValueError, TypeError):
                errors.append("Khối lớp không hợp lệ.")

        class_code = (data.get("class_code") or "").strip()
        if class_code:
            db = get_db()
            if class_id:
                cursor = db.execute(
                    "SELECT id FROM classes WHERE class_code = ? AND id != ?",
                    (class_code, class_id),
                )
            else:
                cursor = db.execute(
                    "SELECT id FROM classes WHERE class_code = ?",
                    (class_code,),
                )
            if cursor.fetchone():
                errors.append(f"Mã lớp học '{class_code}' đã tồn tại trong hệ thống.")

        max_students = data.get("max_students")
        if max_students is not None and max_students != "":
            try:
                m = int(max_students)
                if m <= 0:
                    errors.append("Sĩ số tối đa phải lớn hơn 0.")
            except (ValueError, TypeError):
                errors.append("Sĩ số tối đa phải là số nguyên.")

        return errors

    @staticmethod
    def add_class(data: dict) -> int:
        """Thêm lớp học mới vào cơ sở dữ liệu."""
        errors = ClassService.validate_class(data)
        if errors:
            raise ValueError("\n".join(errors))

        grade_level = data.get("grade_level")
        grade_val = int(grade_level) if grade_level not in [None, ""] else None

        class_code = (data.get("class_code") or "").strip()
        if not class_code:
            class_code = ClassService.generate_class_code(grade_val)

        max_stu = data.get("max_students")
        max_students = int(max_stu) if max_stu not in [None, ""] else 30

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO classes (
                class_code, class_name, grade_level, schedule,
                start_date, end_date, max_students, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                class_code,
                data.get("class_name", "").strip(),
                grade_val,
                (data.get("schedule") or "").strip(),
                data.get("start_date") or datetime.now().strftime("%Y-%m-%d"),
                data.get("end_date") or None,
                max_students,
                data.get("status") or "Đang học",
                (data.get("notes") or "").strip(),
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_class(class_id: int, data: dict) -> bool:
        """Cập nhật thông tin lớp học."""
        errors = ClassService.validate_class(data, class_id=class_id)
        if errors:
            raise ValueError("\n".join(errors))

        grade_level = data.get("grade_level")
        grade_val = int(grade_level) if grade_level not in [None, ""] else None

        max_stu = data.get("max_students")
        max_students = int(max_stu) if max_stu not in [None, ""] else 30

        db = get_db()
        db.execute(
            """
            UPDATE classes SET
                class_code = ?,
                class_name = ?,
                grade_level = ?,
                schedule = ?,
                start_date = ?,
                end_date = ?,
                max_students = ?,
                status = ?,
                notes = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                data.get("class_code", "").strip(),
                data.get("class_name", "").strip(),
                grade_val,
                (data.get("schedule") or "").strip(),
                data.get("start_date") or None,
                data.get("end_date") or None,
                max_students,
                data.get("status") or "Đang học",
                (data.get("notes") or "").strip(),
                class_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_class(class_id: int) -> bool:
        """Xóa một lớp học.

        LƯU Ý QUAN TRỌNG: Chỉ xóa liên kết trong lớp và điểm danh của lớp đó,
        KHÔNG ĐƯỢC XÓA HỒ SƠ HỌC SINH trong bảng students.
        """
        db = get_db()
        # Xóa điểm danh của lớp
        db.execute("DELETE FROM attendance WHERE class_id = ?", (class_id,))
        # Xóa liên kết phân lớp
        db.execute("DELETE FROM class_students WHERE class_id = ?", (class_id,))
        # Xóa lớp
        db.execute("DELETE FROM classes WHERE id = ?", (class_id,))
        db.commit()
        return True

    @staticmethod
    def get_class_by_id(class_id: int) -> dict:
        """Lấy thông tin một lớp học theo ID kèm sĩ số hiện tại."""
        db = get_db()
        cursor = db.execute("SELECT * FROM classes WHERE id = ?", (class_id,))
        row = cursor.fetchone()
        if not row:
            return None

        class_dict = dict(row)
        # Tính số lượng học sinh đang học trong lớp
        cur_count = db.execute(
            "SELECT COUNT(*) FROM class_students WHERE class_id = ? AND status = 'Đang học'",
            (class_id,),
        ).fetchone()[0]
        class_dict["current_students"] = cur_count
        return class_dict

    @staticmethod
    def get_all_classes(
        search_query: str = "",
        grade_filter: int = None,
        status_filter: str = None,
    ) -> list[dict]:
        """Lấy danh sách các lớp học kèm sĩ số thực tế và bộ lọc."""
        db = get_db()
        conditions = []
        params = []

        if search_query:
            query = f"%{search_query.strip()}%"
            conditions.append("(class_code LIKE ? OR class_name LIKE ? OR schedule LIKE ?)")
            params.extend([query, query, query])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("status = ?")
            params.append(status_filter)

        sql = """
            SELECT c.*,
                   (SELECT COUNT(*) FROM class_students cs
                    WHERE cs.class_id = c.id AND cs.status = 'Đang học') as current_students
            FROM classes c
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY c.id DESC"

        cursor = db.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    # ────────────────────────────────────────────────────────────
    # QUẢN LÝ HỌC SINH TRONG LỚP (ENROLLMENT & TRANSFER)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_students_in_class(class_id: int, include_all_status: bool = False) -> list[dict]:
        """Lấy danh sách học sinh thuộc một lớp học kèm thông tin chi tiết."""
        db = get_db()
        sql = """
            SELECT cs.id as enrollment_id, cs.class_id, cs.student_id,
                   cs.enrolled_date, cs.status as enrollment_status,
                   cs.transfer_date, cs.transferred_to_class_id, cs.notes as enrollment_notes,
                   s.student_code, s.full_name, s.date_of_birth, s.gender,
                   s.school, s.grade_level as student_grade, s.phone, s.parent_name,
                   tc.class_name as transferred_to_class_name
            FROM class_students cs
            JOIN students s ON cs.student_id = s.id
            LEFT JOIN classes tc ON cs.transferred_to_class_id = tc.id
            WHERE cs.class_id = ?
        """
        if not include_all_status:
            sql += " AND cs.status = 'Đang học'"
        sql += " ORDER BY s.full_name ASC"

        cursor = db.execute(sql, (class_id,))
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_available_students_for_class(class_id: int) -> list[dict]:
        """Lấy danh sách học sinh trung tâm CHƯA CÓ TRONG LỚP HỌC (đang học)."""
        db = get_db()
        sql = """
            SELECT s.* FROM students s
            WHERE s.id NOT IN (
                SELECT student_id FROM class_students
                WHERE class_id = ? AND status = 'Đang học'
            )
            AND (s.status = 'Đang học' OR s.status IS NULL)
            ORDER BY s.full_name ASC
        """
        cursor = db.execute(sql, (class_id,))
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def add_student_to_class(class_id: int, student_id: int, enrolled_date: str = None) -> bool:
        """Thêm một học sinh vào lớp học.

        Kiểm tra không cho phép thêm trùng học sinh đang học trong cùng lớp.
        """
        db = get_db()
        # 1. Kiểm tra học sinh đã có trong lớp với trạng thái Đang học chưa
        check = db.execute(
            "SELECT id FROM class_students WHERE class_id = ? AND student_id = ? AND status = 'Đang học'",
            (class_id, student_id),
        ).fetchone()
        if check:
            raise ValueError("Học sinh này hiện đang học trong lớp rồi, không thể thêm trùng!")

        # 2. Kiểm tra sĩ số lớp
        cls = ClassService.get_class_by_id(class_id)
        if cls and cls["current_students"] >= cls["max_students"]:
            raise ValueError(f"Lớp đã đạt sĩ số tối đa ({cls['max_students']} học sinh)!")

        date_str = enrolled_date or datetime.now().strftime("%Y-%m-%d")

        # Kiểm tra xem có bản ghi cũ nào không
        existing = db.execute(
            "SELECT id FROM class_students WHERE class_id = ? AND student_id = ?",
            (class_id, student_id),
        ).fetchone()

        if existing:
            # Cập nhật lại bản ghi cũ thành Đang học
            db.execute(
                """
                UPDATE class_students SET
                    status = 'Đang học',
                    enrolled_date = ?,
                    transfer_date = NULL,
                    transferred_to_class_id = NULL,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (date_str, existing["id"]),
            )
        else:
            db.execute(
                """
                INSERT INTO class_students (class_id, student_id, enrolled_date, status)
                VALUES (?, ?, ?, 'Đang học')
                """,
                (class_id, student_id, date_str),
            )

        db.commit()
        return True

    @staticmethod
    def add_multiple_students_to_class(class_id: int, student_ids: list[int], enrolled_date: str = None) -> tuple[int, list[str]]:
        """Thêm nhiều học sinh vào một lớp cùng một lúc."""
        success_count = 0
        errors = []
        for sid in student_ids:
            try:
                ClassService.add_student_to_class(class_id, sid, enrolled_date)
                success_count += 1
            except Exception as e:
                # Lấy tên học sinh để báo lỗi rõ ràng
                st = db = get_db()
                row = db.execute("SELECT full_name FROM students WHERE id = ?", (sid,)).fetchone()
                name = row["full_name"] if row else f"ID {sid}"
                errors.append(f"{name}: {str(e)}")
        return success_count, errors

    @staticmethod
    def transfer_student(
        from_class_id: int,
        to_class_id: int,
        student_id: int,
        transfer_date: str = None,
        notes: str = "",
    ) -> bool:
        """Chuyển học sinh từ lớp này sang lớp khác.

        BẢO TOÀN LỊCH SỬ:
        - Bản ghi ở lớp cũ được đổi trạng thái thành 'Đã chuyển lớp', ghi nhận ngày chuyển và ID lớp chuyển tới.
        - Bản ghi mới ở lớp đích được tạo với trạng thái 'Đang học'.
        - Hồ sơ học sinh và kết quả điểm danh cũ không bị xóa.
        """
        if from_class_id == to_class_id:
            raise ValueError("Lớp chuyển đến phải khác lớp hiện tại!")

        db = get_db()
        t_date = transfer_date or datetime.now().strftime("%Y-%m-%d")

        # 1. Kiểm tra học sinh có trong lớp đích chưa
        target_check = db.execute(
            "SELECT id FROM class_students WHERE class_id = ? AND student_id = ? AND status = 'Đang học'",
            (to_class_id, student_id),
        ).fetchone()
        if target_check:
            raise ValueError("Học sinh này đã có trong lớp chuyển đến rồi!")

        # 2. Cập nhật bản ghi ở lớp cũ
        old_record = db.execute(
            "SELECT id FROM class_students WHERE class_id = ? AND student_id = ? AND status = 'Đang học'",
            (from_class_id, student_id),
        ).fetchone()
        if not old_record:
            raise ValueError("Không tìm thấy học sinh đang học trong lớp nguồn!")

        db.execute(
            """
            UPDATE class_students SET
                status = 'Đã chuyển lớp',
                transfer_date = ?,
                transferred_to_class_id = ?,
                notes = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (t_date, to_class_id, notes, old_record["id"]),
        )

        # 3. Thêm vào lớp mới
        ClassService.add_student_to_class(to_class_id, student_id, enrolled_date=t_date)

        db.commit()
        return True

    @staticmethod
    def remove_student_from_class(class_id: int, student_id: int, status: str = "Đã nghỉ học") -> bool:
        """Cho học sinh ra khỏi lớp (đổi trạng thái, KHÔNG XÓA hồ sơ học sinh)."""
        db = get_db()
        db.execute(
            """
            UPDATE class_students SET
                status = ?,
                transfer_date = datetime('now', 'localtime'),
                updated_at = datetime('now', 'localtime')
            WHERE class_id = ? AND student_id = ? AND status = 'Đang học'
            """,
            (status, class_id, student_id),
        )
        db.commit()
        return True

    # ────────────────────────────────────────────────────────────
    # ĐIỂM DANH & THỐNG KÊ CHUYÊN CẦN (ATTENDANCE)
    # ────────────────────────────────────────────────────────────

    @staticmethod
    def get_attendance_for_date(class_id: int, date_str: str) -> list[dict]:
        """Lấy danh sách điểm danh của lớp trong ngày cụ thể.

        Nếu học sinh chưa được điểm danh trong ngày đó, trạng thái mặc định là 'Có mặt'.
        """
        db = get_db()
        # Lấy tất cả học sinh đang học trong lớp
        students = ClassService.get_students_in_class(class_id, include_all_status=False)

        # Lấy điểm danh ngày date_str
        cursor = db.execute(
            "SELECT * FROM attendance WHERE class_id = ? AND attendance_date = ?",
            (class_id, date_str),
        )
        att_map = {row["student_id"]: dict(row) for row in cursor.fetchall()}

        result = []
        for s in students:
            sid = s["student_id"]
            if sid in att_map:
                att = att_map[sid]
                result.append({
                    "student_id": sid,
                    "student_code": s["student_code"],
                    "full_name": s["full_name"],
                    "attendance_id": att["id"],
                    "status": att["status"],
                    "notes": att["notes"] or "",
                    "is_recorded": True,
                })
            else:
                result.append({
                    "student_id": sid,
                    "student_code": s["student_code"],
                    "full_name": s["full_name"],
                    "attendance_id": None,
                    "status": "Có mặt",  # Mặc định
                    "notes": "",
                    "is_recorded": False,
                })
        return result

    @staticmethod
    def save_attendance(class_id: int, date_str: str, attendance_list: list[dict]) -> bool:
        """Lưu hoặc cập nhật điểm danh cả lớp trong một ngày."""
        db = get_db()
        for item in attendance_list:
            sid = item["student_id"]
            status = item.get("status", "Có mặt")
            notes = item.get("notes", "")

            # Sử dụng INSERT OR REPLACE vào attendance
            db.execute(
                """
                INSERT INTO attendance (class_id, student_id, attendance_date, status, notes, updated_at)
                VALUES (?, ?, ?, ?, ?, datetime('now', 'localtime'))
                ON CONFLICT(class_id, student_id, attendance_date) DO UPDATE SET
                    status = excluded.status,
                    notes = excluded.notes,
                    updated_at = datetime('now', 'localtime')
                """,
                (class_id, sid, date_str, status, notes),
            )
        db.commit()
        return True

    @staticmethod
    def get_class_attendance_summary(class_id: int) -> dict:
        """Thống kê chuyên cần của lớp học:

        - Tổng số buổi học đã điểm danh.
        - Thống kê chi tiết theo từng học sinh: Có mặt, Vắng có phép, Vắng không phép, Đi muộn, Tỷ lệ chuyên cần (%).
        """
        db = get_db()
        # Đếm số buổi học
        cursor_dates = db.execute(
            "SELECT DISTINCT attendance_date FROM attendance WHERE class_id = ? ORDER BY attendance_date DESC",
            (class_id,),
        )
        dates = [r[0] for r in cursor_dates.fetchall()]
        total_sessions = len(dates)

        # Lấy danh sách học sinh lớp
        students = ClassService.get_students_in_class(class_id, include_all_status=True)

        student_summaries = []
        for s in students:
            sid = s["student_id"]
            cursor_att = db.execute(
                """
                SELECT status, COUNT(*) as cnt
                FROM attendance
                WHERE class_id = ? AND student_id = ?
                GROUP BY status
                """,
                (class_id, sid),
            )
            counts = {r["status"]: r["cnt"] for r in cursor_att.fetchall()}

            present = counts.get("Có mặt", 0)
            absent_p = counts.get("Vắng có phép", 0)
            absent_np = counts.get("Vắng không phép", 0)
            late = counts.get("Đi muộn", 0)
            attended_sessions = present + absent_p + absent_np + late

            # Tỷ lệ chuyên cần = (Có mặt + Đi muộn * 0.8) / Tổng số buổi đã điểm danh của học sinh
            if attended_sessions > 0:
                rate = round(((present + (late * 0.8)) / attended_sessions) * 100, 1)
            else:
                rate = 100.0

            student_summaries.append({
                "student_id": sid,
                "student_code": s["student_code"],
                "full_name": s["full_name"],
                "phone": s["phone"],
                "total_sessions": attended_sessions,
                "present": present,
                "absent_with_permission": absent_p,
                "absent_without_permission": absent_np,
                "late": late,
                "attendance_rate": rate,
            })

        return {
            "total_sessions": total_sessions,
            "session_dates": dates,
            "student_summaries": student_summaries,
        }
