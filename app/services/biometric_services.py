"""
DigitalPersona Bridge - Biometric Application Services
Includes Capture, Enrollment, 1:1 Verification, and 1:N Identification Services.
"""
import time
import logging
from typing import List, Dict, Optional, Tuple, Callable

from app.hardware.device_manager import DeviceManager
from app.hardware.sdk_types import (
    CaptureResult,
    TemplateResult,
    EnrollmentResult,
    VerificationResult,
    IdentificationResult,
    FingerPosition,
    DPFJ_PROBABILITY_ONE,
)
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    EnrollmentHistoryRepository,
    AttendanceQueueRepository,
    AuditLogRepository,
)
from app.core.exceptions import (
    ScannerNotFoundError,
    CaptureQualityError,
    CaptureTimeoutError,
    DuplicateFingerprintError,
    RecordNotFoundError,
    EnrollmentIncompleteError,
)

logger = logging.getLogger("DPBridge.Biometrics")


class FingerprintCaptureService:
    """Manages single-sample capture operations from the biometric scanner."""

    def __init__(self, device_manager: DeviceManager, min_quality: int = 50):
        self.manager = device_manager
        self.min_quality = min_quality

    def capture_sample(self, timeout_ms: int = 5000) -> CaptureResult:
        """Captures a fingerprint sample and validates optical quality thresholds."""
        status = self.manager.get_status()
        if not status.is_connected:
            raise ScannerNotFoundError("Fingerprint scanner is not connected.")

        result = self.manager.capture(timeout_ms=timeout_ms)
        if not result.success:
            if result.quality_name == "TIMED_OUT":
                raise CaptureTimeoutError(f"Fingerprint scan timed out ({timeout_ms}ms).")
            raise CaptureQualityError(f"Capture rejected: {result.quality_name}")

        if result.score < self.min_quality:
            raise CaptureQualityError(
                f"Sample quality score ({result.score}/100) below acceptable threshold ({self.min_quality}/100)."
            )

        return result


class EnrollmentService:
    """
    Orchestrates the multi-sample enrollment workflow (4 samples required by DP SDK standard),
    performs duplicate detection, and securely persists encrypted biometric templates.
    """

    def __init__(
        self,
        device_manager: DeviceManager,
        capture_service: FingerprintCaptureService,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
        history_repo: EnrollmentHistoryRepository,
        audit_repo: AuditLogRepository,
    ):
        self.manager = device_manager
        self.capture_service = capture_service
        self.student_repo = student_repo
        self.template_repo = template_repo
        self.history_repo = history_repo
        self.audit_repo = audit_repo

    def enroll_student_finger(
        self,
        student_id: str,
        finger_position: str,
        samples: List[CaptureResult],
        operator_id: str = "admin",
        force_replace: bool = True,
    ) -> EnrollmentResult:
        """
        Validates samples, checks for duplicate enrollment across other students,
        generates the master template, and saves the encrypted record.
        """
        student = self.student_repo.get_student_by_id(student_id)
        if not student:
            raise RecordNotFoundError(f"Student with ID '{student_id}' does not exist.")

        if len(samples) < 4:
            raise EnrollmentIncompleteError(f"Enrollment requires 4 valid samples (provided {len(samples)}).")

        # 1. Hardware enrollment creation
        enrollment_res = self.manager.enroll(samples)
        if not enrollment_res.success or not enrollment_res.enrolled_fmd:
            return enrollment_res

        master_fmd = enrollment_res.enrolled_fmd

        # 2. Duplicate Detection: Check if this template matches another student's registered template
        duplicate = self.template_repo.check_duplicate_template(master_fmd, exclude_student_id=student_id)
        if duplicate:
            raise DuplicateFingerprintError(
                f"This fingerprint is already registered to student '{duplicate['student_id']}' ({duplicate['finger_position']})."
            )

        # 3. Save Encrypted Template to Database
        self.template_repo.save_template(
            student_id=student_id,
            finger_position=finger_position,
            raw_template_bytes=master_fmd,
            quality_score=enrollment_res.quality_score,
            template_format="DPFJ_FMD_DP_REG_FEATURES",
        )

        # 4. Audit & History Logging
        device_name = self.manager.active_device.product_name if self.manager.active_device else "Unknown"
        self.history_repo.record_action(
            student_id=student_id,
            finger_position=finger_position,
            device_id=device_name,
            samples_count=len(samples),
            average_quality=enrollment_res.quality_score,
            action="ENROLL",
            operator_id=operator_id,
        )

        self.audit_repo.log_action(
            action="ENROLL_BIOMETRIC",
            entity_type="BIOMETRIC",
            entity_id=f"{student_id}:{finger_position}",
            operator=operator_id,
            details=f"Successfully enrolled {finger_position} with quality {enrollment_res.quality_score}/100.",
        )

        logger.info(f"Student {student_id} ({finger_position}) successfully enrolled and template encrypted.")
        return enrollment_res


