"""
DigitalPersona Bridge - Database Repositories
Data Access Objects (DAOs) for all application entities.
"""
import uuid
import hashlib
import datetime
import logging
from typing import List, Dict, Optional, Any
from app.database.connection import DatabaseConnection
from app.security.crypto import BiometricCrypto
from app.core.exceptions import RecordNotFoundError, DuplicateRecordError, SecurityError

logger = logging.getLogger("DPBridge.Repositories")


def _utcnow_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class StudentRepository:
    """Manages student records."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def create_student(
        self,
        student_id: str,
        first_name: str,
        last_name: str,
        email: Optional[str] = None,
        department: Optional[str] = None,
        academic_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            try:
                cur.execute(
                    """
                    INSERT INTO students (student_id, first_name, last_name, email, department, academic_level, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (student_id, first_name, last_name, email, department, academic_level, now, now),
                )
            except Exception as e:
                if "UNIQUE constraint failed" in str(e):
                    raise DuplicateRecordError(f"Student with ID '{student_id}' already exists.")
                raise
        return self.get_student_by_id(student_id)

    def get_student_by_id(self, student_id: str) -> Optional[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM students WHERE student_id = ?", (student_id,))
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_students(self, active_only: bool = True, search_query: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            query = "SELECT * FROM students WHERE 1=1"
            params: List[Any] = []
            if active_only:
                query += " AND is_active = 1"
            if search_query:
                query += " AND (student_id LIKE ? OR first_name LIKE ? OR last_name LIKE ? OR department LIKE ?)"
                term = f"%{search_query}%"
                params.extend([term, term, term, term])
            query += " ORDER BY student_id ASC"
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def update_student(self, student_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        if not kwargs:
            return self.get_student_by_id(student_id)
        kwargs["updated_at"] = _utcnow_iso()
        set_clauses = [f"{k} = ?" for k in kwargs.keys()]
        values = list(kwargs.values()) + [student_id]

        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(f"UPDATE students SET {', '.join(set_clauses)} WHERE student_id = ?", values)
            if cur.rowcount == 0:
                raise RecordNotFoundError(f"Student '{student_id}' not found.")
        return self.get_student_by_id(student_id)

    def delete_student(self, student_id: str) -> bool:
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
            return cur.rowcount > 0


class TemplateRepository:
    """Manages biometric fingerprint templates with AES-256-GCM encryption at rest."""

    def __init__(self, db: DatabaseConnection, crypto: BiometricCrypto):
        self.db = db
        self.crypto = crypto

    def save_template(
        self,
        student_id: str,
        finger_position: str,
        raw_template_bytes: bytes,
        quality_score: int,
        template_format: str = "DPFJ_FMD_DP_REG_FEATURES",
    ) -> int:
        if not raw_template_bytes:
            raise ValueError("Template bytes cannot be empty.")

        # Compute deterministic SHA-256 hash of plaintext template for fast deduplication check
        template_hash = hashlib.sha256(raw_template_bytes).hexdigest()

        # Encrypt template bytes using AES-256-GCM authenticated encryption
        # Associate student_id as authenticated additional data (AAD) to prevent template swapping
        aad = f"{student_id}:{finger_position}".encode("utf-8")
        encrypted_blob = self.crypto.encrypt_template(raw_template_bytes, associated_data=aad)
        now = _utcnow_iso()

        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO fingerprint_templates
                (student_id, finger_position, template_format, encrypted_template, template_hash, quality_score, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(student_id, finger_position) DO UPDATE SET
                    template_format = excluded.template_format,
                    encrypted_template = excluded.encrypted_template,
                    template_hash = excluded.template_hash,
                    quality_score = excluded.quality_score,
                    is_active = 1,
                    updated_at = excluded.updated_at
                """,
                (student_id, finger_position, template_format, encrypted_blob, template_hash, quality_score, now, now),
            )
            return cur.lastrowid

    def get_student_templates(self, student_id: str, active_only: bool = True) -> List[Dict[str, Any]]:
        """Retrieves and decrypts all biometric templates registered for a student."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            query = "SELECT * FROM fingerprint_templates WHERE student_id = ?"
            if active_only:
                query += " AND is_active = 1"
            cur.execute(query, (student_id,))
            rows = cur.fetchall()

            results = []
            for r in rows:
                row_dict = dict(r)
                aad = f"{student_id}:{row_dict['finger_position']}".encode("utf-8")
                # Transparently decrypt template
                decrypted_fmd = self.crypto.decrypt_template(row_dict["encrypted_template"], associated_data=aad)
                row_dict["raw_template"] = decrypted_fmd
                del row_dict["encrypted_template"]  # Do not pass ciphertext around
                results.append(row_dict)
            return results
        finally:
            conn.close()

    def get_all_active_templates_gallery(self) -> Dict[str, bytes]:
        """
        Returns all active decrypted templates in memory for 1:N identification.
        Key format: 'student_id:finger_position'
        """
        conn = self.db.get_connection()
        gallery: Dict[str, bytes] = {}
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT t.student_id, t.finger_position, t.encrypted_template
                FROM fingerprint_templates t
                JOIN students s ON t.student_id = s.student_id
                WHERE t.is_active = 1 AND s.is_active = 1
                """
            )
            for row in cur.fetchall():
                student_id = row["student_id"]
                finger = row["finger_position"]
                aad = f"{student_id}:{finger}".encode("utf-8")
                try:
                    decrypted = self.crypto.decrypt_template(row["encrypted_template"], associated_data=aad)
                    gallery[f"{student_id}:{finger}"] = decrypted
                except Exception as e:
                    logger.error(f"Error decrypting template for {student_id} ({finger}): {e}")
            return gallery
        finally:
            conn.close()

    def check_duplicate_template(self, raw_template_bytes: bytes, exclude_student_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Checks if a matching template hash already exists."""
        thash = hashlib.sha256(raw_template_bytes).hexdigest()
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            query = "SELECT student_id, finger_position FROM fingerprint_templates WHERE template_hash = ? AND is_active = 1"
            params = [thash]
            if exclude_student_id:
                query += " AND student_id != ?"
                params.append(exclude_student_id)
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def deactivate_template(self, student_id: str, finger_position: str) -> bool:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE fingerprint_templates SET is_active = 0, updated_at = ? WHERE student_id = ? AND finger_position = ?",
                (now, student_id, finger_position),
            )
            return cur.rowcount > 0

    def delete_template(self, student_id: str, finger_position: str) -> bool:
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                "DELETE FROM fingerprint_templates WHERE student_id = ? AND finger_position = ?",
                (student_id, finger_position),
            )
            return cur.rowcount > 0

    def get_template_count(self) -> int:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM fingerprint_templates WHERE is_active = 1")
            return cur.fetchone()[0]
        finally:
            conn.close()


class EnrollmentHistoryRepository:
    """Audit records of biometric enrollment events."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def record_action(
        self,
        student_id: str,
        finger_position: str,
        device_id: str,
        samples_count: int,
        average_quality: int,
        action: str,
        operator_id: str = "admin",
    ) -> int:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO enrollment_history
                (student_id, finger_position, device_id, samples_count, average_quality, operator_id, action, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (student_id, finger_position, device_id, samples_count, average_quality, operator_id, action, now),
            )
            return cur.lastrowid

    def get_history_for_student(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM enrollment_history WHERE student_id = ? ORDER BY created_at DESC", (student_id,))
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()


class AttendanceQueueRepository:
    """Manages offline attendance event queue and synchronization states."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def enqueue_event(
        self,
        student_id: str,
        device_id: str,
        capture_timestamp: Optional[str] = None,
        session_id: Optional[str] = None,
        verification_score: Optional[int] = None,
        event_id: Optional[str] = None,
    ) -> str:
        eid = event_id or str(uuid.uuid4())
        ts = capture_timestamp or _utcnow_iso()
        now = _utcnow_iso()

        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO attendance_queue
                (event_id, student_id, device_id, capture_timestamp, session_id, verification_score, sync_status, retry_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING', 0, ?)
                """,
                (eid, student_id, device_id, ts, session_id, verification_score, now),
            )
        return eid

    def get_pending_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT * FROM attendance_queue WHERE sync_status = 'PENDING' ORDER BY capture_timestamp ASC LIMIT ?",
                (limit,),
            )
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def mark_event_synced(self, event_id: str) -> bool:
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE attendance_queue SET sync_status = 'SYNCED', error_message = NULL WHERE event_id = ?", (event_id,))
            return cur.rowcount > 0

    def mark_event_failed(self, event_id: str, error_message: str) -> bool:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE attendance_queue
                SET retry_count = retry_count + 1, last_retry_at = ?, error_message = ?
                WHERE event_id = ?
                """,
                (now, error_message, event_id),
            )
            return cur.rowcount > 0

    def get_queue_stats(self) -> Dict[str, int]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT sync_status, COUNT(*) FROM attendance_queue GROUP BY sync_status")
            stats = {"PENDING": 0, "SYNCED": 0, "FAILED": 0}
            for row in cur.fetchall():
                stats[row[0]] = row[1]
            return stats
        finally:
            conn.close()


class DeviceRepository:
    """Caches hardware device information."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def upsert_device(
        self,
        device_id: str,
        product_name: str,
        vendor_name: Optional[str] = None,
        serial_number: Optional[str] = None,
        modality: Optional[str] = None,
        firmware_version: Optional[str] = None,
    ) -> None:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO device_information
                (device_id, product_name, vendor_name, serial_number, modality, firmware_version, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(device_id) DO UPDATE SET
                    product_name = excluded.product_name,
                    vendor_name = excluded.vendor_name,
                    serial_number = excluded.serial_number,
                    modality = excluded.modality,
                    firmware_version = excluded.firmware_version,
                    last_seen_at = excluded.last_seen_at
                """,
                (device_id, product_name, vendor_name, serial_number, modality, firmware_version, now),
            )

    def list_devices(self) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM device_information ORDER BY last_seen_at DESC")
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()


