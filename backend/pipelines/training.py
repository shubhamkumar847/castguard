"""CASTGUARD Phase 3.8 — Genuine LightGBM Training, Purged Chronological Split & Evaluation."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import lightgbm as lgb
import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from backend.pipelines.causality import CausalFeatureRequest, compute_causal_ensemble_features
from backend.pipelines.contracts import (
    APPROVED_C1_PRODUCT,
    BlockedDecisionError,
    ContractValidationError,
    compute_config_digest,
)
from backend.pipelines.labeling import RestrictedLabelRecord, assert_features_free_of_label_leakage

FEATURE_SCHEMA_VERSION = "causal_v1"
FEATURE_COLUMNS: tuple[str, ...] = (
    "lead_day",
    "fcst_c00_mm",
    "fcst_ens_mean_mm",
    "fcst_ens_std_mm",
    "fcst_ens_min_mm",
    "fcst_ens_max_mm",
    "fcst_ens_iqr_mm",
)


class LabeledTrainingSample(BaseModel):
    """Joined offline training row binding causal features cleanly to verification label."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    lat: float = Field(..., ge=6.5, le=38.5)
    lon: float = Field(..., ge=66.5, le=100.0)
    feature_request: CausalFeatureRequest
    label: RestrictedLabelRecord


class ModelTrainingConfig(BaseModel):
    """Explicit LightGBM training configuration, governance flags & hyperparameters."""

    model_config = ConfigDict(extra="forbid")

    model_version: str = Field(default="lgbm_bust_v1", min_length=3, max_length=64)
    c4_approved_by_owner: bool = False
    c5_approved_by_owner: bool = False
    is_synthetic_non_production: bool = False
    min_independent_events: int = Field(default=60, ge=5)
    purge_gap_days: int = Field(default=9, ge=9, description="Mandatory >=9d purge gap per C2.")
    random_seed: int = 42
    n_estimators: int = Field(default=60, ge=5, le=2000)
    learning_rate: float = Field(default=0.05, gt=0.0, le=1.0)
    num_leaves: int = Field(default=15, ge=2, le=255)
    min_child_samples: int = Field(default=10, ge=1)
    subsample: float = Field(default=0.9, gt=0.1, le=1.0)
    colsample_bytree: float = Field(default=0.9, gt=0.1, le=1.0)

    def assert_permitted(self, unique_event_count: int) -> None:
        if not self.is_synthetic_non_production:
            if not (self.c4_approved_by_owner and self.c5_approved_by_owner):
                raise BlockedDecisionError(
                    "C4_C5_OPEN: Real ML model training is blocked until both C4 and C5 are approved by Project Owner."
                )
            if unique_event_count < self.min_independent_events:
                raise BlockedDecisionError(
                    f"INSUFFICIENT_INDEPENDENT_EVENTS: got {unique_event_count} unique init events, "
                    f"need >= {self.min_independent_events} (e.g., Phase 0 correlated 12-event spell is forbidden)."
                )


class FeatureDistributionSummary(BaseModel):
    """Per-feature training summary statistics for downstream Stage 3.9 OOD checks."""

    model_config = ConfigDict(extra="forbid")

    feature_name: str
    mean: float
    std: float
    min_val: float
    max_val: float
    q05: float
    q95: float
    nan_count: int = 0


class ModelMetricsSummary(BaseModel):
    """Structured classification, probability & event-level metrics."""

    model_config = ConfigDict(extra="forbid")

    model_name: str
    split_name: str
    n_rows: int
    n_events: int
    positive_rate: float
    precision: float
    recall: float
    f1: float
    pr_auc: float
    roc_auc: float | None
    brier_score: float
    confusion_matrix_tn_fp_fn_tp: tuple[int, int, int, int]
    mean_event_brier: float
    event_level_hit_rate: float


