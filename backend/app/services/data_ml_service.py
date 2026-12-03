"""CASTGUARD Data & ML Layer Bridge Service (V1/V2.1 Exploratory + Phase 5 Synthetic ML)."""

from __future__ import annotations

import hashlib
import json
import pickle
import sys
import warnings
from pathlib import Path
from typing import Any

import numpy as np

from backend.app.core.config import Settings
from backend.app.schemas.reliability import (
    APPROVED_TRUST_WORDING,
    AreaErrorV21ScoreRequest,
    ReliabilityScoreRequest,
    ReliabilityScoreResponse,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"
DATA_DIR = REPO_ROOT / "data"
SYNTH_BUNDLE_REL = "data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth"
SYNTH_BUNDLE_DIR = REPO_ROOT / SYNTH_BUNDLE_REL
AREA_V21_MODEL_REL = "model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl"


def _ensure_scripts_on_path() -> None:
    scripts_str = str(SCRIPTS_DIR)
    if scripts_str not in sys.path:
        sys.path.insert(0, scripts_str)


def _read_json_rel(rel_path: str) -> dict[str, Any] | None:
    target = REPO_ROOT / rel_path
    if not target.is_file():
        return None
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else None
    except Exception:
        return None


def _sha256_file_short(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


_V21_ESTIMATOR_CACHE: dict[str, Any] = {}


class _CompatInferenceRNG:
    """Inference-only RNG placeholder for cross-major NumPy (2.x -> 1.x) estimator unpickling."""

    def __init__(self, *_args: Any, **_kwargs: Any) -> None:
        self.state: Any = None

    def __setstate__(self, state: Any) -> None:
        self.state = state

    def __getattr__(self, name: str) -> Any:
        return getattr(np.random.default_rng(0), name)


class _CrossNumpyUnpickler(pickle.Unpickler):
    """Map NumPy 2.x numpy._core references cleanly onto NumPy 1.x numpy.core."""

    def find_class(self, module: str, name: str) -> Any:
        if module.startswith("numpy._core"):
            module = "numpy.core" + module[len("numpy._core") :]
        if module == "numpy.random._pickle" and name in ("__generator_ctor", "__bit_generator_ctor"):
            return lambda *a, **kw: _CompatInferenceRNG()
        return super().find_class(module, name)


def _load_v21_estimator_compat(model_path: Path) -> Any:
    """Load AreaErrorEstimatorV21 from pickle, caching by SHA-256 and handling NumPy 2->1 compat."""
    _ensure_scripts_on_path()
    from infer_exploratory_area_v2 import AreaErrorEstimatorV21

    sha = _sha256_file_short(model_path)
    if sha and sha in _V21_ESTIMATOR_CACHE:
        return _V21_ESTIMATOR_CACHE[sha]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            est = AreaErrorEstimatorV21.from_artifact(model_path)
        except (ModuleNotFoundError, ValueError, TypeError):
            with model_path.open("rb") as fh:
                artifact = _CrossNumpyUnpickler(fh).load()
            est = AreaErrorEstimatorV21(artifact, model_sha256=sha or "unknown")

    if sha:
        _V21_ESTIMATOR_CACHE[sha] = est
    return est


def _list_area_v2_subbasins() -> list[dict[str, Any]]:
    """Return all 25 exact HydroBASINS sub-basins, enriched from manifest or loaded .pkl metadata."""
    _ensure_scripts_on_path()
    from build_area_dataset_v2 import AREA_LABELS, TEESTA_L7_HYBAS_ID

    local_manifest = _read_json_rel("data/processed/area_manifest_v2_25subbasins.json")
    manifest_by_id: dict[int, dict[str, Any]] = {}
    if isinstance(local_manifest, dict):
        for item in local_manifest.get("areas", []):
            if isinstance(item, dict) and "hybas_id" in item:
                manifest_by_id[int(item["hybas_id"])] = item

    v21_model_path = REPO_ROOT / AREA_V21_MODEL_REL
    if not manifest_by_id and v21_model_path.is_file():
        try:
            est = _load_v21_estimator_compat(v21_model_path)
            for item in est.area_metadata.values():
                if isinstance(item, dict) and "hybas_id" in item:
                    manifest_by_id[int(item["hybas_id"])] = item
        except Exception:
            pass

    rows: list[dict[str, Any]] = []
    for hid, (region_group, area_label) in AREA_LABELS.items():
        level = 7 if hid == TEESTA_L7_HYBAS_ID else 6
        extra = manifest_by_id.get(hid, {})
        rows.append(
            {
                "area_id": extra.get("area_id") or f"hybas_l{level}_{hid}",
                "hybas_id": hid,
                "hydrobasins_level": level,
                "region_group": region_group,
                "area_label": area_label,
                "centroid_lat": extra.get("centroid_lat"),
                "centroid_lon": extra.get("centroid_lon"),
                "imd_valid_cells": extra.get("imd_valid_cells"),
            }
        )
    return rows


def build_data_ml_status() -> dict[str, Any]:
    """Return live Data & ML pipeline status using repo-relative paths only."""
    from backend.runtime.inference.model_loader import TrustedModelLoader

    coverage = _read_json_rel("data/DATASET_V1_COVERAGE_REPORT.json")
    exploratory_v1 = _read_json_rel("data/EXPLORATORY_MODEL_V1_REPORT.json")
    provenance = _read_json_rel("data/PROVENANCE_MANIFEST.json")
    phase5_registry = _read_json_rel("data/reports/phase5_synthetic_validation/registry.json")

    synth_loader = TrustedModelLoader(
        SYNTH_BUNDLE_DIR,
        runtime_mode="synthetic_test",
        allow_synthetic_in_test_mode=True,
    )
    synth_integrity, synth_compat = synth_loader.load_verified()
    synth_bundle = synth_integrity.bundle if synth_integrity.valid else None

    v21_model_path = REPO_ROOT / AREA_V21_MODEL_REL
    v21_present = v21_model_path.is_file()
    area_v2_subbasins = _list_area_v2_subbasins()

    cov_info = (coverage or {}).get("coverage", {})
    splits_info = (coverage or {}).get("splits_chronological", {})
    test_metrics = (exploratory_v1 or {}).get("metrics_test_2018_2019_untouched", {})
    test_summary = (exploratory_v1 or {}).get("test_comparison_summary", {})
    smoke = (provenance or {}).get("provisional_smoke_test_result", {})
    reg_versions = (phase5_registry or {}).get("versions", [])
    latest_reg = reg_versions[-1] if isinstance(reg_versions, list) and reg_versions else {}

    return {
        "status": "connected",
        "governance": {
            "c4_status": "OPEN",
            "c5_status": "OPEN",
            "model_training_status": (provenance or {}).get("model_training_status", "NOT_AUTHORIZED"),
            "production_p_bust_mode": "FAIL_CLOSED_ABSTAIN",
        },
        "data_layer": {
            "dataset_v1_report_path": "data/DATASET_V1_COVERAGE_REPORT.json",
            "provenance_manifest_path": "data/PROVENANCE_MANIFEST.json",
            "actual_years": cov_info.get("actual_years"),
            "included_clean_cases": cov_info.get("included_clean_cases"),
            "excluded_cases": cov_info.get("excluded_cases"),
            "splits_chronological": splits_info,
            "provisional_smoke_case_id": smoke.get("case_id"),
            "provisional_smoke_forecast_mm": smoke.get("forecast_value_mm"),
            "provisional_smoke_observed_mm": smoke.get("observed_value_mm"),
            "area_v2_scripts_present": all(
                (REPO_ROOT / p).is_file()
                for p in (
                    "scripts/build_area_dataset_v2.py",
                    "scripts/area_v2_features.py",
                    "scripts/validate_area_dataset_v2.py",
                    "scripts/train_exploratory_area_v2_1.py",
                    "scripts/infer_exploratory_area_v2.py",
                )
            ),
            "area_v2_subbasin_count": len(area_v2_subbasins),
            "area_v2_subbasins": area_v2_subbasins,
        },
        "exploratory_ml_v1": {
            "report_path": "data/EXPLORATORY_MODEL_V1_REPORT.json",
            "target": ((exploratory_v1 or {}).get("scope_guards") or {}).get("target"),
            "model_class": ((exploratory_v1 or {}).get("model_config") or {}).get("model_class"),
            "test_lgbm_mae_mm": (test_metrics.get("lgbm_l1") or {}).get("mae_mm"),
            "test_global_median_mae_mm": (test_metrics.get("baseline_global_median") or {}).get("mae_mm"),
            "delta_mae_vs_global_median_mm": test_summary.get("delta_mae_vs_global_median_mm"),
            "integrated_into_synthetic_api": ((exploratory_v1 or {}).get("scope_guards") or {}).get(
                "integrated_into_synthetic_api", False
            ),
            "bust_threshold_defined": ((exploratory_v1 or {}).get("scope_guards") or {}).get(
                "bust_threshold_defined", False
            ),
        },
        "exploratory_ml_v2_1": {
            "inference_module": "scripts/infer_exploratory_area_v2.py",
            "endpoint": "/api/v1/ml/area-error-v21",
            "model_relative_path": AREA_V21_MODEL_REL,
            "model_artifact_present": v21_present,
            "model_sha256": _sha256_file_short(v21_model_path) if v21_present else None,
            "research_only": True,
            "emits_p_bust": False,
        },
        "phase5_synthetic_ml": {
            "bundle_dir": SYNTH_BUNDLE_REL,
            "endpoint": "/api/v1/ml/synthetic-preview",
            "bundle_verified": bool(synth_integrity.valid and synth_compat.compatible),
            "model_version": synth_bundle.model_artifact.model_version if synth_bundle else None,
            "calibrator_version": synth_bundle.calibrator_artifact.calibration_version if synth_bundle else None,
            "bundle_sha256": latest_reg.get("bundle_sha256"),
            "is_synthetic_non_production": True,
        },
    }


def score_area_error_v21(
    req: AreaErrorV21ScoreRequest,
    *,
    estimator: Any | None = None,
) -> dict[str, Any]:
    """Run Parinidhi's causal v2.1 AreaErrorEstimatorV21 or fail closed ABSTAIN if local .pkl missing."""
    _ensure_scripts_on_path()
    from area_v2_features import assert_no_forbidden_keys
    from infer_exploratory_area_v2 import (
        AreaErrorEstimatorV21,
        SUPPORTED_FORECAST_SOURCE,
        SUPPORTED_VALID_WINDOW_HOURS,
    )

    for rec in req.records_by_area.values():
        assert_no_forbidden_keys(rec)

    active_estimator = estimator
    model_path = REPO_ROOT / AREA_V21_MODEL_REL
    if active_estimator is None:
        if not model_path.is_file():
            subbasins = _list_area_v2_subbasins()
            abstain_preds = {
                sb["area_id"]: {
                    "area_id": sb["area_id"],
                    "hybas_id": sb["hybas_id"],
                    "region_group": sb["region_group"],
                    "area_label": sb["area_label"],
                    "status": "ABSTAIN",
                    "reason_codes": ["LOCAL_MODEL_ARTIFACT_NOT_PRESENT"],
                    "estimated_abs_error_mm": None,
                    "conformal_80_interval_mm": None,
                    "conformal_90_interval_mm": None,
                    "p_bust": None,
                }
                for sb in subbasins
                if sb["area_id"] in req.records_by_area
            }
            return {
                "metadata": {
                    "model_version": "exploratory_lgbm_area_abs_error_v2_1",
                    "model_artifact_present": False,
                    "model_relative_path": AREA_V21_MODEL_REL,
                    "forecast_source_requested": req.forecast_source,
                    "forecast_source_supported": SUPPORTED_FORECAST_SOURCE,
                    "valid_window_hours_requested": list(req.valid_window_hours),
                    "valid_window_hours_supported": list(SUPPORTED_VALID_WINDOW_HOURS),
                    "research_only": True,
                    "advisory_output": False,
                    "operational_output": False,
                    "cqr_note": (
                        "Offline research-only continuous abs_error_mm estimator; "
                        "not operational skill and never emits P(BUST)."
                    ),
                },
                "snapshot_status": "ABSTAIN",
                "snapshot_reason_codes": ["LOCAL_MODEL_ARTIFACT_NOT_PRESENT"],
                "predictions": abstain_preds,
                "p_bust": None,
            }
        active_estimator = _load_v21_estimator_compat(model_path)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = active_estimator.score_snapshot(
            req.records_by_area,
            forecast_source=req.forecast_source,
            valid_window_hours=tuple(req.valid_window_hours),
            strict_per_area_ood=req.strict_per_area_ood,
        )
    meta = dict(result.get("metadata") or {})
    meta["model_artifact_present"] = True
    meta["model_relative_path"] = AREA_V21_MODEL_REL
    result["metadata"] = meta
    result["p_bust"] = None
    return result


def score_phase5_synthetic_preview(
    req: ReliabilityScoreRequest,
    settings: Settings,
    *,
    correlation_id: str | None = None,
) -> ReliabilityScoreResponse:
    """Execute verified Phase 5 synthetic LightGBM + Isotonic bundle strictly marked non-production."""
    from backend.app.services.reliability_orchestrator import (
        ArtifactDependencyUnavailableError,
        build_phase7_provenance,
    )
    from backend.app.services.reliability_service import (
        APPROVED_ABSTAIN_WORDING,
        APPROVED_CAUTION_WORDING,
        _request_to_phase6_dict,
        compute_input_provenance_sha256,
    )
    from backend.runtime.decision.threshold_policy import build_threshold_policy_artifact
    from backend.runtime.engine import RuntimeReliabilityEngine
    from backend.runtime.inference.model_loader import TrustedModelLoader

    loader = TrustedModelLoader(
        SYNTH_BUNDLE_DIR,
        runtime_mode="synthetic_test",
        allow_synthetic_in_test_mode=True,
    )
    integrity, compat = loader.load_verified()
    if not integrity.valid or integrity.bundle is None or not compat.compatible:
        raise ArtifactDependencyUnavailableError("Verified Phase 5 synthetic ML bundle unavailable.")

    bundle = integrity.bundle
    policy = build_threshold_policy_artifact(
        policy_id="phase5_synthetic_preview_policy_v1",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.50,
        selection_method="synthetic_validation_preview",
        selection_rationale="Non-production UI/API verification of Phase 5 LightGBM + Isotonic calibration pipeline.",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=bundle.split_manifest.manifest_sha256,
        target_version=bundle.model_artifact.target_version,
        calibration_version=bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="SYNTHETIC TEST ONLY — C4/C5 gates remain OPEN; not real meteorological skill.",
    )

    p6_resp = RuntimeReliabilityEngine.evaluate(
        _request_to_phase6_dict(req, synthetic_mode=True),
        integrity_outcome=integrity,
        policy=policy,
        runtime_mode="synthetic_test",
        c4_approved_gate=False,
        allow_synthetic_test_policy=True,
        correlation_id=correlation_id,
    )
    provenance = build_phase7_provenance(
        p6_resp=p6_resp,
        settings=settings,
        resolved_case=None,
        policy=policy,
        integrity=integrity,
    )
    legacy_label = (
        APPROVED_TRUST_WORDING
        if p6_resp.state == "TRUST"
        else (APPROVED_CAUTION_WORDING if p6_resp.state == "CAUTION" else APPROVED_ABSTAIN_WORDING)
    )
    return ReliabilityScoreResponse(
        status="success",
        decision=p6_resp.state,
        decision_label=legacy_label,
        p_bust=p6_resp.p_bust,
        calibrated=not p6_resp.abstained and p6_resp.p_bust is not None,
        ood_detected=False,
        ood_reasons=[],
        model_version=p6_resp.model_version,
        calibration_version=p6_resp.calibrator_version,
        input_provenance_sha256=compute_input_provenance_sha256(req),
        abstain_reason=", ".join(p6_resp.reason_codes) if p6_resp.abstained else None,
        safety_notice=(
            f"SYNTHETIC TEST ONLY (Phase 5 bundle_v0_1_0_synth, C4/C5 OPEN) — {p6_resp.safety_notice}"
        ),
        correlation_id=correlation_id,
        state=p6_resp.state,
        abstained=p6_resp.abstained,
        label=p6_resp.label,
        reason_codes=p6_resp.reason_codes,
        explanation=p6_resp.explanation,
        evidence=[e.model_dump(mode="json") for e in p6_resp.evidence],
        input_validation=p6_resp.input_validation.model_dump(mode="json"),
        scope_validation=(
            p6_resp.scope_validation.model_dump(mode="json") if p6_resp.scope_validation else None
        ),
        compatibility=p6_resp.compatibility.model_dump(mode="json") if p6_resp.compatibility else None,
        feature_schema_version=p6_resp.feature_schema_version,
        target_id=p6_resp.target_id,
        target_version=p6_resp.target_version,
        policy_id=p6_resp.policy_id,
        policy_version=p6_resp.policy_version,
        artifact_provenance=p6_resp.artifact_provenance,
        provenance=provenance,
        decision_timestamp_utc=p6_resp.decision_timestamp_utc,
        limitations=p6_resp.limitations,
        is_synthetic_non_production=True,
    )
