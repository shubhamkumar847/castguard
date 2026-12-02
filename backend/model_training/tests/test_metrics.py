"""Unit tests for Phase 5.7 prevalence-anchored performance metrics engine."""

from __future__ import annotations

import numpy as np
import pytest

from backend.model_training.metrics import evaluate_binary_metrics
from backend.model_training.tests.synthetic_fixtures import make_synthetic_samples
from backend.pipelines.contracts import ContractValidationError


def test_metrics_undefined_handling_never_fakes_zero() -> None:
    # Single-class zero-positive records + all probabilities below threshold -> PR-AUC, precision, BSS are None
    records = make_synthetic_samples(n_days=5, cells_per_day=2, force_y_value=0)
    probs = np.full(len(records), 0.1, dtype=np.float64)

    rep = evaluate_binary_metrics(
        model_id="test_m",
        model_version="v1",
        records=records,
        predicted_probs=probs,
        p_historical_ref=0.0,
    )
    assert rep.positive_prevalence == 0.0
    assert rep.pr_auc is None
    assert rep.precision is None
    assert rep.recall is None
    assert rep.brier_skill_score is None
    assert "PR_AUC_UNDEFINED_SINGLE_CLASS_LABELS" in rep.limitation_notices
    assert "PRECISION_UNDEFINED_ZERO_POSITIVE_PREDICTIONS" in rep.limitation_notices
    assert "RECALL_UNDEFINED_ZERO_POSITIVE_LABELS" in rep.limitation_notices


def test_metrics_mixed_classes_and_missing_label_accounting() -> None:
    records = make_synthetic_samples(n_days=10, cells_per_day=2, include_missing_labels=True)
    # Assign high probabilities to synthetic positives and low to negatives
    probs = np.array([0.85 if r.y_bust == 1 else 0.15 for r in records], dtype=np.float64)

    rep = evaluate_binary_metrics(
        model_id="test_m",
        model_version="v1",
        records=records,
        predicted_probs=probs,
        p_historical_ref=0.5,
        is_calibrated_probability=True,
    )
    assert rep.missing_excluded_count > 0
    assert rep.valid_label_count + rep.missing_excluded_count == len(records)
    assert rep.pr_auc is not None and rep.pr_auc > 0.9
    assert rep.precision == pytest.approx(1.0)
    assert rep.recall == pytest.approx(1.0)
    assert rep.brier_skill_score is not None and rep.brier_skill_score > 0.8
    assert "UNCALIBRATED_SCORES_WARNING" not in rep.limitation_notices


def test_metrics_rejects_invalid_probs_or_all_missing() -> None:
    records = make_synthetic_samples(n_days=4, cells_per_day=1)
    with pytest.raises(ContractValidationError, match="INVALID_PROBABILITY_RANGE"):
        evaluate_binary_metrics(
            model_id="m",
            model_version="v1",
            records=records,
            predicted_probs=[1.2, 0.2, 0.3, 0.4],
        )

    all_missing = [r.model_copy(update={"y_bust": None}) for r in records]
    with pytest.raises(ContractValidationError, match="ZERO_VALID_EVAL_LABELS"):
        evaluate_binary_metrics(
            model_id="m",
            model_version="v1",
            records=all_missing,
            predicted_probs=[0.2, 0.2, 0.2, 0.2],
        )
