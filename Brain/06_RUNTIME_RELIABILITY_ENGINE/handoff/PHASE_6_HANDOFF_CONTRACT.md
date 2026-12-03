# CASTGUARD Phase 6 — Handoff Contract to Phase 7+

**Contract Version:** `phase6_handoff_v1`  
**Manifest:** [`PHASE_6_HANDOFF_MANIFEST.json`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/handoff/PHASE_6_HANDOFF_MANIFEST.json)  
**Readiness Status:** Runtime software engine `IMPLEMENTED_WITH_LIMITATIONS` (`21/21` Phase 6 safety tests; `132/132` combined backend tests); **Operational `TRUST`/`CAUTION` scoring remains `BLOCKED` (`C4=OPEN`, `C5=OPEN`, `P6-THRESHOLD-POLICY=PROPOSED`, `v0.1.0-synth` synthetic-only)**, failing closed safely to `ABSTAIN`.

## 1. Downstream Rules for Future Phases (Phase 7 UI / Operations)

1. Consume ONLY `POST /api/v1/reliability/score`, `GET /api/v1/reliability/readiness`, and `GET /api/v1/metadata/contract` without creating competing scoring endpoints.
2. Preserve exact wording `"No elevated bust signal"` for `TRUST`, never display `TRUST` as safety/no-rain guarantee, and never render `CAUTION` as an official weather/flood warning.
3. Enforce global invariants (`ABSTAIN` => `abstained=true` & `p_bust=null`; scored states => finite calibrated `p_bust` in `[0,1]`).
4. Do NOT start Phase 7+, freeze Phase 6, or unlock production scoring until Project Owner formally approves `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, and `P6-THRESHOLD-POLICY`.
