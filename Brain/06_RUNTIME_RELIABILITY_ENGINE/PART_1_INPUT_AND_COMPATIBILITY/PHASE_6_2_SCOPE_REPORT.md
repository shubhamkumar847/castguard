# CASTGUARD Phase 6.2 — Supported Scope Validation Report

- **Objective:** Enforce approved `C1`, `C2`, and `C3` (`Option A`) boundaries explicitly without silent basin mapping, product substitution, lead shifting, or spatial interpolation.
- **Scope:** Validates basin, 129×135 lattice cell coordinates, 4,964 valid Indian mainland cell mask separation, product (`GEFSv12_reforecast`), product version, variable (`apcp_sfc`), lead days `1–9`, `0.25°` resolution, 5-member ensemble config, and 2000–2019 archive coverage.
- **Existing Components Reused:** `APPROVED_C1_*`, `APPROVED_C2_LEAD_DAYS`, `APPROVED_C3_*`, `APPROVED_IMD_SHAPE` ([contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py)).
- **Files Created:** [`scope_validator.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/validation/scope_validator.py), [`test_scope_validator.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_scope_validator.py).
- **Files Modified:** None.
- **Contracts:** `validate_supported_scope(request, config=..., approved_cell_ids=...) -> ScopeValidationResult`.
- **Assumptions & Dependencies:** `C1–C3` (`APPROVED`), `P6-ASM-03`.
- **Tests & Results:** `2/2` test suites in `test_scope_validator.py` (covering supported baseline + all 13 out-of-scope rejection vectors including `in_valid_cell_mask=False` & `approved_cell_ids` subset checks).
- **Known Limitations & Blockers:** Multi-year `2000–2019` dynamic IMD mask consistency check remains pending bulk data under `C5`.
- **Final Status:** Implementation: `COMPLETE` | Testing: `PASSED (2/2)` | Scientific Approval: `ALIGNED_C1_C3` | Production Readiness: `BLOCKED` (`C5` mask QA).
