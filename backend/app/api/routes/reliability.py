"""Runtime forecast reliability scoring, readiness, and metadata contract endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from backend.app.api.routes.health import get_active_settings
from backend.app.core.config import Settings
from backend.app.core.security import (
    AuthPrincipal,
    READER_OR_SCORER_ROLES,
    SCORER_ONLY_ROLES,
    require_roles,
)
from backend.app.schemas.common import ErrorResponse
from backend.app.schemas.reliability import (
    AreaErrorV21ScoreRequest,
    CaseReplayScoreRequest,
    ContractMetadataResponse,
    ReliabilityReadinessResponse,
    ReliabilityScoreRequest,
    ReliabilityScoreResponse,
)
from backend.app.services.data_ml_service import (
    build_data_ml_status,
    score_area_error_v21,
    score_phase5_synthetic_preview,
)
from backend.app.services.reliability_service import (
    RuntimeArtifactState,
    build_contract_metadata,
    build_readiness_status,
    list_replay_cases,
    load_runtime_artifacts,
    score_reliability,
)

router = APIRouter()


def get_artifact_state(
    request: Request,
    settings: Settings = Depends(get_active_settings),
) -> RuntimeArtifactState:
    """Resolve app-scoped verified ML/calibration artifacts with fail-closed fallback."""
    state = getattr(request.app.state, "artifact_state", None)
    if isinstance(state, RuntimeArtifactState):
        return state
    resolved = load_runtime_artifacts(settings)
    request.app.state.artifact_state = resolved
    return resolved


@router.post(
    "/reliability/score",
    response_model=ReliabilityScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Forecast Reliability (P(BUST))",
    description=(
        "Validate causal forecast inputs and score forecast bust reliability "
        "(TRUST / CAUTION / ABSTAIN). Fails closed to ABSTAIN when model or "
        "calibration artifacts are unavailable or inputs are out-of-distribution."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Malformed JSON request payload."},
        401: {"model": ErrorResponse, "description": "Authentication credentials missing or invalid."},
        403: {"model": ErrorResponse, "description": "Caller lacks required scorer role."},
        404: {"model": ErrorResponse, "description": "Unknown trusted replay case identifier."},
        422: {"model": ErrorResponse, "description": "Schema, case ID format, or causality validation failure."},
        503: {"model": ErrorResponse, "description": "Case repository integrity or required artifact dependency unavailable."},
        500: {"model": ErrorResponse, "description": "Unexpected internal error."},
    },
)
def post_reliability_score(
    payload: CaseReplayScoreRequest | ReliabilityScoreRequest,
    request: Request,
    settings: Settings = Depends(get_active_settings),
    state: RuntimeArtifactState = Depends(get_artifact_state),
    _principal: AuthPrincipal = Depends(require_roles(*SCORER_ONLY_ROLES)),
) -> ReliabilityScoreResponse:
    """Compute causal forecast bust probability & TRUST/CAUTION/ABSTAIN policy."""
    cid = getattr(request.state, "correlation_id", None)
    return score_reliability(payload, settings, state, correlation_id=cid)


@router.get(
    "/reliability/readiness",
    response_model=ReliabilityReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Scoring Engine Readiness & Gate Status",
    description="Report whether calibrated C4/C5 artifacts are active or fail-closed ABSTAIN fallback applies.",
)
def read_reliability_readiness(
    settings: Settings = Depends(get_active_settings),
    state: RuntimeArtifactState = Depends(get_artifact_state),
    _principal: AuthPrincipal = Depends(require_roles(*READER_OR_SCORER_ROLES)),
) -> ReliabilityReadinessResponse:
    """Return runtime artifact and C4/C5 readiness telemetry."""
    return build_readiness_status(settings, state)


@router.get(
    "/cases",
    status_code=status.HTTP_200_OK,
    summary="List Replay Cases",
    description="Return registered replay case identifiers or default synthetic demo check ID.",
)
def read_cases(
    settings: Settings = Depends(get_active_settings),
    state: RuntimeArtifactState = Depends(get_artifact_state),
    _principal: AuthPrincipal = Depends(require_roles(*READER_OR_SCORER_ROLES)),
) -> dict[str, object]:
    """Return deterministic case listing for frontend inspection selector."""
    return list_replay_cases(settings, state)


@router.get(
    "/metadata/contract",
    response_model=ContractMetadataResponse,
    status_code=status.HTTP_200_OK,
    summary="CASTGUARD Approved Scientific Contract Metadata",
    description="Expose approved C1/C2/C3 bounds, open C4/C5 gates, and safety semantics.",
)
def read_metadata_contract(
    _principal: AuthPrincipal = Depends(require_roles(*READER_OR_SCORER_ROLES)),
) -> ContractMetadataResponse:
    """Return immutable scientific & safety boundary contract metadata."""
    return build_contract_metadata()


@router.get(
    "/metadata/data-ml-status",
    status_code=status.HTTP_200_OK,
    summary="Live Data & ML Pipeline Connection Status",
    description=(
        "Report tracked Data V1/V2 provenance, Exploratory ML benchmarks, local v2.1 pickle status, "
        "and Phase 5 synthetic LightGBM + Isotonic bundle verification."
    ),
)
def read_data_ml_status(
    _principal: AuthPrincipal = Depends(require_roles(*READER_OR_SCORER_ROLES)),
) -> dict[str, object]:
    """Return integrated Data and ML layer telemetry for Frontend & audit views."""
    return build_data_ml_status()


@router.post(
    "/ml/area-error-v21",
    status_code=status.HTTP_200_OK,
    summary="Research-Only Area Error v2.1 Bridge (Fail-Closed ABSTAIN when .pkl Missing)",
    description=(
        "Invoke Parinidhi's causal v2.1 AreaErrorEstimatorV21 continuous abs_error_mm/CQR wrapper "
        "when local gitignored model artifact exists; fails closed to ABSTAIN otherwise. Never emits P(BUST)."
    ),
)
def post_area_error_v21(
    payload: AreaErrorV21ScoreRequest,
    _principal: AuthPrincipal = Depends(require_roles(*SCORER_ONLY_ROLES)),
) -> dict[str, object]:
    """Run causal v2.1 research-only inference or fail closed when artifact is absent."""
    return score_area_error_v21(payload)


@router.post(
    "/ml/synthetic-preview",
    response_model=ReliabilityScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Synthetic-Only Phase 5 LightGBM + Isotonic Reliability Preview",
    description=(
        "Execute SHA-256-verified Phase 5 synthetic LightGBM + Isotonic bundle explicitly marked "
        "is_synthetic_non_production=true while C4/C5 remain OPEN."
    ),
)
def post_synthetic_preview(
    payload: ReliabilityScoreRequest,
    request: Request,
    settings: Settings = Depends(get_active_settings),
    _principal: AuthPrincipal = Depends(require_roles(*SCORER_ONLY_ROLES)),
) -> ReliabilityScoreResponse:
    """Score synthetic LightGBM + Isotonic preview without altering fail-closed /reliability/score."""
    cid = getattr(request.state, "correlation_id", None)
    return score_phase5_synthetic_preview(payload, settings, correlation_id=cid)
