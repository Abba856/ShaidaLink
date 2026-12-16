"""
DigitalPersona Bridge - Settings View
"""
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QLineEdit, QFormLayout, QSpinBox, QCheckBox, QComboBox, QMessageBox,
    QFileDialog
)
from PySide6.QtCore import Qt, Signal

from app.core.config import config
from app.database.repositories import SettingsRepository
from app.database.connection import DatabaseConnection
from app.database.migrations import backup_database


class SettingsView(QWidget):
    """Configuration management view for API endpoints, hardware preferences, and DB backups."""

    theme_changed = Signal(str)

    def __init__(self, settings_repo: SettingsRepository, db_conn: DatabaseConnection, parent=None):
        super().__init__(parent)
        self.settings_repo = settings_repo
        self.db_conn = db_conn

        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QVBoxLayout()
        title = QLabel("System Settings & Preferences")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Configure biometric matching thresholds, external REST API parameters, and database backups.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Form Card
        form_card = QFrame()
        form_card.setProperty("class", "Card")
        form = QFormLayout(form_card)
        form.setSpacing(14)

        # 1. API Configuration
        lbl_sec1 = QLabel("REST API Configuration (PHP / MySQL Attendance Backend)")
        lbl_sec1.setProperty("class", "CardTitle")
        form.addRow(lbl_sec1)

        self.txt_api_url = QLineEdit()
        self.txt_api_url.setPlaceholderText("https://sams.university.edu/api/v1")
        form.addRow("API Base URL:", self.txt_api_url)

        self.txt_device_id = QLineEdit()
        self.txt_device_id.setPlaceholderText("e.g. DP-TERMINAL-001")
        form.addRow("Terminal Device ID:", self.txt_device_id)

        self.txt_api_token = QLineEdit()
        self.txt_api_token.setEchoMode(QLineEdit.Password)
        self.txt_api_token.setPlaceholderText("Bearer token or API Secret")
        form.addRow("API Secret Token:", self.txt_api_token)

        # 2. Hardware & Matching Settings
        lbl_sec2 = QLabel("Biometric & Hardware Preferences")
        lbl_sec2.setProperty("class", "CardTitle")
        form.addRow(lbl_sec2)

        self.spin_timeout = QSpinBox()
        self.spin_timeout.setRange(1000, 30000)
        self.spin_timeout.setSingleStep(1000)
        self.spin_timeout.setSuffix(" ms")
        form.addRow("Finger Scan Timeout:", self.spin_timeout)

        self.spin_quality = QSpinBox()
        self.spin_quality.setRange(10, 100)
        self.spin_quality.setSuffix(" %")
        form.addRow("Min Quality Threshold:", self.spin_quality)

        self.chk_force_mock = QCheckBox("Enable Mock Hardware Adapter (Development Simulation)")
        form.addRow("Hardware Override:", self.chk_force_mock)

        # 3. UI Theme
        lbl_sec3 = QLabel("Interface Preferences")
        lbl_sec3.setProperty("class", "CardTitle")
        form.addRow(lbl_sec3)

        self.cmb_theme = QComboBox()
        self.cmb_theme.addItems(["Dark Theme", "Light Theme"])
        form.addRow("Desktop Theme:", self.cmb_theme)

        # 4. Database Operations
        lbl_sec4 = QLabel("Local Database Operations")
        lbl_sec4.setProperty("class", "CardTitle")
        form.addRow(lbl_sec4)

        btn_backup = QPushButton("💾 Create Database Backup Snapshot")
        btn_backup.setProperty("class", "SecondaryButton")
        btn_backup.clicked.connect(self._on_backup_clicked)
        form.addRow("Database Backup:", btn_backup)

        layout.addWidget(form_card)

        # Save Button
        btn_save = QPushButton("Save Settings")
        btn_save.setFixedHeight(44)
        btn_save.clicked.connect(self._save_values)
        layout.addWidget(btn_save)

        layout.addStretch()

    def _load_values(self):
        self.txt_api_url.setText(self.settings_repo.get("API_BASE_URL", config.API_BASE_URL))
        self.txt_device_id.setText(self.settings_repo.get("DEVICE_ID", config.DEVICE_ID))
        self.txt_api_token.setText(self.settings_repo.get("API_TOKEN", config.API_TOKEN or ""))
        self.spin_timeout.setValue(int(self.settings_repo.get("CAPTURE_TIMEOUT_MS", str(config.CAPTURE_TIMEOUT_MS))))
        self.spin_quality.setValue(int(self.settings_repo.get("MIN_SAMPLE_QUALITY", str(config.MIN_SAMPLE_QUALITY))))
        mock_val = self.settings_repo.get("FORCE_MOCK_HARDWARE", str(config.FORCE_MOCK_HARDWARE))
        self.chk_force_mock.setChecked(mock_val.lower() in ("true", "1"))
        theme_val = self.settings_repo.get("UI_THEME", config.UI_THEME)
        self.cmb_theme.setCurrentText("Light Theme" if theme_val == "light" else "Dark Theme")

    def _save_values(self):
        self.settings_repo.set("API_BASE_URL", self.txt_api_url.text().strip())
        self.settings_repo.set("DEVICE_ID", self.txt_device_id.text().strip())
        self.settings_repo.set("API_TOKEN", self.txt_api_token.text().strip())
        self.settings_repo.set("CAPTURE_TIMEOUT_MS", str(self.spin_timeout.value()))
        self.settings_repo.set("MIN_SAMPLE_QUALITY", str(self.spin_quality.value()))
        self.settings_repo.set("FORCE_MOCK_HARDWARE", "true" if self.chk_force_mock.isChecked() else "false")
        new_theme = "light" if self.cmb_theme.currentText() == "Light Theme" else "dark"
        self.settings_repo.set("UI_THEME", new_theme)
        self.theme_changed.emit(new_theme)

        QMessageBox.information(self, "Settings Saved", "Application settings have been updated successfully.")

    def _on_backup_clicked(self):
        dest_dir = QFileDialog.getExistingDirectory(self, "Select Backup Destination Directory")
        if dest_dir:
            try:
                b_path = backup_database(self.db_conn, Path(dest_dir))
                QMessageBox.information(self, "Backup Created", f"Database backup saved to:\n{b_path}")
            except Exception as e:
                QMessageBox.critical(self, "Backup Error", f"Failed to create backup: {e}")
