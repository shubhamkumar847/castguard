"""Phase 6.1 — Comprehensive unit tests for runtime input quality validation."""

from __future__ import annotations

import datetime as dt

from backend.phase4_features.feature_schema import FEATURE_SCHEMA_VERSION
from backend.runtime.validation.input_quality import (
    APPROVED_MODEL_INPUT_NAMES,
    validate_runtime_input,
)


def _valid_raw_payload() -> dict:
    return {
        "request_id": "req-001",
        "product": "GEFSv12_reforecast",
        "product_version": "v1",
        "variable": "apcp_sfc",
        "issue_time_utc": "2019-07-08T00:00:00Z",
        "valid_window_start_utc": "2019-07-10T03:00:00Z",
        "valid_window_end_utc": "2019-07-11T03:00:00Z",
        "feature_available_utc": "2019-07-08T00:00:00Z",
        "lead_day": 3,
        "lead_unit": "day",
        "basin_id": "indian_mainland",
        "lat": 20.0,
        "lon": 78.0,
        "coord_unit": "deg",
        "grid_resolution_deg": 0.25,
        "in_valid_cell_mask": True,
        "ensemble_config": "5_member_c00_p01_p04",
        "member_precip_mm": {
            "c00": 12.0,
            "p01": 10.5,
            "p02": 14.0,
            "p03": 11.2,
            "p04": 13.1,
        },
        "precip_unit": "mm/day",
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
    }


def test_input_quality_accepts_valid_payload() -> None:
    res = validate_runtime_input(_valid_raw_payload())
    assert res.valid is True
    assert res.validation_status == "VALID"
    assert res.reason_codes == []
    assert res.normalized_request is not None
    assert res.normalized_request.issue_time_utc.tzinfo == dt.timezone.utc


def test_input_quality_rejects_missing_and_null_and_non_finite_and_units() -> None:
    missing = _valid_raw_payload()
    del missing["issue_time_utc"]
    r_miss = validate_runtime_input(missing)
    assert r_miss.valid is False
    assert "INPUT_MISSING_REQUIRED" in r_miss.reason_codes

    null_val = _valid_raw_payload()
    null_val["precip_unit"] = None
    r_null = validate_runtime_input(null_val)
    assert r_null.valid is False
    assert "INPUT_NULL_VALUE" in r_null.reason_codes

    for bad_num in (float("nan"), float("inf"), float("-inf"), -1.0):
        nan_payload = _valid_raw_payload()
        nan_payload["member_precip_mm"]["p02"] = bad_num
        r_nan = validate_runtime_input(nan_payload)
        assert r_nan.valid is False
        assert "INPUT_NON_FINITE" in r_nan.reason_codes

    bad_unit = _valid_raw_payload()
    bad_unit["precip_unit"] = "inches/day"
    r_unit = validate_runtime_input(bad_unit)
    assert r_unit.valid is False
    assert "UNIT_INCOMPATIBLE" in r_unit.reason_codes


def test_input_quality_rejects_bad_timestamps_mismatch_and_future_leakage() -> None:
    naive_ts = _valid_raw_payload()
    naive_ts["issue_time_utc"] = "2019-07-08T00:00:00"
    r_naive = validate_runtime_input(naive_ts)
    assert r_naive.valid is False
    assert "TIMESTAMP_INVALID" in r_naive.reason_codes

    bad_win = _valid_raw_payload()
    bad_win["valid_window_start_utc"] = "2019-07-10T06:00:00Z"
    r_win = validate_runtime_input(bad_win)
    assert r_win.valid is False
    assert "TIMESTAMP_MISMATCH" in r_win.reason_codes

    future_avail = _valid_raw_payload()
    future_avail["feature_available_utc"] = "2019-07-08T03:00:00Z"
    r_fut = validate_runtime_input(future_avail)
    assert r_fut.valid is False
    assert "TIMESTAMP_FUTURE_LEAKAGE" in r_fut.reason_codes

    obs_leak = _valid_raw_payload()
    obs_leak["obs_imd_mm"] = 88.0
    r_obs = validate_runtime_input(obs_leak)
    assert r_obs.valid is False
    assert "TIMESTAMP_FUTURE_LEAKAGE" in r_obs.reason_codes


def test_input_quality_rejects_duplicate_missing_unexpected_ensemble_and_incomplete_features() -> None:
    dup_list = _valid_raw_payload()
    dup_list["member_precip_mm"] = [
        {"member_id": "c00", "value": 10.0},
        {"member_id": "c00", "value": 12.0},
        {"member_id": "p01", "value": 11.0},
        {"member_id": "p02", "value": 13.0},
        {"member_id": "p03", "value": 9.0},
        {"member_id": "p04", "value": 14.0},
    ]
    r_dup = validate_runtime_input(dup_list)
    assert r_dup.valid is False
    assert "ENSEMBLE_DUPLICATE_MEMBERS" in r_dup.reason_codes

    miss_m = _valid_raw_payload()
    del miss_m["member_precip_mm"]["p04"]
    r_mm = validate_runtime_input(miss_m)
    assert r_mm.valid is False
    assert "ENSEMBLE_MISSING_MEMBERS" in r_mm.reason_codes

    extra_op = _valid_raw_payload()
    extra_op["member_precip_mm"]["p05"] = 20.0
    r_op = validate_runtime_input(extra_op)
    assert r_op.valid is False
    assert "ENSEMBLE_UNEXPECTED_MEMBERS" in r_op.reason_codes

    incomplete_feats = _valid_raw_payload()
    incomplete_feats["precomputed_features"] = {k: 1.0 for k in APPROVED_MODEL_INPUT_NAMES[:-2]}
    r_inc = validate_runtime_input(incomplete_feats)
    assert r_inc.valid is False
    assert "INPUT_INCOMPLETE_FEATURES" in r_inc.reason_codes
