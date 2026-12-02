"""CASTGUARD Phase 7.7/7.8 — Deterministic Runtime Reliability Orchestrator & Provenance Builder."""

from __future__ import annotations

from typing import Any

from backend.app.core.config import Settings
from backend.app.repositories.case_repository import (
    TrustedCaseRepository,
    TrustedScoringCase,
)
from backend.app.schemas.reliability import (
    CaseReplayScoreRequest,
    ReliabilityScoreRequest,
    ReliabilityScoreResponse,
)
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.threshold_policy import ThresholdPolicyArtifact
from backend.runtime.engine import RuntimeReliabilityEngine
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.runtime.safeguards.artifact_integrity import ArtifactIntegrityOutcome

ORCHESTRATOR_VERSION = "7.7_reliability_orchestrator_v1"


class ArtifactDependencyUnavailableError(RuntimeError):
    """Raised cleanly when strict production artifact unavailability maps to HTTP 503."""


def build_phase7_provenance(
    *,
    p6_resp: RuntimeDecisionResponse,
    settings: Settings,
    resolved_case: TrustedScoringCase | None,
    policy: ThresholdPolicyArtifact | None,
    integrity: ArtifactIntegrityOutcome | None,
) -> dict[str, Any]:
    """Assemble full source-to-decision provenance strictly without secrets or local paths."""
    bundle = integrity.bundle if (integrity and integrity.valid) else None
    source_meta: dict[str, Any]
    if resolved_case is not None:
        source_meta = {
            "case_id": resolved_case.case_id,
            "source_dataset": resolved_case.source_dataset,
            "product": resolved_case.product,
            "product_version": resolved_case.product_version,
            "variable": resolved_case.variable,
            "issue_time_utc": resolved_case.issue_time_utc.isoformat(),
            "valid_window_start_utc": resolved_case.valid_window_start_utc.isoformat(),
            "valid_window_end_utc": resolved_case.valid_window_end_utc.isoformat(),
            "lead_day": resolved_case.lead_day,
            "basin_id": resolved_case.basin_id,
            "cell_index": resolved_case.cell_index,
            "ensemble_config": resolved_case.ensemble_config,
            "record_sha256": resolved_case.record_sha256,
            "is_synthetic_fixture": resolved_case.is_synthetic_fixture,
        }
    else:
        source_meta = {
            "case_id": None,
            "source_dataset": "INLINE_API_REQUEST",
            "input_provenance_sha256": p6_resp.input_provenance_sha256,
        }

    return {
        "orchestrator_id": "castguard_reliability_orchestrator",
        "orchestrator_version": ORCHESTRATOR_VERSION,
        "software_version": settings.app_version,
        "source": source_meta,
        "processing": {
            "feature_schema_id": p6_resp.feature_schema_version,
            "feature_schema_version": p6_resp.feature_schema_version,
            "target_id": p6_resp.target_id,
            "target_version": p6_resp.target_version,
        },
        "model": {
            "model_id": p6_resp.model_id,
            "model_family": "lightgbm_classifier" if p6_resp.model_id else None,
            "model_version": p6_resp.model_version,
            "model_sha256": bundle.model_artifact.artifact_sha256 if bundle else None,
            "calibrator_id": p6_resp.calibrator_id,
            "calibrator_version": p6_resp.calibrator_version,
            "calibrator_sha256": bundle.calibrator_artifact.artifact_sha256 if bundle else None,
            "split_manifest_sha256": bundle.split_manifest.manifest_sha256 if bundle else None,
            "package_sha256": bundle.bundle_manifest.package_sha256 if bundle else None,
        },
        "decision": {
            "policy_id": p6_resp.policy_id,
            "policy_version": p6_resp.policy_version,
            "policy_approval_status": policy.approval_status if policy else "MISSING",
            "reason_codes": list(p6_resp.reason_codes),
            "decision_timestamp_utc": p6_resp.decision_timestamp_utc,
            "correlation_id": p6_resp.correlation_id,
            "is_synthetic_non_production": p6_resp.is_synthetic_non_production,
            "advanced_ood_status": "DEFERRED",
        },
    }


