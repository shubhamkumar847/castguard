# Phase P4 Gate

Status: `TESTING`

- Owner: Aditya (`feature/aditya-frontend-ui`, synced to `main` `bba590e`)
- Date: 2026-12-03
- Commands verified:
  - `npm --prefix frontend test` → `6 passed (6)` (`src/test/reliability.test.tsx`)
  - `npm --prefix frontend run build` → `tsc -b && vite build` passed (`79.66 kB` gzip JS, `4.92 kB` gzip CSS)
  - Headless Microsoft Edge (`vite preview --port 3000` + ephemeral `demo-001` API stub) → verified Screen 1 Dashboard (`aditya_screen1_dashboard.png`), Bengali Mobile (`aditya_screen1_bn_mobile.png`), Kishan Mode Desktop & Bengali Mobile (`aditya_kishan_desktop.png`, `aditya_kishan_bn_mobile.png`), Screen 2 Case History (`aditya_screen2_history.png`), Screen 3 Provenance (`aditya_screen3_provenance.png`), Screen 4 Methodology (`aditya_screen4_methodology.png`), and Screen 5 Dataset Status (`aditya_ui_scientific.png`)
  - `python .brain/tools/validate_brain.py` → `PASS`
  - `python scripts/check_causality.py` → `PASS`
- Limitations:
  - P4.1 Farmer View + Expert disclosure operates against `SYNTHETIC_REPLAY_ONLY` (`p_bust: null`); P4.2 (village/district lookup), P4.3 (multi-day outlook), and P4.4 (reviewed Hindi/Bengali/Nepali translations) remain blocked on upstream `P1`/`P2` APIs and native translation review.
  - Local Python `3.10.11` cannot run `backend/castguard/cases.py` directly because `datetime.fromisoformat('...Z')` requires Python 3.11+.
- Reviewer: `PENDING` (Priyanshu advisory/security review + backend/owner review)
- Decision: `PENDING_HUMAN_APPROVAL`
