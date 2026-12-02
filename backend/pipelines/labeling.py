"""CASTGUARD Phase 3.7 — Deterministic BUST Label Engine with Strict C4 Gate Enforcement."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    BlockedDecisionError,
    ContractValidationError,
    compute_config_digest,
)
from backend.pipelines.validators import (
    FORBIDDEN_FUTURE_OR_TARGET_FIELDS,
    validate_forecast_product_identity,
    validate_lead_day,
    validate_temporal_matching,
)

BustTargetFormula = Literal["T1", "T2", "T3b"]


class LabelingApprovalContract(BaseModel):
    """Explicit governance contract required before generating any BUST labels.

    In production (default `is_synthetic_non_production=False`), `c4_approved_by_owner` MUST
    be True with an explicit owner-approved `tau_mm`; otherwise execution halts fail-closed
    with `BlockedDecisionError("C4_OPEN")`.
    """

    model_config = ConfigDict(extra="forbid")

    c4_approved_by_owner: bool = False
    is_synthetic_non_production: bool = False
    contract_version: str = Field(default="3.7_label_contract_v1", min_length=3, max_length=64)
    formula_id: BustTargetFormula
    tau_mm: float = Field(..., gt=0.0, description="Explicit error threshold in mm/day (never defaulted silently).")
    tau_under_mm: float | None = Field(default=None, gt=0.0)
    min_obs_floor_mm: float | None = Field(default=None, ge=0.0)
    require_complete_event: bool = False

    @model_validator(mode="after")
    def _validate_dual_head(self) -> "LabelingApprovalContract":
        if self.formula_id == "T3b" and self.tau_under_mm is None:
            raise ContractValidationError("Dual-head T3b requires explicit tau_under_mm.")
        return self

    def assert_permitted(self) -> None:
        if not self.c4_approved_by_owner and not self.is_synthetic_non_production:
            raise BlockedDecisionError(
                "C4_OPEN: Production BUST label generation is blocked until Project Owner approves C4 target and tau."
            )


class LabelPairInput(BaseModel):
    """Single paired forecast-vs-observation verification record for label computation only."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=4, max_length=64)
    cell_index: int = Field(..., ge=0, lt=129 * 135)
    product: str = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int
    valid_window_start_utc: dt.datetime
    valid_window_end_utc: dt.datetime
    member_precip_mm: dict[str, float]
    obs_imd_mm: float | None = None
    event_complete: bool = True

    @model_validator(mode="after")
    def _ensure_aware_utc(self) -> "LabelPairInput":
        for attr in ("issue_time_utc", "valid_window_start_utc", "valid_window_end_utc"):
            val = getattr(self, attr)
            if val.tzinfo is None:
                raise ContractValidationError(f"{attr} must be timezone-aware UTC.")
        return self


class RestrictedLabelRecord(BaseModel):
    """Target-only verification output strictly isolated from causal inference feature vectors."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    issue_time_utc: dt.datetime
    lead_day: int
    formula_id: BustTargetFormula
    tau_mm: float
    fcst_ens_mean_mm: float
    abs_error_mm: float
    signed_error_mm: float
    y_bust: int = Field(..., ge=0, le=1)
    y_bust_under: int | None = Field(default=None, ge=0, le=1)
    is_synthetic_non_production: bool
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class ExcludedLabelRecord(BaseModel):
    """Audit record explaining why a candidate record/event was excluded from label emission."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    reason_code: Literal[
        "MISSING_OBSERVATION",
        "INVALID_OBSERVATION_VALUE",
        "INCOMPLETE_EVENT",
        "DUPLICATE_EVENT_CELL",
        "TEMPORAL_MISMATCH",
        "SCOPE_OR_MEMBER_ERROR",
    ]
    detail: str


