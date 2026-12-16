"""
DigitalPersona Bridge - Device Management View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit, QMessageBox
)
from PySide6.QtCore import Qt

from app.hardware.device_manager import DeviceManager
from app.gui.components.status_badge import StatusBadge
from app.gui.components.scanner_preview import ScannerPreviewWidget


class DeviceView(QWidget):
    """Device detection, connection management, hardware inspection, and diagnostic testing."""

    def __init__(self, device_manager: DeviceManager, parent=None):
        super().__init__(parent)
        self.device_manager = device_manager
        self._setup_ui()
        self.refresh_devices()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Hardware & Device Management")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Inspect DigitalPersona scanners, verify driver bindings, and execute hardware diagnostic capture tests.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.badge_status = StatusBadge("Disconnected", "neutral")
        header.addWidget(self.badge_status)
        layout.addLayout(header)

        # Toolbar Controls
        ctrl_card = QFrame()
        ctrl_card.setProperty("class", "Card")
        ctrl_layout = QHBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(16, 12, 16, 12)

        btn_detect = QPushButton("🔍 Scan USB Bus")
        btn_detect.clicked.connect(self.refresh_devices)
        ctrl_layout.addWidget(btn_detect)

        self.btn_connect = QPushButton("⚡ Connect Scanner")
        self.btn_connect.clicked.connect(self._on_connect_clicked)
        ctrl_layout.addWidget(self.btn_connect)

        self.btn_disconnect = QPushButton("🔌 Disconnect")
        self.btn_disconnect.setProperty("class", "SecondaryButton")
        self.btn_disconnect.clicked.connect(self._on_disconnect_clicked)
        ctrl_layout.addWidget(self.btn_disconnect)

        btn_test_capture = QPushButton("📸 Test Capture")
        btn_test_capture.setProperty("class", "SecondaryButton")
        btn_test_capture.clicked.connect(self._on_test_capture_clicked)
        ctrl_layout.addWidget(btn_test_capture)

        ctrl_layout.addStretch()
        layout.addWidget(ctrl_card)

        # Main Split: Device Table + Scanner Visual Test Widget
        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)

        # Left: Detected Scanners Table
        table_card = QFrame()
        table_card.setProperty("class", "Card")
        t_layout = QVBoxLayout(table_card)

        lbl_table = QLabel("Detected Biometric Scanners")
        lbl_table.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        t_layout.addWidget(lbl_table)

        self.device_table = QTableWidget(0, 5)
        self.device_table.setHorizontalHeaderLabels(["Model / Product", "Vendor", "Serial Number", "Modality", "Device ID"])
        self.device_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t_layout.addWidget(self.device_table)

        content_layout.addWidget(table_card, stretch=2)

        # Right: Sensor Preview Box
        self.scanner_preview = ScannerPreviewWidget()
        content_layout.addWidget(self.scanner_preview, stretch=1)

        layout.addLayout(content_layout)

        # Bottom: Diagnostic Telemetry Box
        diag_card = QFrame()
        diag_card.setProperty("class", "Card")
        d_layout = QVBoxLayout(diag_card)
        d_layout.setContentsMargins(16, 16, 16, 16)

        lbl_diag = QLabel("Hardware Diagnostics & Driver Telemetry")
        lbl_diag.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        d_layout.addWidget(lbl_diag)

        self.txt_telemetry = QTextEdit()
        self.txt_telemetry.setReadOnly(True)
        self.txt_telemetry.setFixedHeight(120)
        self.txt_telemetry.setStyleSheet("""
            background-color: #0f172a;
            color: #38bdf8;
            font-family: monospace;
            font-size: 11px;
            border: 1px solid #334155;
            border-radius: 6px;
        """)
        d_layout.addWidget(self.txt_telemetry)

        layout.addWidget(diag_card)

    def refresh_devices(self):
        """Scans for hardware and refreshes table."""
        devices = self.device_manager.refresh_devices()
        self.device_table.setRowCount(len(devices))
        for row, dev in enumerate(devices):
            self.device_table.setItem(row, 0, QTableWidgetItem(dev.product_name))
            self.device_table.setItem(row, 1, QTableWidgetItem(dev.vendor_name))
            self.device_table.setItem(row, 2, QTableWidgetItem(dev.serial_number))
            self.device_table.setItem(row, 3, QTableWidgetItem(dev.modality))
            self.device_table.setItem(row, 4, QTableWidgetItem(dev.device_id))

        status = self.device_manager.get_status()
        if status.is_connected:
            if self.device_manager.is_mock:
                self.badge_status.set_status("Mock Scanner Connected", "warning")
            else:
                self.badge_status.set_status("Hardware Connected", "success")
        else:
            self.badge_status.set_status("Disconnected", "neutral")

        # Telemetry
        report = self.device_manager.get_diagnostic_report()
        telemetry_lines = [f"{k.upper()}: {v}" for k, v in report.items()]
        self.txt_telemetry.setPlainText("\n".join(telemetry_lines))

    def _on_connect_clicked(self):
        selected_row = self.device_table.currentRow()
        target_id = None
        if selected_row >= 0:
            target_id = self.device_table.item(selected_row, 4).text()

        success, msg = self.device_manager.connect(target_id)
        if success:
            self.refresh_devices()
            self.scanner_preview.set_state_success(100, f"Connected: {msg}")
        else:
            self.scanner_preview.set_state_error(f"Failed to connect: {msg}")
            QMessageBox.warning(self, "Connection Error", f"Unable to connect to scanner:\n{msg}")

    def _on_disconnect_clicked(self):
        self.device_manager.disconnect()
        self.refresh_devices()
        self.scanner_preview.reset("Scanner disconnected.")

    def _on_test_capture_clicked(self):
        status = self.device_manager.get_status()
        if not status.is_connected:
            QMessageBox.warning(self, "Hardware Not Ready", "Please connect a scanner first.")
            return

        self.scanner_preview.set_state_scanning("Place finger on optical sensor for diagnostic test...")
        # Process UI events so the animation updates
        from PySide6.QtCore import QCoreApplication
        QCoreApplication.processEvents()

        try:
            res = self.device_manager.capture(timeout_ms=5000)
            if res.success:
                self.scanner_preview.set_state_success(res.score, f"Diagnostic Scan Passed! Score: {res.score}/100")
            else:
                self.scanner_preview.set_state_error(f"Capture Quality Issue: {res.quality_name}")
        except Exception as e:
            self.scanner_preview.set_state_error(f"Error: {str(e)}")
