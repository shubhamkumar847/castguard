"""Tests for Phase 1.7 foundational Pydantic schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.app.schemas.common import ApiResponse, ErrorDetail, ErrorResponse, HealthResponse


def test_health_response_valid_and_rejects_extra_fields() -> None:
    ok = HealthResponse(status="healthy", service="CASTGUARD", version="1.0.0", environment="development")
    assert ok.status == "healthy"
    assert ok.timestamp_utc is not None

    with pytest.raises(ValidationError):
        HealthResponse(
            status="healthy",
            service="CASTGUARD",
            version="1.0.0",
            environment="development",
            ml_ready=True,  # extra field forbidden
        )

    with pytest.raises(ValidationError):
        HealthResponse(status="unknown", service="CASTGUARD", version="1.0.0", environment="development")


def test_error_response_and_api_response_validation() -> None:
    err = ErrorResponse(
        code="VALIDATION_ERROR",
        message="Invalid query parameter.",
        correlation_id="cid-123",
        details=[ErrorDetail(code="missing", message="Field required", field="query.lead")],
    )
    assert err.status == "error"
    assert len(err.details) == 1

    with pytest.raises(ValidationError):
        ErrorResponse(code="", message="Empty code invalid", correlation_id="cid-123")

    wrapped = ApiResponse[HealthResponse](
        message="Health status retrieved",
        data=HealthResponse(status="healthy", service="CASTGUARD", version="1.0.0", environment="test"),
        correlation_id="cid-123",
    )
    assert wrapped.status == "ok"
    assert wrapped.data.environment == "test"
