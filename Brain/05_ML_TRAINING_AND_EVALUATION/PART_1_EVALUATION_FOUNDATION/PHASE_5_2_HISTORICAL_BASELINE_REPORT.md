# CASTGUARD Phase 5.2 — Historical Training-Only BUST Prevalence Baseline Report

**Module:** [`historical.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/baselines/historical.py)  
**Test Suite:** [`test_historical_baseline.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_historical_baseline.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.2_historical_baseline_v1`) |
| Testing | `PASSED` (`3/3` tests in `test_historical_baseline.py`, synthetic fixtures) |
| Scientific approval | `PROPOSED` (framework implemented; scientific threshold `C4` still `OPEN`) |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Fits constant prior `p_historical = positive_count / valid_train_count` exclusively on `train_records` where `y_bust is not None`.
- Preserves and records `missing_excluded_count`, `target_version`, `label_version`, `train_partition_sha256`, and `is_synthetic_non_production`.
- Explicitly flags `ZERO_POSITIVE_TRAIN_LABELS`, `ZERO_NEGATIVE_TRAIN_LABELS`, or `NOMINAL_MIXED_PREVALENCE` in `regime_note`.
- Fails closed on empty training records, mixed target/label versions, or zero valid labels.
