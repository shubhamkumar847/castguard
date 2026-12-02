"""Runtime forecast reliability scoring, readiness, and metadata contract endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from backend.app.api.routes.health import get_active_settings
from backend.app.core.config import Settings
from backend.app.schemas.common import ErrorResponse
from backend.app.schemas.reliability import (
    CaseReplayScoreRequest,
    ContractMetadataResponse,
    ReliabilityReadinessResponse,
    ReliabilityScoreRequest,
    ReliabilityScoreResponse,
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
def read_metadata_contract() -> ContractMetadataResponse:
    """Return immutable scientific & safety boundary contract metadata."""
    return build_contract_metadata()
