"""Giao diện Quản lý Học sinh (Students Page).

Bao gồm bảng danh sách, bộ lọc khối lớp, tìm kiếm, form nhập liệu,
xem chi tiết, xuất/nhập file Excel/CSV và tương tác SQLite.
"""

from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QFileDialog, QDialog, QFormLayout,
    QDateEdit, QTextEdit, QFrame, QAbstractItemView, QMenu
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor, QFont, QCursor

from app.services.student_service import StudentService


class StudentFormDialog(QDialog):
    """Biểu mẫu nhập liệu học sinh (dùng cho cả Thêm mới và Sửa)."""

    def __init__(self, parent=None, student_data: dict = None):
        super().__init__(parent)
        self.student_data = student_data
        self.is_edit = student_data is not None
        self.setWindowTitle("Chỉnh sửa thông tin học sinh" if self.is_edit else "Thêm học sinh mới")
        self.setMinimumWidth(680)
        self.setModal(True)
        self._setup_ui()
        if self.is_edit:
            self._fill_data(student_data)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        # Tiêu đề dialog
        title_text = "✏️ Chỉnh sửa thông tin học sinh" if self.is_edit else "➕ Thêm học sinh mới"
        title_label = QLabel(title_text)
        title_label.setObjectName("dialog_title")
        main_layout.addWidget(title_label)

        # Card chứa Form nhập liệu
        card = QFrame()
        card.setProperty("class", "card-panel")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(15, 15, 15, 15)
        card_layout.setSpacing(25)

        # Cột trái
        left_layout = QFormLayout()
        left_layout.setSpacing(10)
        left_layout.setLabelAlignment(Qt.AlignRight)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText("Tự động sinh nếu để trống (HSxxxx)")
        if self.is_edit:
            self.txt_code.setReadOnly(True)
            self.txt_code.setStyleSheet("background-color: #f5f5f5;")

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Nhập họ và tên học sinh (*)")

        self.date_dob = QDateEdit()
        self.date_dob.setCalendarPopup(True)
        self.date_dob.setDisplayFormat("dd/MM/yyyy")
        self.date_dob.setDate(QDate(2012, 1, 1))

        self.cbo_gender = QComboBox()
        self.cbo_gender.addItems(["Nam", "Nữ", "Khác"])

        self.txt_school = QLineEdit()
        self.txt_school.setPlaceholderText("Ví dụ: THCS Nguyễn Du, THPT Lê Quý Đôn")

        self.cbo_grade = QComboBox()
        self.cbo_grade.addItem("Chưa chọn khối", None)
        for g in range(6, 13):
            self.cbo_grade.addItem(f"Khối {g}", g)

        left_layout.addRow("Mã học sinh:", self.txt_code)
        left_layout.addRow("Họ và tên (*):", self.txt_name)
        left_layout.addRow("Ngày sinh:", self.date_dob)
        left_layout.addRow("Giới tính:", self.cbo_gender)
        left_layout.addRow("Trường học:", self.txt_school)
        left_layout.addRow("Khối lớp:", self.cbo_grade)

        # Cột phải
        right_layout = QFormLayout()
        right_layout.setSpacing(10)
        right_layout.setLabelAlignment(Qt.AlignRight)

        self.date_enroll = QDateEdit()
        self.date_enroll.setCalendarPopup(True)
        self.date_enroll.setDisplayFormat("dd/MM/yyyy")
        self.date_enroll.setDate(QDate.currentDate())

        self.cbo_status = QComboBox()
        self.cbo_status.addItems(["Đang học", "Tạm nghỉ", "Đã nghỉ học", "Lưu trữ"])

        self.txt_parent = QLineEdit()
        self.txt_parent.setPlaceholderText("Họ tên bố/mẹ/người giám hộ")

        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("Số điện thoại liên lạc")

        self.txt_address = QLineEdit()
        self.txt_address.setPlaceholderText("Địa chỉ nhà, quận/huyện, tỉnh/thành phố")

        self.txt_notes = QTextEdit()
        self.txt_notes.setPlaceholderText("Ghi chú thêm về học sinh...")
        self.txt_notes.setFixedHeight(65)

        right_layout.addRow("Ngày nhập học:", self.date_enroll)
        right_layout.addRow("Trạng thái:", self.cbo_status)
        right_layout.addRow("Họ tên PH:", self.txt_parent)
        right_layout.addRow("Số điện thoại:", self.txt_phone)
        right_layout.addRow("Địa chỉ:", self.txt_address)
        right_layout.addRow("Ghi chú:", self.txt_notes)

        card_layout.addLayout(left_layout, 1)
        card_layout.addLayout(right_layout, 1)
        main_layout.addWidget(card)

        # Nút bấm hành động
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
        """Điền thông tin hiện tại vào form khi sửa."""
        self.txt_code.setText(data.get("student_code") or "")
        self.txt_name.setText(data.get("full_name") or "")

        dob_str = data.get("date_of_birth")
        if dob_str:
            try:
                d = datetime.strptime(dob_str, "%Y-%m-%d")
                self.date_dob.setDate(QDate(d.year, d.month, d.day))
            except Exception:
                pass

        gender = data.get("gender") or "Nam"
        idx = self.cbo_gender.findText(gender)
        if idx >= 0:
            self.cbo_gender.setCurrentIndex(idx)

        self.txt_school.setText(data.get("school") or "")

        grade = data.get("grade_level")
        if grade:
            for i in range(self.cbo_grade.count()):
                if self.cbo_grade.itemData(i) == grade:
                    self.cbo_grade.setCurrentIndex(i)
                    break

        enroll_str = data.get("enrollment_date")
        if enroll_str:
            try:
                d = datetime.strptime(enroll_str, "%Y-%m-%d")
                self.date_enroll.setDate(QDate(d.year, d.month, d.day))
            except Exception:
                pass

        status = data.get("status") or "Đang học"
        idx = self.cbo_status.findText(status)
        if idx >= 0:
            self.cbo_status.setCurrentIndex(idx)

        self.txt_parent.setText(data.get("parent_name") or "")
        self.txt_phone.setText(data.get("phone") or data.get("parent_phone") or "")
        self.txt_address.setText(data.get("address") or "")
        self.txt_notes.setPlainText(data.get("notes") or "")

    def get_data(self) -> dict:
        """Thu thập dữ liệu từ các trường trên form."""
        dob = self.date_dob.date().toString("yyyy-MM-dd")
        enroll = self.date_enroll.date().toString("yyyy-MM-dd")
        grade = self.cbo_grade.currentData()

        return {
            "student_code": self.txt_code.text().strip(),
            "full_name": self.txt_name.text().strip(),
            "date_of_birth": dob,
            "gender": self.cbo_gender.currentText(),
            "school": self.txt_school.text().strip(),
            "grade_level": grade,
            "enrollment_date": enroll,
            "status": self.cbo_status.currentText(),
            "parent_name": self.txt_parent.text().strip(),
            "phone": self.txt_phone.text().strip(),
            "parent_phone": self.txt_phone.text().strip(),
            "address": self.txt_address.text().strip(),
            "notes": self.txt_notes.toPlainText().strip(),
        }

    def _on_save(self):
        data = self.get_data()
        student_id = self.student_data.get("id") if self.is_edit else None
        errors = StudentService.validate_student(data, student_id=student_id)
        if errors:
            QMessageBox.warning(self, "Thông tin chưa hợp lệ", "\n".join(errors))
            return
        self.accept()


