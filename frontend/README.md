# CASTGUARD Frontend (Farmer-First Replay UI)

Owner: **Aditya** (`feature/aditya-frontend-ui`, Phase P4)

## Design & Honesty Scope

- **Default Farmer View:** Answers *"Can I rely on this forecast enough to make a decision for my field?"* in plain language (`TRUST`, `CAUTION`, `ABSTAIN`) with one practical next-step sentence and clear **official IMD warning** guidance.
- **Scientific Version (Footer Toggle / `?view=scientific`):** Accessible via the **Scientific Version** button directly below the footer attribution line. Renders the full repository data from `backend/` (`/api/v1/health`, `/api/v1/cases`, `/api/v1/reliability/score`), `data/DATASET_V1_COVERAGE_REPORT.json`, `data/EXPLORATORY_MODEL_V1_REPORT.json`, and `data/PROVENANCE_MANIFEST.json` (plus tabbed raw JSON) in the same calm green/earth light theme, preserving all honesty/scope guards (`26.5°N, 88.75°E` single cell only, `bust_threshold_defined = false`, `p_bust = null`, `skill_claimed = false`).
- **No fabricated probabilities or data:** Respects `p_bust: null` across synthetic mode (never converts `null` into `%` or `0%`), keeps raw `lat/lon`, `reason_codes`, `evidence`, `provenance`, and JSON inside a collapsed **Expert details** `<details>` disclosure, and uses truthful pending/empty states for unbacked features (multi-day outlook, village/district lookup).
- **Multi-language Switcher (`en`, `hi`, `bn`, `ne`):** Supports English (`en`) plus draft Hindi (`hi`), Bengali (`bn`), and Nepali (`ne`) UI copy (also via `?lang=hi|bn|ne|en`). Whenever a non-English language is active, a visible `Draft translation — native accuracy review pending` banner is shown until native review completes.
- **Lightweight & Accessible:** High-contrast green/earth light theme, `18px` body text, `>= 44–48px` touch targets, Indic-script font fallbacks, and zero external requests (no external map tiles, charts, or CDN fonts; production JS is `67.00 kB` gzipped).

## Local Development

1. Start the CASTGUARD synthetic replay backend (`http://127.0.0.1:8000`):

```bash
PYTHONPATH=backend python3 -m castguard
```

2. Run the frontend dev server on port `3000` (proxies `/api/*` to `http://127.0.0.1:8000`; also supports `?api=http://127.0.0.1:8000` override):

```bash
cd frontend
npm install
npm run dev
```

3. Run automated tests and production build:

```bash
npm test
npm run build
```
