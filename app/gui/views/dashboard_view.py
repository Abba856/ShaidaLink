"""
DigitalPersona Bridge - Dashboard View
"""
import sys
import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QGridLayout, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, Signal

from app.gui.components.status_card import MetricCard
from app.gui.components.status_badge import StatusBadge
from app.hardware.device_manager import DeviceManager
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    SettingsRepository,
)
from app.services.sync_service import SynchronizationService


class DashboardView(QWidget):
    """Main dashboard displaying system telemetry, hardware metrics, and quick actions."""

    navigate_requested = Signal(str)

    def __init__(
        self,
        device_manager: DeviceManager,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
        attendance_repo: AttendanceQueueRepository,
        sync_service: SynchronizationService,
        settings_repo: SettingsRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.device_manager = device_manager
        self.student_repo = student_repo
        self.template_repo = template_repo
        self.attendance_repo = attendance_repo
        self.sync_service = sync_service
        self.settings_repo = settings_repo

        self._setup_ui()
        self.refresh_metrics()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header Title & Quick Status Badges
        header_layout = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("System Dashboard")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Overview of biometric hardware, enrolled records, and synchronization queue.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header_layout.addLayout(title_box)

        header_layout.addStretch()

        self.badge_hardware = StatusBadge("Checking Scanner...", "neutral")
        self.badge_server = StatusBadge("Server Offline", "warning")
        header_layout.addWidget(self.badge_hardware)
        header_layout.addWidget(self.badge_server)

        layout.addLayout(header_layout)

        # KPI Metric Cards Grid
        grid = QGridLayout()
        grid.setSpacing(16)

        self.card_enrolled = MetricCard("Enrolled Templates", "0", "Total active biometric prints")
        self.card_students = MetricCard("Registered Students", "0", "Local student registry")
        self.card_pending = MetricCard("Pending Attendance", "0", "Events queued for sync")
        self.card_device = MetricCard("Active Hardware", "None", "Scanner reader model")

        grid.addWidget(self.card_enrolled, 0, 0)
        grid.addWidget(self.card_students, 0, 1)
        grid.addWidget(self.card_pending, 0, 2)
        grid.addWidget(self.card_device, 0, 3)

        layout.addLayout(grid)

        # Quick Actions Row
        actions_card = QFrame()
        actions_card.setProperty("class", "Card")
        actions_layout = QHBoxLayout(actions_card)
        actions_layout.setContentsMargins(16, 12, 16, 12)

        lbl_actions = QLabel("Quick Actions:")
        lbl_actions.setStyleSheet("font-weight: 600; color: #94a3b8;")
        actions_layout.addWidget(lbl_actions)

        btn_enroll = QPushButton("➕ Enroll Fingerprint")
        btn_enroll.clicked.connect(lambda: self.navigate_requested.emit("Fingerprint Enrollment"))
        actions_layout.addWidget(btn_enroll)

        btn_verify = QPushButton("🔍 1:1 Verify")
        btn_verify.setProperty("class", "SecondaryButton")
        btn_verify.clicked.connect(lambda: self.navigate_requested.emit("Fingerprint Verification"))
        actions_layout.addWidget(btn_verify)

        btn_identify = QPushButton("⚡ Take Attendance (1:N)")
        btn_identify.clicked.connect(lambda: self.navigate_requested.emit("Fingerprint Identification"))
        actions_layout.addWidget(btn_identify)

        btn_sync = QPushButton("🔄 Sync Now")
        btn_sync.setProperty("class", "SecondaryButton")
        btn_sync.clicked.connect(self._on_sync_clicked)
        actions_layout.addWidget(btn_sync)

        actions_layout.addStretch()

        btn_refresh = QPushButton("↻ Refresh")
        btn_refresh.setProperty("class", "SecondaryButton")
        btn_refresh.clicked.connect(self.refresh_metrics)
        actions_layout.addWidget(btn_refresh)

        layout.addWidget(actions_card)

        # Recent Attendance Queue Table Preview
        table_card = QFrame()
        table_card.setProperty("class", "Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(16, 16, 16, 16)

        table_header = QHBoxLayout()
        table_title = QLabel("Recent Attendance Events (Offline Buffer)")
        table_title.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        table_header.addWidget(table_title)
        table_header.addStretch()
        table_layout.addLayout(table_header)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Event ID", "Student ID", "Device ID", "Timestamp", "Sync Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFixedHeight(220)
        table_layout.addWidget(self.table)

        layout.addWidget(table_card)

    def refresh_metrics(self):
        """Updates dashboard counts, hardware status, and server state."""
        # 1. Hardware Status
        status = self.device_manager.get_status()
        active = self.device_manager.active_device
        is_mock = self.device_manager.is_mock

        if status.is_connected:
            if is_mock:
                self.badge_hardware.set_status("Mock Scanner Connected", "warning")
                self.card_device.set_value("U.are.U 4500 [MOCK]")
                self.card_device.set_subtitle("Simulated Development Adapter")
            else:
                self.badge_hardware.set_status("Hardware Connected", "success")
                name = active.product_name if active else "DigitalPersona Scanner"
                self.card_device.set_value(name)
                self.card_device.set_subtitle("Official Native SDK Connected")
        else:
            if not self.device_manager.is_sdk_available:
                self.badge_hardware.set_status("SDK Unavailable", "danger")
                self.card_device.set_value("SDK Missing")
                self.card_device.set_subtitle("Official SDK not loaded")
            else:
                self.badge_hardware.set_status("Scanner Disconnected", "neutral")
                self.card_device.set_value("Disconnected")
                self.card_device.set_subtitle("No active reader opened")

        # 2. Database Counts
        template_count = self.template_repo.get_template_count()
        self.card_enrolled.set_value(str(template_count))

        students = self.student_repo.list_students(active_only=True)
        self.card_students.set_value(str(len(students)))

        q_stats = self.attendance_repo.get_queue_stats()
        pending_count = q_stats.get("PENDING", 0)
        self.card_pending.set_value(str(pending_count))

        # 3. Recent Attendance Table
        pending_items = self.attendance_repo.get_pending_events(limit=10)
        self.table.setRowCount(len(pending_items))
        for row, item in enumerate(pending_items):
            self.table.setItem(row, 0, QTableWidgetItem(item["event_id"][:8] + "..."))
            self.table.setItem(row, 1, QTableWidgetItem(item["student_id"]))
            self.table.setItem(row, 2, QTableWidgetItem(item["device_id"]))
            self.table.setItem(row, 3, QTableWidgetItem(item["capture_timestamp"][:19]))
            self.table.setItem(row, 4, QTableWidgetItem(item["sync_status"]))

    def _on_sync_clicked(self):
        res = self.sync_service.run_full_sync()
        if res.get("status") == "success":
            self.badge_server.set_status("Server Online", "success")
        elif res.get("status") == "offline":
            self.badge_server.set_status("Server Offline", "warning")
        self.refresh_metrics()
