"""CASTGUARD Phase 3 — Machine-readable cross-stage validation, audit & handoff contracts."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C2_LEAD_DAYS,
    APPROVED_C3_DOMAIN,
    CausalForecastCellRecord,
    DataQualitySummary,
    NormalizedEventRecord,
    ProvenanceRecord,
)

StageStatus = Literal["PASSED", "FAILED", "BLOCKED", "NOT_APPLICABLE"]
PipelineOverallStatus = Literal["COMPLETED_WITH_GATED_HALTS", "FAILED"]

SAFE_PIPELINE_DISCLAIMER = (
    "P(BUST) evaluates forecast bust probability only and is NOT a flood warning, "
    "flood probability, safety declaration, or evacuation directive."
)


class StageValidationResult(BaseModel):
    """Machine-readable validation & gate telemetry emitted by every Phase 3 stage."""

    model_config = ConfigDict(extra="forbid")

    stage_id: str = Field(..., min_length=2, max_length=16)
    stage_name: str = Field(..., min_length=3, max_length=128)
    workability: Literal[
        "WORKABLE",
        "WORKABLE_WITH_LIMITATIONS",
        "PREPARATION_ONLY",
        "BLOCKED",
        "NOT_APPLICABLE",
    ]
    status: StageStatus
    checks_passed: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    blocked_reason: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    timestamp_utc: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))


class AuditLogEntry(BaseModel):
    """Sanitized cross-stage structured audit log entry (no secrets or raw IMD cell dumps)."""

    model_config = ConfigDict(extra="forbid")

    timestamp_utc: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    run_id: str = Field(..., min_length=4, max_length=64)
    stage_id: str = Field(..., min_length=2, max_length=16)
    level: Literal["INFO", "WARNING", "ERROR"] = "INFO"
    event: str = Field(..., min_length=3, max_length=128)
    context: dict[str, Any] = Field(default_factory=dict)


class Stage34IngestionOutput(BaseModel):
    """Validated handoff artifact from Stage 3.4 (Adapters & Integrity) into Stage 3.5."""

    model_config = ConfigDict(extra="forbid")

    validation: StageValidationResult
    provenance: ProvenanceRecord | None = None
    planned_urls: list[dict[str, str]] = Field(default_factory=list)
    verified_file_count: int = 0
    verified_total_bytes: int = 0
    source_manifest_sha256: str | None = None
    imd_access_mode: Literal["BLOCKED_C5_OPEN", "SYNTHETIC_FIXTURE_ONLY"] = "BLOCKED_C5_OPEN"


class Stage35NormalizationOutput(BaseModel):
    """Validated handoff artifact from Stage 3.5 (Temporal/Spatial Normalization) into Stage 3.6."""

    model_config = ConfigDict(extra="forbid")

    validation: StageValidationResult
    event_header: NormalizedEventRecord | None = None
    data_quality: DataQualitySummary | None = None
    spatial_metadata: dict[str, Any] = Field(default_factory=dict)
    mask_drift_report: dict[str, Any] | None = None
    valid_cell_records_count: int = 0
    sample_cell_records: list[CausalForecastCellRecord] = Field(default_factory=list)


class Stage36CausalOutput(BaseModel):
    """Validated handoff artifact from Stage 3.6 (Causal Features & Anti-Leakage)."""

    model_config = ConfigDict(extra="forbid")

    validation: StageValidationResult
    evaluated_cells: int = 0
    sample_feature_vectors: list[dict[str, Any]] = Field(default_factory=list)
    leakage_fields_checked: list[str] = Field(default_factory=list)


class PipelineRunConfig(BaseModel):
    """Configuration payload hashed into provenance & StageValidationResult digests."""

    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(..., min_length=4, max_length=64)
    workspace_root: Path
    issue_time_utc: dt.datetime
    lead_day: int = Field(..., ge=-5, le=20)
    product: str = APPROVED_C1_PRODUCT
    members: tuple[str, ...] = APPROVED_C1_MEMBERS
    allow_synthetic_fixture: bool = False
    attempt_live_imd_ingestion: bool = False
    attempt_bust_labeling: bool = False
    emit_audit_json: bool = True
    code_version: str = "phase3-pipeline-v1"


class PipelineExecutionAudit(BaseModel):
    """Top-level machine-readable cross-stage audit manifest emitted at pipeline completion/halt."""

    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(..., min_length=4, max_length=64)
    overall_status: PipelineOverallStatus
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    started_utc: dt.datetime
    completed_utc: dt.datetime
    approved_contracts: dict[str, Any] = Field(
        default_factory=lambda: {
            "C1": {
                "status": "APPROVED_BY_PROJECT_OWNER",
                "option": "OPTION_A",
                "product": APPROVED_C1_PRODUCT,
                "years": [2000, 2019],
                "cycle_utc": 0,
                "members": list(APPROVED_C1_MEMBERS),
            },
            "C2": {
                "status": "APPROVED_BY_PROJECT_OWNER",
                "option": "OPTION_A",
                "lead_days": list(APPROVED_C2_LEAD_DAYS),
                "window": "03:00-03:00 UTC lossless",
            },
            "C3": {
                "status": "APPROVED_BY_PROJECT_OWNER",
                "option": "OPTION_A",
                "domain": APPROVED_C3_DOMAIN,
                "reference_valid_cells": 4964,
                "resolution_deg": 0.25,
            },
        }
    )
    open_gates: dict[str, str] = Field(
        default_factory=lambda: {
            "C4": "OPEN (bust target T1/T2/T3 and tau threshold unapproved)",
            "C5": "OPEN (IMD redistribution/restricted multi-year ingestion blocked)",
            "AUD-013": "UNRESOLVED (v2 master roadmap and original sub-phase spec missing)",
        }
    )
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER
    stages: list[StageValidationResult] = Field(default_factory=list)
    stage_34: Stage34IngestionOutput | None = None
    stage_35: Stage35NormalizationOutput | None = None
    stage_36: Stage36CausalOutput | None = None
    stage_37_quality: dict[str, Any] | None = None
    stage_38_report: dict[str, Any] | None = None
    stage_39_report: dict[str, Any] | None = None
    stage_310_sample_response: dict[str, Any] | None = None
    qa_report: dict[str, Any] | None = None
    provenance_chain: list[ProvenanceRecord] = Field(default_factory=list)
    audit_logs: list[AuditLogEntry] = Field(default_factory=list)
    artifacts_written: list[str] = Field(default_factory=list)

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)
