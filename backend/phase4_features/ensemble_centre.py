"""CASTGUARD Phase 4.8 — Approved 5-Member Ensemble Centre Statistics."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import APPROVED_C1_MEMBERS, ContractValidationError


class EnsembleCentreResult(BaseModel):
    """Deterministic ensemble-centre outputs with explicit missingness counts."""

    model_config = ConfigDict(extra="forbid")

    fcst_c00_mm: float | None
    fcst_ens_mean_mm: float | None
    fcst_ens_median_mm: float | None
    member_count: int = 5
    valid_member_count: int
    valid_member_fraction: float


def compute_ensemble_centre(
    valid_members: Mapping[str, float],
    *,
    min_valid_members: int = 1,
) -> EnsembleCentreResult:
    """Compute ensemble mean, median & c00 over valid approved members without zero-imputing."""
    if not (1 <= min_valid_members <= len(APPROVED_C1_MEMBERS)):
        raise ContractValidationError("min_valid_members must be between 1 and 5.")
    extra = sorted(set(valid_members.keys()) - set(APPROVED_C1_MEMBERS))
    if extra:
        raise ContractValidationError(f"Unapproved members passed to ensemble centre: {extra}")

    vals = np.array([float(valid_members[m]) for m in APPROVED_C1_MEMBERS if m in valid_members], dtype=np.float64)
    if np.any(~np.isfinite(vals)) or np.any(vals < 0.0):
        raise ContractValidationError("Non-finite or negative value in valid_members for ensemble centre.")

    n_valid = int(vals.size)
    c00_val = float(valid_members["c00"]) if "c00" in valid_members else None

    if n_valid < min_valid_members:
        mean_val = None
        median_val = None
    else:
        mean_val = float(np.mean(vals))
        median_val = float(np.median(vals))

    return EnsembleCentreResult(
        fcst_c00_mm=c00_val,
        fcst_ens_mean_mm=mean_val,
        fcst_ens_median_mm=median_val,
        valid_member_count=n_valid,
        valid_member_fraction=float(n_valid / len(APPROVED_C1_MEMBERS)),
    )
