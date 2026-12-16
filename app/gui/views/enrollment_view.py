"""
DigitalPersona Bridge - Fingerprint Enrollment View
Dedicated workflow for capturing 4 progressive samples and generating an encrypted template.
"""
from typing import List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QLineEdit, QComboBox, QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt, QCoreApplication

from app.hardware.sdk_types import CaptureResult
from app.services.biometric_services import EnrollmentService, FingerprintCaptureService
from app.database.repositories import StudentRepository
from app.gui.components.finger_selector import FingerSelector
from app.gui.components.scanner_preview import ScannerPreviewWidget
from app.core.exceptions import (
    ScannerNotFoundError,
    CaptureQualityError,
    CaptureTimeoutError,
    DuplicateFingerprintError,
    RecordNotFoundError,
)


class EnrollmentView(QWidget):
    """Enrollment GUI with 4-sample progress indicator, student lookup, and encryption pipeline."""

    def __init__(
        self,
        enrollment_service: EnrollmentService,
        capture_service: FingerprintCaptureService,
        student_repo: StudentRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.enrollment_service = enrollment_service
        self.capture_service = capture_service
        self.student_repo = student_repo

        self._collected_samples: List[CaptureResult] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QVBoxLayout()
        title = QLabel("Fingerprint Enrollment")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Enroll student fingerprints into the encrypted local database (requires 4 high-quality scans per finger).")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Main Split
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # Left Column: Form & Step Progress
        form_card = QFrame()
        form_card.setProperty("class", "Card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setSpacing(16)

        # 1. Student Selection
        lbl_std = QLabel("1. Target Student Identifier:")
        lbl_std.setStyleSheet("font-weight: 600; color: #f8fafc;")
        form_layout.addWidget(lbl_std)

        self.txt_student_id = QLineEdit()
        self.txt_student_id.setPlaceholderText("Enter Student ID / Matric Number (e.g. STU-2026-001)")
        self.txt_student_id.textChanged.connect(self._on_student_id_changed)
        form_layout.addWidget(self.txt_student_id)

        self.lbl_student_status = QLabel("Enter student ID to verify registration.")
        self.lbl_student_status.setStyleSheet("color: #94a3b8; font-size: 12px;")
        form_layout.addWidget(self.lbl_student_status)

        # 2. Finger Selector
        lbl_finger = QLabel("2. Select Finger to Enroll:")
        lbl_finger.setStyleSheet("font-weight: 600; color: #f8fafc;")
        form_layout.addWidget(lbl_finger)

        self.finger_selector = FingerSelector()
        self.finger_selector.finger_selected.connect(lambda f: self._reset_enrollment())
        form_layout.addWidget(self.finger_selector)

        # 3. 4-Sample Progressive Meter
        lbl_samples = QLabel("3. Enrollment Progress (4 Samples Required):")
        lbl_samples.setStyleSheet("font-weight: 600; color: #f8fafc;")
        form_layout.addWidget(lbl_samples)

        self.sample_progress = QProgressBar()
        self.sample_progress.setRange(0, 4)
        self.sample_progress.setValue(0)
        self.sample_progress.setFormat("Sample %v of 4")
        self.sample_progress.setFixedHeight(22)
        form_layout.addWidget(self.sample_progress)

        # Buttons
        btn_layout = QHBoxLayout()
        self.btn_capture_step = QPushButton("📸 Capture Sample")
        self.btn_capture_step.setFixedHeight(40)
        self.btn_capture_step.clicked.connect(self._on_capture_step_clicked)
        btn_layout.addWidget(self.btn_capture_step)

        self.btn_reset = QPushButton("Reset Workflow")
        self.btn_reset.setProperty("class", "SecondaryButton")
        self.btn_reset.setFixedHeight(40)
        self.btn_reset.clicked.connect(self._reset_enrollment)
        btn_layout.addWidget(self.btn_reset)

        form_layout.addLayout(btn_layout)
        form_layout.addStretch()

        content_layout.addWidget(form_card, stretch=3)

        # Right Column: Visual Scanner Widget
        self.scanner_preview = ScannerPreviewWidget()
        content_layout.addWidget(self.scanner_preview, stretch=2)

        layout.addLayout(content_layout)

    def _on_student_id_changed(self, text: str):
        std_id = text.strip()
        if not std_id:
            self.lbl_student_status.setText("Enter student ID to verify registration.")
            self.lbl_student_status.setStyleSheet("color: #94a3b8; font-size: 12px;")
            return

        student = self.student_repo.get_student_by_id(std_id)
        if student:
            self.lbl_student_status.setText(f"✓ Found: {student['first_name']} {student['last_name']} ({student.get('department') or 'General'})")
            self.lbl_student_status.setStyleSheet("color: #10b981; font-weight: 600; font-size: 12px;")
        else:
            self.lbl_student_status.setText("⚠ Student ID not found in local registry. You can still enroll if authorized.")
            self.lbl_student_status.setStyleSheet("color: #f59e0b; font-size: 12px;")

    def _reset_enrollment(self):
        self._collected_samples.clear()
        self.sample_progress.setValue(0)
        self.scanner_preview.reset("Ready. Place finger on scanner for Sample 1 of 4.")
        self.btn_capture_step.setEnabled(True)
        self.btn_capture_step.setText("📸 Capture Sample")

    def _on_capture_step_clicked(self):
        student_id = self.txt_student_id.text().strip()
        if not student_id:
            QMessageBox.warning(self, "Input Error", "Please provide a Student ID first.")
            return

        # Ensure student exists in local DB or auto-create a stub record for them
        student = self.student_repo.get_student_by_id(student_id)
        if not student:
            # Auto-register student so enrollment can proceed seamlessly
            self.student_repo.create_student(
                student_id=student_id,
                first_name="Student",
                last_name=student_id,
            )

        step_idx = len(self._collected_samples) + 1
        self.scanner_preview.set_state_scanning(f"Capturing Sample {step_idx} of 4... Place finger and hold.")
        QCoreApplication.processEvents()

        try:
            sample = self.capture_service.capture_sample(timeout_ms=5000)
            self._collected_samples.append(sample)
            self.sample_progress.setValue(len(self._collected_samples))

            if len(self._collected_samples) < 4:
                next_step = len(self._collected_samples) + 1
                self.scanner_preview.set_state_success(
                    sample.score,
                    f"Sample {len(self._collected_samples)}/4 Captured (Score: {sample.score}%). Lift and place again for Sample {next_step}."
                )
            else:
                # All 4 samples collected! Complete enrollment
                self._finalize_enrollment(student_id)

        except CaptureTimeoutError:
            self.scanner_preview.set_state_error("Scan timed out waiting for finger. Try again.")
        except CaptureQualityError as qe:
            self.scanner_preview.set_state_error(f"Quality too low: {qe}")
        except ScannerNotFoundError:
            self.scanner_preview.set_state_error("Scanner disconnected! Check USB connection.")
        except Exception as e:
            self.scanner_preview.set_state_error(f"Error: {e}")

    def _finalize_enrollment(self, student_id: str):
        finger = self.finger_selector.get_selected_finger()
        self.scanner_preview.set_state_scanning("Processing minutiae template and checking for duplicates...")
        QCoreApplication.processEvents()

        try:
            res = self.enrollment_service.enroll_student_finger(
                student_id=student_id,
                finger_position=finger,
                samples=self._collected_samples,
                operator_id="admin",
            )
            if res.success:
                self.scanner_preview.set_state_success(
                    res.quality_score,
                    f"Enrollment Complete! {finger} encrypted and stored."
                )
                self.btn_capture_step.setEnabled(False)
                self.btn_capture_step.setText("✓ Enrollment Finished")
                QMessageBox.information(
                    self,
                    "Enrollment Success",
                    f"Fingerprint ({finger}) enrolled successfully for student {student_id}!\n"
                    f"Average Quality: {res.quality_score}/100\n"
                    f"Biometric template has been encrypted with AES-256-GCM."
                )
            else:
                self.scanner_preview.set_state_error(res.error_message or "Enrollment generation failed.")
        except DuplicateFingerprintError as dup:
            self.scanner_preview.set_state_error(str(dup))
            QMessageBox.critical(self, "Duplicate Biometric Detected", str(dup))
            self._reset_enrollment()
        except Exception as ex:
            self.scanner_preview.set_state_error(f"Failed: {ex}")
            QMessageBox.critical(self, "Enrollment Error", f"Biometric persistence error:\n{ex}")
