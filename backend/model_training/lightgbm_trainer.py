"""CASTGUARD Phase 5.4 — Governance-Gated LightGBM Classifier Training."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
import yaml
from pydantic import BaseModel, ConfigDict, Field
from sklearn.impute import SimpleImputer

from backend.model_training.splitting import ChronologicalSplitResult, Phase5SampleRecord
from backend.phase4_features.feature_schema import AUTHORITATIVE_FEATURE_SCHEMA, FEATURE_SCHEMA_VERSION
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError, compute_config_digest

LIGHTGBM_TRAINER_VERSION = "5.4_lightgbm_trainer_v1"
DEFAULT_LGBM_CONFIG_PATH = Path(__file__).resolve().parent / "configs" / "lightgbm_config.yaml"

# Strictly exclude 'quality_metadata' columns from LightGBM predictive inputs
APPROVED_MODEL_INPUT_FEATURES: tuple[str, ...] = tuple(
    f.name for f in AUTHORITATIVE_FEATURE_SCHEMA.features if f.role == "model_input"
)


class LightGBMHyperparameters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    objective: Literal["binary"] = "binary"
    metric: Literal["binary_logloss"] = "binary_logloss"
    boosting_type: Literal["gbdt"] = "gbdt"
    n_estimators: int = Field(default=80, ge=10, le=5000)
    learning_rate: float = Field(default=0.05, gt=0.0, le=0.5)
    num_leaves: int = Field(default=15, ge=2, le=256)
    max_depth: int = Field(default=5, ge=1, le=16)
    min_child_samples: int = Field(default=10, ge=2)
    subsample: float = Field(default=0.8, gt=0.0, le=1.0)
    colsample_bytree: float = Field(default=0.8, gt=0.0, le=1.0)
    reg_lambda: float = Field(default=1.0, ge=0.0)
    random_seed: int = 42
    early_stopping_rounds: int = Field(default=15, ge=3)


class LightGBMProductionGates(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    min_train_valid_samples: int = Field(default=500, ge=50)
    min_val_valid_samples: int = Field(default=150, ge=20)


class LightGBMTrainingConfig(BaseModel):
    """YAML-loaded Phase 5.4 LightGBM configuration with governance status."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    config_version: str = "5.4_lightgbm_config_v1"
    status: Literal["PROPOSED", "APPROVED"] = "PROPOSED"
    approval_id: str = "P5-LGBM-CFG"
    owner_approval_required: bool = True
    feature_schema_version: str = FEATURE_SCHEMA_VERSION
    hyperparameters: LightGBMHyperparameters = Field(default_factory=LightGBMHyperparameters)
    production_gates: LightGBMProductionGates = Field(default_factory=LightGBMProductionGates)


def load_lightgbm_config(path: Path | None = None) -> LightGBMTrainingConfig:
    target = path or DEFAULT_LGBM_CONFIG_PATH
    if not target.exists():
        raise ContractValidationError(f"MISSING_LGBM_CONFIG: {target}")
    raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ContractValidationError("INVALID_LGBM_CONFIG_YAML: root mapping expected.")
    cfg = LightGBMTrainingConfig(**raw)
    if cfg.feature_schema_version != FEATURE_SCHEMA_VERSION:
        raise ContractValidationError(
            f"CONFIG_SCHEMA_MISMATCH: expected {FEATURE_SCHEMA_VERSION}, got {cfg.feature_schema_version}"
        )
    return cfg


