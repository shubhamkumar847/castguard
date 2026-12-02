"""CASTGUARD Phase 5.5 — Identical Held-Out Test Model Comparison."""

from __future__ import annotations

import hashlib
import json

from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.baselines.historical import HistoricalBaselineArtifact, HistoricalBaselineEstimator
from backend.model_training.baselines.spread_only import FrozenSpreadBaselineArtifact, SpreadOnlyBaselineEstimator
from backend.model_training.lightgbm_trainer import LightGBMTrainer, TrainedLightGBMArtifact
from backend.model_training.metrics import PerformanceMetricsReport, evaluate_binary_metrics
from backend.model_training.splitting import Phase5SampleRecord, SplitManifest, _hash_records
from backend.pipelines.contracts import ContractValidationError

COMPARISON_MODULE_VERSION = "5.5_model_comparison_v1"


class ModelComparisonReport(BaseModel):
    """Side-by-side comparison across Historical, Spread-Only, and LightGBM on identical test cases."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    comparison_version: str = COMPARISON_MODULE_VERSION
    split_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    test_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    is_synthetic_non_production: bool
    evaluated_valid_keys_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    evaluated_valid_count: int
    missing_excluded_count: int
    historical_metrics: PerformanceMetricsReport
    spread_only_metrics: PerformanceMetricsReport
    lightgbm_metrics: PerformanceMetricsReport
    lgbm_brier_delta_vs_historical: float
    lgbm_brier_delta_vs_spread_only: float
    lgbm_pr_auc_delta_vs_historical: float | None = None
    lgbm_pr_auc_delta_vs_spread_only: float | None = None
    scientific_disclaimer: str
    report_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def compare_models_on_identical_test_set(
    *,
    test_records: list[Phase5SampleRecord],
    split_manifest: SplitManifest,
    historical_artifact: HistoricalBaselineArtifact,
    spread_artifact: FrozenSpreadBaselineArtifact,
    lgbm_artifact: TrainedLightGBMArtifact,
    decision_threshold: float = 0.5,
) -> ModelComparisonReport:
    """Evaluate all 3 models on identical valid test records without test-set fitting or exclusion."""
    actual_test_sha = _hash_records(test_records)
    if actual_test_sha != split_manifest.test.partition_sha256:
        raise ContractValidationError("TEST_PARTITION_MISMATCH: test_records do not match SplitManifest.test.")

    train_shas = {
        historical_artifact.train_partition_sha256,
        spread_artifact.train_partition_sha256,
        lgbm_artifact.train_partition_sha256,
    }
    if len(train_shas) != 1 or next(iter(train_shas)) != split_manifest.train.partition_sha256:
        raise ContractValidationError("PROVENANCE_MISMATCH: models were not trained on identical training split.")

    target_vers = {
        historical_artifact.target_version,
        spread_artifact.target_version,
        lgbm_artifact.target_version,
    }
    label_vers = {
        historical_artifact.label_version,
        spread_artifact.label_version,
        lgbm_artifact.label_version,
    }
    if len(target_vers) != 1 or len(label_vers) != 1:
        raise ContractValidationError("TARGET_OR_LABEL_VERSION_MISMATCH across compared models.")

    valid_records = [r for r in test_records if r.y_bust is not None]
    if not valid_records:
        raise ContractValidationError("ZERO_VALID_TEST_LABELS: Cannot run model comparison.")

    valid_keys = [(r.event_id, r.cell_index) for r in valid_records]
    keys_sha = hashlib.sha256(json.dumps(valid_keys, sort_keys=True).encode("utf-8")).hexdigest()

    p_hist_ref = historical_artifact.p_historical
    is_synth = split_manifest.is_synthetic_non_production

    hist_probs = HistoricalBaselineEstimator.predict_proba(historical_artifact, test_records)
    spread_probs = SpreadOnlyBaselineEstimator.predict_proba(spread_artifact, test_records)
    lgbm_probs = LightGBMTrainer.predict_proba(lgbm_artifact, test_records)

    hist_m = evaluate_binary_metrics(
        model_id=historical_artifact.model_id,
        model_version=historical_artifact.model_version,
        records=test_records,
        predicted_probs=hist_probs,
        evaluated_partition="test",
        is_synthetic_non_production=is_synth,
        p_historical_ref=p_hist_ref,
        decision_threshold=decision_threshold,
        is_calibrated_probability=False,
    )
    spread_m = evaluate_binary_metrics(
        model_id=spread_artifact.model_id,
        model_version=spread_artifact.model_version,
        records=test_records,
        predicted_probs=spread_probs,
        evaluated_partition="test",
        is_synthetic_non_production=is_synth,
        p_historical_ref=p_hist_ref,
        decision_threshold=decision_threshold,
        is_calibrated_probability=False,
    )
    lgbm_m = evaluate_binary_metrics(
        model_id=lgbm_artifact.model_id,
        model_version=lgbm_artifact.model_version,
        records=test_records,
        predicted_probs=lgbm_probs,
        evaluated_partition="test",
        is_synthetic_non_production=is_synth,
        p_historical_ref=p_hist_ref,
        decision_threshold=decision_threshold,
        is_calibrated_probability=False,
    )

    pr_delta_hist = (
        None if (lgbm_m.pr_auc is None or hist_m.pr_auc is None) else float(lgbm_m.pr_auc - hist_m.pr_auc)
    )
    pr_delta_spread = (
        None
        if (lgbm_m.pr_auc is None or spread_m.pr_auc is None)
        else float(lgbm_m.pr_auc - spread_m.pr_auc)
    )

    disclaimer = (
        "SYNTHETIC_NON_PRODUCTION_COMPARISON: Software comparison only; zero meteorological skill claimed."
        if is_synth
        else "Uncalibrated raw model scores on held-out test set; probability calibration requires Phase 5.6."
    )

    payload = {
        "comparison_version": COMPARISON_MODULE_VERSION,
        "split_manifest_sha256": split_manifest.manifest_sha256,
        "test_partition_sha256": split_manifest.test.partition_sha256,
        "is_synthetic_non_production": is_synth,
        "evaluated_valid_keys_sha256": keys_sha,
        "evaluated_valid_count": len(valid_records),
        "missing_excluded_count": len(test_records) - len(valid_records),
        "historical_metrics": hist_m.model_dump(mode="json"),
        "spread_only_metrics": spread_m.model_dump(mode="json"),
        "lightgbm_metrics": lgbm_m.model_dump(mode="json"),
        "lgbm_brier_delta_vs_historical": float(lgbm_m.brier_score - hist_m.brier_score),
        "lgbm_brier_delta_vs_spread_only": float(lgbm_m.brier_score - spread_m.brier_score),
        "lgbm_pr_auc_delta_vs_historical": pr_delta_hist,
        "lgbm_pr_auc_delta_vs_spread_only": pr_delta_spread,
        "scientific_disclaimer": disclaimer,
    }
    sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return ModelComparisonReport(**payload, report_sha256=sha)
