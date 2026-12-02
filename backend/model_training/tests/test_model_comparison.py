"""Unit tests for Phase 5.5 identical held-out test model comparison."""

from __future__ import annotations

import pytest

from backend.model_training.baselines.historical import HistoricalBaselineEstimator
from backend.model_training.baselines.spread_only import SpreadOnlyBaselineEstimator
from backend.model_training.comparison import compare_models_on_identical_test_set
from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import ContractValidationError


def test_model_comparison_runs_on_identical_valid_test_subset() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())

    hist_art = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    spread_art = SpreadOnlyBaselineEstimator().fit_and_freeze(split.train_records, split.manifest)
    lgbm_art = LightGBMTrainer().train(split)

    report = compare_models_on_identical_test_set(
        test_records=split.test_records,
        split_manifest=split.manifest,
        historical_artifact=hist_art,
        spread_artifact=spread_art,
        lgbm_artifact=lgbm_art,
    )

    assert report.is_synthetic_non_production is True
    assert "zero meteorological skill claimed" in report.scientific_disclaimer.lower()
    assert (
        report.historical_metrics.valid_label_count
        == report.spread_only_metrics.valid_label_count
        == report.lightgbm_metrics.valid_label_count
        == report.evaluated_valid_count
    )
    assert (
        report.historical_metrics.positive_prevalence
        == report.spread_only_metrics.positive_prevalence
        == report.lightgbm_metrics.positive_prevalence
    )
    assert report.lgbm_brier_delta_vs_historical == pytest.approx(
        report.lightgbm_metrics.brier_score - report.historical_metrics.brier_score
    )


def test_model_comparison_rejects_modified_test_records_or_mismatched_split() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=2)
    split = generate_chronological_split(samples, synthetic_split_policy())

    hist_art = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    spread_art = SpreadOnlyBaselineEstimator().fit_and_freeze(split.train_records, split.manifest)
    lgbm_art = LightGBMTrainer().train(split)

    with pytest.raises(ContractValidationError, match="TEST_PARTITION_MISMATCH"):
        compare_models_on_identical_test_set(
            test_records=split.test_records[:-1],
            split_manifest=split.manifest,
            historical_artifact=hist_art,
            spread_artifact=spread_art,
            lgbm_artifact=lgbm_art,
        )

    other_hist = hist_art.model_copy(update={"train_partition_sha256": "0" * 64})
    with pytest.raises(ContractValidationError, match="PROVENANCE_MISMATCH"):
        compare_models_on_identical_test_set(
            test_records=split.test_records,
            split_manifest=split.manifest,
            historical_artifact=other_hist,
            spread_artifact=spread_art,
            lgbm_artifact=lgbm_art,
        )
