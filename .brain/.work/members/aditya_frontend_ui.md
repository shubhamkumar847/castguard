# Aditya — Frontend + UI

- Branch: `feature/aditya-frontend-ui` (synced with `origin/main` at `bba590e` — includes PR #2 `3b53934` dataset v1 & exploratory ML reports)
- Status: `TESTING` (P4.1 core Farmer View + Expert disclosure implemented & unit-tested; P4.2–P4.4 gated on upstream backend/data/translation dependencies)
- Scope: 5-screen official & hydrologist reliability dashboard (`Dashboard`, `Case History`, `Provenance`, `Methodology & Scope`, `Dataset Status`), §3 `ABSTAIN` semantic guard, triple-encoded colorblind-safe badges (Blue/Amber/Slate-Gray), UTC+IST dual timestamps, accessibility (`Aa+ Large Text`, `High Contrast`, `Officer`/`Hydrologist` toggle, `role="status"` + SR text, jargon glossary), bilingual (`en`/`bn`/`hi`/`ne`), and §6 claim firewall.

## Restructured Phase P4 Plan

| Sub-item | Deliverable | Status | Blocker / Dependency |
|---|---|---|---|
| **P4.1** | 5-Screen Official/Hydrologist Dashboard + §3 `ABSTAIN` synthetic guard + UTC/IST dual timestamps + missing-data `—` safety + colorblind-safe badges + Officer/Hydrologist/Large-Text/High-Contrast toggles + Glossary + `Scientific Version` link | `TESTING` | Live Python backend execution blocked locally on Windows Python `3.10.11` (`fromisoformat('...Z')` in `backend/castguard/cases.py`); §7 coordination open for backend `scoring.py`/`responses.py` to emit `ABSTAIN` directly in synthetic mode |
| **P4.2** | Village / district location selector (beyond single `point: 26.5°N, 88.75°E`) | `BLOCKED` | Needs backend (`P1`) & data-owner (`P2`) multi-cell/basin validation |
| **P4.3** | Multi-day operational `P(BUST)` forecast rows | `BLOCKED` | `bust_threshold_status = OPEN_UNSET`; `model_training_status = NOT_AUTHORIZED` |
| **P4.4** | Bilingual Bengali (`?lang=bn`), Hindi (`hi`), Nepali (`ne`) translations | `TESTING` (Draft) | Regional Bengali (`bn`) & Indic copy complete in draft across Screen 1 badges, nav, disclaimer strip & glossary; native review pending before removing draft banner |

### Proposed Shared `.brain` & Cross-Team Coordination (§7)

- **Backend Semantics Coordination (`P1` Rupanjan):** In `backend/castguard/scoring.py` & `backend/castguard/responses.py`, `demo-001` currently returns raw `state="CAUTION"`, `abstained=false`, `p_bust=null` in synthetic mode. UI enforces §3 strictly (`resolveReliabilityDecision` resolves synthetic / `p_bust=null` / unvalidated cases to **`ABSTAIN`** with a `"Synthetic demonstration mode"` reason) and notes raw backend override inside the Hydrologist Diagnostic panel. Recommend aligning `backend/castguard` so synthetic mode emits `ABSTAIN` cleanly on the API contract itself.
- **Data-Owner Coordination (`P2` Parinidhi):** Current UI labels `point: 26.5°N, 88.75°E` explicitly (`NOT a Teesta basin average`) and distinguishes single NWP `NOAA GEFSv12 c00` (`+3 to +27 h`) vs IMD `0.25°` (`03:00 UTC = 08:30 IST`).

## Owned deliverables

- `frontend/index.html`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/README.md`
- `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/api/client.ts`, `frontend/src/types/reliability.ts`, `frontend/src/utils/formatters.ts` (`resolveReliabilityDecision`, `formatDualTimestamp`, `formatMissingMm`, `formatPointLabel`), `frontend/src/i18n/translations.ts` (`en`, `bn`, `hi`, `ne` + glossary)
- `frontend/src/components/AppHeader.tsx` (mode badge, 5-screen nav, Officer/Hydrologist/Large-Text/High-Contrast/Language toggles, IMD/CWC disclaimer strip, draft notice), `ScreenDashboard.tsx` (Screen 1 Forecast Record card, §3 triple-encoded ABSTAIN badge, UTC+IST times, jargon glossary, Hydrologist audit payload, verified `2019-07-10` option), `ScreenCaseHistory.tsx` (Screen 2 chronological table & `2010–2019` archive), `ScreenProvenance.tsx` (Screen 3 SHA-256 hashes, decoders & physical caveats), `ScreenMethodology.tsx` (Screen 4 Golden rule, Claim Firewall, Decision Table & User Tiers), `ScientificView.tsx` (Screen 5 Dataset & Exploratory ML status), `StateFeedback.tsx`
- `frontend/src/styles/tokens.css` & `frontend/src/styles/app.css` (colorblind-safe blue/amber/slate badges, calm green/earth surfaces, `.theme-large-text`, `.theme-high-contrast`)
- `frontend/src/test/reliability.test.tsx` & `frontend/src/test/setup.ts`
- Visual evidence: `.brain/.work/members/evidence/aditya_screen1_dashboard.png`, `aditya_screen1_bn_mobile.png`, `aditya_screen2_history.png`, `aditya_screen3_provenance.png`, `aditya_screen4_methodology.png`, and `aditya_ui_scientific.png`

## Commands & verification evidence

- `npm --prefix frontend test` (`vitest run`): `5 passed (5)` in `src/test/reliability.test.tsx` (verifies §3 `ABSTAIN` override on synthetic `CAUTION`, validated vs unvalidated decision table, UTC+IST conversion for `03:00 UTC = 08:30 IST`, `—` missing value rule, 5-screen navigation, Bengali/Hindi/Nepali switching, Officer/Hydrologist/Large-Text/High-Contrast toggles, HTTP 500 port-8000 handling, and zero §6 claim-firewall violations).
- `npm --prefix frontend run build` (`tsc -b && vite build`): passed (`dist/assets/index-*.js` `259.29 kB` / `76.28 kB` gzip; CSS `19.51 kB` / `4.44 kB` gzip) styled after Veyra Sentinel v3 NOAA/WMO institutional workstation UI.
- Headless Microsoft Edge visual check (`vite preview --port 3000` + ephemeral `demo-001` API stub): captured Screens 1–4 + Bengali mobile + Screen 5 cleanly.
- `python .brain/tools/validate_brain.py` & `python scripts/check_causality.py`: `PASS`.

## Limitations & dependencies

- Live local Python backend execution (`python -m castguard`) remains blocked on Python `3.10.11` due to `datetime.fromisoformat('2026-01-10T00:00:00Z')` in `backend/castguard/cases.py` (Python 3.11+ required or `'Z'` normalization by backend owner).
- Synthetic mode returns `p_bust: null` for all states; no calibrated probability, real forecast values, village names, multi-day outlook, or non-English translations are active yet.
- Reviewer approval (`P3` Priyanshu security/advisory check, `P1` backend alignment, Project Owner Gate 4) remains `PENDING`.

## Next action

Run live E2E verification against the Python backend in a Python 3.11+ environment (or after backend `'Z'` parsing fix), request Priyanshu/Rupanjan review on `feature/aditya-frontend-ui`, and open a PR into `main`.