class LabelQualityReport(BaseModel):
    """Distribution, exclusion & provenance summary for generated BUST labels."""

    model_config = ConfigDict(extra="forbid")

    contract_version: str
    formula_id: BustTargetFormula
    tau_mm: float
    is_synthetic_non_production: bool
    total_input_records: int
    valid_labeled_count: int
    excluded_count: int
    positive_bust_count: int
    negative_non_bust_count: int
    positive_prevalence_rate: float = Field(..., ge=0.0, le=1.0)
    exclusion_counts_by_reason: dict[str, int] = Field(default_factory=dict)
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    labels_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class LabelEngineResult(BaseModel):
    """Complete deterministic output bundle from Stage 3.7 BustLabelEngine."""

    model_config = ConfigDict(extra="forbid")

    labels: list[RestrictedLabelRecord]
    excluded: list[ExcludedLabelRecord]
    quality_report: LabelQualityReport


def assert_features_free_of_label_leakage(feature_columns: list[str] | tuple[str, ...]) -> None:
    """Reject any target, error, or observation field attempting to enter causal inference features."""
    forbidden = set(FORBIDDEN_FUTURE_OR_TARGET_FIELDS) | {"y_bust_under", "abs_error_mm", "signed_error_mm"}
    leaked = sorted(col for col in feature_columns if col in forbidden)
    if leaked:
        raise ContractValidationError(
            f"LABEL_TO_FEATURE_LEAKAGE: forbidden label/verification fields in feature columns: {leaked}"
        )