class VerificationService:
    """Performs 1:1 biometric comparison between a live fingerprint scan and a student's enrolled template."""

    def __init__(
        self,
        device_manager: DeviceManager,
        capture_service: FingerprintCaptureService,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
    ):
        self.manager = device_manager
        self.capture_service = capture_service
        self.student_repo = student_repo
        self.template_repo = template_repo

    def verify_student(
        self, student_id: str, candidate_sample: Optional[CaptureResult] = None, far_threshold: Optional[int] = None
    ) -> VerificationResult:
        """Compares a candidate fingerprint scan against all enrolled fingers of the target student."""
        student = self.student_repo.get_student_by_id(student_id)
        if not student:
            raise RecordNotFoundError(f"Student '{student_id}' not found.")

        registered_templates = self.template_repo.get_student_templates(student_id, active_only=True)
        if not registered_templates:
            return VerificationResult(
                matched=False,
                dissimilarity_score=DPFJ_PROBABILITY_ONE,
                false_match_rate=1.0,
                confidence_percentage=0.0,
                matched_student_id=None,
            )

        # Capture live sample if not passed in
        sample = candidate_sample or self.capture_service.capture_sample()
        if not sample.fmd_candidate:
            t_res = self.manager.extract_template(sample)
            cand_fmd = t_res.fmd_bytes
        else:
            cand_fmd = sample.fmd_candidate

        best_result = VerificationResult(
            matched=False,
            dissimilarity_score=DPFJ_PROBABILITY_ONE,
            false_match_rate=1.0,
            confidence_percentage=0.0,
        )

        # Check against each enrolled finger of this student
        for tmpl in registered_templates:
            ref_fmd = tmpl["raw_template"]
            res = self.manager.verify(cand_fmd, ref_fmd, far_threshold)
            if res.matched and (res.dissimilarity_score < best_result.dissimilarity_score):
                best_result = VerificationResult(
                    matched=True,
                    dissimilarity_score=res.dissimilarity_score,
                    false_match_rate=res.false_match_rate,
                    confidence_percentage=res.confidence_percentage,
                    matched_student_id=student_id,
                )

        return best_result


class IdentificationService:
    """
    Performs 1:N identification (one-to-many biometric search).
    Primary engine for attendance tracking.
    """

    def __init__(
        self,
        device_manager: DeviceManager,
        capture_service: FingerprintCaptureService,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
        attendance_repo: AttendanceQueueRepository,
        device_id: str = "DP-TERMINAL-001",
    ):
        self.manager = device_manager
        self.capture_service = capture_service
        self.student_repo = student_repo
        self.template_repo = template_repo
        self.attendance_repo = attendance_repo
        self.device_id = device_id

    def identify_and_record_attendance(
        self,
        session_id: Optional[str] = None,
        candidate_sample: Optional[CaptureResult] = None,
        far_threshold: Optional[int] = None,
    ) -> Tuple[IdentificationResult, Optional[Dict[str, Any]], Optional[str]]:
        """
        1. Captures live fingerprint.
        2. Searches against all active local enrolled templates.
        3. If matched: enqueues offline attendance record and returns student info.
        Returns: (IdentificationResult, StudentDict or None, EventID or None)
        """
        sample = candidate_sample or self.capture_service.capture_sample()
        if not sample.fmd_candidate:
            t_res = self.manager.extract_template(sample)
            cand_fmd = t_res.fmd_bytes
        else:
            cand_fmd = sample.fmd_candidate

        # Load active gallery from local DB (decrypted in memory)
        gallery = self.template_repo.get_all_active_templates_gallery()
        if not gallery:
            logger.warning("Identification attempted with empty biometric gallery.")
            return (
                IdentificationResult(False, None, [], 0, 0.0),
                None,
                None,
            )

        id_result = self.manager.identify(cand_fmd, gallery, far_threshold)

        student_info = None
        event_id = None

        if id_result.matched and id_result.best_candidate:
            matched_id = id_result.best_candidate.student_id
            student_info = self.student_repo.get_student_by_id(matched_id)

            # Enqueue attendance event into offline resilient queue
            event_id = self.attendance_repo.enqueue_event(
                student_id=matched_id,
                device_id=self.device_id,
                session_id=session_id,
                verification_score=id_result.best_candidate.dissimilarity_score,
            )
            logger.info(f"Attendance recorded for {matched_id} (Event: {event_id}).")

        return id_result, student_info, event_id
