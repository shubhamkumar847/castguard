# CASTGUARD — Project Overview

**Project Name:** CASTGUARD — Forecast Reliability Intelligence  
**Authoritative Knowledge Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)  
**Documentation Map:** [PROJECT_DOCUMENTATION_MAP.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/PROJECT_DOCUMENTATION_MAP.md)

---

## 1. Objective & Safety Guardrails

CASTGUARD evaluates the reliability of a defined existing precipitation forecast using historical forecast and observation data via calibrated **`P(BUST)`** *(probability that a defined forecast exceeds an approved forecast-error threshold)*.

CASTGUARD **does NOT**:
- Generate a new weather forecast.
- Predict flood probability or replace official hydrological/meteorological agency warnings.
- Issue official flood warnings, recommend evacuation, or declare any location safe.
- Render `TRUST` as a safety declaration (approved `TRUST` wording: **`"NO ELEVATED BUST SIGNAL"`**).

## 2. Approved vs Open Governance Decisions

- **`C1` (`APPROVED` — Option A):** `GEFSv12_reforecast` (`2000–2019`, `00 UTC`, exact `5` members `c00, p01..p04`), never mixed with 31-member Operational GEFS.
- **`C2` (`APPROVED` — Option A):** Lead Days `1–9` (`003–219 h`), exact lossless `03:00–03:00 UTC` matching.
- **`C3` (`APPROVED` — Option A):** Indian mainland (`4,964` reference valid cells at `0.25°`, `129 × 135`); transboundary basins & GPM IMERG excluded.
- **`C4` (`OPEN`):** BUST target formulation (`T1`/`T2`/`T3`) and numeric error threshold $\tau$.
- **`C5` (`OPEN`):** Multi-year IMD research acquisition, derived-data storage, and licensing terms.
- **`AUD-013` (`UNRESOLVED`):** Historical legacy draft files missing (`CASTGUARD_Revised_Master_Plan_v2.md`, `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`).

## 3. Repository Layer Separation

- **`Brain/`:** Centralized Markdown documentation, phase reports, architectural designs, governance registers, and [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md).
- **`backend/`:** Python packages (`app/`, `pipelines/`, `phase4_target/`, `phase4_features/`, `model_training/`) and automated `pytest` suites.
- **`data/`:** Raw/processed datasets, manifests, and reports (`raw/` & `processed/` gitignored).
- **Workspace Root `*.json`:** Machine-readable Phase 0–4 JSON summaries, manifests, and handoff contracts kept at canonical root/manifest paths.
