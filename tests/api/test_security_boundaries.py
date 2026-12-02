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
from tests.api.conftest import assert_no_sensitive_or_path_leak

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
