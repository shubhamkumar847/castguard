"""CASTGUARD Phase 3.9 — Probability Calibration, OOD Detection & Uncertainty Abstention."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss

from backend.pipelines.contracts import (
    APPROVED_C1_PRODUCT,
    BlockedDecisionError,
    ContractValidationError,
    compute_config_digest,
)
from backend.pipelines.stage_contracts import SAFE_PIPELINE_DISCLAIMER
from backend.pipelines.training import (
    FEATURE_COLUMNS,
    FeatureDistributionSummary,
    LabeledTrainingSample,
    TrainedModelArtifact,
    _extract_feature_row,
    predict_from_booster_str,
)

CalibrationMethod = Literal["platt", "isotonic"]
ReliabilityState = Literal["TRUST", "CAUTION", "ABSTAIN"]
APPROVED_TRUST_WORDING = "NO ELEVATED BUST SIGNAL"
APPROVED_CAUTION_WORDING = "ELEVATED BUST SIGNAL"
APPROVED_ABSTAIN_WORDING = "ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE"


class CalibrationConfig(BaseModel):
    """Explicit configuration and governance bounds for Stage 3.9 calibration."""

    model_config = ConfigDict(extra="forbid")

    calibration_version: str = Field(default="cal_platt_v1", min_length=3, max_length=64)
    method: CalibrationMethod = "platt"
    n_reliability_bins: int = Field(default=10, ge=5, le=25)
    min_independent_cal_events: int = Field(default=15, ge=2)
    c4_approved_by_owner: bool = False
    c5_approved_by_owner: bool = False
    is_synthetic_non_production: bool = False
    theta_caution: float = Field(default=0.45, gt=0.05, lt=0.95)
    ood_zscore_limit: float = Field(default=4.5, gt=1.0)
    ood_range_multiplier: float = Field(default=1.5, ge=1.0)
    abstain_uncertainty_halfwidth: float = Field(default=0.0, ge=0.0, le=0.25)

    def assert_permitted(self, unique_cal_events: int) -> None:
        if not self.is_synthetic_non_production:
            if not (self.c4_approved_by_owner and self.c5_approved_by_owner):
                raise BlockedDecisionError(
                    "C4_C5_OPEN: Production probability calibration is blocked pending C4 and C5 approval."
                )
            if unique_cal_events < self.min_independent_cal_events:
                raise BlockedDecisionError(
                    f"INSUFFICIENT_CAL_EVENTS: got {unique_cal_events}, need >= {self.min_independent_cal_events}."
                )


class ReliabilityDiagramBin(BaseModel):
    """Single bin of a binary probability reliability curve."""

    model_config = ConfigDict(extra="forbid")

    bin_index: int
    bin_lower: float
    bin_upper: float
    count: int
    mean_predicted_prob: float | None
    fraction_of_positives: float | None


class CalibrationMetricsReport(BaseModel):
    """Pre- vs post-calibration probability quality & reliability diagram metrics."""

    model_config = ConfigDict(extra="forbid")

    method: CalibrationMethod
    n_cal_rows: int
    n_cal_events: int
    raw_brier: float
    calibrated_brier: float
    raw_ece: float
    calibrated_ece: float
    calibrated_mce: float
    reliability_bins: list[ReliabilityDiagramBin]
    calibrated_for_production: bool
    limitation_notice: str


class OodCheckResult(BaseModel):
    """Structured OOD & anomaly inspection result."""

    model_config = ConfigDict(extra="forbid")

    is_ood: bool
    reasons: list[str] = Field(default_factory=list)
    max_zscore: float = 0.0


class CalibrationArtifactBundle(BaseModel):
    """Versioned, checksum-protected calibration + OOD + policy bundle linked to model SHA-256."""

    model_config = ConfigDict(extra="forbid")

    calibration_version: str
    model_version: str
    model_artifact_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    method: CalibrationMethod
    calibrated_for_production: bool
    is_synthetic_non_production: bool
    cal_dataset_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    cal_event_ids: list[str]
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    theta_caution: float
    ood_zscore_limit: float
    ood_range_multiplier: float
    abstain_uncertainty_halfwidth: float
    feature_stats: dict[str, FeatureDistributionSummary]
    # Serialized fit parameters (pure JSON — zero pickle security risk!)
    platt_coef: float | None = None
    platt_intercept: float | None = None
    isotonic_x_thresholds: list[float] | None = None
    isotonic_y_thresholds: list[float] | None = None
    metrics_report: CalibrationMetricsReport
    bundle_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class DecisionOutcome(BaseModel):
    """Uncertainty-aware TRUST / CAUTION / ABSTAIN inference decision."""

    model_config = ConfigDict(extra="forbid")

    decision: ReliabilityState
    decision_label: str
    p_bust: float | None
    calibrated: bool
    ood_detected: bool
    ood_reasons: list[str] = Field(default_factory=list)
    abstain_reason: str | None = None
    safety_notice: str = SAFE_PIPELINE_DISCLAIMER


def compute_ece_and_bins(
    y_true: np.ndarray,
    probs: np.ndarray,
    n_bins: int = 10,
) -> tuple[float, float, list[ReliabilityDiagramBin]]:
    """Compute Expected Calibration Error (ECE), Max Calibration Error (MCE) & diagram bins."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    total = len(y_true)
    ece = 0.0
    mce = 0.0
    bins: list[ReliabilityDiagramBin] = []

    for b in range(n_bins):
        lo, hi = float(edges[b]), float(edges[b + 1])
        if b == n_bins - 1:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        cnt = int(np.sum(mask))
        if cnt == 0:
            bins.append(
                ReliabilityDiagramBin(
                    bin_index=b,
                    bin_lower=lo,
                    bin_upper=hi,
                    count=0,
                    mean_predicted_prob=None,
                    fraction_of_positives=None,
                )
            )
            continue
        mean_p = float(np.mean(probs[mask]))
        frac_pos = float(np.mean(y_true[mask]))
        gap = abs(frac_pos - mean_p)
        ece += (cnt / max(total, 1)) * gap
        mce = max(mce, gap)
        bins.append(
            ReliabilityDiagramBin(
                bin_index=b,
                bin_lower=lo,
                bin_upper=hi,
                count=cnt,
                mean_predicted_prob=mean_p,
                fraction_of_positives=frac_pos,
            )
        )
    return float(ece), float(mce), bins


