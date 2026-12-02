"""CASTGUARD Phase 3.5 — Lossless 03Z-03Z de-accumulation, spatial masking & governance redaction."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from backend.app.utils.redaction import REDACTED_PLACEHOLDER, redact_mapping
from backend.pipelines.contracts import APPROVED_IMD_SHAPE, ContractValidationError, DataQualitySummary
from backend.pipelines.validators import validate_and_clamp_quantization_diff, validate_lead_day

RESTRICTED_OBS_LOG_KEYS = frozenset({"obs_imd_mm", "raw_obs_grid", "imd_rainfall_array", "obs_mm"})


def required_segment_specs_for_lead(lead_day: int) -> list[dict[str, Any]]:
    """Return exact lossless 24-h 03:00-03:00 UTC segment instructions for approved Leads 1-9."""
    k = validate_lead_day(lead_day)
    s0 = 24 * (k - 1)
    return [
        {"op": "subtract_3h_from_6h", "sources": ((s0, s0 + 6), (s0, s0 + 3)), "out_step": (s0 + 3, s0 + 6)},
        {"op": "direct", "sources": ((s0 + 6, s0 + 12),), "out_step": (s0 + 6, s0 + 12)},
        {"op": "direct", "sources": ((s0 + 12, s0 + 18),), "out_step": (s0 + 12, s0 + 18)},
        {"op": "direct", "sources": ((s0 + 18, s0 + 24),), "out_step": (s0 + 18, s0 + 24)},
        {"op": "direct", "sources": ((s0 + 24, s0 + 27),), "out_step": (s0 + 24, s0 + 27)},
    ]


def deaccumulate_03utc_window(
    step_fields: Mapping[tuple[int, int], np.ndarray],
    lead_day: int,
    valid_mask_2d: np.ndarray | None = None,
) -> tuple[np.ndarray, DataQualitySummary]:
    """Losslessly accumulate 24-h forecast rainfall on exact 03:00-03:00 UTC steps."""
    specs = required_segment_specs_for_lead(lead_day)
    needed_keys = [src for spec in specs for src in spec["sources"]]
    missing = [key for key in needed_keys if key not in step_fields]
    if missing:
        raise ContractValidationError(f"MISSING_FORECAST_STEPS for lead_day={lead_day}: {missing}")

    base_shape = np.asarray(step_fields[needed_keys[0]]).shape
    total: np.ndarray | None = None
    first_clamp_dq: DataQualitySummary | None = None

    for spec in specs:
        if spec["op"] == "subtract_3h_from_6h":
            step_6h, step_3h = spec["sources"]
            arr6 = np.asarray(step_fields[step_6h], dtype=np.float64)
            arr3 = np.asarray(step_fields[step_3h], dtype=np.float64)
            if arr6.shape != base_shape or arr3.shape != base_shape:
                raise ContractValidationError(f"Inconsistent grid shapes in de-accumulation for lead_day={lead_day}.")
            seg_arr, first_clamp_dq = validate_and_clamp_quantization_diff(arr6 - arr3, valid_mask_2d=valid_mask_2d)
        else:
            src_step = spec["sources"][0]
            arr = np.asarray(step_fields[src_step], dtype=np.float64)
            if arr.shape != base_shape:
                raise ContractValidationError(f"Inconsistent grid shape at step {src_step}.")
            if np.any(np.isnan(arr)) or np.any(arr < 0.0):
                raise ContractValidationError(f"Invalid NaN or negative direct step accumulation at {src_step}.")
            seg_arr = arr
        total = seg_arr.copy() if total is None else (total + seg_arr)

    assert total is not None and first_clamp_dq is not None
    return total, first_clamp_dq


def extract_india_subgrid(
    gefs_global_2d: np.ndarray,
    gefs_lats_desc: np.ndarray,
    gefs_lons_asc: np.ndarray,
    imd_lats_asc: np.ndarray,
    imd_lons_asc: np.ndarray,
) -> np.ndarray:
    """Register global 0.25-deg GEFS array onto exact 129x135 Indian mainland lattice without interpolation."""
    arr = np.asarray(gefs_global_2d, dtype=np.float64)
    glats = np.asarray(gefs_lats_desc, dtype=np.float64)
    glons = np.asarray(gefs_lons_asc, dtype=np.float64)
    ilats = np.asarray(imd_lats_asc, dtype=np.float64)
    ilons = np.asarray(imd_lons_asc, dtype=np.float64)

    if arr.shape != (glats.shape[0], glons.shape[0]):
        raise ContractValidationError("GEFS 2D array shape does not match coordinate axes.")
    if (ilats.shape[0], ilons.shape[0]) != APPROVED_IMD_SHAPE:
        raise ContractValidationError(f"Expected IMD shape {APPROVED_IMD_SHAPE}, got {(ilats.shape[0], ilons.shape[0])}.")

    if glats.shape[0] >= 2 and glats[0] > glats[-1]:
        glats_asc = glats[::-1]
        arr_oriented = arr[::-1, :]
    else:
        glats_asc = glats
        arr_oriented = arr

    lat_idx = np.searchsorted(glats_asc, ilats)
    glons_wrapped = glons % 360.0
    lon_idx = np.searchsorted(glons_wrapped, ilons % 360.0)
    if np.any(lat_idx >= glats_asc.shape[0]) or np.any(lon_idx >= glons.shape[0]):
        raise ContractValidationError("IMD target coordinates fall outside GEFS global axis bounds.")

    max_lat_err = float(np.max(np.abs(glats_asc[lat_idx] - ilats)))
    max_lon_err = float(np.max(np.abs(glons_wrapped[lon_idx] - (ilons % 360.0))))
    if max_lat_err > 1e-6 or max_lon_err > 1e-6:
        raise ContractValidationError(
            f"Spatial lattice mismatch (zero interpolation allowed under C3): max_lat_err={max_lat_err}, max_lon_err={max_lon_err}"
        )
    return arr_oriented[np.ix_(lat_idx, lon_idx)]


def compare_spatial_mask_drift(reference_mask_2d: np.ndarray, candidate_mask_2d: np.ndarray) -> dict[str, Any]:
    """Compare two 129x135 validity masks for C3 multi-year mask-invariance auditing."""
    ref = np.asarray(reference_mask_2d, dtype=bool)
    cand = np.asarray(candidate_mask_2d, dtype=bool)
    if ref.shape != APPROVED_IMD_SHAPE or cand.shape != APPROVED_IMD_SHAPE:
        raise ContractValidationError("Mask comparison requires identical 129x135 shapes.")
    diff_cells = int(np.sum(ref != cand))
    return {
        "identical": diff_cells == 0,
        "changed_cells": diff_cells,
        "reference_valid_cells": int(np.sum(ref)),
        "candidate_valid_cells": int(np.sum(cand)),
    }


def sanitize_restricted_log_context(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Strip restricted IMD verification values and apply standard token redaction before logging."""
    cleaned = redact_mapping(payload)
    for key in list(cleaned.keys()):
        if key in RESTRICTED_OBS_LOG_KEYS:
            cleaned[key] = REDACTED_PLACEHOLDER
    return cleaned