class StudentDetailDialog(QDialog):
    """Cửa sổ hiển thị chi tiết hồ sơ học sinh."""

    def __init__(self, parent=None, student: dict = None):
        super().__init__(parent)
        self.student = student or {}
        self.setWindowTitle(f"Hồ sơ học sinh: {self.student.get('full_name', '')}")
        self.setMinimumWidth(560)
        self.setModal(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(15)

        # Header hồ sơ
        header_frame = QFrame()
        header_frame.setProperty("class", "card-panel")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 12, 15, 12)

        avatar = QLabel("👨‍🎓" if self.student.get("gender") == "Nam" else "👩‍🎓")
        avatar.setStyleSheet("font-size: 38px;")

        info_v = QVBoxLayout()
        name_lbl = QLabel(self.student.get("full_name", ""))
        name_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a237e;")
        code_lbl = QLabel(f"Mã học sinh: {self.student.get('student_code', '---')}  •  Trạng thái: {self.student.get('status', '---')}")
        code_lbl.setStyleSheet("font-size: 12px; color: #546e7a;")
        info_v.addWidget(name_lbl)
        info_v.addWidget(code_lbl)

        header_layout.addWidget(avatar)
        header_layout.addLayout(info_v)
        header_layout.addStretch()
        layout.addWidget(header_frame)

        # Bảng thông tin chi tiết
        body_frame = QFrame()
        body_frame.setProperty("class", "card-panel")
        body_layout = QFormLayout(body_frame)
        body_layout.setContentsMargins(20, 15, 20, 15)
        body_layout.setSpacing(10)
        body_layout.setLabelAlignment(Qt.AlignRight)

        # Định dạng ngày sinh dd/MM/yyyy
        dob_display = self.student.get("date_of_birth") or "---"
        try:
            d = datetime.strptime(dob_display, "%Y-%m-%d")
            dob_display = d.strftime("%d/%m/%Y")
        except Exception:
            pass

        enroll_display = self.student.get("enrollment_date") or "---"
        try:
            d = datetime.strptime(enroll_display, "%Y-%m-%d")
            enroll_display = d.strftime("%d/%m/%Y")
        except Exception:
            pass

        grade_display = f"Khối {self.student.get('grade_level')}" if self.student.get("grade_level") else "Chưa phân khối"

        def make_val(txt):
            lbl = QLabel(str(txt) if txt else "---")
            lbl.setStyleSheet("font-size: 13px; color: #263238;")
            return lbl

        body_layout.addRow("Ngày sinh:", make_val(dob_display))
        body_layout.addRow("Giới tính:", make_val(self.student.get("gender")))
        body_layout.addRow("Trường học:", make_val(self.student.get("school")))
        body_layout.addRow("Khối lớp:", make_val(grade_display))
        body_layout.addRow("Họ tên phụ huynh:", make_val(self.student.get("parent_name")))
        body_layout.addRow("Số điện thoại:", make_val(self.student.get("phone") or self.student.get("parent_phone")))
        body_layout.addRow("Địa chỉ:", make_val(self.student.get("address")))
        body_layout.addRow("Ngày nhập học:", make_val(enroll_display))
        body_layout.addRow("Ghi chú:", make_val(self.student.get("notes")))

        layout.addWidget(body_frame)

        # Nút đóng
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_close = QPushButton("Đóng")
        btn_close.setProperty("class", "btn-secondary")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)


