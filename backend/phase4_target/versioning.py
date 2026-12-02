"""CASTGUARD Phase 4.6 — Reproducible Target, Error, Threshold & Label Versioning."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.contracts import ContractValidationError

VERSION_MANIFEST_SCHEMA = "4.6_version_manifest_v1"
EXPECTED_VERSION_PREFIXES = {
    "target_version": "4.1_",
    "error_engine_version": "4.2_",
    "threshold_config_version": "4.3_",
    "label_engine_version": "4.4_",
    "label_schema_version": "4.4_",
}


class Part1VersionBundle(BaseModel):
    """Immutable semantic version & dataset provenance manifest for Phase 4 Part 1."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    manifest_schema_version: str = VERSION_MANIFEST_SCHEMA
    generated_utc: dt.datetime = Field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    target_version: str
    error_engine_version: str
    threshold_config_version: str
    label_engine_version: str
    label_schema_version: str
    input_dataset_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    output_labels_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    processing_config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    c4_approved_by_owner: bool
    is_synthetic_non_production: bool
    compatible_part2_contract_versions: tuple[str, ...] = ("4.7_feature_schema_v1",)
    change_notes: list[str] = Field(default_factory=list)
    manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def assert_part1_version_compatibility(
    *,
    target_version: str,
    error_engine_version: str,
    threshold_config_version: str,
    label_engine_version: str,
    label_schema_version: str,
) -> None:
    """Reject incompatible or mismatched component versions across Part 1 subphases."""
    provided = {
        "target_version": target_version,
        "error_engine_version": error_engine_version,
        "threshold_config_version": threshold_config_version,
        "label_engine_version": label_engine_version,
        "label_schema_version": label_schema_version,
    }
    bad = [
        f"{k}={v!r} (expected prefix {EXPECTED_VERSION_PREFIXES[k]!r})"
        for k, v in provided.items()
        if not v.startswith(EXPECTED_VERSION_PREFIXES[k])
    ]
    if bad:
        raise ContractValidationError(f"INCOMPATIBLE_PART1_VERSIONS: {', '.join(bad)}")


def build_part1_version_manifest(
    *,
    target_version: str,
    error_engine_version: str,
    threshold_config_version: str,
    label_engine_version: str,
    label_schema_version: str,
    input_dataset_sha256: str,
    output_labels_sha256: str,
    processing_config_digest: str,
    c4_approved_by_owner: bool,
    is_synthetic_non_production: bool,
    change_notes: list[str] | None = None,
) -> Part1VersionBundle:
    """Validate version alignment and compute deterministic SHA-256 manifest."""
    assert_part1_version_compatibility(
        target_version=target_version,
        error_engine_version=error_engine_version,
        threshold_config_version=threshold_config_version,
        label_engine_version=label_engine_version,
        label_schema_version=label_schema_version,
    )
    payload: dict[str, Any] = {
        "manifest_schema_version": VERSION_MANIFEST_SCHEMA,
        "generated_utc": dt.datetime(2026, 12, 3, 0, 0, tzinfo=dt.timezone.utc),
        "target_version": target_version,
        "error_engine_version": error_engine_version,
        "threshold_config_version": threshold_config_version,
        "label_engine_version": label_engine_version,
        "label_schema_version": label_schema_version,
        "input_dataset_sha256": input_dataset_sha256,
        "output_labels_sha256": output_labels_sha256,
        "processing_config_digest": processing_config_digest,
        "c4_approved_by_owner": c4_approved_by_owner,
        "is_synthetic_non_production": is_synthetic_non_production,
        "compatible_part2_contract_versions": ("4.7_feature_schema_v1",),
        "change_notes": change_notes or ["Initial Phase 4.6 compatible Part 1 version baseline"],
        "manifest_sha256": "0" * 64,
    }
    canonical = {k: v for k, v in payload.items() if k != "manifest_sha256"}
    real_sha = hashlib.sha256(json.dumps(canonical, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    payload["manifest_sha256"] = real_sha
    return Part1VersionBundle(**payload)


def write_version_manifest_json(bundle: Part1VersionBundle, path: Path) -> str:
    """Persist verified version manifest cleanly to JSON."""
    text = bundle.model_dump_json(indent=2)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
