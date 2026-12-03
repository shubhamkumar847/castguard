# CASTGUARD Phase 5.8 — Calibration Review & Reliability Diagram Exports Report

**Module:** [`calibration_review.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration_review.py)  
**Test Suite:** [`test_calibration_review.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_calibration_review.py)  
**Synthetic Validation Evidence:** [`calibration_bins.csv`](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth/calibration_bins.csv), [`calibration_metrics.json`](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth/calibration_metrics.json), [`reliability_diagram.png`](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth/reliability_diagram.png)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.8_calibration_review_v1`) |
| Testing | `PASSED` (`1/1` test + synthetic bundle generation) |
| Scientific approval | `PROPOSED` |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Compares uncalibrated vs calibrated ECE, MCE, and Brier score across configurable bins via shared `compute_ece_and_bins()`.
- Flags sparse (`0 < count < sparse_bin_threshold`) and empty (`count == 0`) probability bins explicitly in both CSV and JSON exports.
- Renders a deterministic pure-Python RGB PNG (`reliability_diagram.png`) with valid PNG IHDR/IDAT/IEND chunks and zero matplotlib dependency.
- On the explicitly flagged synthetic validation fixture (`17` valid test samples, `0` scientific skill claimed): uncalibrated ECE `0.0169` -> calibrated ECE `0.0075`.
