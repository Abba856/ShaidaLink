"""
DigitalPersona Bridge - Standalone Desktop Application Entry Point
"""
import sys
import os
import argparse
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from app.core.config import config, AppConfig
from app.core.logging_setup import setup_logging
from app.database.connection import DatabaseConnection
from app.database.migrations import initialize_database
from app.security.crypto import BiometricCrypto
from app.hardware.device_manager import DeviceManager
from app.api.client import AttendanceAPIClient
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    EnrollmentHistoryRepository,
    DeviceRepository,
    SyncLogRepository,
    SettingsRepository,
    AuditLogRepository,
)
from app.services.biometric_services import (
    FingerprintCaptureService,
    EnrollmentService,
    VerificationService,
    IdentificationService,
)
from app.services.sync_service import SynchronizationService
from app.gui.windows.main_window import MainWindow


def parse_arguments():
    parser = argparse.ArgumentParser(description="DigitalPersona Bridge Desktop Application")
    parser.add_argument("--mock", action="store_true", help="Force mock hardware adapter simulation mode")
    parser.add_argument("--db", type=str, default=None, help="Path to SQLite database file")
    parser.add_argument("--sdk-path", type=str, default=None, help="Custom path to DigitalPersona native SDK libraries")
    parser.add_argument("--headless-test", action="store_true", help="Run self-test diagnostics without opening GUI window")
    return parser.parse_args()


def main():
    args = parse_arguments()

    # Load configuration
    app_config = config
    if args.mock:
        app_config.FORCE_MOCK_HARDWARE = True
    if args.db:
        app_config.DB_PATH_OVERRIDE = args.db
    if args.sdk_path:
        app_config.SDK_OVERRIDE_PATH = args.sdk_path

    # Initialize logging
    logger = setup_logging(
        log_dir=app_config.logs_dir,
        log_level=app_config.LOG_LEVEL,
        console=True
    )
    logger.info("==================================================")
    logger.info(f"Starting {app_config.APP_NAME} v{app_config.APP_VERSION}")
    logger.info(f"Operating System: {sys.platform}")
    logger.info(f"Database Path: {app_config.db_path}")
    logger.info("==================================================")

    # Initialize SQLite Database & apply schema migrations
    db_conn = DatabaseConnection(app_config.db_path)
    initialize_database(db_conn)

    # Initialize Cryptography
    crypto = BiometricCrypto(
        key_file_path=app_config.key_file_path,
        env_key=app_config.ENCRYPTION_KEY_ENV
    )

    # Initialize Repositories
    student_repo = StudentRepository(db_conn)
    template_repo = TemplateRepository(db_conn, crypto)
    attendance_repo = AttendanceQueueRepository(db_conn)
    history_repo = EnrollmentHistoryRepository(db_conn)
    device_repo = DeviceRepository(db_conn)
    sync_log_repo = SyncLogRepository(db_conn)
    settings_repo = SettingsRepository(db_conn)
    audit_repo = AuditLogRepository(db_conn)

    # Initialize Hardware Device Manager
    device_manager = DeviceManager(
        force_mock=app_config.FORCE_MOCK_HARDWARE,
        custom_sdk_path=app_config.SDK_OVERRIDE_PATH
    )

    # Initialize REST API Client
    api_client = AttendanceAPIClient(
        base_url=settings_repo.get("API_BASE_URL", app_config.API_BASE_URL),
        device_id=settings_repo.get("DEVICE_ID", app_config.DEVICE_ID),
        api_token=settings_repo.get("API_TOKEN", app_config.API_TOKEN),
        timeout=app_config.API_TIMEOUT,
        verify_ssl=app_config.API_VERIFY_SSL,
    )

    # Initialize Application Services
    capture_service = FingerprintCaptureService(
        device_manager=device_manager,
        min_quality=app_config.MIN_SAMPLE_QUALITY
    )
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
        device_id=app_config.DEVICE_ID,
    )
    sync_service = SynchronizationService(
        api_client=api_client,
        student_repo=student_repo,
        attendance_repo=attendance_repo,
        sync_log_repo=sync_log_repo,
        settings_repo=settings_repo,
    )

    # Self-test diagnostic mode for automated checks
    if args.headless_test:
        logger.info("Executing headless diagnostic verification...")
        status = device_manager.get_status()
        logger.info(f"Hardware Status: {status}")
        logger.info(f"Is Mock: {device_manager.is_mock}")
        logger.info("Headless verification completed successfully.")
        return 0

    # Start PySide6 Desktop Application
    app = QApplication(sys.argv)
    app.setApplicationName(app_config.APP_NAME)
    app.setApplicationVersion(app_config.APP_VERSION)

    window = MainWindow(
        device_manager=device_manager,
        db_conn=db_conn,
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

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
