# CASTGUARD — Phase 0 Final Feasibility Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Phase:** 0 — Data Feasibility & Research Gate  
**Date:** `2026-12-02` *(Post-Audit Remediation Revision)*  
**Scientific Recommendation:** **`CONDITIONAL GO`**  
**Current Gate Status:** **`PHASE_0_BLOCKED`** *(Technical Phase 0 work verified complete `23/23`; formal closure gated on Project Owner decisions **`C1–C5`** and explicit human approval)*  
**Full Reassessment:** [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) | **Closure Package:** [PHASE_0_FINAL_CLOSURE_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_CLOSURE_REPORT.md)  
**Master Tracker:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 1. Executive Decision

**Recommendation: `CONDITIONAL GO`**

The paired historical replay datasets (**NOAA GEFSv12 Reforecast `apcp_sfc`** + **IMD `0.25° × 0.25°` Daily Gridded Rainfall**) are **technically reproducible and scientifically defensible** for rainfall forecast reliability intelligence (`P(BUST)`) over mainland India for **Lead Days 1–9 (`003–219 h`)**, subject to **explicit written Project Owner resolution of Conditions `C1–C5`** before Phase 1 begins.

CASTGUARD does **not** generate weather forecasts, predict flood probability, issue flood warnings, recommend evacuation, or declare any area safe. `TRUST` uses the approved wording **`"NO ELEVATED BUST SIGNAL"`**. Phase 0 claims **zero predictive skill** and starts **zero Phase 1 or Phase 2 work**.

---

## 2. Sub-Phase Completion Summary (Post-Remediation)

