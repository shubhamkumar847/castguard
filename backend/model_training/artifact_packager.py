"""CASTGUARD Phase 5.9 — Reproducible Experiment Artifact Packaging."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.baselines.historical import HistoricalBaselineArtifact
from backend.model_training.baselines.spread_only import FrozenSpreadBaselineArtifact
from backend.model_training.calibration import FittedCalibratorArtifact
from backend.model_training.calibration_review import CalibrationReviewReport
from backend.model_training.comparison import ModelComparisonReport
from backend.model_training.lightgbm_trainer import TrainedLightGBMArtifact
from backend.model_training.splitting import SplitManifest
from backend.pipelines.contracts import ContractValidationError

PACKAGER_VERSION = "5.9_artifact_packager_v1"
_FORBIDDEN_SECRET_PATTERNS = ("api_key", "secret", "password", "token", "earthdata", ".env")


class PackagedBundleManifest(BaseModel):
    """Complete self-contained Phase 5 experiment bundle receipt with SHA-256 verification."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    package_version: str = PACKAGER_VERSION
    bundle_id: str
    created_at_utc: str
    is_synthetic_non_production: bool
    feature_schema_version: str
    target_version: str
    label_version: str
    split_policy_version: str
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    split_manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    base_model_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    calibrator_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    comparison_report_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    calibration_review_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    random_seed: int
    dependency_versions: dict[str, str]
    file_checksums: dict[str, str]
    package_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


def _write_json_checked(path: Path, data: dict[str, object]) -> str:
    raw = json.dumps(data, indent=2).encode("utf-8")
    lower = raw.decode("utf-8").lower()
    for pat in _FORBIDDEN_SECRET_PATTERNS:
        if f'"{pat}"' in lower:
            raise ContractValidationError(f"SECRET_LEAK_GUARD: forbidden key pattern '{pat}' detected.")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def package_experiment_bundle(
    *,
    bundle_dir: Path,
    bundle_id: str,
    split_manifest: SplitManifest,
    historical_artifact: HistoricalBaselineArtifact,
    spread_artifact: FrozenSpreadBaselineArtifact,
    lgbm_artifact: TrainedLightGBMArtifact,
    calibrator_artifact: FittedCalibratorArtifact,
    comparison_report: ModelComparisonReport,
    calibration_review: CalibrationReviewReport,
) -> PackagedBundleManifest:
    """Persist complete reproducible experiment bundle & verify SHA-256 integrity of every file."""
    if lgbm_artifact.split_manifest_sha256 != split_manifest.manifest_sha256:
        raise ContractValidationError("LINEAGE_MISMATCH: LightGBM artifact split digest != SplitManifest.")
    if calibrator_artifact.base_model_sha256 != lgbm_artifact.artifact_sha256:
        raise ContractValidationError("LINEAGE_MISMATCH: Calibrator base_model_sha256 != LightGBM artifact.")
    if comparison_report.split_manifest_sha256 != split_manifest.manifest_sha256:
        raise ContractValidationError("LINEAGE_MISMATCH: Comparison report split digest != SplitManifest.")

    bundle_dir.mkdir(parents=True, exist_ok=True)
    checksums: dict[str, str] = {}

    checksums["split_manifest.json"] = _write_json_checked(
        bundle_dir / "split_manifest.json", split_manifest.model_dump(mode="json")
    )
    checksums["historical_baseline.json"] = _write_json_checked(
        bundle_dir / "historical_baseline.json", historical_artifact.model_dump(mode="json")
    )
    checksums["spread_only_baseline.json"] = _write_json_checked(
        bundle_dir / "spread_only_baseline.json", spread_artifact.model_dump(mode="json")
    )
    checksums["lightgbm_model.json"] = _write_json_checked(
        bundle_dir / "lightgbm_model.json", lgbm_artifact.model_dump(mode="json")
    )
    booster_path = bundle_dir / "lightgbm_booster.txt"
    booster_bytes = lgbm_artifact.booster_model_str.encode("utf-8")
    booster_path.write_bytes(booster_bytes)
    checksums["lightgbm_booster.txt"] = hashlib.sha256(booster_bytes).hexdigest()

    checksums["calibrator.json"] = _write_json_checked(
        bundle_dir / "calibrator.json", calibrator_artifact.model_dump(mode="json")
    )
    checksums["model_comparison_report.json"] = _write_json_checked(
        bundle_dir / "model_comparison_report.json", comparison_report.model_dump(mode="json")
    )
    checksums["calibration_review.json"] = _write_json_checked(
        bundle_dir / "calibration_review.json", calibration_review.model_dump(mode="json")
    )

    for optional_src in (
        calibration_review.bins_csv_path,
        calibration_review.metrics_json_path,
        calibration_review.diagram_png_path,
    ):
        if optional_src is not None:
            src_path = Path(optional_src)
            if not src_path.exists():
                raise ContractValidationError(f"MISSING_REVIEW_FILE: {src_path}")
            dest_path = bundle_dir / src_path.name
            src_bytes = src_path.read_bytes()
            if src_path.resolve() != dest_path.resolve():
                dest_path.write_bytes(src_bytes)
            checksums[src_path.name] = hashlib.sha256(src_bytes).hexdigest()

    payload = {
        "package_version": PACKAGER_VERSION,
        "bundle_id": bundle_id,
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "is_synthetic_non_production": split_manifest.is_synthetic_non_production,
        "feature_schema_version": lgbm_artifact.feature_schema_version,
        "target_version": lgbm_artifact.target_version,
        "label_version": lgbm_artifact.label_version,
        "split_policy_version": split_manifest.split_policy_version,
        "config_digest": lgbm_artifact.config_digest,
        "split_manifest_sha256": split_manifest.manifest_sha256,
        "base_model_sha256": lgbm_artifact.artifact_sha256,
        "calibrator_sha256": calibrator_artifact.artifact_sha256,
        "comparison_report_sha256": comparison_report.report_sha256,
        "calibration_review_sha256": calibration_review.review_sha256,
        "random_seed": lgbm_artifact.random_seed,
        "dependency_versions": lgbm_artifact.dependency_versions,
        "file_checksums": checksums,
    }
    pkg_sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    manifest = PackagedBundleManifest(**payload, package_sha256=pkg_sha)
    _write_json_checked(bundle_dir / "bundle_manifest.json", manifest.model_dump(mode="json"))
    return manifest
