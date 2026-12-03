"""Giao diện Phân hệ Báo cáo & Phân tích Kết quả Học tập (Reports Page).

Bao gồm:
- Báo cáo điểm từng học sinh & từng lớp học
- Thống kê kết quả từng bài kiểm tra và phân tích câu hỏi khó/thường sai
- Biểu đồ tiến bộ theo thời gian (Grade Trendline)
- Thống kê chuyên cần và liên hệ kết quả học tập
- Phân tích 5 kỹ năng (Grammar, Vocabulary, Reading, Listening, Writing)
- Phát hiện các nhóm kiến thức học sinh hay làm sai
- Trang hồ sơ học tập tổng hợp (Học bạ điện tử cá nhân)
- Xuất báo cáo sang Excel (.xlsx) và PDF
"""

import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QFrame, QTabWidget, QGridLayout,
    QProgressBar, QScrollArea, QFileDialog, QDateEdit
)
from PySide6.QtCore import Qt, QDate, QRectF, QPointF, QUrl
from PySide6.QtGui import (
    QColor, QFont, QCursor, QPainter, QPen, QBrush,
    QDesktopServices, QPainterPath
)

from app.services.report_service import ReportService, SKILL_KEYS
from app.services.class_service import ClassService
from app.services.student_service import StudentService
from app.services.exam_service import ExamService


# ────────────────────────────────────────────────────────────
# WIDGET BIỂU ĐỒ TIẾN BỘ ĐIỂM SỐ THEO THỜI GIAN (QPAINTER)
# ────────────────────────────────────────────────────────────

