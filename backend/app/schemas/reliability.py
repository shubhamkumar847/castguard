"""CASTGUARD Phase 3.10 — Strict Pydantic v2 Runtime Reliability Scoring Contracts."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ReliabilityState = Literal["TRUST", "CAUTION", "ABSTAIN"]
APPROVED_TRUST_WORDING: Literal["No elevated bust signal"] = "No elevated bust signal"
APPROVED_C1_PRODUCT = "GEFSv12_reforecast"
APPROVED_C1_MEMBERS: tuple[str, ...] = ("c00", "p01", "p02", "p03", "p04")
APPROVED_C3_RESOLUTION_DEG = 0.25
SAFE_PIPELINE_DISCLAIMER = (
    "P(BUST) evaluates forecast bust probability only and is NOT a flood warning, "
    "flood probability, safety declaration, or evacuation directive."
)


class CaseReplayScoreRequest(BaseModel):
    """Strict Phase 7 trusted case replay request contract (zero arbitrary paths or labels)."""

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(
        ...,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$",
        description="Immutable trusted replay case identifier.",
        json_schema_extra={"examples": ["CASE-EXAMPLE-001"]},
    )
    expected_feature_schema_version: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9._-]+$",
        description="Optional client-asserted feature schema version compatibility check.",
        json_schema_extra={"examples": ["4.7_feature_schema_v1"]},
    )


class ReliabilityScoreRequest(BaseModel):
    """Strict causal & C1–C3 scope-validated inference input for POST /api/v1/reliability/score."""

    model_config = ConfigDict(extra="forbid")

    product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int = Field(..., ge=1, le=9)
    lat: float = Field(..., ge=6.5, le=38.5)
    lon: float = Field(..., ge=66.5, le=100.0)
    feature_available_utc: dt.datetime
    member_precip_mm: dict[str, float]
    extra_metadata_keys: list[str] = Field(default_factory=list)

    @field_validator("lat")
    @classmethod
    def _lat_on_quarter_deg_grid(cls, val: float) -> float:
        offset = abs((val - 6.5) / APPROVED_C3_RESOLUTION_DEG - round((val - 6.5) / APPROVED_C3_RESOLUTION_DEG))
        if offset > 1e-6:
            raise ValueError(f"Latitude {val} is not on the approved 0.25-deg Indian mainland lattice.")
        return val

    @field_validator("lon")
    @classmethod
    def _lon_on_quarter_deg_grid(cls, val: float) -> float:
        offset = abs((val - 66.5) / APPROVED_C3_RESOLUTION_DEG - round((val - 66.5) / APPROVED_C3_RESOLUTION_DEG))
        if offset > 1e-6:
            raise ValueError(f"Longitude {val} is not on the approved 0.25-deg Indian mainland lattice.")
        return val

    @model_validator(mode="after")
    def _enforce_c1_c2_causality(self) -> "ReliabilityScoreRequest":
        from backend.pipelines.validators import (
            validate_forecast_product_identity,
            validate_issue_time_causality,
            validate_lead_day,
        )

        validate_forecast_product_identity(
            self.product,
            tuple(self.member_precip_mm.keys()),
            self.issue_time_utc,
        )
        validate_lead_day(self.lead_day)
        validate_issue_time_causality(
            self.issue_time_utc,
            feature_timestamps_utc={"forecast_members": self.feature_available_utc},
            feature_names=self.extra_metadata_keys,
        )
        if tuple(sorted(self.member_precip_mm.keys())) != APPROVED_C1_MEMBERS:
            raise ValueError(f"member_precip_mm must contain exact 5 C1 members {APPROVED_C1_MEMBERS}.")
        for member, val in self.member_precip_mm.items():
            if not np.isfinite(val) or val < 0.0:
                raise ValueError(f"Member '{member}' value must be finite and >= 0.0 mm.")
        return self


class ReliabilityScoreResponse(BaseModel):
    """Fail-closed operational reliability response (P(BUST) != flood probability)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "case_id": "CASE-TEESTA-DEMO-001",
                    "decision": "ABSTAIN",
                    "state": "ABSTAIN",
                    "abstained": True,
                    "p_bust": None,
                    "calibrated": False,
                    "ood_detected": False,
                    "ood_reasons": [],
                    "decision_label": "ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE",
                    "label": "ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE",
                    "reason_codes": ["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"],
                    "abstain_reason": "Artifacts not configured (C4/C5 gates open).",
                    "evidence": [],
                    "provenance": {},
                    "input_provenance_sha256": "0" * 64,
                    "feature_schema_version": "4.7_feature_schema_v1",
                    "safety_notice": SAFE_PIPELINE_DISCLAIMER,
                }
            ]
        },
    )
    decision: ReliabilityState
    decision_label: str
    p_bust: float | None = Field(default=None, ge=0.0, le=1.0)
    calibrated: bool
    ood_detected: bool
    ood_reasons: list[str] = Field(default_factory=list)
    model_version: str | None = None
    calibration_version: str | None = None
    input_provenance_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    abstain_reason: str | None = None
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER
    correlation_id: str | None = None

    # Additive Phase 6 traceability & invariant fields (backward compatible)
    state: ReliabilityState | None = None
    abstained: bool | None = None
    label: str | None = None
    reason_codes: list[str] = Field(default_factory=list)
    explanation: str | None = None
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    input_validation: dict[str, Any] | None = None
    scope_validation: dict[str, Any] | None = None
    compatibility: dict[str, Any] | None = None
    feature_schema_version: str = "4.7_feature_schema_v1"
    target_version: str | None = None
    policy_id: str | None = None
    policy_version: str | None = None
    artifact_provenance: dict[str, Any] = Field(default_factory=dict)
    decision_timestamp_utc: str | None = None
    limitations: list[str] = Field(default_factory=list)
    is_synthetic_non_production: bool = False

    # Canonical Phase 7 API envelope metadata (additive, backward compatible)
    status: Literal["success"] = "success"
    case_id: str | None = None
    target_id: str | None = None
    provenance: dict[str, Any] = Field(default_factory=dict)


