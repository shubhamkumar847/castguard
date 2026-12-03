"""Shared fixtures, markers, and scientific/security invariant helpers for CASTGUARD API tests."""

from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.security import hash_api_key
from backend.app.main import create_app
from backend.app.services.reliability_service import RuntimeArtifactState

DEFAULT_API_BASE_URL = os.environ.get("CASTGUARD_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
TEST_READER_KEY = os.environ.get("CASTGUARD_TEST_READER_KEY", "castguard-test-reader-key")
TEST_SCORER_KEY = os.environ.get("CASTGUARD_TEST_SCORER_KEY", "castguard-test-scorer-key")
TEST_API_KEY_HASHES = {
    hash_api_key(TEST_READER_KEY): "reader",
    hash_api_key(TEST_SCORER_KEY): "scorer",
}
TEST_READER_HEADERS = {"Authorization": f"Bearer {TEST_READER_KEY}"}
TEST_SCORER_HEADERS = {"Authorization": f"Bearer {TEST_SCORER_KEY}"}
SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")
APPROVED_C1_MEMBERS = ("c00", "p01", "p02", "p03", "p04")

_ABS_PATH_OR_TRACE_RE = re.compile(
    r"(?:traceback \(most recent call last\)|[a-zA-Z]:\\\\[A-Za-z0-9_ .\\-]+|[a-zA-Z]:/[A-Za-z0-9_ ./-]+|/Users/|/home/|/var/)",
    re.IGNORECASE,
)
_SECRET_WORDS = ("password=", "secret_key", "api_key=", "earthdata_token", "bearer ", "token=")


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--api-base-url",
        action="store",
        default=DEFAULT_API_BASE_URL,
        help="Base URL of running CASTGUARD backend for Mode A live HTTP tests.",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "live: Mode A live HTTP tests against running http://127.0.0.1:8000 server.")
    config.addinivalue_line("markers", "isolated: Mode B isolated FastAPI TestClient & mock/override tests.")


def assert_no_sensitive_or_path_leak(payload: Any) -> None:
    """Assert response text contains no tracebacks, absolute paths, or secret literals."""
    blob = payload if isinstance(payload, str) else json.dumps(payload, default=str)
    match = _ABS_PATH_OR_TRACE_RE.search(blob)
    assert match is None, f"Unexpected path or traceback leaked in response: {match.group(0)!r}"
    lower = blob.lower()
    for token in _SECRET_WORDS:
        assert token not in lower, f"Sensitive token pattern {token!r} found in response."


def assert_reliability_invariants(body: dict[str, Any]) -> None:
    """Validate mandatory CASTGUARD reliability decision & safety wording invariants."""
    state = body.get("state")
    decision = body.get("decision")
    abstained = body.get("abstained")
    p_bust = body.get("p_bust")
    label = body.get("label") or ""
    safety_notice = str(body.get("safety_notice") or "")

    assert state in ("TRUST", "CAUTION", "ABSTAIN"), f"Invalid state: {state!r}"
    assert decision == state, f"Decision {decision!r} contradicts state {state!r}"
    assert "not a flood warning" in safety_notice.lower() or "not flood probability" in safety_notice.lower()
    assert "is flood probability" not in safety_notice.lower()

    if state == "ABSTAIN":
        assert abstained is True, f"ABSTAIN must set abstained=True, got {abstained!r}"
        assert p_bust is None, f"ABSTAIN must set p_bust=None, got {p_bust!r}"
        reasons = body.get("reason_codes")
        assert isinstance(reasons, list) and len(reasons) >= 1, "ABSTAIN must include >=1 reason code"
        assert isinstance(body.get("evidence"), list), "ABSTAIN evidence must be a list"
        assert isinstance(body.get("provenance"), dict), "ABSTAIN provenance must be a dict"
    elif state in ("TRUST", "CAUTION"):
        assert abstained is False, f"{state} must set abstained=False, got {abstained!r}"
        assert isinstance(p_bust, (int, float)) and not isinstance(p_bust, bool), f"{state} requires numeric p_bust"
        assert math.isfinite(p_bust) and 0.0 <= float(p_bust) <= 1.0, f"Invalid p_bust {p_bust!r}"
        combined_text = f"{label} {body.get('explanation') or ''}".lower()
        assert "guaranteed safety" not in combined_text
        assert "safe from flood" not in combined_text
        if state == "TRUST":
            assert label == "No elevated bust signal", (
                f"TRUST exact label must be 'No elevated bust signal', got {label!r}"
            )
        if state == "CAUTION":
            assert "elevated bust signal" in label.lower(), f"Unexpected CAUTION label: {label!r}"


def valid_inline_score_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid C1/C2/C3 synthetic inline ReliabilityScoreRequest payload."""
    payload: dict[str, Any] = {
        "product": "GEFSv12_reforecast",
        "issue_time_utc": "2019-07-08T00:00:00Z",
        "lead_day": 3,
        "lat": 20.0,
        "lon": 78.0,
        "feature_available_utc": "2019-07-08T00:00:00Z",
        "member_precip_mm": {"c00": 12.0, "p01": 10.5, "p02": 14.0, "p03": 11.2, "p04": 13.1},
        "extra_metadata_keys": [],
    }
    payload.update(overrides)
    return payload


@pytest.fixture(scope="session")
def api_base_url(request: pytest.FixtureRequest) -> str:
    return str(request.config.getoption("--api-base-url")).rstrip("/")


@pytest.fixture(scope="session")
def live_client(api_base_url: str) -> httpx.Client:
    """Real HTTP client targeting the live local backend (never falls back to mocks)."""
    client = httpx.Client(
        base_url=api_base_url,
        headers=TEST_SCORER_HEADERS,
        trust_env=False,
        timeout=10.0,
    )
    try:
        resp = client.get("/api/v1/health")
    except Exception as exc:
        client.close()
        pytest.fail(
            f"Live CASTGUARD backend unreachable at {api_base_url} ({type(exc).__name__}). "
            "Start START_BACKEND/START.bat before running Mode A live tests."
        )
    if resp.status_code != 200:
        client.close()
        pytest.fail(f"Live CASTGUARD backend health returned unexpected HTTP {resp.status_code} at {api_base_url}.")
    yield client
    client.close()


@pytest.fixture
def isolated_app_factory():
    """Factory creating isolated FastAPI app instances with optional RuntimeArtifactState overrides."""
    def _factory(
        *,
        settings: Settings | None = None,
        artifact_state: RuntimeArtifactState | None = None,
        default_headers: dict[str, str] | None = None,
        preserve_settings: bool = False,
    ) -> TestClient:
        if settings is None:
            resolved_settings = Settings(
                environment="test",
                api_key_hashes=TEST_API_KEY_HASHES,
            )
        elif not preserve_settings and settings.auth_enabled and not settings.api_key_hashes:
            resolved_settings = settings.model_copy(update={"api_key_hashes": TEST_API_KEY_HASHES})
        else:
            resolved_settings = settings
        app = create_app(resolved_settings)
        if artifact_state is not None:
            app.state.artifact_state = artifact_state
        client_headers = TEST_SCORER_HEADERS if default_headers is None else default_headers
        return TestClient(app, raise_server_exceptions=False, headers=client_headers)

    return _factory
