"""
DigitalPersona Bridge - Fingerprint Scanner Preview Component
Visual feedback for optical scanning, live sample feedback, and quality scoring.
"""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QProgressBar, QHBoxLayout
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QImage, QColor


class ScannerPreviewWidget(QFrame):
    """Visual panel representing the physical scanner status and sample quality."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("class", "Card")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignCenter)

        # Title
        self.lbl_title = QLabel("Fingerprint Sensor")
        self.lbl_title.setProperty("class", "CardTitle")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_title)

        # Scanner Visual Placeholder / Icon
        self.lbl_icon = QLabel("🔍")
        self.lbl_icon.setAlignment(Qt.AlignCenter)
        self.lbl_icon.setStyleSheet("""
            font-size: 54px;
            padding: 16px;
            background-color: #0f172a;
            border: 2px dashed #334155;
            border-radius: 12px;
        """)
        layout.addWidget(self.lbl_icon)

        # Instruction / Status prompt
        self.lbl_instruction = QLabel("Ready. Place finger on scanner.")
        self.lbl_instruction.setAlignment(Qt.AlignCenter)
        self.lbl_instruction.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        layout.addWidget(self.lbl_instruction)

        # Quality Meter
        q_layout = QHBoxLayout()
        q_label = QLabel("Quality Score:")
        q_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        q_layout.addWidget(q_label)

        self.quality_bar = QProgressBar()
        self.quality_bar.setRange(0, 100)
        self.quality_bar.setValue(0)
        self.quality_bar.setFixedHeight(14)
        q_layout.addWidget(self.quality_bar)

        self.lbl_quality_val = QLabel("0%")
        self.lbl_quality_val.setStyleSheet("font-weight: 600; color: #94a3b8;")
        q_layout.addWidget(self.lbl_quality_val)

        layout.addLayout(q_layout)

    def set_state_scanning(self, message: str = "Scanning finger... Please hold steady."):
        self.lbl_icon.setText("⚡")
        self.lbl_icon.setStyleSheet("""
            font-size: 54px;
            padding: 16px;
            background-color: #1e3a8a;
            border: 2px solid #3b82f6;
            border-radius: 12px;
        """)
        self.lbl_instruction.setText(message)
        self.lbl_instruction.setStyleSheet("font-weight: 600; font-size: 14px; color: #60a5fa;")

    def set_state_success(self, quality_score: int, message: str = "Capture successful!"):
        self.lbl_icon.setText("✓")
        self.lbl_icon.setStyleSheet("""
            font-size: 54px;
            padding: 16px;
            background-color: #064e3b;
            border: 2px solid #10b981;
            border-radius: 12px;
            color: #10b981;
        """)
        self.lbl_instruction.setText(message)
        self.lbl_instruction.setStyleSheet("font-weight: 600; font-size: 14px; color: #34d399;")
        self.set_quality(quality_score)

    def set_state_error(self, message: str):
        self.lbl_icon.setText("✕")
        self.lbl_icon.setStyleSheet("""
            font-size: 54px;
            padding: 16px;
            background-color: #7f1d1d;
            border: 2px solid #ef4444;
            border-radius: 12px;
            color: #ef4444;
        """)
        self.lbl_instruction.setText(message)
        self.lbl_instruction.setStyleSheet("font-weight: 600; font-size: 14px; color: #f87171;")

    def reset(self, message: str = "Ready. Place finger on scanner."):
        self.lbl_icon.setText("🔍")
        self.lbl_icon.setStyleSheet("""
            font-size: 54px;
            padding: 16px;
            background-color: #0f172a;
            border: 2px dashed #334155;
            border-radius: 12px;
        """)
        self.lbl_instruction.setText(message)
        self.lbl_instruction.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        self.set_quality(0)

    def set_quality(self, score: int):
        self.quality_bar.setValue(score)
        self.lbl_quality_val.setText(f"{score}%")
        if score >= 70:
            self.quality_bar.setStyleSheet("QProgressBar::chunk { background-color: #10b981; }")
        elif score >= 50:
            self.quality_bar.setStyleSheet("QProgressBar::chunk { background-color: #f59e0b; }")
        else:
            self.quality_bar.setStyleSheet("QProgressBar::chunk { background-color: #ef4444; }")
