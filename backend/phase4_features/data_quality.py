"""CASTGUARD Phase 4.13 — Explicit Missingness & Data-Quality Feature Controls."""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C3_RESOLUTION_DEG,
    ContractValidationError,
)
from backend.pipelines.validators import (
    validate_forecast_product_identity,
    validate_lead_day,
    validate_temporal_matching,
)


class DataQualityAssessment(BaseModel):
    """Explicit separation of missing, invalid, spatial, temporal, and source statuses."""

    model_config = ConfigDict(extra="forbid")

    valid_members: dict[str, float]
    missing_members: list[str]
    invalid_members: dict[str, str]
    valid_member_count: int
    missing_member_count: int
    valid_member_fraction: float
    invalid_value_count: int
    spatial_valid: bool
    temporal_aligned: bool
    source_quality_ok: bool
    feature_status: Literal["COMPLETE", "PARTIAL", "INVALID"]
    reasons: list[str]


def assess_forecast_data_quality(
    raw_members: Mapping[str, Any],
    *,
    product: str = APPROVED_C1_PRODUCT,
    issue_time_utc: dt.datetime,
    lead_day: int,
    lat: float,
    lon: float,
    window_start_utc: dt.datetime | None = None,
    window_end_utc: dt.datetime | None = None,
    in_valid_mask: bool = True,
    source_quality_ok: bool = True,
) -> DataQualityAssessment:
    """Inspect member values & scope without substituting zero for missing/invalid entries."""
    unknown_members = sorted(set(raw_members.keys()) - set(APPROVED_C1_MEMBERS))
    if unknown_members:
        raise ContractValidationError(
            f"UNAPPROVED_ENSEMBLE_MEMBERS: unsupported C1 members present: {unknown_members}."
        )

    reasons: list[str] = []
    # Check product & 00Z cycle on full approved member tuple so missing-member state stays inspectable
    try:
        validate_forecast_product_identity(product, APPROVED_C1_MEMBERS, issue_time_utc)
    except ContractValidationError as exc:
        raise ContractValidationError(f"Forecast product/cycle invalid: {exc}") from exc

    temporal_ok = True
    try:
        validate_lead_day(lead_day)
        if window_start_utc is not None and window_end_utc is not None:
            validate_temporal_matching(issue_time_utc, lead_day, window_start_utc, window_end_utc)
    except ContractValidationError as exc:
        temporal_ok = False
        reasons.append(f"TEMPORAL_ALIGNMENT_INVALID:{exc}")

    # Spatial lattice check (without failing hard so spatial_valid flag can report False explicitly)
    lat_in_box = 6.5 <= float(lat) <= 38.5
    lon_in_box = 66.5 <= float(lon) <= 100.0
    lat_on_grid = abs((float(lat) - 6.5) / APPROVED_C3_RESOLUTION_DEG - round((float(lat) - 6.5) / APPROVED_C3_RESOLUTION_DEG)) <= 1e-6
    lon_on_grid = abs((float(lon) - 66.5) / APPROVED_C3_RESOLUTION_DEG - round((float(lon) - 66.5) / APPROVED_C3_RESOLUTION_DEG)) <= 1e-6
    spatial_ok = bool(in_valid_mask and lat_in_box and lon_in_box and lat_on_grid and lon_on_grid)
    if not spatial_ok:
        reasons.append("SPATIAL_INVALID_OR_MASKED")

    if not source_quality_ok:
        reasons.append("SOURCE_QUALITY_NOT_OK")

    valid: dict[str, float] = {}
    missing: list[str] = []
    invalid: dict[str, str] = {}

    for m in APPROVED_C1_MEMBERS:
        if m not in raw_members or raw_members[m] is None:
            missing.append(m)
            continue
        raw_val = raw_members[m]
        if isinstance(raw_val, bool):
            invalid[m] = "bool_not_allowed"
            continue
        try:
            fval = float(raw_val)
        except (TypeError, ValueError):
            invalid[m] = "non_numeric"
            continue
        if not math.isfinite(fval):
            invalid[m] = "non_finite"
            continue
        if fval < 0.0:
            invalid[m] = "negative_precip"
            continue
        valid[m] = fval

    if missing:
        reasons.append(f"MISSING_MEMBERS:{','.join(missing)}")
    if invalid:
        reasons.append(f"INVALID_MEMBER_VALUES:{','.join(sorted(invalid.keys()))}")

    v_cnt = len(valid)
    m_cnt = len(missing)
    inv_cnt = len(invalid)
    v_frac = float(v_cnt / len(APPROVED_C1_MEMBERS))

    if inv_cnt > 0 or not spatial_ok or not temporal_ok or not source_quality_ok or v_cnt == 0:
        status: Literal["COMPLETE", "PARTIAL", "INVALID"] = "INVALID"
    elif m_cnt > 0:
        status = "PARTIAL"
    else:
        status = "COMPLETE"

    return DataQualityAssessment(
        valid_members=valid,
        missing_members=missing,
        invalid_members=invalid,
        valid_member_count=v_cnt,
        missing_member_count=m_cnt,
        valid_member_fraction=v_frac,
        invalid_value_count=inv_cnt,
        spatial_valid=spatial_ok,
        temporal_aligned=temporal_ok,
        source_quality_ok=source_quality_ok,
        feature_status=status,
        reasons=reasons,
    )
