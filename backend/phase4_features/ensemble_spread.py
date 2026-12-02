"""CASTGUARD Phase 4.9 — Ensemble Dispersion & Spread Statistics (Non-Calibrated)."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import APPROVED_C1_MEMBERS, ContractValidationError


class EnsembleSpreadResult(BaseModel):
    """Ensemble dispersion statistics (std with ddof=1, linear quantiles, IQR, min, max, range)."""

    model_config = ConfigDict(extra="forbid")

    fcst_ens_std_mm: float | None
    fcst_ens_min_mm: float | None
    fcst_ens_max_mm: float | None
    fcst_ens_q25_mm: float | None
    fcst_ens_q75_mm: float | None
    fcst_ens_q90_mm: float | None
    fcst_ens_iqr_mm: float | None
    fcst_ens_range_mm: float | None
    valid_member_count: int
    std_ddof_convention: int = 1
    quantile_method: str = "linear"


def compute_ensemble_spread(
    valid_members: Mapping[str, float],
    *,
    min_members_for_dispersion: int = 2,
) -> EnsembleSpreadResult:
    """Compute spread statistics cleanly; returns None for dispersion when valid_count < min."""
    if min_members_for_dispersion < 2 or min_members_for_dispersion > len(APPROVED_C1_MEMBERS):
        raise ContractValidationError("min_members_for_dispersion must be in [2, 5].")
    extra = sorted(set(valid_members.keys()) - set(APPROVED_C1_MEMBERS))
    if extra:
        raise ContractValidationError(f"Unapproved members passed to ensemble spread: {extra}")

    vals = np.array([float(valid_members[m]) for m in APPROVED_C1_MEMBERS if m in valid_members], dtype=np.float64)
    if np.any(~np.isfinite(vals)) or np.any(vals < 0.0):
        raise ContractValidationError("Non-finite or negative value in valid_members for ensemble spread.")

    n_valid = int(vals.size)
    if n_valid == 0:
        return EnsembleSpreadResult(
            fcst_ens_std_mm=None,
            fcst_ens_min_mm=None,
            fcst_ens_max_mm=None,
            fcst_ens_q25_mm=None,
            fcst_ens_q75_mm=None,
            fcst_ens_q90_mm=None,
            fcst_ens_iqr_mm=None,
            fcst_ens_range_mm=None,
            valid_member_count=0,
        )

    v_min = float(np.min(vals))
    v_max = float(np.max(vals))
    if n_valid < min_members_for_dispersion:
        return EnsembleSpreadResult(
            fcst_ens_std_mm=None,
            fcst_ens_min_mm=v_min,
            fcst_ens_max_mm=v_max,
            fcst_ens_q25_mm=None,
            fcst_ens_q75_mm=None,
            fcst_ens_q90_mm=None,
            fcst_ens_iqr_mm=None,
            fcst_ens_range_mm=None,
            valid_member_count=n_valid,
        )

    q25, q75, q90 = np.percentile(vals, [25.0, 75.0, 90.0], method="linear")
    return EnsembleSpreadResult(
        fcst_ens_std_mm=float(np.std(vals, ddof=1)),
        fcst_ens_min_mm=v_min,
        fcst_ens_max_mm=v_max,
        fcst_ens_q25_mm=float(q25),
        fcst_ens_q75_mm=float(q75),
        fcst_ens_q90_mm=float(q90),
        fcst_ens_iqr_mm=float(q75 - q25),
        fcst_ens_range_mm=float(v_max - v_min),
        valid_member_count=n_valid,
    )
