"""
DigitalPersona Bridge - SQLite Database Connection Manager
"""
import sqlite3
import logging
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

logger = logging.getLogger("DPBridge.Database")


class DatabaseConnection:
    """Manages SQLite connections with WAL mode and foreign key enforcement."""

    def __init__(self, db_path: Path):
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def db_path(self) -> Path:
        return self._db_path

    def get_connection(self) -> sqlite3.Connection:
        """Creates a configured sqlite3 Connection instance."""
        conn = sqlite3.connect(
            str(self._db_path),
            timeout=30.0,
            detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        return conn

    @contextmanager
    def transaction(self):
        """Context manager for atomic transaction execution."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute_script(self, script_sql: str) -> None:
        """Executes a multi-statement DDL or migration script."""
        with self.transaction() as conn:
            conn.executescript(script_sql)


_db_instance: Optional[DatabaseConnection] = None


def get_db(db_path_override: Optional[Path] = None) -> DatabaseConnection:
    global _db_instance
    if db_path_override:
        return DatabaseConnection(db_path_override)
    if _db_instance is None:
        from app.core.config import config
        _db_instance = DatabaseConnection(config.db_path)
    return _db_instance
