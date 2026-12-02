# Phase P4 Gate

Status: `TESTING`

- Owner: Aditya (`feature/aditya-frontend-ui`, synced to `main` `bba590e`)
- Date: 2026-12-03
- Commands verified:
  - `python -m pytest ... -m "not live" -q` (backend + isolated `tests/api` suites) → `64 passed, 27 deselected in 2.00s`
  - `npm --prefix frontend test` → `5 passed (5)` (`src/test/reliability.test.tsx`)
  - `npm --prefix frontend run build` → `tsc -b && vite build` passed (`81.59 kB` gzip JS, `4.97 kB` gzip CSS)
  - Live full-stack E2E (`uvicorn backend.app.main:app --port 8000` + `vite preview --port 3000` + Edge) → verified live `/health`, `/cases`, `/reliability/readiness`, `/reliability/score` (`aditya_live_e2e_dashboard.png`, `aditya_live_e2e_kishan.png`)
  - `python .brain/tools/validate_brain.py` → `PASS`
  - `python scripts/check_causality.py` → `PASS`
- Limitations:
  - P4.1 Farmer View + Expert disclosure operates against `SYNTHETIC_REPLAY_ONLY` (`p_bust: null`); P4.2 (village/district lookup), P4.3 (multi-day outlook), and P4.4 (reviewed Hindi/Bengali/Nepali translations) remain blocked on upstream `P1`/`P2` APIs and native translation review.
  - Local Python `3.10.11` cannot run `backend/castguard/cases.py` directly because `datetime.fromisoformat('...Z')` requires Python 3.11+.
- Reviewer: `PENDING` (Priyanshu advisory/security review + backend/owner review)
- Decision: `PENDING_HUMAN_APPROVAL`
