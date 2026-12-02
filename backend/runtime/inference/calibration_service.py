"""CASTGUARD Phase 6.4 — Compatible Runtime Probability Calibration Service."""

from __future__ import annotations

import math

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from backend.model_training.calibration import CalibratorFitter
from backend.runtime.safeguards.artifact_integrity import VerifiedRuntimeBundle

CALIBRATION_SERVICE_VERSION = "6.4_calibration_service_v1"


class CalibrationOutcome(BaseModel):
    """Structured result of applying a compatible fitted calibrator to raw probability."""

    model_config = ConfigDict(extra="forbid")

    service_version: str = CALIBRATION_SERVICE_VERSION
    success: bool
    calibrated: bool
    p_bust: float | None = Field(default=None, ge=0.0, le=1.0)
    calibrator_id: str | None = None
    calibrator_version: str | None = None
    calibrator_method: str | None = None
    reason_codes: list[str] = Field(default_factory=list)
    error_detail: str | None = None


def apply_runtime_calibration(
    raw_prob: float | None,
    bundle: VerifiedRuntimeBundle | None,
    *,
    transform_fn=None,
) -> CalibrationOutcome:
    """Apply persisted Phase 5 validation-fitted calibrator; never expose uncalibrated raw prob."""
    if raw_prob is None:
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            reason_codes=["MODEL_EXECUTION_ERROR"],
            error_detail="Raw model probability missing prior to calibration.",
        )
    if bundle is None or bundle.calibrator_artifact is None:
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            reason_codes=["CALIBRATOR_MISSING"],
            error_detail="Compatible fitted calibrator artifact missing.",
        )

    cal = bundle.calibrator_artifact
    if cal.base_model_sha256 != bundle.model_artifact.artifact_sha256:
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            reason_codes=["CALIBRATOR_INCOMPATIBLE"],
            error_detail="Calibrator base_model_sha256 does not match loaded model artifact.",
        )

    try:
        fn = transform_fn or CalibratorFitter.transform
        cal_arr = fn(cal, np.array([float(raw_prob)], dtype=np.float64))
        p_cal = float(cal_arr[0])
    except Exception as exc:
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            calibrator_id=cal.calibrator_id,
            calibrator_version=cal.calibration_version,
            calibrator_method=cal.method,
            reason_codes=["CALIBRATOR_EXECUTION_ERROR"],
            error_detail=f"Calibrator transform failed: {type(exc).__name__}",
        )

    if not math.isfinite(p_cal):
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            calibrator_id=cal.calibrator_id,
            calibrator_version=cal.calibration_version,
            calibrator_method=cal.method,
            reason_codes=["PREDICTION_NON_FINITE"],
            error_detail="Calibrated probability is non-finite.",
        )
    if p_cal < 0.0 or p_cal > 1.0:
        return CalibrationOutcome(
            success=False,
            calibrated=False,
            calibrator_id=cal.calibrator_id,
            calibrator_version=cal.calibration_version,
            calibrator_method=cal.method,
            reason_codes=["PREDICTION_OUT_OF_RANGE"],
            error_detail=f"Calibrated probability {p_cal} outside [0.0, 1.0].",
        )

    return CalibrationOutcome(
        success=True,
        calibrated=True,
        p_bust=p_cal,
        calibrator_id=cal.calibrator_id,
        calibrator_version=cal.calibration_version,
        calibrator_method=cal.method,
    )
