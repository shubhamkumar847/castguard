# CASTGUARD Phase 7.10 — Hardened Score Endpoint Report

- **Objective:** Consolidate `POST /api/v1/reliability/score` as the single deterministic reliability endpoint supporting `CaseReplayScoreRequest` alongside backward-compatible `ReliabilityScoreRequest`.
- **Files Modified:** [`reliability.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/reliability.py), [`reliability_service.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/reliability_service.py).
- **Test File:** [`test_api_score_errors_and_openapi.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_api_score_errors_and_openapi.py).
- **Migration Note:** Clients should prefer `{"case_id": "...", "expected_feature_schema_version": "4.7_feature_schema_v1"}`; legacy inline payloads (`ReliabilityScoreRequest`) remain supported cleanly without breaking existing consumers.
- **Status:** Implementation: `COMPLETE` | Testing: `PASSED` | Scientific Approval: `PROPOSED` | Production Readiness: `BLOCKED` (`C4`, `C5`, fail-closed `ABSTAIN` active).
