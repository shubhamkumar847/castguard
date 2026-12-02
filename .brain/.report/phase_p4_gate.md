# Phase P4 Gate

Status: `TESTING`

- Owner: Aditya (`feature/aditya-frontend-ui`, synced to `main` `bba590e`)
- Date: 2026-12-03
- Commands verified:
  - `npm --prefix frontend test` → `8 passed (8)` (`src/test/reliability.test.tsx`)
  - `npm --prefix frontend run build` → `tsc -b && vite build` passed (`67.00 kB` gzip JS, `2.33 kB` gzip CSS)
  - Headless Microsoft Edge (`vite preview --port 3000` + ephemeral `demo-001` API stub) → verified desktop (`aditya_ui_preview.png`), mobile (`aditya_ui_mobile.png`), Hindi (`aditya_ui_hi.png`), Bengali (`aditya_ui_bn.png`), Nepali (`aditya_ui_ne.png`), footer button (`aditya_ui_desktop_with_sci_footer.png`), and Scientific Version (`aditya_ui_scientific.png`)
  - `python .brain/tools/validate_brain.py` → `PASS`
  - `python scripts/check_causality.py` → `PASS`
- Limitations:
  - P4.1 Farmer View + Expert disclosure operates against `SYNTHETIC_REPLAY_ONLY` (`p_bust: null`); P4.2 (village/district lookup), P4.3 (multi-day outlook), and P4.4 (reviewed Hindi/Bengali/Nepali translations) remain blocked on upstream `P1`/`P2` APIs and native translation review.
  - Local Python `3.10.11` cannot run `backend/castguard/cases.py` directly because `datetime.fromisoformat('...Z')` requires Python 3.11+.
- Reviewer: `PENDING` (Priyanshu advisory/security review + backend/owner review)
- Decision: `PENDING_HUMAN_APPROVAL`
