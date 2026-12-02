"""CASTGUARD Phase 4.11 — Forecast Lead-Time Feature Encoder (C2 Days 1–9)."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import APPROVED_C1_PRODUCT
from backend.pipelines.validators import expected_03utc_window, validate_lead_day


class LeadTimeFeatureResult(BaseModel):
    """Consistent train/inference C2 Days 1–9 lead-time encoding."""

    model_config = ConfigDict(extra="forbid")

    lead_day: int
    lead_window_end_hour: int
    lead_unit: Literal["day"] = "day"
    window_end_unit: Literal["hour"] = "hour"
    source_dataset: str = APPROVED_C1_PRODUCT


def compute_lead_time_features(
    *,
    lead_day: int,
    issue_time_utc: dt.datetime,
) -> LeadTimeFeatureResult:
    """Validate C2 Leads 1–9 & 00 UTC anchor and return deterministic horizon features."""
    k = validate_lead_day(lead_day)
    w_start, w_end = expected_03utc_window(issue_time_utc, k)
    del w_start
    end_hours = int((w_end - issue_time_utc.astimezone(dt.timezone.utc)).total_seconds() // 3600)
    return LeadTimeFeatureResult(
        lead_day=k,
        lead_window_end_hour=end_hours,
    )
