# CASTGUARD Phase 5 — Handoff Contract to Phase 6

**Contract Version:** `phase5_handoff_v1`  
**Prerequisite Manifest:** [`PHASE_5_HANDOFF_MANIFEST.json`](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/handoff/PHASE_5_HANDOFF_MANIFEST.json)  
**Readiness Status:** Software pipeline `COMPLETE` (synthetic verified); **Production model artifacts `NOT_READY` (`C4=OPEN`, `C5=OPEN`, `P5-SPLIT-POLICY=PROPOSED`, `P5-LGBM-CFG=PROPOSED`)**.

## 1. Downstream Consumption Rules for Phase 6 (Post-Phase-5 Serving / Calibration Integration)

1. **Strict Compatibility Enforcement:** Consumers MUST validate loaded bundles through `ImmutableModelRegistry.load_and_verify()` (`assert_bundle_compatibility`), ensuring exact match on:
   - `feature_schema_version == "4.7_feature_schema_v1"`
   - `target_version` & `label_version` (from owner-approved C4)
   - `calibrator.base_model_sha256 == lightgbm_model.artifact_sha256`
   - All SHA-256 checksums in `file_checksums`.
2. **Production Serving Block:** Any bundle with `is_synthetic_non_production=true` or `approval_status != "APPROVED_PRODUCTION"` MUST trigger fail-closed abstention (`ABSTAIN`) in production inference routes.
3. **Zero Re-Training in Serving:** Online scoring MUST ONLY invoke `LightGBMTrainer.predict_proba()` + `CalibratorFitter.transform()` without touching `fit()` methods or mutating persisted medians/thresholds.
4. **Prohibited Actions Before Owner Approval:** Do NOT start Phase 6–8 execution until authorized, do NOT resolve C4/C5 without Project Owner sign-off, and do NOT claim real scientific skill from synthetic runs.
