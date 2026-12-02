"""Tests for Phase 1.3, 1.5, and 1.8: FastAPI startup, CORS, error safety, and /api/v1/health."""

from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.testclient import TestClient

from backend.app.api.routes.health import get_health_provider
from backend.app.core.config import Settings
from backend.app.main import app as default_app
from backend.app.main import create_app
from backend.app.schemas.common import ErrorResponse, HealthResponse


def test_default_app_import_lifespan_openapi_and_health() -> None:
    assert default_app.title == "CASTGUARD"
    with TestClient(default_app) as client:
        resp = client.get("/api/v1/health", headers={"X-Correlation-ID": "trace-health-001"})
        assert resp.status_code == 200
        assert resp.headers["X-Correlation-ID"] == "trace-health-001"
        body = resp.json()
        assert body["status"] == "healthy"
        assert body["service"] == "CASTGUARD"
        assert body["version"] == default_app.version
        assert body["environment"] == "development"
        assert "timestamp_utc" in body

        # Ensure foundational health endpoint does not claim unbuilt ML/DB or expose internals
        forbidden_keys = {"ml_ready", "database", "db_connected", "forecast_ready", "nasa_earthdata_token", "path"}
        assert forbidden_keys.isdisjoint(set(body.keys()))

        docs = client.get("/docs")
        assert docs.status_code == 200
        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        assert "/api/v1/health" in openapi.json()["paths"]


def test_health_service_failure_and_degraded_return_503_error_schema() -> None:
    test_app = create_app(Settings(_env_file=None, environment="test"))

    def failing_provider(_settings: Settings) -> HealthResponse:
        raise RuntimeError("Simulated internal service failure with secret token=should_not_leak")

    test_app.dependency_overrides[get_health_provider] = lambda: failing_provider
    with TestClient(test_app) as client:
        r_fail = client.get("/api/v1/health")
        assert r_fail.status_code == 503
        err = ErrorResponse.model_validate(r_fail.json())
        assert err.code == "HTTP_503"
        assert "should_not_leak" not in r_fail.text
        assert "Traceback" not in r_fail.text

    def degraded_provider(s: Settings) -> HealthResponse:
        return HealthResponse(status="degraded", service=s.app_name, version=s.app_version, environment=s.environment)

    test_app.dependency_overrides[get_health_provider] = lambda: degraded_provider
    with TestClient(test_app) as client:
        r_deg = client.get("/api/v1/health")
        assert r_deg.status_code == 503
        assert r_deg.json()["code"] == "HTTP_503"


def test_standard_error_responses_404_422_and_safe_500() -> None:
    test_app = create_app(Settings(_env_file=None, environment="production", cors_origins=["https://castguard.local"]))

    probe_router = APIRouter()

    @probe_router.get("/_test_validate")
    def _validate(limit: int = Query(..., ge=1)) -> dict[str, int]:
        return {"limit": limit}

    @probe_router.get("/_test_boom")
    def _boom() -> dict[str, str]:
        raise RuntimeError("Database secret password=supersecret_db_pw traceback internals")

    test_app.include_router(probe_router, prefix="/api/v1")

    with TestClient(test_app, raise_server_exceptions=False) as client:
        r404 = client.get("/api/v1/does-not-exist")
        assert r404.status_code == 404
        e404 = ErrorResponse.model_validate(r404.json())
        assert e404.code == "HTTP_404"

        r422 = client.get("/api/v1/_test_validate?limit=-5")
        assert r422.status_code == 422
        e422 = ErrorResponse.model_validate(r422.json())
        assert e422.code == "VALIDATION_ERROR"
        assert len(e422.details) >= 1

        r500 = client.get("/api/v1/_test_boom", headers={"X-Correlation-ID": "cid-500-safe"})
        assert r500.status_code == 500
        e500 = ErrorResponse.model_validate(r500.json())
        assert e500.code == "INTERNAL_SERVER_ERROR"
        assert e500.correlation_id == "cid-500-safe"
        assert "supersecret_db_pw" not in r500.text
        assert "Traceback" not in r500.text
        assert "RuntimeError" not in r500.text


def test_cors_allows_configured_origin_and_blocks_disallowed_origin() -> None:
    cfg = Settings(_env_file=None, environment="production", cors_origins=["https://allowed.example.com"])
    test_app = create_app(cfg)
    with TestClient(test_app) as client:
        r_ok = client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://allowed.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert r_ok.status_code == 200
        assert r_ok.headers.get("access-control-allow-origin") == "https://allowed.example.com"

        r_bad = client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://evil.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in r_bad.headers
