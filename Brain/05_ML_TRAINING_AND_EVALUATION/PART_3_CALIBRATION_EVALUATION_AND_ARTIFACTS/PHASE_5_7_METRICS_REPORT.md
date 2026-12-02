# CASTGUARD Phase 5.7 — Prevalence-Anchored Performance Metrics Report

**Module:** [`metrics.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/metrics.py)  
**Test Suite:** [`test_metrics.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_metrics.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.7_performance_metrics_v1`) |
| Testing | `PASSED` (`3/3` tests in `test_metrics.py`) |
| Scientific approval | `PROPOSED` |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Safeguards Implemented

- Computes Brier score, Brier Skill Score (BSS), PR-AUC paired strictly with `positive_prevalence`, Precision, Recall, confusion matrix counts (`tp`, `fp`, `tn`, `fn`), and `missing_excluded_count`.
- Undefined metrics (`pr_auc` on single-class labels, `precision` on `TP+FP == 0`, `recall` on `TP+FN == 0`, `brier_skill_score` on zero reference Brier) return `None` with explicit entries in `limitation_notices` rather than misleading `0.0` defaults.
- Annotates `UNCALIBRATED_SCORES_WARNING` whenever evaluating raw probabilities and `SYNTHETIC_NON_PRODUCTION_FIXTURE_ONLY` on synthetic validation runs.
