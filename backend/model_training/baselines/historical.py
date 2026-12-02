"""CASTGUARD Phase 5.2 — Historical Training-Only BUST Prevalence Baseline."""

from __future__ import annotations

import hashlib
import json

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.splitting import Phase5SampleRecord, SplitManifest
from backend.pipelines.contracts import ContractValidationError

HISTORICAL_BASELINE_VERSION = "5.2_historical_baseline_v1"


class HistoricalBaselineArtifact(BaseModel):
    """Immutable constant-probability baseline fitted strictly on training partition."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: str = "historical_baseline"
    model_version: str = HISTORICAL_BASELINE_VERSION
    train_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    target_version: str
    label_version: str
    is_synthetic_non_production: bool
    valid_train_count: int
    positive_count: int
    negative_count: int
    missing_excluded_count: int
    p_historical: float = Field(..., ge=0.0, le=1.0)
    regime_note: str
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class HistoricalBaselineEstimator:
    """Fits and scores constant training-prevalence P_historical baseline."""

    @staticmethod
    def fit(
        train_records: list[Phase5SampleRecord],
        split_manifest: SplitManifest,
    ) -> HistoricalBaselineArtifact:
        if not train_records:
            raise ContractValidationError("EMPTY_TRAIN_RECORDS: Cannot fit historical baseline.")

        # Enforce single target/label version provenance
        target_vers = {r.target_version for r in train_records}
        label_vers = {r.label_version for r in train_records}
        if len(target_vers) != 1 or len(label_vers) != 1:
            raise ContractValidationError("INCONSISTENT_TRAIN_VERSIONS across target/label records.")

        valid = [r for r in train_records if r.y_bust is not None]
        if not valid:
            raise ContractValidationError("ZERO_VALID_TRAIN_LABELS: Fail-closed — no valid training labels.")

        n_valid = len(valid)
        n_pos = sum(1 for r in valid if r.y_bust == 1)
        n_neg = n_valid - n_pos
        n_missing = len(train_records) - n_valid
        p_hist = float(n_pos / n_valid)

        if n_pos == 0:
            note = "ZERO_POSITIVE_TRAIN_LABELS: p_historical = 0.0"
        elif n_neg == 0:
            note = "ZERO_NEGATIVE_TRAIN_LABELS: p_historical = 1.0"
        else:
            note = "NOMINAL_MIXED_PREVALENCE"

        payload = {
            "model_id": "historical_baseline",
            "model_version": HISTORICAL_BASELINE_VERSION,
            "train_partition_sha256": split_manifest.train.partition_sha256,
            "target_version": next(iter(target_vers)),
            "label_version": next(iter(label_vers)),
            "is_synthetic_non_production": split_manifest.is_synthetic_non_production,
            "valid_train_count": n_valid,
            "positive_count": n_pos,
            "negative_count": n_neg,
            "missing_excluded_count": n_missing,
            "p_historical": p_hist,
            "regime_note": note,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return HistoricalBaselineArtifact(**payload, artifact_sha256=sha)

    @staticmethod
    def predict_proba(artifact: HistoricalBaselineArtifact, records: list[Phase5SampleRecord]) -> np.ndarray:
        """Predict constant p_historical deterministically for evaluated records."""
        return np.full(len(records), float(artifact.p_historical), dtype=np.float64)
