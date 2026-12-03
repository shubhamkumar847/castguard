"""End-to-end integration & Part 1 compatibility tests for CASTGUARD Phase 4 Part 2."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from backend.phase4_features import (
    AUTHORITATIVE_FEATURE_SCHEMA,
    FEATURE_SCHEMA_VERSION,
    FeatureValidator,
    Part2FeatureRequest,
    Phase4Part2Pipeline,
    PriorCycleInput,
)
from backend.pipelines.causality import CausalFeatureRequest, compute_causal_ensemble_features
from backend.pipelines.contracts import ContractValidationError
from backend.pipelines.validators import expected_03utc_window


def test_part2_end_to_end_determinism_part1_compatibility_and_causal_v1_projection() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    ws, we = expected_03utc_window(t0, lead_day=3)
    members = {"c00": 4.0, "p01": 6.0, "p02": 8.0, "p03": 10.0, "p04": 12.0}
    prior = PriorCycleInput(
        prior_cycle_init_utc=t0 - dt.timedelta(days=1),
        prior_cycle_available_utc=t0,
        prior_valid_window_start_utc=ws,
        prior_valid_window_end_utc=we,
        prior_member_precip_mm={m: 5.0 for m in ("c00", "p01", "p02", "p03", "p04")},
    )

    req = Part2FeatureRequest(
        event_id="ev_2019070800_d3",
        cell_index=42,
        lat=20.0,
        lon=78.0,
        issue_time_utc=t0,
        lead_day=3,
        feature_available_utc=t0,
        member_precip_mm=members,
        window_start_utc=ws,
        window_end_utc=we,
        prior_cycle=prior,
        reference_threshold_mm=7.0,
    )
    pipe = Phase4Part2Pipeline()
    out1 = pipe.compute_features(req)
    out2 = pipe.compute_features(req)

    # Determinism & schema compliance
    assert out1.output_sha256 == out2.output_sha256
    assert out1.feature_schema_version == FEATURE_SCHEMA_VERSION
    assert tuple(out1.features_ordered.keys()) == AUTHORITATIVE_FEATURE_SCHEMA.ordered_names
    assert out1.validation_report.valid is True
    assert out1.features_ordered["cycle_comparison_available"] is True
    assert out1.features_ordered["cycle_diff_mean_mm"] == 3.0
    assert out1.features_ordered["fcst_ref_exceedance_frac"] == 0.6

    # Exact Phase 3 causal_v1 inference compatibility
    p3_vec = compute_causal_ensemble_features(
        CausalFeatureRequest(
            issue_time_utc=t0,
            lead_day=3,
            feature_available_utc=t0,
            member_precip_mm=members,
        )
    )
    proj_vec = out1.to_phase3_causal_v1()
    assert proj_vec.model_dump() == p3_vec.model_dump()

    # Verify compatibility against persisted or synthesized Part 1 handoff manifest
    handoff_path = Path("D:/Jalpaiguri Hackathon/PHASE_4_PART_1_HANDOFF_MANIFEST.json")
    if handoff_path.is_file():
        handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
    else:
        from backend.phase4_target.part1_pipeline import build_part1_governance_handoff_manifest

        handoff = build_part1_governance_handoff_manifest()
    assert FeatureValidator.verify_part1_handoff_compatibility(handoff) is True


def test_part2_partial_and_invalid_fail_closed_handling() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    ws, we = expected_03utc_window(t0, lead_day=1)

    req_partial = Part2FeatureRequest(
        event_id="ev_partial",
        cell_index=10,
        lat=20.0,
        lon=78.0,
        issue_time_utc=t0,
        lead_day=1,
        feature_available_utc=t0,
        member_precip_mm={"c00": 4.0, "p01": None, "p02": 8.0, "p03": 10.0, "p04": 12.0},
        window_start_utc=ws,
        window_end_utc=we,
    )
    out_p = Phase4Part2Pipeline().compute_features(req_partial)
    assert out_p.quality_assessment.feature_status == "PARTIAL"
    assert out_p.features_ordered["missing_member_count"] == 1
    with pytest.raises(ContractValidationError, match="Cannot project incomplete/invalid"):
        out_p.to_phase3_causal_v1()

    # Future observation embedded in metadata leaks fails pipeline execution immediately
    req_leak = req_partial.model_copy(update={"metadata": {"verification": {"obs_imd_mm": 55.0}}})
    with pytest.raises(ContractValidationError, match="NESTED_LEAKAGE_DETECTED"):
        Phase4Part2Pipeline().compute_features(req_leak)
