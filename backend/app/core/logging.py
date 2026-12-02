"""Centralized structured logging with request correlation IDs and secret redaction."""

from __future__ import annotations

import contextvars
import datetime as dt
import json
import logging
import re
import uuid
from typing import Any

from backend.app.utils.redaction import redact_mapping, redact_text

_CORRELATION_ID_CTX: contextvars.ContextVar[str] = contextvars.ContextVar("correlation_id", default="-")
_SAFE_CORRELATION_PATTERN = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")

_STANDARD_LOG_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())


def get_correlation_id() -> str:
    """Return current request/task correlation ID."""
    return _CORRELATION_ID_CTX.get()


def sanitize_correlation_id(candidate: str | None) -> str:
    """Accept clean client correlation IDs or generate a fresh UUID4 hex ID."""
    if candidate and _SAFE_CORRELATION_PATTERN.match(candidate.strip()):
        return candidate.strip()
    return uuid.uuid4().hex


def set_correlation_id(correlation_id: str) -> contextvars.Token[str]:
    """Bind correlation ID into the active execution context."""
    return _CORRELATION_ID_CTX.set(correlation_id)


def reset_correlation_id(token: contextvars.Token[str]) -> None:
    """Restore previous correlation ID context."""
    _CORRELATION_ID_CTX.reset(token)


class SensitiveDataFilter(logging.Filter):
    """Filter that injects correlation IDs and redacts sensitive log record fields."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = getattr(record, "correlation_id", get_correlation_id())
        if isinstance(record.msg, str):
            record.msg = redact_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = redact_mapping(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(redact_text(a) if isinstance(a, str) else a for a in record.args)
        for key in list(record.__dict__.keys()):
            if key not in _STANDARD_LOG_ATTRS and key != "correlation_id":
                val = record.__dict__[key]
                cleaned = redact_mapping({key: val})
                record.__dict__[key] = cleaned[key]
        return True


class RedactingJsonFormatter(logging.Formatter):
    """Structured JSON formatter with ISO-8601 UTC timestamps and safe exception formatting."""

    def format(self, record: logging.LogRecord) -> str:
        ts = dt.datetime.fromtimestamp(record.created, tz=dt.timezone.utc).isoformat()
        payload: dict[str, Any] = {
            "timestamp_utc": ts,
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "line": record.lineno,
            "correlation_id": getattr(record, "correlation_id", get_correlation_id()),
            "message": redact_text(record.getMessage()),
        }
        extras = {
            k: v
            for k, v in record.__dict__.items()
            if k not in _STANDARD_LOG_ATTRS and k != "correlation_id"
        }
        if extras:
            payload["context"] = redact_mapping(extras)
        if record.exc_info:
            payload["exception"] = redact_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure root 'castguard' logger cleanly without duplicating stream handlers."""
    numeric_level = getattr(logging, level.strip().upper(), logging.INFO)
    logger = logging.getLogger("castguard")
    logger.setLevel(numeric_level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(RedactingJsonFormatter())
        handler.addFilter(SensitiveDataFilter())
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.setFormatter(RedactingJsonFormatter())
            if not any(isinstance(flt, SensitiveDataFilter) for flt in handler.filters):
                handler.addFilter(SensitiveDataFilter())

    for handler in logger.handlers:
        handler.setLevel(numeric_level)
    return logger
