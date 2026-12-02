# Aditya — Frontend + UI

- Branch: `feature/aditya-frontend-ui` (synced with `origin/main` at `25de89e`)
- Status: `IMPLEMENTED` / `TESTING` (independent work complete; awaiting upstream `P0`/`P1`/`P2`/`P3` dependencies and human PR review)
- Scope: Frontend, UI, UX states, accessibility, API usage, visual validation, and frontend handoff

## Owned deliverables

- React + TypeScript + Vite operations console in `frontend/`:
  - `frontend/src/App.tsx` and `frontend/src/main.tsx` (supports live synthetic replay API, multi-case batch scoring, and `?mode=preview` / `MOCKED_UI_PREVIEW` mode)
  - `frontend/src/api/client.ts` (`/api/v1/health`, `/api/v1/cases`, `/api/v1/reliability/score` with `expected_feature_schema_version: "1.0"`, structured `{"error", "message"}` handling, and `ABSTAIN` probability withholding guard)
  - `frontend/src/types/reliability.ts` and `frontend/src/utils/formatters.ts`
  - `frontend/src/data/previewScenarios.ts` (explicitly labeled `MOCKED_UI_PREVIEW` scenarios for `TRUST`, `CAUTION`, `ABSTAIN` missing/OOD, and `STALE_DATA_WARNING`)
  - `frontend/src/components/AdvisoryBanner.tsx`, `OverviewBar.tsx`, `FilterToolbar.tsx`, `HeroStudy.tsx` (editorial hero + procedural ensemble particle sphere), `ReliabilityCard.tsx` (semicircular SVG `P(BUST)` arc gauge), `BasinMap.tsx` (multi-pin Leaflet map), `CaseComparisonTable.tsx` (multi-case & source comparison table), `EvidencePanel.tsx` (signal threshold scales + reason codes), `ChartsPanel.tsx` (Chart.js), `ProvenancePanel.tsx` (Complete Data Record JSON inspector/Copy/Export), `ResearchSections.tsx` (Model Spec / Evaluation / Sources monograph chapters), and `StateFeedback.tsx` (loading, empty, offline/error, stale-data states)
  - `frontend/src/styles/tokens.css` and `frontend/src/styles/app.css` (Swiss Editorial Paper + Electric Ultramarine `#1700ff` Data Workspace + Obsidian Footer)
  - `frontend/src/test/reliability.test.tsx` and `frontend/README.md`
  - Visual verification screenshots: `.brain/.work/members/evidence/aditya_ui_hero.png` and `.brain/.work/members/evidence/aditya_ui_preview.png` (captured from `vite preview` at `http://127.0.0.1:3000/?mode=preview`, labeled `MOCKED UI PREVIEW`)

## Commands & verification evidence

- `npm --prefix frontend test` (`vitest run`): `7 passed (7)` in `src/test/reliability.test.tsx` (verifies `ABSTAIN` probability withholding, lead-time calculation, `expected_feature_schema_version: "1.0"`, structured backend errors, multi-case filtering, and offline recovery).
- `npm --prefix frontend run build` (`tsc -b && vite build`): strict TypeScript check and Vite production bundle succeeded.
- `vite preview --port 3000` + headless Microsoft Edge visual & DOM verification (`http://127.0.0.1:3000/?mode=preview`): rendered `CASTGUARD Operations Console`, 5-scenario comparison table, Leaflet map, and advisory banners (`aditya_ui_preview.png`).
- `python .brain/tools/validate_brain.py`: `PASS`.
- `python scripts/check_causality.py`: `PASS`.

## Dependencies and handoffs

- Inputs received (`25de89e` on `main`):
  - Layered synthetic replay API (`backend/castguard/server.py`, `responses.py`, `scoring.py`, `cases.py`)
  - CORS allowlist (`CASTGUARD_ALLOWED_ORIGIN` defaulting to `http://localhost:3000,http://127.0.0.1:3000`)
  - Aligned `.brain/.work/contracts/v1/response.schema.json` (`case_id`, `abstained`, `ABSTAIN` conditional invariant)
  - Structured error responses `{"error", "message"}`
- Remaining upstream dependencies (`OPEN`):
  - **Backend (`P1` / `main`):** Fix Python 3.10 `datetime.fromisoformat('...Z')` incompatibility in `backend/castguard/cases.py` (causes 3 `ValueError` failures in `tests/test_synthetic_replay_unittest.py` on Python `3.10.11` and blocks running `python -m castguard` locally unless Python 3.11+ is used); add multi-cycle historical trajectory and source-comparison endpoints (v1 currently scores one `case_id` at a time).
  - **Parinidhi (`P0`/`P2`):** Frozen basin GeoJSON boundaries, real forecast/verification variable/product catalog, and real calibrated model outputs (`NOT_AUTHORIZED` until Gate 0–3 pass).
  - **Priyanshu (`P3`) & Shubham (`P5`):** Security/advisory-language review (`P3`) and verified demo screenshot integration (`P5`).

## Member-owned finalization checklist

- [x] Artifact scope is defined
- [x] Relevant tests/checks are run and recorded
- [x] Evidence and limitations are linked
- [x] Live browser visual/DOM verification recorded against `vite preview` (`MOCKED_UI_PREVIEW`)
- [ ] Live E2E check against running Python backend (blocked locally on Python 3.10 `fromisoformat('...Z')` bug in `backend/castguard/cases.py`)
- [ ] Reviewer/approval is recorded (Priyanshu / Rupanjan / Project Owner)
- [x] Branch is synced with `origin/main` (`25de89e`)
- [x] Feature branch commit created on `feature/aditya-frontend-ui`
- [ ] PR opened and merged to `main`

## Next action

Once the backend Python 3.10 ISO-datetime fix (or Python 3.11+ environment) is available, run live backend + frontend E2E verification, push `feature/aditya-frontend-ui`, and open a PR to `main`.
