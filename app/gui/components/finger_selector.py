"""
DigitalPersona Bridge - Finger Selector Component
Allows operator to select target finger for biometric enrollment or verification.
"""
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QButtonGroup
from PySide6.QtCore import Signal
from app.hardware.sdk_types import FingerPosition


class FingerSelector(QWidget):
    """Component for selecting which finger is being enrolled or verified."""

    finger_selected = Signal(str)

    FINGERS = [
        ("Right Index", "☝️ Right Index"),
        ("Right Thumb", "👍 Right Thumb"),
        ("Left Index", "☝️ Left Index"),
        ("Left Thumb", "👍 Left Thumb"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)

        for pos, label in self.FINGERS:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("class", "SecondaryButton")
            btn.setStyleSheet("""
                QPushButton:checked {
                    background-color: #2563eb;
                    color: #ffffff;
                    border: 1px solid #3b82f6;
                    font-weight: bold;
                }
            """)
            btn.clicked.connect(lambda checked, p=pos: self._on_clicked(p))
            layout.addWidget(btn)
            self.btn_group.addButton(btn)

        # Default select Right Index
        first_btn = self.btn_group.buttons()[0]
        first_btn.setChecked(True)
        self._current_selection = "Right Index"

    def _on_clicked(self, finger_name: str):
        self._current_selection = finger_name
        self.finger_selected.emit(finger_name)

    def get_selected_finger(self) -> str:
        return self._current_selection

    def set_selected_finger(self, finger_name: str):
        for btn in self.btn_group.buttons():
            if finger_name in btn.text():
                btn.setChecked(True)
                self._current_selection = finger_name
                break
