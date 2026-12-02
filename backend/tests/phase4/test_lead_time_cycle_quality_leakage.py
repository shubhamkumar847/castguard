"""Tests for CASTGUARD Phase 4.11 Lead Time, 4.12 Cycle Stability, 4.13 Quality & 4.14 Leakage."""

from __future__ import annotations

import datetime as dt
import math

import pytest

from backend.phase4_features.cycle_stability import PriorCycleInput, compute_cycle_stability
from backend.phase4_features.data_quality import assess_forecast_data_quality
from backend.phase4_features.lead_time import compute_lead_time_features
from backend.phase4_features.leakage_guard import enforce_strict_causality
from backend.pipelines.contracts import ContractValidationError
from backend.pipelines.validators import expected_03utc_window


def test_lead_time_days_1_to_9_and_rejections() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    for k in range(1, 10):
        res = compute_lead_time_features(lead_day=k, issue_time_utc=t0)
        assert res.lead_day == k
        assert res.lead_window_end_hour == 24 * k + 3

    for bad_k in (0, -1, 10):
        with pytest.raises(ContractValidationError):
            compute_lead_time_features(lead_day=bad_k, issue_time_utc=t0)

    with pytest.raises(ContractValidationError):
        compute_lead_time_features(lead_day=2, issue_time_utc=dt.datetime(2019, 7, 8, 12, 0, tzinfo=dt.timezone.utc))


def test_cycle_stability_availability_causality_and_window_alignment() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    w_start, w_end = expected_03utc_window(t0, lead_day=2)

    # 1. Unavailable prior cycle -> False & None (never zero!)
    unavail = compute_cycle_stability(
        current_issue_time_utc=t0,
        current_window_start_utc=w_start,
        current_window_end_utc=w_end,
        current_ens_mean_mm=20.0,
        prior_cycle=None,
    )
    assert unavail.cycle_comparison_available is False
    assert unavail.cycle_diff_mean_mm is None and unavail.cycle_abs_change_mean_mm is None

    # 2. Valid earlier cycle available exactly at t0 (boundary check!)
    prior_t0 = t0 - dt.timedelta(days=1)
    prior_ok = PriorCycleInput(
        prior_cycle_init_utc=prior_t0,
        prior_cycle_available_utc=t0,
        prior_valid_window_start_utc=w_start,
        prior_valid_window_end_utc=w_end,
        prior_member_precip_mm={m: 15.0 for m in ("c00", "p01", "p02", "p03", "p04")},
    )
    res_ok = compute_cycle_stability(
        current_issue_time_utc=t0,
        current_window_start_utc=w_start,
        current_window_end_utc=w_end,
        current_ens_mean_mm=20.0,
        prior_cycle=prior_ok,
    )
    assert res_ok.cycle_comparison_available is True
    assert res_ok.cycle_diff_mean_mm == 5.0 and res_ok.cycle_abs_change_mean_mm == 5.0

    # 3. Cycle available after t0 -> rejected
    prior_after = prior_ok.model_copy(update={"prior_cycle_available_utc": t0 + dt.timedelta(minutes=1)})
    with pytest.raises(ContractValidationError, match="UNAVAILABLE_PRIOR_CYCLE"):
        compute_cycle_stability(
            current_issue_time_utc=t0,
            current_window_start_utc=w_start,
            current_window_end_utc=w_end,
            current_ens_mean_mm=20.0,
            prior_cycle=prior_after,
        )

    # 4. Missing availability timestamp rejected (never infer from init time!)
    prior_no_avail = prior_ok.model_copy(update={"prior_cycle_available_utc": None})
    with pytest.raises(ContractValidationError, match="CYCLE_CAUSALITY_VIOLATION"):
        compute_cycle_stability(
            current_issue_time_utc=t0,
            current_window_start_utc=w_start,
            current_window_end_utc=w_end,
            current_ens_mean_mm=20.0,
            prior_cycle=prior_no_avail,
        )

    # 5. Misaligned window rejected
    prior_bad_win = prior_ok.model_copy(update={"prior_valid_window_start_utc": w_start - dt.timedelta(hours=3)})
    with pytest.raises(ContractValidationError, match="CYCLE_WINDOW_ALIGNMENT_MISMATCH"):
        compute_cycle_stability(
            current_issue_time_utc=t0,
            current_window_start_utc=w_start,
            current_window_end_utc=w_end,
            current_ens_mean_mm=20.0,
            prior_cycle=prior_bad_win,
        )


