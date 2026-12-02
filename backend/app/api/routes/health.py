"""Health check API endpoint."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.core.config import Settings, get_settings
from backend.app.schemas.common import ErrorResponse, HealthResponse
from backend.app.services.health_service import build_health_status

router = APIRouter()


def get_active_settings(request: Request) -> Settings:
    """Resolve app-scoped settings with clean fallback to cached settings."""
    app_settings = getattr(request.app.state, "settings", None)
    return app_settings if isinstance(app_settings, Settings) else get_settings()


def get_health_provider() -> Callable[[Settings], HealthResponse]:
    """Dependency provider enabling clean unit-test failure simulation."""
    return build_health_status


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Backend Service Health Check",
    description="Report accurate Phase 1 backend service health without claiming unbuilt ML/DB readiness.",
    responses={
        503: {"model": ErrorResponse, "description": "Service health check failed."},
        500: {"model": ErrorResponse, "description": "Unexpected internal error."},
    },
)
def read_health(
    settings: Settings = Depends(get_active_settings),
    provider: Callable[[Settings], HealthResponse] = Depends(get_health_provider),
) -> HealthResponse:
    """Evaluate backend service health and return validated HealthResponse."""
    try:
        health = provider(settings)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backend health check unavailable.",
        ) from exc

    if health.status != "healthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backend service reported degraded status.",
        )
    return health
