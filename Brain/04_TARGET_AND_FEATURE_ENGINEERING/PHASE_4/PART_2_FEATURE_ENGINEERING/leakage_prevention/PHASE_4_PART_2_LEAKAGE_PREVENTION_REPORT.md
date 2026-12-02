# CASTGUARD — Phase 4.14 Leakage Prevention Report

**Subphase:** `4.14` — Strict Issue-Time Causality & Leakage Control | **Status:** **`DONE`** *(Centralized Guard & Adversarial Suite Verified)*  
**Module:** [leakage_guard.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/leakage_guard.py)

---

## 1. Centralized Enforcement Rules

- Extends Phase 3 `FORBIDDEN_FUTURE_OR_TARGET_FIELDS` and Part 1 `forbidden_feature_fields` into `EXTENDED_FORBIDDEN_FEATURE_FIELDS`.
- `enforce_strict_causality()` enforces fail-closed:
  1. Timezone-aware UTC `issue_time_utc` and explicit `feature_available_utc <= t0`.
  2. Explicit source provenance timestamps `<= t0` (missing source timestamps rejected).
  3. Earlier cycle causality (`prior_cycle_init_utc < t0` AND `prior_cycle_available_utc <= t0`).
  4. Deep recursive dictionary/list/tuple scan (`assert_no_nested_leakage`) catching nested observations/labels (`{"verification": {"obs_imd_mm": ...}}`).
