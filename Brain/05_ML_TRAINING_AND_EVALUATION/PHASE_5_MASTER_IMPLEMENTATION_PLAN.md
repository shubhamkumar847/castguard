# CASTGUARD — Phase 5 Master Implementation Plan (`5.1`–`5.10`)

**Date:** `2026-12-03` | **Scope:** Three-Part Implementation (`5.1–5.3`, `5.4–5.5`, `5.6–5.10`)  
**Pre-Execution Audit:** [PHASE_5_PRE_EXECUTION_AUDIT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PHASE_5_PRE_EXECUTION_AUDIT.md)

---

## 1. Execution Sequence (Strict Dependency Order)

1. **Part 1 — Evaluation Foundation (`5.1–5.3`):**
   - `5.1` Event-aware chronological purged splitting & group safeguards (`backend/model_training/splitting.py`)
   - `5.2` Historical training-only prevalence baseline (`backend/model_training/baselines/historical.py`)
   - `5.3` Immutable spread-only logistic baseline (`backend/model_training/baselines/spread_only.py`)
   - **Gate:** Validate Part 1 & author `PART_1_EVALUATION_FOUNDATION/PHASE_5_PART_1_FINAL_REPORT.md` before finalizing Part 2.
2. **Part 2 — Model Training & Comparison (`5.4–5.5`):**
   - `5.4` Gated LightGBM training pipeline over `4.7_feature_schema_v1` + `configs/lightgbm_config.yaml` (`PROPOSED`) (`backend/model_training/lightgbm_trainer.py`)
   - `5.5` Identical untouched-test model comparison engine (`Historical`, `Spread-Only`, `LightGBM`) (`backend/model_training/comparison.py`)
   - **Gate:** Validate Part 2 & author `PART_2_MODEL_TRAINING_AND_COMPARISON/PHASE_5_PART_2_FINAL_REPORT.md` before finalizing Part 3.
3. **Part 3 — Calibration, Evaluation & Artifact Management (`5.6–5.10`):**
   - `5.6` Validation-only Platt/Isotonic calibration with insufficient-sample guard (`backend/model_training/calibration.py`)
   - `5.7` Transparent prevalence-anchored metrics (`backend/model_training/metrics.py`)
   - `5.8` Reliability diagram PNG + `calibration_bins.csv` + `calibration_metrics.json` (`backend/model_training/calibration_review.py`)
   - `5.9` Checksummed full-lineage model package builder (`backend/model_training/artifact_packager.py`)
   - `5.10` Immutable version & compatibility registry (`backend/model_training/versioning.py`)
   - **Gate:** Validate Part 3 & author `PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_PART_3_FINAL_REPORT.md`, final tests & handoff.
