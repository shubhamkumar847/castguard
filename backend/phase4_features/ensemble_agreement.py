"""CASTGUARD Phase 4.10 — Defensible Ensemble Member Agreement & Disagreement Measures."""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np
from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import APPROVED_C1_MEMBERS, ContractValidationError


class EnsembleAgreementResult(BaseModel):
    """Distribution-free & reference-explicit agreement metrics (never P(BUST))."""

    model_config = ConfigDict(extra="forbid")

    fcst_pairwise_mad_mm: float | None
    fcst_cv_dimensionless: float | None
    fcst_dry_zero_agreement_frac: float | None
    fcst_ref_exceedance_frac: float | None
    valid_member_count: int
    reference_threshold_used_mm: float | None = None


def compute_ensemble_agreement(
    valid_members: Mapping[str, float],
    *,
    reference_threshold_mm: float | None = None,
    require_reference_threshold: bool = False,
) -> EnsembleAgreementResult:
    """Compute pairwise MAD, wet CV, physical zero-rain agreement & optional reference exceedance."""
    extra = sorted(set(valid_members.keys()) - set(APPROVED_C1_MEMBERS))
    if extra:
        raise ContractValidationError(f"Unapproved members passed to ensemble agreement: {extra}")

    if require_reference_threshold and reference_threshold_mm is None:
        raise ContractValidationError("UNDEFINED_REFERENCE_LEVEL: reference_threshold_mm must be defined when required.")

    if reference_threshold_mm is not None:
        if isinstance(reference_threshold_mm, bool) or not math.isfinite(reference_threshold_mm) or reference_threshold_mm < 0.0:
            raise ContractValidationError(
                f"INVALID_REFERENCE_LEVEL: reference_threshold_mm={reference_threshold_mm!r} must be finite >= 0.0."
            )

    vals = np.array([float(valid_members[m]) for m in APPROVED_C1_MEMBERS if m in valid_members], dtype=np.float64)
    if np.any(~np.isfinite(vals)) or np.any(vals < 0.0):
        raise ContractValidationError("Non-finite or negative value in valid_members for ensemble agreement.")

    n_valid = int(vals.size)
    if n_valid == 0:
        return EnsembleAgreementResult(
            fcst_pairwise_mad_mm=None,
            fcst_cv_dimensionless=None,
            fcst_dry_zero_agreement_frac=None,
            fcst_ref_exceedance_frac=None,
            valid_member_count=0,
            reference_threshold_used_mm=reference_threshold_mm,
        )

    dry_frac = float(np.sum(vals == 0.0) / n_valid)
    ref_frac = (
        float(np.sum(vals > float(reference_threshold_mm)) / n_valid)
        if reference_threshold_mm is not None
        else None
    )

    if n_valid < 2:
        return EnsembleAgreementResult(
            fcst_pairwise_mad_mm=None,
            fcst_cv_dimensionless=None,
            fcst_dry_zero_agreement_frac=dry_frac,
            fcst_ref_exceedance_frac=ref_frac,
            valid_member_count=n_valid,
            reference_threshold_used_mm=reference_threshold_mm,
        )

    # Exact Gini mean absolute difference across all n*(n-1) ordered distinct pairs
    diff_matrix = np.abs(vals[:, None] - vals[None, :])
    pairwise_mad = float(np.sum(diff_matrix) / (n_valid * (n_valid - 1)))

    mean_val = float(np.mean(vals))
    std_val = float(np.std(vals, ddof=1))
    cv_val = float(std_val / mean_val) if mean_val > 0.0 else None

    return EnsembleAgreementResult(
        fcst_pairwise_mad_mm=pairwise_mad,
        fcst_cv_dimensionless=cv_val,
        fcst_dry_zero_agreement_frac=dry_frac,
        fcst_ref_exceedance_frac=ref_frac,
        valid_member_count=n_valid,
        reference_threshold_used_mm=reference_threshold_mm,
    )
