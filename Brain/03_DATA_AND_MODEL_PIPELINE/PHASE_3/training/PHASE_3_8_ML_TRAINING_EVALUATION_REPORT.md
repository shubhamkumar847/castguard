# CASTGUARD — Subphase 3.8 Report: ML Model Training & Evaluation

**Subphase ID:** `3.8`  
**Honest Completion Status:** **`IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (for Production ML Pending `C4`, `C5` & Multi-Year Dataset)**  
**Why Not Marked `DONE`:** **`C4` (`OPEN`)**, **`C5` (`OPEN`)**, and workspace Phase 0 data comprises only `12` correlated July 2019 events (`59,568` spatial rows from one monsoon spell). **Zero scientific model skill is claimed.**

---

## 1. Implemented Functionality

- **Module:** [training.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/training.py) (`ModelTrainingPipeline`, `ModelTrainingConfig`, `LabeledTrainingSample`, `TrainedModelArtifact`, `TrainingRunReport`, `split_chronological_by_event`, `evaluate_predictions`, `save_model_artifact`, `load_and_verify_model_artifact`, `predict_from_booster_str`)
- **Genuine LightGBM & Baseline Execution:**
  - Trains `lightgbm.LGBMClassifier` (`lightgbm==4.7.0`) strictly over causal `FEATURE_SCHEMA_VERSION = "causal_v1"` (`7` predictors: `lead_day`, `fcst_c00_mm`, `fcst_ens_mean_mm`, `fcst_ens_std_mm`, `fcst_ens_min_mm`, `fcst_ens_max_mm`, `fcst_ens_iqr_mm`) from all `5` approved `C1` members.
  - Compares against `DummyClassifier(strategy="prior")` (climatology prior baseline) and `LogisticRegression` (ensemble spread baseline).
  - Enforces event-aware 4-way chronological split (`train`, `cal`, `val`, `test`) with `purge_gap_days >= 9` (`C2` Lead 1–9 bound) and asserts strict split disjointness.
  - Handles class imbalance via training-only `scale_pos_weight`, checks finite features, records random seeds, hyperparameters, training feature statistics (`feature_stats`), dataset SHA-256, and booster string SHA-256 checksums (`MODEL_ARTIFACT_CORRUPT` on tampering).
  - Emits sample-level & event-level metrics: Precision, Recall, F1, PR-AUC, ROC-AUC, Brier Score, Confusion Matrix `(TN, FP, FN, TP)`, `mean_event_brier`, and `event_level_hit_rate`.

---

## 2. Scientific Limitations & Governance Gates

- `ModelTrainingConfig.assert_permitted()` enforces **hard fail-closed blocking**:
  1. `C4_C5_OPEN`: blocks non-synthetic training while either `C4` or `C5` is `OPEN`.
  2. `INSUFFICIENT_INDEPENDENT_EVENTS`: explicitly rejects datasets with `< min_independent_events` (e.g., Phase 0's `12` correlated events).
- Synthetic fixture tests verify code correctness and pipeline wiring only and stamp `is_synthetic_non_production=True` and `scientific_skill_claimed=False`.

---

## 3. Verification Evidence

- **Test Suite:** [test_training_and_calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_training_and_calibration.py) & [test_end_to_end_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_end_to_end_pipeline.py).
