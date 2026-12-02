"""CASTGUARD Phase 6 — Full Traceable Runtime Reliability Response Contract."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.stage_contracts import SAFE_PIPELINE_DISCLAIMER
from backend.runtime.decision.decision_engine import DecisionState
from backend.runtime.evidence.evidence_builder import EvidenceItem
from backend.runtime.evidence.explanation_service import StructuredExplanation
from backend.runtime.validation.compatibility import CompatibilityResult
from backend.runtime.validation.input_quality import InputValidationResult
from backend.runtime.validation.scope_validator import ScopeValidationResult


class RuntimeDecisionResponse(BaseModel):
    """Canonical Phase 6 runtime reliability decision payload bounded by global invariants."""

    model_config = ConfigDict(extra="forbid")

    state: DecisionState
    abstained: bool
    p_bust: float | None = Field(default=None, ge=0.0, le=1.0)
    label: str
    reason_codes: list[str]
    explanation: str
    structured_explanation: StructuredExplanation
    evidence: list[EvidenceItem]

    input_validation: InputValidationResult
    scope_validation: ScopeValidationResult | None = None
    compatibility: CompatibilityResult | None = None

    model_id: str | None = None
    model_version: str | None = None
    feature_schema_id: Literal["authoritative_phase4_feature_schema"] = "authoritative_phase4_feature_schema"
    feature_schema_version: str = "4.7_feature_schema_v1"
    target_id: str | None = None
    target_version: str | None = None
    calibrator_id: str | None = None
    calibrator_version: str | None = None
    policy_id: str | None = None
    policy_version: str | None = None

    artifact_provenance: dict[str, Any] = Field(default_factory=dict)
    input_provenance_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    decision_timestamp_utc: str
    is_synthetic_non_production: bool
    limitations: list[str]
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER
    correlation_id: str | None = None
