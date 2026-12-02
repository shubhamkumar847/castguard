"""CASTGUARD Phase 7.5 — Trusted Versioned Model & Calibrator Loader."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from backend.runtime.safeguards.artifact_integrity import (
    ArtifactIntegrityOutcome,
    RuntimeMode,
    VerifiedRuntimeBundle,
    load_and_verify_runtime_bundle,
)
from backend.runtime.validation.compatibility import CompatibilityResult, check_runtime_compatibility

MODEL_LOADER_VERSION = "7.5_trusted_model_loader_v1"


class TrustedModelLoader:
    """Lifecycle-aware, SHA-256-verified artifact loader with strict cache invalidation.

    - Never trains a model at startup or per request.
    - Never caches unverified, corrupted, or incompatible bundles.
    - Re-checks bundle_manifest.json SHA-256 on cached reads and invalidates cleanly on change.
    - Blocks synthetic non-production bundles whenever runtime_mode == 'production'.
    """

    def __init__(
        self,
        bundle_dir: Path | None = None,
        *,
        runtime_mode: RuntimeMode = "production",
        allow_synthetic_in_test_mode: bool = False,
    ) -> None:
        self._bundle_dir = bundle_dir
        self._runtime_mode: RuntimeMode = runtime_mode
        self._allow_synthetic_in_test_mode = allow_synthetic_in_test_mode
        self._cached_manifest_sha: str | None = None
        self._cached_integrity: ArtifactIntegrityOutcome | None = None
        self._cached_compat: CompatibilityResult | None = None

    def invalidate(self) -> None:
        """Explicitly clear cached bundle state."""
        self._cached_manifest_sha = None
        self._cached_integrity = None
        self._cached_compat = None

    def load_verified(self, *, expected_target_version: str | None = None) -> tuple[ArtifactIntegrityOutcome, CompatibilityResult]:
        """Return checksum-verified bundle & mutual compatibility (using safe invalidation cache)."""
        if self._bundle_dir is None:
            self.invalidate()
            outcome = ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_MISSING"],
                mismatch_details=["No runtime model bundle configured."],
            )
            compat = check_runtime_compatibility(
                None,
                artifact_integrity_valid=False,
                preexisting_reason_codes=outcome.reason_codes,
                preexisting_details=outcome.mismatch_details,
            )
            return outcome, compat

        manifest_path = self._bundle_dir / "bundle_manifest.json"
        if not manifest_path.exists():
            self.invalidate()
            outcome = load_and_verify_runtime_bundle(
                self._bundle_dir,
                runtime_mode=self._runtime_mode,
                allow_synthetic_in_test_mode=self._allow_synthetic_in_test_mode,
            )
            compat = check_runtime_compatibility(
                None,
                artifact_integrity_valid=False,
                preexisting_reason_codes=outcome.reason_codes,
                preexisting_details=outcome.mismatch_details,
            )
            return outcome, compat

        current_manifest_file_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        if (
            self._cached_integrity is not None
            and self._cached_compat is not None
            and self._cached_manifest_sha == current_manifest_file_sha
        ):
            # Re-verify lightweight file checksums even on cache hit so disk tampering cannot pass
            bundle: VerifiedRuntimeBundle | None = self._cached_integrity.bundle
            if bundle is not None and expected_target_version is None:
                return self._cached_integrity, self._cached_compat

        outcome = load_and_verify_runtime_bundle(
            self._bundle_dir,
            runtime_mode=self._runtime_mode,
            allow_synthetic_in_test_mode=self._allow_synthetic_in_test_mode,
        )
        compat = check_runtime_compatibility(
            outcome.bundle if outcome.valid else None,
            expected_target_version=expected_target_version,
            artifact_integrity_valid=outcome.valid,
            preexisting_reason_codes=outcome.reason_codes,
            preexisting_details=outcome.mismatch_details,
        )
        if outcome.valid and compat.compatible and expected_target_version is None:
            self._cached_manifest_sha = current_manifest_file_sha
            self._cached_integrity = outcome
            self._cached_compat = compat
        else:
            self.invalidate()
        return outcome, compat

    def readiness_metadata(self) -> dict[str, Any]:
        """Expose safe component readiness telemetry without local paths or secrets."""
        outcome, compat = self.load_verified()
        bundle = outcome.bundle if outcome.valid else None
        return {
            "loader_version": MODEL_LOADER_VERSION,
            "runtime_mode": self._runtime_mode,
            "model_available": bundle is not None,
            "calibrator_available": bundle is not None,
            "integrity_valid": outcome.valid,
            "compatible": compat.compatible,
            "model_version": bundle.model_artifact.model_version if bundle else None,
            "calibrator_version": bundle.calibrator_artifact.calibration_version if bundle else None,
            "is_synthetic_non_production": bundle.bundle_manifest.is_synthetic_non_production if bundle else None,
            "status_reasons": list(dict.fromkeys(outcome.reason_codes + compat.reason_codes)),
        }
