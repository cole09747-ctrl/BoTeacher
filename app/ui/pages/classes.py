"""Giao diện Quản lý Lớp học (Classes Page).

Bao gồm danh sách lớp, bộ lọc khối 6-12, thêm/sửa lớp, quản lý học sinh trong lớp,
thêm nhiều học sinh, chuyển lớp bảo toàn lịch sử, điểm danh từng buổi và thống kê chuyên cần.
"""

from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QDialog, QFormLayout, QDateEdit,
    QTextEdit, QFrame, QAbstractItemView, QMenu, QSpinBox,
    QCheckBox, QTabWidget
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor, QFont, QCursor

from app.services.class_service import ClassService
from app.services.student_service import StudentService


class ClassFormDialog(QDialog):
    """Biểu mẫu nhập liệu thông tin lớp học (Thêm mới và Sửa)."""

    def __init__(self, parent=None, class_data: dict = None):
        super().__init__(parent)
        self.class_data = class_data
        self.is_edit = class_data is not None
        self.setWindowTitle("Chỉnh sửa thông tin lớp học" if self.is_edit else "Thêm lớp học mới")
        self.setMinimumWidth(560)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(class_data)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        title_text = "✏️ Chỉnh sửa thông tin lớp học" if self.is_edit else "➕ Thêm lớp học mới"
        title_label = QLabel(title_text)
        title_label.setObjectName("dialog_title")
        main_layout.addWidget(title_label)

        card = QFrame()
        card.setProperty("class", "card-panel")
        form_layout = QFormLayout(card)
        form_layout.setContentsMargins(20, 15, 20, 15)
        form_layout.setSpacing(12)
        form_layout.setLabelAlignment(Qt.AlignRight)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText("Tự động sinh nếu để trống (LHxxxx)")

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Ví dụ: Tiếng Anh 8A - Ngữ pháp & Giao tiếp")

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Chưa chọn khối", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        self.txt_schedule = QLineEdit()
        self.txt_schedule.setPlaceholderText("Ví dụ: Thứ 2, Thứ 4 (17:30 - 19:00)")

        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDisplayFormat("dd/MM/yyyy")
        self.date_start.setDate(QDate.currentDate())

        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, 200)
        self.spin_max.setValue(30)

        self.cbo_status = QComboBox()
        self.cbo_status.addItems(["Đang học", "Sắp khai giảng", "Hoàn thành", "Tạm dừng"])

        self.txt_notes = QTextEdit()
        self.txt_notes.setPlaceholderText("Ghi chú về lớp học...")
        self.txt_notes.setFixedHeight(65)

        form_layout.addRow("Mã lớp học:", self.txt_code)
        form_layout.addRow("Tên lớp học (*):", self.txt_name)
        form_layout.addRow("Khối lớp:", self.cbo_grade)
        form_layout.addRow("Lịch học:", self.txt_schedule)
        form_layout.addRow("Ngày bắt đầu:", self.date_start)
        form_layout.addRow("Sĩ số tối đa:", self.spin_max)
        form_layout.addRow("Trạng thái:", self.cbo_status)
        form_layout.addRow("Ghi chú:", self.txt_notes)

        main_layout.addWidget(card)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Hủy bỏ")
        self.btn_cancel.setProperty("class", "btn-secondary")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("💾 Lưu thông tin")
        self.btn_save.setProperty("class", "btn-primary")
        self.btn_save.clicked.connect(self._on_save)

        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_save)
        main_layout.addLayout(btn_layout)

    def _fill_data(self, data: dict):
        self.txt_code.setText(data.get("class_code") or "")
        self.txt_name.setText(data.get("class_name") or "")

        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break

        self.txt_schedule.setText(data.get("schedule") or "")

        start_str = data.get("start_date")
        if start_str:
            try:
                d = datetime.strptime(start_str, "%Y-%m-%d")
                self.date_start.setDate(QDate(d.year, d.month, d.day))
            except Exception:
                pass

        self.spin_max.setValue(data.get("max_students") or 30)

        status = data.get("status") or "Đang học"
        idx = self.cbo_status.findText(status)
        if idx >= 0:
            self.cbo_status.setCurrentIndex(idx)

        self.txt_notes.setPlainText(data.get("notes") or "")

    def get_data(self) -> dict:
        start_date = self.date_start.date().toString("yyyy-MM-dd")
        grade = self.cbo_grade.currentData()

        return {
            "class_code": self.txt_code.text().strip(),
            "class_name": self.txt_name.text().strip(),
            "grade_level": grade,
            "schedule": self.txt_schedule.text().strip(),
            "start_date": start_date,
            "max_students": self.spin_max.value(),
            "status": self.cbo_status.currentText(),
            "notes": self.txt_notes.toPlainText().strip(),
        }

    def _on_save(self):
        data = self.get_data()
        class_id = self.class_data.get("id") if self.is_edit else None
        errors = ClassService.validate_class(data, class_id=class_id)
        if errors:
            QMessageBox.warning(self, "Thông tin chưa hợp lệ", "\n".join(errors))
            return
        self.accept()


