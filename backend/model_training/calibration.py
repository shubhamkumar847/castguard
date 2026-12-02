"""CASTGUARD Phase 5.6 — Validation-Only Probability Calibration."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from backend.model_training.lightgbm_trainer import LightGBMTrainer, TrainedLightGBMArtifact
from backend.model_training.splitting import Phase5SampleRecord, SplitManifest, _hash_records
from backend.pipelines.contracts import ContractValidationError

CALIBRATION_MODULE_VERSION = "5.6_probability_calibration_v1"
CalibrationMethod = Literal["platt", "isotonic"]


class FittedCalibratorArtifact(BaseModel):
    """Immutable JSON-serializable post-hoc calibrator fitted strictly on validation data."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    calibrator_id: str
    calibration_version: str = CALIBRATION_MODULE_VERSION
    method: CalibrationMethod
    base_model_id: str
    base_model_version: str
    base_model_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    split_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    val_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    target_version: str
    label_version: str
    feature_schema_version: str
    is_synthetic_non_production: bool
    valid_val_count: int
    missing_val_excluded: int
    min_val_samples_required: int
    platt_coef: float | None = None
    platt_intercept: float | None = None
    isotonic_x_thresholds: list[float] | None = None
    isotonic_y_thresholds: list[float] | None = None
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class CalibratorFitter:
    """Fits Platt scaling or Isotonic regression strictly on validation split probabilities."""

    @staticmethod
    def fit_on_validation(
        *,
        method: CalibrationMethod,
        val_records: list[Phase5SampleRecord],
        split_manifest: SplitManifest,
        base_model_artifact: TrainedLightGBMArtifact,
        min_val_samples: int = 20,
    ) -> FittedCalibratorArtifact:
        # Enforce strict validation partition identity (cannot calibrate on train or held-out test)
        if _hash_records(val_records) != split_manifest.val.partition_sha256:
            raise ContractValidationError(
                "VAL_PARTITION_MISMATCH: calibration requires exact SplitManifest.val records."
            )
        if base_model_artifact.split_manifest_sha256 != split_manifest.manifest_sha256:
            raise ContractValidationError("SPLIT_MANIFEST_MISMATCH between base model and split_manifest.")

        valid_pairs = [(i, r) for i, r in enumerate(val_records) if r.y_bust is not None]
        if len(valid_pairs) < min_val_samples:
            raise ContractValidationError(
                f"INSUFFICIENT_VAL_SAMPLES_FOR_CALIBRATION: got {len(valid_pairs)}, need >= {min_val_samples}."
            )

        y_val = np.array([int(r.y_bust) for _, r in valid_pairs if r.y_bust is not None], dtype=np.int32)
        if np.unique(y_val).size < 2:
            raise ContractValidationError(
                "SINGLE_CLASS_VAL_LABELS_FOR_CALIBRATION: cannot calibrate when validation has one class."
            )

        raw_probs_all = LightGBMTrainer.predict_proba(base_model_artifact, val_records)
        raw_probs_valid = raw_probs_all[[i for i, _ in valid_pairs]]

        platt_coef: float | None = None
        platt_intercept: float | None = None
        iso_x: list[float] | None = None
        iso_y: list[float] | None = None

        if method == "platt":
            clipped = np.clip(raw_probs_valid, 1e-6, 1.0 - 1e-6)
            logits = np.log(clipped / (1.0 - clipped)).reshape(-1, 1)
            lr = LogisticRegression(C=1.0, random_state=42, max_iter=500)
            lr.fit(logits, y_val)
            platt_coef = float(lr.coef_[0, 0])
            platt_intercept = float(lr.intercept_[0])
        else:
            iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
            iso.fit(raw_probs_valid, y_val)
            iso_x = [float(v) for v in iso.X_thresholds_.tolist()]
            iso_y = [float(v) for v in iso.y_thresholds_.tolist()]

        payload = {
            "calibrator_id": f"{method}_calibrator",
            "calibration_version": CALIBRATION_MODULE_VERSION,
            "method": method,
            "base_model_id": base_model_artifact.model_id,
            "base_model_version": base_model_artifact.model_version,
            "base_model_sha256": base_model_artifact.artifact_sha256,
            "split_manifest_sha256": split_manifest.manifest_sha256,
            "val_partition_sha256": split_manifest.val.partition_sha256,
            "target_version": base_model_artifact.target_version,
            "label_version": base_model_artifact.label_version,
            "feature_schema_version": base_model_artifact.feature_schema_version,
            "is_synthetic_non_production": split_manifest.is_synthetic_non_production,
            "valid_val_count": len(valid_pairs),
            "missing_val_excluded": len(val_records) - len(valid_pairs),
            "min_val_samples_required": min_val_samples,
            "platt_coef": platt_coef,
            "platt_intercept": platt_intercept,
            "isotonic_x_thresholds": iso_x,
            "isotonic_y_thresholds": iso_y,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return FittedCalibratorArtifact(**payload, artifact_sha256=sha)

    @staticmethod
    def transform(calibrator: FittedCalibratorArtifact, raw_probs: np.ndarray | list[float]) -> np.ndarray:
        """Apply persisted calibration mapping deterministically to uncalibrated probabilities."""
        p = np.asarray(raw_probs, dtype=np.float64)
        if p.ndim != 1 or not np.all(np.isfinite(p)) or np.any((p < 0.0) | (p > 1.0)):
            raise ContractValidationError("INVALID_RAW_PROBS: probabilities must be 1D finite in [0, 1].")

        if calibrator.method == "platt":
            if calibrator.platt_coef is None or calibrator.platt_intercept is None:
                raise ContractValidationError("CORRUPT_PLATT_CALIBRATOR: missing logistic parameters.")
            clipped = np.clip(p, 1e-6, 1.0 - 1e-6)
            logits = np.log(clipped / (1.0 - clipped))
            z = np.clip(calibrator.platt_coef * logits + calibrator.platt_intercept, -50.0, 50.0)
            return np.clip(1.0 / (1.0 + np.exp(-z)), 0.0, 1.0)

        if not calibrator.isotonic_x_thresholds or not calibrator.isotonic_y_thresholds:
            raise ContractValidationError("CORRUPT_ISOTONIC_CALIBRATOR: missing threshold arrays.")
        return np.clip(
            np.interp(p, calibrator.isotonic_x_thresholds, calibrator.isotonic_y_thresholds),
            0.0,
            1.0,
        )
