"""CASTGUARD Phase 6.3 — Artifact Checksum, Registry & Integrity Verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.model_training.artifact_packager import PackagedBundleManifest
from backend.model_training.calibration import FittedCalibratorArtifact
from backend.model_training.lightgbm_trainer import TrainedLightGBMArtifact
from backend.model_training.splitting import SplitManifest
from backend.model_training.versioning import ModelVersionRecord, assert_bundle_compatibility
from backend.pipelines.contracts import ContractValidationError

ARTIFACT_INTEGRITY_VERSION = "6.3_artifact_integrity_v1"
RuntimeMode = Literal["production", "synthetic_test"]


class VerifiedRuntimeBundle(BaseModel):
    """In-memory integrity-verified bundle loaded from immutable Phase 5 artifacts."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    bundle_dir: str
    bundle_manifest: PackagedBundleManifest
    split_manifest: SplitManifest
    model_artifact: TrainedLightGBMArtifact
    calibrator_artifact: FittedCalibratorArtifact
    version_record: ModelVersionRecord | None = None


class ArtifactIntegrityOutcome(BaseModel):
    """Structured result of SHA-256 checksum & synthetic/approval separation validation."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    reason_codes: list[str]
    mismatch_details: list[str]
    bundle: VerifiedRuntimeBundle | None = None


def _compute_artifact_payload_sha(
    obj_dict: dict[str, object],
    exclude_fields: tuple[str, ...] = ("artifact_sha256",),
) -> str:
    excluded = set(exclude_fields)
    payload = {k: v for k, v in obj_dict.items() if k not in excluded}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def load_and_verify_runtime_bundle(
    bundle_dir: Path | None,
    *,
    runtime_mode: RuntimeMode = "production",
    registry_record: ModelVersionRecord | None = None,
    allow_synthetic_in_test_mode: bool = False,
) -> ArtifactIntegrityOutcome:
    """Load Phase 5 packaged bundle from disk, verify all SHA-256 digests & enforce synthetic isolation."""
    if bundle_dir is None or not bundle_dir.exists():
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_MISSING"],
            mismatch_details=["Configured runtime bundle directory is missing or unset."],
        )

    manifest_path = bundle_dir / "bundle_manifest.json"
    if not manifest_path.exists():
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_MISSING"],
            mismatch_details=["Missing bundle_manifest.json in configured runtime bundle directory."],
        )

    try:
        manifest_raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        bundle_manifest = PackagedBundleManifest(**manifest_raw)
    except Exception as exc:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=[f"Malformed bundle_manifest.json: {type(exc).__name__}"],
        )

    # Re-verify package_sha256 of bundle_manifest itself
    expected_pkg_sha = _compute_artifact_payload_sha(
        bundle_manifest.model_dump(mode="json"), ("package_sha256",)
    )
    if expected_pkg_sha != bundle_manifest.package_sha256:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=["bundle_manifest.package_sha256 mismatch."],
        )

    # Verify required core component files exist & pass file-level SHA-256 checks
    required_files = (
        "split_manifest.json",
        "lightgbm_model.json",
        "lightgbm_booster.txt",
        "calibrator.json",
    )
    for req_file in required_files:
        if req_file not in bundle_manifest.file_checksums or not (bundle_dir / req_file).exists():
            return ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_MISSING"],
                mismatch_details=[f"Required bundle component '{req_file}' missing."],
            )

    try:
        assert_bundle_compatibility(bundle_manifest, bundle_dir)
    except ContractValidationError as exc:
        msg = str(exc)
        code = "ARTIFACT_MISSING" if "MISSING_" in msg else "ARTIFACT_CHECKSUM_MISMATCH"
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=[code],
            mismatch_details=[msg],
        )

    try:
        split_manifest = SplitManifest(
            **json.loads((bundle_dir / "split_manifest.json").read_text(encoding="utf-8"))
        )
        model_dict = json.loads((bundle_dir / "lightgbm_model.json").read_text(encoding="utf-8"))
        cal_dict = json.loads((bundle_dir / "calibrator.json").read_text(encoding="utf-8"))
        model_art = TrainedLightGBMArtifact(**model_dict)
        cal_art = FittedCalibratorArtifact(**cal_dict)
    except Exception as exc:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=[f"Failed to deserialize artifact JSON: {type(exc).__name__}"],
        )

    # Re-verify internal SHA-256 digests of model & calibrator payloads + booster text
    if (
        _compute_artifact_payload_sha(
            model_art.model_dump(mode="json"),
            ("artifact_sha256", "feature_importance_disclaimer"),
        )
        != model_art.artifact_sha256
    ):
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=["TrainedLightGBMArtifact internal artifact_sha256 mismatch."],
        )
    if _compute_artifact_payload_sha(cal_art.model_dump(mode="json")) != cal_art.artifact_sha256:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=["FittedCalibratorArtifact internal artifact_sha256 mismatch."],
        )
    booster_disk = (bundle_dir / "lightgbm_booster.txt").read_text(encoding="utf-8")
    if booster_disk != model_art.booster_model_str:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_CHECKSUM_MISMATCH"],
            mismatch_details=["lightgbm_booster.txt disagrees with lightgbm_model.json booster_model_str."],
        )

    # Enforce strict production vs synthetic/approval isolation
    is_synth = (
        bundle_manifest.is_synthetic_non_production
        or model_art.is_synthetic_non_production
        or cal_art.is_synthetic_non_production
        or split_manifest.is_synthetic_non_production
    )
    if runtime_mode == "production":
        if is_synth:
            return ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_SYNTHETIC_IN_PROD"],
                mismatch_details=["Synthetic non-production artifact cannot run in production mode."],
            )
        if model_art.config_status != "APPROVED":
            return ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_UNAPPROVED_STATUS"],
                mismatch_details=[f"Model config_status is '{model_art.config_status}', expected 'APPROVED'."],
            )
        if registry_record is not None and registry_record.approval_status != "APPROVED_PRODUCTION":
            return ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_UNAPPROVED_STATUS"],
                mismatch_details=[
                    f"Registry record approval_status='{registry_record.approval_status}' != 'APPROVED_PRODUCTION'."
                ],
            )
    elif not allow_synthetic_in_test_mode and is_synth:
        return ArtifactIntegrityOutcome(
            valid=False,
            reason_codes=["ARTIFACT_SYNTHETIC_IN_PROD"],
            mismatch_details=["Synthetic artifact blocked without explicit test-mode opt-in."],
        )

    return ArtifactIntegrityOutcome(
        valid=True,
        reason_codes=[],
        mismatch_details=[],
        bundle=VerifiedRuntimeBundle(
            bundle_dir=str(bundle_dir),
            bundle_manifest=bundle_manifest,
            split_manifest=split_manifest,
            model_artifact=model_art,
            calibrator_artifact=cal_art,
            version_record=registry_record,
        ),
    )
