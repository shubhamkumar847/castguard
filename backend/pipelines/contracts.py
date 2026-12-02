"""CASTGUARD Phase 3.1/3.3/3.5 — Core scientific contracts, manifests, provenance & directory layout."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

APPROVED_C1_PRODUCT = "GEFSv12_reforecast"
APPROVED_C1_YEARS = (2000, 2019)
APPROVED_C1_CYCLE_UTC = 0
APPROVED_C1_MEMBERS: tuple[str, ...] = ("c00", "p01", "p02", "p03", "p04")

APPROVED_C2_LEAD_DAYS = (1, 9)
APPROVED_C3_DOMAIN = "indian_mainland"
APPROVED_C3_VALID_CELLS = 4964
APPROVED_C3_RESOLUTION_DEG = 0.25
APPROVED_IMD_SHAPE = (129, 135)
QUANTIZATION_TOLERANCE_MM = -0.15


class ContractValidationError(ValueError):
    """Raised when forecast, temporal, spatial, causal, or integrity contracts fail."""


class BlockedDecisionError(RuntimeError):
    """Raised when an operation attempts execution gated by an OPEN decision (e.g., C4 or C5)."""


class RestrictedDataAccessError(PermissionError):
    """Raised when code attempts unauthorized restricted-data exposure or unapproved access."""


class DataDirectoryLayout(BaseModel):
    """Standard Phase 3 data storage hierarchy respecting C5 raw/processed separation."""

    model_config = ConfigDict(extra="forbid")

    workspace_root: Path
    raw_gefs_dir: Path | None = None
    raw_imd_dir: Path | None = None
    interim_dir: Path | None = None
    processed_dir: Path | None = None
    manifests_dir: Path | None = None
    reports_dir: Path | None = None

    @model_validator(mode="after")
    def _populate_defaults(self) -> "DataDirectoryLayout":
        root = self.workspace_root
        if self.raw_gefs_dir is None:
            self.raw_gefs_dir = root / "data" / "raw" / "gefsv12_reforecast"
        if self.raw_imd_dir is None:
            self.raw_imd_dir = root / "data" / "raw" / "imd_rainfall"
        if self.interim_dir is None:
            self.interim_dir = root / "data" / "interim"
        if self.processed_dir is None:
            self.processed_dir = root / "data" / "processed"
        if self.manifests_dir is None:
            self.manifests_dir = root / "data" / "manifests"
        if self.reports_dir is None:
            self.reports_dir = root / "data" / "reports"
        return self

    def ensure_directories(self) -> None:
        """Create non-restricted structural folders cleanly under the configured root."""
        for directory in (
            self.raw_gefs_dir,
            self.raw_imd_dir,
            self.interim_dir,
            self.processed_dir,
            self.manifests_dir,
            self.reports_dir,
        ):
            assert directory is not None
            directory.mkdir(parents=True, exist_ok=True)


class ManifestEntry(BaseModel):
    """Immutable checksum and source record for a single ingested dataset artifact."""

    model_config = ConfigDict(extra="forbid")

    dataset: Literal["GEFSv12_reforecast", "GEFSv12_reforecast_idx", "IMD_rfp25"]
    source_url: str = Field(..., min_length=8)
    local_rel_path: str = Field(..., min_length=1)
    bytes: int = Field(..., gt=0)
    sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    init_utc: str | None = Field(default=None, pattern=r"^\d{10}$")
    member: Literal["c00", "p01", "p02", "p03", "p04"] | None = None
    restricted_data: bool = False

    @field_validator("local_rel_path")
    @classmethod
    def _no_parent_traversal(cls, val: str) -> str:
        norm = val.replace("\\", "/").strip()
        if ".." in Path(norm).parts or norm.startswith("/"):
            raise ValueError("local_rel_path must be a clean relative path without parent traversal.")
        return norm


class DatasetManifest(BaseModel):
    """Deduplicated manifest contract for reproducible data verification."""

    model_config = ConfigDict(extra="forbid")

    manifest_version: Literal["phase3_manifest_v1"] = "phase3_manifest_v1"
    generated_utc: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    entries: list[ManifestEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def _ensure_unique_paths(self) -> "DatasetManifest":
        seen: set[str] = set()
        for entry in self.entries:
            if entry.local_rel_path in seen:
                raise ValueError(f"Duplicate manifest local_rel_path detected: {entry.local_rel_path}")
            seen.add(entry.local_rel_path)
        return self

    @property
    def total_bytes(self) -> int:
        return sum(entry.bytes for entry in self.entries)

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)


class ProvenanceRecord(BaseModel):
    """Reproducibility and governance provenance stamped on every processing run."""

    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(..., min_length=4, max_length=64)
    dataset_id: str = Field(..., min_length=2, max_length=128)
    source: str = Field(..., min_length=2, max_length=256)
    version: str = Field(..., min_length=1, max_length=64)
    retrieval_utc: dt.datetime
    checksum_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    processing_config_hash: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    code_version: str = Field(..., min_length=1, max_length=64)
    c1_product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    c2_lead_cap: Literal["1-9"] = "1-9"
    c3_domain: Literal["indian_mainland"] = APPROVED_C3_DOMAIN
    missingness_rate: float = Field(..., ge=0.0, le=1.0)
    quality_flags: list[str] = Field(default_factory=list)


class DataQualitySummary(BaseModel):
    """Structured telemetry capturing clamps, NaNs, and mask counts without raw cell leaks."""

    model_config = ConfigDict(extra="forbid")

    valid_cells_evaluated: int = Field(..., ge=0)
    nan_count: int = Field(default=0, ge=0)
    negative_after_clamp_count: int = Field(default=0, ge=0)
    quantization_clamp_count: int = Field(default=0, ge=0)
    min_preclamp_diff_mm: float = 0.0
    masked_cells_excluded: int = Field(default=0, ge=0)
    flags: list[str] = Field(default_factory=list)


class NormalizedEventRecord(BaseModel):
    """AUD-012 normalized event metadata header (avoids per-cell CSV string bloat)."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=8, max_length=64)
    product: Literal["GEFSv12_reforecast"] = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int = Field(..., ge=1, le=9)
    valid_window_start_utc: dt.datetime
    valid_window_end_utc: dt.datetime
    n_members: Literal[5] = 5
    source_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class CausalForecastCellRecord(BaseModel):
    """Public-forecast-only causal cell record (strictly separate from IMD verification obs)."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=8, max_length=64)
    cell_index: int = Field(..., ge=0, lt=APPROVED_C3_VALID_CELLS)
    lat: float = Field(..., ge=6.5, le=38.5)
    lon: float = Field(..., ge=66.5, le=100.0)
    fcst_c00_mm: float = Field(..., ge=0.0)
    fcst_p01_mm: float = Field(..., ge=0.0)
    fcst_p02_mm: float = Field(..., ge=0.0)
    fcst_p03_mm: float = Field(..., ge=0.0)
    fcst_p04_mm: float = Field(..., ge=0.0)


def compute_config_digest(config_payload: dict[str, Any]) -> str:
    """Return deterministic SHA-256 hex digest of canonical JSON configuration."""
    canonical = json.dumps(config_payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()