def orchestrate_case_scoring(
    *,
    req: CaseReplayScoreRequest,
    settings: Settings,
    case_repository: TrustedCaseRepository,
    model_loader: TrustedModelLoader | None,
    integrity: ArtifactIntegrityOutcome | None,
    policy: ThresholdPolicyArtifact | None,
    allow_synthetic_test: bool = False,
    allow_test_policy: bool = False,
    correlation_id: str | None = None,
) -> ReliabilityScoreResponse:
    """Authoritative Phase 7 sequence: Case ID -> Case Verification -> Integrity -> Runtime Engine -> Provenance."""
    # Step 1 & 2: Validate case_id & resolve immutable TrustedScoringCase cleanly (no verification labels)
    resolved_case = case_repository.resolve_for_scoring(req.case_id)
    rt_mode = "synthetic_test" if allow_synthetic_test else "production"
    raw_payload = resolved_case.to_runtime_payload(runtime_mode=rt_mode)

    # Step 3: Enforce optional client-expected feature schema version against resolved case
    extra_schema_mismatch = (
        req.expected_feature_schema_version is not None
        and req.expected_feature_schema_version != resolved_case.feature_schema_version
    )
    if extra_schema_mismatch:
        raw_payload["feature_schema_version"] = req.expected_feature_schema_version

    # Step 4: Resolve verified model bundle via TrustedModelLoader (or explicit pre-verified integrity outcome)
    effective_integrity = integrity
    if effective_integrity is None and model_loader is not None:
        effective_integrity, _ = model_loader.load_verified()

    # Step 5: Execute deterministic Phase 6 RuntimeReliabilityEngine (6.1 -> 6.11 invariants)
    p6_resp = RuntimeReliabilityEngine.evaluate(
        raw_payload,
        integrity_outcome=effective_integrity,
        policy=policy,
        runtime_mode=rt_mode,  # type: ignore[arg-type]
        c4_approved_gate=settings.c4_approved and settings.c5_approved,
        allow_synthetic_test_policy=allow_test_policy,
        correlation_id=correlation_id,
    )

    # Step 6: Build traceable safe provenance & Phase 7 API envelope
    provenance = build_phase7_provenance(
        p6_resp=p6_resp,
        settings=settings,
        resolved_case=resolved_case,
        policy=policy,
        integrity=effective_integrity,
    )
    legacy_label = (
        "NO ELEVATED BUST SIGNAL"
        if p6_resp.state == "TRUST"
        else (
            "ELEVATED BUST SIGNAL"
            if p6_resp.state == "CAUTION"
            else "ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE"
        )
    )

    return ReliabilityScoreResponse(
        status="success",
        case_id=resolved_case.case_id,
        decision=p6_resp.state,
        decision_label=legacy_label,
        p_bust=p6_resp.p_bust,
        calibrated=not p6_resp.abstained and p6_resp.p_bust is not None,
        ood_detected=False,
        ood_reasons=[],
        model_version=p6_resp.model_version,
        calibration_version=p6_resp.calibrator_version,
        input_provenance_sha256=p6_resp.input_provenance_sha256,
        abstain_reason=", ".join(p6_resp.reason_codes) if p6_resp.abstained else None,
        safety_notice=p6_resp.safety_notice,
        correlation_id=correlation_id,
        state=p6_resp.state,
        abstained=p6_resp.abstained,
        label=p6_resp.label,
        reason_codes=p6_resp.reason_codes,
        explanation=p6_resp.explanation,
        evidence=[e.model_dump(mode="json") for e in p6_resp.evidence],
        input_validation=p6_resp.input_validation.model_dump(mode="json"),
        scope_validation=(
            p6_resp.scope_validation.model_dump(mode="json") if p6_resp.scope_validation else None
        ),
        compatibility=p6_resp.compatibility.model_dump(mode="json") if p6_resp.compatibility else None,
        feature_schema_version=p6_resp.feature_schema_version,
        target_id=p6_resp.target_id,
        target_version=p6_resp.target_version,
        policy_id=p6_resp.policy_id,
        policy_version=p6_resp.policy_version,
        artifact_provenance=p6_resp.artifact_provenance,
        provenance=provenance,
        decision_timestamp_utc=p6_resp.decision_timestamp_utc,
        limitations=p6_resp.limitations,
        is_synthetic_non_production=p6_resp.is_synthetic_non_production,
    )