class ReliabilityReadinessResponse(BaseModel):
    """Readiness report detailing component availability, C4/C5 gates, and ABSTAIN safety mode."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "service_status": "degraded_fail_closed_abstain",
                    "ready_for_calibrated_scoring": False,
                    "fallback_mode": "FAIL_CLOSED_ABSTAIN",
                    "c4_approved": False,
                    "c5_approved": False,
                    "model_loaded": False,
                    "calibration_loaded": False,
                    "model_version": None,
                    "calibration_version": None,
                    "reason": "Artifacts not configured (C4/C5 gates open).",
                    "safety_notice": SAFE_PIPELINE_DISCLAIMER,
                    "status": "not_ready",
                    "api": "healthy",
                    "case_repository": "healthy",
                    "model": "unavailable",
                    "calibrator": "unavailable",
                    "threshold_policy": "not_approved",
                    "scoring_ready": False,
                    "registered_cases_count": 0,
                }
            ]
        },
    )
    service_status: Literal["ready", "degraded_fail_closed_abstain"]
    ready_for_calibrated_scoring: bool
    fallback_mode: Literal["FAIL_CLOSED_ABSTAIN"] = "FAIL_CLOSED_ABSTAIN"
    c4_approved: bool
    c5_approved: bool
    model_loaded: bool
    calibration_loaded: bool
    model_version: str | None = None
    calibration_version: str | None = None
    reason: str
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER

    # Phase 7 component-level readiness contract
    status: Literal["ready", "not_ready"] = "not_ready"
    api: Literal["healthy"] = "healthy"
    case_repository: Literal["healthy", "unavailable"] = "unavailable"
    model: Literal["ready", "unavailable"] = "unavailable"
    calibrator: Literal["ready", "unavailable"] = "unavailable"
    threshold_policy: Literal["approved", "not_approved", "unavailable"] = "not_approved"
    scoring_ready: bool = False
    registered_cases_count: int = 0


class AreaErrorV21ScoreRequest(BaseModel):
    """Offline research-only 25-area GEFSv12 c00 (+3h..+27h) t0 snapshot payload for v2.1 CQR inference."""

    model_config = ConfigDict(extra="forbid")

    records_by_area: dict[str, dict[str, Any]] = Field(..., min_length=1, max_length=25)
    forecast_source: str = Field(default="GEFSv12_retrospective_c00_00Z", min_length=3, max_length=64)
    valid_window_hours: tuple[int, int] = (3, 27)
    strict_per_area_ood: bool = False

    @model_validator(mode="after")
    def _reject_leakage_keys(self) -> "AreaErrorV21ScoreRequest":
        import sys
        from pathlib import Path

        scripts_dir = str(Path(__file__).resolve().parents[3] / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from area_v2_features import CausalityViolationError, assert_no_forbidden_keys

        for area_id, rec in self.records_by_area.items():
            if not isinstance(rec, dict):
                raise ValueError(f"Area '{area_id}' record must be a JSON object.")
            try:
                assert_no_forbidden_keys(rec)
            except CausalityViolationError as exc:
                raise ValueError(str(exc)) from exc
        return self


class ContractMetadataResponse(BaseModel):
    """Public scientific & safety contract metadata exposed at GET /api/v1/metadata/contract."""

    model_config = ConfigDict(extra="forbid")

    service: str = "CASTGUARD"
    approved_c1: dict[str, Any]
    approved_c2: dict[str, Any]
    approved_c3: dict[str, Any]
    open_gates: dict[str, str]
    approved_trust_wording: Literal["No elevated bust signal"] = APPROVED_TRUST_WORDING
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER
