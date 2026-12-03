# CASTGUARD Phase 8 — Audit & Execution Plan (`8.1–8.15`)

**Execution Authority:** Project Owner  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Canonical Master Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 1. Repository & Governance State Verified at Entry

- **Approved Scope Preserved:** `C1 = Option A` (`GEFSv12_reforecast`, 2000–2019, `00 UTC`, 5 members `c00, p01..p04`), `C2 = Option A` (Lead Days `1–9`, lossless `03:00–03:00 UTC`), `C3 = Option A` (Indian mainland `0.25°`, `4,964` valid cells inside `129×135`).
- **Open Blockers Unmodified:** `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`), `ADV-OOD` (`DEFERRED`), `AUTH-CTRL` (`ABSENT_NOT_IMPLEMENTED`).
- **Pre-Phase-8 Baseline:** `143 passed, 1 warning in 40.64s`; 46 pinned dependencies matching `requirements.txt` (`0` undeclared packages); `.env` absent; `0` tracked secrets/data files in Git.

## 2. Subphase Execution & Gap-Filling Plan (`8.1–8.15`)

1. **`8.1` Clean Environment:** Isolate a fresh virtual environment from `requirements.txt`, run `pip check`, cold OpenAPI import, and clean verification tests.
2. **`8.2` Data Readers:** Verify Phase 0/3 NetCDF, GRIB2, JSON manifest & case manifest readers + add targeted edge-case checks for empty/corrupt/duplicate/wrong-column/unexpected-unit/bad-coordinate inputs.
3. **`8.3` Temporal & Spatial Alignment:** Hand-verify `03:00–03:00 UTC` lead windows (Days 1–9), reject Lead 0 / Lead 10 / naive/bad timezones / off-lattice coords / masked cell assumptions, distinguish `129×135` from `4,964`.
4. **`8.4` Target & Label Validation:** Verify Phase 4 Part 1 `T1`/`T2`/`T3b` error/threshold/boundary/missing/duplicate/C4-gate behavior explicitly keeping C4 `OPEN`.
5. **`8.5` Data Leakage Validation:** Verify chronological `>=9d` purge gap, event grouping, train/val/test isolation, issue-time causality (`t <= t0`), historical prior & calibrator isolation.
6. **`8.6` Feature Validation:** Verify `4.7_feature_schema_v1` deterministic outputs, ordering, units, types, range bounds, and null handling.
7. **`8.7` Model & Artifact Validation:** Verify `TrustedModelLoader` & Phase 5 bundle compatibility, tamper detection, no startup/per-request training, and synthetic/prod isolation.
8. **`8.8` Calibration Validation:** Verify validation-only Platt/Isotonic lineage, `[0, 1]` bounds, non-finite & incompatible calibrator rejection.
9. **`8.9` Reliability Decision Validation:** Verify TRUST (`"No elevated bust signal"`), CAUTION, ABSTAIN (`abstained=true`, `p_bust=null`), reason codes, and invariants.
10. **`8.10` API Validation:** Verify `POST /api/v1/reliability/score`, `/readiness`, `/health`, `/metadata/contract`, safe HTTP error codes (`400`, `404`, `422`, `503`, `500`), and OpenAPI consistency.
11. **`8.11` Deterministic End-to-End Replay:** Execute identical replay across repeat invocations & verify field-level determinism vs permitted timestamp variance (`decision_timestamp_utc`).
12. **`8.12` Provenance Audit:** Verify every provenance dimension from source dataset/case through target, schema, split, model, calibrator, policy, software version & correlation ID.
13. **`8.13` Security Validation:** Audit `.env`/secrets, Git tracking, path/traceback/enum protections, C5 data separation & `AUTH-CTRL` gap cleanly.
14. **`8.14` Operational Runbook:** Document verified end-to-end setup, test, replay, API launch, troubleshooting & shutdown commands.
15. **`8.15` Frontend Handoff & Presentation:** Deliver complete framework-neutral `PHASE_8_FRONTEND_HANDOFF.md`, `PHASE_8_PROJECT_OWNER_PRESENTATION.md`, and `PHASE_8_FINAL_REPORT.md` aligned 1-to-1 with schemas and blockers.
