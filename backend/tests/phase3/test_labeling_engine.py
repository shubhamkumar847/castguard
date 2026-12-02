"""Comprehensive unit tests for CASTGUARD Stage 3.7 BUST Label Engine & C4 Gate."""

from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

import pytest

from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError
from backend.pipelines.labeling import (
    BustLabelEngine,
    LabelingApprovalContract,
    LabelPairInput,
    assert_features_free_of_label_leakage,
)
from backend.pipelines.validators import expected_03utc_window


def _make_pair(
    event_id: str,
    cell_index: int,
    day_offset: int,
    lead_day: int,
    fcst_val: float,
    obs_val: float | None,
    *,
    event_complete: bool = True,
    window_shift_hours: int = 0,
) -> LabelPairInput:
    t0 = dt.datetime(2019, 6, 1, 0, 0, tzinfo=dt.timezone.utc) + dt.timedelta(days=day_offset)
    w_start, w_end = expected_03utc_window(t0, lead_day)
    if window_shift_hours:
        w_start += dt.timedelta(hours=window_shift_hours)
    return LabelPairInput(
        event_id=event_id,
        cell_index=cell_index,
        issue_time_utc=t0,
        lead_day=lead_day,
        valid_window_start_utc=w_start,
        valid_window_end_utc=w_end,
        member_precip_mm={m: fcst_val for m in ("c00", "p01", "p02", "p03", "p04")},
        obs_imd_mm=obs_val,
        event_complete=event_complete,
    )


def test_c4_gate_blocks_production_labeling_by_default() -> None:
    prod_contract = LabelingApprovalContract(
        c4_approved_by_owner=False,
        is_synthetic_non_production=False,
        formula_id="T1",
        tau_mm=50.0,
    )
    pair = _make_pair("ev_20190601_d1", 0, 0, 1, 10.0, 80.0)
    with pytest.raises(BlockedDecisionError, match="C4_OPEN"):
        BustLabelEngine().generate_labels([pair], prod_contract)


def test_t1_t2_t3b_positive_negative_and_exact_boundary_behavior() -> None:
    # tau = 25.0 mm: strict '>' means exact diff == 25.0 is NEGATIVE (0), 25.01 is POSITIVE (1)
    pairs = [
        _make_pair("ev_boundary", 0, 0, 1, 10.0, 35.0),     # |F-O| = 25.0 exact -> 0
        _make_pair("ev_under_pos", 1, 0, 1, 10.0, 35.1),    # O-F = +25.1 -> T1=1, T2=1
        _make_pair("ev_over_pos", 2, 0, 1, 60.0, 10.0),     # F-O = +50.0 -> T1=1, T2=0
    ]
    c_t1 = LabelingApprovalContract(is_synthetic_non_production=True, formula_id="T1", tau_mm=25.0)
    res_t1 = BustLabelEngine().generate_labels(pairs, c_t1)
    by_ev_t1 = {r.event_id: r.y_bust for r in res_t1.labels}
    assert by_ev_t1 == {"ev_boundary": 0, "ev_over_pos": 1, "ev_under_pos": 1}

    c_t2 = LabelingApprovalContract(is_synthetic_non_production=True, formula_id="T2", tau_mm=25.0, min_obs_floor_mm=30.0)
    res_t2 = BustLabelEngine().generate_labels(pairs, c_t2)
    by_ev_t2 = {r.event_id: r.y_bust for r in res_t2.labels}
    assert by_ev_t2 == {"ev_boundary": 0, "ev_over_pos": 0, "ev_under_pos": 1}

    c_t3b = LabelingApprovalContract(is_synthetic_non_production=True, formula_id="T3b", tau_mm=25.0, tau_under_mm=25.0)
    res_t3b = BustLabelEngine().generate_labels(pairs, c_t3b)
    over_rec = [r for r in res_t3b.labels if r.event_id == "ev_over_pos"][0]
    assert over_rec.y_bust == 1 and over_rec.y_bust_under == 0


def test_missing_invalid_incomplete_exclusion_and_determinism(tmp_path: Path) -> None:
    pairs = [
        _make_pair("ev_ok", 10, 0, 2, 5.0, 40.0),
        _make_pair("ev_missing", 11, 0, 2, 5.0, None),
        _make_pair("ev_neg_obs", 12, 0, 2, 5.0, -2.0),
        _make_pair("ev_nan_obs", 13, 0, 2, 5.0, math.nan),
        _make_pair("ev_incomplete", 14, 0, 2, 5.0, 50.0, event_complete=False),
    ]
    contract = LabelingApprovalContract(
        is_synthetic_non_production=True,
        formula_id="T1",
        tau_mm=20.0,
        require_complete_event=True,
    )
    res1 = BustLabelEngine().generate_labels(pairs, contract)
    res2 = BustLabelEngine().generate_labels(list(reversed(pairs)), contract)

    assert res1.quality_report.valid_labeled_count == 1
    assert res1.quality_report.excluded_count == 4
    assert res1.quality_report.labels_sha256 == res2.quality_report.labels_sha256
    assert res1.quality_report.exclusion_counts_by_reason == {
        "MISSING_OBSERVATION": 1,
        "INVALID_OBSERVATION_VALUE": 2,
        "INCOMPLETE_EVENT": 1,
    }
    manifest_sha = BustLabelEngine.write_reproducibility_manifest(res1, tmp_path / "label_manifest.json")
    assert len(manifest_sha) == 64


def test_duplicate_event_temporal_mismatch_and_leakage_rejection() -> None:
    p1 = _make_pair("ev_dup", 0, 0, 1, 10.0, 12.0)
    p1_dup = _make_pair("ev_dup", 0, 0, 1, 10.0, 12.0)
    contract = LabelingApprovalContract(is_synthetic_non_production=True, formula_id="T1", tau_mm=10.0)

    with pytest.raises(ContractValidationError, match="DUPLICATE_EVENT_CELL"):
        BustLabelEngine().generate_labels([p1, p1_dup], contract, strict_duplicate_failure=True)

    bad_time = _make_pair("ev_bad_t", 0, 0, 1, 10.0, 12.0, window_shift_hours=-3)
    with pytest.raises(ContractValidationError, match="Temporal mismatch"):
        BustLabelEngine().generate_labels([bad_time], contract, strict_temporal_failure=True)

    with pytest.raises(ContractValidationError, match="LABEL_TO_FEATURE_LEAKAGE"):
        assert_features_free_of_label_leakage(["fcst_ens_mean_mm", "y_bust", "obs_imd_mm"])
