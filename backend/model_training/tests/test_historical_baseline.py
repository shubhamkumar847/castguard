"""Unit tests for Phase 5.2 historical training-only BUST prevalence baseline."""

from __future__ import annotations

import numpy as np
import pytest

from backend.model_training.baselines.historical import HistoricalBaselineEstimator
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import ContractValidationError


def test_historical_baseline_uses_train_prevalence_only() -> None:
    samples = make_synthetic_samples(n_days=80, cells_per_day=2, include_missing_labels=True)
    # Deliberately invert all test labels to prove fit never reads test partition
    split = generate_chronological_split(samples, synthetic_split_policy())
    mutated_test = [
        r.model_copy(update={"y_bust": 1}) for r in split.test_records
    ]

    artifact = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    valid_train = [r for r in split.train_records if r.y_bust is not None]
    expected_p = sum(int(r.y_bust == 1) for r in valid_train) / len(valid_train)

    assert artifact.valid_train_count == len(valid_train)
    assert artifact.missing_excluded_count == len(split.train_records) - len(valid_train)
    assert artifact.p_historical == pytest.approx(expected_p)
    assert artifact.regime_note == "NOMINAL_MIXED_PREVALENCE"

    preds = HistoricalBaselineEstimator.predict_proba(artifact, mutated_test)
    assert preds.shape == (len(mutated_test),)
    assert np.allclose(preds, expected_p)


def test_historical_baseline_handles_zero_pos_and_zero_neg_safely() -> None:
    zero_pos = make_synthetic_samples(n_days=80, cells_per_day=1, force_y_value=0)
    s0 = generate_chronological_split(zero_pos, synthetic_split_policy())
    a0 = HistoricalBaselineEstimator.fit(s0.train_records, s0.manifest)
    assert a0.p_historical == 0.0
    assert "ZERO_POSITIVE_TRAIN_LABELS" in a0.regime_note

    all_pos = make_synthetic_samples(n_days=80, cells_per_day=1, force_y_value=1)
    s1 = generate_chronological_split(all_pos, synthetic_split_policy())
    a1 = HistoricalBaselineEstimator.fit(s1.train_records, s1.manifest)
    assert a1.p_historical == 1.0
    assert "ZERO_NEGATIVE_TRAIN_LABELS" in a1.regime_note


def test_historical_baseline_fails_closed_on_empty_or_all_missing() -> None:
    samples = make_synthetic_samples(n_days=80, cells_per_day=1)
    split = generate_chronological_split(samples, synthetic_split_policy())

    with pytest.raises(ContractValidationError, match="EMPTY_TRAIN_RECORDS"):
        HistoricalBaselineEstimator.fit([], split.manifest)

    all_missing = [r.model_copy(update={"y_bust": None}) for r in split.train_records]
    with pytest.raises(ContractValidationError, match="ZERO_VALID_TRAIN_LABELS"):
        HistoricalBaselineEstimator.fit(all_missing, split.manifest)
