"""CASTGUARD Phase 6 — Runtime Reliability Decision Engine Package Exports."""

from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.decision_engine import (
    ABSTAIN_LABEL,
    CAUTION_LABEL,
    TRUST_EXACT_LABEL,
    DecisionOutcome,
    evaluate_reliability_decision,
)
from backend.runtime.decision.reason_codes import DEFAULT_REASON_CODE_REGISTRY, ReasonCodeRegistry
from backend.runtime.decision.threshold_policy import (
    PolicyValidationOutcome,
    ThresholdPolicyArtifact,
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
    validate_threshold_policy,
)
from backend.runtime.engine import RuntimeReliabilityEngine
from backend.runtime.evidence.evidence_builder import EvidenceItem, build_runtime_evidence
from backend.runtime.evidence.explanation_service import StructuredExplanation, build_structured_explanation
from backend.runtime.inference.calibration_service import CalibrationOutcome, apply_runtime_calibration
from backend.runtime.inference.prediction_service import RawPredictionOutcome, run_raw_model_prediction
from backend.runtime.safeguards.artifact_integrity import (
    ArtifactIntegrityOutcome,
    VerifiedRuntimeBundle,
    load_and_verify_runtime_bundle,
)
from backend.runtime.safeguards.response_invariants import enforce_response_invariants
from backend.runtime.validation.compatibility import CompatibilityResult, check_runtime_compatibility
from backend.runtime.validation.input_quality import InputValidationResult, validate_runtime_input
from backend.runtime.validation.scope_validator import (
    ScopeValidationResult,
    SupportedScopeConfig,
    validate_supported_scope,
)

__all__ = [
    "ABSTAIN_LABEL",
    "ArtifactIntegrityOutcome",
    "CAUTION_LABEL",
    "CalibrationOutcome",
    "CompatibilityResult",
    "DEFAULT_REASON_CODE_REGISTRY",
    "DecisionOutcome",
    "EvidenceItem",
    "InputValidationResult",
    "PolicyValidationOutcome",
    "RawPredictionOutcome",
    "ReasonCodeRegistry",
    "RuntimeDecisionResponse",
    "RuntimeEvaluationRequest",
    "RuntimeReliabilityEngine",
    "ScopeValidationResult",
    "StructuredExplanation",
    "SupportedScopeConfig",
    "TRUST_EXACT_LABEL",
    "ThresholdPolicyArtifact",
    "VerifiedRuntimeBundle",
    "apply_runtime_calibration",
    "build_runtime_evidence",
    "build_structured_explanation",
    "build_threshold_policy_artifact",
    "check_runtime_compatibility",
    "enforce_response_invariants",
    "evaluate_reliability_decision",
    "load_and_verify_runtime_bundle",
    "load_threshold_policy_yaml",
    "run_raw_model_prediction",
    "validate_runtime_input",
    "validate_supported_scope",
    "validate_threshold_policy",
]
