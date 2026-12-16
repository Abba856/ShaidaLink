"""
Automated Pytest Suite - PySide6 GUI Offscreen Tests
"""
import os
import pytest
from pathlib import Path
from PySide6.QtWidgets import QApplication

# Force offscreen QPA platform for headless testing environments
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from app.database.connection import DatabaseConnection
from app.database.migrations import initialize_database
from app.security.crypto import BiometricCrypto
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    EnrollmentHistoryRepository,
    SyncLogRepository,
    SettingsRepository,
    AuditLogRepository,
)
from app.hardware.device_manager import DeviceManager
from app.services.biometric_services import (
    FingerprintCaptureService,
    EnrollmentService,
    VerificationService,
    IdentificationService,
)
from app.services.sync_service import SynchronizationService
from app.api.client import AttendanceAPIClient
from app.gui.windows.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_instantiation_and_navigation(qapp, tmp_path: Path):
    db_file = tmp_path / "gui_test.sqlite3"
    key_file = tmp_path / "gui_test.key"

    db = DatabaseConnection(db_file)
    initialize_database(db)

    crypto = BiometricCrypto(key_file_path=key_file)
    student_repo = StudentRepository(db)
    template_repo = TemplateRepository(db, crypto)
    attendance_repo = AttendanceQueueRepository(db)
    history_repo = EnrollmentHistoryRepository(db)
    sync_log_repo = SyncLogRepository(db)
    settings_repo = SettingsRepository(db)
    audit_repo = AuditLogRepository(db)

    device_manager = DeviceManager(force_mock=True)

    capture_service = FingerprintCaptureService(device_manager)
    enrollment_service = EnrollmentService(
        device_manager, capture_service, student_repo, template_repo, history_repo, audit_repo
    )
    verification_service = VerificationService(
        device_manager, capture_service, student_repo, template_repo
    )
    identification_service = IdentificationService(
        device_manager, capture_service, student_repo, template_repo, attendance_repo
    )
    api_client = AttendanceAPIClient("http://localhost:8000/api", "TEST-01")
    sync_service = SynchronizationService(
        api_client, student_repo, attendance_repo, sync_log_repo, settings_repo
    )

    window = MainWindow(
        device_manager=device_manager,
        db_conn=db,
        student_repo=student_repo,
        template_repo=template_repo,
        attendance_repo=attendance_repo,
        history_repo=history_repo,
        sync_log_repo=sync_log_repo,
        settings_repo=settings_repo,
        audit_repo=audit_repo,
        capture_service=capture_service,
        enrollment_service=enrollment_service,
        verification_service=verification_service,
        identification_service=identification_service,
        sync_service=sync_service,
    )

    assert window.windowTitle().startswith("DigitalPersona Bridge")

    # Test view switching
    for view_name in [
        "Dashboard",
        "Device Management",
        "Fingerprint Enrollment",
        "Fingerprint Verification",
        "Fingerprint Identification",
        "Student Biometrics",
        "Synchronization",
        "Activity Logs",
        "Settings",
        "About",
    ]:
        window.switch_view(view_name)
        assert window.lbl_view_title.text() == view_name

    window.close()
