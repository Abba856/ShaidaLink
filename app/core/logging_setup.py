"""
DigitalPersona Bridge - Logging Setup and Sanitization
"""
import logging
import logging.handlers
import re
from pathlib import Path
from typing import Callable, Optional

# Regex to scrub potential sensitive data in logs
SENSITIVE_PATTERNS = [
    (re.compile(r'(password|token|secret|key|authorization|bearer)\s*[:=]\s*([^\s,;]+)', re.IGNORECASE), r'\1: [REDACTED]'),
    (re.compile(r'(template_bytes|template_hex|raw_image)\s*[:=]\s*([^\s,;]+)', re.IGNORECASE), r'\1: [BIOMETRIC DATA REDACTED]'),
]


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts passwords, tokens, and biometric payloads."""
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern, repl in SENSITIVE_PATTERNS:
                msg = pattern.sub(repl, msg)
            record.msg = msg
        return True


class QtLogHandler(logging.Handler):
    """Logging handler that emits formatted messages to a UI callback."""
    def __init__(self, callback: Optional[Callable[[str, int], None]] = None):
        super().__init__()
        self.callback = callback

    def emit(self, record: logging.LogRecord):
        if self.callback:
            try:
                msg = self.format(record)
                self.callback(msg, record.levelno)
            except Exception:
                pass


_qt_log_handler = QtLogHandler()


def get_qt_log_handler() -> QtLogHandler:
    return _qt_log_handler


def setup_logging(log_dir: Path, log_level: str = "INFO", console: bool = True) -> logging.Logger:
    """Configures application-wide logging with rotation, sanitization, and audit separation."""
    log_dir.mkdir(parents=True, exist_ok=True)
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    sensitive_filter = SensitiveDataFilter()

    # 1. Main rotating log file (10MB per file, 5 backups)
    app_log_file = log_dir / "app.log"
    file_handler = logging.handlers.RotatingFileHandler(
        app_log_file, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(sensitive_filter)
    root_logger.addHandler(file_handler)

    # 2. Dedicated Audit Log File for sensitive biometric actions
    audit_log_file = log_dir / "audit.log"
    audit_handler = logging.handlers.RotatingFileHandler(
        audit_log_file, maxBytes=10 * 1024 * 1024, backupCount=10, encoding="utf-8"
    )
    audit_handler.setFormatter(formatter)
    audit_handler.addFilter(sensitive_filter)
    audit_logger = logging.getLogger("audit")
    audit_logger.addHandler(audit_handler)
    audit_logger.setLevel(logging.INFO)

    # 3. Console output if enabled
    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(sensitive_filter)
        root_logger.addHandler(console_handler)

    # 4. Qt in-memory handler for UI log monitor
    _qt_log_handler.setFormatter(formatter)
    _qt_log_handler.addFilter(sensitive_filter)
    root_logger.addHandler(_qt_log_handler)

    logger = logging.getLogger("DPBridge")
    logger.info("Logging initialized at %s", log_dir)
    return logger
