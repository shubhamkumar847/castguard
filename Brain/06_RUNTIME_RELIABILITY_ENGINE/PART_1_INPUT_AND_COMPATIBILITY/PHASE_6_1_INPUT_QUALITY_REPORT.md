# CASTGUARD Phase 6.1 — Input Quality Validation Report

- **Objective:** Validate required runtime fields, completeness/finiteness, physical units, UTC timestamps/causality (`t_avail <= t0`), and exact 5-member ensemble integrity (`c00, p01..p04`) cleanly without silent imputation or crashing.
- **Scope:** Standalone runtime validation layer + structured failure taxonomy mapped to canonical reason codes (`6.9`).
- **Existing Components Reused:** `FEATURE_SCHEMA_VERSION` & `AUTHORITATIVE_FEATURE_SCHEMA` ([feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py)), `assert_no_nested_leakage` ([leakage_guard.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/leakage_guard.py)), `FORBIDDEN_FUTURE_OR_TARGET_FIELDS` & `validate_temporal_matching` ([validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py)).
- **Files Created:** [`reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/reason_codes.py), [`runtime_request.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/contracts/runtime_request.py), [`input_quality.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/validation/input_quality.py), [`test_input_quality.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_input_quality.py).
- **Files Modified:** None.
- **Contracts:** Accepts untrusted raw dicts or `RuntimeEvaluationRequest`, returns `InputValidationResult` (`valid`, `validation_status`, `missing_fields`, `invalid_fields`, `unit_errors`, `timestamp_errors`, `ensemble_errors`, `missingness_summary`, `reason_codes`, `validation_warnings`).
- **Assumptions & Dependencies:** `P6-ASM-02`, `P6-ASM-03`, `C1–C3` (`APPROVED`). No unresolved implementation blocker.
- **Tests & Results:** `.venv\Scripts\python.exe -m pytest backend/tests/runtime/test_input_quality.py -v` (`4/4` passed within Part 1 `9/9` suite): valid payload, missing/null, NaN/Inf/negative, incompatible units, invalid/naive timestamps, `03:00Z` mismatch, future leakage, duplicate/missing/unexpected ensemble members, and incomplete precomputed features.
- **Known Limitations & Blockers:** Production operational deployment awaits downstream C4/C5 gates.
- **Final Status:** Implementation: `COMPLETE` | Testing: `PASSED (4/4)` | Scientific Approval: `ALIGNED_C1_C3` | Production Readiness: `BLOCKED` (downstream gates).
