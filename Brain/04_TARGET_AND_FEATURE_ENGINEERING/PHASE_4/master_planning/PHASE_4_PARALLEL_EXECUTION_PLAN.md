# CASTGUARD — Phase 4 Parallel Execution Plan

**Date:** `2026-12-03`  
**Active Scope:** Part 1 (`4.1–4.6`) Only — Sequential Calculation Respecting Upstream Contracts

---

## 1. Part 1 Execution Waves (`4.1–4.6`)

| Execution Group | Subphases | Execution Mode | Rationale |
|---|---|---|---|
| **Group A — Foundation** | `4.1` Target Spec + `4.6` Versioning Primitives | **Parallel** | `4.6` semantic version schemas & SHA-256 helpers depend only on `contracts.py`; `4.1` defines target formulations independently of `4.6` code internals |
| **Group B — Calculation** | `4.2` Error Engine -> `4.3` Threshold Engine | **Sequential (`4.2` after `4.1`; `4.3` after `4.1` & `4.2`)** | Error conventions depend on target contract (`4.1`); threshold evaluation consumes errors from `4.2` |
| **Group C — Label Integration & Validation** | `4.4` Label Generation Pipeline -> `4.5` Independent Label Validation | **Sequential** | Composes Phase 3 `BustLabelEngine` on top of `4.1–4.3`, then runs boundary, exclusion & hand-computed checks (`4.5`) |
| **Group D — Handoff Finalization** | `4.6` Final Manifests + Handoff JSON/Reports | **Sequential Final** | Locks `PHASE_4_PART_1_VERSION_MANIFEST.json` & `PHASE_4_PART_1_HANDOFF_MANIFEST.json`, then **HALTS** for Project Owner authorization |

## 2. Part 2 Actual Execution (`4.7–4.15` — Executed Under Project Owner Authorization)

1. **Step 1 (`4.7` Foundation):** Locked `backend/phase4_features/feature_schema.py` & `feature_schema.json` (`28` fields, `schema_sha256` verified) prior to parallel compute modules.
2. **Step 2 (`4.8–4.14` Parallel Workstreams):** Implemented `data_quality.py`, `leakage_guard.py`, `ensemble_centre.py`, `ensemble_spread.py`, `ensemble_agreement.py`, `lead_time.py`, and `cycle_stability.py` strictly against `4.7` shared names, units & nullability rules.
3. **Step 3 (`4.15` Integration):** Connected `feature_validator.py` + `part2_pipeline.py` with full schema, Part 1 handoff, and Phase 3 `causal_v1` projection verification.
