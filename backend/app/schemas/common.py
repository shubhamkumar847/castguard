"""Foundational API request/response schemas (no Phase 2+ scoring contracts)."""

from __future__ import annotations

import datetime as dt
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class HealthResponse(BaseModel):
    """Validated service health response schema for GET /api/v1/health."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["healthy", "degraded"] = Field(
        ...,
        description="Operational status of the backend HTTP foundation.",
    )
    service: str = Field(..., min_length=2, max_length=64, description="Configured service name.")
    version: str = Field(..., min_length=1, max_length=32, description="Application semantic version.")
    environment: Literal["development", "staging", "production", "test"] = Field(
        ...,
        description="Active deployment runtime environment.",
    )
    timestamp_utc: dt.datetime = Field(
        default_factory=lambda: dt.datetime.now(dt.timezone.utc),
        description="UTC timestamp of the health check response.",
    )


class ErrorDetail(BaseModel):
    """Structured field-level validation or domain error item."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=1, max_length=64, description="Machine-readable error detail code.")
    message: str = Field(..., min_length=1, max_length=256, description="Safe human-readable message.")
    field: str | None = Field(default=None, max_length=128, description="Optional dotted input field path.")


class ErrorResponse(BaseModel):
    """Standard safe API error envelope returned by global exception handlers."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["error"] = "error"
    code: str = Field(..., min_length=1, max_length=64, description="Machine-readable error code.")
    message: str = Field(..., min_length=1, max_length=256, description="Safe error summary without internals.")
    correlation_id: str = Field(..., min_length=1, max_length=64, description="Request trace identifier.")
    details: list[ErrorDetail] = Field(default_factory=list, description="Optional sanitized error details.")


class ApiResponse(BaseModel, Generic[T]):
    """Consistent generic API response wrapper for Phase 1+ read endpoints."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"
    message: str = Field(..., min_length=1, max_length=256)
    data: T
    correlation_id: str | None = Field(default=None, max_length=64)