def _bundle_payload_sha256(payload: dict[str, Any]) -> str:
    clean = {k: v for k, v in payload.items() if k != "bundle_sha256"}
    return hashlib.sha256(json.dumps(clean, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def apply_calibration_map(bundle: CalibrationArtifactBundle, raw_probs: np.ndarray) -> np.ndarray:
    """Apply verified JSON-serialized Platt or Isotonic probability mapping."""
    clipped = np.clip(np.asarray(raw_probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    if bundle.method == "platt":
        assert bundle.platt_coef is not None and bundle.platt_intercept is not None
        logits = np.log(clipped / (1.0 - clipped))
        z = bundle.platt_coef * logits + bundle.platt_intercept
        return np.clip(1.0 / (1.0 + np.exp(-z)), 0.0, 1.0)
    assert bundle.isotonic_x_thresholds is not None and bundle.isotonic_y_thresholds is not None
    return np.clip(
        np.interp(clipped, bundle.isotonic_x_thresholds, bundle.isotonic_y_thresholds),
        0.0,
        1.0,
    )


def detect_ood(
    feature_row: dict[str, float],
    feature_stats: dict[str, FeatureDistributionSummary],
    *,
    zscore_limit: float = 4.5,
    range_multiplier: float = 1.5,
) -> OodCheckResult:
    """Inspect causal feature vector for non-finite, extreme z-score or out-of-range OOD drift."""
    reasons: list[str] = []
    max_z = 0.0
    for col in FEATURE_COLUMNS:
        if col not in feature_row:
            reasons.append(f"MISSING_FEATURE:{col}")
            continue
        val = float(feature_row[col])
        if not np.isfinite(val) or val < 0.0 or (col == "lead_day" and not (1.0 <= val <= 9.0)):
            reasons.append(f"OUT_OF_RANGE_OR_NONFINITE:{col}={val}")
            continue
        if col == "lead_day":
            continue
        st = feature_stats.get(col)
        if st is None:
            continue
        if st.std > 1e-9:
            z = abs(val - st.mean) / st.std
            max_z = max(max_z, float(z))
            if z > zscore_limit:
                reasons.append(f"OOD_ZSCORE_EXCEEDED:{col}(z={z:.2f}>{zscore_limit})")
        if st.max_val > 0.0 and val > st.max_val * range_multiplier + 1e-6:
            reasons.append(f"OOD_MAX_RANGE_EXCEEDED:{col}({val:.2f}>{st.max_val * range_multiplier:.2f})")

    return OodCheckResult(is_ood=bool(reasons), reasons=reasons, max_zscore=max_z)


def evaluate_decision_policy(
    raw_prob: float,
    feature_row: dict[str, float],
    bundle: CalibrationArtifactBundle | None,
    *,
    require_production_calibration: bool = True,
) -> DecisionOutcome:
    """Convert raw probability + feature inspection into TRUST / CAUTION / ABSTAIN."""
    if bundle is None:
        return DecisionOutcome(
            decision="ABSTAIN",
            decision_label=APPROVED_ABSTAIN_WORDING,
            p_bust=None,
            calibrated=False,
            ood_detected=False,
            abstain_reason="MODEL_OR_CALIBRATION_UNAVAILABLE",
        )

    if require_production_calibration and not bundle.calibrated_for_production:
        return DecisionOutcome(
            decision="ABSTAIN",
            decision_label=APPROVED_ABSTAIN_WORDING,
            p_bust=None,
            calibrated=False,
            ood_detected=False,
            abstain_reason="PRODUCTION_CALIBRATION_UNAPPROVED_C4_C5_OPEN",
        )

    ood = detect_ood(
        feature_row,
        bundle.feature_stats,
        zscore_limit=bundle.ood_zscore_limit,
        range_multiplier=bundle.ood_range_multiplier,
    )
    if ood.is_ood:
        return DecisionOutcome(
            decision="ABSTAIN",
            decision_label=APPROVED_ABSTAIN_WORDING,
            p_bust=None,
            calibrated=bundle.calibrated_for_production,
            ood_detected=True,
            ood_reasons=ood.reasons,
            abstain_reason="OOD_FEATURE_DISTRIBUTION_DETECTED",
        )

    p_cal = float(apply_calibration_map(bundle, np.array([raw_prob], dtype=np.float64))[0])

    # Optional epistemic uncertainty abstain zone around theta_caution
    if bundle.abstain_uncertainty_halfwidth > 0.0 and (
        abs(p_cal - bundle.theta_caution) <= bundle.abstain_uncertainty_halfwidth
    ):
        return DecisionOutcome(
            decision="ABSTAIN",
            decision_label=APPROVED_ABSTAIN_WORDING,
            p_bust=p_cal,
            calibrated=True,
            ood_detected=False,
            abstain_reason="UNCERTAINTY_BAND_NEAR_DECISION_BOUNDARY",
        )

    if p_cal >= bundle.theta_caution:
        return DecisionOutcome(
            decision="CAUTION",
            decision_label=APPROVED_CAUTION_WORDING,
            p_bust=p_cal,
            calibrated=True,
            ood_detected=False,
        )

    return DecisionOutcome(
        decision="TRUST",
        decision_label=APPROVED_TRUST_WORDING,
        p_bust=p_cal,
        calibrated=True,
        ood_detected=False,
    )


def save_calibration_artifact(bundle: CalibrationArtifactBundle, path: Path) -> str:
    """Persist verified Stage 3.9 calibration artifact JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = bundle.model_dump_json(indent=2)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_and_verify_calibration_artifact(
    path: Path,
    model_artifact: TrainedModelArtifact | None = None,
) -> CalibrationArtifactBundle:
    """Load, verify bundle SHA-256, and optionally enforce linkage to model artifact SHA-256."""
    bundle = CalibrationArtifactBundle.model_validate_json(path.read_text(encoding="utf-8"))
    actual_sha = _bundle_payload_sha256(bundle.model_dump(mode="json"))
    if actual_sha != bundle.bundle_sha256:
        raise ContractValidationError(
            f"CALIBRATION_ARTIFACT_CORRUPT: expected {bundle.bundle_sha256}, got {actual_sha}."
        )
    if model_artifact is not None and bundle.model_artifact_sha256 != model_artifact.artifact_sha256:
        raise ContractValidationError(
            "CALIBRATION_MODEL_MISMATCH: calibration artifact references a different model checksum."
        )
    return bundle


class CalibrationAndOodEngine:
    """Fits disjoint post-hoc calibrator, generates reliability curves & builds OOD bundle."""

    def fit_and_evaluate(
        self,
        model_artifact: TrainedModelArtifact,
        cal_samples: list[LabeledTrainingSample],
        config: CalibrationConfig,
    ) -> CalibrationArtifactBundle:
        """Fit Platt/Isotonic calibration strictly on disjoint calibration events."""
        cal_event_ids = {s.event_id for s in cal_samples}
        config.assert_permitted(len(cal_event_ids))

        # Critical anti-leakage guard: calibration must NEVER touch train or test events!
        train_overlap = cal_event_ids.intersection(model_artifact.train_event_ids)
        test_overlap = cal_event_ids.intersection(model_artifact.test_event_ids)
        if train_overlap or test_overlap:
            raise ContractValidationError(
                f"CAL_DATA_LEAKAGE_DETECTED: overlap train={sorted(train_overlap)}, test={sorted(test_overlap)}."
            )

        X_cal = np.array([_extract_feature_row(s.feature_request) for s in cal_samples], dtype=np.float64)
        y_cal = np.array([int(s.label.y_bust) for s in cal_samples], dtype=np.int32)
        if np.unique(y_cal).size < 2:
            raise ContractValidationError("Calibration fold requires both positive and negative classes.")

        raw_probs = np.clip(predict_from_booster_str(model_artifact.booster_model_str, X_cal), 1e-6, 1.0 - 1e-6)
        raw_brier = float(brier_score_loss(y_cal, raw_probs))
        raw_ece, _, _ = compute_ece_and_bins(y_cal, raw_probs, config.n_reliability_bins)

        platt_coef: float | None = None
        platt_intercept: float | None = None
        iso_x: list[float] | None = None
        iso_y: list[float] | None = None

        if config.method == "platt":
            logits = np.log(raw_probs / (1.0 - raw_probs)).reshape(-1, 1)
            lr = LogisticRegression(random_state=42)
            lr.fit(logits, y_cal)
            platt_coef = float(lr.coef_[0][0])
            platt_intercept = float(lr.intercept_[0])
            cal_probs = lr.predict_proba(logits)[:, 1]
        else:
            iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
            cal_probs = iso.fit_transform(raw_probs, y_cal)
            iso_x = [float(v) for v in iso.X_thresholds_]
            iso_y = [float(v) for v in iso.y_thresholds_]

        cal_brier = float(brier_score_loss(y_cal, cal_probs))
        cal_ece, cal_mce, bins = compute_ece_and_bins(y_cal, cal_probs, config.n_reliability_bins)

        prod_cal = (
            not config.is_synthetic_non_production
            and not model_artifact.is_synthetic_non_production
            and config.c4_approved_by_owner
            and config.c5_approved_by_owner
        )
        notice = (
            "SYNTHETIC_NON_PRODUCTION_CALIBRATION: Do not treat probabilities as scientifically calibrated."
            if not prod_cal
            else "Disjoint out-of-sample calibrated BUST probability (NOT flood probability)."
        )

        metrics_report = CalibrationMetricsReport(
            method=config.method,
            n_cal_rows=len(cal_samples),
            n_cal_events=len(cal_event_ids),
            raw_brier=raw_brier,
            calibrated_brier=cal_brier,
            raw_ece=raw_ece,
            calibrated_ece=cal_ece,
            calibrated_mce=cal_mce,
            reliability_bins=bins,
            calibrated_for_production=prod_cal,
            limitation_notice=notice,
        )

        cal_sha = hashlib.sha256(
            json.dumps([(s.event_id, s.cell_index, s.label.y_bust) for s in cal_samples], sort_keys=True).encode("utf-8")
        ).hexdigest()
        cfg_digest = compute_config_digest(config.model_dump(mode="json"))

        draft: dict[str, Any] = {
            "calibration_version": config.calibration_version,
            "model_version": model_artifact.model_version,
            "model_artifact_sha256": model_artifact.artifact_sha256,
            "method": config.method,
            "calibrated_for_production": prod_cal,
            "is_synthetic_non_production": config.is_synthetic_non_production,
            "cal_dataset_sha256": cal_sha,
            "cal_event_ids": sorted(cal_event_ids),
            "config_digest": cfg_digest,
            "theta_caution": config.theta_caution,
            "ood_zscore_limit": config.ood_zscore_limit,
            "ood_range_multiplier": config.ood_range_multiplier,
            "abstain_uncertainty_halfwidth": config.abstain_uncertainty_halfwidth,
            "feature_stats": model_artifact.feature_stats,
            "platt_coef": platt_coef,
            "platt_intercept": platt_intercept,
            "isotonic_x_thresholds": iso_x,
            "isotonic_y_thresholds": iso_y,
            "metrics_report": metrics_report,
            "bundle_sha256": "0" * 64,
        }
        temp_bundle = CalibrationArtifactBundle(**draft)
        real_sha = _bundle_payload_sha256(temp_bundle.model_dump(mode="json"))
        return temp_bundle.model_copy(update={"bundle_sha256": real_sha})
