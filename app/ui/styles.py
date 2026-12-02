"""Định nghĩa giao diện (QSS Stylesheet) cho ứng dụng.

Sử dụng Qt Style Sheets (tương tự CSS) để tạo giao diện đẹp.
"""

MAIN_STYLE = """
/* ===== Toàn bộ ứng dụng ===== */
QMainWindow {
    background-color: #f5f5f5;
}

/* ===== Thanh menu bên trái (Sidebar) ===== */
#sidebar {
    background-color: #172B4D;
}

#sidebar_title {
    color: #FFFFFF;
    font-size: 16px;
    font-weight: bold;
    padding: 20px 15px 2px 15px;
}

#sidebar_subtitle {
    color: #C5D1E0;
    font-size: 13px;
    font-weight: bold;
    padding: 0px 15px 10px 15px;
}

/* Nút menu trong sidebar */
#sidebar QPushButton {
    text-align: left;
    padding: 10px 15px;
    border: none;
    border-left: 3px solid transparent;
    color: #C5D1E0;
    font-size: 13px;
    background-color: #20395F;
    margin: 1px 6px;
    border-radius: 6px;
}

#sidebar QPushButton:hover {
    background-color: #31547E;
    color: #FFFFFF;
}

#sidebar QPushButton[active="true"] {
    background-color: #2878D0;
    color: #FFFFFF;
    border-left: 3px solid #5BB8FF;
    font-weight: bold;
}

/* ===== Vùng nội dung chính ===== */
#content_area {
    background-color: #f5f5f5;
}

#page_header {
    background-color: white;
    border-bottom: 1px solid #e0e0e0;
}

#page_title {
    font-size: 20px;
    font-weight: bold;
    color: #1a237e;
}

#page_subtitle {
    font-size: 12px;
    color: #757575;
}

/* ===== Thẻ Dashboard ===== */
#dashboard_card {
    background-color: white;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
}

/* ===== Thanh trạng thái (Footer) ===== */
#statusbar {
    background-color: #e8eaf6;
    color: #5c6bc0;
    font-size: 11px;
    border-top: 1px solid #c5cae9;
}

/* ===== Form Controls & Inputs ===== */
QLineEdit, QComboBox, QDateEdit, QTextEdit {
    background-color: white;
    border: 1px solid #cfd8dc;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 13px;
    color: #263238;
}

QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {
    border: 1px solid #3f51b5;
    background-color: #fafafa;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border-left: 1px solid #eceff1;
}

/* ===== Table Styling ===== */
QTableWidget {
    background-color: white;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    gridline-color: #f0f0f0;
    font-size: 13px;
    color: #37474f;
    selection-background-color: #e8eaf6;
    selection-color: #1a237e;
}

QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #f0f0f0;
}

QTableWidget::item:selected {
    background-color: #e8eaf6;
    color: #1a237e;
    font-weight: 500;
}

QHeaderView::section {
    background-color: #f8f9fa;
    color: #455a64;
    padding: 8px 10px;
    border: none;
    border-bottom: 2px solid #cfd8dc;
    font-weight: bold;
    font-size: 12px;
}

/* ===== Buttons ===== */
QPushButton {
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 500;
}

QPushButton.btn-primary {
    background-color: #1a237e;
    color: white;
    border: none;
}
QPushButton.btn-primary:hover {
    background-color: #283593;
}
QPushButton.btn-primary:pressed {
    background-color: #0d1642;
}

QPushButton.btn-success {
    background-color: #2e7d32;
    color: white;
    border: none;
}
QPushButton.btn-success:hover {
    background-color: #388e3c;
}

QPushButton.btn-danger {
    background-color: #c62828;
    color: white;
    border: none;
}
QPushButton.btn-danger:hover {
    background-color: #d32f2f;
}

QPushButton.btn-secondary {
    background-color: #ffffff;
    color: #455a64;
    border: 1px solid #cfd8dc;
}
QPushButton.btn-secondary:hover {
    background-color: #eceff1;
    color: #263238;
}

/* ===== Dialogs & Panels ===== */
QDialog {
    background-color: #f8f9fa;
}

QLabel#dialog_title {
    font-size: 18px;
    font-weight: bold;
    color: #1a237e;
}

QLabel#field_label {
    font-weight: bold;
    font-size: 12px;
    color: #37474f;
}

QFrame.card-panel {
    background-color: white;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
}

/* ===== QTabWidget ===== */
QTabWidget::pane {
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    background-color: white;
    top: -1px;
}

QTabBar::tab {
    background: #eceff1;
    color: #455a64;
    padding: 8px 16px;
    border: 1px solid #cfd8dc;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-left-radius: 6px;
    font-size: 13px;
    font-weight: 500;
}

QTabBar::tab:selected {
    background: white;
    color: #1a237e;
    font-weight: bold;
    border-bottom: 2px solid #1a237e;
}

QSpinBox {
    background-color: white;
    border: 1px solid #cfd8dc;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 13px;
}
"""
