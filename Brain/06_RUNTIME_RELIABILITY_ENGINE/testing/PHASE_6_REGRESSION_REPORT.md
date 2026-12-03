# CASTGUARD Phase 6 — Full Repository Regression Report

**Command:** `.venv\Scripts\python.exe -m pytest backend/tests backend/model_training/tests -v`  
**Result:** **`132 passed, 1 warning in 39.19s`** (0 failures, 0 skipped)

- **Existing Phase 0–5 Baseline:** `111/111` passed (`23` Phase 0 + `20` Phase 1 + `31` Phase 3 + `14` Phase 4 + `23` Phase 5) — zero regressions, zero weakened assertions, zero removed tests.
- **New Phase 6 Runtime Suite:** `21/21` passed across `backend/tests/runtime/`.
- **Single Warning:** Pre-existing `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated` from `fastapi/testclient.py` (unrelated to Phase 6 code).
- **Circular Import Remediation Verified:** Cold startup import `from backend.app.main import app; app.openapi()` now succeeds cleanly (`OPENAPI_PATHS_OK: 4`) after converting circular eager imports in `backend/app/schemas/reliability.py` and `backend/app/services/reliability_service.py` to runtime/function-scoped imports.
