"""CASTGUARD Phase 6.3 — Fail-Closed Model, Feature Schema, Target & Calibrator Compatibility Gate."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.phase4_features.feature_schema import AUTHORITATIVE_FEATURE_SCHEMA, FEATURE_SCHEMA_VERSION
from backend.runtime.safeguards.artifact_integrity import VerifiedRuntimeBundle

COMPATIBILITY_VERSION = "6.3_compatibility_gate_v1"

EXPECTED_MODEL_INPUT_NAMES: tuple[str, ...] = tuple(
    f.name for f in AUTHORITATIVE_FEATURE_SCHEMA.features if f.role == "model_input"
)
QUALITY_METADATA_NAMES: frozenset[str] = frozenset(
    f.name for f in AUTHORITATIVE_FEATURE_SCHEMA.features if f.role == "quality_metadata"
)


class CompatibilityResult(BaseModel):
    """Structured compatibility audit returned prior to executing runtime inference."""

    model_config = ConfigDict(extra="forbid")

    compatibility_version: str = COMPATIBILITY_VERSION
    compatible: bool
    model_compatible: bool
    feature_schema_compatible: bool
    target_compatible: bool
    calibrator_compatible: bool
    artifact_integrity_valid: bool
    mismatch_details: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)


def check_runtime_compatibility(
    bundle: VerifiedRuntimeBundle | None,
    *,
    request_feature_schema_version: str = FEATURE_SCHEMA_VERSION,
    expected_target_version: str | None = None,
    artifact_integrity_valid: bool = True,
    preexisting_reason_codes: list[str] | None = None,
    preexisting_details: list[str] | None = None,
) -> CompatibilityResult:
    """Verify mutual compatibility across model, Phase 4.7 schema, target, and fitted calibrator."""
    codes: list[str] = list(preexisting_reason_codes or [])
    details: list[str] = list(preexisting_details or [])

    if bundle is None or not artifact_integrity_valid:
        if not codes:
            codes.append("ARTIFACT_MISSING")
            details.append("No verified runtime bundle supplied.")
        return CompatibilityResult(
            compatible=False,
            model_compatible=False,
            feature_schema_compatible=False,
            target_compatible=False,
            calibrator_compatible=False,
            artifact_integrity_valid=False,
            mismatch_details=details,
            reason_codes=list(dict.fromkeys(codes)),
        )

    m = bundle.model_artifact
    cal = bundle.calibrator_artifact
    bm = bundle.bundle_manifest

    # 1. Feature-schema compatibility (exact 19 model_input columns, zero quality_metadata predictors)
    schema_ok = True
    if request_feature_schema_version != FEATURE_SCHEMA_VERSION:
        schema_ok = False
        codes.append("SCHEMA_MISMATCH")
        details.append(
            f"Request schema '{request_feature_schema_version}' != expected '{FEATURE_SCHEMA_VERSION}'."
        )
    if m.feature_schema_version != FEATURE_SCHEMA_VERSION or bm.feature_schema_version != FEATURE_SCHEMA_VERSION:
        schema_ok = False
        codes.append("SCHEMA_MISMATCH")
        details.append("Model/manifest feature_schema_version mismatch against 4.7_feature_schema_v1.")
    if tuple(m.feature_names) != EXPECTED_MODEL_INPUT_NAMES:
        schema_ok = False
        codes.append("SCHEMA_MISMATCH")
        details.append("Model feature_names order or count differs from authoritative 4.7 model_input features.")
    leaked_qc = set(m.feature_names).intersection(QUALITY_METADATA_NAMES)
    if leaked_qc:
        schema_ok = False
        codes.append("SCHEMA_MISMATCH")
        details.append(f"Quality metadata fields forbidden as predictors found in model: {sorted(leaked_qc)}")
    if len(m.imputer_medians) != len(EXPECTED_MODEL_INPUT_NAMES):
        schema_ok = False
        codes.append("SCHEMA_MISMATCH")
        details.append("Imputer median vector length disagrees with expected model_input count.")

    # 2. Model identity & training lineage checks
    model_ok = True
    if m.model_id != "lightgbm_classifier":
        model_ok = False
        codes.append("MODEL_INCOMPATIBLE")
        details.append(f"Unexpected model_id '{m.model_id}'.")
    if bm.base_model_sha256 != m.artifact_sha256:
        model_ok = False
        codes.append("MODEL_INCOMPATIBLE")
        details.append("Bundle manifest base_model_sha256 disagrees with loaded LightGBM artifact.")
    if m.split_manifest_sha256 != bundle.split_manifest.manifest_sha256:
        model_ok = False
        codes.append("MODEL_INCOMPATIBLE")
        details.append("Model split_manifest_sha256 disagrees with bundled SplitManifest.")

    # 3. Target & label compatibility checks
    target_ok = True
    if expected_target_version is not None and m.target_version != expected_target_version:
        target_ok = False
        codes.append("TARGET_INCOMPATIBLE")
        details.append(f"Model target_version '{m.target_version}' != expected '{expected_target_version}'.")
    if bm.target_version != m.target_version or cal.target_version != m.target_version:
        target_ok = False
        codes.append("TARGET_INCOMPATIBLE")
        details.append("Target version mismatch across bundle manifest, model, and calibrator.")
    if bm.label_version != m.label_version or cal.label_version != m.label_version:
        target_ok = False
        codes.append("TARGET_INCOMPATIBLE")
        details.append("Label version mismatch across bundle manifest, model, and calibrator.")

    # 4. Calibrator compatibility checks
    cal_ok = True
    if cal.base_model_sha256 != m.artifact_sha256:
        cal_ok = False
        codes.append("CALIBRATOR_INCOMPATIBLE")
        details.append("Calibrator base_model_sha256 does not match loaded LightGBM artifact.")
    if cal.split_manifest_sha256 != m.split_manifest_sha256:
        cal_ok = False
        codes.append("CALIBRATOR_INCOMPATIBLE")
        details.append("Calibrator validation split lineage disagrees with model split_manifest_sha256.")
    if cal.val_partition_sha256 != bundle.split_manifest.val.partition_sha256:
        cal_ok = False
        codes.append("CALIBRATOR_INCOMPATIBLE")
        details.append("Calibrator val_partition_sha256 disagrees with SplitManifest.val.")
    if cal.feature_schema_version != m.feature_schema_version:
        cal_ok = False
        codes.append("CALIBRATOR_INCOMPATIBLE")
        details.append("Calibrator feature_schema_version disagrees with model.")
    if bm.calibrator_sha256 != cal.artifact_sha256:
        cal_ok = False
        codes.append("CALIBRATOR_INCOMPATIBLE")
        details.append("Bundle manifest calibrator_sha256 disagrees with calibrator artifact.")

    dedup_codes = list(dict.fromkeys(codes))
    overall_ok = schema_ok and model_ok and target_ok and cal_ok and artifact_integrity_valid
    return CompatibilityResult(
        compatible=overall_ok,
        model_compatible=model_ok,
        feature_schema_compatible=schema_ok,
        target_compatible=target_ok,
        calibrator_compatible=cal_ok,
        artifact_integrity_valid=artifact_integrity_valid,
        mismatch_details=details,
        reason_codes=dedup_codes,
    )
