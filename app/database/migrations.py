"""
DigitalPersona Bridge - Database Migrations and Backup Support
"""
import shutil
import datetime
import logging
from pathlib import Path
from app.database.connection import DatabaseConnection
from app.database.schema import CREATE_TABLES_SQL

logger = logging.getLogger("DPBridge.Migrations")

SCHEMA_VERSION_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
"""

LATEST_VERSION = 1


def initialize_database(db: DatabaseConnection) -> None:
    """Initializes tables and applies all pending migrations."""
    logger.info(f"Initializing database at: {db.db_path}")
    with db.transaction() as conn:
        conn.executescript(SCHEMA_VERSION_TABLE)
        cur = conn.cursor()
        cur.execute("SELECT MAX(version) FROM schema_migrations")
        row = cur.fetchone()
        current_version = row[0] if row and row[0] is not None else 0

        if current_version < 1:
            logger.info("Applying Migration v1 (Initial Schema)...")
            conn.executescript(CREATE_TABLES_SQL)
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (1, datetime.datetime.now(datetime.timezone.utc).isoformat())
            )
            logger.info("Migration v1 successfully applied.")


def backup_database(db: DatabaseConnection, destination_dir: Path) -> Path:
    """Creates a timestamped snapshot of the SQLite database."""
    destination_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = destination_dir / f"dp_bridge_backup_{timestamp}.sqlite3"

    logger.info(f"Creating database backup at {backup_file}")
    with db.transaction() as conn:
        backup_conn = DatabaseConnection(backup_file).get_connection()
        try:
            conn.backup(backup_conn)
        finally:
            backup_conn.close()

    logger.info("Database backup completed successfully.")
    return backup_file


def restore_database(backup_file: Path, db: DatabaseConnection) -> None:
    """Restores the database from a backup snapshot."""
    if not backup_file.is_file():
        raise FileNotFoundError(f"Backup file does not exist: {backup_file}")

    logger.warning(f"Restoring database from {backup_file}...")
    source_conn = DatabaseConnection(backup_file).get_connection()
    target_conn = db.get_connection()
    try:
        source_conn.backup(target_conn)
    finally:
        source_conn.close()
        target_conn.close()
    logger.info("Database restore complete.")
