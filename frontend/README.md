# CASTGUARD Frontend (5-Screen Official & Hydrologist Reliability Dashboard)

Owner: **Aditya** (`feature/aditya-frontend-ui`, Phase P4)

## Design & Claim-Firewall Scope (§1–§6)

- **Screen 1 — Dashboard (Default):** Central **Forecast Record Card** (`point: 26.5°N, 88.75°E` — never claimed as Teesta basin average), dual **UTC & IST** issue/valid windows (`03:00 UTC = 08:30 IST`), lead time, source/version, explicit `— (not available)` missing-value handling (never `0 mm`), **Officer View ↔ Hydrologist View** toggle, and interactive plain-language jargon glossary (**Bust**, **Abstain**, **Lead time**, **Accumulation window**). Supports both live synthetic replay cases and inspecting the verified `2019-07-10` retrospective smoke record (`42.39 mm` vs `43.46 mm`).
- **§3 Reliability Badge Semantics & Claim Firewall:** Triple-encoded **colorblind-safe** badges (`Blue ✓ No elevated bust signal`, `Amber ⚠ CAUTION`, `Slate-Gray – ABSTAIN`) with `role="status"` + `aria-live="polite"` and descriptive screen-reader text. Any synthetic mode response, `p_bust: null`, or unvalidated model automatically resolves to **`ABSTAIN`** with an explicit non-validation reason (never displaying numeric `P(BUST)`, `0%`, flood probability, water levels, or false operational warnings).
- **Screen 2 — Case History:** Chronological table separating `REAL VERIFIED DATA` vs `SYNTHETIC REPLAY`, plus the 2010–2019 annual verification archive (`1,220` clean days from `dataset_v1`).
- **Screen 3 — Provenance:** Expandable hydrologist audit panel listing NOAA GEFSv12 `c00` + IMD `0.25°` sources, exact SHA-256 digests, decoder cross-checks (`ECMWF ecCodes 2.50.0`, `max_abs_diff = 0.0`), QC flags, and known caveats (`03:00 UTC = 08:30 IST`, point vs basin, single NWP member).
- **Screen 4 — Methodology & Scope:** Explicit Golden Rule (`CASTGUARD never issues weather forecasts`; `low bust risk ≠ low flood risk`), Does vs Does NOT Do claim firewall, §3 decision table, and intended user tiers (highlighting general public direct alerting & aviation as out of scope).
- **Screen 5 — Dataset & Research Status (also footer `Scientific Version` link / `?view=scientific`):** Full metrics from `data/DATASET_V1_COVERAGE_REPORT.json`, `data/EXPLORATORY_MODEL_V1_REPORT.json` (labeled offline exploratory `abs_error_mm` regression only), and `data/PROVENANCE_MANIFEST.json`.
- **Accessibility & Multilingual (`en`, `bn`, `hi`, `ne`):** Permanent mode badge + mandatory IMD/CWC disclaimer strip, `Aa+ Large Text` & `High Contrast` toggles, and bilingual UI switcher (`en` + `bn` primary regional + `hi`/`ne` drafts with visible pending-review notice). Production JS bundle is `74.59 kB` gzipped with zero external requests.

## Local Development

1. Start the CASTGUARD FastAPI backend (`http://127.0.0.1:8000`):

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# or on Windows:
START_BACKEND\START.bat
```

2. Run the frontend dev server on port `3000` (proxies `/api/*` to `http://127.0.0.1:8000`; also supports `?api=http://127.0.0.1:8000`, `?mode=kishan`, `?lang=bn|hi|ne|en`, `?view=scientific`):

```bash
cd frontend
npm install
npm run dev
```

3. Run automated frontend tests, production build, and backend API suites:

```bash
npm test
npm run build
# from repo root:
python -m pytest backend/tests/test_app_health_and_security.py backend/tests/test_config.py backend/tests/test_logging_and_redaction.py backend/tests/test_schemas.py backend/tests/phase7 backend/tests/runtime tests/api/test_error_handling.py tests/api/test_health_api.py tests/api/test_openapi_contract.py tests/api/test_readiness_api.py tests/api/test_reliability_score_api.py tests/api/test_security_boundaries.py -m "not live" -q
```
