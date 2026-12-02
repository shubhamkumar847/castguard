# CASTGUARD Frontend Dashboard (React + TypeScript + Leaflet + Chart.js)

Owner: **Aditya** (`feature/aditya-frontend-ui`, Phase P4)

## Scope & Safety Boundary

- Evaluates forecast reliability (`TRUST`, `CAUTION`, `ABSTAIN`) and `P(BUST)` (**forecast-error probability**, never flood probability).
- Displays `advisory_only` and data-origin badges (`SYNTHETIC_REPLAY_ONLY` vs `MOCKED_UI_PREVIEW`) at all times.
- Withholds numeric `P(BUST)` whenever `state === "ABSTAIN"`.
- Distinguishes missing data (`source_complete = false`) from low risk.

## Local Development

1. Start the CASTGUARD synthetic replay backend from the repository root (`castguard/`):

```bash
PYTHONPATH=backend python -m castguard
```

The backend listens on `http://127.0.0.1:8000` with CORS allowed for `http://localhost:3000,http://127.0.0.1:3000` (`CASTGUARD_ALLOWED_ORIGIN`).

2. Install and run the frontend dev server on port `3000` (also proxies `/api/*` to `http://127.0.0.1:8000`):

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

3. Run automated frontend tests and production build:

```bash
npm test
npm run build
```

## Contract Alignment (`main` commit `25de89e`)

- Aligns with `.brain/.work/contracts/v1/response.schema.json` (`case_id`, `abstained`, `p_bust: null` when `ABSTAIN`).
- Sends `expected_feature_schema_version: "1.0"` on `POST /api/v1/reliability/score` and parses structured `{"error", "message"}` error payloads.
- Configured on port `3000` (`server.port` and `preview.port` in `vite.config.ts`) to match the backend's default `CASTGUARD_ALLOWED_ORIGIN`.
