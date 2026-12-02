"""Phase 3.6/3.7 tests — Causal t<=t0 ensemble features & C4-blocked bust labeling guard."""

from __future__ import annotations

import datetime as dt

import pytest
from pydantic import ValidationError

from backend.pipelines.causality import (
    CausalFeatureRequest,
    compute_bust_labels_guarded,
    compute_causal_ensemble_features,
)
from backend.pipelines.contracts import BlockedDecisionError

UTC = dt.timezone.utc


def test_causal_ensemble_features_valid() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=UTC)
    req = CausalFeatureRequest(
        issue_time_utc=t0,
        lead_day=1,
        feature_available_utc=t0,
        member_precip_mm={"c00": 10.0, "p01": 12.0, "p02": 14.0, "p03": 16.0, "p04": 18.0},
    )
    vec = compute_causal_ensemble_features(req)
    assert vec.n_members == 5
    assert vec.fcst_ens_mean_mm == pytest.approx(14.0)
    assert vec.fcst_ens_min_mm == pytest.approx(10.0)
    assert vec.fcst_ens_max_mm == pytest.approx(18.0)
    assert vec.fcst_ens_iqr_mm == pytest.approx(4.0)
    assert vec.fcst_ens_std_mm > 0.0


def test_causal_request_blocks_future_leakage_and_wrong_members() -> None:
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=UTC)
    members = {"c00": 10.0, "p01": 12.0, "p02": 14.0, "p03": 16.0, "p04": 18.0}

    # Feature available after t0 -> rejected
    with pytest.raises(ValidationError, match="ISSUE_TIME_CAUSALITY_VIOLATION"):
        CausalFeatureRequest(
            issue_time_utc=t0,
            lead_day=1,
            feature_available_utc=t0 + dt.timedelta(hours=3),
            member_precip_mm=members,
        )

    # Forbidden verification column name -> rejected
    with pytest.raises(ValidationError, match="ISSUE_TIME_CAUSALITY_LEAKAGE"):
        CausalFeatureRequest(
            issue_time_utc=t0,
            lead_day=1,
            feature_available_utc=t0,
            member_precip_mm=members,
            extra_metadata_keys=["obs_imd_mm"],
        )

    # Wrong member count -> rejected
    with pytest.raises(ValidationError, match="Ensemble integrity"):
        CausalFeatureRequest(
            issue_time_utc=t0,
            lead_day=1,
            feature_available_utc=t0,
            member_precip_mm={"c00": 10.0, "p01": 12.0},
        )


def test_bust_labeler_is_strictly_blocked_while_c4_open() -> None:
    with pytest.raises(BlockedDecisionError, match="C4_OPEN"):
        compute_bust_labels_guarded([10.0, 20.0], [15.0, 50.0])
