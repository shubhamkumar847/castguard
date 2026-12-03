# CASTGUARD Phase 5 — Test Report

**Runner:** `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe -m pytest`  
**Phase 5 Test Result:** `23 passed in 7.18s` (0 failures, 0 skipped, 0 warnings)  
**Full Repository Regression Result:** `111 passed, 1 warning in 36.24s` (pre-existing `StarletteDeprecationWarning` on `TestClient` only)

## 1. Phase 5 Suite Breakdown (`23` Tests)

| Test File | Scope | Passed | Evidence |
| :--- | :--- | :--- | :--- |
| [`test_splitting.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_splitting.py) | 5.1 Chronological split, `>=9d` purge gap, group integrity, C4/C5 gates, leakage rejection | `4/4` | Synthetic fixtures |
| [`test_historical_baseline.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_historical_baseline.py) | 5.2 Train-only prior, zero-pos/zero-neg notes, fail-closed empty/missing guards | `3/3` | Synthetic fixtures |
| [`test_spread_baseline.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_spread_baseline.py) | 5.3 Spread-only predictor restriction, frozen immutability, single-class guard | `2/2` | Synthetic fixtures |
| [`test_lightgbm_training.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_lightgbm_training.py) | 5.4 Config loading, deterministic booster, 19 `model_input` cols, production gates | `4/4` | Synthetic fixtures |
| [`test_model_comparison.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_model_comparison.py) | 5.5 Identical held-out test comparison, partition/provenance mismatch rejection | `2/2` | Synthetic fixtures |
| [`test_metrics.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_metrics.py) | 5.7 Prevalence-anchored Brier/BSS/PR-AUC, `None` undefined safety, bad-prob guard | `3/3` | Synthetic fixtures |
| [`test_calibration.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_calibration.py) | 5.6 Validation-only Platt & Isotonic fit, test-partition & insufficient/single-class guards | `2/2` | Synthetic fixtures |
| [`test_calibration_review.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_calibration_review.py) | 5.8 CSV, JSON, PNG reliability diagram export & binary header validation | `1/1` | Synthetic fixtures |
| [`test_artifact_packaging.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_artifact_packaging.py) | 5.9 Complete bundle packaging, SHA-256 verification, zero-secret checks | `1/1` | Synthetic fixtures |
| [`test_model_versioning.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_model_versioning.py) | 5.10 Append-only immutability, schema/target checks, tamper checksum detection | `1/1` | Synthetic fixtures |
