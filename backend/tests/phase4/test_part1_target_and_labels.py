"""Comprehensive verification tests for CASTGUARD Phase 4 Part 1 (Subphases 4.1–4.6)."""

from __future__ import annotations

import datetime as dt
import math

import pytest
from pydantic import ValidationError

from backend.phase4_target import (
    ERROR_ENGINE_VERSION,
    LABEL_PIPELINE_VERSION,
    LABEL_SCHEMA_VERSION,
    TARGET_SPEC_VERSION,
    THRESHOLD_CONFIG_VERSION,
    ErrorInputRecord,
    ForecastErrorEngine,
    TargetDefinitionSpec,
    ThresholdApplicationEngine,
    ThresholdConfiguration,
    assert_part1_version_compatibility,
    build_part1_governance_handoff_manifest,
    build_part1_version_manifest,
    execute_part1_pipeline,
)
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError
from backend.pipelines.validators import expected_03utc_window


def _make_err_input(
    event_id: str,
    cell_index: int,
    day_offset: int,
    lead_day: int,
    fcst_val: float,
    obs_val: float | None,
    *,
    lat: float = 20.0,
    lon: float = 78.0,
    event_complete: bool = True,
    window_shift_hours: int = 0,
) -> ErrorInputRecord:
    t0 = dt.datetime(2019, 7, 1, 0, 0, tzinfo=dt.timezone.utc) + dt.timedelta(days=day_offset)
    w_start, w_end = expected_03utc_window(t0, lead_day)
    if window_shift_hours:
        w_start += dt.timedelta(hours=window_shift_hours)
    return ErrorInputRecord(
        event_id=event_id,
        cell_index=cell_index,
        lat=lat,
        lon=lon,
        issue_time_utc=t0,
        lead_day=lead_day,
        valid_window_start_utc=w_start,
        valid_window_end_utc=w_end,
        member_precip_mm={m: fcst_val for m in ("c00", "p01", "p02", "p03", "p04")},
        obs_imd_mm=obs_val,
        event_complete=event_complete,
    )


def test_c4_gate_blocks_production_target_and_threshold() -> None:
    prod_spec = TargetDefinitionSpec(formula_id="T1", c4_approved_by_owner=False, is_synthetic_non_production=False)
    with pytest.raises(BlockedDecisionError, match="C4_OPEN"):
        prod_spec.assert_permitted()

    null_thresh = ThresholdConfiguration(status="BLOCKED_C4_OPEN", tau_mm=None, formula_id=None)
    with pytest.raises(BlockedDecisionError, match="C4_OPEN"):
        null_thresh.assert_permitted_for_application()

    unapproved_thresh = ThresholdConfiguration(formula_id="T1", tau_mm=50.0, c4_approved_by_owner=False)
    with pytest.raises(BlockedDecisionError, match="C4_OPEN"):
        unapproved_thresh.assert_permitted_for_application()

    # Frozen immutability guarantees threshold cannot be silently modified
    with pytest.raises(ValidationError):
        unapproved_thresh.tau_mm = 10.0  # type: ignore[misc]


def test_hand_calculated_forecast_errors_and_invalid_spatial_rejection() -> None:
    synth_spec = TargetDefinitionSpec(formula_id="T3b", is_synthetic_non_production=True)
    engine = ForecastErrorEngine()
    hand_results = engine.verify_hand_calculated_examples(synth_spec, tolerance_mm=1e-9)
    assert len(hand_results) == 4
    assert all(r["max_abs_diff_vs_hand"] <= 1e-9 for r in hand_results)

    # Off-grid coordinate (spatial mismatch) rejected cleanly
    bad_lat_rec = _make_err_input("ev_bad_lat", 0, 0, 1, 10.0, 10.0, lat=20.13)
    with pytest.raises(ContractValidationError, match="exact 0.25-deg lattice"):
        engine.compute_single_error(bad_lat_rec, synth_spec)

    # Negative/missing obs rejected in standalone error engine
    with pytest.raises(ContractValidationError, match="MISSING_OBSERVATION"):
        engine.compute_single_error(_make_err_input("ev_none", 0, 0, 1, 10.0, None), synth_spec)
    with pytest.raises(ContractValidationError, match="INVALID_OBSERVATION_VALUE"):
        engine.compute_single_error(_make_err_input("ev_neg", 0, 0, 1, 10.0, -0.5), synth_spec)


