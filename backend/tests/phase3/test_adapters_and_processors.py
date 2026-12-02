"""Phase 3.3/3.4/3.5 tests — Checksums, retries, planning adapters, processors & restricted data guards."""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pytest

from backend.pipelines.adapters import (
    GEFSv12ReforecastAdapter,
    GuardedImdVerificationStub,
    RetryPolicy,
    compute_file_sha256,
    execute_with_retry,
    verify_manifest_files,
)
from backend.pipelines.contracts import (
    BlockedDecisionError,
    ContractValidationError,
    DatasetManifest,
    ManifestEntry,
    RestrictedDataAccessError,
)
from backend.pipelines.processors import (
    compare_spatial_mask_drift,
    deaccumulate_03utc_window,
    extract_india_subgrid,
    sanitize_restricted_log_context,
)

UTC = dt.timezone.utc


def test_manifest_file_verification_missing_and_corrupt(tmp_path: Path) -> None:
    rel = "gefsv12_reforecast/sample.bin"
    target = tmp_path / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = b"valid-grib-payload"
    target.write_bytes(payload)
    sha = hashlib.sha256(payload).hexdigest()

    entry = ManifestEntry(
        dataset="GEFSv12_reforecast",
        source_url="https://example.org/sample.bin",
        local_rel_path=rel,
        bytes=len(payload),
        sha256=sha,
    )
    res = verify_manifest_files(DatasetManifest(entries=[entry]), tmp_path)
    assert res["verified_count"] == 1

    # Corrupt file content -> checksum mismatch
    target.write_bytes(b"corrupt-grib-bytes")
    with pytest.raises(ContractValidationError, match="checksum_or_size_mismatch"):
        verify_manifest_files(DatasetManifest(entries=[entry]), tmp_path)

    # Missing file on disk
    target.unlink()
    with pytest.raises(ContractValidationError, match="missing="):
        verify_manifest_files(DatasetManifest(entries=[entry]), tmp_path)
    with pytest.raises(FileNotFoundError):
        compute_file_sha256(target)


def test_retry_policy_and_gefsv12_planner() -> None:
    attempts = {"n": 0}
    delays: list[float] = []

    def flaky() -> str:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise TimeoutError("transient timeout")
        return "ok"

    out = execute_with_retry(flaky, RetryPolicy(max_attempts=3, base_delay_sec=0.25), sleep_fn=delays.append)
    assert out == "ok"
    assert delays == [0.25, 0.5]

    planner = GEFSv12ReforecastAdapter()
    plan = planner.build_download_plan(dt.datetime(2019, 7, 8, 0, 0, tzinfo=UTC))
    assert len(plan) == 5
    assert [row["member"] for row in plan] == ["c00", "p01", "p02", "p03", "p04"]
    assert all("2019070800" in row["grib2_url"] for row in plan)

    with pytest.raises(ContractValidationError):
        planner.build_download_plan(dt.datetime(2019, 7, 8, 0, 0, tzinfo=UTC), lead_day_range=(1, 10))


def test_lossless_03utc_deaccumulation_and_missing_steps() -> None:
    steps = {
        (0, 3): np.array([[10.09, 2.0]]),
        (0, 6): np.array([[10.00, 5.0]]),  # -0.09 quantization diff clamped to 0.0
        (6, 12): np.array([[1.0, 1.0]]),
        (12, 18): np.array([[2.0, 1.0]]),
        (18, 24): np.array([[3.0, 1.0]]),
        (24, 27): np.array([[4.0, 1.0]]),
    }
    total, dq = deaccumulate_03utc_window(steps, lead_day=1)
    assert np.allclose(total, np.array([[10.0, 7.0]]))
    assert dq.quantization_clamp_count == 1
    assert dq.min_preclamp_diff_mm == pytest.approx(-0.09)

    incomplete = {k: v for k, v in steps.items() if k != (24, 27)}
    with pytest.raises(ContractValidationError, match="MISSING_FORECAST_STEPS"):
        deaccumulate_03utc_window(incomplete, lead_day=1)


def test_spatial_subgrid_registration_and_mask_drift() -> None:
    glats_desc = np.round(np.arange(90.0, -90.25, -0.25), 6)
    glons_asc = np.round(np.arange(0.0, 360.0, 0.25), 6)
    ilats = np.round(6.5 + np.arange(129) * 0.25, 6)
    ilons = np.round(66.5 + np.arange(135) * 0.25, 6)

    # Plant identifiable coordinates into global grid
    lat_mesh = np.broadcast_to(glats_desc[:, None], (721, 1440))
    sub = extract_india_subgrid(lat_mesh, glats_desc, glons_asc, ilats, ilons)
    assert sub.shape == (129, 135)
    assert sub[0, 0] == pytest.approx(6.5)
    assert sub[-1, 0] == pytest.approx(38.5)

    # Mask drift check
    m1 = np.zeros((129, 135), dtype=bool)
    m2 = np.zeros((129, 135), dtype=bool)
    m1[10, 10] = True
    m2[10, 10] = True
    assert compare_spatial_mask_drift(m1, m2)["identical"] is True
    m2[10, 11] = True
    drift = compare_spatial_mask_drift(m1, m2)
    assert drift["identical"] is False and drift["changed_cells"] == 1


def test_restricted_imd_guard_and_log_sanitization() -> None:
    guard = GuardedImdVerificationStub(c5_cleared=False, allow_synthetic_fixture=False)
    with pytest.raises(BlockedDecisionError, match="C5_OPEN"):
        guard.assert_access_permitted()
    with pytest.raises(RestrictedDataAccessError):
        guard.load_synthetic_fixture(np.zeros((2, 2)))

    cleaned = sanitize_restricted_log_context(
        {
            "obs_imd_mm": 142.3,
            "api_key": "secret-token-value",
            "message": "Authorization: Bearer supersecrettoken12345",
            "safe_count": 4964,
        }
    )
    assert cleaned["obs_imd_mm"] == "[REDACTED]"
    assert cleaned["api_key"] == "[REDACTED]"
    assert "supersecrettoken12345" not in cleaned["message"]
    assert cleaned["safe_count"] == 4964
