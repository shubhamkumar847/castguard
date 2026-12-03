# CASTGUARD — Subphase 3.9 Report: Calibration, OOD Detection & Uncertainty

**Subphase ID:** `3.9`  
**Honest Completion Status:** **`IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (for Production Calibration Pending `3.8`, `C4` & `C5`)**  
**Why Not Marked `DONE`:** Independent multi-year out-of-sample calibration folds do not yet exist (`C4`/`C5` open). **Calibrated production `P(BUST)` probabilities are NOT claimed.**

---

## 1. Implemented Functionality

- **Module:** [calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/calibration.py) (`CalibrationAndOodEngine`, `CalibrationConfig`, `CalibrationArtifactBundle`, `CalibrationMetricsReport`, `ReliabilityDiagramBin`, `OodCheckResult`, `DecisionOutcome`, `detect_ood`, `evaluate_decision_policy`, `apply_calibration_map`, `save_calibration_artifact`, `load_and_verify_calibration_artifact`)
- **Key Controls:**
  - Supports **Platt scaling** (`LogisticRegression` over log-odds) and **Isotonic Regression** (`IsotonicRegression(out_of_bounds="clip")`) persisted as pure JSON parameters (`platt_coef`/`platt_intercept` or monotonic thresholds — zero `pickle` exposure) protected by `bundle_sha256` and linked to `model_artifact_sha256`.
  - **Strict Anti-Leakage Guard:** Rejects calibration sets sharing any event ID with `train_event_ids` or `test_event_ids` (`CAL_DATA_LEAKAGE_DETECTED`).
  - Computes pre- vs post-calibration Brier score, Expected Calibration Error (ECE), Max Calibration Error (MCE), and 10-bin reliability diagram coordinates.
  - **OOD & Uncertainty Abstention:** Flags non-finite inputs, negative precipitation, Lead outside `1–9`, feature z-score deviations > `ood_zscore_limit`, or out-of-range multipliers -> forces fail-closed `ABSTAIN`.
  - Enforces approved semantics: `TRUST` returns exact wording **`"NO ELEVATED BUST SIGNAL"`**; every outcome includes `SAFE_PIPELINE_DISCLAIMER` stating `P(BUST)` is **NOT** flood probability.

---

## 2. Verification Evidence

- **Test Suite:** [test_training_and_calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_training_and_calibration.py) & [test_end_to_end_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_end_to_end_pipeline.py).