class AddStudentsToClassDialog(QDialog):
    """Dialog chọn và thêm nhiều học sinh vào một lớp."""

    def __init__(self, parent=None, class_id: int = None, class_name: str = ""):
        super().__init__(parent)
        self.class_id = class_id
        self.class_name = class_name
        self.setWindowTitle(f"Thêm học sinh vào lớp: {class_name}")
        self.setMinimumSize(700, 480)
        self.setModal(True)
        self._available_students = []
        self._checkboxes = {}
        self._setup_ui()
        self.load_students()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header
        title = QLabel(f"➕ Chọn học sinh thêm vào lớp «{self.class_name}»")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        # Filter bar
        filter_layout = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên, mã HS, SĐT, trường học...")
        self.txt_search.textChanged.connect(self._filter_table)
        filter_layout.addWidget(self.txt_search)

        self.chk_select_all = QCheckBox("Chọn tất cả hiển thị")
        self.chk_select_all.toggled.connect(self._toggle_select_all)
        filter_layout.addWidget(self.chk_select_all)

        layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Chọn", "Mã HS", "Họ và tên", "Ngày sinh", "Khối", "Trường học"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)

        # Footer
        footer_layout = QHBoxLayout()
        self.lbl_selected_count = QLabel("Đã chọn: 0 học sinh")
        self.lbl_selected_count.setStyleSheet("font-weight: bold; color: #1a237e;")
        footer_layout.addWidget(self.lbl_selected_count)

        footer_layout.addStretch()

        btn_cancel = QPushButton("Đóng")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)

        self.btn_add = QPushButton("➕ Thêm vào lớp")
        self.btn_add.setProperty("class", "btn-primary")
        self.btn_add.clicked.connect(self._on_add)

        footer_layout.addWidget(btn_cancel)
        footer_layout.addWidget(self.btn_add)
        layout.addLayout(footer_layout)

    def load_students(self):
        self._available_students = ClassService.get_available_students_for_class(self.class_id)
        self._filter_table()

    def _filter_table(self):
        query = self.txt_search.text().strip().lower()
        filtered = []
        for s in self._available_students:
            search_str = f"{s.get('full_name', '')} {s.get('student_code', '')} {s.get('phone', '')} {s.get('school', '')}".lower()
            if query in search_str:
                filtered.append(s)

        self.table.setRowCount(len(filtered))
        self._checkboxes.clear()

        for idx, s in enumerate(filtered):
            chk = QCheckBox()
            chk.toggled.connect(self._update_selected_count)
            self._checkboxes[s["id"]] = chk

            chk_widget = QWidget()
            chk_layout = QHBoxLayout(chk_widget)
            chk_layout.addWidget(chk)
            chk_layout.setAlignment(Qt.AlignCenter)
            chk_layout.setContentsMargins(0, 0, 0, 0)

            self.table.setCellWidget(idx, 0, chk_widget)

            item_code = QTableWidgetItem(s.get("student_code") or "")
            item_code.setTextAlignment(Qt.AlignCenter)
            item_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            item_name = QTableWidgetItem(s.get("full_name") or "")
            item_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            dob_str = s.get("date_of_birth") or ""
            try:
                d = datetime.strptime(dob_str, "%Y-%m-%d")
                dob_str = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            item_dob = QTableWidgetItem(dob_str)
            item_dob.setTextAlignment(Qt.AlignCenter)

            grade_str = f"Khối {s.get('grade_level')}" if s.get("grade_level") else "---"
            item_grade = QTableWidgetItem(grade_str)
            item_grade.setTextAlignment(Qt.AlignCenter)

            item_school = QTableWidgetItem(s.get("school") or "")

            self.table.setItem(idx, 1, item_code)
            self.table.setItem(idx, 2, item_name)
            self.table.setItem(idx, 3, item_dob)
            self.table.setItem(idx, 4, item_grade)
            self.table.setItem(idx, 5, item_school)

        self._update_selected_count()

    def _toggle_select_all(self, checked):
        for chk in self._checkboxes.values():
            chk.setChecked(checked)

    def _update_selected_count(self):
        cnt = sum(1 for chk in self._checkboxes.values() if chk.isChecked())
        self.lbl_selected_count.setText(f"Đã chọn: {cnt} học sinh")

    def _on_add(self):
        selected_ids = [sid for sid, chk in self._checkboxes.items() if chk.isChecked()]
        if not selected_ids:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng tích chọn ít nhất một học sinh để thêm vào lớp.")
            return

        success_cnt, errors = ClassService.add_multiple_students_to_class(self.class_id, selected_ids)
        if success_cnt > 0:
            msg = f"Đã thêm thành công {success_cnt} học sinh vào lớp «{self.class_name}»!"
            if errors:
                msg += f"\n\nCó {len(errors)} học sinh không thể thêm:\n" + "\n".join(errors)
            QMessageBox.information(self, "Thành công", msg)
            self.accept()
        else:
            QMessageBox.critical(self, "Lỗi thêm học sinh", "\n".join(errors))


