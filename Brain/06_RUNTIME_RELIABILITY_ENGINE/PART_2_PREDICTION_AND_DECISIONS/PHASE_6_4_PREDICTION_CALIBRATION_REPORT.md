# CASTGUARD Phase 6.4 — Prediction & Calibration Service Report

- **Objective:** Construct approved `4.7_feature_schema_v1` features, execute persisted LightGBM inference, apply compatible validation-fitted calibration, and guarantee raw scores are never exposed as calibrated `p_bust`.
- **Reused Components:** `Phase4Part2Pipeline` ([part2_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/part2_pipeline.py)), `LightGBMTrainer.predict_proba` ([lightgbm_trainer.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/lightgbm_trainer.py)), `CalibratorFitter.transform` ([calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration.py)).
- **Files Created:** [`prediction_service.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/inference/prediction_service.py), [`calibration_service.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/inference/calibration_service.py), [`test_prediction.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_prediction.py).
- **Contracts:** `run_raw_model_prediction(...) -> RawPredictionOutcome`; `apply_runtime_calibration(...) -> CalibrationOutcome`.
- **Tests & Results:** `2/2` test functions in `test_prediction.py` (`15/15` Part 1–2 total) covering verified synthetic inference, model exceptions, calibrator missing/incompatible/exception paths, non-finite outputs, and out-of-range outputs.
- **Limitations & Blockers:** Only synthetic test bundle (`v0.1.0-synth`) verified; production artifacts blocked pending `C4`/`C5`/`P5-LGBM-CFG`.
- **Final Status:** Implementation: `COMPLETE` | Testing: `PASSED (2/2)` | Scientific Approval: `PROPOSED` | Production Readiness: `BLOCKED`.
