"""Sensitive data detection and redaction helpers for logs and diagnostics."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

REDACTED_PLACEHOLDER = "[REDACTED]"

_SENSITIVE_KEY_TOKENS = (
    "secret",
    "token",
    "password",
    "passwd",
    "api_key",
    "apikey",
    "x-api-key",
    "auth",
    "credential",
    "private_key",
)

_INLINE_SECRET_PATTERNS = (
    re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)([^\s,;\"']+)"),
    re.compile(r"(?i)(x-api-key\s*[:=]\s*)([^\s,;\"']+)"),
    re.compile(r"(?i)(bearer\s+)([A-Za-z0-9._\-]{8,})"),
    re.compile(r"(?i)\b((?:api_?key|token|secret|password|passwd|credential)\s*[:=]\s*)([^\s,;\"']+)"),
)


def is_sensitive_key(key: str) -> bool:
    """Return True when a key name matches sensitive credential patterns."""
    lowered = key.strip().lower()
    return any(tok in lowered for tok in _SENSITIVE_KEY_TOKENS)


def redact_text(text: str) -> str:
    """Mask inline tokens, bearer headers, and secret key-value substrings inside text."""
    masked = text
    for pattern in _INLINE_SECRET_PATTERNS:
        masked = pattern.sub(rf"\1{REDACTED_PLACEHOLDER}", masked)
    return masked


def redact_value(key: str, value: Any) -> Any:
    """Redact scalar or nested mapping/sequence values when keyed sensitively."""
    if value is None or isinstance(value, bool):
        return value
    if is_sensitive_key(key):
        return REDACTED_PLACEHOLDER
    if isinstance(value, Mapping):
        return redact_mapping(value)
    if isinstance(value, (list, tuple)):
        return [redact_text(v) if isinstance(v, str) else v for v in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def redact_mapping(data: Mapping[str, Any]) -> dict[str, Any]:
    """Return a shallowly-copied dict with sensitive keys and inline tokens masked."""
    return {str(k): redact_value(str(k), v) for k, v in data.items()}
