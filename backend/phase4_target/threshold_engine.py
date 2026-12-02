"""CASTGUARD Phase 4.3 — Immutable Threshold Configuration & Exact Boundary Engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.phase4_target.error_engine import ErrorCalculationRecord
from backend.phase4_target.target_spec import TargetDefinitionSpec
from backend.pipelines.contracts import (
    BlockedDecisionError,
    ContractValidationError,
    compute_config_digest,
)
from backend.pipelines.labeling import BustTargetFormula

THRESHOLD_CONFIG_VERSION = "4.3_threshold_config_v1"


class ThresholdConfiguration(BaseModel):
    """Frozen, immutable BUST threshold configuration honoring C4 gate & exact units."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    threshold_version: str = Field(default=THRESHOLD_CONFIG_VERSION, min_length=3, max_length=64)
    c4_approved_by_owner: bool = False
    is_synthetic_non_production: bool = False
    status: Literal["BLOCKED_C4_OPEN", "APPROVED_FROZEN", "SYNTHETIC_FIXTURE_ONLY"] = "BLOCKED_C4_OPEN"
    formula_id: BustTargetFormula | None = None
    tau_mm: float | None = Field(default=None, gt=0.0)
    tau_under_mm: float | None = Field(default=None, gt=0.0)
    min_obs_floor_mm: float | None = Field(default=None, ge=0.0)
    units: Literal["mm/day"] = "mm/day"
    boundary_rule: Literal["strict_greater_than"] = "strict_greater_than"
    lead_invariant: bool = True
    category_labels: dict[str, str] = Field(default_factory=lambda: {"0": "NON_BUST", "1": "BUST"})

    @model_validator(mode="after")
    def _validate_threshold_consistency(self) -> "ThresholdConfiguration":
        if self.c4_approved_by_owner and (self.tau_mm is None or self.formula_id is None):
            raise ContractValidationError("Approved C4 threshold configuration requires explicit formula_id and tau_mm.")
        if self.formula_id == "T3b" and self.tau_mm is not None and self.tau_under_mm is None:
            raise ContractValidationError("T3b dual-head threshold requires explicit tau_under_mm.")
        return self

    def digest(self) -> str:
        return compute_config_digest(self.model_dump(mode="json"))

    def assert_permitted_for_application(self) -> None:
        if self.tau_mm is None or self.formula_id is None:
            raise BlockedDecisionError(
                "C4_OPEN: Threshold tau_mm and formula_id are null/unapproved; cannot apply threshold."
            )
        if not self.c4_approved_by_owner and not self.is_synthetic_non_production:
            raise BlockedDecisionError(
                "C4_OPEN: Production threshold application blocked pending Project Owner approval."
            )


class ThresholdedOutcome(BaseModel):
    """Result of applying frozen threshold to a validated Stage 4.2 ErrorCalculationRecord."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    threshold_version: str
    threshold_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    tau_mm: float
    y_bust: int = Field(..., ge=0, le=1)
    y_bust_under: int | None = Field(default=None, ge=0, le=1)
    category_label: str


class ThresholdApplicationEngine:
    """Deterministic, zero-mutation Stage 4.3 threshold evaluator."""

    @staticmethod
    def load_configuration(path: Path) -> ThresholdConfiguration:
        return ThresholdConfiguration.model_validate_json(path.read_text(encoding="utf-8"))

    @staticmethod
    def save_configuration(config: ThresholdConfiguration, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(config.model_dump(mode="json"), indent=2, sort_keys=True), encoding="utf-8")

    def apply(
        self,
        error_rec: ErrorCalculationRecord,
        threshold_cfg: ThresholdConfiguration,
        target_spec: TargetDefinitionSpec,
    ) -> ThresholdedOutcome:
        """Apply strict '>' exceedance threshold matching target formula and units."""
        threshold_cfg.assert_permitted_for_application()
        target_spec.assert_permitted()

        if threshold_cfg.formula_id != target_spec.formula_id:
            raise ContractValidationError(
                f"Formula mismatch between Stage 4.1 ({target_spec.formula_id}) and Stage 4.3 ({threshold_cfg.formula_id})."
            )
        if error_rec.units != threshold_cfg.units:
            raise ContractValidationError("Unit mismatch between error calculation and threshold config.")

        assert threshold_cfg.tau_mm is not None
        if target_spec.formula_id == "T1":
            y_val = int(error_rec.target_metric_primary_mm > threshold_cfg.tau_mm)
            y_under = None
        elif target_spec.formula_id == "T2":
            floor_ok = True if threshold_cfg.min_obs_floor_mm is None else (
                error_rec.obs_imd_mm >= threshold_cfg.min_obs_floor_mm
            )
            y_val = int((error_rec.target_metric_primary_mm > threshold_cfg.tau_mm) and floor_ok)
            y_under = None
        else:
            assert threshold_cfg.tau_under_mm is not None and error_rec.target_metric_secondary_mm is not None
            y_val = int(error_rec.target_metric_primary_mm > threshold_cfg.tau_mm)
            floor_ok = True if threshold_cfg.min_obs_floor_mm is None else (
                error_rec.obs_imd_mm >= threshold_cfg.min_obs_floor_mm
            )
            y_under = int((error_rec.target_metric_secondary_mm > threshold_cfg.tau_under_mm) and floor_ok)

        return ThresholdedOutcome(
            event_id=error_rec.event_id,
            cell_index=error_rec.cell_index,
            threshold_version=threshold_cfg.threshold_version,
            threshold_digest=threshold_cfg.digest(),
            tau_mm=threshold_cfg.tau_mm,
            y_bust=y_val,
            y_bust_under=y_under,
            category_label=threshold_cfg.category_labels[str(y_val)],
        )
