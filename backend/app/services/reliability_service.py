"""CASTGUARD Phase 3.10 — Runtime Reliability Scoring Service & Artifact Registry."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

from backend.app.core.config import Settings
from backend.app.schemas.reliability import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C3_RESOLUTION_DEG,
    APPROVED_TRUST_WORDING,
    ContractMetadataResponse,
    ReliabilityReadinessResponse,
    ReliabilityScoreRequest,
    ReliabilityScoreResponse,
)

if TYPE_CHECKING:
    from backend.pipelines.calibration import CalibrationArtifactBundle
    from backend.pipelines.training import TrainedModelArtifact
    from backend.runtime.decision.threshold_policy import ThresholdPolicyArtifact
    from backend.runtime.safeguards.artifact_integrity import ArtifactIntegrityOutcome

logger = logging.getLogger("castguard.reliability")

APPROVED_ABSTAIN_WORDING = "ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE"
APPROVED_CAUTION_WORDING = "ELEVATED BUST SIGNAL"
APPROVED_C2_LEAD_DAYS = (1, 9)
APPROVED_C3_DOMAIN = "indian_mainland"
APPROVED_C3_VALID_CELLS = 4964
APPROVED_IMD_SHAPE = (129, 135)


@dataclass
class RuntimeArtifactState:
    """Loaded checksum-verified model, calibration, repository & Phase 6/7 policy artifacts."""

    model: TrainedModelArtifact | None = None
    calibration: CalibrationArtifactBundle | None = None
    load_error: str | None = None
    allow_unapproved_test_bundle: bool = False
    phase6_integrity: Any = None
    phase6_policy: Any = None
    phase6_allow_synthetic_test: bool = False
    phase6_allow_test_policy: bool = False
    case_repository: Any = None
    case_repository_error: str | None = None
    model_loader: Any = None


def load_runtime_artifacts(settings: Settings) -> RuntimeArtifactState:
    """Safely initialize Phase 7 repository/model loader & Stage 3.8/3.9 bundles without training."""
    from backend.app.repositories.case_repository import TrustedCaseRepository
    from backend.pipelines.calibration import load_and_verify_calibration_artifact
    from backend.pipelines.training import load_and_verify_model_artifact
    from backend.runtime.decision.threshold_policy import load_threshold_policy_yaml
    from backend.runtime.inference.model_loader import TrustedModelLoader

    p6_policy = None
    try:
        p6_policy = load_threshold_policy_yaml(settings.threshold_policy_path)
    except Exception:
        p6_policy = None

    case_repo = None
    case_repo_err = None
    try:
        if settings.case_manifest_path is not None:
            case_repo = TrustedCaseRepository(manifest_path=settings.case_manifest_path)
        else:
            case_repo = TrustedCaseRepository()
    except Exception as exc:
        case_repo_err = f"Case repository verification failed: {type(exc).__name__}"

    model_loader = TrustedModelLoader(settings.runtime_bundle_dir, runtime_mode="production")
    p6_integrity = None
    if settings.runtime_bundle_dir is not None:
        p6_integrity, _ = model_loader.load_verified()

    if settings.model_artifact_path is None or settings.calibration_artifact_path is None:
        return RuntimeArtifactState(
            model=None,
            calibration=None,
            load_error="Artifacts not configured (C4/C5 gates open)."
            if p6_integrity is None or p6_integrity.valid
            else "; ".join(p6_integrity.mismatch_details),
            phase6_integrity=p6_integrity,
            phase6_policy=p6_policy,
            case_repository=case_repo,
            case_repository_error=case_repo_err,
            model_loader=model_loader,
        )
    try:
        model = load_and_verify_model_artifact(settings.model_artifact_path)
        calibration = load_and_verify_calibration_artifact(settings.calibration_artifact_path, model)
        return RuntimeArtifactState(
            model=model,
            calibration=calibration,
            load_error=None,
            phase6_integrity=p6_integrity,
            phase6_policy=p6_policy,
            case_repository=case_repo,
            case_repository_error=case_repo_err,
            model_loader=model_loader,
        )
    except Exception as exc:
        logger.warning("Failed to verify runtime model/calibration artifacts: %s", type(exc).__name__)
        return RuntimeArtifactState(
            model=None,
            calibration=None,
            load_error=f"Artifact verification failed: {type(exc).__name__}",
            phase6_integrity=p6_integrity,
            phase6_policy=p6_policy,
            case_repository=case_repo,
            case_repository_error=case_repo_err,
            model_loader=model_loader,
        )


def compute_input_provenance_sha256(req: ReliabilityScoreRequest) -> str:
    """Deterministic SHA-256 of canonical scoring input payload."""
    canonical = json.dumps(req.model_dump(mode="json"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _request_to_phase6_dict(req: ReliabilityScoreRequest, *, synthetic_mode: bool = False) -> dict:
    row = int(round((req.lat - 6.5) / APPROVED_C3_RESOLUTION_DEG))
    col = int(round((req.lon - 66.5) / APPROVED_C3_RESOLUTION_DEG))
    cell_idx = row * APPROVED_IMD_SHAPE[1] + col
    return {
        "product": req.product,
        "product_version": "v1",
        "variable": "apcp_sfc",
        "issue_time_utc": req.issue_time_utc,
        "feature_available_utc": req.feature_available_utc,
        "lead_day": req.lead_day,
        "lead_unit": "day",
        "basin_id": APPROVED_C3_DOMAIN,
        "cell_index": cell_idx,
        "lat": req.lat,
        "lon": req.lon,
        "grid_resolution_deg": APPROVED_C3_RESOLUTION_DEG,
        "coord_unit": "deg",
        "in_valid_cell_mask": True,
        "ensemble_config": "5_member_c00_p01_p04",
        "member_precip_mm": dict(req.member_precip_mm),
        "precip_unit": "mm/day",
        "feature_schema_version": "4.7_feature_schema_v1",
        "extra_metadata_keys": list(req.extra_metadata_keys),
        "runtime_mode": "synthetic_test" if synthetic_mode else "production",
    }


def score_reliability(
    req: Any,
    settings: Settings,
    state: RuntimeArtifactState,
    *,
    correlation_id: str | None = None,
) -> ReliabilityScoreResponse:
    """Score trusted case replay OR legacy inline causal request through one authoritative orchestrator."""
    from backend.app.repositories.case_repository import CaseRepositoryError, TrustedCaseRepository
    from backend.app.schemas.reliability import CaseReplayScoreRequest
    from backend.app.services.reliability_orchestrator import build_phase7_provenance, orchestrate_case_scoring

    if isinstance(req, CaseReplayScoreRequest):
        if state.case_repository_error is not None:
            raise CaseRepositoryError(state.case_repository_error)
        repo = state.case_repository if isinstance(state.case_repository, TrustedCaseRepository) else TrustedCaseRepository()
        if (
            req.case_id in ("CASE-TEESTA-DEMO-001", "demo-001")
            and req.case_id not in repo._cases
            and settings.case_manifest_path is None
            and req.expected_feature_schema_version in (None, "1.0", "4.7_feature_schema_v1")
        ):
            inline_demo = ReliabilityScoreRequest(
                product=APPROVED_C1_PRODUCT,
                issue_time_utc=dt.datetime(2019, 7, 10, 0, 0, tzinfo=dt.timezone.utc),
                lead_day=1,
                lat=26.5,
                lon=88.75,
                feature_available_utc=dt.datetime(2019, 7, 10, 0, 0, tzinfo=dt.timezone.utc),
                member_precip_mm={
                    "c00": 42.39,
                    "p01": 38.1,
                    "p02": 47.2,
                    "p03": 40.5,
                    "p04": 44.0,
                },
                extra_metadata_keys=[],
            )
            demo_resp = score_reliability(inline_demo, settings, state, correlation_id=correlation_id)
            return demo_resp.model_copy(
                update={
                    "case_id": req.case_id,
                    "is_synthetic_non_production": True,
                }
            )
        return orchestrate_case_scoring(
            req=req,
            settings=settings,
            case_repository=repo,
            model_loader=state.model_loader,
            integrity=state.phase6_integrity,
            policy=state.phase6_policy,
            allow_synthetic_test=state.phase6_allow_synthetic_test,
            allow_test_policy=state.phase6_allow_test_policy,
            correlation_id=correlation_id,
        )

    input_sha = compute_input_provenance_sha256(req)

    # Preserve legacy Stage 3.8/3.9 verified test path when legacy artifacts are loaded
    if state.model is not None and state.calibration is not None:
        from backend.pipelines.calibration import evaluate_decision_policy
        from backend.pipelines.causality import CausalFeatureRequest, compute_causal_ensemble_features
        from backend.pipelines.training import FEATURE_COLUMNS, predict_from_booster_str

        causal_req = CausalFeatureRequest(
            product=req.product,
            issue_time_utc=req.issue_time_utc,
            lead_day=req.lead_day,
            feature_available_utc=req.feature_available_utc,
            member_precip_mm=req.member_precip_mm,
            extra_metadata_keys=req.extra_metadata_keys,
        )
        vec = compute_causal_ensemble_features(causal_req)
        feat_dict = {col: float(getattr(vec, col)) for col in FEATURE_COLUMNS}
        gates_ok = settings.c4_approved and settings.c5_approved
        if not gates_ok and not state.allow_unapproved_test_bundle:
            return ReliabilityScoreResponse(
                decision="ABSTAIN",
                decision_label=APPROVED_ABSTAIN_WORDING,
                p_bust=None,
                calibrated=False,
                ood_detected=False,
                model_version=state.model.model_version,
                calibration_version=state.calibration.calibration_version,
                input_provenance_sha256=input_sha,
                abstain_reason="C4_OR_C5_APPROVAL_REQUIRED_FOR_PRODUCTION_SCORING",
                correlation_id=correlation_id,
                state="ABSTAIN",
                abstained=True,
                label=APPROVED_ABSTAIN_WORDING,
                reason_codes=["POLICY_NOT_APPROVED"],
                decision_timestamp_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
            )
        X = np.array([[feat_dict[col] for col in FEATURE_COLUMNS]], dtype=np.float64)
        raw_prob = float(predict_from_booster_str(state.model.booster_model_str, X)[0])
        outcome = evaluate_decision_policy(
            raw_prob,
            feat_dict,
            state.calibration,
            require_production_calibration=not state.allow_unapproved_test_bundle,
        )
        p_out = None if outcome.decision == "ABSTAIN" else outcome.p_bust
        return ReliabilityScoreResponse(
            decision=outcome.decision,
            decision_label=outcome.decision_label,
            p_bust=p_out,
            calibrated=outcome.calibrated,
            ood_detected=outcome.ood_detected,
            ood_reasons=outcome.ood_reasons,
            model_version=state.model.model_version,
            calibration_version=state.calibration.calibration_version,
            input_provenance_sha256=input_sha,
            abstain_reason=outcome.abstain_reason,
            safety_notice=outcome.safety_notice,
            correlation_id=correlation_id,
            state=outcome.decision,
            abstained=(outcome.decision == "ABSTAIN"),
            label=("No elevated bust signal" if outcome.decision == "TRUST" else outcome.decision_label),
            reason_codes=[outcome.abstain_reason] if outcome.abstain_reason else [],
            decision_timestamp_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        )

    # Phase 6 full RuntimeReliabilityEngine pathway
    from backend.app.services.reliability_orchestrator import build_phase7_provenance
    from backend.runtime.engine import RuntimeReliabilityEngine
    from backend.runtime.safeguards.artifact_integrity import ArtifactIntegrityOutcome

    rt_mode = "synthetic_test" if state.phase6_allow_synthetic_test else "production"
    integrity = state.phase6_integrity
    if integrity is None and state.load_error:
        integrity = ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH" if "failed" in state.load_error.lower() else "ARTIFACT_MISSING"],
            mismatch_details=[state.load_error],
        )

    p6_resp = RuntimeReliabilityEngine.evaluate(
        _request_to_phase6_dict(req, synthetic_mode=state.phase6_allow_synthetic_test),
        integrity_outcome=integrity,
        policy=state.phase6_policy,
        runtime_mode=rt_mode,  # type: ignore[arg-type]
        c4_approved_gate=settings.c4_approved and settings.c5_approved,
        allow_synthetic_test_policy=state.phase6_allow_test_policy,
        correlation_id=correlation_id,
    )

    provenance = build_phase7_provenance(
        p6_resp=p6_resp,
        settings=settings,
        resolved_case=None,
        policy=state.phase6_policy,
        integrity=integrity,
    )
    legacy_label = (
        APPROVED_TRUST_WORDING
        if p6_resp.state == "TRUST"
        else (APPROVED_CAUTION_WORDING if p6_resp.state == "CAUTION" else APPROVED_ABSTAIN_WORDING)
    )
    return ReliabilityScoreResponse(
        status="success",
        decision=p6_resp.state,
        decision_label=legacy_label,
        p_bust=p6_resp.p_bust,
        calibrated=not p6_resp.abstained and p6_resp.p_bust is not None,
        ood_detected=False,
        ood_reasons=[],
        model_version=p6_resp.model_version,
        calibration_version=p6_resp.calibrator_version,
        input_provenance_sha256=input_sha,
        abstain_reason=(
            state.load_error if (p6_resp.abstained and state.load_error) else (
                ", ".join(p6_resp.reason_codes) if p6_resp.abstained else None
            )
        ),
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


def build_readiness_status(settings: Settings, state: RuntimeArtifactState) -> ReliabilityReadinessResponse:
    """Report component-level calibrated scoring readiness without leaking paths or secrets."""
    from backend.app.repositories.case_repository import TrustedCaseRepository

    p6_bundle = state.phase6_integrity.bundle if (state.phase6_integrity and state.phase6_integrity.valid) else None
    model_ok = (state.model is not None) or (p6_bundle is not None)
    cal_ok = (state.calibration is not None) or (p6_bundle is not None)
    gates_ok = settings.c4_approved and settings.c5_approved
    policy_approved = (
        state.phase6_policy is not None and getattr(state.phase6_policy, "approval_status", "PROPOSED") == "APPROVED"
    )
    repo_ok = isinstance(state.case_repository, TrustedCaseRepository) and state.case_repository_error is None
    reg_cases = len(state.case_repository._cases) if repo_ok else 0

    ready = (
        model_ok
        and cal_ok
        and ((gates_ok and policy_approved) or state.allow_unapproved_test_bundle or (state.phase6_allow_synthetic_test and policy_approved))
    )

    if ready:
        reason = "Verified model, calibration, and policy artifacts loaded."
    elif state.case_repository_error:
        reason = state.case_repository_error
    elif state.load_error:
        reason = state.load_error
    elif not gates_ok:
        reason = "C4 and/or C5 gates OPEN; runtime scoring operates in FAIL_CLOSED_ABSTAIN mode."
    elif not policy_approved:
        reason = "Threshold policy PROPOSED/unapproved; runtime scoring operates in FAIL_CLOSED_ABSTAIN mode."
    else:
        reason = "Model or calibration artifact not loaded; operating in FAIL_CLOSED_ABSTAIN mode."

    m_ver = (
        state.model.model_version
        if state.model is not None
        else (p6_bundle.model_artifact.model_version if p6_bundle else None)
    )
    c_ver = (
        state.calibration.calibration_version
        if state.calibration is not None
        else (p6_bundle.calibrator_artifact.calibration_version if p6_bundle else None)
    )

    return ReliabilityReadinessResponse(
        service_status="ready" if ready else "degraded_fail_closed_abstain",
        ready_for_calibrated_scoring=ready,
        c4_approved=settings.c4_approved,
        c5_approved=settings.c5_approved,
        model_loaded=model_ok,
        calibration_loaded=cal_ok,
        model_version=m_ver,
        calibration_version=c_ver,
        reason=reason,
        status="ready" if ready else "not_ready",
        api="healthy",
        case_repository="healthy" if repo_ok else "unavailable",
        model="ready" if model_ok else "unavailable",
        calibrator="ready" if cal_ok else "unavailable",
        threshold_policy=("approved" if policy_approved else ("not_approved" if state.phase6_policy else "unavailable")),
        scoring_ready=ready,
        registered_cases_count=reg_cases,
    )


def list_replay_cases(settings: Settings, state: RuntimeArtifactState) -> dict[str, Any]:
    """List registered replay cases, falling back to default synthetic demo case when unset."""
    from backend.app.repositories.case_repository import TrustedCaseRepository

    if isinstance(state.case_repository, TrustedCaseRepository) and state.case_repository._cases:
        ids = sorted(state.case_repository._cases.keys())
        return {"cases": ids, "count": len(ids), "source": "trusted_case_repository"}
    if settings.case_manifest_path is None:
        return {
            "cases": ["CASE-TEESTA-DEMO-001"],
            "count": 1,
            "source": "default_synthetic_demo",
        }
    return {"cases": [], "count": 0, "source": "trusted_case_repository"}


def build_contract_metadata() -> ContractMetadataResponse:
    """Return authoritative approved C1–C3 and safety wording contract metadata."""
    return ContractMetadataResponse(
        approved_c1={
            "status": "APPROVED_BY_PROJECT_OWNER",
            "option": "OPTION_A",
            "product": APPROVED_C1_PRODUCT,
            "years": [2000, 2019],
            "cycle_utc": 0,
            "members": list(APPROVED_C1_MEMBERS),
        },
        approved_c2={
            "status": "APPROVED_BY_PROJECT_OWNER",
            "option": "OPTION_A",
            "lead_days": list(APPROVED_C2_LEAD_DAYS),
            "temporal_matching": "03:00-03:00 UTC lossless",
        },
        approved_c3={
            "status": "APPROVED_BY_PROJECT_OWNER",
            "option": "OPTION_A",
            "domain": APPROVED_C3_DOMAIN,
            "reference_valid_cells": APPROVED_C3_VALID_CELLS,
            "resolution_deg": 0.25,
        },
        open_gates={
            "C4": "OPEN",
            "C5": "OPEN",
            "AUD-013": "UNRESOLVED",
        },
        approved_trust_wording=APPROVED_TRUST_WORDING,  # type: ignore[arg-type]
    )
