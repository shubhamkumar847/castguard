# CASTGUARD Phase 5.6 — Validation-Only Probability Calibration Report

**Module:** [`calibration.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration.py)  
**Test Suite:** [`test_calibration.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_calibration.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.6_probability_calibration_v1`) |
| Testing | `PASSED` (`2/2` tests in `test_calibration.py`, synthetic fixtures) |
| Scientific approval | `PROPOSED` (pending `C4`/`C5` owner approval & real validation samples) |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Supports post-hoc **Platt scaling** (logistic calibration on logits) and **Isotonic regression** (monotone piecewise linear thresholds) fitted strictly on validation partition probabilities (`val_partition_sha256` verified).
- Fails closed on mismatched partitions (`VAL_PARTITION_MISMATCH`), insufficient validation samples (`INSUFFICIENT_VAL_SAMPLES_FOR_CALIBRATION`), or single-class validation targets (`SINGLE_CLASS_VAL_LABELS_FOR_CALIBRATION`).
- Persists JSON-serializable `FittedCalibratorArtifact` linked via `base_model_sha256` and `split_manifest_sha256`.
