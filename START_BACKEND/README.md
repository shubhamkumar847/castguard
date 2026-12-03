# CASTGUARD One-Click Backend Starter System

Professional local Windows launcher for the CASTGUARD FastAPI backend (`backend.app.main:app`), keeping all Phase 0–8 scientific contracts and fail-closed `C4`/`C5` safeguards intact.

---

## Directory Contents

| File | Purpose |
|---|---|
| [`START.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/START.bat) | Primary one-click launcher: validates `.venv`, runs `pip check`, checks cold OpenAPI import, checks port availability, boots Uvicorn, waits for `/api/v1/health`, opens docs in browser, displays status dashboard, and streams live server logs |
| [`STOP.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/STOP.bat) | Safe shutdown script: reads `logs\castguard_backend.pid`, verifies the target PID matches Uvicorn + `backend.app.main:app`, terminates ONLY that process tree, and cleans up its PID tracking file |
| [`CONFIG.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/CONFIG.bat) | Central non-secret configuration (`PROJECT_ROOT`, `.venv`, `backend.app.main:app`, `127.0.0.1`, port `8000`, reload mode, startup timeout, auto-browser flag, log paths) |
| [`runtime_runner.py`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/runtime_runner.py) | Supervised runner invoked by `START.bat` to record PID metadata, poll health readiness before opening Swagger/ReDoc, and tee live logs to CMD and `logs/` |
| `logs/` | Timestamped launcher diagnostics (`launcher_*.log`), Uvicorn console streams (`uvicorn_*.log`), shutdown traces (`shutdown_*.log`), and active PID metadata (`castguard_backend.pid`) |

---

## Quick Start & Shutdown

### Start the Backend
1. Open the `START_BACKEND` folder in Windows Explorer.
2. Double-click **`START.bat`** (no manual virtual-environment activation or Uvicorn commands needed).
3. Wait a few seconds while `START.bat` validates `.venv`, dependencies, FastAPI import, port `8000`, and `GET /api/v1/health`.
4. Once healthy, your browser automatically opens:
   - **Swagger UI:** `http://127.0.0.1:8000/docs`
   - **ReDoc:** `http://127.0.0.1:8000/redoc`
   - **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`
5. Keep the CMD window open to view live Uvicorn request and startup logs.

> **Note:** If a healthy CASTGUARD backend instance is already running on the configured port, `START.bat` reuses it, opens the documentation pages, and will **not** start a duplicate server.

### Stop the Backend
- Double-click **`STOP.bat`**, **or** press `CTRL+C` inside the `START.bat` terminal window.
- `STOP.bat` checks `logs\castguard_backend.pid` and verifies via Windows CIM (`Win32_Process`) that the PID belongs strictly to CASTGUARD's `uvicorn` process (`backend.app.main:app`) before terminating it. It will **never** terminate unrelated Python processes or other applications using port `8000`.

---

## Local Documentation & Verification URLs

- **API Root:** `http://127.0.0.1:8000`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI Specification:** `http://127.0.0.1:8000/openapi.json`
- **Health Endpoint:** `http://127.0.0.1:8000/api/v1/health`
- **Readiness Endpoint:** `http://127.0.0.1:8000/api/v1/reliability/readiness`
- **Scientific Contract Endpoint:** `http://127.0.0.1:8000/api/v1/metadata/contract`
- **Reliability Scoring Endpoint:** `POST http://127.0.0.1:8000/api/v1/reliability/score`

> **Governance & Auth Notice:** A healthy HTTP startup (`status="healthy"`) does **not** override open scientific/governance gates (`C4`, `C5`, `AUD-013`, `P5/P6` proposed policies). `/api/v1/reliability/readiness` accurately reports `status="not_ready"` and `POST /api/v1/reliability/score` fails closed to `ABSTAIN` (`abstained=true`, `p_bust=null`) as designed.
>
> All `/api/v1/*` endpoints except `GET /api/v1/health` require API-key authentication (`Authorization: Bearer <key>` or `X-API-Key: <key>`) checked in constant time against SHA-256 digests in `CASTGUARD_API_KEY_HASHES` (`reader` for read-only metadata/readiness/cases, `scorer` for scoring endpoints). `CASTGUARD_AUTH_ENABLED=true` and `CASTGUARD_ALLOW_INSECURE_DEV_AUTH_BYPASS=false` by default; any bypass is forbidden in `staging` or `production`.

---

## Changing the Port or Browser Auto-Open

Edit [`CONFIG.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/CONFIG.bat):
- Change `CASTGUARD_PORT=8000` to another local port (for example, `CASTGUARD_PORT=8001`).
- Set `CASTGUARD_USE_ALT_PORT_ON_CONFLICT=1` if you want `START.bat` to fall back automatically to `CASTGUARD_ALT_PORT` (`8001`) whenever an unrelated process occupies port `8000`.
- Set `CASTGUARD_AUTO_OPEN_BROWSER=0` to disable opening browser tabs automatically.
- Keep `CASTGUARD_HOST=127.0.0.1` so the unauthenticated local service is never exposed to external networks (`0.0.0.0`).

---

## Inspecting Logs

All logs are written cleanly without secrets or restricted datasets inside [`START_BACKEND/logs/`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND/logs):
- `launcher_YYYYMMDD_HHMMSS.log` — environment, `pip check`, cold OpenAPI import, port checks, health check result, and failure diagnostics.
- `uvicorn_YYYYMMDD_HHMMSS.log` — full mirrored stdout/stderr Uvicorn startup and HTTP access logs.
- `shutdown_YYYYMMDD_HHMMSS.log` — `STOP.bat` PID verification and shutdown outcome.

---

## Troubleshooting

| Symptom | Cause | Safe Resolution |
|---|---|---|
| `[ERROR] Project virtual environment directory missing` | `.venv` has not been created yet | Run `python -m venv .venv` in project root, then `.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| `[ERROR] Dependency integrity check failed (pip check)` | Conflicting or missing Python package inside `.venv` | Inspect the latest `launcher_*.log`; run `.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| `[ERROR] Cold FastAPI application import or OpenAPI check failed` | Code or config error in `backend.app.main:app` or `.env` settings | Inspect full traceback displayed in CMD / `launcher_*.log` |
| `[CONFLICT] Port 8000 is currently held by ...` | Another application is listening on port `8000` | Stop that application OR set `CASTGUARD_PORT=8001` / `CASTGUARD_USE_ALT_PORT_ON_CONFLICT=1` in `CONFIG.bat` |
| `[ERROR] Existing CASTGUARD process failed health check` | Hung/unresponsive backend process on configured port | Run `STOP.bat` to stop the hung instance, then run `START.bat` again |
| `/reliability/readiness` says `not_ready` | Expected fail-closed governance state (`C4`/`C5` open, no production bundle configured) | Normal behavior while `C4`/`C5` gates remain open; see [`PHASE_8_OPERATIONAL_RUNBOOK.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_OPERATIONAL_RUNBOOK.md) |
