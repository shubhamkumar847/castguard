# CASTGUARD — Phase 4 Dependency Matrix (`4.1`–`4.15`)

**Date:** `2026-12-03`  
**Authorization Gate:** **Part 1 (`4.1–4.6`) Implemented with `C4`/`C5` Limits; Part 2 (`4.7–4.15`) Authorized & Implemented (`PHASE_4_PART_2_FINAL_REPORT.md`); Phase 4 Not Frozen / Phase 5 Not Started**

---

## 1. Subphase Dependency & Workability Table

| ID | Name | Part | Upstream Technical Dependencies | Governance / Approval Gates | Current Workability | Authorized? |
|---|---|---|---|---|---|---|
| `4.1` | Target Implementation | Part 1 | `2.4`, `C1–C3`, `contracts.py` | **`C4` (`OPEN`)** for formula freeze | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (prod) | **YES (Prep/Spec)** |
| `4.2` | Error Calculation | Part 1 | `4.1`, `validators.py` | `C5` for restricted IMD storage | `WORKABLE_WITH_LIMITATIONS` | **YES** |
| `4.3` | Threshold Application | Part 1 | `4.1`, `4.2` | **`C4` (`OPEN`)** for frozen $\tau$ | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (prod) | **YES (Template/Engine)** |
| `4.4` | Label Generation | Part 1 | `4.1–4.3`, `labeling.py` | **`C4` (`OPEN`)**, **`C5` (`OPEN`)** | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (prod) | **YES (Synthetic/Prep)** |
| `4.5` | Label Validation | Part 1 | `4.4` | `C4` for prod labels | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (prod) | **YES** |
| `4.6` | Versioning | Part 1 | `4.1–4.5`, `compute_config_digest` | Final frozen refs wait `C4` | `WORKABLE` *(Framework)* / `BLOCKED` *(Frozen C4)* | **YES** |
| `4.7` | Feature Schema | Part 2 | Part 1 handoff (`4.6`) | `C1–C3` (`APPROVED`) | **`DONE`** *(Schema Contract)* | **YES** |
| `4.8` | Ensemble Centre | Part 2 | `4.7`, `C1` | Multi-year archive (`C5`) | **`IMPLEMENTED`** | **YES** |
| `4.9` | Ensemble Spread | Part 2 | `4.7`, `C1` | Multi-year archive (`C5`) | **`IMPLEMENTED`** | **YES** |
| `4.10` | Ensemble Agreement | Part 2 | `4.7`, `C1` | Multi-year archive (`C5`) | **`IMPLEMENTED`** | **YES** |
| `4.11` | Lead Time | Part 2 | `4.7`, `C2` | None (`C2` locked) | **`DONE`** | **YES** |
| `4.12` | Cycle Stability | Part 2 | `4.7`, `4.14`, prior cycles | Historical cycles absent locally | **`IMPLEMENTED_WITH_LIMITATIONS`** | **YES** |
| `4.13` | Missingness & Data Quality | Part 2 | `4.7`, `validators.py` | Multi-year mask audit (`C5`) | **`IMPLEMENTED`** | **YES** |
| `4.14` | Strict Leakage Prevention | Part 2 | `4.7`, `validators.py`, Part 1 forbidden list | None | **`DONE`** | **YES** |
| `4.15` | Feature Validation & Integration | Part 2 | `4.7–4.14`, Part 1 handoff | **`C4`**, **`C5`** for full real-data prod run | **`IMPLEMENTED_WITH_LIMITATIONS`** | **YES** |
