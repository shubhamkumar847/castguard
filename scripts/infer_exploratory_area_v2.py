"""Offline research-only P8 ML inference interface for CASTGUARD area error-estimation v2.1.

SCOPE & NON-ADVISORY CONTRACT:
  - Offline research-only estimator for continuous abs_error_mm (mm) of GEFSv12 retrospective
    c00 00Z (+3h to +27h) area-mean rainfall verified against IMD RF25 03Z over 25 fixed
    Northeast India HydroBASINS sub-basins.
  - Emits:
      * estimated_abs_error_mm (nonnegative conditional median-like L1 point estimate, in mm)
      * conformal_80_interval_mm & conformal_90_interval_mm (split-CQR marginal prediction
        intervals for continuous abs_error_mm; NOT binary P(BUST) probability calibration)
  - NEVER emits P(BUST), bust_label, flood_probability, warnings, advisories, or operational
    reliability scores (all such fields are explicitly null and prohibited).
  - Fails closed (raises CausalityViolationError) if any post-t0 observation or target key
    appears in input payloads; returns structured status="ABSTAIN" (null scores) on OOD,
    out-of-season, unsupported area/source/window, or malformed inputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
from pathlib import Path
from typing import Any, Mapping

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from area_v2_features import (  # noqa: E402
    CausalityViolationError,
    assert_no_forbidden_keys,
    compute_snapshot_feature_rows,
    validate_forecast_record,
)

DEFAULT_MODEL_PATH = ROOT / "model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl"
SUPPORTED_FORECAST_SOURCE = "GEFSv12_retrospective_c00_00Z"
SUPPORTED_VALID_WINDOW_HOURS = (3, 27)
PROHIBITED_INTERPRETATIONS = [
    "flood_probability",
    "calibrated_p_bust",
    "warning_or_advisory",
    "operational_forecast_reliability",
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class AreaErrorEstimatorV21:
    """Offline research-only P8 inference wrapper enforcing causality, scope, and OOD abstention."""

    def __init__(self, artifact: Mapping[str, Any], *, model_sha256: str = "in_memory_synthetic") -> None:
        required_keys = {
            "model_version",
            "dataset_sha256",
            "area_ids",
            "area_to_code",
            "area_metadata",
            "neighbor_graph",
            "point_estimators",
            "cqr",
            "training_only_ood_bounds",
        }
        missing = sorted(required_keys - set(artifact.keys()))
        if missing:
            raise ValueError(f"Malformed model artifact; missing keys: {missing}")

        self.artifact = dict(artifact)
        self.model_sha256 = model_sha256
        self.area_ids: list[str] = list(artifact["area_ids"])
        self.allowed_area_set: frozenset[str] = frozenset(self.area_ids)
        self.area_to_code: dict[str, int] = dict(artifact["area_to_code"])
        self.area_metadata: dict[str, dict[str, Any]] = dict(artifact["area_metadata"])
        self.neighbor_graph: dict[str, list[tuple[str, float]]] = dict(artifact["neighbor_graph"])
        self.ood_bounds: dict[str, Any] = dict(artifact["training_only_ood_bounds"])

    @classmethod
    def from_artifact(cls, path: Path | str = DEFAULT_MODEL_PATH) -> "AreaErrorEstimatorV21":
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Local model artifact not found: {p}")
        sha = _sha256_file(p)
        with p.open("rb") as f:
            artifact = pickle.load(f)
        return cls(artifact, model_sha256=sha)

    def _base_metadata(self, forecast_source: str, valid_window_hours: tuple[int, int]) -> dict[str, Any]:
        return {
            "model_version": self.artifact["model_version"],
            "model_sha256": self.model_sha256,
            "dataset_sha256": self.artifact["dataset_sha256"],
            "manifest_sha256": self.artifact.get("manifest_sha256"),
            "forecast_source_requested": forecast_source,
            "forecast_source_supported": SUPPORTED_FORECAST_SOURCE,
            "valid_window_hours_requested": list(valid_window_hours),
            "valid_window_hours_supported": list(SUPPORTED_VALID_WINDOW_HOURS),
            "target_definition": "abs_error_mm = abs(forecast_mm - observed_mm) over common IMD-valid 0.25-deg cells",
            "cqr_note": (
                "Conformalized Quantile Regression (CQR) marginal coverage intervals for continuous abs_error_mm (mm); "
                "NOT binary P(BUST) probability calibration."
            ),
            "research_only": True,
            "advisory_output": False,
            "operational_output": False,
            "prohibited_interpretations": list(PROHIBITED_INTERPRETATIONS),
        }

    def _abstain_area_result(self, aid: str, reasons: list[str], ood_flags: list[str] | None = None) -> dict[str, Any]:
        meta = self.area_metadata.get(aid, {})
        return {
            "area_id": aid,
            "area_label": meta.get("area_label"),
            "status": "ABSTAIN",
            "reason_codes": sorted(set(reasons)),
            "ood_flags": sorted(set(ood_flags or [])),
            "estimated_abs_error_mm": None,
            "conformal_80_interval_mm": None,
            "conformal_90_interval_mm": None,
            "p_bust": None,
            "bust_label": None,
            "flood_probability": None,
            "warning": None,
            "known_area_only_caveat": True,
            "partial_basin_imd_valid_fraction": meta.get("imd_valid_fraction"),
        }

    def _predict_point(self, X: np.ndarray) -> np.ndarray:
        pe = self.artifact["point_estimators"]
        lgb_preds = [m.predict(X) for m in pe["lgbm_seeds"]]
        p_lgb = np.mean(lgb_preds, axis=0)
        p_hgb = pe["hgb"].predict(X)
        w_lgb = float(pe["weights"]["lgbm_mean"])
        w_hgb = float(pe["weights"]["hgb"])
        return np.clip(w_lgb * p_lgb + w_hgb * p_hgb, 0.0, None)

    def _predict_cqr(self, level_key: str, X: np.ndarray, pt: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        bundle = self.artifact["cqr"][level_key]
        q_corr = float(bundle["q_corr_mm"])
        raw_lo = np.clip(bundle["model_low"].predict(X), 0.0, None)
        raw_hi = np.maximum(raw_lo, np.clip(bundle["model_high"].predict(X), 0.0, None))
        lo = np.clip(raw_lo - q_corr, 0.0, None)
        hi = np.maximum(lo, raw_hi + q_corr)
        lo = np.minimum(lo, pt)
        hi = np.maximum(hi, pt)
        return lo, hi

    def score_snapshot(
        self,
        records_by_area: Mapping[str, Mapping[str, Any]],
        *,
        forecast_source: str = SUPPORTED_FORECAST_SOURCE,
        valid_window_hours: tuple[int, int] = SUPPORTED_VALID_WINDOW_HOURS,
        strict_per_area_ood: bool = False,
    ) -> dict[str, Any]:
        """Score a single t0 (00Z) forecast snapshot across the 25 supported HydroBASINS areas.

        Raises CausalityViolationError immediately if ANY input record contains post-t0
        observation, error, or unauthorized warning fields.
        Returns structured ABSTAIN (null estimates) for scope/validation/OOD violations.
        """
        # 1. Fail-closed causality scan across ALL input records before anything else
        for rec in records_by_area.values():
            assert_no_forbidden_keys(rec)

        response: dict[str, Any] = {
            "metadata": self._base_metadata(forecast_source, valid_window_hours),
            "snapshot_status": "OK",
            "snapshot_reason_codes": [],
            "predictions": {},
        }

        # 2. Scope checks: forecast source & valid window
        scope_reasons: list[str] = []
        if forecast_source != SUPPORTED_FORECAST_SOURCE:
            scope_reasons.append("UNSUPPORTED_FORECAST_SOURCE")
        if tuple(valid_window_hours) != SUPPORTED_VALID_WINDOW_HOURS:
            scope_reasons.append("UNSUPPORTED_VALID_WINDOW")

        # 3. Validate snapshot completeness (exact 25 known areas) and per-record schema/physics
        provided_keys = set(records_by_area.keys())
        missing_areas = sorted(self.allowed_area_set - provided_keys)
        extra_areas = sorted(provided_keys - self.allowed_area_set)
        if missing_areas:
            scope_reasons.append("INCOMPLETE_25_AREA_SNAPSHOT")
        if extra_areas:
            scope_reasons.append("UNSUPPORTED_AREA_ID_IN_SNAPSHOT")

        per_area_errors: dict[str, list[str]] = {}
        for aid, rec in records_by_area.items():
            # Ensure area_id key matches map key
            errs = validate_forecast_record(rec, self.allowed_area_set, reject_forbidden_keys=False)
            if str(rec.get("area_id")) != aid:
                errs.append("AREA_ID_KEY_MISMATCH")
            if errs:
                per_area_errors[aid] = errs

        if scope_reasons or per_area_errors:
            response["snapshot_status"] = "ABSTAIN"
            response["snapshot_reason_codes"] = sorted(
                set(scope_reasons + (["RECORD_VALIDATION_FAILED"] if per_area_errors else []))
            )
            all_ids = sorted(self.allowed_area_set | provided_keys)
            for aid in all_ids:
                reasons = list(scope_reasons)
                if aid in missing_areas:
                    reasons.append("MISSING_AREA_RECORD")
                if aid in extra_areas:
                    reasons.append("UNSUPPORTED_AREA_ID")
                reasons.extend(per_area_errors.get(aid, []))
                response["predictions"][aid] = self._abstain_area_result(aid, reasons)
            return response

        # 4. Build strictly t0 39-feature matrix and run point + CQR models
        X = compute_snapshot_feature_rows(
            records_by_area=records_by_area,
            area_metadata=self.area_metadata,
            area_to_code=self.area_to_code,
            neighbor_graph=self.neighbor_graph,
            ordered_area_ids=self.area_ids,
        )
        pt = self._predict_point(X)
        lo80, hi80 = self._predict_cqr("80", X, pt)
        lo90, hi90 = self._predict_cqr("90", X, pt)
        lo90 = np.minimum(lo90, lo80)
        hi90 = np.maximum(hi90, hi80)

        # 5. Apply verified training-only (2010-2016) OOD guards
        g_fc_max = float(self.ood_bounds["global_forecast_mm_train_max"])
        g_cmax_max = float(self.ood_bounds["global_fcst_cell_max_mm_train_max"])
        per_area_bounds = self.ood_bounds.get("per_area_bounds", {})

        any_abstained = False
        for idx, aid in enumerate(self.area_ids):
            rec = records_by_area[aid]
            fc = float(rec["forecast_mm"])
            fmax = float(rec["fcst_cell_max_mm"])
            abstain_reasons: list[str] = []
            ood_flags: list[str] = []

            if fc > g_fc_max or fmax > g_cmax_max:
                abstain_reasons.append("OOD_GLOBAL_TRAINING_BOUND_EXCEEDED")
                ood_flags.append("EXCEEDS_GLOBAL_TRAIN_MAX")

            ab = per_area_bounds.get(aid)
            if ab is not None and fc > float(ab["forecast_mm_train_max"]):
                ood_flags.append("EXCEEDS_AREA_TRAIN_MAX")
                if strict_per_area_ood:
                    abstain_reasons.append("OOD_AREA_TRAINING_BOUND_EXCEEDED")

            if abstain_reasons:
                any_abstained = True
                response["predictions"][aid] = self._abstain_area_result(aid, abstain_reasons, ood_flags=ood_flags)
            else:
                meta = self.area_metadata[aid]
                response["predictions"][aid] = {
                    "area_id": aid,
                    "area_label": meta.get("area_label"),
                    "status": "OK",
                    "reason_codes": [],
                    "ood_flags": sorted(set(ood_flags)),
                    "estimated_abs_error_mm": round(float(pt[idx]), 4),
                    "conformal_80_interval_mm": [round(float(lo80[idx]), 4), round(float(hi80[idx]), 4)],
                    "conformal_90_interval_mm": [round(float(lo90[idx]), 4), round(float(hi90[idx]), 4)],
                    "p_bust": None,
                    "bust_label": None,
                    "flood_probability": None,
                    "warning": None,
                    "known_area_only_caveat": True,
                    "partial_basin_imd_valid_fraction": meta.get("imd_valid_fraction"),
                }

        if any_abstained:
            response["snapshot_status"] = "PARTIAL_ABSTAIN"
            response["snapshot_reason_codes"] = ["OOD_BOUND_ABSTAIN_PRESENT"]

        return response


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline research-only CASTGUARD v2.1 area rainfall error-estimation CLI."
    )
    parser.add_argument("--input-json", required=True, help="Path to JSON snapshot mapping area_id -> t0 forecast dict.")
    parser.add_argument("--model", default=str(DEFAULT_MODEL_PATH), help="Path to local v2.1 model pickle.")
    parser.add_argument("--forecast-source", default=SUPPORTED_FORECAST_SOURCE)
    parser.add_argument("--strict-per-area-ood", action="store_true")
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    estimator = AreaErrorEstimatorV21.from_artifact(args.model)
    result = estimator.score_snapshot(
        payload,
        forecast_source=args.forecast_source,
        strict_per_area_ood=args.strict_per_area_ood,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
