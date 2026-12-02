"""Tests for Phase 1.6 structured logging, correlation IDs, and secret redaction."""

from __future__ import annotations

import io
import json
import logging

from backend.app.core.logging import (
    RedactingJsonFormatter,
    SensitiveDataFilter,
    configure_logging,
    reset_correlation_id,
    sanitize_correlation_id,
    set_correlation_id,
)
from backend.app.utils.redaction import REDACTED_PLACEHOLDER, redact_mapping, redact_text


def test_redact_text_and_mapping_mask_sensitive_credentials() -> None:
    raw = "Authorization: Bearer super_secret_jwt_12345 api_key=abc987xyz password=letmein"
    cleaned = redact_text(raw)
    assert "super_secret_jwt_12345" not in cleaned
    assert "abc987xyz" not in cleaned
    assert "letmein" not in cleaned
    assert cleaned.count(REDACTED_PLACEHOLDER) >= 3

    masked_map = redact_mapping(
        {
            "environment": "development",
            "api_token": "secret_value_1",
            "nested": {"password": "pw_value", "safe": "ok"},
        }
    )
    assert masked_map["environment"] == "development"
    assert masked_map["api_token"] == REDACTED_PLACEHOLDER
    assert masked_map["nested"]["password"] == REDACTED_PLACEHOLDER
    assert masked_map["nested"]["safe"] == "ok"


def test_structured_json_logging_includes_context_correlation_and_redacts_exceptions() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("castguard.test_unit")
    logger.handlers.clear()
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    handler = logging.StreamHandler(stream)
    handler.setFormatter(RedactingJsonFormatter())
    handler.addFilter(SensitiveDataFilter())
    logger.addHandler(handler)

    token = set_correlation_id("req-trace-001")
    try:
        try:
            raise RuntimeError("Upstream failed using token=ultra_secret_999")
        except RuntimeError as exc:
            logger.error(
                "Call failed with Bearer secret_bearer_777",
                extra={"api_key": "raw_api_key_555", "lead_day": 1},
                exc_info=exc,
            )
    finally:
        reset_correlation_id(token)

    record = json.loads(stream.getvalue().strip())
    assert record["level"] == "ERROR"
    assert record["correlation_id"] == "req-trace-001"
    assert "timestamp_utc" in record
    assert record["module"] == "test_logging_and_redaction"
    assert "secret_bearer_777" not in record["message"]
    assert record["context"]["api_key"] == REDACTED_PLACEHOLDER
    assert record["context"]["lead_day"] == 1
    assert "ultra_secret_999" not in record["exception"]


def test_configure_logging_level_switching_and_handler_dedup() -> None:
    logger_info = configure_logging("WARNING")
    count_before = len(logger_info.handlers)
    assert logger_info.level == logging.WARNING

    logger_debug = configure_logging("DEBUG")
    assert logger_debug.level == logging.DEBUG
    assert len(logger_debug.handlers) == count_before
    configure_logging("INFO")


def test_sanitize_correlation_id() -> None:
    assert sanitize_correlation_id("req_123-abc") == "req_123-abc"
    generated = sanitize_correlation_id("bad header value\nwith spaces!")
    assert len(generated) == 32
    assert generated.isalnum()
