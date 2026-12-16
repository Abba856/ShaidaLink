"""
DigitalPersona Bridge - SQLite Database Schema Definitions
"""

CREATE_TABLES_SQL = """
PRAGMA foreign_keys = ON;

-- 1. Students Table
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT,
    department TEXT,
    academic_level TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Index for rapid student lookup
CREATE INDEX IF NOT EXISTS idx_students_student_id ON students(student_id);

-- 2. Fingerprint Templates Table (Encrypted at rest)
CREATE TABLE IF NOT EXISTS fingerprint_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    finger_position TEXT NOT NULL,
    template_format TEXT NOT NULL DEFAULT 'DPFJ_FMD_DP_REG_FEATURES',
    encrypted_template BLOB NOT NULL,
    template_hash TEXT NOT NULL,
    quality_score INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    UNIQUE(student_id, finger_position)
);

CREATE INDEX IF NOT EXISTS idx_templates_student ON fingerprint_templates(student_id);
CREATE INDEX IF NOT EXISTS idx_templates_hash ON fingerprint_templates(template_hash);

-- 3. Enrollment History Table
CREATE TABLE IF NOT EXISTS enrollment_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    finger_position TEXT NOT NULL,
    device_id TEXT NOT NULL,
    samples_count INTEGER NOT NULL,
    average_quality INTEGER NOT NULL,
    operator_id TEXT NOT NULL DEFAULT 'admin',
    action TEXT NOT NULL, -- 'ENROLL', 'RE_ENROLL', 'DEACTIVATE', 'DELETE'
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_enrollment_history_student ON enrollment_history(student_id);

-- 4. Device Information Table
CREATE TABLE IF NOT EXISTS device_information (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT UNIQUE NOT NULL,
    product_name TEXT NOT NULL,
    vendor_name TEXT,
    serial_number TEXT,
    modality TEXT,
    firmware_version TEXT,
    last_seen_at TEXT NOT NULL
);

-- 5. Attendance Queue Table (Offline-first resilient buffer)
CREATE TABLE IF NOT EXISTS attendance_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT UNIQUE NOT NULL,
    student_id TEXT NOT NULL,
    device_id TEXT NOT NULL,
    capture_timestamp TEXT NOT NULL,
    session_id TEXT,
    verification_score INTEGER,
    sync_status TEXT NOT NULL DEFAULT 'PENDING', -- 'PENDING', 'SYNCED', 'FAILED'
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_retry_at TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_attendance_status ON attendance_queue(sync_status);
CREATE INDEX IF NOT EXISTS idx_attendance_timestamp ON attendance_queue(capture_timestamp);

-- 6. Synchronization Logs Table
CREATE TABLE IF NOT EXISTS synchronization_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sync_type TEXT NOT NULL, -- 'STUDENTS', 'ATTENDANCE', 'TEMPLATES'
    direction TEXT NOT NULL, -- 'PULL', 'PUSH'
    records_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL, -- 'SUCCESS', 'FAILURE', 'PARTIAL'
    details TEXT,
    timestamp TEXT NOT NULL
);

-- 7. Application Settings Table
CREATE TABLE IF NOT EXISTS application_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    updated_at TEXT NOT NULL
);

-- 8. Audit Logs Table (Biometric and Operator Audit Trail)
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL, -- 'STUDENT', 'BIOMETRIC', 'DEVICE', 'AUTH', 'SETTINGS'
    entity_id TEXT NOT NULL,
    operator TEXT NOT NULL DEFAULT 'admin',
    details TEXT,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);
"""
