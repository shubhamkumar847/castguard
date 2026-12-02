# Aditya — Frontend + UI

- Branch: `feature/aditya-frontend-ui` (synced with `origin/main` at `bba590e` — includes PR #2 `3b53934` dataset v1 & exploratory ML reports)
- Status: `TESTING` (P4.1 core Farmer View + Expert disclosure implemented & unit-tested; P4.2–P4.4 gated on upstream backend/data/translation dependencies)
- Scope: 5-screen official & hydrologist reliability dashboard (`Dashboard`, `Case History`, `Provenance`, `Methodology & Scope`, `Dataset Status`), §3 `ABSTAIN` semantic guard, triple-encoded colorblind-safe badges (Blue/Amber/Slate-Gray), UTC+IST dual timestamps, accessibility (`Aa+ Large Text`, `High Contrast`, `Officer`/`Hydrologist` toggle, `role="status"` + SR text, jargon glossary), bilingual (`en`/`bn`/`hi`/`ne`), and §6 claim firewall.

## Restructured Phase P4 Plan

| Sub-item | Deliverable | Status | Blocker / Dependency |
|---|---|---|---|
| **P4.1** | 5-Screen Official Dashboard (`Dashboard`, `Case History`, `Provenance`, `Methodology & Scope`, `Dataset Status`) + simple **Kishan Mode** (`?mode=kishan`, zero-jargon farmer card in pure IST) + live FastAPI integration (`/health`, `/reliability/readiness`, `/metadata/contract`, `/cases`, inline GEFSv12 `c00..p04` + case replay `POST /reliability/score`) + §3 `ABSTAIN` guard + UTC/IST dual timestamps + missing-data `—` safety + colorblind-safe badges + effective `<html>` `Aa+ Large Text` & `High Contrast` toggles + Glossary + `Scientific Version` link | `TESTING` | Operational calibrated scoring remains `FAIL_CLOSED_ABSTAIN` until C4/C5 gates are approved (`PROVENANCE_MANIFEST.json`, `readiness.c4_approved=false`) |
| **P4.2** | Village / district location selector (beyond single `point: 26.5°N, 88.75°E`) | `BLOCKED` | Needs backend (`P1`) & data-owner (`P2`) multi-cell/basin validation |
| **P4.3** | Multi-day operational `P(BUST)` forecast rows | `BLOCKED` | `bust_threshold_status = OPEN_UNSET`; `model_training_status = NOT_AUTHORIZED` |
| **P4.4** | Bilingual Bengali (`?lang=bn`), Hindi (`hi`), Nepali (`ne`) translations | `TESTING` (Draft) | Regional Bengali (`bn`) & Indic copy complete in draft across Screen 1 badges, nav, disclaimer strip & glossary; native review pending before removing draft banner |

### Proposed Shared `.brain` & Cross-Team Coordination (§7)

- **Backend Semantics Coordination (`P1` Rupanjan):** In `backend/castguard/scoring.py` & `backend/castguard/responses.py`, `demo-001` currently returns raw `state="CAUTION"`, `abstained=false`, `p_bust=null` in synthetic mode. UI enforces §3 strictly (`resolveReliabilityDecision` resolves synthetic / `p_bust=null` / unvalidated cases to **`ABSTAIN`** with a `"Synthetic demonstration mode"` reason) and notes raw backend override inside the Hydrologist Diagnostic panel. Recommend aligning `backend/castguard` so synthetic mode emits `ABSTAIN` cleanly on the API contract itself.
- **Data-Owner Coordination (`P2` Parinidhi):** Current UI labels `point: 26.5°N, 88.75°E` explicitly (`NOT a Teesta basin average`) and distinguishes single NWP `NOAA GEFSv12 c00` (`+3 to +27 h`) vs IMD `0.25°` (`03:00 UTC = 08:30 IST`).

## Owned deliverables

- `frontend/index.html`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/README.md`
- `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/api/client.ts`, `frontend/src/types/reliability.ts`, `frontend/src/utils/formatters.ts` (`resolveReliabilityDecision`, `formatDualTimestamp`, `formatMissingMm`, `formatPointLabel`), `frontend/src/i18n/translations.ts` (`en`, `bn`, `hi`, `ne` + glossary)
- `frontend/src/components/AppHeader.tsx` (mode badge, 5-screen nav, Kishan Mode/Large-Text/High-Contrast/Language toggles, IMD/CWC disclaimer strip, draft notice), `ScreenDashboard.tsx` (clean non-technical default Dashboard card, §3 triple-encoded ABSTAIN badge, UTC+IST times, jargon glossary, verified `2019-07-10` option), `ScreenKishan.tsx` (dedicated non-technical farmer mode with zero technical tabs, big Touch buttons, pure IST local times & plain action steps), `ScreenCaseHistory.tsx` (Screen 2 chronological table & `2010–2019` archive), `ScreenProvenance.tsx` (Screen 3 SHA-256 hashes, decoders & physical caveats), `ScreenMethodology.tsx` (Screen 4 Golden rule, Claim Firewall, Decision Table & User Tiers), `ScientificView.tsx` (Screen 5 Dataset & Exploratory ML status), `StateFeedback.tsx`
- `frontend/src/styles/tokens.css` & `frontend/src/styles/app.css` (colorblind-safe blue/amber/slate badges, calm green/earth surfaces, `.theme-large-text`, `.theme-high-contrast`)
- `frontend/src/test/reliability.test.tsx` & `frontend/src/test/setup.ts`
- Visual evidence (live FastAPI `uvicorn` + `vite preview`): `.brain/.work/members/evidence/aditya_live_e2e_dashboard.png`, `aditya_live_e2e_kishan.png`, plus `aditya_screen1_dashboard.png`, `aditya_screen1_bn_mobile.png`, `aditya_kishan_desktop.png`, `aditya_kishan_bn_mobile.png`, `aditya_screen2_history.png`, `aditya_screen3_provenance.png`, `aditya_screen4_methodology.png`, and `aditya_ui_scientific.png`

## Commands & verification evidence

- `python -m pytest` (backend unit, `phase7`, `runtime`, `test_frontend_compat_cases.py`, and isolated `tests/api/*`, excluding `phase8/test_phase8_readers_and_alignment.py` which requires `eccodes`): **64 passed, 27 deselected in 2.00s**.
- `npm --prefix frontend test` (`vitest run`): **5 passed (5)** in `src/test/reliability.test.tsx` (verifies FastAPI `GATEWAY LIVE`, §3 `ABSTAIN` fail-closed semantics, inline GEFSv12 `c00..p04` payload submission, 5-screen navigation, Bengali/Hindi/Nepali switching, `Aa+ Large Text` & `High Contrast` on `<html>`, **Kishan Mode** EN/BN plain farmer workflow, HTTP 500 port-8000 handling, and zero §6 claim-firewall violations).
- `npm --prefix frontend run build` (`tsc -b && vite build`): passed (`dist/assets/index-*.js` `279.43 kB` / `81.59 kB` gzip; CSS `22.51 kB` / `4.97 kB` gzip).
- Live full-stack E2E check (`uvicorn backend.app.main:app --port 8000` + `vite preview --port 3000` + headless Microsoft Edge): verified `/api/v1/health` (`healthy`), `/api/v1/cases` (`CASE-TEESTA-DEMO-001`), `/api/v1/reliability/readiness` (`degraded_fail_closed_abstain`), `/api/v1/reliability/score` (both replay & inline GEFSv12 `ABSTAIN`), and captured `aditya_live_e2e_dashboard.png` and `aditya_live_e2e_kishan.png`.
- Headless Microsoft Edge visual check (`vite preview --port 3000` + ephemeral `demo-001` API stub): captured Screens 1–4 + Bengali mobile + Screen 5 cleanly.
- `python .brain/tools/validate_brain.py` & `python scripts/check_causality.py`: `PASS`.

## Limitations & dependencies

- Live local Python backend execution (`python -m castguard`) remains blocked on Python `3.10.11` due to `datetime.fromisoformat('2026-01-10T00:00:00Z')` in `backend/castguard/cases.py` (Python 3.11+ required or `'Z'` normalization by backend owner).
- Synthetic mode returns `p_bust: null` for all states; no calibrated probability, real forecast values, village names, multi-day outlook, or non-English translations are active yet.
- Reviewer approval (`P3` Priyanshu security/advisory check, `P1` backend alignment, Project Owner Gate 4) remains `PENDING`.

## Next action

Run live E2E verification against the Python backend in a Python 3.11+ environment (or after backend `'Z'` parsing fix), request Priyanshu/Rupanjan review on `feature/aditya-frontend-ui`, and open a PR into `main`.
