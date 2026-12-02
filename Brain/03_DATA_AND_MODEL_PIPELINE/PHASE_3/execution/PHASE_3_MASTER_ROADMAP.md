# CASTGUARD — Phase 3 Master Roadmap (`3.1–3.11` Working Breakdown)

> **[NON-ORIGINAL WORKING DOCUMENT — `AUD-013` NOTICE]**  
> Original `CASTGUARD_Revised_Master_Plan_v2.md` and `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` remain **NOT FOUND** in the workspace (`PHASE_2_AUD013_DISPOSITION_REPORT.md`). This document does **NOT** impersonate those files; it organizes Phase 3 (`3.1–3.11`) strictly from [PHASE_2_MASTER_ROADMAP.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/reports/PHASE_2_MASTER_ROADMAP.md), [2.10_system_architecture_and_api_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.10_system_architecture_and_api_contract.md), approved `C1–C3` baselines, and the Project Owner's authorized Priority `1–5` execution order.

**Date:** `2026-12-02`  
**Phase 3 Authorization:** Explicitly authorized for `WORKABLE`, `WORKABLE_WITH_LIMITATIONS`, and safe `PREPARATION_ONLY` workstreams (`C4` & `C5`-blocked operations withheld).

---

## Phase 3 Sub-Phase Architecture Map (`3.1–3.11`)

| Sub-Phase | Name | Execution Priority | Workability Category | Gate Dependencies |
|---|---|---|---|---|
| **`3.1`** | Data Directory Architecture & Provenance Manifest Schemas | Priority 1 | **`WORKABLE`** | Phase 1 foundation, `C1–C3` |
| **`3.2`** | Approved Scope Validators (`C1` Archive/Ensemble, `C2` Lead 1–9/03Z, `C3` 0.25° Domain, `t0` Causality & DQ Framework) | Priority 1 | **`WORKABLE`** | `C1`, `C2`, `C3` (All `APPROVED`) |
| **`3.3`** | Pipeline Interfaces, Adapter Contracts & Reproducibility Foundations | Priority 1 | **`WORKABLE`** | Phase 1 logging/config, `3.1`, `3.2` |
| **`3.4`** | GEFSv12 & IMD Source Adapters, Integrity Checksums, Retry Handling & Synthetic Fixtures | Priority 2 | **`PREPARATION_ONLY`** *(Safe adapters/fixtures implemented; external/restricted bulk download withheld pending `C5`)* | `3.1`, `3.2`, `3.3`, `C5` (for live IMD ops) |
| **`3.5`** | Forecast De-Accumulation, Mask/Missingness Provenance & Normalized Parquet/Zarr Storage Schemas (`AUD-012`) | Priority 3 | **`WORKABLE_WITH_LIMITATIONS`** *(Deterministic processors/schemas built & tested on synthetic/Phase 0 slices; full 2000–2019 run waits for C5)* | `0.4`, `0.5`, `3.2`, `C5` (for multi-year IMD writes) |
| **`3.6`** | Issue-Time (`t <= t0`) Causal Feature Interfaces & Anti-Leakage Guards | Priority 4 | **`PREPARATION_ONLY`** *(Interfaces, causal predictors over C1 members, and negative leakage tests built; prod features wait for multi-year store)* | `2.3`, `3.2`, `3.5` |
| **`3.7`** | Supervised Bust Labeler (`Y` & Frozen Threshold $\tau$) | Priority 4 | **`BLOCKED`** *(Requires `C4` Project Owner decision; do NOT invent $\tau$ or freeze production labels)* | **`C4` (`OPEN`)**, `3.5` |
| **`3.8`** | LightGBM Model Training & Purged Chronological Evaluation | Priority 4/5 | **`BLOCKED`** *(Requires `C4` labels + multi-year `2000–2019` C5-cleared archive; Phase 0 `12`-event spell forbidden for ML)* | **`C4`**, **`C5`**, `3.6`, `3.7` |
| **`3.9`** | Probability Calibration & OOD / `ABSTAIN` Thresholding | Priority 4/5 | **`BLOCKED`** *(Requires trained models & out-of-sample chronological calibration folds post-`C4`/`C5`)* | **`C4`**, **`C5`**, `3.8` |
| **`3.10`** | Runtime Reliability Scoring Engine & Future `/replay/*`, `/metadata/contract` Endpoints | Priority 5 | **`BLOCKED`** *(Phase 2 API schema blueprint ready; runtime scoring cannot serve synthetic probabilities without `3.8`/`3.9`)* | `3.8`, `3.9`, **`C4`**, **`C5`** |
| **`3.11`** | Restricted Multi-Year IMD Bulk Ingestion, External Deployment, DB & UI *(plus Rejected MVP Scope Variants)* | Priority 5 | **`BLOCKED`** (`C5` bulk ingestion / DB / UI) & **`NOT_APPLICABLE`** (`10–16d 0.50°`, `31`-member mixing, transboundary basins, `GPM IMERG`) | **`C5`**, `C1–C3` permanent boundaries |
