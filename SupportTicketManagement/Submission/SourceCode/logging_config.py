"""Logging configuration (Python built-in logging) -> logs/application.log."""
import logging
import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LOG_FILE = BASE_DIR / "logs" / "application.log"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
ROOT_LOGGER_NAME = "support_ticket_app"

# Defence in depth: even if a secret slipped into a message, it is redacted.
_REDACTIONS = [
    (re.compile(r"\$2[abxy]\$\d{2}\$[./A-Za-z0-9]{53}"), "[REDACTED-HASH]"),
    (re.compile(r"(?i)\b(password|passwd|secret|secret_key|token)\b(\s*[=:]\s*)\S+"), r"\1\2[REDACTED]"),
]


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        for pattern, replacement in _REDACTIONS:
            text = pattern.sub(replacement, text)
        return text


def setup_logging(log_file: str | None = None) -> logging.Logger:
    """Configure the application logger once (idempotent per log file)."""
    path = Path(log_file or os.getenv("LOG_FILE") or DEFAULT_LOG_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(ROOT_LOGGER_NAME)
    if getattr(logger, "_log_path", None) == str(path):
        return logger

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    formatter = RedactingFormatter(LOG_FORMAT)
    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = True  # lets pytest's caplog observe the records
    logger._log_path = str(path)
    return logger
