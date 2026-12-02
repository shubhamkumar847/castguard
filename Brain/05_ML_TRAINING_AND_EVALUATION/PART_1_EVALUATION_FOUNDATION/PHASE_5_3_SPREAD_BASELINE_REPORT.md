# CASTGUARD Phase 5.3 — Immutable Spread-Only Logistic Baseline Report

**Module:** [`spread_only.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/baselines/spread_only.py)  
**Test Suite:** [`test_spread_baseline.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_spread_baseline.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.3_spread_only_baseline_v1`) |
| Testing | `PASSED` (`2/2` tests in `test_spread_baseline.py`, synthetic fixtures) |
| Scientific approval | `PROPOSED` (pending `C4`/`C5` owner resolution) |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Restricts predictors strictly to `APPROVED_SPREAD_FEATURES = ("fcst_ens_std_mm", "fcst_ens_iqr_mm", "fcst_ens_range_mm", "fcst_pairwise_mad_mm")` and rejects any non-spread feature (`UNSUPPORTED_SPREAD_FEATURES`).
- Fits `SimpleImputer(strategy="median")`, `StandardScaler()`, and `LogisticRegression` exclusively on training records with non-missing `y_bust`.
- Freezes parameters inside immutable `FrozenSpreadBaselineArtifact` (`config_digest`, `artifact_sha256`); calling `fit_and_freeze()` again on the same estimator raises `BASELINE_FROZEN_IMMUTABLE`.
- Retains an explicit calibration disclaimer: spread-only logistic scores are NOT calibrated forecast reliability probabilities.
