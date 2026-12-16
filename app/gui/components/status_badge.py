"""
DigitalPersona Bridge - Status Badge Component
Displays modern pill badges with colored LED indicator dots.
"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel
from PySide6.QtCore import Qt


class StatusBadge(QFrame):
    """Visual status pill badge with status text and indicator dot."""

    COLOR_MAP = {
        "success": ("#10b981", "#064e3b", "#a7f3d0"),  # Dot, bg, text
        "warning": ("#f59e0b", "#78350f", "#fde68a"),
        "danger": ("#ef4444", "#7f1d1d", "#fecaca"),
        "info": ("#3b82f6", "#1e3a8a", "#bfdbfe"),
        "neutral": ("#64748b", "#1e293b", "#cbd5e1"),
    }

    def __init__(self, text: str = "Unknown", variant: str = "neutral", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(6)

        # Dot
        self.dot = QLabel("●")
        self.dot.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.dot)

        # Text
        self.lbl_text = QLabel(text)
        self.lbl_text.setStyleSheet("font-weight: 600; font-size: 11px;")
        layout.addWidget(self.lbl_text)

        self.set_status(text, variant)

    def set_status(self, text: str, variant: str = "neutral"):
        self.lbl_text.setText(text)
        dot_color, bg_color, text_color = self.COLOR_MAP.get(variant, self.COLOR_MAP["neutral"])

        self.dot.setStyleSheet(f"color: {dot_color}; font-size: 10px;")
        self.lbl_text.setStyleSheet(f"color: {text_color}; font-weight: 600; font-size: 11px;")
        self.setStyleSheet(
            f"background-color: {bg_color}; border: 1px solid {dot_color}40; border-radius: 12px;"
        )
