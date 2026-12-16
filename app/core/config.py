"""
DigitalPersona Bridge - Core Configuration
"""
import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


def _load_env_file(path: Path):
    """Simple parser for .env files without extra dependencies."""
    if not path.is_file():
        return
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass


def _get_default_data_dir() -> Path:
    # First try ~/.digitalpersona-bridge
    candidate = Path.home() / ".digitalpersona-bridge"
    try:
        candidate.mkdir(parents=True, exist_ok=True)
        # Test write
        test_file = candidate / ".test_write"
        test_file.touch()
        test_file.unlink()
        return candidate
    except Exception:
        pass

    # Fallback to local project data dir or /tmp
    local_candidate = Path(__file__).resolve().parent.parent.parent / "data"
    try:
        local_candidate.mkdir(parents=True, exist_ok=True)
        return local_candidate
    except Exception:
        fallback = Path("/tmp") / ".digitalpersona-bridge"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


class AppConfig(BaseModel):
    """Application configuration with environment variable and SQLite persistence support."""

    # Application
    APP_NAME: str = Field(default="DigitalPersona Bridge")
    APP_VERSION: str = Field(default="1.0.0")
    DEBUG: bool = Field(default=False)
    LOG_LEVEL: str = Field(default="INFO")

    # Hardware & Adapter Settings
    FORCE_MOCK_HARDWARE: bool = Field(default=False)
    SDK_OVERRIDE_PATH: Optional[str] = Field(default=None)
    CAPTURE_TIMEOUT_MS: int = Field(default=5000)
    ENROLLMENT_SAMPLE_COUNT: int = Field(default=4)
    MIN_SAMPLE_QUALITY: int = Field(default=50)  # 0-100 scale

    # Biometric Matching Parameters
    # DigitalPersona false match rate (FAR) threshold: typically 1 in 100,000 (0.00001)
    # Scaled to DPFJ_PROBABILITY_ONE (2147483647 / 100000 = 21474)
    MATCH_FAR_THRESHOLD: int = Field(default=21474)
    MATCH_SCORE_TOLERANCE: float = Field(default=0.5)

    # Storage & Database
    DATA_DIR: Path = Field(default_factory=_get_default_data_dir)
    DB_NAME: str = Field(default="dp_bridge.sqlite3")
    DB_PATH_OVERRIDE: Optional[str] = Field(default=None)

    # Cryptography
    ENCRYPTION_KEY_ENV: Optional[str] = Field(default=None)
    AUTO_GENERATE_KEY: bool = Field(default=True)

    # Remote API (PHP / MySQL Attendance System)
    API_BASE_URL: str = Field(default="http://localhost:8000/api/v1")
    DEVICE_ID: str = Field(default="DP-TERMINAL-001")
    API_TOKEN: Optional[str] = Field(default=None)
    API_TIMEOUT: int = Field(default=30)
    API_VERIFY_SSL: bool = Field(default=True)
    AUTO_SYNC_INTERVAL_SEC: int = Field(default=60)

    # UI Preferences
    UI_THEME: str = Field(default="dark")  # "dark" or "light"

    @classmethod
    def load_from_env(cls, env_path: Optional[str] = None) -> "AppConfig":
        if env_path:
            _load_env_file(Path(env_path))
        else:
            _load_env_file(Path(".env"))
            _load_env_file(Path.home() / ".digitalpersona-bridge" / ".env")

        kwargs = {}
        for field_name in cls.model_fields.keys():
            val = os.getenv(field_name)
            if val is not None:
                field_type = cls.model_fields[field_name].annotation
                if field_type == bool:
                    kwargs[field_name] = val.lower() in ("true", "1", "yes")
                elif field_type == int:
                    try:
                        kwargs[field_name] = int(val)
                    except ValueError:
                        pass
                elif field_type == float:
                    try:
                        kwargs[field_name] = float(val)
                    except ValueError:
                        pass
                elif field_type == Path:
                    kwargs[field_name] = Path(val)
                else:
                    kwargs[field_name] = val

        return cls(**kwargs)

    @property
    def db_path(self) -> Path:
        if self.DB_PATH_OVERRIDE:
            return Path(self.DB_PATH_OVERRIDE)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        return self.DATA_DIR / self.DB_NAME

    @property
    def key_file_path(self) -> Path:
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        return self.DATA_DIR / ".master.key"

    @property
    def logs_dir(self) -> Path:
        log_dir = self.DATA_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir


# Singleton instance
config = AppConfig.load_from_env()