class TrainedLightGBMArtifact(BaseModel):
    """Deterministic, JSON-serializable LightGBM booster + preprocessing artifact."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: str = "lightgbm_classifier"
    model_version: str = LIGHTGBM_TRAINER_VERSION
    feature_schema_version: str = FEATURE_SCHEMA_VERSION
    feature_names: tuple[str, ...] = APPROVED_MODEL_INPUT_FEATURES
    target_version: str
    label_version: str
    split_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    train_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    val_partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    is_synthetic_non_production: bool
    config_status: Literal["PROPOSED", "APPROVED"]
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    random_seed: int
    valid_train_count: int
    valid_val_count: int
    missing_train_excluded: int
    missing_val_excluded: int
    best_iteration: int
    imputer_medians: list[float]
    feature_importance_gain: dict[str, float]
    feature_importance_disclaimer: str = (
        "Descriptive gain importance on training data ONLY; not causal attribution or meteorological proof."
    )
    booster_model_str: str
    dependency_versions: dict[str, str]
    artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def extract_model_input_matrix(
    records: list[Phase5SampleRecord],
    feature_names: tuple[str, ...] = APPROVED_MODEL_INPUT_FEATURES,
) -> pd.DataFrame:
    """Extract ordered Phase 4.7 model_input columns strictly excluding quality_metadata."""
    if tuple(feature_names) != APPROVED_MODEL_INPUT_FEATURES:
        raise ContractValidationError("FORBIDDEN_FEATURE_SUBSET_OR_ORDER: must match 4.7 model_input features.")
    rows: list[dict[str, float]] = []
    for r in records:
        row: dict[str, float] = {}
        for fn in feature_names:
            val: Any = r.features_ordered.get(fn)
            if val is None:
                row[fn] = np.nan
            elif isinstance(val, bool):
                row[fn] = 1.0 if val else 0.0
            else:
                row[fn] = float(val)
        rows.append(row)
    return pd.DataFrame(rows, columns=list(feature_names), dtype=np.float64)


class LightGBMTrainer:
    """Governance-gated, reproducible LightGBM training pipeline."""

    def __init__(self, config: LightGBMTrainingConfig | None = None) -> None:
        self.config = config or load_lightgbm_config()

    def check_preconditions(
        self,
        split_result: ChronologicalSplitResult,
        *,
        c4_approved: bool = False,
        c5_approved: bool = False,
        owner_config_approved: bool = False,
    ) -> dict[str, Any]:
        """Enforce production governance and minimum sample gates unless synthetic mode."""
        m = split_result.manifest
        n_train_valid = m.train.valid_label_count
        n_val_valid = m.val.valid_label_count

        if not m.is_synthetic_non_production:
            if not (c4_approved and c5_approved):
                raise BlockedDecisionError("C4_C5_OPEN: Production LightGBM training blocked until C4 & C5 approved.")
            if m.policy_status != "APPROVED":
                raise BlockedDecisionError("SPLIT_POLICY_NOT_APPROVED: Production split requires APPROVED policy.")
            if self.config.status != "APPROVED" and not owner_config_approved:
                raise BlockedDecisionError(
                    "LGBM_CONFIG_PROPOSED_ONLY: configs/lightgbm_config.yaml requires Project Owner approval."
                )
            if n_train_valid < self.config.production_gates.min_train_valid_samples:
                raise BlockedDecisionError(
                    f"INSUFFICIENT_TRAIN_SAMPLES: got {n_train_valid}, need >= {self.config.production_gates.min_train_valid_samples}."
                )
            if n_val_valid < self.config.production_gates.min_val_valid_samples:
                raise BlockedDecisionError(
                    f"INSUFFICIENT_VAL_SAMPLES: got {n_val_valid}, need >= {self.config.production_gates.min_val_valid_samples}."
                )

        return {
            "mode": "SYNTHETIC_SOFTWARE_VALIDATION" if m.is_synthetic_non_production else "PRODUCTION_AUTHORIZED",
            "n_train_valid": n_train_valid,
            "n_val_valid": n_val_valid,
        }

    def train(
        self,
        split_result: ChronologicalSplitResult,
        *,
        c4_approved: bool = False,
        c5_approved: bool = False,
        owner_config_approved: bool = False,
    ) -> TrainedLightGBMArtifact:
        """Fit SimpleImputer + LGBMClassifier strictly on train/val partitions without touching test."""
        self.check_preconditions(
            split_result,
            c4_approved=c4_approved,
            c5_approved=c5_approved,
            owner_config_approved=owner_config_approved,
        )

        train_valid = [r for r in split_result.train_records if r.y_bust is not None]
        val_valid = [r for r in split_result.val_records if r.y_bust is not None]
        if not train_valid or not val_valid:
            raise ContractValidationError("ZERO_VALID_TRAIN_OR_VAL_LABELS: Cannot fit LightGBM.")

        target_vers = {r.target_version for r in train_valid + val_valid}
        label_vers = {r.label_version for r in train_valid + val_valid}
        if len(target_vers) != 1 or len(label_vers) != 1:
            raise ContractValidationError("INCONSISTENT_VERSIONS across train/val target/label records.")

        y_train = np.array([int(r.y_bust) for r in train_valid if r.y_bust is not None], dtype=np.int32)
        y_val = np.array([int(r.y_bust) for r in val_valid if r.y_bust is not None], dtype=np.int32)
        if np.unique(y_train).size < 2 or np.unique(y_val).size < 2:
            raise ContractValidationError("SINGLE_CLASS_LABELS: Both train and val must contain 0 and 1.")

        X_train_raw = extract_model_input_matrix(train_valid, APPROVED_MODEL_INPUT_FEATURES)
        X_val_raw = extract_model_input_matrix(val_valid, APPROVED_MODEL_INPUT_FEATURES)

        # Fit imputer strictly on training fold; keep_empty_features preserves column count for all-NaN nullable cols
        imputer = SimpleImputer(strategy="median", keep_empty_features=True)
        X_train_arr = imputer.fit_transform(X_train_raw)
        X_val_arr = imputer.transform(X_val_raw)
        medians = [0.0 if not np.isfinite(v) else float(v) for v in imputer.statistics_.tolist()]
        X_train_arr = np.where(np.isnan(X_train_arr), np.asarray(medians, dtype=np.float64), X_train_arr)
        X_val_arr = np.where(np.isnan(X_val_arr), np.asarray(medians, dtype=np.float64), X_val_arr)

        X_train_df = pd.DataFrame(X_train_arr, columns=list(APPROVED_MODEL_INPUT_FEATURES))
        X_val_df = pd.DataFrame(X_val_arr, columns=list(APPROVED_MODEL_INPUT_FEATURES))

        hp = self.config.hyperparameters
        clf = lgb.LGBMClassifier(
            objective=hp.objective,
            boosting_type=hp.boosting_type,
            n_estimators=hp.n_estimators,
            learning_rate=hp.learning_rate,
            num_leaves=hp.num_leaves,
            max_depth=hp.max_depth,
            min_child_samples=hp.min_child_samples,
            subsample=hp.subsample,
            colsample_bytree=hp.colsample_bytree,
            reg_lambda=hp.reg_lambda,
            random_state=hp.random_seed,
            deterministic=True,
            force_row_wise=True,
            n_jobs=1,
            verbose=-1,
        )
        clf.fit(
            X_train_df,
            y_train,
            eval_X=X_val_df,
            eval_y=y_val,
            eval_metric=hp.metric,
            callbacks=[lgb.early_stopping(stopping_rounds=hp.early_stopping_rounds, verbose=False)],
        )

        best_iter = int(clf.best_iteration_ or hp.n_estimators)
        gains = clf.booster_.feature_importance(importance_type="gain").astype(np.float64)
        total_gain = float(np.sum(gains))
        norm_gains = {
            fn: float(g / total_gain) if total_gain > 0.0 else 0.0
            for fn, g in zip(APPROVED_MODEL_INPUT_FEATURES, gains.tolist())
        }

        payload = {
            "model_id": "lightgbm_classifier",
            "model_version": LIGHTGBM_TRAINER_VERSION,
            "feature_schema_version": FEATURE_SCHEMA_VERSION,
            "feature_names": list(APPROVED_MODEL_INPUT_FEATURES),
            "target_version": next(iter(target_vers)),
            "label_version": next(iter(label_vers)),
            "split_manifest_sha256": split_result.manifest.manifest_sha256,
            "train_partition_sha256": split_result.manifest.train.partition_sha256,
            "val_partition_sha256": split_result.manifest.val.partition_sha256,
            "is_synthetic_non_production": split_result.manifest.is_synthetic_non_production,
            "config_status": self.config.status,
            "config_digest": compute_config_digest(self.config.model_dump(mode="json")),
            "random_seed": hp.random_seed,
            "valid_train_count": len(train_valid),
            "valid_val_count": len(val_valid),
            "missing_train_excluded": len(split_result.train_records) - len(train_valid),
            "missing_val_excluded": len(split_result.val_records) - len(val_valid),
            "best_iteration": best_iter,
            "imputer_medians": medians,
            "feature_importance_gain": norm_gains,
            "booster_model_str": clf.booster_.model_to_string(),
            "dependency_versions": {
                "lightgbm": str(lgb.__version__),
                "scikit_learn": str(sklearn.__version__),
                "numpy": str(np.__version__),
                "pandas": str(pd.__version__),
                "yaml": str(yaml.__version__),
            },
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return TrainedLightGBMArtifact(**payload, artifact_sha256=sha)

    @staticmethod
    def predict_proba(artifact: TrainedLightGBMArtifact, records: list[Phase5SampleRecord]) -> np.ndarray:
        """Predict raw LightGBM probabilities using persisted training imputer medians and booster string."""
        X_raw = extract_model_input_matrix(records, artifact.feature_names).to_numpy(dtype=np.float64)
        medians = np.asarray(artifact.imputer_medians, dtype=np.float64)
        X_imp = np.where(np.isnan(X_raw), medians, X_raw)
        booster = lgb.Booster(model_str=artifact.booster_model_str)
        preds = np.asarray(booster.predict(X_imp), dtype=np.float64)
        return np.clip(preds, 0.0, 1.0)
