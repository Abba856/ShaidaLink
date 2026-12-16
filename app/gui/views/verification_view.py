"""
DigitalPersona Bridge - 1:1 Verification View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QLineEdit, QMessageBox
)
from PySide6.QtCore import Qt, QCoreApplication

from app.services.biometric_services import VerificationService
from app.database.repositories import StudentRepository
from app.gui.components.scanner_preview import ScannerPreviewWidget


class VerificationView(QWidget):
    """1:1 biometric verification between a candidate scan and selected student's template."""

    def __init__(
        self,
        verification_service: VerificationService,
        student_repo: StudentRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.verification_service = verification_service
        self.student_repo = student_repo
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QVBoxLayout()
        title = QLabel("Fingerprint 1:1 Verification")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Verify a student's identity by comparing a live scan directly against their registered biometric template.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(20)

        # Left Column: Inputs & Result Card
        left_card = QFrame()
        left_card.setProperty("class", "Card")
        l_layout = QVBoxLayout(left_card)
        l_layout.setSpacing(16)

        lbl_prompt = QLabel("Enter Student Identifier to Verify:")
        lbl_prompt.setStyleSheet("font-weight: 600; color: #f8fafc;")
        l_layout.addWidget(lbl_prompt)

        self.txt_student_id = QLineEdit()
        self.txt_student_id.setPlaceholderText("Student ID (e.g. STU-2026-001)")
        l_layout.addWidget(self.txt_student_id)

        self.btn_verify = QPushButton("🔍 Scan & Verify (1:1)")
        self.btn_verify.setFixedHeight(42)
        self.btn_verify.clicked.connect(self._on_verify_clicked)
        l_layout.addWidget(self.btn_verify)

        # Result Details Box
        self.result_box = QFrame()
        self.result_box.setStyleSheet("background-color: #0f172a; border-radius: 8px; padding: 14px; border: 1px solid #334155;")
        r_layout = QVBoxLayout(self.result_box)

        self.lbl_result_headline = QLabel("Awaiting verification...")
        self.lbl_result_headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #94a3b8;")
        r_layout.addWidget(self.lbl_result_headline)

        self.lbl_result_details = QLabel("Results and matching statistics will display here.")
        self.lbl_result_details.setStyleSheet("color: #64748b; font-size: 12px;")
        r_layout.addWidget(self.lbl_result_details)

        l_layout.addWidget(self.result_box)
        l_layout.addStretch()

        content.addWidget(left_card, stretch=3)

        # Right Column: Scanner Preview
        self.scanner_preview = ScannerPreviewWidget()
        content.addWidget(self.scanner_preview, stretch=2)

        layout.addLayout(content)

    def _on_verify_clicked(self):
        student_id = self.txt_student_id.text().strip()
        if not student_id:
            QMessageBox.warning(self, "Input Error", "Please specify a Student ID.")
            return

        student = self.student_repo.get_student_by_id(student_id)
        if not student:
            self.lbl_result_headline.setText("Student Not Found")
            self.lbl_result_headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #ef4444;")
            self.lbl_result_details.setText(f"Student ID '{student_id}' does not exist in local records.")
            return

        self.scanner_preview.set_state_scanning("Place finger on optical sensor for verification...")
        QCoreApplication.processEvents()

        try:
            res = self.verification_service.verify_student(student_id)
            if res.matched:
                self.scanner_preview.set_state_success(
                    int(res.confidence_percentage),
                    f"Verified Successfully! Match Confidence: {res.confidence_percentage}%"
                )
                self.lbl_result_headline.setText("✓ VERIFIED SUCCESSFULLY")
                self.lbl_result_headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #10b981;")
                self.lbl_result_details.setText(
                    f"Student: {student['first_name']} {student['last_name']} ({student['student_id']})\n"
                    f"Match Confidence: {res.confidence_percentage}%\n"
                    f"Dissimilarity Score: {res.dissimilarity_score} (FAR: {res.false_match_rate:.6f})"
                )
            else:
                self.scanner_preview.set_state_error("Fingerprint not recognized.")
                self.lbl_result_headline.setText("✕ VERIFICATION FAILED")
                self.lbl_result_headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #ef4444;")
                self.lbl_result_details.setText(
                    f"Scanned finger does not match registered templates for student '{student_id}'.\n"
                    f"Dissimilarity Score: {res.dissimilarity_score}"
                )
        except Exception as e:
            self.scanner_preview.set_state_error(f"Error: {e}")
            self.lbl_result_headline.setText("Error During Verification")
            self.lbl_result_headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #f59e0b;")
            self.lbl_result_details.setText(str(e))
