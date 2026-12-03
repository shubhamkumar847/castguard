# CASTGUARD Phase 6.9 — Centralized Reason-Code Registry Report

- **Objective:** Establish a single versioned, duplicate-free, machine-readable reason-code catalog spanning `INPUT`, `TIMESTAMP`, `UNIT`, `ENSEMBLE`, `SCOPE`, `SCHEMA`, `MODEL`, `TARGET`, `CALIBRATOR`, `ARTIFACT`, `POLICY`, `PREDICTION`, `EVIDENCE`, `DECISION`, and `SYSTEM`.
- **Files Created:** [`reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/reason_codes.py), [`test_reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_reason_codes.py).
- **Implementation Details:** Enforces unique `code` and `stable_id` (`DUPLICATE_REASON_CODE` / `DUPLICATE_STABLE_ID`), records `severity`, `trigger_condition`, `expected_behavior`, `requires_abstain`, and `doc_ref` for all canonical runtime reason codes.
- **Tests & Results:** `1/1` suite passed in `test_reason_codes.py` confirming `>=35` registered entries, severity/description completeness, duplicate rejection, and ABSTAIN requirement resolution.
- **Final Status:** Implementation: `COMPLETE` | Testing: `PASSED (1/1)` | Scientific Approval: `ALIGNED_CONTRACT` | Production Readiness: `ACTIVE`.
