"""
Automated Pytest Suite - Synchronization & Offline Queue
"""
import pytest
from pathlib import Path
from unittest.mock import MagicMock

from app.database.connection import DatabaseConnection
from app.database.migrations import initialize_database
from app.database.repositories import (
    StudentRepository,
    AttendanceQueueRepository,
    SyncLogRepository,
    SettingsRepository,
)
from app.services.sync_service import SynchronizationService
from app.api.client import AttendanceAPIClient
from app.api.models import StudentSyncItem


@pytest.fixture
def sync_env(tmp_path: Path):
    db_file = tmp_path / "sync_test.sqlite3"
    db = DatabaseConnection(db_file)
    initialize_database(db)

    student_repo = StudentRepository(db)
    attendance_repo = AttendanceQueueRepository(db)
    sync_log_repo = SyncLogRepository(db)
    settings_repo = SettingsRepository(db)

    mock_client = MagicMock(spec=AttendanceAPIClient)

    service = SynchronizationService(
        api_client=mock_client,
        student_repo=student_repo,
        attendance_repo=attendance_repo,
        sync_log_repo=sync_log_repo,
        settings_repo=settings_repo,
    )

    return {
        "db": db,
        "student_repo": student_repo,
        "attendance_repo": attendance_repo,
        "sync_log_repo": sync_log_repo,
        "settings_repo": settings_repo,
        "mock_client": mock_client,
        "service": service,
    }


def test_offline_attendance_queue_flush_success(sync_env):
    attendance_repo = sync_env["attendance_repo"]
    service = sync_env["service"]
    mock_client = sync_env["mock_client"]

    # Enqueue 2 offline events
    eid1 = attendance_repo.enqueue_event("STU-1", "DEV-01")
    eid2 = attendance_repo.enqueue_event("STU-2", "DEV-01")

    assert len(attendance_repo.get_pending_events()) == 2

    # Mock server response accepting both events
    mock_client.submit_attendance_batch.return_value = [eid1, eid2]

    ok, count, msg = service.flush_offline_attendance_queue()
    assert ok is True
    assert count == 2

    # Verify queue is now empty of pending events
    assert len(attendance_repo.get_pending_events()) == 0


def test_offline_attendance_queue_flush_failure_and_retry(sync_env):
    attendance_repo = sync_env["attendance_repo"]
    service = sync_env["service"]
    mock_client = sync_env["mock_client"]

    eid = attendance_repo.enqueue_event("STU-1", "DEV-01")

    # Mock server connection error
    mock_client.submit_attendance_batch.side_effect = Exception("HTTP 500 Internal Server Error")

    ok, count, msg = service.flush_offline_attendance_queue()
    assert ok is False
    assert count == 0

    # Event remains in pending queue with incremented retry count
    pending = attendance_repo.get_pending_events()
    assert len(pending) == 1
    assert pending[0]["retry_count"] == 1
    assert "HTTP 500" in pending[0]["error_message"]


def test_student_synchronization(sync_env):
    student_repo = sync_env["student_repo"]
    service = sync_env["service"]
    mock_client = sync_env["mock_client"]

    # Mock remote student registry
    mock_client.fetch_students.return_value = [
        StudentSyncItem(
            student_id="REMOTE-001",
            first_name="Charles",
            last_name="Babbage",
            email="charles@analytical.org",
            department="Mechanical Engineering",
            academic_level="500L",
            is_active=True,
        )
    ]

    ok, count, msg = service.sync_students()
    assert ok is True
    assert count == 1

    # Check student is now present in local SQLite
    student = student_repo.get_student_by_id("REMOTE-001")
    assert student is not None
    assert student["last_name"] == "Babbage"
