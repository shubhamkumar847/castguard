"""CASTGUARD Phase 5.7 — Prevalence-Anchored Performance Metrics Engine."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.metrics import average_precision_score, brier_score_loss

from backend.model_training.splitting import Phase5SampleRecord
from backend.pipelines.contracts import ContractValidationError

METRICS_MODULE_VERSION = "5.7_performance_metrics_v1"


class PerformanceMetricsReport(BaseModel):
    """Prevalence-anchored classification & probability metric receipt with undefined-metric safety."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    metrics_version: str = METRICS_MODULE_VERSION
    model_id: str
    model_version: str
    evaluated_partition: Literal["train", "val", "test"]
    is_synthetic_non_production: bool
    is_calibrated_probability: bool
    total_record_count: int
    valid_label_count: int
    missing_excluded_count: int
    positive_count: int
    negative_count: int
    positive_prevalence: float = Field(..., ge=0.0, le=1.0)
    decision_threshold: float = Field(..., ge=0.0, le=1.0)
    tp: int
    fp: int
    tn: int
    fn: int
    brier_score: float = Field(..., ge=0.0)
    brier_skill_score: float | None = None
    pr_auc: float | None = None
    precision: float | None = None
    recall: float | None = None
    limitation_notices: list[str]
    report_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def evaluate_binary_metrics(
    *,
    model_id: str,
    model_version: str,
    records: list[Phase5SampleRecord],
    predicted_probs: np.ndarray | list[float],
    evaluated_partition: Literal["train", "val", "test"] = "test",
    is_synthetic_non_production: bool = True,
    p_historical_ref: float | None = None,
    decision_threshold: float = 0.5,
    is_calibrated_probability: bool = False,
    extra_limitations: list[str] | None = None,
) -> PerformanceMetricsReport:
    """Compute Brier, BSS, PR-AUC + prevalence, Precision, Recall, and confusion counts cleanly."""
    probs_arr = np.asarray(predicted_probs, dtype=np.float64)
    if probs_arr.ndim != 1 or len(probs_arr) != len(records):
        raise ContractValidationError(
            f"PREDICTION_LENGTH_MISMATCH: expected {len(records)} predictions, got shape {probs_arr.shape}."
        )
    if not np.all(np.isfinite(probs_arr)) or np.any((probs_arr < 0.0) | (probs_arr > 1.0)):
        raise ContractValidationError("INVALID_PROBABILITY_RANGE: probabilities must be finite in [0, 1].")

    valid_idx = [i for i, r in enumerate(records) if r.y_bust is not None]
    if not valid_idx:
        raise ContractValidationError("ZERO_VALID_EVAL_LABELS: Cannot compute metrics without valid labels.")

    y_true = np.array([int(records[i].y_bust) for i in valid_idx], dtype=np.int32)
    y_prob = probs_arr[valid_idx]

    n_total = len(records)
    n_valid = len(valid_idx)
    n_missing = n_total - n_valid
    n_pos = int(np.sum(y_true == 1))
    n_neg = n_valid - n_pos
    prevalence = float(n_pos / n_valid)

    y_pred = (y_prob >= decision_threshold).astype(np.int32)
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))

    brier = float(brier_score_loss(y_true, y_prob))
    notices: list[str] = list(extra_limitations or [])

    # Brier Skill Score vs training historical reference or test climatology variance
    if p_historical_ref is not None:
        brier_ref = float(np.mean((y_true - float(p_historical_ref)) ** 2))
    else:
        brier_ref = float(prevalence * (1.0 - prevalence))

    if brier_ref <= 1e-12:
        bss: float | None = None
        notices.append("BSS_UNDEFINED_ZERO_REFERENCE_BRIER")
    else:
        bss = float(1.0 - (brier / brier_ref))

    # Undefined metric safety: never report fake 0.0 for undefined PR-AUC, precision, or recall
    if n_pos == 0 or n_neg == 0:
        pr_auc: float | None = None
        notices.append("PR_AUC_UNDEFINED_SINGLE_CLASS_LABELS")
    else:
        pr_auc = float(average_precision_score(y_true, y_prob))

    if (tp + fp) == 0:
        precision: float | None = None
        notices.append("PRECISION_UNDEFINED_ZERO_POSITIVE_PREDICTIONS")
    else:
        precision = float(tp / (tp + fp))

    if (tp + fn) == 0:
        recall: float | None = None
        notices.append("RECALL_UNDEFINED_ZERO_POSITIVE_LABELS")
    else:
        recall = float(tp / (tp + fn))

    if not is_calibrated_probability:
        notices.append("UNCALIBRATED_SCORES_WARNING")
    if is_synthetic_non_production:
        notices.append("SYNTHETIC_NON_PRODUCTION_FIXTURE_ONLY")

    payload = {
        "metrics_version": METRICS_MODULE_VERSION,
        "model_id": model_id,
        "model_version": model_version,
        "evaluated_partition": evaluated_partition,
        "is_synthetic_non_production": is_synthetic_non_production,
        "is_calibrated_probability": is_calibrated_probability,
        "total_record_count": n_total,
        "valid_label_count": n_valid,
        "missing_excluded_count": n_missing,
        "positive_count": n_pos,
        "negative_count": n_neg,
        "positive_prevalence": prevalence,
        "decision_threshold": float(decision_threshold),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "brier_score": brier,
        "brier_skill_score": bss,
        "pr_auc": pr_auc,
        "precision": precision,
        "recall": recall,
        "limitation_notices": sorted(set(notices)),
    }
    sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return PerformanceMetricsReport(**payload, report_sha256=sha)
