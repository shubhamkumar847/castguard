"""CASTGUARD Phase 6.4 — Feature Construction & Model Prediction Service."""

from __future__ import annotations

import datetime as dt
import math
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import Phase5SampleRecord
from backend.phase4_features.cycle_stability import PriorCycleInput
from backend.phase4_features.part2_pipeline import Part2FeatureRequest, Phase4Part2Pipeline
from backend.pipelines.contracts import APPROVED_C1_PRODUCT
from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest
from backend.runtime.safeguards.artifact_integrity import VerifiedRuntimeBundle

PREDICTION_SERVICE_VERSION = "6.4_prediction_service_v1"


class RawPredictionOutcome(BaseModel):
    """Structured result of runtime Phase 4 feature construction + LightGBM execution."""

    model_config = ConfigDict(extra="forbid")

    service_version: str = PREDICTION_SERVICE_VERSION
    success: bool
    raw_prob: float | None = None
    features_ordered: dict[str, Any] = Field(default_factory=dict)
    feature_status: str | None = None
    reason_codes: list[str] = Field(default_factory=list)
    error_detail: str | None = None


def construct_runtime_features(request: RuntimeEvaluationRequest) -> tuple[dict[str, Any], str]:
    """Build exact Phase 4.7 ordered feature dict using Phase4Part2Pipeline (causally guarded)."""
    prior_input: PriorCycleInput | None = None
    if request.prior_cycle_issue_time_utc is not None and request.prior_cycle_member_precip_mm is not None:
        prior_input = PriorCycleInput(
            prior_issue_time_utc=request.prior_cycle_issue_time_utc,
            member_precip_mm=request.prior_cycle_member_precip_mm,
        )

    p2_req = Part2FeatureRequest(
        event_id=request.request_id or f"RT_{request.issue_time_utc.strftime('%Y%m%d%H')}_L{request.lead_day}",
        cell_index=request.cell_index,
        lat=request.lat,
        lon=request.lon,
        product=APPROVED_C1_PRODUCT,
        issue_time_utc=request.issue_time_utc,
        lead_day=request.lead_day,
        feature_available_utc=request.feature_available_utc,
        member_precip_mm=dict(request.member_precip_mm),
        window_start_utc=request.valid_window_start_utc,
        window_end_utc=request.valid_window_end_utc,
        prior_cycle=prior_input,
        in_valid_mask=request.in_valid_cell_mask,
        source_quality_ok=True,
    )
    out = Phase4Part2Pipeline().compute_features(p2_req)
    return dict(out.features_ordered), str(out.quality_assessment.feature_status)


def run_raw_model_prediction(
    request: RuntimeEvaluationRequest,
    bundle: VerifiedRuntimeBundle,
    *,
    predictor_fn=None,
) -> RawPredictionOutcome:
    """Construct features & execute Phase 5 LightGBM predictor strictly without refitting."""
    try:
        features_ordered, feat_status = construct_runtime_features(request)
        sample = Phase5SampleRecord(
            event_id=request.request_id or f"RT_{request.issue_time_utc.strftime('%Y%m%d%H')}_L{request.lead_day}",
            cell_index=request.cell_index,
            issue_time_utc=request.issue_time_utc.astimezone(dt.timezone.utc),
            lead_day=request.lead_day,
            target_version=bundle.model_artifact.target_version,
            label_version=bundle.model_artifact.label_version,
            features_ordered=features_ordered,
            y_bust=None,
        )
        fn = predictor_fn or LightGBMTrainer.predict_proba
        raw_arr = fn(bundle.model_artifact, [sample])
        raw_val = float(raw_arr[0])
    except Exception as exc:
        return RawPredictionOutcome(
            success=False,
            reason_codes=["MODEL_EXECUTION_ERROR"],
            error_detail=f"Model execution failed: {type(exc).__name__}",
        )

    if not math.isfinite(raw_val):
        return RawPredictionOutcome(
            success=False,
            features_ordered=features_ordered,
            feature_status=feat_status,
            reason_codes=["PREDICTION_NON_FINITE"],
            error_detail=f"Model output non-finite value ({raw_val}).",
        )
    if raw_val < 0.0 or raw_val > 1.0:
        return RawPredictionOutcome(
            success=False,
            features_ordered=features_ordered,
            feature_status=feat_status,
            reason_codes=["PREDICTION_OUT_OF_RANGE"],
            error_detail=f"Model output {raw_val} outside [0.0, 1.0].",
        )

    return RawPredictionOutcome(
        success=True,
        raw_prob=raw_val,
        features_ordered=features_ordered,
        feature_status=feat_status,
    )
