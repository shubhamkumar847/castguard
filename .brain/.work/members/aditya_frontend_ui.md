# Aditya — Frontend + UI

- Branch: `feature/aditya-frontend-ui` (synced with `origin/main` at `ffe7e09`)
- Status: `TESTING` (P4.1 core Farmer View + Expert disclosure implemented & unit-tested; P4.2–P4.4 gated on upstream backend/data/translation dependencies)
- Scope: Farmer-first plain-language UI, Expert details disclosure, UX states (loading, empty, offline/error, abstention), accessibility (`18px` body, `>=44–48px` touch targets, icon+text state pills), API integration (`?api=` override + schema v1.0), visual validation, and frontend handoff

## Restructured Phase P4 Plan (Per Aditya Handoff Authority)

| Sub-item | Deliverable | Status | Blocker / Dependency |
|---|---|---|---|
| **P4.1** | Mobile-first Farmer View + Expert Details `<details>` + `p_bust: null` safety + `?api=` support + unit tests | `TESTING` | Live E2E check against Python backend blocked locally on Windows Python `3.10.11` (`fromisoformat('...Z')` in `backend/castguard/cases.py`) |
| **P4.2** | Village / district location selector (replacing raw case IDs) | `BLOCKED` | Needs backend (`P1`) & data-owner (`P2`) location lookup metadata |
| **P4.3** | Simple multi-day forecast / reliability row | `BLOCKED` | Needs multi-window API & verified forecast fields (cannot invent weather values) |
| **P4.4** | Active Hindi, Bengali, Nepali translations (`?lang=hi|bn|ne`) | `TESTING` (Draft) | Draft `hi`/`bn`/`ne` switcher & Indic rendering tested; requires native & domain review before removing `Draft translation — native accuracy review pending` banner |

### Proposed Shared `.brain` Updates (For Team Review — Not Silently Edited)

- In `.brain/.work/phase_register.csv` (`P4` row): update blocker from `"API contract OPEN"` to `"P4.1 Farmer-first synthetic replay UI ready for review; P4.2-P4.4 blocked on location metadata, multi-day API, and reviewed translations"`, and set `status` to `TESTING` once Gate 4 review begins.
- In `.brain/.work/shared/capability_ledger.md`: note `Frontend synthetic replay dashboard` now serves a lightweight React/Vite Farmer-first view (`frontend/src/`) alongside `frontend/index.html` entry point, tested with Vitest (`6/6`) and headless Edge screenshots.

## Owned deliverables

- `frontend/index.html`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/README.md`
- `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/api/client.ts`, `frontend/src/types/reliability.ts`, `frontend/src/utils/formatters.ts`, `frontend/src/i18n/translations.ts`
- `frontend/src/components/FarmerHeader.tsx` (brand, synthetic-only notice, `en`/`hi`/`bn`/`ne` language selector + draft review banner), `LocationCaseBar.tsx` (truthful village-lookup notice + case selector), `FarmerResultCard.tsx` (plain-language `TRUST`/`CAUTION`/`ABSTAIN` answer + IMD guidance), `ExpertDetails.tsx` (collapsed `<details>` with `p_bust: null`, `lat/lon`, `evidence`, `reason_codes`, `provenance`, raw JSON + Copy), `StateFeedback.tsx` (loading, empty cases, connection error + retry)
- `frontend/src/styles/tokens.css` & `frontend/src/styles/app.css` (calm green/earth light theme, `18px` body font, Indic font fallbacks)
- `frontend/src/test/reliability.test.tsx` & `frontend/src/test/setup.ts`
- Visual evidence: `.brain/.work/members/evidence/aditya_ui_preview.png` (1280px English), `.brain/.work/members/evidence/aditya_ui_mobile.png` (520px mobile), `.brain/.work/members/evidence/aditya_ui_hi.png` (Hindi), `.brain/.work/members/evidence/aditya_ui_bn.png` (Bengali), and `.brain/.work/members/evidence/aditya_ui_ne.png` (Nepali), verified against ephemeral Node mock matching `backend/castguard/responses.py`

## Commands & verification evidence

- `npm --prefix frontend install`: pruned unused `leaflet`/`chart.js` packages; 185 packages audited.
- `npm --prefix frontend test` (`vitest run`): `6 passed (6)` in `src/test/reliability.test.tsx` (verifies `CAUTION` with `p_bust: null` never displays `%`/`0%`, collapsed Expert details, `ABSTAIN` & `TRUST` plain-language copy, `en`/`hi`/`bn`/`ne` switching with draft review banner, truthful empty states, API offline error without mocked data substitution, empty cases list, structured `{"error", "message"}` handling, and `?api=` URL validation).
- `npm --prefix frontend run build` (`tsc -b && vite build`): passed (`dist/assets/index-*.js` `186.14 kB` / `57.75 kB` gzip; CSS `6.50 kB` / `1.87 kB` gzip).
- Headless Microsoft Edge visual check (`vite preview --port 3000` + ephemeral `demo-001` API stub): captured English desktop/mobile plus `?lang=hi`, `?lang=bn`, and `?lang=ne` screenshots cleanly.
- `python .brain/tools/validate_brain.py` & `python scripts/check_causality.py`: `PASS`.

## Limitations & dependencies

- Live local Python backend execution (`python -m castguard`) remains blocked on Python `3.10.11` due to `datetime.fromisoformat('2026-01-10T00:00:00Z')` in `backend/castguard/cases.py` (Python 3.11+ required or `'Z'` normalization by backend owner).
- Synthetic mode returns `p_bust: null` for all states; no calibrated probability, real forecast values, village names, multi-day outlook, or non-English translations are active yet.
- Reviewer approval (`P3` Priyanshu security/advisory check, `P1` backend alignment, Project Owner Gate 4) remains `PENDING`.

## Next action

Run live E2E verification against the Python backend in a Python 3.11+ environment (or after backend `'Z'` parsing fix), request Priyanshu/Rupanjan review on `feature/aditya-frontend-ui`, and open a PR into `main`.
