"""
DigitalPersona Bridge - Synchronization & Offline Queue View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt

from app.services.sync_service import SynchronizationService
from app.database.repositories import AttendanceQueueRepository, SyncLogRepository
from app.gui.components.status_badge import StatusBadge


class SynchronizationView(QWidget):
    """View to inspect API sync status, trigger bidirectional sync, and manage offline attendance queue."""

    def __init__(
        self,
        sync_service: SynchronizationService,
        attendance_repo: AttendanceQueueRepository,
        sync_log_repo: SyncLogRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.sync_service = sync_service
        self.attendance_repo = attendance_repo
        self.sync_log_repo = sync_log_repo

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Server Synchronization & Offline Queue")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Bidirectional synchronization with the central PHP / MySQL Attendance System.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.badge_server = StatusBadge("Testing Connection...", "neutral")
        header.addWidget(self.badge_server)
        layout.addLayout(header)

        # Sync Actions Card
        action_card = QFrame()
        action_card.setProperty("class", "Card")
        a_layout = QHBoxLayout(action_card)
        a_layout.setContentsMargins(16, 12, 16, 12)

        self.btn_full_sync = QPushButton("🔄 Run Full Synchronization")
        self.btn_full_sync.clicked.connect(self._on_full_sync)
        a_layout.addWidget(self.btn_full_sync)

        btn_sync_students = QPushButton("📥 Pull Student Registry")
        btn_sync_students.setProperty("class", "SecondaryButton")
        btn_sync_students.clicked.connect(self._on_pull_students)
        a_layout.addWidget(btn_sync_students)

        btn_flush_queue = QPushButton("📤 Flush Attendance Queue")
        btn_flush_queue.setProperty("class", "SecondaryButton")
        btn_flush_queue.clicked.connect(self._on_flush_queue)
        a_layout.addWidget(btn_flush_queue)

        a_layout.addStretch()

        btn_refresh = QPushButton("↻ Refresh Tables")
        btn_refresh.setProperty("class", "SecondaryButton")
        btn_refresh.clicked.connect(self.refresh_data)
        a_layout.addWidget(btn_refresh)

        layout.addWidget(action_card)

        # Split: Offline Queue + Sync Log History
        split = QVBoxLayout()
        split.setSpacing(16)

        # 1. Offline Queue Table
        queue_card = QFrame()
        queue_card.setProperty("class", "Card")
        q_layout = QVBoxLayout(queue_card)

        self.lbl_queue_title = QLabel("Offline Attendance Queue (Pending Uploads)")
        self.lbl_queue_title.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        q_layout.addWidget(self.lbl_queue_title)

        self.table_queue = QTableWidget(0, 6)
        self.table_queue.setHorizontalHeaderLabels(["Event ID", "Student ID", "Capture Time", "Status", "Retries", "Last Error"])
        self.table_queue.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_queue.setFixedHeight(180)
        q_layout.addWidget(self.table_queue)

        split.addWidget(queue_card)

        # 2. Sync Logs History Table
        logs_card = QFrame()
        logs_card.setProperty("class", "Card")
        l_layout = QVBoxLayout(logs_card)

        lbl_logs = QLabel("Recent Synchronization Activity Logs")
        lbl_logs.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        l_layout.addWidget(lbl_logs)

        self.table_logs = QTableWidget(0, 6)
        self.table_logs.setHorizontalHeaderLabels(["Timestamp", "Type", "Direction", "Records", "Status", "Details"])
        self.table_logs.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_logs.setFixedHeight(180)
        l_layout.addWidget(self.table_logs)

        split.addWidget(logs_card)

        layout.addLayout(split)

    def refresh_data(self):
        # 1. Server Ping
        online, msg = self.sync_service.check_connection()
        if online:
            self.badge_server.set_status("Server Online", "success")
        else:
            self.badge_server.set_status("Server Offline", "warning")

        # 2. Queue Table
        pending = self.attendance_repo.get_pending_events(limit=50)
        stats = self.attendance_repo.get_queue_stats()
        self.lbl_queue_title.setText(f"Offline Attendance Queue ({stats.get('PENDING', 0)} Pending Events)")
        self.table_queue.setRowCount(len(pending))

        for row, item in enumerate(pending):
            self.table_queue.setItem(row, 0, QTableWidgetItem(item["event_id"][:8] + "..."))
            self.table_queue.setItem(row, 1, QTableWidgetItem(item["student_id"]))
            self.table_queue.setItem(row, 2, QTableWidgetItem(item["capture_timestamp"][:19]))
            self.table_queue.setItem(row, 3, QTableWidgetItem(item["sync_status"]))
            self.table_queue.setItem(row, 4, QTableWidgetItem(str(item["retry_count"])))
            self.table_queue.setItem(row, 5, QTableWidgetItem(item.get("error_message") or "-"))

        # 3. Logs Table
        logs = self.sync_log_repo.get_recent_logs(limit=30)
        self.table_logs.setRowCount(len(logs))
        for row, lg in enumerate(logs):
            self.table_logs.setItem(row, 0, QTableWidgetItem(lg["timestamp"][:19]))
            self.table_logs.setItem(row, 1, QTableWidgetItem(lg["sync_type"]))
            self.table_logs.setItem(row, 2, QTableWidgetItem(lg["direction"]))
            self.table_logs.setItem(row, 3, QTableWidgetItem(str(lg["records_count"])))
            self.table_logs.setItem(row, 4, QTableWidgetItem(lg["status"]))
            self.table_logs.setItem(row, 5, QTableWidgetItem(lg.get("details") or ""))

    def _on_full_sync(self):
        res = self.sync_service.run_full_sync()
        self.refresh_data()
        QMessageBox.information(self, "Sync Report", f"Synchronization Result:\n{res.get('message')}")

    def _on_pull_students(self):
        ok, count, msg = self.sync_service.sync_students()
        self.refresh_data()
        if ok:
            QMessageBox.information(self, "Success", msg)
        else:
            QMessageBox.warning(self, "Sync Issue", msg)

    def _on_flush_queue(self):
        ok, count, msg = self.sync_service.flush_offline_attendance_queue()
        self.refresh_data()
        if ok:
            QMessageBox.information(self, "Queue Upload", msg)
        else:
            QMessageBox.warning(self, "Upload Issue", msg)