class TrainedModelArtifact(BaseModel):
    """Versioned, checksum-protected LightGBM model artifact bundle."""

    model_config = ConfigDict(extra="forbid")

    model_version: str
    feature_schema_version: Literal["causal_v1"] = FEATURE_SCHEMA_VERSION
    feature_columns: tuple[str, ...] = FEATURE_COLUMNS
    approved_product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    is_synthetic_non_production: bool
    scientific_skill_claimed: bool
    dataset_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    hyperparameters: dict[str, Any]
    scale_pos_weight_used: float
    train_event_ids: list[str]
    cal_event_ids: list[str]
    val_event_ids: list[str]
    test_event_ids: list[str]
    feature_stats: dict[str, FeatureDistributionSummary]
    booster_model_str: str = Field(..., min_length=32)
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class TrainingRunReport(BaseModel):
    """Complete Stage 3.8 evaluation report including baselines & limitation disclosures."""

    model_config = ConfigDict(extra="forbid")

    model_version: str
    is_synthetic_non_production: bool
    scientific_skill_claimed: bool
    limitation_notice: str
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    val_metrics_lgbm: ModelMetricsSummary
    test_metrics_lgbm: ModelMetricsSummary
    test_metrics_prior_baseline: ModelMetricsSummary
    test_metrics_spread_baseline: ModelMetricsSummary


def _extract_feature_row(req: CausalFeatureRequest) -> list[float]:
    vec = compute_causal_ensemble_features(req)
    d = vec.model_dump()
    assert_features_free_of_label_leakage(list(d.keys()))
    return [float(d[col]) for col in FEATURE_COLUMNS]


