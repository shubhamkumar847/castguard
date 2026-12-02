"""CASTGUARD Phase 6.5 — Deterministic, Versioned, C4-Gated Decision Threshold Policy."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.contracts import ContractValidationError
from backend.runtime.safeguards.artifact_integrity import RuntimeMode, VerifiedRuntimeBundle

THRESHOLD_POLICY_MODULE_VERSION = "6.5_threshold_policy_v1"
DEFAULT_THRESHOLD_POLICY_PATH = (
    Path(__file__).resolve().parent.parent / "configs" / "threshold_policy_default.yaml"
)


class ThresholdPolicyArtifact(BaseModel):
    """Versioned decision threshold policy requiring C4 & validation-only provenance."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_id: str
    policy_version: str = THRESHOLD_POLICY_MODULE_VERSION
    approval_status: Literal["PROPOSED", "APPROVED"] = "PROPOSED"
    c4_approved_by_owner: bool = False
    approval_reference: str | None = None
    effective_date_utc: str | None = None
    is_synthetic_non_production: bool = True
    theta_caution: float = Field(..., gt=0.0, lt=1.0)
    selection_method: str
    selection_rationale: str
    validation_dataset_split: str = "validation"
    validation_split_manifest_sha256: str | None = None
    validation_partition_sha256: str | None = None
    validation_sample_count: int = Field(default=0, ge=0)
    validation_positive_prevalence: float | None = Field(default=None, ge=0.0, le=1.0)
    target_version: str
    calibration_version: str
    uncertainty_notes: str
    policy_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class PolicyValidationOutcome(BaseModel):
    """Structured result of threshold policy integrity, lineage, and C4 approval verification."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    reason_codes: list[str] = Field(default_factory=list)
    mismatch_details: list[str] = Field(default_factory=list)
    policy: ThresholdPolicyArtifact | None = None


def build_threshold_policy_artifact(**kwargs) -> ThresholdPolicyArtifact:
    """Construct a checksum-sealed ThresholdPolicyArtifact deterministically."""
    clean_kwargs = {k: v for k, v in kwargs.items() if k != "policy_sha256"}
    temp = ThresholdPolicyArtifact(**clean_kwargs, policy_sha256="0" * 64)
    raw_payload = {k: v for k, v in temp.model_dump(mode="json").items() if k != "policy_sha256"}
    sha = hashlib.sha256(json.dumps(raw_payload, sort_keys=True).encode("utf-8")).hexdigest()
    return temp.model_copy(update={"policy_sha256": sha})


def load_threshold_policy_yaml(path: Path | None = None) -> ThresholdPolicyArtifact:
    target = path or DEFAULT_THRESHOLD_POLICY_PATH
    if not target.exists():
        raise ContractValidationError(f"MISSING_THRESHOLD_POLICY: {target}")
    raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ContractValidationError("INVALID_THRESHOLD_POLICY_YAML: mapping expected.")
    return build_threshold_policy_artifact(**raw)


def validate_threshold_policy(
    policy: ThresholdPolicyArtifact | None,
    *,
    bundle: VerifiedRuntimeBundle | None = None,
    runtime_mode: RuntimeMode = "production",
    c4_approved_gate: bool = False,
    allow_synthetic_test_policy: bool = False,
) -> PolicyValidationOutcome:
    """Validate threshold policy integrity, lineage (no test-set tuning), and C4 approval gate."""
    if policy is None:
        return PolicyValidationOutcome(
            valid=False,
            reason_codes=["POLICY_MISSING"],
            mismatch_details=["No decision threshold policy artifact supplied."],
        )

    codes: list[str] = []
    details: list[str] = []

    # 1. Re-verify SHA-256 integrity of policy payload
    raw_payload = {k: v for k, v in policy.model_dump(mode="json").items() if k != "policy_sha256"}
    expected_sha = hashlib.sha256(json.dumps(raw_payload, sort_keys=True).encode("utf-8")).hexdigest()
    if expected_sha != policy.policy_sha256:
        codes.append("POLICY_INVALID_CONFIG")
        details.append("Threshold policy internal policy_sha256 mismatch.")

    # 2. Enforce strictly validation-only threshold selection (never test-set tuned)
    if policy.validation_dataset_split.strip().lower() != "validation":
        codes.append("POLICY_INVALID_CONFIG")
        details.append(
            f"Threshold policy dataset split '{policy.validation_dataset_split}' forbidden; only 'validation' permitted."
        )

    # 3. Lineage consistency with loaded bundle
    if bundle is not None:
        if policy.target_version != bundle.model_artifact.target_version:
            codes.append("TARGET_INCOMPATIBLE")
            details.append(
                f"Policy target_version '{policy.target_version}' != model target_version '{bundle.model_artifact.target_version}'."
            )
        if policy.calibration_version != bundle.calibrator_artifact.calibration_version:
            codes.append("POLICY_VERSION_MISMATCH")
            details.append(
                f"Policy calibration_version '{policy.calibration_version}' != calibrator '{bundle.calibrator_artifact.calibration_version}'."
            )
        if (
            policy.validation_split_manifest_sha256 is not None
            and policy.validation_split_manifest_sha256 != bundle.split_manifest.manifest_sha256
        ):
            codes.append("POLICY_VERSION_MISMATCH")
            details.append("Policy validation_split_manifest_sha256 disagrees with bundle SplitManifest.")

    # 4. C4 & Project Owner approval gate enforcement
    if runtime_mode == "production":
        if policy.is_synthetic_non_production:
            codes.append("POLICY_NOT_APPROVED")
            details.append("Synthetic threshold policy cannot issue production TRUST/CAUTION states.")
        elif policy.approval_status != "APPROVED" or not policy.c4_approved_by_owner or not c4_approved_gate:
            codes.append("POLICY_NOT_APPROVED")
            details.append("C4 remains OPEN or threshold policy lacks explicit Project Owner approval.")
    else:
        # Synthetic test mode still enforces POLICY_NOT_APPROVED unless explicit opt-in test policy is supplied
        if not (allow_synthetic_test_policy and policy.approval_status == "APPROVED"):
            codes.append("POLICY_NOT_APPROVED")
            details.append("Threshold policy approval_status is PROPOSED; failing closed to ABSTAIN.")

    dedup = list(dict.fromkeys(codes))
    return PolicyValidationOutcome(
        valid=len(dedup) == 0,
        reason_codes=dedup,
        mismatch_details=details,
        policy=policy if not dedup else None,
    )
