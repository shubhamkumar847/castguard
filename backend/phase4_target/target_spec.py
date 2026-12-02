"""CASTGUARD Phase 4.1 — Formal Computational Target Specification & Governance Gate."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C2_LEAD_DAYS,
    APPROVED_C3_DOMAIN,
    APPROVED_C3_RESOLUTION_DEG,
    BlockedDecisionError,
    ContractValidationError,
    compute_config_digest,
)
from backend.pipelines.labeling import BustTargetFormula
from backend.pipelines.validators import (
    validate_forecast_product_identity,
    validate_lead_day,
    validate_temporal_matching,
)

TARGET_SPEC_VERSION = "4.1_target_spec_v1"

TARGET_FORMULA_EQUATIONS: dict[BustTargetFormula, str] = {
    "T1": "Y_T1 = I(|F - O| > tau), symmetric magnitude exceedance in mm/day",
    "T2": "Y_T2 = I((O - F) > tau and O >= min_obs_floor), asymmetric underprediction exceedance in mm/day",
    "T3b": "Y_abs = I(|F - O| > tau), Y_under = I((O - F) > tau_under), dual-head physical exceedance in mm/day",
}


class TargetDefinitionSpec(BaseModel):
    """Formal, versioned Phase 4.1 target specification respecting C1–C4 boundaries."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    target_version: str = Field(default=TARGET_SPEC_VERSION, min_length=3, max_length=64)
    formula_id: BustTargetFormula
    c4_approved_by_owner: bool = False
    is_synthetic_non_production: bool = False
    forecast_product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    ensemble_members: tuple[str, ...] = APPROVED_C1_MEMBERS
    lead_days_allowed: tuple[int, int] = APPROVED_C2_LEAD_DAYS
    spatial_aggregation: Literal["cell_025deg_india_mainland"] = "cell_025deg_india_mainland"
    spatial_domain: Literal["indian_mainland"] = APPROVED_C3_DOMAIN
    spatial_resolution_deg: float = APPROVED_C3_RESOLUTION_DEG
    temporal_matching: Literal["03:00-03:00_UTC_lossless"] = "03:00-03:00_UTC_lossless"
    incomplete_obs_policy: Literal["exclude_with_reason_code"] = "exclude_with_reason_code"
    units: Literal["mm/day"] = "mm/day"
    event_level_semantics: str = (
        "Grid-cell binary bust outcome conditioned on (event_id, cell_index) with event-level aggregation "
        "computed across valid non-missing domain cells only."
    )
    provenance_source: str = "C4_GOVERNANCE_CONTRACT"

    @property
    def equation_description(self) -> str:
        return TARGET_FORMULA_EQUATIONS[self.formula_id]

    def digest(self) -> str:
        return compute_config_digest(self.model_dump(mode="json"))

    def assert_permitted(self) -> None:
        if not self.c4_approved_by_owner and not self.is_synthetic_non_production:
            raise BlockedDecisionError(
                "C4_OPEN: Production target execution in Stage 4.1 is blocked until Project Owner approves C4."
            )


class TargetInputValidationSummary(BaseModel):
    """Pre-computation Stage 4.1 input contract validation receipt."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    lat: float
    lon: float
    issue_time_utc: dt.datetime
    lead_day: int
    window_start_utc: dt.datetime
    window_end_utc: dt.datetime
    valid_target_inputs: bool = True


def validate_target_inputs(
    *,
    event_id: str,
    cell_index: int,
    lat: float,
    lon: float,
    product: str,
    members: tuple[str, ...] | list[str],
    issue_time_utc: dt.datetime,
    lead_day: int,
    window_start_utc: dt.datetime,
    window_end_utc: dt.datetime,
    spec: TargetDefinitionSpec,
) -> TargetInputValidationSummary:
    """Validate C1–C3 + 03Z-03Z matching and grid cell bounds prior to error/target calculation."""
    spec.assert_permitted()
    validate_forecast_product_identity(product, members, issue_time_utc)
    validate_lead_day(lead_day)
    w_start, w_end = validate_temporal_matching(issue_time_utc, lead_day, window_start_utc, window_end_utc)

    if not (0 <= cell_index < 129 * 135):
        raise ContractValidationError(f"cell_index={cell_index} out of bounds for 129x135 grid.")
    if not (6.5 <= lat <= 38.5) or not (66.5 <= lon <= 100.0):
        raise ContractValidationError(f"Coordinates ({lat}, {lon}) outside approved Indian mainland bounds.")

    lat_off = abs((lat - 6.5) / APPROVED_C3_RESOLUTION_DEG - round((lat - 6.5) / APPROVED_C3_RESOLUTION_DEG))
    lon_off = abs((lon - 66.5) / APPROVED_C3_RESOLUTION_DEG - round((lon - 66.5) / APPROVED_C3_RESOLUTION_DEG))
    if lat_off > 1e-6 or lon_off > 1e-6:
        raise ContractValidationError(f"Coordinates ({lat}, {lon}) deviate from exact 0.25-deg lattice.")

    return TargetInputValidationSummary(
        event_id=event_id,
        cell_index=cell_index,
        lat=lat,
        lon=lon,
        issue_time_utc=issue_time_utc,
        lead_day=lead_day,
        window_start_utc=w_start,
        window_end_utc=w_end,
    )


def select_target_metric_mm(
    *,
    spec: TargetDefinitionSpec,
    abs_error_mm: float,
    underprediction_excess_mm: float,
) -> tuple[float, float | None]:
    """Extract primary (and optional secondary T3b) physical error metric in mm/day per 4.1 spec."""
    spec.assert_permitted()
    if spec.formula_id == "T1":
        return abs_error_mm, None
    if spec.formula_id == "T2":
        return underprediction_excess_mm, None
    return abs_error_mm, underprediction_excess_mm


def target_contract_metadata(spec: TargetDefinitionSpec) -> dict[str, Any]:
    """Serializable provenance dictionary for Part 1 reports and handoff."""
    return {
        "target_version": spec.target_version,
        "formula_id": spec.formula_id,
        "equation": spec.equation_description,
        "c4_approved_by_owner": spec.c4_approved_by_owner,
        "is_synthetic_non_production": spec.is_synthetic_non_production,
        "units": spec.units,
        "spatial_aggregation": spec.spatial_aggregation,
        "temporal_matching": spec.temporal_matching,
        "incomplete_obs_policy": spec.incomplete_obs_policy,
        "config_digest": spec.digest(),
    }
