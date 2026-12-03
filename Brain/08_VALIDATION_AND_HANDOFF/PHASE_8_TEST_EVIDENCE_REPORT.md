# CASTGUARD Phase 8 — Test & Clean Environment Verification Report

## 1. Isolated Clean Environment Proof (`8.1`)

- **Command Executed:** Created fresh isolated venv in `%TEMP%\castguard_p8_venv` using base `C:\Users\RUPANJAN\AppData\Local\Programs\Python\Python311\python.exe`, installed `requirements.txt` (`46` pinned packages), ran `pip check`, cold OpenAPI import, and pytest verification (`test_architecture_and_schemas.py`), then removed the temp venv.
- **Exact Output:** `No broken requirements found.`, `CLEAN_VENV_OPENAPI: 4`, `3 passed in 0.33s`.
- **Workspace Pin Parity:** Compared `.venv` `pip list --format=freeze` vs [`requirements.txt`](file:///D:/Jalpaiguri%20Hackathon/requirements.txt): **`REQ_COUNT: 46`**, **`INSTALLED_MATCH: 46`**, **`MISMATCHED: {}`**, **`UNDECLARED_INSTALLED: {}`**.

## 2. Full Phase 0–8 Regression Suite

- **Command:** `& "D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe" -m pip check; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & "D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe" -m pytest backend/tests backend/model_training/tests -v`
- **Combined Result:** **`149 passed, 1 warning in 38.67s`** (`0` failures, `0` skipped)
  - Existing Phase 0–7 baseline: `143` passed (`23` Phase 0 + `20` Phase 1 + `31` Phase 3 + `14` Phase 4 + `23` Phase 5 + `21` Phase 6 + `11` Phase 7)
  - New Phase 8 verification tests (`backend/tests/phase8/`): **`6` passed**
    - [`test_phase8_readers_and_alignment.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase8/test_phase8_readers_and_alignment.py): `2/2` (`8.2`, `8.3`)
    - [`test_phase8_leakage_features_labels.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase8/test_phase8_leakage_features_labels.py): `2/2` (`8.4`, `8.5`, `8.6`)
    - [`test_phase8_replay_provenance_and_security.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase8/test_phase8_replay_provenance_and_security.py): `2/2` (`8.11`, `8.12`, `8.13`)
- **Warning Observed:** Single pre-existing `StarletteDeprecationWarning` inside `.venv\Lib\site-packages\fastapi\testclient.py:1` (`Using httpx with starlette.testclient is deprecated`). Not an application failure.