def split_chronological_by_event(
    samples: list[LabeledTrainingSample],
    *,
    purge_gap_days: int = 9,
) -> tuple[
    list[LabeledTrainingSample],
    list[LabeledTrainingSample],
    list[LabeledTrainingSample],
    list[LabeledTrainingSample],
]:
    """Deterministically partition init dates chronologically (train / cal / val / test) with >=9d purge gaps."""
    if purge_gap_days < 9:
        raise ContractValidationError("purge_gap_days must be >= 9 to prevent Lead 1-9 overlap leakage.")

    init_dates = sorted({s.feature_request.issue_time_utc.date() for s in samples})
    n_dates = len(init_dates)
    if n_dates < 8:
        raise ContractValidationError(f"Chronological 4-way purged split requires >= 8 unique init dates, got {n_dates}.")

    # Allocate contiguous chronological blocks separated by purge windows
    t_end_idx = max(1, int(n_dates * 0.45))
    gap_after_train_start = init_dates[t_end_idx - 1]
    cal_candidates = [d for d in init_dates[t_end_idx:] if (d - gap_after_train_start).days >= purge_gap_days]
    if len(cal_candidates) < 3:
        raise ContractValidationError("Insufficient chronological span to maintain purge gap before calibration fold.")

    cal_end_idx = max(1, int(len(cal_candidates) * 0.34))
    cal_dates = set(cal_candidates[:cal_end_idx])
    cal_last = max(cal_dates)

    val_candidates = [d for d in cal_candidates[cal_end_idx:] if (d - cal_last).days >= purge_gap_days]
    if len(val_candidates) < 2:
        raise ContractValidationError("Insufficient chronological span to maintain purge gap before validation fold.")

    val_end_idx = max(1, len(val_candidates) // 2)
    val_dates = set(val_candidates[:val_end_idx])
    val_last = max(val_dates)

    test_dates = {d for d in val_candidates[val_end_idx:] if (d - val_last).days >= purge_gap_days}
    if not test_dates:
        raise ContractValidationError("Insufficient chronological span to maintain purge gap before test fold.")

    train_dates = set(init_dates[:t_end_idx])
    # Sanity invariant: strictly disjoint date sets
    assert train_dates.isdisjoint(cal_dates) and train_dates.isdisjoint(val_dates) and train_dates.isdisjoint(test_dates)
    assert cal_dates.isdisjoint(val_dates) and cal_dates.isdisjoint(test_dates) and val_dates.isdisjoint(test_dates)

    train = [s for s in samples if s.feature_request.issue_time_utc.date() in train_dates]
    cal = [s for s in samples if s.feature_request.issue_time_utc.date() in cal_dates]
    val = [s for s in samples if s.feature_request.issue_time_utc.date() in val_dates]
    test = [s for s in samples if s.feature_request.issue_time_utc.date() in test_dates]
    return train, cal, val, test


def evaluate_predictions(
    model_name: str,
    split_name: str,
    samples: list[LabeledTrainingSample],
    y_true: np.ndarray,
    probs: np.ndarray,
    threshold: float = 0.5,
) -> ModelMetricsSummary:
    """Compute sample-level and event-level evaluation metrics safely."""
    y_pred = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel().tolist()
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    brier = float(brier_score_loss(y_true, np.clip(probs, 0.0, 1.0)))

    unique_classes = np.unique(y_true)
    if unique_classes.size >= 2:
        pr_auc = float(average_precision_score(y_true, probs))
        roc_auc: float | None = float(roc_auc_score(y_true, probs))
    else:
        pr_auc = float(np.mean(y_true))
        roc_auc = None

    # Event-level aggregation
    by_event: dict[str, list[tuple[int, float, int]]] = {}
    for s, yt, pr, yp in zip(samples, y_true.tolist(), probs.tolist(), y_pred.tolist(), strict=True):
        by_event.setdefault(s.event_id, []).append((yt, pr, yp))

    event_briers: list[float] = []
    event_hits: list[float] = []
    for rows in by_event.values():
        ey = np.array([r[0] for r in rows], dtype=float)
        ep = np.clip(np.array([r[1] for r in rows], dtype=float), 0.0, 1.0)
        epred = np.array([r[2] for r in rows], dtype=int)
        event_briers.append(float(np.mean((ep - ey) ** 2)))
        ev_true_pos = int(np.any(ey == 1))
        ev_pred_pos = int(np.any(epred == 1))
        event_hits.append(1.0 if ev_true_pos == ev_pred_pos else 0.0)

    return ModelMetricsSummary(
        model_name=model_name,
        split_name=split_name,
        n_rows=len(samples),
        n_events=len(by_event),
        positive_rate=float(np.mean(y_true)),
        precision=prec,
        recall=rec,
        f1=f1,
        pr_auc=pr_auc,
        roc_auc=roc_auc,
        brier_score=brier,
        confusion_matrix_tn_fp_fn_tp=(int(tn), int(fp), int(fn), int(tp)),
        mean_event_brier=float(np.mean(event_briers)),
        event_level_hit_rate=float(np.mean(event_hits)),
    )


def predict_from_booster_str(booster_model_str: str, feature_matrix: np.ndarray) -> np.ndarray:
    """Load LightGBM Booster from serialized model string and return raw probabilities."""
    booster = lgb.Booster(model_str=booster_model_str)
    preds = booster.predict(feature_matrix)
    return np.clip(np.asarray(preds, dtype=np.float64), 0.0, 1.0)


def save_model_artifact(artifact: TrainedModelArtifact, path: Path) -> str:
    """Persist verified LightGBM model artifact JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = artifact.model_dump_json(indent=2)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_and_verify_model_artifact(path: Path) -> TrainedModelArtifact:
    """Load and cryptographically verify booster checksum integrity."""
    artifact = TrainedModelArtifact.model_validate_json(path.read_text(encoding="utf-8"))
    actual_sha = hashlib.sha256(artifact.booster_model_str.encode("utf-8")).hexdigest()
    if actual_sha != artifact.artifact_sha256:
        raise ContractValidationError(
            f"MODEL_ARTIFACT_CORRUPT: expected booster sha256 {artifact.artifact_sha256}, got {actual_sha}."
        )
    return artifact


class ModelTrainingPipeline:
    """Genuine LightGBM training, purged splitting & baseline evaluation pipeline."""

    def train_and_evaluate(
        self,
        samples: list[LabeledTrainingSample],
        config: ModelTrainingConfig,
    ) -> tuple[TrainedModelArtifact, TrainingRunReport, list[LabeledTrainingSample]]:
        """Train LightGBM on causal features, compare baselines & return held-out cal fold for Stage 3.9."""
        assert_features_free_of_label_leakage(FEATURE_COLUMNS)
        unique_events = {s.event_id for s in samples}
        config.assert_permitted(len(unique_events))

        train_s, cal_s, val_s, test_s = split_chronological_by_event(
            samples,
            purge_gap_days=config.purge_gap_days,
        )

        def _xy(subset: list[LabeledTrainingSample]) -> tuple[np.ndarray, np.ndarray]:
            X = np.array([_extract_feature_row(s.feature_request) for s in subset], dtype=np.float64)
            y = np.array([int(s.label.y_bust) for s in subset], dtype=np.int32)
            if not np.all(np.isfinite(X)):
                raise ContractValidationError("Non-finite NaN/Inf feature value detected in training matrix.")
            return X, y

        X_train, y_train = _xy(train_s)
        X_val, y_val = _xy(val_s)
        X_test, y_test = _xy(test_s)

        if np.unique(y_train).size < 2:
            raise ContractValidationError("Training split requires both positive and negative bust labels.")

        n_pos = int(np.sum(y_train == 1))
        n_neg = int(np.sum(y_train == 0))
        scale_pos = float(n_neg / max(n_pos, 1))

        feat_stats: dict[str, FeatureDistributionSummary] = {}
        for idx, col in enumerate(FEATURE_COLUMNS):
            col_arr = X_train[:, idx]
            feat_stats[col] = FeatureDistributionSummary(
                feature_name=col,
                mean=float(np.mean(col_arr)),
                std=float(np.std(col_arr, ddof=1)) if col_arr.size > 1 else 0.0,
                min_val=float(np.min(col_arr)),
                max_val=float(np.max(col_arr)),
                q05=float(np.percentile(col_arr, 5)),
                q95=float(np.percentile(col_arr, 95)),
                nan_count=0,
            )

        hyperparams = {
            "objective": "binary",
            "n_estimators": config.n_estimators,
            "learning_rate": config.learning_rate,
            "num_leaves": config.num_leaves,
            "min_child_samples": config.min_child_samples,
            "subsample": config.subsample,
            "colsample_bytree": config.colsample_bytree,
            "scale_pos_weight": scale_pos,
            "random_state": config.random_seed,
            "verbosity": -1,
        }
        clf = lgb.LGBMClassifier(**hyperparams)
        clf.fit(X_train, y_train, eval_X=X_val, eval_y=y_val)

        booster_str = clf.booster_.model_to_string()
        booster_sha = hashlib.sha256(booster_str.encode("utf-8")).hexdigest()
        dataset_sha = hashlib.sha256(
            json.dumps([(s.event_id, s.cell_index, s.label.y_bust) for s in samples], sort_keys=True).encode("utf-8")
        ).hexdigest()
        cfg_digest = compute_config_digest(config.model_dump(mode="json"))

        # Evaluate LightGBM on val & test
        val_probs = clf.predict_proba(X_val)[:, 1]
        test_probs = clf.predict_proba(X_test)[:, 1]
        val_metrics = evaluate_predictions("lightgbm", "val", val_s, y_val, val_probs)
        test_metrics = evaluate_predictions("lightgbm", "test", test_s, y_test, test_probs)

        # Baseline 1: Climatology prior baseline
        prior_clf = DummyClassifier(strategy="prior")
        prior_clf.fit(X_train, y_train)
        prior_probs = prior_clf.predict_proba(X_test)[:, 1]
        prior_metrics = evaluate_predictions("climatology_prior", "test", test_s, y_test, prior_probs)

        # Baseline 2: Simple logistic regression on ensemble spread & IQR
        spread_idx = [FEATURE_COLUMNS.index("fcst_ens_std_mm"), FEATURE_COLUMNS.index("fcst_ens_iqr_mm")]
        spread_clf = LogisticRegression(random_state=config.random_seed)
        spread_clf.fit(X_train[:, spread_idx], y_train)
        spread_probs = spread_clf.predict_proba(X_test[:, spread_idx])[:, 1]
        spread_metrics = evaluate_predictions("ensemble_spread_logistic", "test", test_s, y_test, spread_probs)

        skill_claimed = not config.is_synthetic_non_production and len(unique_events) >= config.min_independent_events
        limitation = (
            "SYNTHETIC_NON_PRODUCTION_RUN: No real-world scientific skill is claimed."
            if config.is_synthetic_non_production
            else "Trained on approved independent dataset."
        )

        artifact = TrainedModelArtifact(
            model_version=config.model_version,
            is_synthetic_non_production=config.is_synthetic_non_production,
            scientific_skill_claimed=skill_claimed,
            dataset_sha256=dataset_sha,
            config_digest=cfg_digest,
            hyperparameters=hyperparams,
            scale_pos_weight_used=scale_pos,
            train_event_ids=sorted({s.event_id for s in train_s}),
            cal_event_ids=sorted({s.event_id for s in cal_s}),
            val_event_ids=sorted({s.event_id for s in val_s}),
            test_event_ids=sorted({s.event_id for s in test_s}),
            feature_stats=feat_stats,
            booster_model_str=booster_str,
            artifact_sha256=booster_sha,
        )
        report = TrainingRunReport(
            model_version=config.model_version,
            is_synthetic_non_production=config.is_synthetic_non_production,
            scientific_skill_claimed=skill_claimed,
            limitation_notice=limitation,
            artifact_sha256=booster_sha,
            val_metrics_lgbm=val_metrics,
            test_metrics_lgbm=test_metrics,
            test_metrics_prior_baseline=prior_metrics,
            test_metrics_spread_baseline=spread_metrics,
        )
        return artifact, report, cal_s