def test_data_quality_distinguishes_zero_missing_invalid_spatial_and_temporal() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    ws, we = expected_03utc_window(t0, 2)

    # Zero precip != missing
    dq_zero = assess_forecast_data_quality(
        {m: 0.0 for m in ("c00", "p01", "p02", "p03", "p04")},
        issue_time_utc=t0,
        lead_day=2,
        lat=20.0,
        lon=78.0,
        window_start_utc=ws,
        window_end_utc=we,
    )
    assert dq_zero.feature_status == "COMPLETE" and dq_zero.valid_member_count == 5

    # Partial availability (None preserved as missing, never 0.0)
    dq_partial = assess_forecast_data_quality(
        {"c00": 5.0, "p01": None, "p02": 7.0, "p03": 8.0, "p04": 9.0},
        issue_time_utc=t0,
        lead_day=2,
        lat=20.0,
        lon=78.0,
        window_start_utc=ws,
        window_end_utc=we,
    )
    assert dq_partial.feature_status == "PARTIAL"
    assert dq_partial.missing_members == ["p01"] and dq_partial.invalid_value_count == 0

    # Invalid value (NaN / negative) marked INVALID distinctly from missing
    dq_inv = assess_forecast_data_quality(
        {"c00": 5.0, "p01": math.nan, "p02": -2.0, "p03": None, "p04": 9.0},
        issue_time_utc=t0,
        lead_day=2,
        lat=20.0,
        lon=78.0,
        window_start_utc=ws,
        window_end_utc=we,
    )
    assert dq_inv.feature_status == "INVALID"
    assert dq_inv.missing_member_count == 1 and dq_inv.invalid_value_count == 2

    # Masked spatial cell / temporal mismatch flagged explicitly
    dq_bad_st = assess_forecast_data_quality(
        {m: 1.0 for m in ("c00", "p01", "p02", "p03", "p04")},
        issue_time_utc=t0,
        lead_day=2,
        lat=20.0,
        lon=78.0,
        window_start_utc=ws - dt.timedelta(hours=3),
        window_end_utc=we,
        in_valid_mask=False,
    )
    assert dq_bad_st.spatial_valid is False and dq_bad_st.temporal_aligned is False
    assert dq_bad_st.feature_status == "INVALID"


def test_leakage_guard_nested_and_timestamp_adversarial_cases() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    # Exact boundary at t0 is valid
    enforce_strict_causality(issue_time_utc=t0, feature_available_utc=t0)

    # Feature after t0 fails
    with pytest.raises(ContractValidationError, match="ISSUE_TIME_CAUSALITY_VIOLATION"):
        enforce_strict_causality(issue_time_utc=t0, feature_available_utc=t0 + dt.timedelta(seconds=1))

    # Missing availability timestamp fails closed
    with pytest.raises(ContractValidationError, match="CAUSALITY_MISSING_PROVENANCE"):
        enforce_strict_causality(issue_time_utc=t0, feature_available_utc=None)

    # Nested dict/list observation/target leak detected deeply
    with pytest.raises(ContractValidationError, match="NESTED_LEAKAGE_DETECTED"):
        enforce_strict_causality(
            issue_time_utc=t0,
            feature_available_utc=t0,
            metadata_payload={"outer": [{"nested_payload": {"y_bust_under": 1}}]},
        )

    # Target column in feature names rejected
    with pytest.raises(ContractValidationError, match="TARGET_OR_OBS_IN_FEATURES"):
        enforce_strict_causality(
            issue_time_utc=t0,
            feature_available_utc=t0,
            feature_names=["lead_day", "obs_imd_mm"],
        )
