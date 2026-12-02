"""Test 1 — GET /api/v1/health positive, negative, and resilience verification."""

from __future__ import annotations

import datetime as dt

import httpx
import pytest

from backend.app.api.routes.health import get_health_provider
from backend.app.core.config import Settings
from backend.app.main import create_app
from tests.api.conftest import assert_no_sensitive_or_path_leak


@pytest.mark.live
def test_live_health_positive_contract(live_client: httpx.Client) -> None:
    resp = live_client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert body["status"] == "healthy"
    assert body["service"] == "CASTGUARD"
    assert isinstance(body["version"], str) and len(body["version"]) > 0
    assert body["environment"] in ("development", "staging", "production", "test")

    ts = dt.datetime.fromisoformat(str(body["timestamp_utc"]).replace("Z", "+00:00"))
    assert ts.tzinfo is not None
    assert ts.utcoffset() == dt.timedelta(0)
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH"])
def test_live_health_unsupported_http_methods(live_client: httpx.Client, method: str) -> None:
    resp = live_client.request(method, "/api/v1/health")
    assert resp.status_code == 405
    assert resp.headers["content-type"].startswith("application/json")
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "HTTP_405"
    assert body.get("correlation_id")
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.isolated
def test_isolated_health_provider_failure_returns_sanitized_503() -> None:
    from fastapi.testclient import TestClient

    app = create_app(Settings(environment="test"))

    def _failing_provider(_settings: Settings):
        raise RuntimeError(r"C:\secret\db_failure password=bad")

    app.dependency_overrides[get_health_provider] = lambda: _failing_provider
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/api/v1/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "error"
        assert body["code"] == "HTTP_503"
        assert_no_sensitive_or_path_leak(body)
