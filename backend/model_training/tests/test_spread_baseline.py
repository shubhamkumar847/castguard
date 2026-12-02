"""Unit tests for Phase 5.3 spread-only immutable logistic baseline."""

from __future__ import annotations

import numpy as np
import pytest

from backend.model_training.baselines.spread_only import (
    APPROVED_SPREAD_FEATURES,
    SpreadBaselineConfig,
    SpreadOnlyBaselineEstimator,
)
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import ContractValidationError


def test_spread_only_fit_freeze_and_immutability() -> None:
    samples = make_synthetic_samples(n_days=70, cells_per_day=2, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())

    est = SpreadOnlyBaselineEstimator()
    artifact = est.fit_and_freeze(split.train_records, split.manifest)

    assert artifact.feature_names == APPROVED_SPREAD_FEATURES
    assert len(artifact.logistic_coef) == len(APPROVED_SPREAD_FEATURES)
    assert "NOT calibrated" in artifact.calibration_disclaimer

    # Refitting frozen estimator instance must fail closed
    with pytest.raises(ContractValidationError, match="BASELINE_FROZEN_IMMUTABLE"):
        est.fit_and_freeze(split.train_records, split.manifest)

    # Prediction invariance when non-spread features are perturbed
    perturbed_test = []
    for r in split.test_records:
        feats = dict(r.features_ordered)
        feats["fcst_ens_mean_mm"] = 999.0
        feats["lead_day"] = 9
        perturbed_test.append(r.model_copy(update={"features_ordered": feats}))

    p1 = SpreadOnlyBaselineEstimator.predict_proba(artifact, split.test_records)
    p2 = SpreadOnlyBaselineEstimator.predict_proba(artifact, perturbed_test)
    assert np.allclose(p1, p2)
    assert np.all((p1 >= 0.0) & (p1 <= 1.0))


def test_spread_only_rejects_non_spread_features_and_single_class() -> None:
    samples = make_synthetic_samples(n_days=80, cells_per_day=1)
    split = generate_chronological_split(samples, synthetic_split_policy())

    bad_cfg = SpreadBaselineConfig(feature_names=("fcst_ens_std_mm", "fcst_ens_mean_mm"))
    bad_est = SpreadOnlyBaselineEstimator(bad_cfg)
    with pytest.raises(ContractValidationError, match="UNSUPPORTED_SPREAD_FEATURES"):
        bad_est.fit_and_freeze(split.train_records, split.manifest)

    single_class = make_synthetic_samples(n_days=80, cells_per_day=1, force_y_value=0)
    s0 = generate_chronological_split(single_class, synthetic_split_policy())
    with pytest.raises(ContractValidationError, match="SINGLE_CLASS_TRAIN_LABELS"):
        SpreadOnlyBaselineEstimator().fit_and_freeze(s0.train_records, s0.manifest)
