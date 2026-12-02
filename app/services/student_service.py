"""Dịch vụ quản lý học sinh (Student Service).

Xử lý toàn bộ logic nghiệp vụ, xác thực dữ liệu, truy vấn SQLite,
tự động sinh mã học sinh, xuất và nhập Excel/CSV.
"""

import os
import re
import csv
from datetime import datetime
from app.database.connection import get_db


class StudentService:
    """Service xử lý dữ liệu học sinh."""

    @staticmethod
    def generate_student_code(prefix: str = "HS") -> str:
        """Tự động sinh mã học sinh dạng HS0001, HS0002..."""
        db = get_db()
        cursor = db.execute("SELECT student_code FROM students WHERE student_code LIKE ?", (f"{prefix}%",))
        rows = cursor.fetchall()

        max_num = 0
        pattern = re.compile(rf"^{prefix}(\d+)$")
        for row in rows:
            code = row["student_code"] or ""
            match = pattern.match(code)
            if match:
                try:
                    num = int(match.group(1))
                    if num > max_num:
                        max_num = num
                except ValueError:
                    pass

        # Nếu chưa có mã dạng HS..., thử lấy max id
        if max_num == 0:
            cursor_id = db.execute("SELECT MAX(id) FROM students")
            row_id = cursor_id.fetchone()
            if row_id and row_id[0]:
                max_num = row_id[0]

        next_num = max_num + 1
        return f"{prefix}{next_num:04d}"

    @staticmethod
    def validate_student(data: dict, student_id: int = None) -> list[str]:
        """Kiểm tra tính hợp lệ của thông tin học sinh.

        Trả về danh sách lỗi (nếu có).
        """
        errors = []

        # Họ tên bắt buộc
        full_name = (data.get("full_name") or "").strip()
        if not full_name:
            errors.append("Họ và tên học sinh không được để trống.")
        elif len(full_name) < 2:
            errors.append("Họ và tên học sinh quá ngắn.")

        # Mã học sinh nếu nhập phải kiểm tra trùng
        student_code = (data.get("student_code") or "").strip()
        if student_code:
            db = get_db()
            if student_id:
                cursor = db.execute(
                    "SELECT id FROM students WHERE student_code = ? AND id != ?",
                    (student_code, student_id),
                )
            else:
                cursor = db.execute(
                    "SELECT id FROM students WHERE student_code = ?",
                    (student_code,),
                )
            if cursor.fetchone():
                errors.append(f"Mã học sinh '{student_code}' đã tồn tại trong hệ thống.")

        # Kiểm tra khối lớp (nếu có chọn)
        grade_level = data.get("grade_level")
        if grade_level is not None and grade_level != "":
            try:
                g = int(grade_level)
                if g < 6 or g > 12:
                    errors.append("Khối lớp phải từ lớp 6 đến lớp 12.")
            except (ValueError, TypeError):
                errors.append("Khối lớp không hợp lệ.")

        # Kiểm tra số điện thoại (nếu có nhập)
        phone = (data.get("phone") or "").strip()
        if phone:
            # Cho phép số, khoảng trắng, dấu cộng, gạch nối
            clean_phone = re.sub(r"[\s\-\.\(\)]", "", phone)
            if not re.match(r"^\+?[0-9]{8,15}$", clean_phone):
                errors.append("Số điện thoại học sinh không hợp lệ (cần 8-15 chữ số).")

        parent_phone = (data.get("parent_phone") or "").strip()
        if parent_phone:
            clean_p_phone = re.sub(r"[\s\-\.\(\)]", "", parent_phone)
            if not re.match(r"^\+?[0-9]{8,15}$", clean_p_phone):
                errors.append("Số điện thoại phụ huynh không hợp lệ (cần 8-15 chữ số).")

        return errors

    @staticmethod
    def add_student(data: dict) -> int:
        """Thêm học sinh mới vào cơ sở dữ liệu.

        Tự động sinh mã học sinh nếu chưa có.
        """
        errors = StudentService.validate_student(data)
        if errors:
            raise ValueError("\n".join(errors))

        db = get_db()
        student_code = (data.get("student_code") or "").strip()
        if not student_code:
            student_code = StudentService.generate_student_code()

        grade_level = data.get("grade_level")
        if grade_level == "" or grade_level is None:
            grade_level = None
        else:
            grade_level = int(grade_level)

        cursor = db.execute(
            """
            INSERT INTO students (
                student_code, full_name, date_of_birth, gender, school,
                grade_level, parent_name, phone, parent_phone, email,
                address, enrollment_date, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_code,
                data.get("full_name", "").strip(),
                data.get("date_of_birth") or None,
                data.get("gender", "Nam"),
                (data.get("school") or "").strip(),
                grade_level,
                (data.get("parent_name") or "").strip(),
                (data.get("phone") or "").strip(),
                (data.get("parent_phone") or "").strip(),
                (data.get("email") or "").strip(),
                (data.get("address") or "").strip(),
                data.get("enrollment_date") or datetime.now().strftime("%Y-%m-%d"),
                data.get("status") or "Đang học",
                (data.get("notes") or "").strip(),
            ),
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_student(student_id: int, data: dict) -> bool:
        """Cập nhật thông tin học sinh."""
        errors = StudentService.validate_student(data, student_id=student_id)
        if errors:
            raise ValueError("\n".join(errors))

        db = get_db()
        grade_level = data.get("grade_level")
        if grade_level == "" or grade_level is None:
            grade_level = None
        else:
            grade_level = int(grade_level)

        db.execute(
            """
            UPDATE students SET
                student_code = ?,
                full_name = ?,
                date_of_birth = ?,
                gender = ?,
                school = ?,
                grade_level = ?,
                parent_name = ?,
                phone = ?,
                parent_phone = ?,
                email = ?,
                address = ?,
                enrollment_date = ?,
                status = ?,
                notes = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                data.get("student_code", "").strip(),
                data.get("full_name", "").strip(),
                data.get("date_of_birth") or None,
                data.get("gender", "Nam"),
                (data.get("school") or "").strip(),
                grade_level,
                (data.get("parent_name") or "").strip(),
                (data.get("phone") or "").strip(),
                (data.get("parent_phone") or "").strip(),
                (data.get("email") or "").strip(),
                (data.get("address") or "").strip(),
                data.get("enrollment_date") or None,
                data.get("status") or "Đang học",
                (data.get("notes") or "").strip(),
                student_id,
            ),
        )
        db.commit()
        return True

    @staticmethod
    def delete_student(student_id: int) -> bool:
        """Xóa vĩnh viễn học sinh khỏi hệ thống."""
        db = get_db()
        # Xóa các liên kết ở bảng phụ nếu có
        db.execute("DELETE FROM class_students WHERE student_id = ?", (student_id,))
        db.execute("DELETE FROM exam_results WHERE student_id = ?", (student_id,))
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))
        db.commit()
        return True

    @staticmethod
    def archive_student(student_id: int, status: str = "Lưu trữ") -> bool:
        """Lưu trữ học sinh (chuyển đổi trạng thái học tập)."""
        db = get_db()
        db.execute(
            "UPDATE students SET status = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
            (status, student_id),
        )
        db.commit()
        return True

    @staticmethod
    def get_student_by_id(student_id: int) -> dict:
        """Lấy thông tin chi tiết một học sinh theo ID."""
        db = get_db()
        cursor = db.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_all_students(
        search_query: str = "",
        grade_filter: int = None,
        status_filter: str = None,
    ) -> list[dict]:
        """Truy vấn danh sách học sinh có lọc và tìm kiếm."""
        db = get_db()
        conditions = []
        params = []

        if search_query:
            query = f"%{search_query.strip()}%"
            conditions.append(
                """(
                    student_code LIKE ? OR
                    full_name LIKE ? OR
                    phone LIKE ? OR
                    parent_phone LIKE ? OR
                    school LIKE ? OR
                    parent_name LIKE ?
                )"""
            )
            params.extend([query, query, query, query, query, query])

        if grade_filter is not None and str(grade_filter).strip() not in ["", "0", "None", "Tất cả các khối"]:
            try:
                conditions.append("grade_level = ?")
                params.append(int(grade_filter))
            except (ValueError, TypeError):
                pass

        if status_filter and status_filter not in ["Tất cả", "Tất cả trạng thái", ""]:
            conditions.append("status = ?")
            params.append(status_filter)

        sql = "SELECT * FROM students"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY id DESC"

        cursor = db.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def export_to_excel(filepath: str, students: list[dict] = None) -> tuple[bool, str]:
        """Xuất danh sách học sinh ra file Excel (.xlsx) hoặc CSV (.csv)."""
        if students is None:
            students = StudentService.get_all_students()

        headers = [
            "STT",
            "Mã HS",
            "Họ và tên",
            "Ngày sinh",
            "Giới tính",
            "Trường học",
            "Khối lớp",
            "Phụ huynh",
            "Số điện thoại",
            "Địa chỉ",
            "Ngày nhập học",
            "Trạng thái",
            "Ghi chú",
        ]

        try:
            if filepath.lower().endswith(".csv"):
                with open(filepath, mode="w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    for i, s in enumerate(students, 1):
                        grade_str = f"Khối {s['grade_level']}" if s.get("grade_level") else ""
                        phone_str = s.get("phone") or s.get("parent_phone") or ""
                        writer.writerow([
                            i,
                            s.get("student_code") or "",
                            s.get("full_name") or "",
                            s.get("date_of_birth") or "",
                            s.get("gender") or "",
                            s.get("school") or "",
                            grade_str,
                            s.get("parent_name") or "",
                            phone_str,
                            s.get("address") or "",
                            s.get("enrollment_date") or "",
                            s.get("status") or "",
                            s.get("notes") or "",
                        ])
                return True, f"Đã xuất thành công {len(students)} học sinh ra file CSV."

            # Xuất dạng XLSX dùng openpyxl
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Danh sách học sinh"

            # Header styling
            header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
            center_align = Alignment(horizontal="center", vertical="center")
            border = Border(
                left=Side(style="thin", color="CCCCCC"),
                right=Side(style="thin", color="CCCCCC"),
                top=Side(style="thin", color="CCCCCC"),
                bottom=Side(style="thin", color="CCCCCC"),
            )

            ws.append(headers)
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = center_align
                cell.border = border
            ws.row_dimensions[1].height = 28

            data_font = Font(name="Segoe UI", size=10)
            for idx, s in enumerate(students, 1):
                grade_str = f"Khối {s['grade_level']}" if s.get("grade_level") else ""
                phone_str = s.get("phone") or s.get("parent_phone") or ""
                row_data = [
                    idx,
                    s.get("student_code") or "",
                    s.get("full_name") or "",
                    s.get("date_of_birth") or "",
                    s.get("gender") or "",
                    s.get("school") or "",
                    grade_str,
                    s.get("parent_name") or "",
                    phone_str,
                    s.get("address") or "",
                    s.get("enrollment_date") or "",
                    s.get("status") or "",
                    s.get("notes") or "",
                ]
                ws.append(row_data)
                row_idx = idx + 1
                ws.row_dimensions[row_idx].height = 22
                for col_idx in range(1, len(row_data) + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.font = data_font
                    cell.border = border
                    if col_idx in [1, 2, 4, 5, 7, 11, 12]:
                        cell.alignment = center_align

            # Auto-adjust column width
            for col in ws.columns:
                max_len = max(len(str(cell.value or "")) for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

            wb.save(filepath)
            return True, f"Đã xuất thành công {len(students)} học sinh ra file Excel."

        except Exception as e:
            return False, f"Lỗi khi xuất file: {str(e)}"

    @staticmethod
    def import_from_excel(filepath: str) -> dict:
        """Nhập danh sách học sinh từ file Excel (.xlsx) hoặc CSV (.csv)."""
        if not os.path.exists(filepath):
            return {"total": 0, "success": 0, "errors": ["File không tồn tại."]}

        rows_to_process = []
        try:
            if filepath.lower().endswith(".csv"):
                with open(filepath, mode="r", encoding="utf-8-sig") as f:
                    reader = csv.reader(f)
                    all_rows = list(reader)
                    if all_rows:
                        headers = [h.strip().lower() for h in all_rows[0]]
                        for r in all_rows[1:]:
                            if any(cell.strip() for cell in r):
                                rows_to_process.append(r)
            else:
                import openpyxl
                wb = openpyxl.load_workbook(filepath, data_only=True)
                ws = wb.active
                all_rows = list(ws.iter_rows(values_only=True))
                if all_rows:
                    headers = [str(h).strip().lower() if h is not None else "" for h in all_rows[0]]
                    for r in all_rows[1:]:
                        if any(c is not None and str(c).strip() for c in r):
                            rows_to_process.append([str(c).strip() if c is not None else "" for c in r])
        except Exception as e:
            return {"total": 0, "success": 0, "errors": [f"Lỗi đọc file: {str(e)}"]}

        if not rows_to_process:
            return {"total": 0, "success": 0, "errors": ["File không có dữ liệu học sinh."]}

        # Map header columns
        col_map = {}
        for idx, h in enumerate(headers):
            if "mã" in h:
                col_map["student_code"] = idx
            elif "họ" in h or "tên" in h:
                col_map["full_name"] = idx
            elif "sinh" in h:
                col_map["date_of_birth"] = idx
            elif "tính" in h:
                col_map["gender"] = idx
            elif "trường" in h:
                col_map["school"] = idx
            elif "khối" in h or "lớp" in h:
                col_map["grade_level"] = idx
            elif "huynh" in h or "mẹ" in h or "ba" in h:
                col_map["parent_name"] = idx
            elif "thoại" in h or "sđt" in h or "phone" in h:
                col_map["phone"] = idx
            elif "chỉ" in h or "địa" in h:
                col_map["address"] = idx
            elif "nhập học" in h:
                col_map["enrollment_date"] = idx
            elif "trạng thái" in h:
                col_map["status"] = idx
            elif "chú" in h or "note" in h:
                col_map["notes"] = idx

        # Nếu không có header khớp, fallback theo thứ tự cột mặc định
        if "full_name" not in col_map:
            # Thứ tự mặc định: 0=STT, 1=Mã HS, 2=Họ tên, 3=Ngày sinh, 4=Giới tính, 5=Trường, 6=Khối, 7=Phụ huynh, 8=SĐT, 9=Địa chỉ, 10=Ngày nhập học, 11=Trạng thái, 12=Ghi chú
            col_map = {
                "student_code": 1,
                "full_name": 2,
                "date_of_birth": 3,
                "gender": 4,
                "school": 5,
                "grade_level": 6,
                "parent_name": 7,
                "phone": 8,
                "address": 9,
                "enrollment_date": 10,
                "status": 11,
                "notes": 12,
            }

        success_count = 0
        error_list = []

        for row_idx, row in enumerate(rows_to_process, start=2):
            def get_val(key, default=""):
                c_idx = col_map.get(key)
                if c_idx is not None and c_idx < len(row):
                    val = str(row[c_idx]).strip()
                    return val if val != "None" else default
                return default

            name = get_val("full_name")
            if not name:
                error_list.append(f"Dòng {row_idx}: Bỏ qua vì thiếu họ và tên.")
                continue

            # Parse grade_level
            raw_grade = get_val("grade_level")
            grade = None
            if raw_grade:
                match = re.search(r"\d+", raw_grade)
                if match:
                    grade = int(match.group(0))

            gender_val = get_val("gender", "Nam")
            if "nữ" in gender_val.lower():
                gender_val = "Nữ"
            elif "khác" in gender_val.lower():
                gender_val = "Khác"
            else:
                gender_val = "Nam"

            student_data = {
                "student_code": get_val("student_code"),
                "full_name": name,
                "date_of_birth": get_val("date_of_birth"),
                "gender": gender_val,
                "school": get_val("school"),
                "grade_level": grade,
                "parent_name": get_val("parent_name"),
                "phone": get_val("phone"),
                "parent_phone": get_val("phone"),
                "address": get_val("address"),
                "enrollment_date": get_val("enrollment_date") or datetime.now().strftime("%Y-%m-%d"),
                "status": get_val("status") or "Đang học",
                "notes": get_val("notes"),
            }

            try:
                # Nếu mã rỗng hoặc bị trùng, tự động cấp mã mới
                if student_data["student_code"]:
                    check_student = StudentService.validate_student({"student_code": student_data["student_code"], "full_name": name})
                    if any("đã tồn tại" in e for e in check_student):
                        student_data["student_code"] = StudentService.generate_student_code()

                StudentService.add_student(student_data)
                success_count += 1
            except Exception as e:
                error_list.append(f"Dòng {row_idx} ({name}): {str(e)}")

        return {
            "total": len(rows_to_process),
            "success": success_count,
            "errors": error_list,
        }
