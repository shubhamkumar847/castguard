"""CASTGUARD Phase 4.12 — Causally Valid Forecast Cycle Stability Features."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict

from backend.phase4_features.leakage_guard import enforce_strict_causality
from backend.pipelines.contracts import APPROVED_C1_MEMBERS, ContractValidationError


class PriorCycleInput(BaseModel):
    """Earlier forecast cycle payload with mandatory explicit issue & availability timestamps."""

    model_config = ConfigDict(extra="forbid")

    prior_cycle_init_utc: dt.datetime | None
    prior_cycle_available_utc: dt.datetime | None
    prior_valid_window_start_utc: dt.datetime
    prior_valid_window_end_utc: dt.datetime
    prior_member_precip_mm: dict[str, float]


class CycleStabilityResult(BaseModel):
    """Cycle-to-cycle change outputs distinguishing unavailable cycles from zero diff."""

    model_config = ConfigDict(extra="forbid")

    cycle_comparison_available: bool
    cycle_diff_mean_mm: float | None
    cycle_abs_change_mean_mm: float | None
    prior_cycle_init_utc: dt.datetime | None = None
    status_reason: str


def compute_cycle_stability(
    *,
    current_issue_time_utc: dt.datetime,
    current_window_start_utc: dt.datetime,
    current_window_end_utc: dt.datetime,
    current_ens_mean_mm: float | None,
    prior_cycle: PriorCycleInput | None = None,
) -> CycleStabilityResult:
    """Compare against an earlier forecast cycle ONLY if available <= t0 and window-aligned."""
    if prior_cycle is None:
        return CycleStabilityResult(
            cycle_comparison_available=False,
            cycle_diff_mean_mm=None,
            cycle_abs_change_mean_mm=None,
            status_reason="PRIOR_CYCLE_NOT_AVAILABLE",
        )

    enforce_strict_causality(
        issue_time_utc=current_issue_time_utc,
        feature_available_utc=current_issue_time_utc,
        comparison_cycle_init_utc=prior_cycle.prior_cycle_init_utc,
        comparison_cycle_available_utc=prior_cycle.prior_cycle_available_utc,
    )

    p_start = prior_cycle.prior_valid_window_start_utc.astimezone(dt.timezone.utc)
    p_end = prior_cycle.prior_valid_window_end_utc.astimezone(dt.timezone.utc)
    c_start = current_window_start_utc.astimezone(dt.timezone.utc)
    c_end = current_window_end_utc.astimezone(dt.timezone.utc)
    if p_start != c_start or p_end != c_end:
        raise ContractValidationError(
            f"CYCLE_WINDOW_ALIGNMENT_MISMATCH: prior [{p_start.isoformat()}, {p_end.isoformat()}) != "
            f"current [{c_start.isoformat()}, {c_end.isoformat()})."
        )

    extra = sorted(set(prior_cycle.prior_member_precip_mm.keys()) - set(APPROVED_C1_MEMBERS))
    if extra or len(prior_cycle.prior_member_precip_mm) != len(APPROVED_C1_MEMBERS):
        raise ContractValidationError("Prior cycle must provide exact 5 approved C1 members.")

    prior_vals = np.array([float(prior_cycle.prior_member_precip_mm[m]) for m in APPROVED_C1_MEMBERS], dtype=np.float64)
    if np.any(~np.isfinite(prior_vals)) or np.any(prior_vals < 0.0):
        raise ContractValidationError("Invalid non-finite or negative precipitation in prior cycle.")

    if current_ens_mean_mm is None:
        return CycleStabilityResult(
            cycle_comparison_available=False,
            cycle_diff_mean_mm=None,
            cycle_abs_change_mean_mm=None,
            prior_cycle_init_utc=prior_cycle.prior_cycle_init_utc,
            status_reason="CURRENT_ENSEMBLE_MEAN_UNAVAILABLE",
        )

    prior_mean = float(np.mean(prior_vals))
    diff_mm = float(current_ens_mean_mm - prior_mean)
    return CycleStabilityResult(
        cycle_comparison_available=True,
        cycle_diff_mean_mm=diff_mm,
        cycle_abs_change_mean_mm=abs(diff_mm),
        prior_cycle_init_utc=prior_cycle.prior_cycle_init_utc,
        status_reason="PRIOR_CYCLE_COMPARED",
    )
