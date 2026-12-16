"""
DigitalPersona Bridge - 1:N Identification View (Attendance Taking)
"""
import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, QCoreApplication

from app.services.biometric_services import IdentificationService
from app.gui.components.scanner_preview import ScannerPreviewWidget


class IdentificationView(QWidget):
    """1:N rapid biometric identification mode for student attendance logging."""

    def __init__(self, identification_service: IdentificationService, parent=None):
        super().__init__(parent)
        self.identification_service = identification_service
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QVBoxLayout()
        title = QLabel("Fingerprint Identification (1:N Attendance)")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Live one-to-many biometric matching. Automatically records attendance event to offline queue.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(20)

        # Left Column: Scan Trigger & Identified Student Card
        left_box = QVBoxLayout()
        left_box.setSpacing(16)

        btn_card = QFrame()
        btn_card.setProperty("class", "Card")
        b_layout = QVBoxLayout(btn_card)
        self.btn_scan = QPushButton("⚡ Scan Fingerprint for Attendance")
        self.btn_scan.setFixedHeight(50)
        self.btn_scan.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.btn_scan.clicked.connect(self._on_scan_clicked)
        b_layout.addWidget(self.btn_scan)
        left_box.addWidget(btn_card)

        # Student Identification Card
        self.card_student = QFrame()
        self.card_student.setProperty("class", "Card")
        s_layout = QVBoxLayout(self.card_student)
        s_layout.setSpacing(8)

        lbl_card_title = QLabel("IDENTIFIED STUDENT")
        lbl_card_title.setProperty("class", "CardTitle")
        s_layout.addWidget(lbl_card_title)

        self.lbl_student_name = QLabel("No Student Scanned Yet")
        self.lbl_student_name.setStyleSheet("font-size: 18px; font-weight: 700; color: #f8fafc;")
        s_layout.addWidget(self.lbl_student_name)

        self.lbl_student_details = QLabel("Ready for biometric search.")
        self.lbl_student_details.setStyleSheet("color: #94a3b8; font-size: 13px;")
        s_layout.addWidget(self.lbl_student_details)

        self.lbl_match_meta = QLabel("")
        self.lbl_match_meta.setStyleSheet("color: #38bdf8; font-size: 12px; font-weight: 600;")
        s_layout.addWidget(self.lbl_match_meta)

        left_box.addWidget(self.card_student)
        left_box.addStretch()

        content.addLayout(left_box, stretch=3)

        # Right Column: Visual Scanner Widget
        self.scanner_preview = ScannerPreviewWidget()
        content.addWidget(self.scanner_preview, stretch=2)

        layout.addLayout(content)

        # Today's Activity Table
        table_card = QFrame()
        table_card.setProperty("class", "Card")
        t_layout = QVBoxLayout(table_card)

        lbl_tbl = QLabel("Attendance Scans (This Session)")
        lbl_tbl.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        t_layout.addWidget(lbl_tbl)

        self.table_history = QTableWidget(0, 5)
        self.table_history.setHorizontalHeaderLabels(["Time", "Student ID", "Student Name", "Finger", "Score"])
        self.table_history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_history.setFixedHeight(180)
        t_layout.addWidget(self.table_history)

        layout.addWidget(table_card)

    def _on_scan_clicked(self):
        self.scanner_preview.set_state_scanning("Place finger on sensor to identify...")
        QCoreApplication.processEvents()

        try:
            id_res, student, event_id = self.identification_service.identify_and_record_attendance()
            if id_res.matched and student:
                best = id_res.best_candidate
                self.scanner_preview.set_state_success(
                    int(best.confidence_percentage),
                    f"Identified: {student['first_name']} {student['last_name']}!"
                )
                self.lbl_student_name.setText(f"{student['first_name']} {student['last_name']}")
                self.lbl_student_name.setStyleSheet("font-size: 20px; font-weight: 700; color: #10b981;")
                self.lbl_student_details.setText(
                    f"ID: {student['student_id']} | Dept: {student.get('department') or 'General'} | Level: {student.get('academic_level') or '100'}"
                )
                self.lbl_match_meta.setText(
                    f"Match Confidence: {best.confidence_percentage}% | "
                    f"Finger: {best.finger} | "
                    f"Search Time: {id_res.execution_time_ms}ms ({id_res.candidates_searched} candidates) | "
                    f"Event ID: {event_id[:8]}"
                )

                # Add to session table
                row = self.table_history.rowCount()
                self.table_history.insertRow(row)
                now_str = datetime.datetime.now().strftime("%H:%M:%S")
                self.table_history.setItem(row, 0, QTableWidgetItem(now_str))
                self.table_history.setItem(row, 1, QTableWidgetItem(student["student_id"]))
                self.table_history.setItem(row, 2, QTableWidgetItem(f"{student['first_name']} {student['last_name']}"))
                self.table_history.setItem(row, 3, QTableWidgetItem(best.finger))
                self.table_history.setItem(row, 4, QTableWidgetItem(f"{best.confidence_percentage}%"))

            else:
                self.scanner_preview.set_state_error("No matching fingerprint found in gallery.")
                self.lbl_student_name.setText("Fingerprint Not Identified")
                self.lbl_student_name.setStyleSheet("font-size: 18px; font-weight: 700; color: #ef4444;")
                self.lbl_student_details.setText(
                    f"Searched {id_res.candidates_searched} registered templates. No candidate met match threshold."
                )
                self.lbl_match_meta.setText(f"Execution Time: {id_res.execution_time_ms}ms")
        except Exception as e:
            self.scanner_preview.set_state_error(f"Error: {e}")
            self.lbl_student_name.setText("Scan Error")
            self.lbl_student_details.setText(str(e))
