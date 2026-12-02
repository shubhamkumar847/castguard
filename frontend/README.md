# CASTGUARD Frontend (Farmer-First Replay UI)

Owner: **Aditya** (`feature/aditya-frontend-ui`, Phase P4)

## Design & Honesty Scope

- **Default Farmer View:** Answers *"Can I rely on this forecast enough to make a decision for my field?"* in plain language (`TRUST`, `CAUTION`, `ABSTAIN`) with one practical next-step sentence and clear **official IMD warning** guidance.
- **No fabricated probabilities or data:** Respects `p_bust: null` across synthetic mode (never converts `null` into `%` or `0%`), keeps raw `lat/lon`, `reason_codes`, `evidence`, `provenance`, and JSON inside a collapsed **Expert details** `<details>` disclosure, and uses truthful pending/empty states for unbacked features (multi-day outlook, village/district lookup).
- **Multi-language Switcher (`en`, `hi`, `bn`, `ne`):** Supports English (`en`) plus draft Hindi (`hi`), Bengali (`bn`), and Nepali (`ne`) UI copy (also via `?lang=hi|bn|ne|en`). Whenever a non-English language is active, a visible `Draft translation — native accuracy review pending` banner is shown until native review completes.
- **Lightweight & Accessible:** High-contrast green/earth light theme, `18px` body text, `>= 44–48px` touch targets, Indic-script font fallbacks, and zero external requests (no external map tiles, charts, or CDN fonts; production JS is `~57.75 kB` gzipped).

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
