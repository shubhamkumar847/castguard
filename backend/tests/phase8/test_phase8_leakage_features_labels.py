"""Phase 8.4, 8.5 & 8.6 — Target/Label boundaries, leakage isolation & feature reproducibility tests."""

from __future__ import annotations

import datetime as dt

import pytest

from backend.model_training.baselines.historical import HistoricalBaselineEstimator
from backend.model_training.calibration import CalibratorFitter
from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.phase4_features.feature_schema import AUTHORITATIVE_FEATURE_SCHEMA, FEATURE_SCHEMA_VERSION
from backend.phase4_features.part2_pipeline import Part2FeatureRequest, Phase4Part2Pipeline
from backend.phase4_target.error_engine import ErrorInputRecord, ForecastErrorEngine
from backend.phase4_target.target_spec import TargetDefinitionSpec
from backend.phase4_target.threshold_engine import ThresholdApplicationEngine, ThresholdConfiguration
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError


def test_target_error_threshold_boundaries_and_c4_gate() -> None:
    # Hand check using synthetic TargetDefinitionSpec & ThresholdConfiguration:
    # mean({30, 35, 40, 32, 38}) = 35.0 mm; obs = 10.0 mm -> signed_err=+25.0, abs_err=25.0
    spec = TargetDefinitionSpec(formula_id="T1", is_synthetic_non_production=True)
    rec = ErrorInputRecord(
        event_id="P8_ERR_001",
        cell_index=7376,
        lat=20.0,
        lon=78.0,
        issue_time_utc=dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc),
        lead_day=1,
        valid_window_start_utc=dt.datetime(2019, 7, 8, 3, 0, tzinfo=dt.timezone.utc),
        valid_window_end_utc=dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc),
        member_precip_mm={"c00": 30.0, "p01": 35.0, "p02": 40.0, "p03": 32.0, "p04": 38.0},
        obs_imd_mm=10.0,
    )
    err_rec = ForecastErrorEngine().compute_single_error(rec, spec)
    assert err_rec.signed_error_mm == pytest.approx(25.0)
    assert err_rec.abs_error_mm == pytest.approx(25.0)

    # Strict > threshold boundary at tau=25.0 -> exact tie yields y_bust=0; tau=24.99 -> y_bust=1
    th_eq = ThresholdConfiguration(
        formula_id="T1",
        tau_mm=25.0,
        is_synthetic_non_production=True,
        status="SYNTHETIC_FIXTURE_ONLY",
    )
    th_lt = ThresholdConfiguration(
        formula_id="T1",
        tau_mm=24.99,
        is_synthetic_non_production=True,
        status="SYNTHETIC_FIXTURE_ONLY",
    )
    assert ThresholdApplicationEngine().apply(err_rec, th_eq, spec).y_bust == 0
    assert ThresholdApplicationEngine().apply(err_rec, th_lt, spec).y_bust == 1

    # Missing verification observation fails cleanly without fabricating a label
    miss_rec = rec.model_copy(update={"obs_imd_mm": None})
    with pytest.raises(ContractValidationError, match="MISSING_OBSERVATION"):
        ForecastErrorEngine().compute_single_error(miss_rec, spec)

    # Production C4 remains strictly blocked
    prod_spec = TargetDefinitionSpec(formula_id="T1", c4_approved_by_owner=False)
    prod_th = ThresholdConfiguration(formula_id="T1", tau_mm=25.0, c4_approved_by_owner=False)
    with pytest.raises(BlockedDecisionError):
        ThresholdApplicationEngine().apply(err_rec, prod_th, prod_spec)


def test_leakage_isolation_and_deterministic_feature_schema() -> None:
    # Leakage safeguard: >=9d purge gap, group disjointness, historical prior ignores val/test
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())

    assert set(split.manifest.train.group_ids).isdisjoint(split.manifest.val.group_ids)
    assert set(split.manifest.train.group_ids).isdisjoint(split.manifest.test.group_ids)
    assert set(split.manifest.val.group_ids).isdisjoint(split.manifest.test.group_ids)

    # Calibrator trained strictly on validation split cannot be confused with test split
    lgbm = LightGBMTrainer().train(split)
    cal = CalibratorFitter.fit_on_validation(
        method="platt",
        val_records=split.val_records,
        split_manifest=split.manifest,
        base_model_artifact=lgbm,
        min_val_samples=15,
    )
    assert cal.val_partition_sha256 == split.manifest.val.partition_sha256
    assert cal.val_partition_sha256 != split.manifest.test.partition_sha256

    hist = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    assert hist.train_partition_sha256 == split.manifest.train.partition_sha256

    # Feature schema count, exact ordering, determinism & null prior-cycle behavior
    pipeline = Phase4Part2Pipeline()
    req = Part2FeatureRequest(
        event_id="P8_FEAT_001",
        cell_index=7376,
        lat=20.0,
        lon=78.0,
        issue_time_utc=dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc),
        lead_day=3,
        feature_available_utc=dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc),
        member_precip_mm={"c00": 12.0, "p01": 10.0, "p02": 14.0, "p03": 11.0, "p04": 13.0},
    )
    o1 = pipeline.compute_features(req)
    o2 = pipeline.compute_features(req)
    assert o1.output_sha256 == o2.output_sha256
    assert o1.feature_schema_version == FEATURE_SCHEMA_VERSION
    assert tuple(o1.features_ordered.keys()) == AUTHORITATIVE_FEATURE_SCHEMA.ordered_names
    assert len(o1.features_ordered) == 28
    assert o1.features_ordered["cycle_comparison_available"] is False
    assert o1.features_ordered["cycle_diff_mean_mm"] is None  # no silent imputation when prior absent