class BustLabelEngine:
    """Deterministic, fail-closed Stage 3.7 BUST label generator honoring C1–C4 rules."""

    def generate_labels(
        self,
        records: list[LabelPairInput],
        contract: LabelingApprovalContract,
        *,
        strict_temporal_failure: bool = True,
        strict_duplicate_failure: bool = True,
    ) -> LabelEngineResult:
        """Compute deterministic BUST labels & quality report under explicit governance gating."""
        contract.assert_permitted()
        cfg_digest = compute_config_digest(contract.model_dump(mode="json"))

        labels: list[RestrictedLabelRecord] = []
        excluded: list[ExcludedLabelRecord] = []
        seen_keys: set[tuple[str, int]] = set()
        reason_counts: dict[str, int] = {}

        def _record_exclusion(rec: LabelPairInput, code: str, detail: str) -> None:
            reason_counts[code] = reason_counts.get(code, 0) + 1
            excluded.append(
                ExcludedLabelRecord(
                    event_id=rec.event_id,
                    cell_index=rec.cell_index,
                    reason_code=code,  # type: ignore[arg-type]
                    detail=detail,
                )
            )

        for rec in records:
            key = (rec.event_id, rec.cell_index)
            if key in seen_keys:
                msg = f"Duplicate (event_id, cell_index) detected: {key}"
                if strict_duplicate_failure:
                    raise ContractValidationError(f"DUPLICATE_EVENT_CELL: {msg}")
                _record_exclusion(rec, "DUPLICATE_EVENT_CELL", msg)
                continue
            seen_keys.add(key)

            try:
                validate_forecast_product_identity(
                    rec.product,
                    tuple(rec.member_precip_mm.keys()),
                    rec.issue_time_utc,
                )
                validate_lead_day(rec.lead_day)
            except ContractValidationError as exc:
                _record_exclusion(rec, "SCOPE_OR_MEMBER_ERROR", str(exc))
                continue

            try:
                validate_temporal_matching(
                    rec.issue_time_utc,
                    rec.lead_day,
                    rec.valid_window_start_utc,
                    rec.valid_window_end_utc,
                )
            except ContractValidationError as exc:
                if strict_temporal_failure:
                    raise
                _record_exclusion(rec, "TEMPORAL_MISMATCH", str(exc))
                continue

            if contract.require_complete_event and not rec.event_complete:
                _record_exclusion(rec, "INCOMPLETE_EVENT", "Event flagged incomplete.")
                continue

            if rec.obs_imd_mm is None:
                _record_exclusion(rec, "MISSING_OBSERVATION", "obs_imd_mm is None.")
                continue

            obs_val = float(rec.obs_imd_mm)
            if not np.isfinite(obs_val) or obs_val < 0.0:
                _record_exclusion(rec, "INVALID_OBSERVATION_VALUE", f"Invalid obs_imd_mm={obs_val!r}")
                continue

            fcst_vals = [float(rec.member_precip_mm[m]) for m in APPROVED_C1_MEMBERS]
            if any((not np.isfinite(v) or v < 0.0) for v in fcst_vals):
                _record_exclusion(rec, "SCOPE_OR_MEMBER_ERROR", "Non-finite or negative forecast member value.")
                continue

            fcst_mean = float(np.mean(fcst_vals))
            abs_err = abs(fcst_mean - obs_val)
            signed_err = fcst_mean - obs_val
            under_err = obs_val - fcst_mean

            y_under: int | None = None
            if contract.formula_id == "T1":
                y_primary = int(abs_err > contract.tau_mm)
            elif contract.formula_id == "T2":
                floor_ok = True if contract.min_obs_floor_mm is None else (obs_val >= contract.min_obs_floor_mm)
                y_primary = int((under_err > contract.tau_mm) and floor_ok)
            else:
                assert contract.tau_under_mm is not None
                y_primary = int(abs_err > contract.tau_mm)
                floor_ok = True if contract.min_obs_floor_mm is None else (obs_val >= contract.min_obs_floor_mm)
                y_under = int((under_err > contract.tau_under_mm) and floor_ok)

            labels.append(
                RestrictedLabelRecord(
                    event_id=rec.event_id,
                    cell_index=rec.cell_index,
                    issue_time_utc=rec.issue_time_utc,
                    lead_day=rec.lead_day,
                    formula_id=contract.formula_id,
                    tau_mm=contract.tau_mm,
                    fcst_ens_mean_mm=fcst_mean,
                    abs_error_mm=abs_err,
                    signed_error_mm=signed_err,
                    y_bust=y_primary,
                    y_bust_under=y_under,
                    is_synthetic_non_production=contract.is_synthetic_non_production,
                    config_digest=cfg_digest,
                )
            )

        # Sort deterministically by (event_id, cell_index) for bit-exact repeatability
        labels.sort(key=lambda r: (r.event_id, r.cell_index))
        excluded.sort(key=lambda r: (r.event_id, r.cell_index))

        pos_cnt = sum(r.y_bust for r in labels)
        valid_cnt = len(labels)
        prev = float(pos_cnt / valid_cnt) if valid_cnt > 0 else 0.0
        canonical_labels = json.dumps([r.model_dump(mode="json") for r in labels], sort_keys=True).encode("utf-8")
        labels_hash = hashlib.sha256(canonical_labels).hexdigest()

        report = LabelQualityReport(
            contract_version=contract.contract_version,
            formula_id=contract.formula_id,
            tau_mm=contract.tau_mm,
            is_synthetic_non_production=contract.is_synthetic_non_production,
            total_input_records=len(records),
            valid_labeled_count=valid_cnt,
            excluded_count=len(excluded),
            positive_bust_count=pos_cnt,
            negative_non_bust_count=valid_cnt - pos_cnt,
            positive_prevalence_rate=prev,
            exclusion_counts_by_reason=reason_counts,
            config_digest=cfg_digest,
            labels_sha256=labels_hash,
        )
        return LabelEngineResult(labels=labels, excluded=excluded, quality_report=report)

    @staticmethod
    def write_reproducibility_manifest(result: LabelEngineResult, out_path: Path) -> str:
        """Persist Stage 3.7 reproducibility manifest + quality report cleanly to disk."""
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "quality_report": result.quality_report.model_dump(mode="json"),
            "excluded_summary": [e.model_dump(mode="json") for e in result.excluded],
        }
        text = json.dumps(payload, indent=2, sort_keys=True)
        out_path.write_text(text, encoding="utf-8")
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
