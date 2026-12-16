"""
Automated Pytest Suite - Database and Repositories
"""
import pytest
from pathlib import Path
from app.database.connection import DatabaseConnection
from app.database.migrations import initialize_database, backup_database, restore_database
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    EnrollmentHistoryRepository,
    SettingsRepository,
    AuditLogRepository,
)
from app.security.crypto import BiometricCrypto
from app.core.exceptions import DuplicateRecordError, RecordNotFoundError


@pytest.fixture
def temp_db(tmp_path: Path):
    db_file = tmp_path / "test_dp.sqlite3"
    db_conn = DatabaseConnection(db_file)
    initialize_database(db_conn)
    return db_conn


@pytest.fixture
def crypto(tmp_path: Path):
    key_file = tmp_path / "test.key"
    return BiometricCrypto(key_file_path=key_file)


def test_student_crud(temp_db: DatabaseConnection):
    repo = StudentRepository(temp_db)

    # 1. Create Student
    student = repo.create_student(
        student_id="STU-001",
        first_name="Ada",
        last_name="Lovelace",
        email="ada@example.com",
        department="Computer Science",
        academic_level="400L",
    )
    assert student["student_id"] == "STU-001"
    assert student["first_name"] == "Ada"

    # 2. Duplicate prevention
    with pytest.raises(DuplicateRecordError):
        repo.create_student("STU-001", "Ada", "Duplicate")

    # 3. Lookup
    found = repo.get_student_by_id("STU-001")
    assert found is not None
    assert found["last_name"] == "Lovelace"

    # 4. Update
    updated = repo.update_student("STU-001", department="Software Engineering")
    assert updated["department"] == "Software Engineering"

    # 5. List with search
    results = repo.list_students(search_query="Lovelace")
    assert len(results) == 1

    # 6. Delete
    deleted = repo.delete_student("STU-001")
    assert deleted is True
    assert repo.get_student_by_id("STU-001") is None


def test_template_repository_encrypted_storage(temp_db: DatabaseConnection, crypto: BiometricCrypto):
    student_repo = StudentRepository(temp_db)
    student_repo.create_student("STU-002", "Alan", "Turing")

    template_repo = TemplateRepository(temp_db, crypto)

    raw_fmd = b"DPFJ_FMD_REG\x00\x01\x00\x00" + b"\x42" * 64

    # 1. Save Template (Encrypted)
    row_id = template_repo.save_template(
        student_id="STU-002",
        finger_position="Right Index",
        raw_template_bytes=raw_fmd,
        quality_score=95,
    )
    assert row_id > 0

    # 2. Verify encrypted at rest in raw SQL
    conn = temp_db.get_connection()
    cur = conn.cursor()
    cur.execute("SELECT encrypted_template FROM fingerprint_templates WHERE id = ?", (row_id,))
    stored_blob = cur.fetchone()[0]
    conn.close()

    assert stored_blob != raw_fmd  # Must be ciphertext, never plaintext!
    assert len(stored_blob) > len(raw_fmd)

    # 3. Retrieve and transparently decrypt
    templates = template_repo.get_student_templates("STU-002")
    assert len(templates) == 1
    assert templates[0]["raw_template"] == raw_fmd
    assert templates[0]["quality_score"] == 95

    # 4. Duplicate template hash detection
    duplicate = template_repo.check_duplicate_template(raw_fmd)
    assert duplicate is not None
    assert duplicate["student_id"] == "STU-002"


def test_database_backup_and_restore(temp_db: DatabaseConnection, tmp_path: Path):
    student_repo = StudentRepository(temp_db)
    student_repo.create_student("STU-999", "Grace", "Hopper")

    backup_dir = tmp_path / "backups"
    backup_file = backup_database(temp_db, backup_dir)
    assert backup_file.is_file()

    # Modify original DB
    student_repo.delete_student("STU-999")
    assert student_repo.get_student_by_id("STU-999") is None

    # Restore from backup
    restore_database(backup_file, temp_db)
    restored_student = student_repo.get_student_by_id("STU-999")
    assert restored_student is not None
    assert restored_student["last_name"] == "Hopper"
