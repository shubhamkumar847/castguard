# CASTGUARD — Phase 3 Dependency Matrix (`3.1–3.11`)

**Date:** `2026-12-02`  
**Scope:** Tracks hard technical, scientific, and governance dependencies across all Phase 3 sub-phases without overstating readiness on `C4`/`C5`-blocked operations.

| Sub-Phase | Name | Workability | Depends On | Current Status | Remaining Blockers / Next Action |
|---|---|---|---|---|---|
| `3.1` | Data Directory Architecture & Provenance Schemas | `WORKABLE` | Phase 1 runtime, `C1–C3` (`APPROVED`) | **`DONE`** | None (implemented in `backend/pipelines/contracts.py` & tested) |
| `3.2` | Scope (`C1–C3`), `t0` Causality & DQ Validators | `WORKABLE` | `C1–C3` (`APPROVED`), `2.3`, `3.1` | **`DONE`** | None (implemented in `backend/pipelines/validators.py` & tested) |
| `3.3` | Pipeline Protocols & Reproducibility Foundations | `WORKABLE` | `3.1`, `3.2`, Phase 1 logging | **`DONE`** | None (implemented in `backend/pipelines/adapters.py` & `contracts.py`) |
| `3.4` | Source Adapters, Checksums & Retry Wrappers | `PREPARATION_ONLY` | `3.1–3.3`, `C5` (for live IMD pulls) | **`IMPLEMENTED`** *(Prep)* | Live multi-year IMD/GEFS bulk ingestion awaits **`C5`** & explicit download clearance |
| `3.5` | Lossless `03Z–03Z` De-Accumulator, Spatial Registration & `AUD-012` Schemas | `WORKABLE_WITH_LIMITATIONS` | `0.4`, `0.5`, `3.1`, `3.2`, `C5` (for multi-year writes) | **`IMPLEMENTED`** *(Core)* | `2000–2019` IMD mask invariance & binary `.parquet` IO (`pyarrow`) await **`C5`** |
| `3.6` | Causal `t <= t0` Feature Interface & Anti-Leakage Guards | `PREPARATION_ONLY` | `2.3`, `3.2`, `3.5` | **`IMPLEMENTED`** *(Prep)* | Production multi-year causal feature build awaits `3.5` store (**`C5`**) |
| `3.7` | Supervised Bust Labeler (`Y` & Threshold $\tau$) | `BLOCKED` | **`C4` (`OPEN`)**, `3.5` | **`BLOCKED`** | Awaits Project Owner **`C4`** sign-off; guarded by `compute_bust_labels_guarded()` |
| `3.8` | LightGBM Training & Purged Chronological Splits | `BLOCKED` | **`C4`**, **`C5`**, `3.6`, `3.7` | **`BLOCKED`** | Blocked on `C4` labels, `C5` multi-year ingestion, & `lightgbm` |
| `3.9` | Probability Calibration & OOD / `ABSTAIN` Cutoffs | `BLOCKED` | **`C4`**, **`C5`**, `3.8` | **`BLOCKED`** | Blocked on `3.8` trained models & validation calibration folds |
| `3.10` | Runtime Scoring Engine & `/replay/*`, `/metadata/contract` APIs | `BLOCKED` | `3.8`, `3.9`, **`C4`**, **`C5`**, Phase 1 | **`BLOCKED`** | Phase 1 `/api/v1/health` kept untouched until calibrated bundles exist |
| `3.11` | Restricted Multi-Year IMD Ops, DB/UI & Excluded Scope | `BLOCKED` / `NOT_APPLICABLE` | **`C5`** (`OPEN`); `C1–C3 Option A` limits | **`BLOCKED`** / **`NOT_APPLICABLE`** | Live bulk IMD/DB/UI blocked on `C5`; `10–16d`, `31`-member mix, transboundary & IMERG = `NOT_APPLICABLE` |
