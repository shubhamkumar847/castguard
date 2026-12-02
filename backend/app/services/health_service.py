"""Backend foundation health status evaluation service."""

from __future__ import annotations

from backend.app.core.config import Settings
from backend.app.schemas.common import HealthResponse


def build_health_status(settings: Settings) -> HealthResponse:
    """Build accurate Phase 1 backend health status without unverified ML/DB claims."""
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
