# CASTGUARD — Phase 4.13 Missingness & Data-Quality Report

**Subphase:** `4.13` — Missingness & Data-Quality Features | **Status:** **`IMPLEMENTED` (`WORKABLE`)**  
**Module:** [data_quality.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/data_quality.py)

---

## 1. Explicit Quality Accounting

`assess_forecast_data_quality()` separates missing, invalid, spatial, temporal, and zero values without silent imputation:
- **Zero vs Missing vs Invalid:** `0.0 mm` enters `valid_members`; absent/`None` enters `missing_members`; `NaN`/`Inf`/negative/`bool`/non-numeric enters `invalid_members`.
- **Metadata Emitted:** `valid_member_count`, `missing_member_count`, `valid_member_fraction`, `invalid_value_count`, `spatial_valid`, `temporal_aligned`, `source_quality_ok`, and ternary `feature_status` (`"COMPLETE"`, `"PARTIAL"`, `"INVALID"`).
- Rejects unapproved extra member names (e.g., Operational GEFS `gep05`/`p05`) with `UNAPPROVED_ENSEMBLE_MEMBERS`.
