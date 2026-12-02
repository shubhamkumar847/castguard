"""CASTGUARD Phase 3.6/3.7 — Causal t<=t0 feature interface & C4-blocked label guard."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    BlockedDecisionError,
    ContractValidationError,
)
from backend.pipelines.validators import (
    validate_forecast_product_identity,
    validate_issue_time_causality,
    validate_lead_day,
)


class CausalFeatureRequest(BaseModel):
    """Strictly causal inference-time input container (zero verification observations allowed)."""

    model_config = ConfigDict(extra="forbid")

    product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int = Field(..., ge=1, le=9)
    feature_available_utc: dt.datetime
    member_precip_mm: dict[str, float]
    extra_metadata_keys: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_causal_and_scope(self) -> "CausalFeatureRequest":
        validate_forecast_product_identity(
            self.product,
            tuple(self.member_precip_mm.keys()),
            self.issue_time_utc,
        )
        validate_lead_day(self.lead_day)
        validate_issue_time_causality(
            self.issue_time_utc,
            feature_timestamps_utc={"forecast_members": self.feature_available_utc},
            feature_names=self.extra_metadata_keys,
        )
        for m, val in self.member_precip_mm.items():
            if not np.isfinite(val) or val < 0.0:
                raise ContractValidationError(f"Invalid member forecast value for {m}: {val}")
        return self


class CausalFeatureVector(BaseModel):
    """Deterministic causal ensemble statistics derived exclusively from 5 approved members."""

    model_config = ConfigDict(extra="forbid")

    product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    n_members: Literal[5] = 5
    lead_day: int = Field(..., ge=1, le=9)
    fcst_c00_mm: float = Field(..., ge=0.0)
    fcst_ens_mean_mm: float = Field(..., ge=0.0)
    fcst_ens_std_mm: float = Field(..., ge=0.0)
    fcst_ens_min_mm: float = Field(..., ge=0.0)
    fcst_ens_max_mm: float = Field(..., ge=0.0)
    fcst_ens_iqr_mm: float = Field(..., ge=0.0)


def compute_causal_ensemble_features(request: CausalFeatureRequest) -> CausalFeatureVector:
    """Compute strictly issue-time-safe ensemble statistics matching Phase 0 formulas."""
    vals = np.array([float(request.member_precip_mm[m]) for m in APPROVED_C1_MEMBERS], dtype=np.float64)
    q75, q25 = np.percentile(vals, [75, 25])
    return CausalFeatureVector(
        lead_day=request.lead_day,
        fcst_c00_mm=float(request.member_precip_mm["c00"]),
        fcst_ens_mean_mm=float(np.mean(vals)),
        fcst_ens_std_mm=float(np.std(vals, ddof=1)),
        fcst_ens_min_mm=float(np.min(vals)),
        fcst_ens_max_mm=float(np.max(vals)),
        fcst_ens_iqr_mm=float(q75 - q25),
    )


def compute_bust_labels_guarded(
    forecast_mm: Mapping[str, Any] | Any,
    observed_mm: Any,
    *,
    c4_approved_target: str | None = None,
    c4_approved_tau_mm: float | None = None,
) -> Any:
    """Hard gate preventing production BUST label computation while C4 remains OPEN."""
    raise BlockedDecisionError(
        "C4_OPEN: Production bust target (T1/T2/T3) and numeric threshold tau are not yet approved by Project Owner "
        f"(received target={c4_approved_target!r}, tau={c4_approved_tau_mm!r})."
    )
