"""CASTGUARD Phase 5.10 — Immutable Model Versioning & Lineage Registry."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.artifact_packager import PackagedBundleManifest
from backend.phase4_features.feature_schema import FEATURE_SCHEMA_VERSION
from backend.pipelines.contracts import ContractValidationError

VERSIONING_MODULE_VERSION = "5.10_model_versioning_v1"
ApprovalStatus = Literal["PROPOSED_SYNTHETIC", "PROPOSED_PENDING_OWNER", "APPROVED_PRODUCTION"]


class ModelVersionRecord(BaseModel):
    """Immutable append-only model version registry entry with full lineage & checksums."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    versioning_contract: str = VERSIONING_MODULE_VERSION
    model_version_tag: str = Field(..., pattern=r"^v[0-9]+\.[0-9]+\.[0-9]+([a-zA-Z0-9._-]+)?$")
    registered_at_utc: str
    approval_status: ApprovalStatus
    is_synthetic_non_production: bool
    bundle_id: str
    bundle_dir: str
    bundle_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    feature_schema_version: str
    target_version: str
    label_version: str
    split_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    base_model_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    calibrator_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    file_checksums: dict[str, str]
    record_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def assert_bundle_compatibility(
    bundle_manifest: PackagedBundleManifest,
    bundle_dir: Path,
    *,
    expected_feature_schema: str = FEATURE_SCHEMA_VERSION,
    expected_target_version: str | None = None,
    expected_label_version: str | None = None,
) -> None:
    """Assert schema, target, calibrator, and on-disk SHA-256 integrity."""
    if bundle_manifest.feature_schema_version != expected_feature_schema:
        raise ContractValidationError(
            f"SCHEMA_INCOMPATIBLE: expected {expected_feature_schema}, got {bundle_manifest.feature_schema_version}"
        )
    if expected_target_version is not None and bundle_manifest.target_version != expected_target_version:
        raise ContractValidationError(
            f"TARGET_INCOMPATIBLE: expected {expected_target_version}, got {bundle_manifest.target_version}"
        )
    if expected_label_version is not None and bundle_manifest.label_version != expected_label_version:
        raise ContractValidationError(
            f"LABEL_INCOMPATIBLE: expected {expected_label_version}, got {bundle_manifest.label_version}"
        )
    if not bundle_manifest.file_checksums:
        raise ContractValidationError("MISSING_CHECKSUMS: bundle contains empty file_checksums.")

    # Verify every file exists & matches SHA-256
    for rel_name, expected_sha in bundle_manifest.file_checksums.items():
        fpath = bundle_dir / rel_name
        if not fpath.exists():
            raise ContractValidationError(f"MISSING_BUNDLE_FILE: {fpath}")
        actual_sha = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise ContractValidationError(
                f"CHECKSUM_MISMATCH for '{rel_name}': expected {expected_sha}, got {actual_sha}"
            )

    # Verify calibrator-to-model SHA linkage from serialized files
    lgbm_json = json.loads((bundle_dir / "lightgbm_model.json").read_text(encoding="utf-8"))
    cal_json = json.loads((bundle_dir / "calibrator.json").read_text(encoding="utf-8"))
    if cal_json.get("base_model_sha256") != lgbm_json.get("artifact_sha256"):
        raise ContractValidationError("CALIBRATOR_MODEL_SHA_MISMATCH inside packaged bundle.")


class ImmutableModelRegistry:
    """Append-only JSON registry guaranteeing non-overwritable immutable model versions."""

    def __init__(self, registry_path: Path) -> None:
        self.registry_path = registry_path

    def list_records(self) -> list[ModelVersionRecord]:
        if not self.registry_path.exists():
            return []
        raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
        return [ModelVersionRecord(**entry) for entry in raw.get("versions", [])]

    def register_bundle(
        self,
        *,
        model_version_tag: str,
        bundle_manifest: PackagedBundleManifest,
        bundle_dir: Path,
        c4_approved: bool = False,
        c5_approved: bool = False,
        expected_target_version: str | None = None,
    ) -> ModelVersionRecord:
        existing = self.list_records()
        if any(rec.model_version_tag == model_version_tag for rec in existing):
            raise ContractValidationError(
                f"IMMUTABLE_VERSION_EXISTS: '{model_version_tag}' is already registered and cannot be overwritten."
            )

        assert_bundle_compatibility(
            bundle_manifest,
            bundle_dir,
            expected_target_version=expected_target_version,
        )

        if bundle_manifest.is_synthetic_non_production:
            status: ApprovalStatus = "PROPOSED_SYNTHETIC"
        elif c4_approved and c5_approved:
            status = "APPROVED_PRODUCTION"
        else:
            status = "PROPOSED_PENDING_OWNER"

        payload = {
            "versioning_contract": VERSIONING_MODULE_VERSION,
            "model_version_tag": model_version_tag,
            "registered_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "approval_status": status,
            "is_synthetic_non_production": bundle_manifest.is_synthetic_non_production,
            "bundle_id": bundle_manifest.bundle_id,
            "bundle_dir": bundle_dir.as_posix(),
            "bundle_sha256": bundle_manifest.package_sha256,
            "feature_schema_version": bundle_manifest.feature_schema_version,
            "target_version": bundle_manifest.target_version,
            "label_version": bundle_manifest.label_version,
            "split_manifest_sha256": bundle_manifest.split_manifest_sha256,
            "base_model_sha256": bundle_manifest.base_model_sha256,
            "calibrator_sha256": bundle_manifest.calibrator_sha256,
            "file_checksums": bundle_manifest.file_checksums,
        }
        rec_sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        record = ModelVersionRecord(**payload, record_sha256=rec_sha)

        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        out = {
            "versioning_contract": VERSIONING_MODULE_VERSION,
            "versions": [r.model_dump(mode="json") for r in existing] + [record.model_dump(mode="json")],
        }
        self.registry_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return record

    def load_and_verify(
        self,
        model_version_tag: str,
        *,
        expected_feature_schema: str = FEATURE_SCHEMA_VERSION,
        expected_target_version: str | None = None,
    ) -> ModelVersionRecord:
        matches = [r for r in self.list_records() if r.model_version_tag == model_version_tag]
        if not matches:
            raise ContractValidationError(f"UNKNOWN_MODEL_VERSION: '{model_version_tag}' not found.")
        rec = matches[0]
        bdir = Path(rec.bundle_dir.replace("\\", "/"))
        manifest_path = bdir / "bundle_manifest.json"
        if not manifest_path.exists():
            raise ContractValidationError(f"MISSING_BUNDLE_MANIFEST: {manifest_path}")
        bundle_manifest = PackagedBundleManifest(**json.loads(manifest_path.read_text(encoding="utf-8")))
        assert_bundle_compatibility(
            bundle_manifest,
            bdir,
            expected_feature_schema=expected_feature_schema,
            expected_target_version=expected_target_version,
        )
        return rec