class StudentsPage(QWidget):
    """Trang Quản lý Học sinh chính."""

    PAGE_TITLE = "Học sinh"
    PAGE_SUBTITLE = "Quản lý thông tin và hồ sơ học sinh"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_students = []
        self._setup_ui()
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(15)

        # ── Thanh công cụ phía trên (Toolbar) ──
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        # Ô tìm kiếm
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Tìm theo tên, mã HS, số điện thoại, trường học...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.txt_search, 3)

        # Bộ lọc khối lớp
        self.cbo_grade_filter = QComboBox()
        self.cbo_grade_filter.addItem("Tất cả các khối", 0)
        for g in range(6, 13):
            self.cbo_grade_filter.addItem(f"Khối {g}", g)
        self.cbo_grade_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_grade_filter, 1)

        # Bộ lọc trạng thái
        self.cbo_status_filter = QComboBox()
        self.cbo_status_filter.addItems(["Tất cả trạng thái", "Đang học", "Tạm nghỉ", "Đã nghỉ học", "Lưu trữ"])
        self.cbo_status_filter.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.cbo_status_filter, 1)

        # Nút Thêm học sinh
        self.btn_add = QPushButton("➕ Thêm học sinh")
        self.btn_add.setProperty("class", "btn-primary")
        self.btn_add.setCursor(Qt.PointingHandCursor)
        self.btn_add.clicked.connect(self.on_add_student)
        toolbar.addWidget(self.btn_add)

        # Nút Nhập Excel
        self.btn_import = QPushButton("📥 Nhập Excel")
        self.btn_import.setProperty("class", "btn-secondary")
        self.btn_import.setCursor(Qt.PointingHandCursor)
        self.btn_import.clicked.connect(self.on_import_excel)
        toolbar.addWidget(self.btn_import)

        # Nút Xuất Excel
        self.btn_export = QPushButton("📤 Xuất Excel")
        self.btn_export.setProperty("class", "btn-secondary")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.clicked.connect(self.on_export_excel)
        toolbar.addWidget(self.btn_export)

        # Nút Làm mới
        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setToolTip("Làm mới danh sách")
        self.btn_refresh.setProperty("class", "btn-secondary")
        self.btn_refresh.setFixedWidth(40)
        self.btn_refresh.clicked.connect(self.load_data)
        toolbar.addWidget(self.btn_refresh)

        main_layout.addLayout(toolbar)

        # ── Bảng danh sách học sinh ──
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "STT", "Mã HS", "Họ và tên", "Ngày sinh", "Giới tính",
            "Trường học", "Khối", "Số điện thoại", "Trạng thái", "Ngày nhập học"
        ])

        # Cấu hình hiển thị bảng
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(True)
        self.table.doubleClicked.connect(self.on_view_detail)

        # Context menu chuột phải
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents) # STT
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents) # Mã HS
        header.setSectionResizeMode(2, QHeaderView.Stretch)          # Họ tên
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents) # Ngày sinh
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents) # Giới tính
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents) # Trường
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents) # Khối
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents) # SĐT
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents) # Trạng thái
        header.setSectionResizeMode(9, QHeaderView.ResizeToContents) # Ngày nhập học

        main_layout.addWidget(self.table)

        # ── Thanh dưới: Thống kê & Nút thao tác ──
        bottom_layout = QHBoxLayout()

        self.lbl_count = QLabel("Đang tải dữ liệu...")
        self.lbl_count.setStyleSheet("color: #78909c; font-size: 12px; font-weight: bold;")
        bottom_layout.addWidget(self.lbl_count)

        bottom_layout.addStretch()

        self.btn_view = QPushButton("👁️ Xem chi tiết")
        self.btn_view.setProperty("class", "btn-secondary")
        self.btn_view.clicked.connect(self.on_view_detail)

        self.btn_edit = QPushButton("✏️ Sửa học sinh")
        self.btn_edit.setProperty("class", "btn-secondary")
        self.btn_edit.clicked.connect(self.on_edit_student)

        self.btn_archive = QPushButton("📦 Lưu trữ")
        self.btn_archive.setProperty("class", "btn-secondary")
        self.btn_archive.clicked.connect(self.on_archive_student)

        self.btn_delete = QPushButton("🗑️ Xóa")
        self.btn_delete.setProperty("class", "btn-danger")
        self.btn_delete.clicked.connect(self.on_delete_student)

        bottom_layout.addWidget(self.btn_view)
        bottom_layout.addWidget(self.btn_edit)
        bottom_layout.addWidget(self.btn_archive)
        bottom_layout.addWidget(self.btn_delete)

        main_layout.addLayout(bottom_layout)

    def load_data(self):
        """Tải dữ liệu học sinh từ SQLite và hiển thị lên bảng."""
        search_txt = self.txt_search.text().strip()
        grade_filter = self.cbo_grade_filter.currentData()
        status_filter = self.cbo_status_filter.currentText()

        self._all_students = StudentService.get_all_students(
            search_query=search_txt,
            grade_filter=grade_filter,
            status_filter=status_filter,
        )

        self.table.setRowCount(len(self._all_students))

        for row_idx, s in enumerate(self._all_students):
            # STT
            item_stt = QTableWidgetItem(str(row_idx + 1))
            item_stt.setTextAlignment(Qt.AlignCenter)

            # Mã HS
            item_code = QTableWidgetItem(s.get("student_code") or f"HS{s['id']:04d}")
            item_code.setTextAlignment(Qt.AlignCenter)
            item_code.setFont(QFont("Segoe UI", 9, QFont.Bold))

            # Họ và tên
            item_name = QTableWidgetItem(s.get("full_name") or "")
            item_name.setFont(QFont("Segoe UI", 9, QFont.Bold))

            # Ngày sinh dd/MM/yyyy
            dob = s.get("date_of_birth") or ""
            try:
                d = datetime.strptime(dob, "%Y-%m-%d")
                dob = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            item_dob = QTableWidgetItem(dob)
            item_dob.setTextAlignment(Qt.AlignCenter)

            # Giới tính
            item_gender = QTableWidgetItem(s.get("gender") or "")
            item_gender.setTextAlignment(Qt.AlignCenter)

            # Trường học
            item_school = QTableWidgetItem(s.get("school") or "")

            # Khối lớp
            grade_val = s.get("grade_level")
            grade_txt = f"Khối {grade_val}" if grade_val else "---"
            item_grade = QTableWidgetItem(grade_txt)
            item_grade.setTextAlignment(Qt.AlignCenter)

            # Số điện thoại
            phone_txt = s.get("phone") or s.get("parent_phone") or ""
            item_phone = QTableWidgetItem(phone_txt)
            item_phone.setTextAlignment(Qt.AlignCenter)

            # Trạng thái
            status_txt = s.get("status") or "Đang học"
            item_status = QTableWidgetItem(status_txt)
            item_status.setTextAlignment(Qt.AlignCenter)

            # Màu sắc theo trạng thái
            if status_txt == "Đang học":
                item_status.setForeground(QColor("#2e7d32"))
                item_status.setFont(QFont("Segoe UI", 9, QFont.Bold))
            elif status_txt == "Tạm nghỉ":
                item_status.setForeground(QColor("#ef6c00"))
            elif status_txt == "Đã nghỉ học":
                item_status.setForeground(QColor("#c62828"))
            elif status_txt == "Lưu trữ":
                item_status.setForeground(QColor("#757575"))

            # Ngày nhập học
            enroll = s.get("enrollment_date") or ""
            try:
                d = datetime.strptime(enroll, "%Y-%m-%d")
                enroll = d.strftime("%d/%m/%Y")
            except Exception:
                pass
            item_enroll = QTableWidgetItem(enroll)
            item_enroll.setTextAlignment(Qt.AlignCenter)

            self.table.setItem(row_idx, 0, item_stt)
            self.table.setItem(row_idx, 1, item_code)
            self.table.setItem(row_idx, 2, item_name)
            self.table.setItem(row_idx, 3, item_dob)
            self.table.setItem(row_idx, 4, item_gender)
            self.table.setItem(row_idx, 5, item_school)
            self.table.setItem(row_idx, 6, item_grade)
            self.table.setItem(row_idx, 7, item_phone)
            self.table.setItem(row_idx, 8, item_status)
            self.table.setItem(row_idx, 9, item_enroll)

        self.lbl_count.setText(f"Tổng số: {len(self._all_students)} học sinh")

    def on_filter_changed(self):
        """Xử lý khi tìm kiếm hoặc đổi bộ lọc."""
        self.load_data()

    def _get_selected_student(self) -> dict:
        """Lấy thông tin học sinh ở dòng đang được chọn."""
        row = self.table.currentRow()
        if row >= 0 and row < len(self._all_students):
            return self._all_students[row]
        return None

    def on_add_student(self):
        """Mở dialog thêm học sinh mới."""
        dialog = StudentFormDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            try:
                new_id = StudentService.add_student(data)
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"Đã thêm học sinh '{data['full_name']}' thành công vào hệ thống!",
                )
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi thêm học sinh", str(e))

    def on_edit_student(self):
        """Mở dialog sửa thông tin học sinh."""
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn một học sinh trong bảng để chỉnh sửa.")
            return

        dialog = StudentFormDialog(self, student_data=student)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            try:
                StudentService.update_student(student["id"], data)
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"Đã cập nhật thông tin học sinh '{data['full_name']}' thành công!",
                )
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi cập nhật", str(e))

    def on_view_detail(self):
        """Mở popup xem hồ sơ chi tiết học sinh."""
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn một học sinh trong bảng để xem chi tiết.")
            return

        dialog = StudentDetailDialog(self, student=student)
        dialog.exec()

    def on_archive_student(self):
        """Chuyển trạng thái học sinh sang Lưu trữ."""
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn một học sinh để lưu trữ.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận lưu trữ",
            f"Bạn có muốn chuyển học sinh '{student['full_name']}' sang trạng thái 'Lưu trữ' không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                StudentService.archive_student(student["id"], status="Lưu trữ")
                QMessageBox.information(self, "Thành công", "Đã lưu trữ học sinh thành công!")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi lưu trữ", str(e))

    def on_delete_student(self):
        """Xóa vĩnh viễn học sinh."""
        student = self._get_selected_student()
        if not student:
            QMessageBox.warning(self, "Chưa chọn học sinh", "Vui lòng chọn một học sinh trong bảng để xóa.")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận xóa học sinh",
            f"Bạn có chắc chắn muốn XÓA VĨNH VIỄN học sinh '{student['full_name']}' (Mã: {student.get('student_code')})?\n\n"
            f"Hành động này sẽ xóa dữ liệu và không thể hoàn tác!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                StudentService.delete_student(student["id"])
                QMessageBox.information(self, "Đã xóa", f"Đã xóa học sinh '{student['full_name']}' khỏi cơ sở dữ liệu.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi xóa học sinh", str(e))

    def on_export_excel(self):
        """Xuất danh sách học sinh ra file Excel hoặc CSV."""
        if not self._all_students:
            QMessageBox.warning(self, "Không có dữ liệu", "Danh sách hiện tại không có học sinh nào để xuất.")
            return

        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"Danh_sach_hoc_sinh_{now_str}.xlsx"

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Xuất danh sách học sinh",
            default_name,
            "Excel Files (*.xlsx);;CSV Files (*.csv)",
        )
        if not filepath:
            return

        success, msg = StudentService.export_to_excel(filepath, self._all_students)
        if success:
            QMessageBox.information(self, "Xuất file thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi xuất file", msg)

    def on_import_excel(self):
        """Nhập danh sách học sinh từ file Excel hoặc CSV."""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Nhập danh sách học sinh",
            "",
            "Excel / CSV Files (*.xlsx *.csv);;Excel Files (*.xlsx);;CSV Files (*.csv)",
        )
        if not filepath:
            return

        res = StudentService.import_from_excel(filepath)
        total = res["total"]
        success = res["success"]
        errors = res["errors"]

        msg = f"Đã nhập thành công {success}/{total} học sinh."
        if errors:
            msg += f"\n\nCó {len(errors)} thông báo lỗi/bỏ qua:\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                msg += f"\n... và {len(errors) - 5} thông báo khác."

        if success > 0:
            QMessageBox.information(self, "Kết quả nhập file", msg)
            self.load_data()
        else:
            QMessageBox.warning(self, "Kết quả nhập file", msg)

    def _show_context_menu(self, pos):
        """Hiển thị menu ngữ cảnh khi click chuột phải vào hàng."""
        student = self._get_selected_student()
        if not student:
            return

        menu = QMenu(self)
        action_view = menu.addAction("👁️ Xem chi tiết")
        action_edit = menu.addAction("✏️ Sửa thông tin")
        menu.addSeparator()

        status_menu = menu.addMenu("🔄 Đổi trạng thái")
        action_st_active = status_menu.addAction("Đang học")
        action_st_leave = status_menu.addAction("Tạm nghỉ")
        action_st_drop = status_menu.addAction("Đã nghỉ học")
        action_st_archive = status_menu.addAction("Lưu trữ")

        menu.addSeparator()
        action_delete = menu.addAction("🗑️ Xóa vĩnh viễn")

        action = menu.exec(QCursor.pos())
        if action == action_view:
            self.on_view_detail()
        elif action == action_edit:
            self.on_edit_student()
        elif action == action_delete:
            self.on_delete_student()
        elif action in [action_st_active, action_st_leave, action_st_drop, action_st_archive]:
            new_st = action.text()
            StudentService.archive_student(student["id"], status=new_st)
            self.load_data()
