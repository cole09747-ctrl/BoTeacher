"""Giao diện Cài đặt và Quản lý Dữ liệu (Settings & Data Management Page).

Cung cấp đầy đủ các công cụ quản trị hệ thống:
- Sao lưu toàn bộ cơ sở dữ liệu SQLite và tệp đính kèm (audio, images, docs)
- Cho phép chọn thư mục lưu trữ tùy ý
- Cấu hình tự động sao lưu theo lịch
- Khôi phục dữ liệu an toàn có kiểm tra tính hợp lệ trước khi ghi đè
- Tự động tạo snapshot dự phòng trước khi khôi phục
- Kiểm tra tính toàn vẹn cơ sở dữ liệu (PRAGMA integrity_check)
- Hướng dẫn chi tiết chuyển dữ liệu sang máy tính khác
- Thông tin phiên bản phần mềm & hệ thống
"""

import os
import sys
import platform
import sqlite3
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QMessageBox, QFrame, QTabWidget, QGridLayout,
    QGroupBox, QSpinBox, QCheckBox, QFileDialog, QScrollArea
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QCursor, QDesktopServices

from app.config import (
    APP_NAME, APP_VERSION, APP_YEAR, DATA_DIR, DB_PATH
)
from app.services.backup_service import (
    BackupService, SettingService, BACKUPS_DIR
)


