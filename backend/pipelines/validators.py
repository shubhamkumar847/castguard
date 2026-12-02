"""CASTGUARD Phase 3.2 — Scope (`C1–C3`), temporal matching, causality & DQ validators."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import numpy as np

from backend.pipelines.contracts import (
    APPROVED_C1_CYCLE_UTC,
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C1_YEARS,
    APPROVED_C2_LEAD_DAYS,
    APPROVED_C3_RESOLUTION_DEG,
    APPROVED_C3_VALID_CELLS,
    APPROVED_IMD_SHAPE,
    QUANTIZATION_TOLERANCE_MM,
    ContractValidationError,
    DataQualitySummary,
)

FORBIDDEN_FUTURE_OR_TARGET_FIELDS = frozenset(
    {
        "obs_imd_mm",
        "obs_mm",
        "observed_rainfall_mm",
        "verification_obs",
        "fcst_error_mean_minus_obs_mm",
        "abs_error_mean_mm",
        "signed_error_mm",
        "y_bust",
        "bust_label",
        "future_fcst_mm",
        "future_obs_mm",
    }
)


def _ensure_utc(ts: dt.datetime, label: str) -> dt.datetime:
    if ts.tzinfo is None:
        raise ContractValidationError(f"{label} must be timezone-aware UTC.")
    return ts.astimezone(dt.timezone.utc)


def validate_forecast_product_identity(
    product: str,
    members: Sequence[str],
    issue_time_utc: dt.datetime,
) -> dt.datetime:
    """Enforce C1 Option A: GEFSv12_reforecast, 2000-2019, 00 UTC, 5 core members."""
    if product != APPROVED_C1_PRODUCT:
        raise ContractValidationError(
            f"Unsupported forecast product '{product}'. Only approved C1 Option A '{APPROVED_C1_PRODUCT}' is valid."
        )
    utc_ts = _ensure_utc(issue_time_utc, "issue_time_utc")
    min_yr, max_yr = APPROVED_C1_YEARS
    if not (min_yr <= utc_ts.year <= max_yr):
        raise ContractValidationError(
            f"Issue year {utc_ts.year} outside approved C1 Option A Reforecast range {min_yr}-{max_yr}."
        )
    if utc_ts.hour != APPROVED_C1_CYCLE_UTC or utc_ts.minute != 0 or utc_ts.second != 0:
        raise ContractValidationError(
            f"Unsupported non-00Z cycle '{utc_ts.isoformat()}'. Approved C1 baseline permits 00:00:00 UTC only."
        )
    normalized = tuple(str(m).strip() for m in members)
    if normalized != APPROVED_C1_MEMBERS and tuple(sorted(normalized)) != APPROVED_C1_MEMBERS:
        raise ContractValidationError(
            f"Ensemble integrity violation: got members {normalized}, expected exact 5-member C1 core {APPROVED_C1_MEMBERS}."
        )
    return utc_ts


def validate_lead_day(lead_day: int) -> int:
    """Enforce C2 Option A: strictly Lead Days 1-9 (reject Lead <= 0 and Leads >= 10)."""
    min_lead, max_lead = APPROVED_C2_LEAD_DAYS
    if not isinstance(lead_day, int) or isinstance(lead_day, bool):
        raise ContractValidationError(f"lead_day must be integer, got {type(lead_day).__name__}.")
    if lead_day <= 0:
        raise ContractValidationError(
            f"NON_CAUSAL_PRE_ISSUE_WINDOW: lead_day={lead_day} overlaps prior to t0."
        )
    if lead_day > max_lead:
        raise ContractValidationError(
            f"OUT_OF_SCOPE_HORIZON: lead_day={lead_day} exceeds approved C2 Option A cap (Days {min_lead}-{max_lead})."
        )
    return lead_day


def expected_03utc_window(issue_time_utc: dt.datetime, lead_day: int) -> tuple[dt.datetime, dt.datetime]:
    """Compute exact lossless [03:00 UTC D+k-1, 03:00 UTC D+k) window for approved C1+C2."""
    t0 = _ensure_utc(issue_time_utc, "issue_time_utc")
    k = validate_lead_day(lead_day)
    if t0.hour != 0 or t0.minute != 0 or t0.second != 0:
        raise ContractValidationError("Exact 03:00-03:00 UTC offset rule requires 00:00:00 UTC cycle.")
    start_h = 24 * k - 21
    end_h = 24 * k + 3
    return t0 + dt.timedelta(hours=start_h), t0 + dt.timedelta(hours=end_h)


def validate_temporal_matching(
    issue_time_utc: dt.datetime,
    lead_day: int,
    window_start_utc: dt.datetime,
    window_end_utc: dt.datetime,
) -> tuple[dt.datetime, dt.datetime]:
    """Enforce lossless 03:00-03:00 UTC window boundaries without interpolation or shifts."""
    exp_start, exp_end = expected_03utc_window(issue_time_utc, lead_day)
    act_start = _ensure_utc(window_start_utc, "window_start_utc")
    act_end = _ensure_utc(window_end_utc, "window_end_utc")
    if act_start != exp_start or act_end != exp_end:
        raise ContractValidationError(
            f"Temporal mismatch for lead_day={lead_day}: expected [{exp_start.isoformat()}, {exp_end.isoformat()}), "
            f"got [{act_start.isoformat()}, {act_end.isoformat()})."
        )
    if act_start < _ensure_utc(issue_time_utc, "issue_time_utc"):
        raise ContractValidationError("Causal violation: valid window begins before issue_time_utc.")
    return act_start, act_end


def validate_spatial_grid_metadata(
    lats_asc: np.ndarray,
    lons_asc: np.ndarray,
    valid_mask_2d: np.ndarray | None = None,
    *,
    require_exact_reference_valid_count: bool = False,
) -> dict[str, Any]:
    """Validate C3 Option A 0.25-deg Indian mainland lattice (129x135) without assuming full non-missingness."""
    lats = np.asarray(lats_asc, dtype=np.float64)
    lons = np.asarray(lons_asc, dtype=np.float64)
    if lats.ndim != 1 or lons.ndim != 1:
        raise ContractValidationError("Latitude and longitude arrays must be 1D.")
    if (lats.shape[0], lons.shape[0]) != APPROVED_IMD_SHAPE:
        raise ContractValidationError(
            f"Spatial shape mismatch: expected {APPROVED_IMD_SHAPE}, got {(lats.shape[0], lons.shape[0])}."
        )
    expected_lats = np.round(6.5 + np.arange(APPROVED_IMD_SHAPE[0], dtype=np.float64) * APPROVED_C3_RESOLUTION_DEG, 6)
    expected_lons = np.round(66.5 + np.arange(APPROVED_IMD_SHAPE[1], dtype=np.float64) * APPROVED_C3_RESOLUTION_DEG, 6)
    if np.max(np.abs(lats - expected_lats)) > 1e-6 or np.max(np.abs(lons - expected_lons)) > 1e-6:
        raise ContractValidationError("Coordinate lattice deviates from approved 0.25-deg Indian mainland grid.")

    valid_count = None
    masked_count = None
    if valid_mask_2d is not None:
        mask = np.asarray(valid_mask_2d, dtype=bool)
        if mask.shape != APPROVED_IMD_SHAPE:
            raise ContractValidationError(
                f"Mask shape mismatch: expected {APPROVED_IMD_SHAPE}, got {mask.shape}."
            )
        valid_count = int(np.sum(mask))
        masked_count = int(mask.size - valid_count)
        if valid_count == 0:
            raise ContractValidationError("Spatial mask contains 0 valid Indian mainland cells.")
        if require_exact_reference_valid_count and valid_count != APPROVED_C3_VALID_CELLS:
            raise ContractValidationError(
                f"Valid cell count drift: expected {APPROVED_C3_VALID_CELLS}, observed {valid_count}."
            )
    return {
        "shape": APPROVED_IMD_SHAPE,
        "resolution_deg": APPROVED_C3_RESOLUTION_DEG,
        "valid_cells": valid_count,
        "masked_cells": masked_count,
    }


def validate_issue_time_causality(
    issue_time_utc: dt.datetime,
    feature_timestamps_utc: Mapping[str, dt.datetime] | None = None,
    feature_names: Iterable[str] = (),
) -> None:
    """Enforce t_avail <= t0 across all inference inputs and reject observation/target leakage fields."""
    t0 = _ensure_utc(issue_time_utc, "issue_time_utc")
    bad_names = [name for name in feature_names if name in FORBIDDEN_FUTURE_OR_TARGET_FIELDS]
    if bad_names:
        raise ContractValidationError(
            f"ISSUE_TIME_CAUSALITY_LEAKAGE: forbidden verification/future columns present: {sorted(bad_names)}"
        )
    if feature_timestamps_utc:
        for fname, avail_ts in feature_timestamps_utc.items():
            if fname in FORBIDDEN_FUTURE_OR_TARGET_FIELDS:
                raise ContractValidationError(
                    f"ISSUE_TIME_CAUSALITY_LEAKAGE: forbidden column '{fname}' supplied at inference time."
                )
            t_avail = _ensure_utc(avail_ts, f"feature_timestamps_utc[{fname}]")
            if t_avail > t0:
                raise ContractValidationError(
                    f"ISSUE_TIME_CAUSALITY_VIOLATION: feature '{fname}' available at {t_avail.isoformat()} > t0 {t0.isoformat()}."
                )


def validate_and_clamp_quantization_diff(
    diff_values: np.ndarray,
    valid_mask_2d: np.ndarray | None = None,
) -> tuple[np.ndarray, DataQualitySummary]:
    """Clamp minor GRIB2 packing diffs in [-0.15, 0) mm and fail cleanly below tolerance or on NaNs."""
    arr = np.asarray(diff_values, dtype=np.float64)
    if np.any(np.isnan(arr)):
        nan_cnt = int(np.sum(np.isnan(arr)))
        raise ContractValidationError(f"Forecast array contains {nan_cnt} NaN value(s).")
    if valid_mask_2d is not None:
        mask = np.asarray(valid_mask_2d, dtype=bool)
        if mask.shape != arr.shape:
            raise ContractValidationError(f"Mask shape {mask.shape} does not match field shape {arr.shape}.")
        eval_vals = arr[mask]
        masked_excluded = int(arr.size - eval_vals.size)
    else:
        eval_vals = arr.ravel()
        masked_excluded = 0

    min_val = float(np.min(eval_vals)) if eval_vals.size else 0.0
    if min_val < QUANTIZATION_TOLERANCE_MM:
        raise ContractValidationError(
            f"EXCESSIVE_NEGATIVE_ACCUMULATION: min diff {min_val:.6f} mm < tolerance {QUANTIZATION_TOLERANCE_MM} mm."
        )
    clamp_mask = arr < 0.0
    eval_clamp_cnt = int(np.sum(eval_vals < 0.0))
    clamped = np.where(clamp_mask, 0.0, arr)
    flags = ["GRIB2_QUANTIZATION_CLAMP_APPLIED"] if eval_clamp_cnt > 0 else []
    dq = DataQualitySummary(
        valid_cells_evaluated=int(eval_vals.size),
        nan_count=0,
        negative_after_clamp_count=0,
        quantization_clamp_count=eval_clamp_cnt,
        min_preclamp_diff_mm=min_val,
        masked_cells_excluded=masked_excluded,
        flags=flags,
    )
    return clamped, dq
