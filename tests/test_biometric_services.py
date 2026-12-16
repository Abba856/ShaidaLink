"""
Automated Pytest Suite - Biometric Application Services
Tests Enrollment (4 samples), 1:1 Verification, and 1:N Identification.
"""
import pytest
from pathlib import Path

from app.database.connection import DatabaseConnection
from app.database.migrations import initialize_database
from app.security.crypto import BiometricCrypto
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    EnrollmentHistoryRepository,
    AuditLogRepository,
)
from app.hardware.device_manager import DeviceManager
from app.hardware.mock_adapter import MockDigitalPersonaAdapter
from app.services.biometric_services import (
    FingerprintCaptureService,
    EnrollmentService,
    VerificationService,
    IdentificationService,
)
from app.core.exceptions import EnrollmentIncompleteError, DuplicateFingerprintError


@pytest.fixture
def env(tmp_path: Path):
    db_file = tmp_path / "bio_test.sqlite3"
    key_file = tmp_path / "bio_test.key"

    db = DatabaseConnection(db_file)
    initialize_database(db)

    crypto = BiometricCrypto(key_file_path=key_file)
    student_repo = StudentRepository(db)
    template_repo = TemplateRepository(db, crypto)
    attendance_repo = AttendanceQueueRepository(db)
    history_repo = EnrollmentHistoryRepository(db)
    audit_repo = AuditLogRepository(db)

    device_manager = DeviceManager(force_mock=True)
    device_manager.connect()
    # Fast mock adapter without sleep
    if isinstance(device_manager.adapter, MockDigitalPersonaAdapter):
        device_manager.adapter._simulate_latency = False

    capture_service = FingerprintCaptureService(device_manager, min_quality=50)

    enrollment_service = EnrollmentService(
        device_manager=device_manager,
        capture_service=capture_service,
        student_repo=student_repo,
        template_repo=template_repo,
        history_repo=history_repo,
        audit_repo=audit_repo,
    )

    verification_service = VerificationService(
        device_manager=device_manager,
        capture_service=capture_service,
        student_repo=student_repo,
        template_repo=template_repo,
    )

    identification_service = IdentificationService(
        device_manager=device_manager,
        capture_service=capture_service,
        student_repo=student_repo,
        template_repo=template_repo,
        attendance_repo=attendance_repo,
        device_id="TEST-TERMINAL-01",
    )

    return {
        "db": db,
        "crypto": crypto,
        "student_repo": student_repo,
        "template_repo": template_repo,
        "attendance_repo": attendance_repo,
        "history_repo": history_repo,
        "device_manager": device_manager,
        "capture_service": capture_service,
        "enrollment_service": enrollment_service,
        "verification_service": verification_service,
        "identification_service": identification_service,
    }


def test_enrollment_workflow_and_validation(env):
    student_repo = env["student_repo"]
    enrollment_service = env["enrollment_service"]
    capture_service = env["capture_service"]

    # Register student
    student_repo.create_student("STU-100", "Nikola", "Tesla")

    # 1. Less than 4 samples must fail
    samples = [capture_service.capture_sample() for _ in range(3)]
    with pytest.raises(EnrollmentIncompleteError):
        enrollment_service.enroll_student_finger("STU-100", "Right Index", samples)

    # 2. 4 valid samples succeeds
    samples.append(capture_service.capture_sample())
    res = enrollment_service.enroll_student_finger("STU-100", "Right Index", samples)
    assert res.success is True
    assert res.samples_collected == 4
    assert res.enrolled_fmd is not None

    # Verify template was saved and history logged
    templates = env["template_repo"].get_student_templates("STU-100")
    assert len(templates) == 1
    assert templates[0]["finger_position"] == "Right Index"

    history = env["history_repo"].get_history_for_student("STU-100")
    assert len(history) == 1
    assert history[0]["action"] == "ENROLL"


def test_1_to_1_verification(env):
    student_repo = env["student_repo"]
    enrollment_service = env["enrollment_service"]
    verification_service = env["verification_service"]
    device_manager = env["device_manager"]

    student_repo.create_student("STU-200", "Marie", "Curie")

    # Set mock adapter identity seed
    mock_adapter = device_manager.adapter
    mock_adapter.simulated_finger_identity = "curie_finger"

    # Collect 4 samples and enroll
    samples = [env["capture_service"].capture_sample() for _ in range(4)]
    enrollment_service.enroll_student_finger("STU-200", "Right Thumb", samples)

    # 1. Verify with matching finger
    v_res = verification_service.verify_student("STU-200")
    assert v_res.matched is True
    assert v_res.confidence_percentage > 90

    # 2. Verify with different finger identity
    mock_adapter.simulated_finger_identity = "unknown_impostor"
    v_fail = verification_service.verify_student("STU-200")
    assert v_fail.matched is False


def test_1_to_n_identification_and_attendance(env):
    student_repo = env["student_repo"]
    enrollment_service = env["enrollment_service"]
    identification_service = env["identification_service"]
    attendance_repo = env["attendance_repo"]
    device_manager = env["device_manager"]
    mock_adapter = device_manager.adapter

    # Enroll two students
    student_repo.create_student("STU-301", "Isaac", "Newton")
    mock_adapter.simulated_finger_identity = "newton_print"
    samples_newton = [env["capture_service"].capture_sample() for _ in range(4)]
    enrollment_service.enroll_student_finger("STU-301", "Right Index", samples_newton)

    student_repo.create_student("STU-302", "Albert", "Einstein")
    mock_adapter.simulated_finger_identity = "einstein_print"
    samples_einstein = [env["capture_service"].capture_sample() for _ in range(4)]
    enrollment_service.enroll_student_finger("STU-302", "Right Index", samples_einstein)

    # Now test 1:N Identification for Newton
    mock_adapter.simulated_finger_identity = "newton_print"
    id_res, student, event_id = identification_service.identify_and_record_attendance(session_id="CS101-LEC")

    assert id_res.matched is True
    assert student is not None
    assert student["student_id"] == "STU-301"
    assert student["last_name"] == "Newton"
    assert event_id is not None

    # Check that attendance event was enqueued in offline queue
    pending = attendance_repo.get_pending_events()
    assert len(pending) == 1
    assert pending[0]["student_id"] == "STU-301"
    assert pending[0]["session_id"] == "CS101-LEC"
    assert pending[0]["sync_status"] == "PENDING"
