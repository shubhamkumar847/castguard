"""Phase 6.4 — Prediction & Calibration runtime service tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from backend.runtime.inference.calibration_service import apply_runtime_calibration
from backend.runtime.inference.prediction_service import run_raw_model_prediction
from backend.runtime.safeguards.artifact_integrity import load_and_verify_runtime_bundle
from backend.runtime.validation.input_quality import validate_runtime_input
from backend.tests.runtime.test_input_quality import _valid_raw_payload

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def _load_synth_bundle():
    res = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    assert res.bundle is not None
    return res.bundle


def test_prediction_and_calibration_succeed_on_verified_synthetic_bundle() -> None:
    req = validate_runtime_input(_valid_raw_payload()).normalized_request
    assert req is not None
    bundle = _load_synth_bundle()

    raw_out = run_raw_model_prediction(req, bundle)
    assert raw_out.success is True
    assert raw_out.raw_prob is not None and 0.0 <= raw_out.raw_prob <= 1.0
    assert raw_out.feature_status == "COMPLETE"

    cal_out = apply_runtime_calibration(raw_out.raw_prob, bundle)
    assert cal_out.success is True
    assert cal_out.calibrated is True
    assert cal_out.p_bust is not None and 0.0 <= cal_out.p_bust <= 1.0
    assert cal_out.calibrator_id == bundle.calibrator_artifact.calibrator_id


def test_prediction_and_calibration_fail_closed_on_exceptions_or_invalid_values() -> None:
    req = validate_runtime_input(_valid_raw_payload()).normalized_request
    assert req is not None
    bundle = _load_synth_bundle()

    # Model exception
    def _boom_model(_art, _recs):
        raise RuntimeError("boom")

    r_err = run_raw_model_prediction(req, bundle, predictor_fn=_boom_model)
    assert r_err.success is False
    assert "MODEL_EXECUTION_ERROR" in r_err.reason_codes

    # Non-finite & out-of-range raw prediction
    r_nan = run_raw_model_prediction(req, bundle, predictor_fn=lambda _a, _r: np.array([float("nan")]))
    assert r_nan.success is False and "PREDICTION_NON_FINITE" in r_nan.reason_codes

    r_oob = run_raw_model_prediction(req, bundle, predictor_fn=lambda _a, _r: np.array([1.25]))
    assert r_oob.success is False and "PREDICTION_OUT_OF_RANGE" in r_oob.reason_codes

    r_neg = run_raw_model_prediction(req, bundle, predictor_fn=lambda _a, _r: np.array([-0.1]))
    assert r_neg.success is False and "PREDICTION_OUT_OF_RANGE" in r_neg.reason_codes

    # Calibrator missing / incompatible / exception / non-finite / out-of-range
    c_miss = apply_runtime_calibration(0.4, None)
    assert c_miss.success is False and "CALIBRATOR_MISSING" in c_miss.reason_codes

    bad_cal = bundle.calibrator_artifact.model_copy(update={"base_model_sha256": "0" * 64})
    c_incompat = apply_runtime_calibration(0.4, bundle.model_copy(update={"calibrator_artifact": bad_cal}))
    assert c_incompat.success is False and "CALIBRATOR_INCOMPATIBLE" in c_incompat.reason_codes

    def _boom_cal(_cal, _arr):
        raise ValueError("cal error")

    c_err = apply_runtime_calibration(0.4, bundle, transform_fn=_boom_cal)
    assert c_err.success is False and "CALIBRATOR_EXECUTION_ERROR" in c_err.reason_codes

    c_nan = apply_runtime_calibration(0.4, bundle, transform_fn=lambda _c, _a: np.array([float("inf")]))
    assert c_nan.success is False and "PREDICTION_NON_FINITE" in c_nan.reason_codes

    c_oob = apply_runtime_calibration(0.4, bundle, transform_fn=lambda _c, _a: np.array([1.5]))
    assert c_oob.success is False and "PREDICTION_OUT_OF_RANGE" in c_oob.reason_codes
