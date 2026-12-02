"""CASTGUARD Phase 5.3 — Immutable Training-Only Spread-Only Baseline."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from backend.model_training.splitting import Phase5SampleRecord, SplitManifest
from backend.pipelines.contracts import ContractValidationError, compute_config_digest

SPREAD_BASELINE_VERSION = "5.3_spread_only_baseline_v1"
APPROVED_SPREAD_FEATURES: tuple[str, ...] = (
    "fcst_ens_std_mm",
    "fcst_ens_iqr_mm",
    "fcst_ens_range_mm",
    "fcst_pairwise_mad_mm",
)


class SpreadBaselineConfig(BaseModel):
    """Configuration for reproducible spread-only logistic baseline."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_version: str = SPREAD_BASELINE_VERSION
    feature_names: tuple[str, ...] = APPROVED_SPREAD_FEATURES
    c_regularization: float = Field(default=1.0, gt=0.0)
    class_weight: Literal["balanced"] | None = None
    random_seed: int = 42
    max_iter: int = Field(default=500, ge=50)
    status: Literal["PROPOSED", "FROZEN"] = "FROZEN"


class FrozenSpreadBaselineArtifact(BaseModel):
    """Immutable fitted spread-only preprocessing + logistic model artifact."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: str = "spread_only_baseline"
    model_version: str
    feature_names: tuple[str, ...]
    train_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    target_version: str
    label_version: str
    is_synthetic_non_production: bool
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    imputer_medians: list[float]
    scaler_means: list[float]
    scaler_scales: list[float]
    logistic_coef: list[float]
    logistic_intercept: float
    calibration_disclaimer: str = (
        "Spread-only baseline outputs logistic scores; spread alone is NOT calibrated forecast reliability."
    )
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def _extract_spread_matrix(
    records: list[Phase5SampleRecord],
    feature_names: tuple[str, ...],
) -> np.ndarray:
    unsupported = sorted(set(feature_names) - set(APPROVED_SPREAD_FEATURES))
    if unsupported:
        raise ContractValidationError(
            f"UNSUPPORTED_SPREAD_FEATURES: non-spread columns forbidden in 5.3 baseline: {unsupported}"
        )
    rows: list[list[float]] = []
    for r in records:
        row_vals: list[float] = []
        for fn in feature_names:
            val = r.features_ordered.get(fn)
            row_vals.append(np.nan if val is None else float(val))
        rows.append(row_vals)
    return np.asarray(rows, dtype=np.float64)


class SpreadOnlyBaselineEstimator:
    """Fits SimpleImputer + StandardScaler + LogisticRegression strictly on training spread columns."""

    def __init__(self, config: SpreadBaselineConfig | None = None) -> None:
        self.config = config or SpreadBaselineConfig()
        self._frozen_artifact: FrozenSpreadBaselineArtifact | None = None

    def fit_and_freeze(
        self,
        train_records: list[Phase5SampleRecord],
        split_manifest: SplitManifest,
    ) -> FrozenSpreadBaselineArtifact:
        if self._frozen_artifact is not None:
            raise ContractValidationError("BASELINE_FROZEN_IMMUTABLE: Spread-only baseline cannot be refitted.")

        valid_recs = [r for r in train_records if r.y_bust is not None]
        if not valid_recs:
            raise ContractValidationError("ZERO_VALID_TRAIN_LABELS: Cannot fit spread-only baseline.")

        y_train = np.array([int(r.y_bust) for r in valid_recs if r.y_bust is not None], dtype=np.int32)
        if np.unique(y_train).size < 2:
            raise ContractValidationError("SINGLE_CLASS_TRAIN_LABELS: Logistic spread baseline requires both classes.")

        X_raw = _extract_spread_matrix(valid_recs, self.config.feature_names)
        if np.all(np.isnan(X_raw)):
            raise ContractValidationError("ALL_MISSING_SPREAD_FEATURES: Cannot fit imputer on all-NaN spread matrix.")

        imputer = SimpleImputer(strategy="median")
        X_imp = imputer.fit_transform(X_raw)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_imp)

        clf = LogisticRegression(
            C=self.config.c_regularization,
            class_weight=self.config.class_weight,
            random_state=self.config.random_seed,
            max_iter=self.config.max_iter,
        )
        clf.fit(X_scaled, y_train)

        scales = [float(s) if s > 0 else 1.0 for s in scaler.scale_.tolist()]
        payload = {
            "model_id": "spread_only_baseline",
            "model_version": self.config.model_version,
            "feature_names": list(self.config.feature_names),
            "train_partition_sha256": split_manifest.train.partition_sha256,
            "target_version": valid_recs[0].target_version,
            "label_version": valid_recs[0].label_version,
            "is_synthetic_non_production": split_manifest.is_synthetic_non_production,
            "config_digest": compute_config_digest(self.config.model_dump(mode="json")),
            "imputer_medians": [float(v) for v in imputer.statistics_.tolist()],
            "scaler_means": [float(v) for v in scaler.mean_.tolist()],
            "scaler_scales": scales,
            "logistic_coef": [float(v) for v in clf.coef_[0].tolist()],
            "logistic_intercept": float(clf.intercept_[0]),
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        artifact = FrozenSpreadBaselineArtifact(**payload, artifact_sha256=sha)
        self._frozen_artifact = artifact
        return artifact

    @staticmethod
    def predict_proba(
        artifact: FrozenSpreadBaselineArtifact,
        records: list[Phase5SampleRecord],
    ) -> np.ndarray:
        """Transform spread inputs using frozen training medians/scalers without touching test stats."""
        X_raw = _extract_spread_matrix(records, artifact.feature_names)
        medians = np.asarray(artifact.imputer_medians, dtype=np.float64)
        means = np.asarray(artifact.scaler_means, dtype=np.float64)
        scales = np.asarray(artifact.scaler_scales, dtype=np.float64)

        X_imp = np.where(np.isnan(X_raw), medians, X_raw)
        X_scaled = (X_imp - means) / scales
        logits = X_scaled @ np.asarray(artifact.logistic_coef, dtype=np.float64) + artifact.logistic_intercept
        return np.clip(1.0 / (1.0 + np.exp(-np.clip(logits, -50.0, 50.0))), 0.0, 1.0)
