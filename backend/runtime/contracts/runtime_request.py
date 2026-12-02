"""CASTGUARD Phase 6 — Strict Runtime Input Contracts & Diagnostic Parsing."""

from __future__ import annotations

import datetime as dt
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RuntimeEvaluationRequest(BaseModel):
    """Normalized Phase 6 runtime forecast reliability evaluation request."""

    model_config = ConfigDict(extra="forbid")

    request_id: str | None = None
    product: str
    product_version: str = "v1"
    variable: str = "apcp_sfc"
    issue_time_utc: dt.datetime
    valid_window_start_utc: dt.datetime | None = None
    valid_window_end_utc: dt.datetime | None = None
    feature_available_utc: dt.datetime
    lead_day: int
    lead_unit: str = "day"
    basin_id: str = "indian_mainland"
    cell_index: int
    lat: float
    lon: float
    grid_resolution_deg: float = 0.25
    coord_unit: str = "deg"
    in_valid_cell_mask: bool = True
    ensemble_config: str = "5_member_c00_p01_p04"
    member_precip_mm: dict[str, float]
    precip_unit: str = "mm/day"
    feature_schema_version: str = "4.7_feature_schema_v1"
    precomputed_features: dict[str, Any] | None = None
    extra_metadata_keys: list[str] = Field(default_factory=list)
    prior_cycle_issue_time_utc: dt.datetime | None = None
    prior_cycle_member_precip_mm: dict[str, float] | None = None
    runtime_mode: str = "production"
