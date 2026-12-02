# CASTGUARD — Phase 4.7 Feature Schema Report

**Subphase:** `4.7` — Feature Schema Definition | **Status:** **`DONE`** *(Schema & Export Complete; Real-Data Multi-Year Eval Blocked on `C5`)*  
**Version:** `4.7_feature_schema_v1` | **Module:** [feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py) | **JSON Contract:** [feature_schema.json](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.json)

---

## 1. Authoritative Schema Overview

Defines an ordered, deduplicated contract of **28** governed fields (`18` `model_input` predictors and `10` `quality_metadata` indicators) compatible with:
- Part 1 handoff (`compatible_part2_contract_versions: ["4.7_feature_schema_v1"]`) via [PHASE_4_PART_1_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_1_HANDOFF_MANIFEST.json).
- Phase 3 runtime/training inference (`PHASE3_CAUSAL_V1_COLUMNS`: `lead_day`, `fcst_c00_mm`, `fcst_ens_mean_mm`, `fcst_ens_std_mm`, `fcst_ens_min_mm`, `fcst_ens_max_mm`, `fcst_ens_iqr_mm`) via `Part2FeatureOutput.to_phase3_causal_v1()`.

## 2. Safeguards

- `FeatureSchemaContract` bans duplicate feature names (`DUPLICATE_FEATURE_NAME`) and computes canonical `schema_sha256`.
- `FeatureValidator` rejects undocumented extra keys (`UNDOCUMENTED_FEATURES`), missing keys (`MISSING_SCHEMA_KEYS`), out-of-order columns (`INCORRECT_FEATURE_ORDER`), and disallowed nulls (`NULL_DISALLOWED`) without arbitrary imputation.
