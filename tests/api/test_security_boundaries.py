"""Test 7 — Security Boundaries, Secret Hygiene, Label Isolation & Path-Sanitization."""

from __future__ import annotations

import re
from pathlib import Path

import httpx
import pytest

from backend.app.repositories.case_repository import (
    CorruptedCaseRecordError,
    InvalidCaseIdError,
    OfflineVerificationRecord,
    TrustedCaseRepository,
)
from backend.tests.phase7.test_case_repository import _sample_sealed_case
from tests.api.conftest import (
    TEST_READER_HEADERS,
    TEST_READER_KEY,
    TEST_SCORER_HEADERS,
    TEST_SCORER_KEY,
    assert_no_sensitive_or_path_leak,
)

_HARDCODED_SECRET_RE = re.compile(
    r"(?:AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|-----BEGIN (?:RSA|EC|PRIVATE) KEY-----)",
)


@pytest.mark.isolated
def test_isolated_api_test_files_contain_zero_hardcoded_secrets_or_restricted_paths() -> None:
    restricted_tokens = ("ind2019" + "_rfp25", "matched_" + "cases.csv")
    api_test_dir = Path("tests/api")
    for py_file in api_test_dir.glob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert _HARDCODED_SECRET_RE.search(content) is None, f"Secret signature matched in {py_file}"
        for token in restricted_tokens:
            assert token not in content, f"Restricted dataset identifier {token!r} referenced in {py_file}"


@pytest.mark.isolated
def test_isolated_case_repository_blocks_label_exposure_traversal_and_mutation() -> None:
    case = _sample_sealed_case(case_id="CASE-SEC-001")
    offline = OfflineVerificationRecord(case_id="CASE-SEC-001", obs_imd_mm=75.0, y_bust=1)
    repo = TrustedCaseRepository(
        cases=[case],
        offline_verification_records={"CASE-SEC-001": offline},
    )

    resolved = repo.resolve_for_scoring("CASE-SEC-001")
    payload = resolved.to_runtime_payload()
    assert "obs_imd_mm" not in payload
    assert "y_bust" not in payload
    assert resolved.record_sha256 == case.record_sha256

    # Verification label injection must fail closed cleanly
    with pytest.raises(CorruptedCaseRecordError):
        _sample_sealed_case(case_id="CASE-SEC-BAD", y_bust=1)

    for traversal_id in ("../etc/passwd", r"..\..\windows\win.ini", "CASE/SUB", ""):
        with pytest.raises(InvalidCaseIdError):
            repo.resolve_for_scoring(traversal_id)


@pytest.mark.isolated
def test_isolated_error_handling_never_exposes_paths_for_missing_manifest(
    isolated_app_factory,
    tmp_path: Path,
) -> None:
    from backend.app.core.config import Settings

    missing_manifest = tmp_path / "sensitive_subdir" / "cases.json"
    with isolated_app_factory(settings=Settings(environment="test", case_manifest_path=missing_manifest)) as client:
        rd = client.get("/api/v1/reliability/readiness")
        assert rd.status_code == 200
        body = rd.json()
        assert body["case_repository"] == "unavailable"
        assert str(tmp_path) not in body["reason"]
        assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_security_cors_preflight_and_label_injection_sanitization(live_client: httpx.Client) -> None:
    # Rejects arbitrary verification label injection without leaking internals
    resp = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-SEC-LIVE", "y_bust": 1, "obs_imd_mm": 100.0},
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "VALIDATION_ERROR"
    assert_no_sensitive_or_path_leak(resp.json())

    # Local CORS preflight allows configured dev frontend origin without credentials
    opt = live_client.options(
        "/api/v1/reliability/score",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert opt.status_code == 200
    assert opt.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert opt.headers.get("access-control-allow-credentials") != "true"


@pytest.mark.isolated
def test_isolated_auth_and_rbac_enforced_without_secret_leaks(
    isolated_app_factory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from backend.app.core.config import Settings

    with caplog.at_level("INFO", logger="castguard"):
        with isolated_app_factory(default_headers={}) as unauth_client:
            # 1. Health endpoint remains public without credentials -> 200
            h = unauth_client.get("/api/v1/health")
            assert h.status_code == 200

            # 2. Missing credentials on protected endpoints -> 401
            r_unauth_cases = unauth_client.get("/api/v1/cases")
            assert r_unauth_cases.status_code == 401
            assert r_unauth_cases.json()["code"] == "UNAUTHORIZED"
            assert_no_sensitive_or_path_leak(r_unauth_cases.json())

            r_unauth_score = unauth_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
            )
            assert r_unauth_score.status_code == 401
            assert r_unauth_score.json()["code"] == "UNAUTHORIZED"

            # 3. Invalid credentials -> 401
            r_bad = unauth_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
                headers={"Authorization": "Bearer wrong-invalid-secret-key"},
            )
            assert r_bad.status_code == 401
            assert r_bad.json()["code"] == "UNAUTHORIZED"
            assert "wrong-invalid-secret-key" not in r_bad.text
            assert_no_sensitive_or_path_leak(r_bad.json())

            # 4. Read-only role: allowed on cases/readiness/metadata -> 200, blocked on score -> 403
            r_read_cases = unauth_client.get("/api/v1/cases", headers=TEST_READER_HEADERS)
            assert r_read_cases.status_code == 200
            r_read_score = unauth_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
                headers=TEST_READER_HEADERS,
            )
            assert r_read_score.status_code == 403
            assert r_read_score.json()["code"] == "FORBIDDEN"
            assert_no_sensitive_or_path_leak(r_read_score.json())

            # 5. Scoring role: allowed on score -> 200 with unchanged ABSTAIN/p_bust=null invariants
            r_score = unauth_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
                headers=TEST_SCORER_HEADERS,
            )
            assert r_score.status_code == 200
            body = r_score.json()
            assert body["state"] == "ABSTAIN"
            assert body["abstained"] is True
            assert body["p_bust"] is None

    # 6. No raw key material or Authorization header value appears in logs
    log_blob = "\n".join(rec.getMessage() for rec in caplog.records)
    assert TEST_READER_KEY not in log_blob
    assert TEST_SCORER_KEY not in log_blob
    assert "wrong-invalid-secret-key" not in log_blob
    assert "Authorization" not in log_blob

    # 7. Auth bypass is forbidden in production/staging
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="production", auth_enabled=False)
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="staging", allow_insecure_dev_auth_bypass=True)


@pytest.mark.live
def test_live_auth_and_rbac_enforced(api_base_url: str) -> None:
    with httpx.Client(base_url=api_base_url, trust_env=False, timeout=10.0) as raw_client:
        assert raw_client.get("/api/v1/health").status_code == 200
        assert raw_client.get("/api/v1/cases").status_code == 401
        assert (
            raw_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
                headers={"Authorization": "Bearer invalid-live-key"},
            ).status_code
            == 401
        )
        assert raw_client.get("/api/v1/cases", headers=TEST_READER_HEADERS).status_code == 200
        assert (
            raw_client.post(
                "/api/v1/reliability/score",
                json={"case_id": "CASE-TEESTA-DEMO-001"},
                headers=TEST_READER_HEADERS,
            ).status_code
            == 403
        )
        ok = raw_client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-TEESTA-DEMO-001"},
            headers=TEST_SCORER_HEADERS,
        )
        assert ok.status_code == 200
        assert ok.json()["p_bust"] is None
