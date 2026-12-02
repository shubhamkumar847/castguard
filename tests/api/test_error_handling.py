"""Test 6 — Documented HTTP Error Envelope Verification (400/404/422/503/500)."""

from __future__ import annotations

import httpx
import pytest

from backend.app.services.reliability_service import RuntimeArtifactState
from backend.tests.phase7.test_case_repository import _sample_sealed_case
from backend.app.repositories.case_repository import TrustedCaseRepository
from tests.api.conftest import assert_no_sensitive_or_path_leak


def _assert_error_envelope(body: dict, expected_code: str, expected_cid: str | None = None) -> None:
    assert set(("status", "code", "message", "correlation_id", "details")).issubset(body.keys())
    assert body["status"] == "error"
    assert body["code"] == expected_code
    assert isinstance(body["message"], str) and len(body["message"]) > 0
    assert isinstance(body["correlation_id"], str) and len(body["correlation_id"]) > 0
    if expected_cid:
        assert body["correlation_id"] == expected_cid
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_error_envelopes_400_404_422(live_client: httpx.Client) -> None:
    # 400 MALFORMED_JSON
    r400 = live_client.post(
        "/api/v1/reliability/score",
        content=b"{bad-json",
        headers={"Content-Type": "application/json", "X-Correlation-ID": "err-400-cid"},
    )
    assert r400.status_code == 400
    assert r400.headers.get("X-Correlation-ID") == "err-400-cid"
    _assert_error_envelope(r400.json(), "MALFORMED_JSON", "err-400-cid")

    # 404 CASE_NOT_FOUND
    r404 = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-NONEXISTENT-999"},
        headers={"X-Correlation-ID": "err-404-cid"},
    )
    assert r404.status_code == 404
    _assert_error_envelope(r404.json(), "CASE_NOT_FOUND", "err-404-cid")

    # 422 VALIDATION_ERROR
    r422 = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-001", "y_bust": 1},
        headers={"X-Correlation-ID": "err-422-cid"},
    )
    assert r422.status_code == 422
    _assert_error_envelope(r422.json(), "VALIDATION_ERROR", "err-422-cid")


@pytest.mark.isolated
def test_isolated_error_envelopes_503_and_500_without_leaks(
    isolated_app_factory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 503 CASE_REPOSITORY_UNAVAILABLE
    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository_error=r"Manifest error at D:\restricted\imd\secret_cases.json"
        )
    ) as c_repo_down:
        r503_repo = c_repo_down.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-ANY-001"},
            headers={"X-Correlation-ID": "err-503-repo"},
        )
        assert r503_repo.status_code == 503
        _assert_error_envelope(r503_repo.json(), "CASE_REPOSITORY_UNAVAILABLE", "err-503-repo")

    # 503 ARTIFACT_DEPENDENCY_UNAVAILABLE (simulated cleanly without modifying real artifacts)
    from backend.app.api.routes import reliability as reliability_route
    from backend.app.services.reliability_orchestrator import ArtifactDependencyUnavailableError

    repo = TrustedCaseRepository(cases=[_sample_sealed_case(case_id="CASE-ERR-001")])
    with isolated_app_factory(artifact_state=RuntimeArtifactState(case_repository=repo)) as c_art:
        def _raise_artifact_err(*_args, **_kwargs):
            raise ArtifactDependencyUnavailableError(r"C:\models\lgbm\secret_bundle.pkl missing")

        monkeypatch.setattr(reliability_route, "score_reliability", _raise_artifact_err)
        r503_art = c_art.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-ERR-001"},
            headers={"X-Correlation-ID": "err-503-art"},
        )
        assert r503_art.status_code == 503
        _assert_error_envelope(r503_art.json(), "ARTIFACT_DEPENDENCY_UNAVAILABLE", "err-503-art")

    # 500 INTERNAL_SERVER_ERROR (never leaks tracebacks, paths, or secrets)
    with isolated_app_factory(artifact_state=RuntimeArtifactState(case_repository=repo)) as c_500:
        def _raise_internal_err(*_args, **_kwargs):
            raise RuntimeError(r"Traceback leak D:\Jalpaiguri Hackathon\secrets\key.pem earthdata_token=abc123")

        monkeypatch.setattr(reliability_route, "score_reliability", _raise_internal_err)
        r500 = c_500.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-ERR-001"},
            headers={"X-Correlation-ID": "err-500-cid"},
        )
        assert r500.status_code == 500
        _assert_error_envelope(r500.json(), "INTERNAL_SERVER_ERROR", "err-500-cid")
