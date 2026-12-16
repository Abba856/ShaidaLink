"""
DigitalPersona Bridge - Synchronization Service
Manages bi-directional synchronization with centralized PHP / MySQL Attendance System
and flushes the offline attendance queue when connectivity is available.
"""
import logging
from typing import Dict, Any, Optional, Tuple, Callable

from app.api.client import AttendanceAPIClient
from app.api.models import AttendanceEventItem
from app.database.repositories import (
    StudentRepository,
    AttendanceQueueRepository,
    SyncLogRepository,
    SettingsRepository,
)
from app.core.exceptions import APIConnectionError, APIAuthenticationError

logger = logging.getLogger("DPBridge.SyncService")


class SynchronizationService:
    """Orchestrates remote API synchronization and offline queue dispatching."""

    def __init__(
        self,
        api_client: AttendanceAPIClient,
        student_repo: StudentRepository,
        attendance_repo: AttendanceQueueRepository,
        sync_log_repo: SyncLogRepository,
        settings_repo: SettingsRepository,
    ):
        self.client = api_client
        self.student_repo = student_repo
        self.attendance_repo = attendance_repo
        self.sync_log_repo = sync_log_repo
        self.settings_repo = settings_repo
        self.is_syncing = False

    def check_connection(self) -> Tuple[bool, str]:
        """Pings remote server to verify reachability."""
        return self.client.ping()

    def sync_students(self) -> Tuple[bool, int, str]:
        """Pulls student registry updates from remote server and updates local SQLite."""
        try:
            last_sync = self.settings_repo.get("last_student_sync_timestamp")
            students = self.client.fetch_students(since_timestamp=last_sync)
            count = 0
            for s in students:
                existing = self.student_repo.get_student_by_id(s.student_id)
                if existing:
                    self.student_repo.update_student(
                        student_id=s.student_id,
                        first_name=s.first_name,
                        last_name=s.last_name,
                        email=s.email,
                        department=s.department,
                        academic_level=s.academic_level,
                        is_active=1 if s.is_active else 0,
                    )
                else:
                    self.student_repo.create_student(
                        student_id=s.student_id,
                        first_name=s.first_name,
                        last_name=s.last_name,
                        email=s.email,
                        department=s.department,
                        academic_level=s.academic_level,
                    )
                count += 1

            import datetime
            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            self.settings_repo.set("last_student_sync_timestamp", now_iso)
            self.sync_log_repo.log_sync("STUDENTS", "PULL", count, "SUCCESS", f"Synchronized {count} students.")
            return True, count, f"Successfully synced {count} student records."
        except Exception as e:
            logger.error(f"Student sync error: {e}")
            self.sync_log_repo.log_sync("STUDENTS", "PULL", 0, "FAILURE", str(e))
            return False, 0, str(e)

    def flush_offline_attendance_queue(self, batch_size: int = 50) -> Tuple[bool, int, str]:
        """Flushes pending attendance records to the remote server."""
        pending = self.attendance_repo.get_pending_events(limit=batch_size)
        if not pending:
            return True, 0, "No pending attendance records in queue."

        items = [
            AttendanceEventItem(
                event_id=p["event_id"],
                student_id=p["student_id"],
                device_id=p["device_id"],
                capture_timestamp=p["capture_timestamp"],
                session_id=p.get("session_id"),
                verification_score=p.get("verification_score"),
            )
            for p in pending
        ]

        try:
            synced_ids = self.client.submit_attendance_batch(items)
            synced_count = 0
            for eid in synced_ids:
                if self.attendance_repo.mark_event_synced(eid):
                    synced_count += 1

            self.sync_log_repo.log_sync(
                "ATTENDANCE",
                "PUSH",
                synced_count,
                "SUCCESS",
                f"Uploaded {synced_count}/{len(items)} attendance events.",
            )
            return True, synced_count, f"Uploaded {synced_count} attendance records."
        except Exception as e:
            logger.error(f"Attendance queue flush failed: {e}")
            for p in pending:
                self.attendance_repo.mark_event_failed(p["event_id"], str(e))
            self.sync_log_repo.log_sync("ATTENDANCE", "PUSH", 0, "FAILURE", str(e))
            return False, 0, f"Sync error: {e}"

    def run_full_sync(self) -> Dict[str, Any]:
        """Runs complete synchronization routine."""
        if self.is_syncing:
            return {"status": "busy", "message": "Sync already in progress."}

        self.is_syncing = True
        try:
            online, ping_msg = self.check_connection()
            if not online:
                return {"status": "offline", "message": f"Server unreachable: {ping_msg}"}

            s_ok, s_count, s_msg = self.sync_students()
            a_ok, a_count, a_msg = self.flush_offline_attendance_queue()

            return {
                "status": "success",
                "students_synced": s_count,
                "attendance_synced": a_count,
                "message": f"Students: {s_msg} | Attendance: {a_msg}",
            }
        finally:
            self.is_syncing = False