def test_threshold_boundary_below_equal_above_and_mismatches() -> None:
    spec = TargetDefinitionSpec(formula_id="T1", is_synthetic_non_production=True)
    thresh = ThresholdConfiguration(
        formula_id="T1",
        tau_mm=25.0,
        status="SYNTHETIC_FIXTURE_ONLY",
        is_synthetic_non_production=True,
    )
    err_eng = ForecastErrorEngine()
    thr_eng = ThresholdApplicationEngine()

    below = err_eng.compute_single_error(_make_err_input("ev_below", 0, 0, 2, 10.0, 34.9), spec)
    equal = err_eng.compute_single_error(_make_err_input("ev_equal", 1, 0, 2, 10.0, 35.0), spec)
    above = err_eng.compute_single_error(_make_err_input("ev_above", 2, 0, 2, 10.0, 35.1), spec)

    assert thr_eng.apply(below, thresh, spec).y_bust == 0
    assert thr_eng.apply(equal, thresh, spec).y_bust == 0
    assert thr_eng.apply(above, thresh, spec).y_bust == 1

    # Formula mismatch between 4.1 and 4.3 fails closed
    spec_t2 = TargetDefinitionSpec(formula_id="T2", is_synthetic_non_production=True)
    with pytest.raises(ContractValidationError, match="Formula mismatch"):
        thr_eng.apply(above, thresh, spec_t2)


def test_part1_pipeline_validation_exclusions_duplicates_temporal_and_versioning() -> None:
    spec = TargetDefinitionSpec(formula_id="T1", is_synthetic_non_production=True)
    thresh = ThresholdConfiguration(
        formula_id="T1",
        tau_mm=25.0,
        status="SYNTHETIC_FIXTURE_ONLY",
        is_synthetic_non_production=True,
    )
    records = [
        _make_err_input("ev_1", 0, 0, 1, 10.0, 40.0),      # |E| = 30 > 25 -> BUST (1)
        _make_err_input("ev_1", 1, 0, 1, 10.0, 15.0),      # |E| = 5 <= 25 -> NON_BUST (0)
        _make_err_input("ev_miss", 2, 0, 1, 10.0, None),   # excluded: missing obs
        _make_err_input("ev_nan", 3, 0, 1, 10.0, math.nan),
        _make_err_input("ev_inc", 4, 0, 1, 10.0, 50.0, event_complete=False),
    ]

    pkg = execute_part1_pipeline(records, spec, thresh)
    assert pkg.label_result.quality_report.valid_labeled_count == 2
    assert pkg.label_result.quality_report.positive_bust_count == 1
    assert pkg.label_result.quality_report.negative_non_bust_count == 1
    assert pkg.label_result.quality_report.excluded_count == 3
    assert pkg.validation_summary.cross_verification_passed is True
    assert pkg.validation_summary.mismatches_detected == 0
    assert pkg.validation_summary.deterministic_repeat_sha256_match is True
    assert pkg.validation_summary.leakage_guard_verified is True
    assert pkg.version_bundle.target_version == TARGET_SPEC_VERSION

    # Duplicate event rejection
    dup_records = [_make_err_input("ev_dup", 0, 0, 1, 10.0, 40.0), _make_err_input("ev_dup", 0, 0, 1, 10.0, 40.0)]
    with pytest.raises(ContractValidationError, match="DUPLICATE_EVENT_CELL"):
        execute_part1_pipeline(dup_records, spec, thresh, strict_duplicate_failure=True)

    # Temporal mismatch rejection
    bad_t = [_make_err_input("ev_badt", 0, 0, 1, 10.0, 40.0, window_shift_hours=-3)]
    with pytest.raises(ContractValidationError, match="Temporal mismatch"):
        execute_part1_pipeline(bad_t, spec, thresh, strict_temporal_failure=True)

    # Version incompatibility rejection (4.6)
    with pytest.raises(ContractValidationError, match="INCOMPATIBLE_PART1_VERSIONS"):
        assert_part1_version_compatibility(
            target_version="3.0_legacy",
            error_engine_version=ERROR_ENGINE_VERSION,
            threshold_config_version=THRESHOLD_CONFIG_VERSION,
            label_engine_version=LABEL_PIPELINE_VERSION,
            label_schema_version=LABEL_SCHEMA_VERSION,
        )

    # Version manifest & governance handoff check
    ver = build_part1_version_manifest(
        target_version=TARGET_SPEC_VERSION,
        error_engine_version=ERROR_ENGINE_VERSION,
        threshold_config_version=THRESHOLD_CONFIG_VERSION,
        label_engine_version=LABEL_PIPELINE_VERSION,
        label_schema_version=LABEL_SCHEMA_VERSION,
        input_dataset_sha256="a" * 64,
        output_labels_sha256="b" * 64,
        processing_config_digest="c" * 64,
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
    )
    assert len(ver.manifest_sha256) == 64
    handoff = build_part1_governance_handoff_manifest(pkg=pkg)
    assert handoff["part2_authorized_to_start"] is False
    assert handoff["threshold_contract"]["tau_mm"] is None
    assert handoff["threshold_contract"]["status"] == "BLOCKED_C4_OPEN"