class TransferStudentDialog(QDialog):
    """Dialog chuyển học sinh sang lớp học khác."""

    def __init__(self, parent=None, student: dict = None, current_class_id: int = None, current_class_name: str = ""):
        super().__init__(parent)
        self.student = student or {}
        self.current_class_id = current_class_id
        self.current_class_name = current_class_name
        self.setWindowTitle("Chuyển lớp cho học sinh")
        self.setMinimumWidth(500)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(15)

        title = QLabel("🔄 Chuyển lớp học")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        card = QFrame()
        card.setProperty("class", "card-panel")
        form = QFormLayout(card)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        lbl_stu = QLabel(f"{self.student.get('full_name')} ({self.student.get('student_code')})")
        lbl_stu.setStyleSheet("font-weight: bold; color: #1a237e; font-size: 13px;")

        lbl_cur = QLabel(self.current_class_name)
        lbl_cur.setStyleSheet("color: #455a64; font-size: 13px;")

        self.cbo_target_class = QComboBox()
        # Lấy tất cả các lớp khác lớp hiện tại
        all_classes = ClassService.get_all_classes()
        target_count = 0
        for c in all_classes:
            if c["id"] != self.current_class_id and c["status"] in ["Đang học", "Sắp khai giảng"]:
                grade_txt = f" (Khối {c['grade_level']})" if c.get("grade_level") else ""
                cur = c.get("current_students", 0)
                max_s = c.get("max_students", 30)
                display = f"{c['class_name']} - {c['class_code']}{grade_txt} [Sĩ số: {cur}/{max_s}]"
                self.cbo_target_class.addItem(display, c["id"])
                target_count += 1

        if target_count == 0:
            self.cbo_target_class.addItem("Không có lớp học nào khác đang mở", None)

        self.date_transfer = QDateEdit()
        self.date_transfer.setCalendarPopup(True)
        self.date_transfer.setDisplayFormat("dd/MM/yyyy")
        self.date_transfer.setDate(QDate.currentDate())

        self.txt_reason = QLineEdit()
        self.txt_reason.setPlaceholderText("Lý do chuyển lớp (thay đổi lịch học, nâng cấp trình độ...)")

        form.addRow("Học sinh:", lbl_stu)
        form.addRow("Lớp hiện tại:", lbl_cur)
        form.addRow("Lớp chuyển đến (*):", self.cbo_target_class)
        form.addRow("Ngày chuyển:", self.date_transfer)
        form.addRow("Lý do chuyển:", self.txt_reason)

        layout.addWidget(card)

        # Lưu ý
        note = QLabel("📌 Lưu ý: Hồ sơ học sinh và lịch sử điểm danh ở lớp cũ vẫn được lưu giữ đầy đủ.")
        note.setStyleSheet("color: #78909c; font-size: 11px;")
        layout.addWidget(note)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancel = QPushButton("Hủy bỏ")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)

        btn_confirm = QPushButton("🔄 Xác nhận chuyển lớp")
        btn_confirm.setProperty("class", "btn-primary")
        btn_confirm.clicked.connect(self._on_confirm)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_confirm)
        layout.addLayout(btn_layout)

    def _on_confirm(self):
        target_id = self.cbo_target_class.currentData()
        if not target_id:
            QMessageBox.warning(self, "Chưa chọn lớp", "Vui lòng chọn lớp học cần chuyển đến.")
            return

        t_date = self.date_transfer.date().toString("yyyy-MM-dd")
        reason = self.txt_reason.text().strip()

        try:
            ClassService.transfer_student(
                from_class_id=self.current_class_id,
                to_class_id=target_id,
                student_id=self.student["student_id"],
                transfer_date=t_date,
                notes=reason,
            )
            QMessageBox.information(
                self,
                "Chuyển lớp thành công",
                f"Đã chuyển học sinh '{self.student.get('full_name')}' sang lớp mới thành công!",
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi chuyển lớp", str(e))


class AttendanceDialog(QDialog):
    """Cửa sổ điểm danh từng buổi học."""

    def __init__(self, parent=None, class_id: int = None, class_name: str = ""):
        super().__init__(parent)
        self.class_id = class_id
        self.class_name = class_name
        self.setWindowTitle(f"Điểm danh lớp: {class_name}")
        self.setMinimumSize(780, 520)
        self.setModal(True)
        self._attendance_data = []
        self._combos = {}
        self._notes_edits = {}
        self._setup_ui()
        self.load_attendance()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header bar
        header_layout = QHBoxLayout()
        title = QLabel(f"📋 Điểm danh lớp: {self.class_name}")
        title.setObjectName("dialog_title")
        header_layout.addWidget(title)

        header_layout.addStretch()

        lbl_date = QLabel("Ngày học:")
        lbl_date.setStyleSheet("font-weight: bold; color: #37474f;")
        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("dd/MM/yyyy")
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.dateChanged.connect(self.load_attendance)

        header_layout.addWidget(lbl_date)
        header_layout.addWidget(self.date_picker)

        self.btn_mark_all_present = QPushButton("✅ Tất cả có mặt")
        self.btn_mark_all_present.setProperty("class", "btn-secondary")
        self.btn_mark_all_present.clicked.connect(self._mark_all_present)
        header_layout.addWidget(self.btn_mark_all_present)

        layout.addLayout(header_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["STT", "Mã HS", "Họ và tên", "Trạng thái điểm danh", "Ghi chú buổi học"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)

        # Thống kê nhanh & Nút Lưu
        bottom_layout = QHBoxLayout()
        self.lbl_summary = QLabel("")
        self.lbl_summary.setStyleSheet("font-size: 12px; font-weight: bold; color: #455a64;")
        bottom_layout.addWidget(self.lbl_summary)

        bottom_layout.addStretch()

        btn_cancel = QPushButton("Đóng")
        btn_cancel.setProperty("class", "btn-secondary")
        btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("💾 Lưu điểm danh")
        self.btn_save.setProperty("class", "btn-primary")
        self.btn_save.clicked.connect(self._on_save)

        bottom_layout.addWidget(btn_cancel)
        bottom_layout.addWidget(self.btn_save)
        layout.addLayout(bottom_layout)

    def load_attendance(self):
        date_str = self.date_picker.date().toString("yyyy-MM-dd")
        self._attendance_data = ClassService.get_attendance_for_date(self.class_id, date_str)
        self.table.setRowCount(len(self._attendance_data))
        self._combos.clear()
        self._notes_edits.clear()

        for idx, item in enumerate(self._attendance_data):
            sid = item["student_id"]

            item_stt = QTableWidgetItem(str(idx + 1))
            item_stt.setTextAlignment(Qt.AlignCenter)

            item_code = QTableWidgetItem(item["student_code"] or "")
            item_code.setTextAlignment(Qt.AlignCenter)
            item_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            item_name = QTableWidgetItem(item["full_name"] or "")
            item_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            # Combo trạng thái
            cbo = QComboBox()
            cbo.addItems(["Có mặt", "Vắng có phép", "Vắng không phép", "Đi muộn"])
            idx_st = cbo.findText(item["status"])
            if idx_st >= 0:
                cbo.setCurrentIndex(idx_st)
            cbo.currentIndexChanged.connect(self._update_summary)
            self._combos[sid] = cbo

            txt_note = QLineEdit()
            txt_note.setPlaceholderText("Ghi chú nếu có...")
            txt_note.setText(item.get("notes") or "")
            self._notes_edits[sid] = txt_note

            self.table.setItem(idx, 0, item_stt)
            self.table.setItem(idx, 1, item_code)
            self.table.setItem(idx, 2, item_name)
            self.table.setCellWidget(idx, 3, cbo)
            self.table.setCellWidget(idx, 4, txt_note)

        self._update_summary()

    def _mark_all_present(self):
        for cbo in self._combos.values():
            cbo.setCurrentText("Có mặt")
        self._update_summary()

    def _update_summary(self):
        counts = {"Có mặt": 0, "Vắng có phép": 0, "Vắng không phép": 0, "Đi muộn": 0}
        for cbo in self._combos.values():
            st = cbo.currentText()
            if st in counts:
                counts[st] += 1
        summary_txt = f"📊 Sĩ số: {len(self._combos)} | Có mặt: {counts['Có mặt']} | Vắng CP: {counts['Vắng có phép']} | Vắng KP: {counts['Vắng không phép']} | Đi muộn: {counts['Đi muộn']}"
        self.lbl_summary.setText(summary_txt)

    def _on_save(self):
        date_str = self.date_picker.date().toString("yyyy-MM-dd")
        records = []
        for sid, cbo in self._combos.items():
            note = self._notes_edits[sid].text().strip()
            records.append({
                "student_id": sid,
                "status": cbo.currentText(),
                "notes": note,
            })

        try:
            ClassService.save_attendance(self.class_id, date_str, records)
            QMessageBox.information(
                self,
                "Đã lưu điểm danh",
                f"Đã lưu kết quả điểm danh ngày {self.date_picker.date().toString('dd/MM/yyyy')} thành công!",
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi lưu điểm danh", str(e))


class AttendanceHistoryDialog(QDialog):
    """Cửa sổ Lịch sử điểm danh và Thống kê chuyên cần của lớp."""

    def __init__(self, parent=None, class_id: int = None, class_name: str = ""):
        super().__init__(parent)
        self.class_id = class_id
        self.class_name = class_name
        self.setWindowTitle(f"Thống kê chuyên cần & Lịch sử điểm danh: {class_name}")
        self.setMinimumSize(850, 520)
        self.setModal(True)
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel(f"📈 Thống kê chuyên cần lớp «{self.class_name}»")
        title.setObjectName("dialog_title")
        layout.addWidget(title)

        self.tabs = QTabWidget()

        # Tab 1: Tổng hợp chuyên cần
        tab_summary = QWidget()
        sum_layout = QVBoxLayout(tab_summary)
        sum_layout.setContentsMargins(10, 10, 10, 10)

        self.table_summary = QTableWidget()
        self.table_summary.setColumnCount(8)
        self.table_summary.setHorizontalHeaderLabels([
            "STT", "Mã HS", "Họ và tên", "Tổng buổi", "Có mặt",
            "Vắng CP", "Vắng KP", "Tỷ lệ chuyên cần"
        ])
        self.table_summary.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_summary.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_summary.verticalHeader().setVisible(False)
        self.table_summary.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table_summary.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table_summary.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        sum_layout.addWidget(self.table_summary)
        self.tabs.addTab(tab_summary, "📊 Báo cáo chuyên cần theo học sinh")

        # Tab 2: Xem theo buổi học
        tab_by_date = QWidget()
        date_layout = QVBoxLayout(tab_by_date)
        date_layout.setContentsMargins(10, 10, 10, 10)

        top_date_bar = QHBoxLayout()
        top_date_bar.addWidget(QLabel("Chọn buổi học:"))
        self.cbo_dates = QComboBox()
        self.cbo_dates.currentIndexChanged.connect(self._load_date_details)
        top_date_bar.addWidget(self.cbo_dates, 1)
        top_date_bar.addStretch()
        date_layout.addLayout(top_date_bar)

        self.table_by_date = QTableWidget()
        self.table_by_date.setColumnCount(5)
        self.table_by_date.setHorizontalHeaderLabels(["STT", "Mã HS", "Họ và tên", "Trạng thái", "Ghi chú"])
        self.table_by_date.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_by_date.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_by_date.verticalHeader().setVisible(False)
        self.table_by_date.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_by_date.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_by_date.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table_by_date.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_by_date.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        date_layout.addWidget(self.table_by_date)
        self.tabs.addTab(tab_by_date, "📅 Chi tiết theo từng buổi học")

        layout.addWidget(self.tabs)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

    def load_data(self):
        summary = ClassService.get_class_attendance_summary(self.class_id)
        summaries = summary["student_summaries"]

        self.table_summary.setRowCount(len(summaries))
        for idx, s in enumerate(summaries):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_code = QTableWidgetItem(s["student_code"] or "")
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_name = QTableWidgetItem(s["full_name"] or "")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_total = QTableWidgetItem(str(s["total_sessions"]))
            it_total.setTextAlignment(Qt.AlignCenter)

            it_present = QTableWidgetItem(str(s["present"]))
            it_present.setTextAlignment(Qt.AlignCenter)
            it_present.setForeground(QColor("#2e7d32"))

            it_abs_p = QTableWidgetItem(str(s["absent_with_permission"]))
            it_abs_p.setTextAlignment(Qt.AlignCenter)
            it_abs_p.setForeground(QColor("#ef6c00"))

            it_abs_np = QTableWidgetItem(str(s["absent_without_permission"]))
            it_abs_np.setTextAlignment(Qt.AlignCenter)
            it_abs_np.setForeground(QColor("#c62828"))

            rate = s["attendance_rate"]
            it_rate = QTableWidgetItem(f"{rate}%")
            it_rate.setTextAlignment(Qt.AlignCenter)
            it_rate.setFont(QFont("Segoe UI", 9, QFont.Bold))
            if rate >= 90:
                it_rate.setForeground(QColor("#2e7d32"))
            elif rate >= 75:
                it_rate.setForeground(QColor("#ef6c00"))
            else:
                it_rate.setForeground(QColor("#c62828"))

            self.table_summary.setItem(idx, 0, it_stt)
            self.table_summary.setItem(idx, 1, it_code)
            self.table_summary.setItem(idx, 2, it_name)
            self.table_summary.setItem(idx, 3, it_total)
            self.table_summary.setItem(idx, 4, it_present)
            self.table_summary.setItem(idx, 5, it_abs_p)
            self.table_summary.setItem(idx, 6, it_abs_np)
            self.table_summary.setItem(idx, 7, it_rate)

        # Tab dates
        dates = summary["session_dates"]
        self.cbo_dates.clear()
        for d in dates:
            try:
                dt = datetime.strptime(d, "%Y-%m-%d")
                d_display = dt.strftime("%d/%m/%Y")
            except Exception:
                d_display = d
            self.cbo_dates.addItem(f"Buổi ngày {d_display}", d)

        if not dates:
            self.cbo_dates.addItem("Chưa có buổi học nào được điểm danh", None)

    def _load_date_details(self):
        d_val = self.cbo_dates.currentData()
        if not d_val:
            self.table_by_date.setRowCount(0)
            return

        att_records = ClassService.get_attendance_for_date(self.class_id, d_val)
        self.table_by_date.setRowCount(len(att_records))
        for idx, item in enumerate(att_records):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_code = QTableWidgetItem(item["student_code"] or "")
            it_code.setTextAlignment(Qt.AlignCenter)

            it_name = QTableWidgetItem(item["full_name"] or "")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            st = item["status"]
            it_status = QTableWidgetItem(st)
            it_status.setTextAlignment(Qt.AlignCenter)
            if st == "Có mặt":
                it_status.setForeground(QColor("#2e7d32"))
            elif st == "Vắng có phép":
                it_status.setForeground(QColor("#ef6c00"))
            elif st == "Vắng không phép":
                it_status.setForeground(QColor("#c62828"))

            it_notes = QTableWidgetItem(item["notes"] or "")

            self.table_by_date.setItem(idx, 0, it_stt)
            self.table_by_date.setItem(idx, 1, it_code)
            self.table_by_date.setItem(idx, 2, it_name)
            self.table_by_date.setItem(idx, 3, it_status)
            self.table_by_date.setItem(idx, 4, it_notes)


class ClassDetailDialog(QDialog):
    """Màn hình Quản lý chi tiết lớp học và danh sách học sinh của lớp."""

    def __init__(self, parent=None, class_id: int = None):
        super().__init__(parent)
        self.class_id = class_id
        self.class_info = ClassService.get_class_by_id(class_id)
        self.setWindowTitle(f"Chi tiết lớp học: {self.class_info.get('class_name', '')}")
        self.setMinimumSize(950, 600)
        self.setModal(True)
        self._students = []
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # Header card lớp
        header_card = QFrame()
        header_card.setProperty("class", "card-panel")
        h_layout = QHBoxLayout(header_card)
        h_layout.setContentsMargins(20, 15, 20, 15)

        icon_lbl = QLabel("🏫")
        icon_lbl.setStyleSheet("font-size: 36px;")
        h_layout.addWidget(icon_lbl)

        info_v = QVBoxLayout()
        self.lbl_title = QLabel(self.class_info.get("class_name", ""))
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a237e;")

        grade_txt = f"Khối {self.class_info.get('grade_level')}" if self.class_info.get("grade_level") else "Chưa phân khối"
        sub_txt = f"Mã lớp: {self.class_info.get('class_code')}  •  {grade_txt}  •  Lịch học: {self.class_info.get('schedule', '---')}"
        self.lbl_subtitle = QLabel(sub_txt)
        self.lbl_subtitle.setStyleSheet("color: #546e7a; font-size: 13px;")

        info_v.addWidget(self.lbl_title)
        info_v.addWidget(self.lbl_subtitle)
        h_layout.addLayout(info_v)
        h_layout.addStretch()

        self.lbl_siso = QLabel("")
        self.lbl_siso.setStyleSheet("font-size: 16px; font-weight: bold; color: #2e7d32; padding: 10px;")
        h_layout.addWidget(self.lbl_siso)
        main_layout.addWidget(header_card)

        # Action Toolbar
        action_bar = QHBoxLayout()
        action_bar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm học sinh trong lớp...")
        self.txt_search.textChanged.connect(self._filter_students)
        action_bar.addWidget(self.txt_search, 2)

        self.btn_add_student = QPushButton("➕ Thêm học sinh")
        self.btn_add_student.setProperty("class", "btn-primary")
        self.btn_add_student.clicked.connect(self._on_add_student)
        action_bar.addWidget(self.btn_add_student)

        self.btn_attendance = QPushButton("📋 Điểm danh hôm nay")
        self.btn_attendance.setProperty("class", "btn-secondary")
        self.btn_attendance.clicked.connect(self._on_take_attendance)
        action_bar.addWidget(self.btn_attendance)

        self.btn_history = QPushButton("📈 Thống kê chuyên cần")
        self.btn_history.setProperty("class", "btn-secondary")
        self.btn_history.clicked.connect(self._on_show_history)
        action_bar.addWidget(self.btn_history)

        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setFixedWidth(40)
        self.btn_refresh.setProperty("class", "btn-secondary")
        self.btn_refresh.clicked.connect(self.load_data)
        action_bar.addWidget(self.btn_refresh)

        main_layout.addLayout(action_bar)

        # Bảng danh sách học sinh của lớp
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "STT", "Mã HS", "Họ và tên", "Ngày sinh", "Giới tính",
            "Trường", "Số điện thoại", "Ngày vào lớp", "Trạng thái trong lớp"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeToContents)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        main_layout.addWidget(self.table)

        # Bottom footer
        bottom_layout = QHBoxLayout()
        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("font-size: 12px; color: #78909c; font-weight: bold;")
        bottom_layout.addWidget(self.lbl_count)

        bottom_layout.addStretch()

        self.btn_transfer = QPushButton("🔄 Chuyển lớp")
        self.btn_transfer.setProperty("class", "btn-secondary")
        self.btn_transfer.clicked.connect(self._on_transfer_student)
        bottom_layout.addWidget(self.btn_transfer)

        self.btn_remove = QPushButton("➖ Cho ra khỏi lớp")
        self.btn_remove.setProperty("class", "btn-danger")
        self.btn_remove.clicked.connect(self._on_remove_student)
        bottom_layout.addWidget(self.btn_remove)

        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)
        bottom_layout.addWidget(btn_close)

        main_layout.addLayout(bottom_layout)

    def load_data(self):
        self.class_info = ClassService.get_class_by_id(self.class_id)
        cur = self.class_info.get("current_students", 0)
        max_s = self.class_info.get("max_students", 30)
        self.lbl_siso.setText(f"Sĩ số: {cur} / {max_s}")

        self._students = ClassService.get_students_in_class(self.class_id, include_all_status=False)
        self._filter_students()

    def _filter_students(self):
        query = self.txt_search.text().strip().lower()
        filtered = []
        for s in self._students:
            search_str = f"{s.get('full_name', '')} {s.get('student_code', '')} {s.get('phone', '')} {s.get('school', '')}".lower()
            if query in search_str:
                filtered.append(s)

        self.table.setRowCount(len(filtered))
        for idx, s in enumerate(filtered):
            it_stt = QTableWidgetItem(str(idx + 1))
            it_stt.setTextAlignment(Qt.AlignCenter)

            it_code = QTableWidgetItem(s.get("student_code") or "")
            it_code.setTextAlignment(Qt.AlignCenter)
            it_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            it_name = QTableWidgetItem(s.get("full_name") or "")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            dob_str = s.get("date_of_birth") or ""
            try:
                d = datetime.strptime(dob_str, "%Y-%m-%d")
                dob_str = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            it_dob = QTableWidgetItem(dob_str)
            it_dob.setTextAlignment(Qt.AlignCenter)

            it_gender = QTableWidgetItem(s.get("gender") or "")
            it_gender.setTextAlignment(Qt.AlignCenter)

            it_school = QTableWidgetItem(s.get("school") or "")

            it_phone = QTableWidgetItem(s.get("phone") or "")
            it_phone.setTextAlignment(Qt.AlignCenter)

            enrolled_str = s.get("enrolled_date") or ""
            try:
                d = datetime.strptime(enrolled_str, "%Y-%m-%d")
                enrolled_str = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            it_enrolled = QTableWidgetItem(enrolled_str)
            it_enrolled.setTextAlignment(Qt.AlignCenter)

            st_class = s.get("enrollment_status") or "Đang học"
            it_st = QTableWidgetItem(st_class)
            it_st.setTextAlignment(Qt.AlignCenter)
            it_st.setForeground(QColor("#2e7d32"))

            self.table.setItem(idx, 0, it_stt)
            self.table.setItem(idx, 1, it_code)
            self.table.setItem(idx, 2, it_name)
            self.table.setItem(idx, 3, it_dob)
            self.table.setItem(idx, 4, it_gender)
            self.table.setItem(idx, 5, it_school)
            self.table.setItem(idx, 6, it_phone)
            self.table.setItem(idx, 7, it_enrolled)
            self.table.setItem(idx, 8, it_st)

        self.lbl_count.setText(f"Hiển thị: {len(filtered)} / {len(self._students)} học sinh")

    def _get_selected_student(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self._students):
            return self._students[row]
        return None

    def _on_add_student(self):
        dlg = AddStudentsToClassDialog(self, class_id=self.class_id, class_name=self.class_info["class_name"])
        if dlg.exec() == QDialog.Accepted:
            self.load_data()

    def _on_transfer_student(self):
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn học sinh cần chuyển lớp.")
            return

        dlg = TransferStudentDialog(
            self,
            student=student,
            current_class_id=self.class_id,
            current_class_name=self.class_info["class_name"],
        )
        if dlg.exec() == QDialog.Accepted:
            self.load_data()

    def _on_remove_student(self):
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn một học sinh trong danh sách.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận cho thôi học lớp",
            f"Bạn có chắc muốn cho học sinh '{student['full_name']}' thôi học ở lớp này?\n\n"
            f"📌 Lưu ý: Hồ sơ học sinh trong trung tâm KHÔNG bị xóa.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            ClassService.remove_student_from_class(self.class_id, student["student_id"])
            QMessageBox.information(self, "Thành công", f"Đã cho học sinh '{student['full_name']}' thôi học lớp này.")
            self.load_data()

    def _on_take_attendance(self):
        dlg = AttendanceDialog(self, class_id=self.class_id, class_name=self.class_info["class_name"])
        dlg.exec()

    def _on_show_history(self):
        dlg = AttendanceHistoryDialog(self, class_id=self.class_id, class_name=self.class_info["class_name"])
        dlg.exec()

    def _show_context_menu(self, pos):
        student = self._get_selected_student()
        if not student:
            return

        menu = QMenu(self)
        act_transfer = menu.addAction("🔄 Chuyển lớp")
        act_remove = menu.addAction("➖ Cho ra khỏi lớp")

        action = menu.exec(QCursor.pos())
        if action == act_transfer:
            self._on_transfer_student()
        elif action == act_remove:
            self._on_remove_student()


class ClassesPage(QWidget):
    """Trang Quản lý Lớp học chính."""

    PAGE_TITLE = "Lớp học"
    PAGE_SUBTITLE = "Quản lý danh sách lớp học, phân lớp và điểm danh"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_classes = []
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        # ── Thanh công cụ (Toolbar) ──
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên lớp, mã lớp, lịch học...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.txt_search, 3)

        self.cbo_grade_filter = QComboBox()
        self.cbo_grade_filter.addItem("Tất cả các khối", 0)
        for g in range(6, 13):
            self.cbo_grade_filter.addItem(f"Khối {g}", g)
        self.cbo_grade_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_grade_filter, 1)

        self.cbo_status_filter = QComboBox()
        self.cbo_status_filter.addItems(["Tất cả trạng thái", "Đang học", "Sắp khai giảng", "Hoàn thành", "Tạm dừng"])
        self.cbo_status_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_status_filter, 1)

        self.btn_add = QPushButton("➕ Thêm lớp mới")
        self.btn_add.setProperty("class", "btn-primary")
        self.btn_add.setCursor(Qt.PointingHandCursor)
        self.btn_add.clicked.connect(self.on_add_class)
        toolbar.addWidget(self.btn_add)

        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setToolTip("Làm mới")
        self.btn_refresh.setProperty("class", "btn-secondary")
        self.btn_refresh.setFixedWidth(40)
        self.btn_refresh.clicked.connect(self.load_data)
        toolbar.addWidget(self.btn_refresh)

        main_layout.addLayout(toolbar)

        # ── Bảng danh sách lớp ──
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "STT", "Mã lớp", "Tên lớp học", "Khối",
            "Lịch học", "Sĩ số (Hiện tại/Tối đa)", "Trạng thái", "Ngày bắt đầu"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.on_manage_class)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)

        main_layout.addWidget(self.table)

        # ── Thanh dưới: Thống kê & Nút thao tác ──
        bottom_layout = QHBoxLayout()

        self.lbl_count = QLabel("Đang tải dữ liệu...")
        self.lbl_count.setStyleSheet("color: #78909c; font-size: 12px; font-weight: bold;")
        bottom_layout.addWidget(self.lbl_count)

        bottom_layout.addStretch()

        self.btn_manage = QPushButton("👁️ Quản lý lớp & Học sinh")
        self.btn_manage.setProperty("class", "btn-primary")
        self.btn_manage.clicked.connect(self.on_manage_class)

        self.btn_att = QPushButton("📋 Điểm danh")
        self.btn_att.setProperty("class", "btn-secondary")
        self.btn_att.clicked.connect(self.on_take_attendance)

        self.btn_edit = QPushButton("✏️ Sửa lớp")
        self.btn_edit.setProperty("class", "btn-secondary")
        self.btn_edit.clicked.connect(self.on_edit_class)

        self.btn_delete = QPushButton("🗑️ Xóa lớp")
        self.btn_delete.setProperty("class", "btn-danger")
        self.btn_delete.clicked.connect(self.on_delete_class)

        bottom_layout.addWidget(self.btn_manage)
        bottom_layout.addWidget(self.btn_att)
        bottom_layout.addWidget(self.btn_edit)
        bottom_layout.addWidget(self.btn_delete)

        main_layout.addLayout(bottom_layout)

    def load_data(self):
        """Nạp dữ liệu lớp từ SQLite và đổ lên bảng."""
        search_txt = self.txt_search.text().strip()
        grade_filter = self.cbo_grade_filter.currentData()
        status_filter = self.cbo_status_filter.currentText()

        self._all_classes = ClassService.get_all_classes(
            search_query=search_txt,
            grade_filter=grade_filter,
            status_filter=status_filter,
        )

        self.table.setRowCount(len(self._all_classes))

        for row_idx, c in enumerate(self._all_classes):
            item_stt = QTableWidgetItem(str(row_idx + 1))
            item_stt.setTextAlignment(Qt.AlignCenter)

            item_code = QTableWidgetItem(c.get("class_code") or f"LH{c['id']:04d}")
            item_code.setTextAlignment(Qt.AlignCenter)
            item_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            item_name = QTableWidgetItem(c.get("class_name") or "")
            item_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            grade_val = c.get("grade_level")
            grade_txt = f"Khối {grade_val}" if grade_val else "---"
            item_grade = QTableWidgetItem(grade_txt)
            item_grade.setTextAlignment(Qt.AlignCenter)

            item_schedule = QTableWidgetItem(c.get("schedule") or "---")

            cur = c.get("current_students", 0)
            max_s = c.get("max_students", 30)
            item_siso = QTableWidgetItem(f"{cur} / {max_s}")
            item_siso.setTextAlignment(Qt.AlignCenter)
            if cur >= max_s:
                item_siso.setForeground(QColor("#c62828"))
            else:
                item_siso.setForeground(QColor("#2e7d32"))

            st = c.get("status") or "Đang học"
            item_status = QTableWidgetItem(st)
            item_status.setTextAlignment(Qt.AlignCenter)
            if st == "Đang học":
                item_status.setForeground(QColor("#2e7d32"))
                item_status.setFont(QFont("Segoe UI", 9, QFont.Bold))
            elif st == "Sắp khai giảng":
                item_status.setForeground(QColor("#1565c0"))
            elif st == "Hoàn thành":
                item_status.setForeground(QColor("#757575"))
            elif st == "Tạm dừng":
                item_status.setForeground(QColor("#ef6c00"))

            start_str = c.get("start_date") or ""
            try:
                d = datetime.strptime(start_str, "%Y-%m-%d")
                start_str = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            item_start = QTableWidgetItem(start_str)
            item_start.setTextAlignment(Qt.AlignCenter)

            self.table.setItem(row_idx, 0, item_stt)
            self.table.setItem(row_idx, 1, item_code)
            self.table.setItem(row_idx, 2, item_name)
            self.table.setItem(row_idx, 3, item_grade)
            self.table.setItem(row_idx, 4, item_schedule)
            self.table.setItem(row_idx, 5, item_siso)
            self.table.setItem(row_idx, 6, item_status)
            self.table.setItem(row_idx, 7, item_start)

        self.lbl_count.setText(f"Tổng số: {len(self._all_classes)} lớp học")

    def on_filter_changed(self):
        self.load_data()

    def _get_selected_class(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self._all_classes):
            return self._all_classes[row]
        return None

    def on_add_class(self):
        dlg = ClassFormDialog(self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                new_id = ClassService.add_class(data)
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"Đã tạo lớp học «{data['class_name']}» thành công!",
                )
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi tạo lớp", str(e))

    def on_edit_class(self):
        cls = self._get_selected_class()
        if not cls:
            QMessageBox.warning(self, "Chưa chọn lớp", "Vui lòng chọn một lớp học trong bảng để chỉnh sửa.")
            return

        dlg = ClassFormDialog(self, class_data=cls)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                ClassService.update_class(cls["id"], data)
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"Đã cập nhật thông tin lớp «{data['class_name']}» thành công!",
                )
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi cập nhật", str(e))

    def on_manage_class(self):
        cls = self._get_selected_class()
        if not cls:
            QMessageBox.warning(self, "Chưa chọn lớp", "Vui lòng chọn một lớp học để quản lý học sinh và xem chi tiết.")
            return

        dlg = ClassDetailDialog(self, class_id=cls["id"])
        dlg.exec()
        self.load_data()

    def on_take_attendance(self):
        cls = self._get_selected_class()
        if not cls:
            QMessageBox.warning(self, "Chưa chọn lớp", "Vui lòng chọn một lớp học để điểm danh.")
            return

        dlg = AttendanceDialog(self, class_id=cls["id"], class_name=cls["class_name"])
        dlg.exec()

    def on_delete_class(self):
        cls = self._get_selected_class()
        if not cls:
            QMessageBox.warning(self, "Chưa chọn lớp", "Vui lòng chọn một lớp học để xóa.")
            return

        cur_students = cls.get("current_students", 0)
        warning_extra = f"\n\nLớp này hiện có {cur_students} học sinh đang học. Các học sinh này sẽ được giữ nguyên hồ sơ cá nhân và chỉ bị hủy phân lớp." if cur_students > 0 else ""

        reply = QMessageBox.question(
            self,
            "Xác nhận xóa lớp học",
            f"Bạn có chắc chắn muốn xóa lớp «{cls['class_name']}» (Mã: {cls.get('class_code')})?{warning_extra}\n\n"
            f"📌 Hồ sơ học sinh trong trung tâm KHÔNG bị ảnh hưởng.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                ClassService.delete_class(cls["id"])
                QMessageBox.information(self, "Đã xóa", f"Đã xóa lớp «{cls['class_name']}» thành công.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi xóa lớp", str(e))
