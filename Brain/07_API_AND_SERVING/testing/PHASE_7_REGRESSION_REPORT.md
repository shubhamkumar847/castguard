# CASTGUARD Phase 7 — Full Repository Regression Report

**Command:** `.venv\Scripts\python.exe -m pytest backend/tests backend/model_training/tests -v`  
**Result:** **`143 passed, 1 warning in 40.64s`** (0 failures, 0 skipped)

- **Existing Phase 0–6 Suites Preserved (`132` tests):** `23` Phase 0 + `20` Phase 1 + `31` Phase 3 + `14` Phase 4 + `23` Phase 5 + `21` Phase 6 tests all pass unchanged or strengthened (`REM-01` added 2 path/traceback leak checks to `test_response_invariants.py`).
- **New Phase 7 Tests (`11` tests):** `backend/tests/phase7/*` all passed.
- **Single Warning:** Pre-existing `StarletteDeprecationWarning` on `fastapi/testclient.py`.