class SettingsPage(QWidget):
    """Trang Cài đặt & Quản lý Dữ liệu."""

    PAGE_TITLE = "Cài đặt"
    PAGE_SUBTITLE = "Sao lưu toàn diện • Khôi phục an toàn • Kiểm tra toàn vẹn SQLite • Chuyển dữ liệu • Thông tin hệ thống"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_data()

    def load_data(self):
        self._load_backup_settings()
        self._refresh_backup_table()
        self._load_system_info()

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

        lbl_title = QLabel("CÀI ĐẶT & QUẢN TRỊ HỆ THỐNG")
        lbl_title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1a237e;")
        lbl_sub = QLabel(self.PAGE_SUBTITLE)
        lbl_sub.setStyleSheet("font-size: 12px; color: #666;")

        header_left.addWidget(lbl_title)
        header_left.addWidget(lbl_sub)
        header_box.addLayout(header_left)
        header_box.addStretch()

        self.lbl_db_badge = QLabel("SQLite: OK")
        self.lbl_db_badge.setStyleSheet("""
            background: white;
            border: 1px solid #c5cae9;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 12px;
            color: #1a237e;
            font-weight: bold;
        """)
        header_box.addWidget(self.lbl_db_badge)
        main_layout.addLayout(header_box)

        # ── Main Tabs ──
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

        # 1. Tab Sao lưu
        self.tab_backup = self._build_backup_tab()
        self.tabs.addTab(self.tab_backup, "💾 1. Sao lưu Dữ liệu")

        # 2. Tab Khôi phục
        self.tab_restore = self._build_restore_tab()
        self.tabs.addTab(self.tab_restore, "🔄 2. Khôi phục Dữ liệu")

        # 3. Tab Toàn vẹn & Bảo vệ dữ liệu
        self.tab_integrity = self._build_integrity_tab()
        self.tabs.addTab(self.tab_integrity, "🛡️ 3. Toàn vẹn & An toàn SQLite")

        # 4. Tab Hướng dẫn chuyển máy
        self.tab_guide = self._build_guide_tab()
        self.tabs.addTab(self.tab_guide, "💻 4. Chuyển sang máy tính khác")

        # 5. Tab Thông tin phiên bản
        self.tab_about = self._build_about_tab()
        self.tabs.addTab(self.tab_about, "ℹ️ 5. Thông tin phần mềm")

        main_layout.addWidget(self.tabs)

    # ────────────────────────────────────────────────────────────
    # BUILD TAB 1: SAO LƯU DỮ LIỆU
    # ────────────────────────────────────────────────────────────

    def _build_backup_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # Hàng 2 cột: Sao lưu thủ công & Cấu hình sao lưu tự động
        top_grid = QGridLayout()
        top_grid.setSpacing(12)

        # Box 1: Sao lưu thủ công
        grp_manual = QGroupBox("1. Sao lưu dữ liệu thủ công ngay")
        grp_manual.setStyleSheet("QGroupBox { font-weight: bold; color: #1a237e; }")
        v_man = QVBoxLayout(grp_manual)
        v_man.setSpacing(10)

        self.chk_include_media = QCheckBox("Sao lưu cả hình ảnh, âm thanh và tài liệu đính kèm (Khuyên dùng)")
        self.chk_include_media.setChecked(True)
        v_man.addWidget(self.chk_include_media)

        h_dir = QHBoxLayout()
        self.txt_backup_dir = QLineEdit()
        self.txt_backup_dir.setPlaceholderText("Thư mục lưu trữ bản sao lưu...")
        btn_browse_dir = QPushButton("📁 Chọn thư mục...")
        btn_browse_dir.clicked.connect(self._on_browse_backup_dir)
        h_dir.addWidget(self.txt_backup_dir)
        h_dir.addWidget(btn_browse_dir)
        v_man.addLayout(h_dir)

        self.txt_backup_note = QLineEdit()
        self.txt_backup_note.setPlaceholderText("Ghi chú bản sao lưu (VD: Trước khi thi học kỳ, Sau khi nhập điểm...)")
        v_man.addWidget(self.txt_backup_note)

        btn_run_backup = QPushButton("⚡ SAO LƯU DỮ LIỆU NGAY")
        btn_run_backup.setCursor(QCursor(Qt.PointingHandCursor))
        btn_run_backup.setStyleSheet("padding: 10px; background: #1a237e; color: white; font-weight: bold; font-size: 13px; border-radius: 4px;")
        btn_run_backup.clicked.connect(self._on_create_manual_backup)
        v_man.addWidget(btn_run_backup)

        top_grid.addWidget(grp_manual, 0, 0)

        # Box 2: Cấu hình sao lưu tự động
        grp_auto = QGroupBox("2. Tự động sao lưu định kỳ")
        grp_auto.setStyleSheet("QGroupBox { font-weight: bold; color: #2e7d32; }")
        v_auto = QVBoxLayout(grp_auto)
        v_auto.setSpacing(10)

        self.chk_auto_enabled = QCheckBox("Bật chế độ tự động sao lưu dữ liệu ngầm")
        v_auto.addWidget(self.chk_auto_enabled)

        h_freq = QHBoxLayout()
        h_freq.addWidget(QLabel("Tần suất tự động:"))
        self.cbo_auto_freq = QComboBox()
        self.cbo_auto_freq.addItem("Hàng ngày (Mỗi 24 giờ)", "daily")
        self.cbo_auto_freq.addItem("Hàng tuần (Mỗi 7 ngày)", "weekly")
        self.cbo_auto_freq.addItem("Mỗi khi mở ứng dụng", "on_startup")
        h_freq.addWidget(self.cbo_auto_freq)
        v_auto.addLayout(h_freq)

        h_copies = QHBoxLayout()
        h_copies.addWidget(QLabel("Số bản sao lưu tối đa giữ lại:"))
        self.spin_max_copies = QSpinBox()
        self.spin_max_copies.setRange(2, 50)
        self.spin_max_copies.setValue(10)
        self.spin_max_copies.setSuffix(" bản")
        h_copies.addWidget(self.spin_max_copies)
        v_auto.addLayout(h_copies)

        self.lbl_last_backup_info = QLabel("Lần sao lưu gần nhất: Chưa thực hiện")
        self.lbl_last_backup_info.setStyleSheet("color: #64748b; font-size: 12px; font-style: italic;")
        v_auto.addWidget(self.lbl_last_backup_info)

        btn_save_auto = QPushButton("💾 Lưu cấu hình tự động")
        btn_save_auto.setStyleSheet("padding: 8px; background: #2e7d32; color: white; font-weight: bold; border-radius: 4px;")
        btn_save_auto.clicked.connect(self._on_save_auto_settings)
        v_auto.addWidget(btn_save_auto)

        top_grid.addWidget(grp_auto, 0, 1)
        layout.addLayout(top_grid)

        # Bảng danh sách các bản sao lưu đã tạo
        lbl_list_t = QLabel("📋 DANH SÁCH CÁC BẢN SAO LƯU HIỆN CÓ:")
        lbl_list_t.setStyleSheet("font-weight: bold; color: #1a237e; margin-top: 6px;")
        layout.addWidget(lbl_list_t)

        self.table_backups = QTableWidget()
        self.table_backups.setColumnCount(6)
        self.table_backups.setHorizontalHeaderLabels(["STT", "Tên tệp sao lưu", "Ngày tạo", "Dung lượng", "Tệp media", "Ghi chú"])
        self.table_backups.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_backups.verticalHeader().setVisible(False)
        self.table_backups.setAlternatingRowColors(True)

        hb = self.table_backups.horizontalHeader()
        hb.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hb.setSectionResizeMode(1, QHeaderView.Stretch)
        hb.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hb.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hb.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hb.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        layout.addWidget(self.table_backups)

        # Action bar dưới bảng
        bot_box = QHBoxLayout()
        btn_open_folder = QPushButton("📂 Mở thư mục chứa sao lưu")
        btn_open_folder.clicked.connect(self._on_open_backup_folder)
        bot_box.addWidget(btn_open_folder)

        btn_refresh_list = QPushButton("🔄 Làm mới danh sách")
        btn_refresh_list.clicked.connect(self._refresh_backup_table)
        bot_box.addWidget(btn_refresh_list)

        bot_box.addStretch()

        btn_restore_selected = QPushButton("🔄 Khôi phục bản đang chọn...")
        btn_restore_selected.setStyleSheet("padding: 6px 16px; background: #0288d1; color: white; font-weight: bold; border-radius: 4px;")
        btn_restore_selected.clicked.connect(self._on_restore_selected_from_table)
        bot_box.addWidget(btn_restore_selected)

        layout.addLayout(bot_box)
        return tab

    # ────────────────────────────────────────────────────────────
    # BUILD TAB 2: KHÔI PHỤC DỮ LIỆU AN TOÀN
    # ────────────────────────────────────────────────────────────

    def _build_restore_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(14)

        # Khung cảnh báo và cam kết an toàn
        card_warn = QFrame()
        card_warn.setStyleSheet("""
            QFrame {
                background-color: #fef2f2;
                border: 2px solid #ef4444;
                border-radius: 8px;
                padding: 14px;
            }
        """)
        v_w = QVBoxLayout(card_warn)
        v_w.setSpacing(6)

        lbl_w_title = QLabel("⚠️ CƠ CHẾ BẢO VỆ DỮ LIỆU AN TOÀN TUYỆT ĐỐI:")
        lbl_w_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #b91c1c;")
        v_w.addWidget(lbl_w_title)

        lbl_w_desc = QLabel(
            "1. Hệ thống sẽ <b>tự động kiểm tra tính toàn vẹn (Integrity Check)</b> của tệp sao lưu trước khi thực hiện.<br>"
            "2. <b>Tự động chụp bản Snapshot dự phòng</b> của dữ liệu hiện tại trước khi khôi phục. Bạn luôn có thể quay lại trạng thái trước đó nếu muốn.<br>"
            "3. Không bao giờ tự ý ghi đè nếu chưa có xác nhận từ người quản trị."
        )
        lbl_w_desc.setWordWrap(True)
        lbl_w_desc.setStyleSheet("color: #7f1d1d; font-size: 12.5px; line-height: 1.5;")
        v_w.addWidget(lbl_w_desc)

        layout.addWidget(card_warn)

        # Chọn tệp khôi phục
        card_pick = QFrame()
        card_pick.setStyleSheet("background: white; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px;")
        v_pick = QVBoxLayout(card_pick)
        v_pick.setSpacing(10)

        v_pick.addWidget(QLabel("<b>Chọn tệp sao lưu (.zip) trên máy tính hoặc USB:</b>"))
        h_file = QHBoxLayout()
        self.txt_restore_path = QLineEdit()
        self.txt_restore_path.setPlaceholderText("Đường dẫn tệp sao lưu cần khôi phục...")
        btn_pick_file = QPushButton("📁 Chọn tệp sao lưu...")
        btn_pick_file.clicked.connect(self._on_choose_restore_file)
        h_file.addWidget(self.txt_restore_path)
        h_file.addWidget(btn_pick_file)
        v_pick.addLayout(h_file)

        btn_inspect = QPushButton("🔍 Kiểm tra tệp sao lưu này")
        btn_inspect.setStyleSheet("padding: 6px 14px; background: #3949ab; color: white; border-radius: 4px;")
        btn_inspect.clicked.connect(self._on_inspect_restore_file)
        v_pick.addWidget(btn_inspect, alignment=Qt.AlignLeft)

        # Khung hiển thị thông tin bản sao lưu sau khi inspect
        self.lbl_inspect_details = QLabel("Vui lòng chọn một tệp sao lưu để xem trước thông tin chi tiết.")
        self.lbl_inspect_details.setStyleSheet("background: #f8fafc; border: 1px dashed #94a3b8; padding: 12px; border-radius: 6px; font-size: 12.5px; color: #334155;")
        self.lbl_inspect_details.setWordWrap(True)
        v_pick.addWidget(self.lbl_inspect_details)

        self.btn_execute_restore = QPushButton("🔄 BẮT ĐẦU KHÔI PHỤC DỮ LIỆU")
        self.btn_execute_restore.setEnabled(False)
        self.btn_execute_restore.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_execute_restore.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                background: #b91c1c;
                color: white;
                font-weight: bold;
                font-size: 14px;
                border-radius: 6px;
            }
            QPushButton:disabled {
                background: #cbd5e1;
                color: #64748b;
            }
        """)
        self.btn_execute_restore.clicked.connect(self._on_execute_restore)
        v_pick.addWidget(self.btn_execute_restore)

        layout.addWidget(card_pick)
        layout.addStretch()
        return tab

    # ────────────────────────────────────────────────────────────
    # BUILD TAB 3: TOÀN VẸN & AN TOÀN SQLITE
    # ────────────────────────────────────────────────────────────

    def _build_integrity_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # Card thông tin cơ sở dữ liệu
        card_info = QFrame()
        card_info.setStyleSheet("background: white; border: 1px solid #c5cae9; border-radius: 8px; padding: 14px;")
        v_i = QVBoxLayout(card_info)
        v_i.setSpacing(6)

        self.lbl_db_file_info = QLabel("Đang kiểm tra đường dẫn cơ sở dữ liệu...")
        self.lbl_db_file_info.setStyleSheet("font-size: 13px; color: #1a237e; font-weight: bold;")
        v_i.addWidget(self.lbl_db_file_info)

        self.lbl_integrity_result = QLabel("Trạng thái kiểm tra: Đang kiểm tra...")
        self.lbl_integrity_result.setStyleSheet("font-size: 13px; color: #2e7d32; font-weight: bold;")
        v_i.addWidget(self.lbl_integrity_result)

        h_act = QHBoxLayout()
        btn_run_check = QPushButton("🔍 Chạy kiểm tra toàn vẹn ngay (PRAGMA integrity_check)")
        btn_run_check.setStyleSheet("padding: 7px 16px; background: #3949ab; color: white; border-radius: 4px;")
        btn_run_check.clicked.connect(self._on_run_integrity_check)
        h_act.addWidget(btn_run_check)

        btn_migrate = QPushButton("⚡ Cập nhật cấu trúc database an toàn (Safe Schema Upgrade)")
        btn_migrate.setStyleSheet("padding: 7px 16px; background: #2e7d32; color: white; border-radius: 4px;")
        btn_migrate.clicked.connect(self._on_run_safe_migration)
        h_act.addWidget(btn_migrate)
        h_act.addStretch()
        v_i.addLayout(h_act)

        layout.addWidget(card_info)

        # Bảng thống kê các bảng dữ liệu trong hệ thống
        lbl_tb_t = QLabel("📊 SỐ LƯỢNG BẢN GHI THEO TỪNG BẢNG DỮ LIỆU:")
        lbl_tb_t.setStyleSheet("font-weight: bold; color: #1a237e; margin-top: 6px;")
        layout.addWidget(lbl_tb_t)

        self.table_db_records = QTableWidget()
        self.table_db_records.setColumnCount(3)
        self.table_db_records.setHorizontalHeaderLabels(["Bảng dữ liệu", "Mục đích sử dụng", "Số lượng bản ghi hiện có"])
        self.table_db_records.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_db_records.verticalHeader().setVisible(False)
        self.table_db_records.setAlternatingRowColors(True)

        ht = self.table_db_records.horizontalHeader()
        ht.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ht.setSectionResizeMode(1, QHeaderView.Stretch)
        ht.setSectionResizeMode(2, QHeaderView.ResizeToContents)

        layout.addWidget(self.table_db_records)
        return tab

    # ────────────────────────────────────────────────────────────
    # BUILD TAB 4: HƯỚNG DẪN CHUYỂN DỮ LIỆU
    # ────────────────────────────────────────────────────────────

    def _build_guide_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(14)

        card_guide = QFrame()
        card_guide.setStyleSheet("background: white; border: 1px solid #cbd5e1; border-radius: 8px; padding: 18px;")
        v_g = QVBoxLayout(card_guide)
        v_g.setSpacing(12)

        lbl_gt = QLabel("HƯỚNG DẪN CHUYỂN ĐỔI DỮ LIỆU SANG MÁY TÍNH KHÁC")
        lbl_gt.setStyleSheet("font-size: 16px; font-weight: bold; color: #1a237e;")
        v_g.addWidget(lbl_gt)

        guide_html = """
        <p style='font-size: 13.5px; line-height: 1.6; color: #334155;'>
        Khi bạn muốn đổi máy tính mới hoặc đồng bộ dữ liệu giảng dạy giữa máy bàn và laptop cá nhân, hãy thực hiện theo 3 bước đơn giản sau:
        </p>
        <ol style='font-size: 13px; line-height: 1.8; color: #1e293b;'>
            <li><b>BƯỚC 1 - TẠO BẢN SAO LƯU TRÊN MÁY TÍNH CŨ:</b><br>
                Vào mục <i>Cài đặt ➔ Tab 1: Sao lưu Dữ liệu ➔</i> Nhấn <b>«SAO LƯU DỮ LIỆU NGAY»</b>.<br>
                Một tệp nén <code>ETC_Backup_YYYYMMDD_HHMMSS.zip</code> sẽ được tạo ra. Hãy sao chép tệp này vào <b>USB</b> hoặc tải lên <b>Google Drive / Zalo</b>.
            </li>
            <li style='margin-top: 10px;'><b>BƯỚC 2 - CÀI ĐẶT ỨNG DỤNG TRÊN MÁY TÍNH MỚI:</b><br>
                Cài đặt phần mềm <b>English Teaching Center</b> trên máy tính mới. Khi mở lần đầu, phần mềm sẽ tự động khởi tạo bộ khung cơ sở dữ liệu mới tinh.
            </li>
            <li style='margin-top: 10px;'><b>BƯỚC 3 - KHÔI PHỤC DỮ LIỆU TRÊN MÁY TÍNH MỚI:</b><br>
                Trên máy tính mới, mở phần mềm ➔ Vào mục <i>Cài đặt ➔ Tab 2: Khôi phục Dữ liệu</i>.<br>
                Bấm <b>«Chọn tệp sao lưu»</b> ➔ Chọn tệp <code>.zip</code> từ USB ➔ Nhấn <b>«BẮT ĐẦU KHÔI PHỤC»</b>.<br>
                Toàn bộ học sinh, lớp học, giáo án, từ vựng, câu hỏi, đề thi và điểm số sẽ xuất hiện đầy đủ 100%!
            </li>
        </ol>
        <p style='background: #f0fdf4; border: 1px solid #bbf7d0; padding: 10px; border-radius: 6px; color: #166534; font-size: 12.5px;'>
        ✓ <b>LƯU Ý AN TOÀN:</b> Tệp sao lưu nén định dạng <code>.zip</code> chứa toàn bộ âm thanh, hình ảnh và cơ sở dữ liệu SQLite nên hoàn toàn độc lập, không phụ thuộc vào hệ điều hành (Windows 10, Windows 11...).
        </p>
        """
        lbl_content = QLabel(guide_html)
        lbl_content.setWordWrap(True)
        v_g.addWidget(lbl_content)

        layout.addWidget(card_guide)
        layout.addStretch()
        return tab

    # ────────────────────────────────────────────────────────────
    # BUILD TAB 5: THÔNG TIN PHIÊN BẢN
    # ────────────────────────────────────────────────────────────

    def _build_about_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(14)

        card_about = QFrame()
        card_about.setStyleSheet("background: white; border: 1px solid #c5cae9; border-radius: 8px; padding: 20px;")
        grid = QGridLayout(card_about)
        grid.setSpacing(12)

        lbl_app = QLabel(APP_NAME.upper())
        lbl_app.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a237e;")
        grid.addWidget(lbl_app, 0, 0, 1, 2)

        grid.addWidget(QLabel("<b>Phiên bản phần mềm:</b>"), 1, 0)
        grid.addWidget(QLabel(f"v{APP_VERSION} (Bản chính thức - Build {APP_YEAR})"), 1, 1)

        grid.addWidget(QLabel("<b>Nền tảng công nghệ:</b>"), 2, 0)
        grid.addWidget(QLabel("Python 3.15, PySide6 (Qt 6.8+), SQLite 3"), 2, 1)

        grid.addWidget(QLabel("<b>Hệ điều hành máy chủ:</b>"), 3, 0)
        grid.addWidget(QLabel(f"{platform.system()} {platform.release()} ({platform.architecture()[0]})"), 3, 1)

        grid.addWidget(QLabel("<b>Vị trí tệp cơ sở dữ liệu:</b>"), 4, 0)
        lbl_p = QLabel(DB_PATH)
        lbl_p.setStyleSheet("color: #64748b; font-family: Consolas;")
        grid.addWidget(lbl_p, 4, 1)

        grid.addWidget(QLabel("<b>Thư mục dữ liệu (DATA_DIR):</b>"), 5, 0)
        lbl_d = QLabel(DATA_DIR)
        lbl_d.setStyleSheet("color: #64748b; font-family: Consolas;")
        grid.addWidget(lbl_d, 5, 1)

        grid.addWidget(QLabel("<b>Mục tiêu & Giấy phép:</b>"), 6, 0)
        grid.addWidget(QLabel("Phần mềm Quản lý & Giảng dạy Trung tâm Tiếng Anh chuyên nghiệp. © 2026"), 6, 1)

        layout.addWidget(card_about)
        layout.addStretch()
        return tab

    # ────────────────────────────────────────────────────────────
    # LOGIC XỬ LÝ SỰ KIỆN
    # ────────────────────────────────────────────────────────────

    def _load_backup_settings(self):
        auto_dir = SettingService.get_setting("auto_backup_dir", BACKUPS_DIR)
        self.txt_backup_dir.setText(auto_dir)

        enabled = SettingService.get_setting("auto_backup_enabled", "0")
        self.chk_auto_enabled.setChecked(enabled == "1")

        freq = SettingService.get_setting("auto_backup_freq", "daily")
        idx = self.cbo_auto_freq.findData(freq)
        if idx >= 0: self.cbo_auto_freq.setCurrentIndex(idx)

        copies = SettingService.get_setting("auto_backup_max_copies", "10")
        try: self.spin_max_copies.setValue(int(copies))
        except Exception: pass

        last_time = SettingService.get_setting("last_backup_time", "")
        self.lbl_last_backup_info.setText(f"Lần sao lưu gần nhất: {last_time}" if last_time else "Chưa ghi nhận lần sao lưu nào.")

    def _on_browse_backup_dir(self):
        cur = self.txt_backup_dir.text().strip() or BACKUPS_DIR
        chosen = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu trữ bản sao lưu", cur)
        if chosen:
            self.txt_backup_dir.setText(chosen)

    def _on_create_manual_backup(self):
        target_dir = self.txt_backup_dir.text().strip() or BACKUPS_DIR
        os.makedirs(target_dir, exist_ok=True)
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(target_dir, f"ETC_Backup_{now_str}.zip")

        inc_media = self.chk_include_media.isChecked()
        note = self.txt_backup_note.text().strip()

        try:
            res = BackupService.create_backup(target_filepath=filepath, include_media=inc_media, note=note)
            QMessageBox.information(
                self,
                "Sao lưu thành công",
                f"Đã sao lưu toàn bộ dữ liệu thành công!\n\n"
                f"• Tệp sao lưu: {os.path.basename(filepath)}\n"
                f"• Dung lượng: {res['filesize'] / 1024:.1f} KB\n"
                f"• Số tệp media: {res['media_count']}\n"
                f"• Vị trí: {filepath}",
            )
            self._load_backup_settings()
            self._refresh_backup_table()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi sao lưu", f"Không thể sao lưu dữ liệu:\n{str(e)}")

    def _on_save_auto_settings(self):
        SettingService.set_setting("auto_backup_enabled", "1" if self.chk_auto_enabled.isChecked() else "0")
        SettingService.set_setting("auto_backup_freq", self.cbo_auto_freq.currentData())
        SettingService.set_setting("auto_backup_max_copies", str(self.spin_max_copies.value()))
        target_dir = self.txt_backup_dir.text().strip() or BACKUPS_DIR
        SettingService.set_setting("auto_backup_dir", target_dir)

        QMessageBox.information(self, "Thành công", "Đã lưu cài đặt tự động sao lưu dữ liệu.")

    def _refresh_backup_table(self):
        history = BackupService.get_backup_history()
        self.table_backups.setRowCount(len(history))
        for r_idx, b in enumerate(history):
            self.table_backups.setItem(r_idx, 0, QTableWidgetItem(str(r_idx + 1)))

            it_fn = QTableWidgetItem(b["filename"])
            it_fn.setData(Qt.UserRole, b["filepath"])
            it_fn.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table_backups.setItem(r_idx, 1, it_fn)

            self.table_backups.setItem(r_idx, 2, QTableWidgetItem(b["created_at"]))
            self.table_backups.setItem(r_idx, 3, QTableWidgetItem(b["filesize_str"]))
            self.table_backups.setItem(r_idx, 4, QTableWidgetItem(f"{b['media_count']} tệp"))
            self.table_backups.setItem(r_idx, 5, QTableWidgetItem(b.get("note") or "—"))

    def _on_open_backup_folder(self):
        folder = self.txt_backup_dir.text().strip() or BACKUPS_DIR
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _on_choose_restore_file(self):
        cur_dir = self.txt_backup_dir.text().strip() or BACKUPS_DIR
        fpath, _ = QFileDialog.getOpenFileName(self, "Chọn tệp sao lưu dữ liệu", cur_dir, "Backup ZIP Files (*.zip)")
        if fpath:
            self.txt_restore_path.setText(fpath)
            self._on_inspect_restore_file()

    def _on_inspect_restore_file(self):
        fpath = self.txt_restore_path.text().strip()
        if not fpath or not os.path.exists(fpath):
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn một tệp sao lưu tồn tại.")
            return

        res = BackupService.inspect_backup(fpath)
        if res.get("is_valid"):
            mf = res.get("manifest", {})
            st = mf.get("statistics", {})
            sz_kb = res["filesize"] / 1024
            info_str = (
                f"✅ <b>BẢN SAO LƯU HỢP LỆ VÀ NGUYÊN VẸN 100%:</b><br>"
                f"• <b>Ngày tạo:</b> {mf.get('created_at', 'Không rõ')}  |  <b>Phiên bản phần mềm:</b> {mf.get('app_version', '1.0.0')}<br>"
                f"• <b>Dung lượng:</b> {sz_kb:.1f} KB  |  <b>Tệp media đính kèm:</b> {mf.get('media_files_count', 0)} tệp<br>"
                f"• <b>Thống kê dữ liệu:</b> {st.get('students', 0)} học sinh • {st.get('classes', 0)} lớp học • {st.get('exams', 0)} đề thi • {st.get('questions', 0)} câu hỏi<br>"
                f"• <b>Ghi chú:</b> {mf.get('note') or '(Không có)'}"
            )
            self.lbl_inspect_details.setStyleSheet("background: #f0fdf4; border: 1px solid #10b981; padding: 12px; border-radius: 6px; font-size: 12.5px; color: #065f46;")
            self.lbl_inspect_details.setText(info_str)
            self.btn_execute_restore.setEnabled(True)
        else:
            errs = "<br>• ".join(res.get("errors", ["Tệp không hợp lệ!"]))
            self.lbl_inspect_details.setStyleSheet("background: #fef2f2; border: 1px solid #ef4444; padding: 12px; border-radius: 6px; font-size: 12.5px; color: #991b1b;")
            self.lbl_inspect_details.setText(f"❌ <b>TỆP SAO LƯU KHÔNG HỢP LỆ HOẶC BỊ HỎNG:</b><br>• {errs}")
            self.btn_execute_restore.setEnabled(False)

    def _on_restore_selected_from_table(self):
        row = self.table_backups.currentRow()
        if row < 0:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn một bản sao lưu trong danh sách.")
            return

        fpath = self.table_backups.item(row, 1).data(Qt.UserRole)
        self.txt_restore_path.setText(fpath)
        self.tabs.setCurrentIndex(1)
        self._on_inspect_restore_file()

    def _on_execute_restore(self):
        fpath = self.txt_restore_path.text().strip()
        if not fpath or not os.path.exists(fpath):
            return

        reply = QMessageBox.warning(
            self,
            "XÁC NHẬN KHÔI PHỤC DỮ LIỆU",
            "⚠️ BẠN CÓ CHẮC CHẮN MUỐN KHÔI PHỤC DỮ LIỆU TỪ BẢN SAO LƯU NÀY?\n\n"
            "Dữ liệu hiện tại sẽ được thay thế bằng dữ liệu trong bản sao lưu.\n"
            "Hệ thống sẽ TỰ ĐỘNG CHỤP BẢN SNAPSHOT DỰ PHÒNG của dữ liệu hiện tại trước khi khôi phục để bảo vệ an toàn.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                res = BackupService.restore_backup(fpath, create_safety_snapshot=True)
                snap_info = f"\n• Đã tạo bản snapshot an toàn tại:\n{os.path.basename(res['safety_snapshot'])}" if res.get("safety_snapshot") else ""
                QMessageBox.information(
                    self,
                    "Khôi phục thành công",
                    f"🎉 Đã khôi phục toàn bộ cơ sở dữ liệu và tệp đính kèm thành công!{snap_info}\n\n"
                    f"Các phân hệ học sinh, lớp học, giáo án, đề thi đã được cập nhật.",
                )
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi khôi phục", f"Không thể khôi phục dữ liệu:\n{str(e)}")

    def _load_system_info(self):
        check = BackupService.check_database_integrity()
        if check.get("status") == "ok":
            self.lbl_db_badge.setText(f"SQLite: Hoàn hảo ({check['db_size_formatted']})")
            self.lbl_db_badge.setStyleSheet("background: #f0fdf4; border: 1px solid #10b981; color: #065f46; font-weight: bold; padding: 8px 14px; border-radius: 6px;")
        else:
            self.lbl_db_badge.setText("SQLite: Cần kiểm tra")
            self.lbl_db_badge.setStyleSheet("background: #fef2f2; border: 1px solid #ef4444; color: #991b1b; font-weight: bold; padding: 8px 14px; border-radius: 6px;")

        self._on_run_integrity_check()

    def _on_run_integrity_check(self):
        check = BackupService.check_database_integrity()
        self.lbl_db_file_info.setText(f"📁 Tệp cơ sở dữ liệu: {check.get('db_path')} ({check.get('db_size_formatted')})")
        msg = check.get("integrity_message", "OK")
        fk_str = "Toàn vẹn khóa ngoại (Foreign Keys): Chuẩn xác" if check.get("foreign_key_ok") else f"Cảnh báo khóa ngoại: {check.get('foreign_key_errors')} lỗi"
        self.lbl_integrity_result.setText(f"✓ Trạng thái cấu trúc: {msg}  |  {fk_str}")

        counts = check.get("table_counts", {})
        self.table_db_records.setRowCount(len(counts))
        descriptions = {
            "Học sinh (students)": "Quản lý hồ sơ học sinh, thông tin cá nhân và phụ huynh",
            "Lớp học (classes)": "Quản lý lớp học khối 6-12, lịch học và phân lớp",
            "Giáo án (lessons)": "Quản lý giáo án, mục tiêu, từ vựng, ngữ pháp bài giảng",
            "Kho từ vựng (vocab_repository)": "Kho từ vựng tra cứu, phiên âm IPA và audio phát âm",
            "Kho học liệu (materials)": "Tài liệu số đính kèm (PDF, Word, MP3, Hình ảnh)",
            "Ngân hàng câu hỏi (questions)": "Kho câu hỏi dùng chung phân loại 5 cấp độ",
            "Bài tập (exercises)": "Bài tập trực quan 10 dạng và trình chiếu",
            "Đề kiểm tra (exams)": "Đề kiểm tra 15', 45', giữa kỳ, cuối kỳ",
            "Mã đề thi (exam_variants)": "Các mã đề con đã trộn bảo toàn đáp án",
            "Kết quả làm bài (exam_results)": "Bài nộp học sinh và điểm số đã chấm",
            "Điểm danh (attendance)": "Nhật ký điểm danh và thống kê chuyên cần",
        }
        for r_idx, (tb_name, cnt) in enumerate(counts.items()):
            self.table_db_records.setItem(r_idx, 0, QTableWidgetItem(tb_name))
            self.table_db_records.setItem(r_idx, 1, QTableWidgetItem(descriptions.get(tb_name, "Dữ liệu hệ thống")))
            it_cnt = QTableWidgetItem(f"{cnt} bản ghi")
            it_cnt.setTextAlignment(Qt.AlignCenter)
            it_cnt.setFont(QFont("Segoe UI", 9, QFont.Bold))
            it_cnt.setForeground(QColor("#1a237e"))
            self.table_db_records.setItem(r_idx, 2, it_cnt)

    def _on_run_safe_migration(self):
        try:
            from app.database.models import create_tables
            create_tables()
            QMessageBox.information(
                self,
                "Nâng cấp thành công",
                "✓ Đã kiểm tra và cập nhật cấu trúc database SQLite an toàn!\n"
                "Toàn bộ các bảng, chỉ mục và cột dữ liệu mới đã được đồng bộ mà không mất dữ liệu cũ.",
            )
            self._load_system_info()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi cập nhật", f"Không thể cập nhật cấu trúc database:\n{str(e)}")
