"""
DigitalPersona Bridge - About View
"""
import sys
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout
from PySide6.QtCore import Qt

from app.core.config import config
from app.hardware.device_manager import DeviceManager


class AboutView(QWidget):
    """System information, hardware compatibility, and application licensing."""

    def __init__(self, device_manager: DeviceManager, parent=None):
        super().__init__(parent)
        self.device_manager = device_manager
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header Card
        card = QFrame()
        card.setProperty("class", "Card")
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(12)

        lbl_app = QLabel(f"DigitalPersona Bridge v{config.APP_VERSION}")
        lbl_app.setStyleSheet("font-size: 24px; font-weight: 800; color: #f8fafc;")
        c_layout.addWidget(lbl_app)

        lbl_tagline = QLabel("Cross-Platform Biometric Hardware Integration Engine")
        lbl_tagline.setStyleSheet("font-size: 14px; color: #38bdf8; font-weight: 600;")
        c_layout.addWidget(lbl_tagline)

        lbl_desc = QLabel(
            "DigitalPersona Bridge is an enterprise desktop application designed to communicate directly "
            "with DigitalPersona optical fingerprint scanners, capture minutiae data, manage encrypted "
            "student biometric templates, and synchronize attendance events with centralized university systems."
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #94a3b8; font-size: 13px; line-height: 1.4;")
        c_layout.addWidget(lbl_desc)

        layout.addWidget(card)

        # Hardware & Platform Matrix Card
        matrix_card = QFrame()
        matrix_card.setProperty("class", "Card")
        m_layout = QVBoxLayout(matrix_card)
        m_layout.setSpacing(8)

        lbl_mat_title = QLabel("HARDWARE COMPATIBILITY & SYSTEM SPECIFICATIONS")
        lbl_mat_title.setProperty("class", "CardTitle")
        m_layout.addWidget(lbl_mat_title)

        platform_str = f"Linux ({sys.platform})" if sys.platform.startswith("linux") else f"Windows ({sys.platform})"
        specs = [
            ("Operating System:", platform_str),
            ("Python Runtime:", f"Python {sys.version.split()[0]}"),
            ("UI Toolkit:", "PySide6 (Qt 6)"),
            ("Cryptography Engine:", "AES-256-GCM (Python Cryptography)"),
            ("Database Engine:", "SQLite3 with Write-Ahead Logging (WAL)"),
            ("Hardware Adapter in Use:", "Mock Development Simulator" if self.device_manager.is_mock else "Official Native C SDK Driver"),
            ("Supported Scanners:", "DigitalPersona U.are.U 4500, 5100, 5160, 5200, 5300 Series"),
            ("Official Native SDK:", "HID Global DigitalPersona U.are.U SDK (C/C++ runtime)"),
        ]

        for label, val in specs:
            row = QHBoxLayout()
            lbl_k = QLabel(label)
            lbl_k.setStyleSheet("color: #94a3b8; font-weight: 600; min-width: 180px;")
            lbl_v = QLabel(val)
            lbl_v.setStyleSheet("color: #f8fafc;")
            row.addWidget(lbl_k)
            row.addWidget(lbl_v)
            row.addStretch()
            m_layout.addLayout(row)

        layout.addWidget(matrix_card)
        layout.addStretch()
