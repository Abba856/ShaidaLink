"""
DigitalPersona Bridge - Activity Logs View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QPlainTextEdit, QComboBox
)
from PySide6.QtCore import Qt, Slot

from app.core.logging_setup import get_qt_log_handler
from app.database.repositories import AuditLogRepository


class ActivityLogsView(QWidget):
    """Live streaming application log monitor with severity filtering."""

    def __init__(self, audit_repo: AuditLogRepository, parent=None):
        super().__init__(parent)
        self.audit_repo = audit_repo
        self._all_log_lines = []

        self._setup_ui()
        # Connect to QtLogHandler callback
        get_qt_log_handler().callback = self._on_log_received

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("System Activity & Audit Logs")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Real-time telemetry stream, hardware events, and biometric audit actions (sanitized of sensitive payloads).")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        # Filter combo
        lbl_filter = QLabel("Filter:")
        lbl_filter.setStyleSheet("font-weight: 600; color: #94a3b8;")
        header.addWidget(lbl_filter)

        self.cmb_filter = QComboBox()
        self.cmb_filter.addItems(["ALL", "INFO", "WARNING", "ERROR", "AUDIT"])
        self.cmb_filter.currentTextChanged.connect(self._apply_filter)
        header.addWidget(self.cmb_filter)

        btn_clear = QPushButton("Clear View")
        btn_clear.setProperty("class", "SecondaryButton")
        btn_clear.clicked.connect(self._clear_logs)
        header.addWidget(btn_clear)

        btn_load_audit = QPushButton("Load Audit Trail")
        btn_load_audit.setProperty("class", "SecondaryButton")
        btn_load_audit.clicked.connect(self._load_audit_trail)
        header.addWidget(btn_load_audit)

        layout.addLayout(header)

        # Log Display
        log_card = QFrame()
        log_card.setProperty("class", "Card")
        l_layout = QVBoxLayout(log_card)

        self.txt_logs = QPlainTextEdit()
        self.txt_logs.setReadOnly(True)
        self.txt_logs.setStyleSheet("""
            background-color: #0b0f19;
            color: #e2e8f0;
            font-family: "JetBrains Mono", Consolas, "Courier New", monospace;
            font-size: 12px;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 8px;
        """)
        l_layout.addWidget(self.txt_logs)

        layout.addWidget(log_card)

    def _on_log_received(self, message: str, levelno: int):
        self._all_log_lines.append(message)
        # Keep last 1000 lines
        if len(self._all_log_lines) > 1000:
            self._all_log_lines.pop(0)

        current_filter = self.cmb_filter.currentText()
        if current_filter == "ALL" or current_filter in message:
            self.txt_logs.appendPlainText(message)

    def _apply_filter(self, filter_text: str):
        self.txt_logs.clear()
        for line in self._all_log_lines:
            if filter_text == "ALL" or filter_text in line:
                self.txt_logs.appendPlainText(line)

    def _clear_logs(self):
        self._all_log_lines.clear()
        self.txt_logs.clear()

    def _load_audit_trail(self):
        audit_records = self.audit_repo.get_recent_logs(limit=100)
        self.txt_logs.appendPlainText("\n--- [PERSISTENT AUDIT TRAIL FROM DATABASE] ---")
        for rec in audit_records:
            msg = f"{rec['timestamp']} [AUDIT] {rec['action']} | Entity: {rec['entity_type']} ({rec['entity_id']}) | Operator: {rec['operator']} | Details: {rec.get('details') or ''}"
            self.txt_logs.appendPlainText(msg)
