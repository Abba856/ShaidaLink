"""
DigitalPersona Bridge - Enterprise UI Themes and Styling
Provides polished Dark and Light modern enterprise desktop themes.
"""

DARK_THEME = """
QMainWindow, QWidget#CentralWidget {
    background-color: #0f172a;
    color: #f8fafc;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

/* Sidebar */
QFrame#Sidebar {
    background-color: #1e293b;
    border-right: 1px solid #334155;
}

QToolButton#SidebarButton {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 6px;
    padding: 10px 14px;
    text-align: left;
    font-weight: 500;
    font-size: 13px;
}

QToolButton#SidebarButton:hover {
    background-color: #334155;
    color: #f8fafc;
}

QToolButton#SidebarButton:checked {
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 600;
}

/* Top Status Header */
QFrame#TopHeader {
    background-color: #1e293b;
    border-bottom: 1px solid #334155;
    padding: 8px 16px;
}

/* Cards */
QFrame.Card {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 16px;
}

QLabel {
    color: #f8fafc;
}

QLabel.CardTitle {
    color: #94a3b8;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QLabel.CardValue {
    color: #ffffff;
    font-size: 24px;
    font-weight: 700;
}

QLabel.CardSubtitle {
    color: #64748b;
    font-size: 12px;
}

/* Buttons */
QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #1d4ed8;
}

QPushButton:pressed {
    background-color: #1e40af;
}

QPushButton:disabled {
    background-color: #334155;
    color: #64748b;
}

QPushButton.SecondaryButton {
    background-color: #334155;
    color: #f8fafc;
    border: 1px solid #475569;
}

QPushButton.SecondaryButton:hover {
    background-color: #475569;
}

QPushButton.DangerButton {
    background-color: #dc2626;
    color: #ffffff;
}

QPushButton.DangerButton:hover {
    background-color: #b91c1c;
}

/* Input Fields */
QLineEdit, QComboBox, QSpinBox {
    background-color: #0f172a;
    color: #f8fafc;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #3b82f6;
}

/* Tables */
QTableWidget {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 6px;
    gridline-color: #334155;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QHeaderView::section {
    background-color: #0f172a;
    color: #94a3b8;
    padding: 6px;
    border: 1px solid #334155;
    font-weight: 600;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #0f172a;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #475569;
}

/* Progress Bar */
QProgressBar {
    background-color: #0f172a;
    border: 1px solid #334155;
    border-radius: 6px;
    text-align: center;
    color: #f8fafc;
    font-weight: 600;
}

QProgressBar::chunk {
    background-color: #10b981;
    border-radius: 5px;
}
"""

LIGHT_THEME = """
QMainWindow, QWidget#CentralWidget {
    background-color: #f8fafc;
    color: #0f172a;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

QFrame#Sidebar {
    background-color: #ffffff;
    border-right: 1px solid #e2e8f0;
}

QToolButton#SidebarButton {
    background-color: transparent;
    color: #64748b;
    border: none;
    border-radius: 6px;
    padding: 10px 14px;
    text-align: left;
    font-weight: 500;
}

QToolButton#SidebarButton:hover {
    background-color: #f1f5f9;
    color: #0f172a;
}

QToolButton#SidebarButton:checked {
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 600;
}

QFrame#TopHeader {
    background-color: #ffffff;
    border-bottom: 1px solid #e2e8f0;
    padding: 8px 16px;
}

QFrame.Card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 16px;
}

QLabel {
    color: #0f172a;
}

QLabel.CardTitle {
    color: #64748b;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
}

QLabel.CardValue {
    color: #0f172a;
    font-size: 24px;
    font-weight: 700;
}

QLabel.CardSubtitle {
    color: #94a3b8;
    font-size: 12px;
}

QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #1d4ed8;
}

QPushButton.SecondaryButton {
    background-color: #f1f5f9;
    color: #0f172a;
    border: 1px solid #cbd5e1;
}

QPushButton.SecondaryButton:hover {
    background-color: #e2e8f0;
}

QLineEdit, QComboBox, QSpinBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 12px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #3b82f6;
}

QTableWidget {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    gridline-color: #f1f5f9;
}

QHeaderView::section {
    background-color: #f8fafc;
    color: #475569;
    padding: 6px;
    border: 1px solid #e2e8f0;
}
"""
