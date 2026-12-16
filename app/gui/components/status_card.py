"""
DigitalPersona Bridge - Status Metric Card Component
"""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QHBoxLayout
from PySide6.QtCore import Qt


class MetricCard(QFrame):
    """Modern metric KPI card for dashboard displays."""

    def __init__(self, title: str, initial_value: str = "0", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setProperty("class", "Card")
        self.setObjectName("MetricCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        # Title
        self.lbl_title = QLabel(title)
        self.lbl_title.setProperty("class", "CardTitle")
        layout.addWidget(self.lbl_title)

        # Value
        self.lbl_value = QLabel(initial_value)
        self.lbl_value.setProperty("class", "CardValue")
        layout.addWidget(self.lbl_value)

        # Subtitle
        self.lbl_subtitle = QLabel(subtitle)
        self.lbl_subtitle.setProperty("class", "CardSubtitle")
        layout.addWidget(self.lbl_subtitle)

    def set_value(self, value: str):
        self.lbl_value.setText(str(value))

    def set_subtitle(self, subtitle: str):
        self.lbl_subtitle.setText(subtitle)
