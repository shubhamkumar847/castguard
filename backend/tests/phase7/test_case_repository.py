"""Phase 7.4 — Trusted immutable case repository & verification-label isolation tests."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import pytest

from backend.app.repositories.case_repository import (
    CaseIntegrityDigestError,
    CorruptedCaseRecordError,
    DuplicateCaseError,
    InvalidCaseIdError,
    OfflineVerificationRecord,
    TrustedCaseRepository,
    UnknownCaseError,
    build_sealed_scoring_case,
)


def _sample_sealed_case(case_id: str = "CASE-SYNTH-001", **overrides):
    defaults = {
        "case_id": case_id,
        "source_dataset": "SYNTHETIC_FIXTURE_CASE",
        "product": "GEFSv12_reforecast",
        "product_version": "v1",
        "variable": "apcp_sfc",
        "issue_time_utc": dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc),
        "valid_window_start_utc": dt.datetime(2019, 7, 10, 3, 0, tzinfo=dt.timezone.utc),
        "valid_window_end_utc": dt.datetime(2019, 7, 11, 3, 0, tzinfo=dt.timezone.utc),
        "feature_available_utc": dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc),
        "lead_day": 3,
        "basin_id": "indian_mainland",
        "cell_index": 7376,
        "lat": 20.0,
        "lon": 78.0,
        "in_valid_cell_mask": True,
        "member_precip_mm": {"c00": 12.0, "p01": 10.5, "p02": 14.0, "p03": 11.2, "p04": 13.1},
        "is_synthetic_fixture": True,
    }
    defaults.update(overrides)
    return build_sealed_scoring_case(**defaults)


def test_trusted_case_resolution_and_verification_label_isolation() -> None:
    case = _sample_sealed_case()
    offline_rec = OfflineVerificationRecord(case_id="CASE-SYNTH-001", obs_imd_mm=95.0, y_bust=1)
    repo = TrustedCaseRepository(
        cases=[case],
        offline_verification_records={"CASE-SYNTH-001": offline_rec},
    )

    resolved = repo.resolve_for_scoring("CASE-SYNTH-001")
    payload = resolved.to_runtime_payload()
    assert "obs_imd_mm" not in payload
    assert "y_bust" not in payload
    assert not hasattr(resolved, "y_bust")
    assert not hasattr(resolved, "obs_imd_mm")

    # Separate offline access stays isolated from runtime scoring payloads
    assert repo.get_offline_verification_only("CASE-SYNTH-001") == offline_rec


def test_repository_rejects_unknown_traversal_duplicate_tamper_and_label_leak(tmp_path: Path) -> None:
    case = _sample_sealed_case()
    repo = TrustedCaseRepository(cases=[case])

    with pytest.raises(UnknownCaseError):
        repo.resolve_for_scoring("CASE-UNKNOWN-999")

    for bad_id in ("", "../etc/passwd", r"..\..\secret", "CASE/SUB"):
        with pytest.raises(InvalidCaseIdError):
            repo.resolve_for_scoring(bad_id)

    with pytest.raises(DuplicateCaseError):
        TrustedCaseRepository(cases=[case, case])

    # Tampered SHA-256 rejected
    tampered = case.model_copy(update={"lead_day": 8})
    with pytest.raises(CaseIntegrityDigestError):
        TrustedCaseRepository(cases=[tampered])

    # Forbidden verification keys rejected during case construction
    with pytest.raises(CorruptedCaseRecordError, match="VERIFICATION_LABEL_LEAKAGE"):
        _sample_sealed_case(y_bust=1)

    # Manifest-backed file load + tampering detection
    m_path = tmp_path / "cases.json"
    cases_list = [case.model_dump(mode="json")]
    m_sha = hashlib.sha256(json.dumps({"cases": cases_list}, sort_keys=True).encode("utf-8")).hexdigest()
    m_path.write_text(json.dumps({"cases": cases_list, "manifest_sha256": m_sha}, indent=2), encoding="utf-8")

    file_repo = TrustedCaseRepository(manifest_path=m_path)
    assert file_repo.resolve_for_scoring("CASE-SYNTH-001").cell_index == 7376

    # Corrupt manifest SHA
    m_path.write_text(json.dumps({"cases": cases_list, "manifest_sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(CaseIntegrityDigestError):
        TrustedCaseRepository(manifest_path=m_path)
