# CASTGUARD Phase 5 Final Report — ML Training, Baseline Evaluation, Calibration & Versioning

**Scope:** Subphases `5.1`–`5.10` across Parts 1–3 (`backend/model_training/`).  
**Overall Verdict:** Software architecture and end-to-end offline ML/calibration/packaging pipeline are **`COMPLETE` and verified (`23/23` Phase 5 tests; `111/111` combined tests)**. Scientific training, calibration sign-off, real data readiness, and production deployment remain explicitly **`BLOCKED`** pending Project Owner resolution of **`C4`**, **`C5`**, `P5-SPLIT-POLICY`, and `P5-LGBM-CFG`.

---

## 1. Per-Subphase Five-Dimension Status Table

| Subphase | Name | Implementation | Testing | Scientific Approval | Data Readiness | Production Readiness | Primary Module & Report |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `5.1` | Chronological Split & Grouping | `COMPLETE` | `PASSED (4/4)` | `PROPOSED` (`P5-SPLIT-POLICY`) | `BLOCKED` | `BLOCKED` | [`splitting.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/splitting.py), [`PHASE_5_1_SPLIT_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_1_EVALUATION_FOUNDATION/PHASE_5_1_SPLIT_REPORT.md) |
| `5.2` | Historical Prevalence Baseline | `COMPLETE` | `PASSED (3/3)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`historical.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/baselines/historical.py), [`PHASE_5_2_HISTORICAL_BASELINE_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_1_EVALUATION_FOUNDATION/PHASE_5_2_HISTORICAL_BASELINE_REPORT.md) |
| `5.3` | Spread-Only Logistic Baseline | `COMPLETE` | `PASSED (2/2)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`spread_only.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/baselines/spread_only.py), [`PHASE_5_3_SPREAD_BASELINE_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_1_EVALUATION_FOUNDATION/PHASE_5_3_SPREAD_BASELINE_REPORT.md) |
| `5.4` | Gated LightGBM Training | `COMPLETE` | `PASSED (4/4)` | `PROPOSED` (`P5-LGBM-CFG`) | `BLOCKED` | `BLOCKED` | [`lightgbm_trainer.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/lightgbm_trainer.py), [`PHASE_5_4_LIGHTGBM_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_2_MODEL_TRAINING_AND_COMPARISON/PHASE_5_4_LIGHTGBM_REPORT.md) |
| `5.5` | Identical Test Model Comparison | `COMPLETE` | `PASSED (2/2)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`comparison.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/comparison.py), [`PHASE_5_5_MODEL_COMPARISON_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_2_MODEL_TRAINING_AND_COMPARISON/PHASE_5_5_MODEL_COMPARISON_REPORT.md) |
| `5.6` | Validation-Only Calibration | `COMPLETE` | `PASSED (2/2)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`calibration.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration.py), [`PHASE_5_6_CALIBRATION_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_6_CALIBRATION_REPORT.md) |
| `5.7` | Prevalence-Anchored Metrics | `COMPLETE` | `PASSED (3/3)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`metrics.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/metrics.py), [`PHASE_5_7_METRICS_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_7_METRICS_REPORT.md) |
| `5.8` | Calibration Review & Exports | `COMPLETE` | `PASSED (1/1)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`calibration_review.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration_review.py), [`PHASE_5_8_CALIBRATION_REVIEW_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_8_CALIBRATION_REVIEW_REPORT.md) |
| `5.9` | Reproducible Artifact Packaging | `COMPLETE` | `PASSED (1/1)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`artifact_packager.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/artifact_packager.py), [`PHASE_5_9_ARTIFACT_PACKAGING_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_9_ARTIFACT_PACKAGING_REPORT.md) |
| `5.10` | Immutable Versioning & Registry | `COMPLETE` | `PASSED (1/1)` | `PROPOSED` | `BLOCKED` | `BLOCKED` | [`versioning.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/versioning.py), [`PHASE_5_10_VERSIONING_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_10_VERSIONING_REPORT.md) |

---

## 2. Preserved Governance & Open Blockers

- **Approved Baseline Preserved:** `C1 = Option A`, `C2 = Option A`, `C3 = Option A`.
- **Open Blockers Unmodified:** `C4 = OPEN`, `C5 = OPEN`, `AUD-013 = UNRESOLVED`.
- **New Owner Approval Items Logged:** `P5-SPLIT-POLICY` (chronological 60/20/20 + `>=9d` purge policy) and `P5-LGBM-CFG` ([`lightgbm_config.yaml`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/configs/lightgbm_config.yaml)), tracked in [`PHASE_5_APPROVAL_AND_BLOCKER_REGISTER.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PHASE_5_APPROVAL_AND_BLOCKER_REGISTER.md).

## 3. Verification & Handoff Cross-References

- Part Reports: [`PHASE_5_PART_1_FINAL_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_1_EVALUATION_FOUNDATION/PHASE_5_PART_1_FINAL_REPORT.md), [`PHASE_5_PART_2_FINAL_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_2_MODEL_TRAINING_AND_COMPARISON/PHASE_5_PART_2_FINAL_REPORT.md), [`PHASE_5_PART_3_FINAL_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PART_3_CALIBRATION_EVALUATION_AND_ARTIFACTS/PHASE_5_PART_3_FINAL_REPORT.md)
- Testing & Reproducibility: [`PHASE_5_TEST_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/testing/PHASE_5_TEST_REPORT.md), [`PHASE_5_REGRESSION_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/testing/PHASE_5_REGRESSION_REPORT.md), [`PHASE_5_REPRODUCIBILITY_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/testing/PHASE_5_REPRODUCIBILITY_REPORT.md)
- Handoff Contract & Manifest: [`PHASE_5_HANDOFF_CONTRACT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/handoff/PHASE_5_HANDOFF_CONTRACT.md), [`PHASE_5_HANDOFF_MANIFEST.json`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/handoff/PHASE_5_HANDOFF_MANIFEST.json)