class SyncLogRepository:
    """Maintains logs of remote synchronization activity."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def log_sync(
        self, sync_type: str, direction: str, records_count: int, status: str, details: Optional[str] = None
    ) -> int:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO synchronization_logs (sync_type, direction, records_count, status, details, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (sync_type, direction, records_count, status, details, now),
            )
            return cur.lastrowid

    def get_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM synchronization_logs ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()


class SettingsRepository:
    """Key-value persistence for runtime application configurations."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT value FROM application_settings WHERE key = ?", (key,))
            row = cur.fetchone()
            return row["value"] if row else default
        finally:
            conn.close()

    def set(self, key: str, value: str, description: Optional[str] = None) -> None:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO application_settings (key, value, description, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    description = COALESCE(excluded.description, application_settings.description),
                    updated_at = excluded.updated_at
                """,
                (key, value, description, now),
            )

    def get_all(self) -> Dict[str, str]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT key, value FROM application_settings")
            return {r["key"]: r["value"] for r in cur.fetchall()}
        finally:
            conn.close()


class AuditLogRepository:
    """Immutable audit trail for security and biometric compliance."""

    def __init__(self, db: DatabaseConnection):
        self.db = db

    def log_action(
        self, action: str, entity_type: str, entity_id: str, operator: str = "admin", details: Optional[str] = None
    ) -> int:
        now = _utcnow_iso()
        with self.db.transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO audit_logs (action, entity_type, entity_id, operator, details, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (action, entity_type, entity_id, operator, details, now),
            )
            return cur.lastrowid

    def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()