| Sub-Phase | Status | Core Deliverable | Key Verified Evidence |
|---|---|---|---|
| `0.1` Data Source Research | `DONE` | [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md) | Official NOAA spec, AWS Registry, IMD `Rainfall_25_NetCDF`/`Bin` metadata, Pai et al. (2014); fixed boundaries synced in `backend_brain.md` (`AUD-010`) |
| `0.2` Data Access Verification | `DONE` | [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md) | Deduplicated manifest [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json): **`46` unique files (`252,168,389` bytes: `23` GRIB2 + `22` `.idx` + `1` `.nc`, `0` SHA mismatches)**; hardened `.gitignore` + root `.git/` (`AUD-002`, `AUD-005`, `AUD-008`) |
| `0.3` Data Structure Inspection | `DONE` | [0.3_data_structure_inspection.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.3_data_structure_inspection.md) | [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py); pinned [requirements.txt](file:///D:/Jalpaiguri%20Hackathon/requirements.txt) (`Python 3.11.9`); `_FillValue` fallback; `7/7` tests pass (`AUD-002`, `AUD-011`) |
| `0.4` Time Alignment Check | `DONE` | [0.4_time_alignment_check.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.4_time_alignment_check.md) | [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py); `03:00–03:00 UTC` exact Leads `1–9`; cycle/member/duplicate/year guards; `8/8` tests pass (`AUD-006`, `AUD-016`) |
| `0.5` Spatial Alignment Check | `DONE` | [0.5_spatial_alignment_check.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.5_spatial_alignment_check.md) | [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py); `0.00000000°` offset across `4,964` cells; shape/lon guards; `6/6` tests pass (`AUD-015`) |
| `0.6` Matched Sample Generation | `DONE` | [0.6_matched_sample_generation.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.6_matched_sample_generation.md) | [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py); `59,568` rows (`fa86f792...`), India clamps **`9,561`** (`-0.09 mm`), `21/21` `.idx` coverage verified; **`23/23` suite pass** |
| `0.7` Feasibility Report & Go/No-Go | `BLOCKED` | [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) | Complete with verified commands (`AUD-003` resolved); gated on Project Owner decisions **`C1–C5`** and formal approval |

---

## 3. Critical Technical & Scientific Findings

1. **Ensemble Member Scope vs Slide Deck:** `CASTGUARD_HexArk_v2  final 2026.pdf` cites 31 GEFSv12 members (real-time `noaa-gefs-pds`, Sep 2020–present), whereas **2000–2019 GEFSv12 Reforecast has `5` daily members (`c00`, `p01–p04`)** and `11` on Wednesdays at `00 UTC`.
2. **Mandatory `eccodes` & Quantization Clamping:** `Days:1-10` overlaps `(h, h+3)` and `(h, h+6)` steps (`cfgrib` hides `startStep`). De-accumulation `(h, h+6) - (h, h+3)` produces negative residuals strictly within `[-0.10, 0.0) mm` globally (`3,210,427` global cell-step clamps; **`9,561` Indian mainland clamps, min `-0.0900 mm`**), clamped cleanly after asserting `diff >= -0.15 mm`.
3. **`03:00–03:00 UTC` Matching & Lead `1–9` Limit:** IMD days span `03:00–03:00 UTC` (`08:30–08:30 IST`). Exact matching holds strictly for **Lead Days `1–9` (`003–219 h`)**; Lead `0` is non-causal and Leads `10–16` lack `03 UTC` boundaries (`0.50°`, 6-hourly). All `21` local `Days_1-10` `.idx` sidecars confirm upstream availability for Leads `1–9`, while local `p01..p04` GRIB2s were byte-range subsetted to `0–102 h` (`Leads 1–4`).
4. **Lattice Alignment & Transboundary Gap:** Exact `0.00000000°` match across `4,964` Indian mainland `0.25°` cells; IMD masks `32.1%`–`49.9%` of northern/northeastern transboundary boxes and zero basin shapefile exists locally.
5. **Effective Sample Size Warning (`AUD-009`):** `59,568` matched rows span **`12` correlated forecast-lead events across `3` initialization cycles (`2019-07-08..10 00Z`), `6` overlapping IMD dates, and `1` July 2019 monsoon spell**. All `297,840` (`c00..p04`) forecast values trace to raw GRIB2 with `0.000000 mm` max diff; CSV hashes are bit-for-bit deterministic (`fa86f792...`, `23/23` tests pass).

---

## 4. Open Project Owner Decisions Required (`C1–C5`)

Formal decision register: [PHASE_0_PROJECT_OWNER_DECISION_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/registers/PHASE_0_PROJECT_OWNER_DECISION_REGISTER.md).

1. **`C1` — Forecast Archive & Member Strategy:** GEFSv12 Reforecast (`2000–2019`, 5 daily members) vs Operational GEFSv12 (`noaa-gefs-pds`, Sep 2020–present, 31 members) vs split train/eval policy.
2. **`C2` — Lead Horizon Scope:** Approve capping IMD-verified `P(BUST)` targets at **Lead Days `1–9` (`003–219 h`)**.
3. **`C3` — Spatial Unit & Transboundary Domain:** Approve mainland-India `0.25°` grid cells OR supply an authoritative basin GeoJSON/Shapefile (with IMERG policy if transboundary).
4. **`C4` — Bust Error Threshold ($\tau$):** Approve exact error threshold and target formulation before Phase 1 labeling.
5. **`C5` — IMD Data Governance & Derived Summary Clearance:** Confirm internal-only non-redistribution rules, approval/exclusion status of `matched_events_summary.csv`, and non-commercial scope.

---

## 5. Remediation Execution History (`AUD-003`, `AUD-005`, `AUD-009`, `AUD-014`)
- **Updates Performed:** Replaced inflated manifest count (`47` -> `46` unique files, `252,168,389 B`), separated `9,561` India-valid clamps from `3,210,427` global clamps, disclosed `1`-episode / `3`-cycle non-independence and `21`-file `.idx` Lead `1–9` proof, updated safety/test evidence (`23/23` pytest pass), and linked [PHASE_0_FINAL_CLOSURE_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_CLOSURE_REPORT.md). Historical `0.2`–`0.7` findings remain preserved in [PHASE_0_REMEDIATION_CHANGELOG.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/summaries/PHASE_0_REMEDIATION_CHANGELOG.md).