class GradeTrendChartWidget(QWidget):
    """Biểu đồ đường biểu diễn tiến trình điểm số qua các bài kiểm tra."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.trend_data = []
        self.setMinimumHeight(240)
        self.setStyleSheet("background-color: white; border: 1px solid #e2e8f0; border-radius: 8px;")

    def set_data(self, data: list[dict]):
        self.trend_data = data or []
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        margin_left = 55
        margin_right = 35
        margin_top = 35
        margin_bottom = 50

        # Nền
        painter.fillRect(0, 0, w, h, QColor("#ffffff"))

        if not self.trend_data:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
            painter.drawText(self.rect(), Qt.AlignCenter, "Chưa có đủ dữ liệu điểm bài thi để vẽ biểu đồ tiến độ")
            return

        chart_w = w - margin_left - margin_right
        chart_h = h - margin_top - margin_bottom

        # Trục Y: từ 0 đến 10 điểm
        painter.setFont(QFont("Segoe UI", 9))
        for score_level in [0, 2.5, 5.0, 7.5, 10.0]:
            y = margin_top + chart_h - (score_level / 10.0 * chart_h)
            # Đường lưới ngang
            painter.setPen(QPen(QColor("#f1f5f9"), 1, Qt.DashLine))
            painter.drawLine(margin_left, int(y), w - margin_right, int(y))
            # Nhãn số
            painter.setPen(QColor("#64748b"))
            painter.drawText(10, int(y + 4), f"{score_level:g}đ")

        # Đường tham chiếu 5.0đ (Đạt) và 8.0đ (Giỏi)
        y_pass = margin_top + chart_h - (5.0 / 10.0 * chart_h)
        painter.setPen(QPen(QColor("#fed7aa"), 1, Qt.DotLine))
        painter.drawLine(margin_left, int(y_pass), w - margin_right, int(y_pass))

        # Điểm tọa độ
        points = []
        n = len(self.trend_data)
        dx = chart_w / max(1, n - 1) if n > 1 else chart_w / 2

        for idx, item in enumerate(self.trend_data):
            sc = item.get("score_on_10", 0.0)
            sc = max(0.0, min(10.0, sc))
            px = margin_left + (idx * dx if n > 1 else chart_w / 2)
            py = margin_top + chart_h - (sc / 10.0 * chart_h)
            points.append((px, py, item))

        # Vẽ dải gradient dưới đường biểu đồ
        if len(points) >= 2:
            path_fill = QPainterPath()
            path_fill.moveTo(points[0][0], margin_top + chart_h)
            for px, py, _ in points:
                path_fill.lineTo(px, py)
            path_fill.lineTo(points[-1][0], margin_top + chart_h)
            path_fill.closeSubpath()

            grad_color = QColor(56, 189, 248, 40)
            painter.fillPath(path_fill, QBrush(grad_color))

            # Vẽ đường nối chính
            painter.setPen(QPen(QColor("#0288d1"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for i in range(len(points) - 1):
                painter.drawLine(QPointF(points[i][0], points[i][1]), QPointF(points[i+1][0], points[i+1][1]))

        # Vẽ từng điểm mốc & nhãn
        for px, py, item in points:
            # Điểm tròn
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.setBrush(QBrush(QColor("#1a237e")))
            painter.drawEllipse(QPointF(px, py), 5.5, 5.5)

            # Giá trị điểm trên đầu
            sc_val = item.get("score_on_10", 0.0)
            painter.setPen(QColor("#1a237e"))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(QRectF(px - 25, py - 22, 50, 18), Qt.AlignCenter, f"{sc_val:g}")

            # Nhãn ngày / tên bài thi ở dưới
            title_text = item.get("title", "")
            if len(title_text) > 12:
                title_text = title_text[:12] + "..."
            date_text = item.get("date", "")
            painter.setPen(QColor("#64748b"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(QRectF(px - 45, margin_top + chart_h + 8, 90, 18), Qt.AlignCenter, title_text)
            painter.drawText(QRectF(px - 45, margin_top + chart_h + 24, 90, 18), Qt.AlignCenter, date_text)


# ────────────────────────────────────────────────────────────
# TRANG CHÍNH: BÁO CÁO & PHÂN TÍCH (REPORTS PAGE)
# ────────────────────────────────────────────────────────────

class ReportsPage(QWidget):
    """Trang Báo cáo & Phân tích Kết quả Học tập chuyên sâu."""

    PAGE_TITLE = "Báo cáo"
    PAGE_SUBTITLE = "Phân tích điểm số học sinh & lớp học • Biểu đồ tiến độ • Đánh giá 5 kỹ năng • Học bạ điện tử"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_data()

    def load_data(self):
        self._load_classes()
        self._load_students()
        self._load_exams()
        self._on_filter_changed()

    def refresh(self):
        self.load_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 20, 25, 20)
        main_layout.setSpacing(14)

        # ── Header ──
        header_box = QHBoxLayout()
        header_left = QVBoxLayout()
        header_left.setSpacing(2)

        lbl_title = QLabel("BÁO CÁO & PHÂN TÍCH HỌC TẬP")
        lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1a237e;")
        lbl_sub = QLabel(self.PAGE_SUBTITLE)
        lbl_sub.setStyleSheet("font-size: 12px; color: #666;")

        header_left.addWidget(lbl_title)
        header_left.addWidget(lbl_sub)
        header_box.addLayout(header_left)
        header_box.addStretch()

        self.lbl_quick_summary = QLabel("Đang cập nhật chỉ số...")
        self.lbl_quick_summary.setStyleSheet("""
            background: white;
            border: 1px solid #c5cae9;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #1a237e;
            font-weight: bold;
        """)
        header_box.addWidget(self.lbl_quick_summary)
        main_layout.addLayout(header_box)

        # ── Bộ lọc Đa năng ──
        filter_card = QFrame()
        filter_card.setStyleSheet("QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 6px; padding: 10px; }")
        fl = QHBoxLayout(filter_card)
        fl.setContentsMargins(10, 6, 10, 6)
        fl.setSpacing(10)

        fl.addWidget(QLabel("Lớp học:"))
        self.cbo_class = QComboBox()
        self.cbo_class.setMinimumWidth(160)
        self.cbo_class.currentIndexChanged.connect(self._on_class_changed)
        fl.addWidget(self.cbo_class)

        fl.addWidget(QLabel("Học sinh:"))
        self.cbo_student = QComboBox()
        self.cbo_student.setMinimumWidth(180)
        self.cbo_student.currentIndexChanged.connect(self._on_filter_changed)
        fl.addWidget(self.cbo_student)

        fl.addWidget(QLabel("Từ ngày:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-3))
        fl.addWidget(self.date_from)

        fl.addWidget(QLabel("Đến ngày:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        fl.addWidget(self.date_to)

        btn_apply = QPushButton("🔍 Xem báo cáo")
        btn_apply.setStyleSheet("background: #1a237e; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;")
        btn_apply.clicked.connect(self._on_filter_changed)
        fl.addWidget(btn_apply)

        fl.addStretch()

        btn_exp_excel = QPushButton("📥 Xuất Excel")
        btn_exp_excel.setStyleSheet("background: #2e7d32; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;")
        btn_exp_excel.clicked.connect(self._on_export_excel)
        fl.addWidget(btn_exp_excel)

        btn_exp_pdf = QPushButton("📄 Xuất Học bạ PDF")
        btn_exp_pdf.setStyleSheet("background: #0288d1; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;")
        btn_exp_pdf.clicked.connect(self._on_export_student_pdf)
        fl.addWidget(btn_exp_pdf)

        main_layout.addWidget(filter_card)

        # ── Các Tab Báo Cáo ──
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 10px 18px;
                font-weight: bold;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                color: #1a237e;
                border-bottom: 2px solid #1a237e;
            }
        """)

        # Tab 1: Báo cáo Lớp học
        self.tab_class = self._build_class_report_tab()
        self.tabs.addTab(self.tab_class, "🏫 1. Báo cáo Điểm Lớp học")

        # Tab 2: Hồ sơ Học tập Cá nhân (Học bạ điện tử)
        self.tab_student = self._build_student_profile_tab()
        self.tabs.addTab(self.tab_student, "👤 2. Học bạ & Đánh giá Cá nhân")

        # Tab 3: Biểu đồ Tiến bộ Học tập
        self.tab_trend = self._build_trend_tab()
        self.tabs.addTab(self.tab_trend, "📈 3. Biểu đồ Tiến bộ")

        # Tab 4: Thống kê Chi tiết Bài kiểm tra & Phân tích câu hỏi
        self.tab_exam = self._build_exam_stat_tab()
        self.tabs.addTab(self.tab_exam, "📝 4. Thống kê Bài kiểm tra")

        # Tab 5: Chuyên cần
        self.tab_attendance = self._build_attendance_tab()
        self.tabs.addTab(self.tab_attendance, "📅 5. Thống kê Chuyên cần")

        main_layout.addWidget(self.tabs)

    # ────────────────────────────────────────────────────────────
    # BUILD TABS UI
    # ────────────────────────────────────────────────────────────

    def _build_class_report_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Metrics cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(10)

        self.card_cls_avg = self._create_metric_card("ĐIỂM TRUNG BÌNH LỚP", "—", "#1a237e")
        self.card_cls_pass = self._create_metric_card("TỈ LỆ ĐẠT (≥ 5.0đ)", "—", "#2e7d32")
        self.card_cls_good = self._create_metric_card("TỈ LỆ GIỎI (≥ 8.0đ)", "—", "#0288d1")
        self.card_cls_total = self._create_metric_card("SĨ SỐ HỌC SINH", "—", "#673ab7")

        cards_layout.addWidget(self.card_cls_avg)
        cards_layout.addWidget(self.card_cls_pass)
        cards_layout.addWidget(self.card_cls_good)
        cards_layout.addWidget(self.card_cls_total)
        layout.addLayout(cards_layout)

        # Bảng điểm học sinh trong lớp
        self.table_class_students = QTableWidget()
        self.table_class_students.setColumnCount(9)
        self.table_class_students.setHorizontalHeaderLabels([
            "Hạng", "Mã HS", "Họ và tên", "Số bài thi",
            "Điểm TB", "Điểm Max", "Điểm Min", "Chuyên cần", "Xếp loại học lực"
        ])
        self.table_class_students.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_class_students.verticalHeader().setVisible(False)
        self.table_class_students.setAlternatingRowColors(True)

        h = self.table_class_students.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(8, QHeaderView.ResizeToContents)

        layout.addWidget(self.table_class_students)
        return tab

    def _build_student_profile_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Thông tin tổng quan học sinh
        self.frame_stu_summary = QFrame()
        self.frame_stu_summary.setStyleSheet("background: white; border: 1px solid #c5cae9; border-radius: 8px; padding: 12px;")
        self.layout_stu_info = QGridLayout(self.frame_stu_summary)
        layout.addWidget(self.frame_stu_summary)

        # Hàng 2 cột: Cột trái đánh giá 5 Kỹ năng, Cột phải là Lỗ hổng kiến thức & Nhận xét GV
        cols_box = QHBoxLayout()
        cols_box.setSpacing(12)

        # Cột trái: Kỹ năng
        card_skills = QFrame()
        card_skills.setStyleSheet("background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px;")
        self.layout_skills = QVBoxLayout(card_skills)
        lbl_sk_t = QLabel("🎯 ĐÁNH GIÁ 5 KỸ NĂNG CHÍNH")
        lbl_sk_t.setStyleSheet("font-weight: bold; color: #1a237e; font-size: 13px;")
        self.layout_skills.addWidget(lbl_sk_t)
        cols_box.addWidget(card_skills, 1)

        # Cột phải: Lỗ hổng & Nhận xét GV
        card_weak = QFrame()
        card_weak.setStyleSheet("background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px;")
        self.layout_weakness = QVBoxLayout(card_weak)
        lbl_wk_t = QLabel("⚠️ NHÓM KIẾN THỨC HAY LÀM SAI & NHẬN XÉT GIÁO VIÊN")
        lbl_wk_t.setStyleSheet("font-weight: bold; color: #c62828; font-size: 13px;")
        self.layout_weakness.addWidget(lbl_wk_t)
        cols_box.addWidget(card_weak, 1)

        layout.addLayout(cols_box)

        # Bảng lịch sử các bài kiểm tra thực tế
        lbl_hist = QLabel("📋 LỊCH SỬ CÁC BÀI KIỂM TRA THỰC TẾ & NHẬN XÉT CHI TIẾT:")
        lbl_hist.setStyleSheet("font-weight: bold; color: #1a237e; margin-top: 6px;")
        layout.addWidget(lbl_hist)

        self.table_student_exams = QTableWidget()
        self.table_student_exams.setColumnCount(7)
        self.table_student_exams.setHorizontalHeaderLabels([
            "Ngày thi", "Bài kiểm tra", "Loại đề", "Điểm gốc", "Quy đổi hệ 10", "Điểm TN / Tự luận", "Nhận xét của giáo viên"
        ])
        self.table_student_exams.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_student_exams.verticalHeader().setVisible(False)
        self.table_student_exams.setAlternatingRowColors(True)

        he = self.table_student_exams.horizontalHeader()
        he.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        he.setSectionResizeMode(6, QHeaderView.Stretch)

        layout.addWidget(self.table_student_exams)
        return tab

    def _build_trend_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        lbl_desc = QLabel("Biểu đồ đường biểu diễn sự tiến bộ của học sinh qua các bài kiểm tra (thang điểm 10):")
        lbl_desc.setStyleSheet("color: #64748b; font-size: 13px;")
        layout.addWidget(lbl_desc)

        self.trend_chart = GradeTrendChartWidget()
        layout.addWidget(self.trend_chart)

        self.lbl_trend_analysis = QLabel("Đang tính toán phân tích tiến độ...")
        self.lbl_trend_analysis.setStyleSheet("background: #f8fafc; border: 1px solid #cbd5e1; padding: 12px; border-radius: 6px; font-size: 13px;")
        layout.addWidget(self.lbl_trend_analysis)
        layout.addStretch()

        return tab

    def _build_exam_stat_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        top_e = QHBoxLayout()
        top_e.addWidget(QLabel("Chọn bài kiểm tra cần phân tích:"))
        self.cbo_exam_select = QComboBox()
        self.cbo_exam_select.setMinimumWidth(320)
        self.cbo_exam_select.currentIndexChanged.connect(self._on_exam_stat_selected)
        top_e.addWidget(self.cbo_exam_select)
        top_e.addStretch()
        layout.addLayout(top_e)

        # Thống kê nhanh bài thi
        self.lbl_exam_metrics = QLabel("Chưa chọn bài kiểm tra")
        self.lbl_exam_metrics.setStyleSheet("background: white; border: 1px solid #e2e8f0; padding: 10px; border-radius: 6px; font-weight: bold; color: #1a237e;")
        layout.addWidget(self.lbl_exam_metrics)

        # Bảng phân tích từng câu hỏi (Item Difficulty Analysis)
        lbl_item_t = QLabel("📊 PHÂN TÍCH TỪNG CÂU HỎI TRONG ĐỀ (ĐỘ KHÓ & TỈ LỆ LÀM ĐÚNG TOÀN LỚP):")
        lbl_item_t.setStyleSheet("font-weight: bold; color: #1a237e; margin-top: 6px;")
        layout.addWidget(lbl_item_t)

        self.table_item_analysis = QTableWidget()
        self.table_item_analysis.setColumnCount(8)
        self.table_item_analysis.setHorizontalHeaderLabels([
            "Câu", "Mã CH", "Nội dung câu hỏi", "Kỹ năng", "Đáp án", "Số HS làm", "Làm đúng", "Đánh giá & Lưu ý"
        ])
        self.table_item_analysis.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_item_analysis.verticalHeader().setVisible(False)
        self.table_item_analysis.setAlternatingRowColors(True)

        hi = self.table_item_analysis.horizontalHeader()
        hi.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(2, QHeaderView.Stretch)
        hi.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        hi.setSectionResizeMode(7, QHeaderView.ResizeToContents)

        layout.addWidget(self.table_item_analysis)
        return tab

    def _build_attendance_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        self.lbl_att_metrics = QLabel("Thống kê chuyên cần")
        self.lbl_att_metrics.setStyleSheet("background: white; border: 1px solid #e2e8f0; padding: 10px; border-radius: 6px; font-weight: bold; color: #1a237e;")
        layout.addWidget(self.lbl_att_metrics)

        self.table_att_records = QTableWidget()
        self.table_att_records.setColumnCount(6)
        self.table_att_records.setHorizontalHeaderLabels(["Ngày học", "Mã HS", "Họ và tên", "Lớp học", "Trạng thái", "Ghi chú"])
        self.table_att_records.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_att_records.verticalHeader().setVisible(False)
        self.table_att_records.setAlternatingRowColors(True)

        ha = self.table_att_records.horizontalHeader()
        ha.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ha.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        ha.setSectionResizeMode(2, QHeaderView.Stretch)
        ha.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        ha.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        ha.setSectionResizeMode(5, QHeaderView.Stretch)

        layout.addWidget(self.table_att_records)
        return tab

    def _create_metric_card(self, title: str, val: str, color: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border: 1px solid #e2e8f0;
                border-top: 4px solid {color};
                border-radius: 6px;
                padding: 10px;
            }}
        """)
        v = QVBoxLayout(card)
        v.setSpacing(4)
        t = QLabel(title)
        t.setStyleSheet("font-size: 11px; font-weight: bold; color: #64748b;")
        v.addWidget(t)
        num = QLabel(val)
        num.setObjectName("metric_val")
        num.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {color};")
        v.addWidget(num)
        return card

    def _set_card_val(self, card: QFrame, val: str):
        lbl = card.findChild(QLabel, "metric_val")
        if lbl:
            lbl.setText(val)

    # ────────────────────────────────────────────────────────────
    # TẢI DỮ LIỆU & BỘ LỌC
    # ────────────────────────────────────────────────────────────

    def _load_classes(self):
        self.cbo_class.clear()
        self.cbo_class.addItem("— Tất cả lớp học —", None)
        classes = ClassService.get_all_classes()
        for c in classes:
            self.cbo_class.addItem(f"{c.get('class_name')} ({c.get('class_code')})", c["id"])

    def _load_students(self):
        self.cbo_student.clear()
        self.cbo_student.addItem("— Tất cả học sinh —", None)
        cid = self.cbo_class.currentData()
        if cid:
            students = ClassService.get_students_in_class(cid)
            for s in students:
                self.cbo_student.addItem(f"{s.get('full_name')} ({s.get('student_code')})", s.get("student_id") or s["id"])
        else:
            students = StudentService.get_all_students()
            for s in students:
                self.cbo_student.addItem(f"{s.get('full_name')} ({s.get('student_code')})", s["id"])

    def _load_exams(self):
        self.cbo_exam_select.clear()
        exams = ExamService.get_all_exams()
        for e in exams:
            self.cbo_exam_select.addItem(f"{e.get('exam_code')} - {e.get('title')}", e["id"])

    def _on_class_changed(self):
        self._load_students()
        self._on_filter_changed()

    def _on_filter_changed(self):
        cid = self.cbo_class.currentData()
        sid = self.cbo_student.currentData()
        d_from = self.date_from.date().toString("yyyy-MM-dd")
        d_to = self.date_to.date().toString("yyyy-MM-dd")

        # Cập nhật Tab 1: Lớp học
        if cid:
            self._update_class_report(cid, d_from, d_to)
        else:
            first_cls = self.cbo_class.itemData(1)
            if first_cls:
                self._update_class_report(first_cls, d_from, d_to)
            else:
                self._clear_class_report()

        # Cập nhật Tab 2 & 3: Học sinh
        if sid:
            self._update_student_profile(sid, d_from, d_to)
        else:
            first_stu = self.cbo_student.itemData(1)
            if first_stu:
                self._update_student_profile(first_stu, d_from, d_to)
            else:
                self._clear_student_profile()

        # Cập nhật Tab 4: Bài kiểm tra
        self._on_exam_stat_selected()

        # Cập nhật Tab 5: Chuyên cần
        self._update_attendance_report(cid, sid, d_from, d_to)

    def _clear_class_report(self):
        self._set_card_val(self.card_cls_avg, "—")
        self._set_card_val(self.card_cls_pass, "—")
        self._set_card_val(self.card_cls_good, "—")
        self._set_card_val(self.card_cls_total, "0")
        self.table_class_students.setRowCount(0)
        self.lbl_quick_summary.setText("Chưa có dữ liệu lớp học")

    def _update_class_report(self, class_id: int, from_date: str, to_date: str):
        data = ReportService.get_class_grade_report(class_id, from_date, to_date)
        if not data:
            self._clear_class_report()
            return

        avg_str = f"{data['class_average']:.2f}đ" if data['class_average'] is not None else "—"
        self._set_card_val(self.card_cls_avg, avg_str)
        self._set_card_val(self.card_cls_pass, f"{data['pass_rate']}%")
        self._set_card_val(self.card_cls_good, f"{data['excellent_rate']}%")
        self._set_card_val(self.card_cls_total, str(data['total_students']))

        self.table_class_students.setRowCount(len(data["student_rows"]))
        for r_idx, s in enumerate(data["student_rows"]):
            it_rank = QTableWidgetItem(str(r_idx + 1))
            it_rank.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 0, it_rank)

            it_code = QTableWidgetItem(s["student_code"])
            it_code.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 1, it_code)

            it_name = QTableWidgetItem(s["full_name"])
            it_name.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_class_students.setItem(r_idx, 2, it_name)

            it_cnt = QTableWidgetItem(f"{s['exam_count']} bài")
            it_cnt.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 3, it_cnt)

            avg_val = f"{s['average_score']:.2f}đ" if s['average_score'] is not None else "—"
            it_avg = QTableWidgetItem(avg_val)
            it_avg.setTextAlignment(Qt.AlignCenter)
            it_avg.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_avg.setForeground(QColor("#1a237e"))
            self.table_class_students.setItem(r_idx, 4, it_avg)

            max_val = f"{s['highest_score']:.2f}đ" if s['highest_score'] is not None else "—"
            it_max = QTableWidgetItem(max_val)
            it_max.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 5, it_max)

            min_val = f"{s['lowest_score']:.2f}đ" if s['lowest_score'] is not None else "—"
            it_min = QTableWidgetItem(min_val)
            it_min.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 6, it_min)

            att_val = f"{s['attendance_rate']}%" if s['attendance_rate'] is not None else "—"
            it_att = QTableWidgetItem(att_val)
            it_att.setTextAlignment(Qt.AlignCenter)
            self.table_class_students.setItem(r_idx, 7, it_att)

            it_rk = QTableWidgetItem(s["academic_rank"])
            it_rk.setTextAlignment(Qt.AlignCenter)
            if s["academic_rank"] in ["Xuất sắc", "Giỏi"]:
                it_rk.setForeground(QColor("#2e7d32"))
            elif s["academic_rank"] == "Yếu":
                it_rk.setForeground(QColor("#c62828"))
            self.table_class_students.setItem(r_idx, 8, it_rk)

        self.lbl_quick_summary.setText(f"Lớp: {data['class_info'].get('class_name')} | Điểm TB: {avg_str} | Đạt: {data['pass_rate']}%")

    def _clear_student_profile(self):
        while self.layout_stu_info.count():
            item = self.layout_stu_info.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self.table_student_exams.setRowCount(0)
        self.trend_chart.set_data([])

    def _update_student_profile(self, student_id: int, from_date: str, to_date: str):
        profile = ReportService.get_comprehensive_student_profile(student_id)
        if not profile:
            self._clear_student_profile()
            return

        stu = profile["student"]
        g_sum = profile["grade_summary"]
        att = profile["attendance"]

        # Cập nhật thông tin tóm tắt
        while self.layout_stu_info.count():
            item = self.layout_stu_info.takeAt(0)
            if item.widget(): item.widget().deleteLater()

        self.layout_stu_info.addWidget(QLabel(f"<b>Họ và tên:</b> {stu.get('full_name')} ({stu.get('student_code')})"), 0, 0)
        self.layout_stu_info.addWidget(QLabel(f"<b>Khối lớp:</b> Lớp {stu.get('grade_level') or '—'}  |  <b>Trường:</b> {stu.get('school') or '—'}"), 0, 1)

        avg_str = f"{g_sum['average_score']:.2f}đ" if g_sum['average_score'] is not None else "Chưa có điểm"
        self.layout_stu_info.addWidget(QLabel(f"<b>Điểm trung bình thực tế:</b> <span style='color: #1a237e; font-size: 13px; font-weight: bold;'>{avg_str}</span>"), 1, 0)
        self.layout_stu_info.addWidget(QLabel(f"<b>Học lực:</b> <span style='color: #2e7d32; font-weight: bold;'>{g_sum['academic_rank']}</span> (Thứ hạng: {g_sum['class_rank']})"), 1, 1)

        att_str = f"{att['attendance_rate']}% ({att['present_count']}/{att['total_sessions']} buổi)" if att['attendance_rate'] is not None else "Chưa điểm danh"
        self.layout_stu_info.addWidget(QLabel(f"<b>Chuyên cần:</b> {att_str}"), 2, 0)
        self.layout_stu_info.addWidget(QLabel(f"<b>Tổng số bài kiểm tra đã làm:</b> {g_sum['total_exams']} bài"), 2, 1)

        # Cập nhật Cột Kỹ năng
        while self.layout_skills.count() > 1:
            item = self.layout_skills.takeAt(1)
            if item.widget(): item.widget().deleteLater()

        for sk, info in profile.get("skills", {}).items():
            row_sk = QHBoxLayout()
            row_sk.addWidget(QLabel(f"<b>{sk}:</b>"))
            pbar = QProgressBar()
            pbar.setFixedHeight(14)
            pbar.setTextVisible(True)
            if info["accuracy_rate"] is not None:
                pbar.setValue(int(info["accuracy_rate"]))
                pbar.setFormat(f"{info['accuracy_rate']}% ({info['question_count']} câu)")
                if info["accuracy_rate"] >= 80:
                    pbar.setStyleSheet("QProgressBar::chunk { background-color: #2e7d32; }")
                elif info["accuracy_rate"] >= 50:
                    pbar.setStyleSheet("QProgressBar::chunk { background-color: #0288d1; }")
                else:
                    pbar.setStyleSheet("QProgressBar::chunk { background-color: #ef4444; }")
            else:
                pbar.setValue(0)
                pbar.setFormat("Chưa đủ dữ liệu")
                pbar.setStyleSheet("QProgressBar::chunk { background-color: #cbd5e1; }")

            row_sk.addWidget(pbar)
            w_sk = QWidget()
            w_sk.setLayout(row_sk)
            self.layout_skills.addWidget(w_sk)

        # Cập nhật Cột Lỗ hổng & Nhận xét GV
        while self.layout_weakness.count() > 1:
            item = self.layout_weakness.takeAt(1)
            if item.widget(): item.widget().deleteLater()

        weaknesses = profile.get("weaknesses", [])
        if weaknesses:
            w_box = QLabel("<b>Chủ đề làm sai nhiều nhất:</b><br>" + "<br>".join([
                f"• <b>{w['topic']}</b> ({w['skill']}): Tỉ lệ sai {w['error_rate']}% ({w['wrong_count']}/{w['total_attempts']} câu sai)"
                for w in weaknesses[:3]
            ]))
            w_box.setStyleSheet("background: #fef2f2; border: 1px solid #fee2e2; padding: 8px; border-radius: 4px; color: #991b1b; font-size: 11px;")
            self.layout_weakness.addWidget(w_box)
        else:
            lbl_none = QLabel("✓ Chưa ghi nhận lỗi sai lặp lại nào đáng kể.")
            lbl_none.setStyleSheet("color: #2e7d32; font-size: 11px;")
            self.layout_weakness.addWidget(lbl_none)

        feedbacks = profile.get("teacher_feedbacks", [])
        if feedbacks:
            fb_text = "<b>Nhận xét mới nhất của GV:</b><br>" + "<br>".join([
                f"• <i>{fb['date']} ({fb['source']}):</i> {fb['feedback']}"
                for fb in feedbacks[:2]
            ])
            lbl_fb = QLabel(fb_text)
            lbl_fb.setStyleSheet("background: #f0fdf4; border: 1px solid #dcfce7; padding: 8px; border-radius: 4px; color: #166534; font-size: 11px;")
            self.layout_weakness.addWidget(lbl_fb)

        # Cập nhật Bảng lịch sử thi
        exams = profile.get("exam_history", [])
        self.table_student_exams.setRowCount(len(exams))
        for r_idx, ex in enumerate(exams):
            self.table_student_exams.setItem(r_idx, 0, QTableWidgetItem(ex.get("exam_date") or ""))
            self.table_student_exams.setItem(r_idx, 1, QTableWidgetItem(ex.get("exam_title") or ""))
            self.table_student_exams.setItem(r_idx, 2, QTableWidgetItem(ex.get("exam_type") or ""))

            raw_s = f"{(ex.get('score') or 0):g} / {(ex.get('max_possible') or 10):g}đ"
            self.table_student_exams.setItem(r_idx, 3, QTableWidgetItem(raw_s))

            it_10 = QTableWidgetItem(f"{(ex.get('score_on_10') or 0):.2f}đ")
            it_10.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_10.setForeground(QColor("#1a237e"))
            self.table_student_exams.setItem(r_idx, 4, it_10)

            obj_s = f"TN: {(ex.get('objective_score') or 0):g}đ | TL: {(ex.get('essay_score') or 0):g}đ"
            self.table_student_exams.setItem(r_idx, 5, QTableWidgetItem(obj_s))

            fb_str = ex.get("teacher_feedback") or ex.get("notes") or "—"
            self.table_student_exams.setItem(r_idx, 6, QTableWidgetItem(fb_str))

        # Cập nhật Biểu đồ tiến độ (Tab 3)
        trend = profile.get("trend", [])
        self.trend_chart.set_data(trend)
        if len(trend) >= 2:
            first_sc = trend[0]["score_on_10"]
            last_sc = trend[-1]["score_on_10"]
            delta = round(last_sc - first_sc, 2)
            if delta > 0:
                trend_msg = f"📈 <b>Xu hướng tiến bộ tích cực:</b> Điểm số tăng +{delta} điểm so với bài kiểm tra đầu kỳ ({first_sc}đ ➔ {last_sc}đ)."
            elif delta < 0:
                trend_msg = f"📉 <b>Xu hướng cần lưu ý:</b> Điểm số giảm {delta} điểm so với bài kiểm tra đầu kỳ ({first_sc}đ ➔ {last_sc}đ). Cần giáo viên hỗ trợ kèm cặp thêm."
            else:
                trend_msg = f"📊 <b>Xu hướng ổn định:</b> Học sinh duy trì phong độ đều đặn ở mức {last_sc}đ."
            self.lbl_trend_analysis.setText(trend_msg)
        else:
            self.lbl_trend_analysis.setText("ℹ️ Học sinh cần hoàn thành từ 2 bài kiểm tra trở lên để hệ thống phân tích xu hướng tiến bộ.")

    def _on_exam_stat_selected(self):
        eid = self.cbo_exam_select.currentData()
        if not eid:
            self.lbl_exam_metrics.setText("Chưa chọn bài kiểm tra")
            self.table_item_analysis.setRowCount(0)
            return

        stat = ReportService.get_exam_statistics(eid)
        if not stat:
            return

        ex = stat["exam"]
        avg_s = f"{stat['average_score']:.2f}đ" if stat['average_score'] is not None else "—"
        med_s = f"{stat['median_score']:.2f}đ" if stat['median_score'] is not None else "—"
        max_s = f"{stat['highest_score']}đ" if stat['highest_score'] is not None else "—"
        min_s = f"{stat['lowest_score']}đ" if stat['lowest_score'] is not None else "—"

        info_text = (
            f"Đề thi: {ex.get('title')} ({ex.get('exam_code')}) | Lớp: {ex.get('class_name') or 'Dùng chung'} | "
            f"Số bài nộp: {stat['submission_count']} bài | "
            f"Điểm TB: {avg_s} | Trung vị: {med_s} | Cao nhất: {max_s} | Thấp nhất: {min_s} | "
            f"Tỉ lệ đạt: {stat['pass_rate']}% | Tỉ lệ giỏi: {stat['distinction_rate']}%"
        )
        self.lbl_exam_metrics.setText(info_text)

        # Bảng phân tích từng câu hỏi
        q_stats = stat.get("question_stats", [])
        self.table_item_analysis.setRowCount(len(q_stats))
        for r_idx, qs in enumerate(q_stats):
            self.table_item_analysis.setItem(r_idx, 0, QTableWidgetItem(f"Câu {qs['order_num']}"))
            self.table_item_analysis.setItem(r_idx, 1, QTableWidgetItem(qs.get("question_code", "")))
            self.table_item_analysis.setItem(r_idx, 2, QTableWidgetItem(qs.get("question_text", "")))
            self.table_item_analysis.setItem(r_idx, 3, QTableWidgetItem(qs.get("skill", "")))
            self.table_item_analysis.setItem(r_idx, 4, QTableWidgetItem(str(qs.get("correct_answer", ""))))

            it_att = QTableWidgetItem(f"{qs['total_attempts']} lượt")
            it_att.setTextAlignment(Qt.AlignCenter)
            self.table_item_analysis.setItem(r_idx, 5, it_att)

            acc_val = f"{qs['accuracy_rate']}% ({qs['correct_count']} đúng)" if qs['accuracy_rate'] is not None else "—"
            it_acc = QTableWidgetItem(acc_val)
            it_acc.setTextAlignment(Qt.AlignCenter)
            it_acc.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_item_analysis.setItem(r_idx, 6, it_acc)

            it_concl = QTableWidgetItem(qs["conclusion"])
            it_concl.setTextAlignment(Qt.AlignCenter)
            if "Dễ" in qs["conclusion"]:
                it_concl.setForeground(QColor("#2e7d32"))
            elif "Thường sai" in qs["conclusion"]:
                it_concl.setForeground(QColor("#c62828"))
                it_concl.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_item_analysis.setItem(r_idx, 7, it_concl)

    def _update_attendance_report(self, class_id: int, student_id: int, from_date: str, to_date: str):
        att = ReportService.get_attendance_report(class_id, student_id, from_date, to_date)
        rate_str = f"{att['attendance_rate']}%" if att['attendance_rate'] is not None else "—"
        self.lbl_att_metrics.setText(
            f"Tổng số buổi học: {att['total_sessions']} buổi | Có mặt: {att['present_count']} | Đi muộn: {att['late_count']} | "
            f"Vắng có phép: {att['excused_absent']} | Vắng không phép: {att['unexcused_absent']} | "
            f"Tỉ lệ chuyên cần: {rate_str}"
        )

        records = att.get("records", [])
        self.table_att_records.setRowCount(len(records))
        for r_idx, rec in enumerate(records):
            self.table_att_records.setItem(r_idx, 0, QTableWidgetItem(rec.get("attendance_date") or rec.get("session_date") or ""))
            self.table_att_records.setItem(r_idx, 1, QTableWidgetItem(rec.get("student_code") or ""))
            self.table_att_records.setItem(r_idx, 2, QTableWidgetItem(rec.get("student_name") or ""))
            self.table_att_records.setItem(r_idx, 3, QTableWidgetItem(rec.get("class_name") or "—"))

            it_st = QTableWidgetItem(rec.get("status") or "")
            it_st.setTextAlignment(Qt.AlignCenter)
            if rec.get("status") == "Có mặt":
                it_st.setForeground(QColor("#2e7d32"))
            elif "Vắng" in (rec.get("status") or ""):
                it_st.setForeground(QColor("#c62828"))
            self.table_att_records.setItem(r_idx, 4, it_st)

            self.table_att_records.setItem(r_idx, 5, QTableWidgetItem(rec.get("notes") or ""))

    # ────────────────────────────────────────────────────────────
    # XUẤT BÁO CÁO EXCEL & PDF
    # ────────────────────────────────────────────────────────────

    def _on_export_excel(self):
        cid = self.cbo_class.currentData()
        if not cid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một lớp học để xuất bảng điểm.")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu Bảng điểm lớp Excel",
            f"Bang_Diem_Lop_{cid}.xlsx",
            "Excel Files (*.xlsx)",
        )
        if not filepath:
            return

        try:
            out = ReportService.export_class_report_to_excel(cid, filepath=filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất Bảng điểm lớp thành công tại:\n{out}")
            try:
                QDesktopServices.openUrl(QUrl.fromLocalFile(out))
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Excel", f"Không thể xuất file:\n{str(e)}")

    def _on_export_student_pdf(self):
        sid = self.cbo_student.currentData()
        if not sid:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một học sinh để xuất Học bạ điện tử PDF.")
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu Học bạ điện tử PDF",
            f"Hoc_Ba_Hoc_Sinh_{sid}.pdf",
            "PDF Files (*.pdf)",
        )
        if not filepath:
            return

        try:
            out = ReportService.export_student_profile_to_pdf(sid, filepath=filepath)
            QMessageBox.information(self, "Thành công", f"Đã xuất Học bạ điện tử PDF thành công tại:\n{out}")
            try:
                QDesktopServices.openUrl(QUrl.fromLocalFile(out))
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", f"Không thể xuất file:\n{str(e)}")
