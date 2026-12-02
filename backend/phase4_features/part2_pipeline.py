"""CASTGUARD Phase 4.15 — Integrated Part 2 Feature Engineering Pipeline."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections import OrderedDict
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.phase4_features.cycle_stability import CycleStabilityResult, PriorCycleInput, compute_cycle_stability
from backend.phase4_features.data_quality import DataQualityAssessment, assess_forecast_data_quality
from backend.phase4_features.ensemble_agreement import compute_ensemble_agreement
from backend.phase4_features.ensemble_centre import compute_ensemble_centre
from backend.phase4_features.ensemble_spread import compute_ensemble_spread
from backend.phase4_features.feature_schema import (
    AUTHORITATIVE_FEATURE_SCHEMA,
    FEATURE_SCHEMA_VERSION,
    PHASE3_CAUSAL_V1_COLUMNS,
)
from backend.phase4_features.feature_validator import FeatureValidationReport, FeatureValidator
from backend.phase4_features.lead_time import compute_lead_time_features
from backend.phase4_features.leakage_guard import enforce_strict_causality
from backend.pipelines.causality import CausalFeatureVector
from backend.pipelines.contracts import APPROVED_C1_PRODUCT, ContractValidationError
from backend.pipelines.validators import expected_03utc_window


class Part2FeatureRequest(BaseModel):
    """Single-event/cell causally guarded input contract for Phase 4 Part 2."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=4, max_length=64)
    cell_index: int = Field(..., ge=0, lt=129 * 135)
    lat: float
    lon: float
    product: str = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int
    feature_available_utc: dt.datetime
    member_precip_mm: dict[str, Any]
    window_start_utc: dt.datetime | None = None
    window_end_utc: dt.datetime | None = None
    prior_cycle: PriorCycleInput | None = None
    reference_threshold_mm: float | None = None
    in_valid_mask: bool = True
    source_quality_ok: bool = True
    source_timestamps_utc: dict[str, dt.datetime] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Part2FeatureOutput(BaseModel):
    """Deterministic, validated feature vector, provenance & compatibility receipts."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    issue_time_utc: dt.datetime
    lead_day: int
    feature_schema_version: str = FEATURE_SCHEMA_VERSION
    features_ordered: dict[str, Any]
    quality_assessment: DataQualityAssessment
    validation_report: FeatureValidationReport
    output_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")

    def to_phase3_causal_v1(self) -> CausalFeatureVector:
        """Project validated Part 2 features onto strict Phase 3 causal_v1 inference schema."""
        if self.quality_assessment.feature_status != "COMPLETE":
            raise ContractValidationError(
                f"Cannot project incomplete/invalid feature status '{self.quality_assessment.feature_status}' to causal_v1."
            )
        payload = {col: self.features_ordered[col] for col in PHASE3_CAUSAL_V1_COLUMNS}
        return CausalFeatureVector(**payload)


class Phase4Part2Pipeline:
    """Orchestrates 4.7->4.8..4.14->4.15 cleanly without touching Phase 3 or Part 1."""

    def __init__(self) -> None:
        self._validator = FeatureValidator(AUTHORITATIVE_FEATURE_SCHEMA)

    def compute_features(self, request: Part2FeatureRequest) -> Part2FeatureOutput:
        """Execute strict causality, quality checks, parallel calculators & 4.15 validation."""
        # 1. Fail-closed causality & anti-leakage check (4.14)
        enforce_strict_causality(
            issue_time_utc=request.issue_time_utc,
            feature_available_utc=request.feature_available_utc,
            source_timestamps_utc=request.source_timestamps_utc,
            comparison_cycle_init_utc=request.prior_cycle.prior_cycle_init_utc if request.prior_cycle else None,
            comparison_cycle_available_utc=request.prior_cycle.prior_cycle_available_utc if request.prior_cycle else None,
            metadata_payload=request.metadata,
        )

        # 2. Data quality & missingness inspection (4.13)
        dq = assess_forecast_data_quality(
            request.member_precip_mm,
            product=request.product,
            issue_time_utc=request.issue_time_utc,
            lead_day=request.lead_day,
            lat=request.lat,
            lon=request.lon,
            window_start_utc=request.window_start_utc,
            window_end_utc=request.window_end_utc,
            in_valid_mask=request.in_valid_mask,
            source_quality_ok=request.source_quality_ok,
        )

        # 3. Lead-time validation & encoding (4.11)
        lead_res = compute_lead_time_features(lead_day=request.lead_day, issue_time_utc=request.issue_time_utc)

        # 4. Ensemble statistics (4.8, 4.9, 4.10) over valid members ONLY (zero imputation forbidden)
        centre = compute_ensemble_centre(dq.valid_members, min_valid_members=1)
        spread = compute_ensemble_spread(dq.valid_members, min_members_for_dispersion=2)
        agree = compute_ensemble_agreement(
            dq.valid_members,
            reference_threshold_mm=request.reference_threshold_mm,
        )

        # 5. Cycle stability (4.12)
        exp_w_start, exp_w_end = expected_03utc_window(request.issue_time_utc, request.lead_day)
        w_start = request.window_start_utc or exp_w_start
        w_end = request.window_end_utc or exp_w_end
        cycle: CycleStabilityResult = compute_cycle_stability(
            current_issue_time_utc=request.issue_time_utc,
            current_window_start_utc=w_start,
            current_window_end_utc=w_end,
            current_ens_mean_mm=centre.fcst_ens_mean_mm,
            prior_cycle=request.prior_cycle,
        )

        # 6. Assemble strict ordered feature dictionary matching 4.7 schema order
        raw_map: dict[str, Any] = {
            "lead_day": lead_res.lead_day,
            "lead_window_end_hour": lead_res.lead_window_end_hour,
            "fcst_c00_mm": centre.fcst_c00_mm,
            "fcst_ens_mean_mm": centre.fcst_ens_mean_mm,
            "fcst_ens_median_mm": centre.fcst_ens_median_mm,
            "fcst_ens_std_mm": spread.fcst_ens_std_mm,
            "fcst_ens_min_mm": spread.fcst_ens_min_mm,
            "fcst_ens_max_mm": spread.fcst_ens_max_mm,
            "fcst_ens_q25_mm": spread.fcst_ens_q25_mm,
            "fcst_ens_q75_mm": spread.fcst_ens_q75_mm,
            "fcst_ens_q90_mm": spread.fcst_ens_q90_mm,
            "fcst_ens_iqr_mm": spread.fcst_ens_iqr_mm,
            "fcst_ens_range_mm": spread.fcst_ens_range_mm,
            "fcst_pairwise_mad_mm": agree.fcst_pairwise_mad_mm,
            "fcst_cv_dimensionless": agree.fcst_cv_dimensionless,
            "fcst_dry_zero_agreement_frac": agree.fcst_dry_zero_agreement_frac,
            "fcst_ref_exceedance_frac": agree.fcst_ref_exceedance_frac,
            "cycle_comparison_available": cycle.cycle_comparison_available,
            "cycle_diff_mean_mm": cycle.cycle_diff_mean_mm,
            "cycle_abs_change_mean_mm": cycle.cycle_abs_change_mean_mm,
            "valid_member_count": dq.valid_member_count,
            "missing_member_count": dq.missing_member_count,
            "valid_member_fraction": dq.valid_member_fraction,
            "invalid_value_count": dq.invalid_value_count,
            "spatial_valid": dq.spatial_valid,
            "temporal_aligned": dq.temporal_aligned,
            "source_quality_ok": dq.source_quality_ok,
            "feature_status": dq.feature_status,
        }
        ordered = OrderedDict((name, raw_map[name]) for name in AUTHORITATIVE_FEATURE_SCHEMA.ordered_names)

        # 7. Final 4.15 validation
        val_report = self._validator.validate_feature_dict(ordered)
        digest = hashlib.sha256(
            json.dumps(
                {
                    "event_id": request.event_id,
                    "cell_index": request.cell_index,
                    "schema_version": FEATURE_SCHEMA_VERSION,
                    "features": ordered,
                },
                sort_keys=False,
            ).encode("utf-8")
        ).hexdigest()

        return Part2FeatureOutput(
            event_id=request.event_id,
            cell_index=request.cell_index,
            issue_time_utc=request.issue_time_utc,
            lead_day=request.lead_day,
            features_ordered=dict(ordered),
            quality_assessment=dq,
            validation_report=val_report,
            output_sha256=digest,
        )
