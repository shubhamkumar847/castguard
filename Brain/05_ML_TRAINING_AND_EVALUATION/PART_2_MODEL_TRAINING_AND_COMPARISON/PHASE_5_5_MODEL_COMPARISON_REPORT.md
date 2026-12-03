# CASTGUARD Phase 5.5 — Identical Held-Out Test Model Comparison Report

**Module:** [`comparison.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/comparison.py)  
**Test Suite:** [`test_model_comparison.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_model_comparison.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.5_model_comparison_v1`) |
| Testing | `PASSED` (`2/2` tests in `test_model_comparison.py`, synthetic fixtures) |
| Scientific approval | `PROPOSED` |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Compares **Historical Baseline**, **Spread-Only Baseline**, and **LightGBM Classifier** on the exact same held-out valid `(event_id, cell_index)` test set verified against `SplitManifest.test.partition_sha256`.
- Enforces identical `train_partition_sha256`, `target_version`, and `label_version` across all 3 models before evaluation.
- Reports prevalence-anchored metrics via shared [`metrics.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/metrics.py) with explicit Brier and PR-AUC deltas and `SYNTHETIC_NON_PRODUCTION_COMPARISON` disclaimer when using synthetic fixtures.
