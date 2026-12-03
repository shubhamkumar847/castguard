# CASTGUARD Phase 8.14 — Operational Runbook

**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Python Runtime:** Python `3.11.9` (Windows `win_amd64` required for `eccodes==2.50.1` binary wheels)

---

## 1. Prerequisites
- Python `3.11.x` (`C:\Users\RUPANJAN\AppData\Local\Programs\Python\Python311\python.exe` verified)
- Git (read-only audit only; do not commit/push restricted data or secrets)
- **Important:** Do NOT install `eccodeslib` directly; `requirements.txt` pins `eccodes==2.50.1`.

## 2. Clean Environment Setup & Dependency Installation
```powershell
cd "D:\Jalpaiguri Hackathon"
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m pip check
```
*Expected `pip check` output:* `No broken requirements found.`

## 3. Configuration Variables & Secret Handling
Copy [`.env.example`](file:///D:/Jalpaiguri%20Hackathon/.env.example) to `.env` **only for local development** (never commit `.env`):
- `CASTGUARD_APP_NAME` (`CASTGUARD`)
- `CASTGUARD_APP_VERSION` (`1.0.0`)
- `CASTGUARD_ENVIRONMENT` (`development` | `staging` | `production` | `test`)
- `CASTGUARD_DEBUG` (`false`; `true` blocked in `production`)
- `CASTGUARD_LOG_LEVEL` (`INFO`)
- `CASTGUARD_API_V1_PREFIX` (`/api/v1`)
- `CASTGUARD_CORS_ORIGINS` (`["http://localhost:5173","http://127.0.0.1:5173"]`; `*` blocked in `production`/`staging`)
- `CASTGUARD_RUNTIME_BUNDLE_DIR`, `CASTGUARD_THRESHOLD_POLICY_PATH`, `CASTGUARD_CASE_MANIFEST_PATH`
- Optional secret placeholder (unpopulated): `CASTGUARD_NASA_EARTHDATA_TOKEN`

## 4. Data & Artifact Requirements
- Approved offline calibration/training requires resolving `C4` (BUST target & $\tau$) and `C5` (bulk 2000–2019 IMD rainfall data access).
- Sample validation fixture bundle at `data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth` is **synthetic non-production only** and is rejected automatically (`ARTIFACT_SYNTHETIC_IN_PROD`) in `production` mode.
- Default production runtime requires ZERO external artifacts to start safely — `/api/v1/reliability/score` defaults fail-closed to `ABSTAIN`.

## 5. Verification Test Commands
- **Focused Phase 8 Verification:**
  ```powershell
  & ".\.venv\Scripts\python.exe" -m pytest backend/tests/phase8 -v
  ```
- **API & Runtime Safety Subset:**
  ```powershell
  & ".\.venv\Scripts\python.exe" -m pytest backend/tests/phase7 backend/tests/runtime backend/tests/phase3/test_runtime_scoring_api.py -v
  ```
- **Full Regression Suite (Phase 0–8):**
  ```powershell
  & ".\.venv\Scripts\python.exe" -m pytest backend/tests backend/model_training/tests -v
  ```
  *Verified Baseline:* `149 passed, 1 warning in 38.67s` (pre-existing `StarletteDeprecationWarning` on `TestClient`).

## 6. Deterministic End-to-End Replay Command
```powershell
& ".\.venv\Scripts\python.exe" -m pytest backend/tests/phase8/test_phase8_replay_provenance_and_security.py -v
```

## 7. API Startup, Health & Readiness Checks
- **One-Click Starter System:** Double-click [`START_BACKEND/START.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/START.bat) (configured via [`CONFIG.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/CONFIG.bat), stopped safely via [`STOP.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/STOP.bat); see [`START_BACKEND/README.md`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/README.md)).
- **Direct CLI Command:**
```powershell
& ".\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Liveness Check (`GET /api/v1/health`):** Returns `200 OK` with `{"status": "healthy", ...}`.
- **Readiness Check (`GET /api/v1/reliability/readiness`):** Returns `200 OK` with `{"status": "not_ready", "scoring_ready": false, "threshold_policy": "not_approved", "fallback_mode": "FAIL_CLOSED_ABSTAIN", ...}` while `C4`/`C5` remain open.
- **OpenAPI Spec (`GET /openapi.json`):** Serves schema definitions for all `4` documented endpoints.

## 8. API Request & Response Examples
- **Trusted Case Replay Request (`POST /api/v1/reliability/score`):**
  ```json
  {"case_id": "CASE-EXAMPLE-001", "expected_feature_schema_version": "4.7_feature_schema_v1"}
  ```
- **Unknown Case (`404 NOT_FOUND`):** `{"status": "error", "code": "CASE_NOT_FOUND", "message": "...", "correlation_id": "..."}`
- **Known Valid Case While Gated (`200 OK`):** `{"status": "success", "state": "ABSTAIN", "abstained": true, "p_bust": null, "reason_codes": ["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"], ...}`

## 9. Troubleshooting & Common Failure Modes
- `pip check` fails or `eccodes` import fails on Windows -> Ensure Python 3.11 + `eccodes==2.50.1` inside `.venv`, never install `eccodeslib`.
- Startup error in `production` mode -> Verify `CASTGUARD_DEBUG=false` and `CASTGUARD_CORS_ORIGINS` contains no `*`.
- Readiness shows `case_repository: "unavailable"` -> Check `CASTGUARD_CASE_MANIFEST_PATH` JSON validity & `manifest_sha256`.
- `/score` returns `ABSTAIN` (`ARTIFACT_SYNTHETIC_IN_PROD` or `POLICY_NOT_APPROVED`) -> Expected fail-closed behavior until C4/C5 approved artifacts are registered.

## 10. Restricted-Data Warnings, Limitations & Shutdown
- **Restricted Data Warning:** Never commit, copy into git-tracked reports, or serve raw IMD gridded precipitation arrays publicly while `C5` remains open.
- **Production Limitations:** Operational `TRUST`/`CAUTION` scoring is blocked (`C4`, `C5`, `P6-THRESHOLD-POLICY`); API authentication (`AUTH-CTRL`) is not implemented for multi-tenant public exposure.
- **Shutdown Procedure:** Send `CTRL+C` (`SIGINT` / `SIGTERM`) to Uvicorn; FastAPI lifespan closes gracefully and logs shutdown telemetry without persisting stale in-memory state.
