# CASTGUARD Phase 7 — Test Report

**Phase 7 Subset + API/Security Command:** `.venv\Scripts\python.exe -m pytest backend/tests/phase7 backend/tests/phase3/test_runtime_scoring_api.py backend/tests/test_app_health_and_security.py -v` (`18 passed, 1 warning in 10.26s`)  
**Full Combined Suite:** `143 passed, 1 warning in 40.64s` (`11` new Phase 7 tests + `132` existing Phase 0–6 tests)

| Test Module | Coverage (`7.1–7.12`) | Passed | Verified Assertions |
| :--- | :--- | :--- | :--- |
| [`test_architecture_and_schemas.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_architecture_and_schemas.py) | `7.1`, `7.2`, `7.3` | `3/3` | AST route isolation (zero ML training/raw data), safe `case_id` regex, extra label/path rejection, canonical Phase 7 response fields |
| [`test_case_repository.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_case_repository.py) | `7.4` | `2/2` | Sealed case SHA-256 verification, separate offline verification lookup isolation, unknown (`UnknownCaseError`), traversal (`InvalidCaseIdError`), duplicate, manifest tampering |
| [`test_model_loader.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_model_loader.py) | `7.5` | `2/2` | Cache reuse & tamper invalidation, `ARTIFACT_SYNTHETIC_IN_PROD`, missing dir sanitization |
| [`test_orchestration_and_provenance.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_orchestration_and_provenance.py) | `7.6`, `7.7`, `7.8` | `2/2` | Full replay ordering, schema mismatch halt, fail-closed prod `ABSTAIN`, non-secret provenance & correlation ID |
| [`test_health_and_readiness.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_health_and_readiness.py) | `7.9` | `1/1` | `/health` liveness vs `/readiness` component states (`not_ready`/`ready`), zero path/secret leaks |
| [`test_api_score_errors_and_openapi.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase7/test_api_score_errors_and_openapi.py) | `7.10`, `7.11`, `7.12` | `1/1` | Known case `200 ABSTAIN`, out-of-scope `ABSTAIN`, `404`, `400`, `422`, `503`, synthetic TRUST replay, OpenAPI schemas |
