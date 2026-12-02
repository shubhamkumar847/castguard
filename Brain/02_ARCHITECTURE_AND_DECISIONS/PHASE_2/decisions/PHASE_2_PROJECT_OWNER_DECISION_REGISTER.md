# CASTGUARD — Phase 2 Project Owner Decision Register (`C1–C5`)

**Status:** **`C1, C2 & C3 APPROVED BY PROJECT OWNER (OPTION A EACH) — REMAINING 2 DECISIONS (C4–C5) OPEN BEFORE PHASE 3`**  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Date:** `2026-12-02`  
**Authority Rule:** Engineering provides technical analysis, evidence, trade-offs, and non-binding recommendations below, and **does NOT select or freeze `C4–C5` on the Project Owner's behalf**. Project Owner has explicitly recorded **`C1 = Option A`**, **`C2 = Option A`**, and **`C3 = Option A`**.

---

## Decision Summary Table

| Decision ID | Topic | Status | Impacted Sub-Phases | Blocks Phase 3? |
|---|---|---|---|---|
| **`C1`** | Forecast Archive & Ensemble Members | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | `2.1`, `2.2`, `2.6`, `2.10` | **NO (Resolved)** |
| **`C2`** | Lead Horizon Cap | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | `2.1`, `2.2`, `2.8`, `2.10` | **NO (Resolved)** |
| **`C3`** | Spatial Domain & Basins | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | `2.1`, `2.6`, `2.8`, `2.9`, `2.10` | **NO (Resolved)** |
| **`C4`** | Bust Target Mathematical Definition & Error Threshold ($\tau$) | `OPEN` | `2.1`, `2.4`, `2.5`, `2.6`, `2.7` | **YES** |
| **`C5`** | IMD Data Governance, Attribution & Derived Summary Policy | `OPEN` | `2.1`, `2.9`, `2.10` | **YES** |

---

## `C1` — Forecast Archive & Ensemble Members (`APPROVED_BY_PROJECT_OWNER`)

- **Decision ID:** `C1`
- **Decision:** Forecast Archive & Ensemble Members
- **Selected Option:** **`Option A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Selected Baseline:** **GEFSv12 Reforecast, 2000–2019, 00 UTC, 5 members (`c00`, `p01..p04`)**
- **Decision Rationale:**
  1. A consistent historical forecast archive (`2000–2019`) is selected for the MVP baseline.
  2. The baseline avoids mixing different ensemble sizes in a single unstratified probability calculation.
  3. The 5-member ensemble (`c00`, `p01..p04`) must remain explicitly identified in all relevant metadata and processing contracts.
  4. No claim of calibrated probability or demonstrated ML skill is permitted solely because `C1` is approved.
- **Mandatory Ensemble Integrity Constraints (Preserved & Binding):**
  1. The 5-member Reforecast ensemble must **not** be silently mixed with the 31-member Operational GEFS ensemble (`noaa-gefs-pds`).
  2. Any future Operational GEFS integration must be separately identified and stratified.
  3. Ensemble size (`n_members = 5`) and forecast product identity (`GEFSv12_reforecast`) must be retained in provenance and dataset metadata.
  4. Probability calibration must be evaluated separately if a different ensemble product is introduced.
- **Decision Question:** Which GEFSv12 historical archive, initialization cycles, and ensemble member configuration govern Phase 3 multi-year ingestion, training, calibration, and historical replay?
- **Evaluated Options (Option A Selected):**
  - **Option A — GEFSv12 Reforecast (`noaa-gefs-retrospective`, `2000–2019`) [SELECTED]:** `20` full monsoon seasons, `00 UTC` daily cycle only, uniform **`5` daily members (`c00`, `p01..p04`)** (discarding extra Wednesday `p05..p10` members for cross-week uniformity).
  - **Option B — Operational NOAA GEFSv12 (`noaa-gefs-pds`, Sep 23, 2020–present) [NOT SELECTED FOR MVP]:** Recent `~5–6` seasons, `4` cycles/day (`00/06/12/18 UTC`), **`31` members (`gec00` + `gep01..gep30`)**.
  - **Option C — Split Two-Regime Policy [DEFERRED]:** Future post-MVP operational extension would require separate stratified tracking rather than uncalibrated mixing.
- **Supporting Evidence:**
  - [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md) & `Description_of_reforecast_data.pdf` verify Reforecast covers `2000-01-01` to `2019-12-31` and runs `5` daily / `11` Wednesday members (`00 UTC` only), reconciling the `"31 members"` claim in [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf).
  - [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) & [matched_samples_dq_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/matched_samples_dq_summary.json) confirm `21/21` `.idx` sidecars cover `0–240 h` (`Leads 1–9`) across all `5` core members.
- **Consequences:** Locks Phase 3 MVP forecast product (`GEFSv12 Reforecast`), period (`2000–2019`), initialization cycle (`00 UTC`), uniform `5`-member daily scope (`c00`, `p01..p04`), and ensemble provenance schema. Does **NOT** decide `C2–C5` or authorize Phase 3 start.
- **Approval Date:** `2026-12-02`

---

## `C2` — Lead Horizon Cap (`APPROVED_BY_PROJECT_OWNER`)

- **Decision ID:** `C2`
- **Decision Name:** Lead Horizon Cap
- **Selected Option:** **`Option A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Approved Forecast Lead Horizon:** **Days `1–9` (`003–219 h` from `00 UTC` issue time)**
- **Approved Temporal Matching:** **Exact `03:00–03:00 UTC`** (`08:30–08:30 IST`)
- **Approved Matching Policy:** **Lossless** *(zero temporal interpolation or undocumented approximation; non-causal Lead `0` and Leads `10–16` 6-hourly `0.50°` forecasts are OUT OF SCOPE for the initial MVP; the `10–16`-day `0.50°` hybrid approach is NOT selected)*
- **Decision Rationale:**
  1. A bounded `1–9`-day forecast horizon is selected for the initial MVP.
  2. Exact `03:00–03:00 UTC` matching avoids introducing an undocumented temporal approximation.
  3. Forecasts beyond Day `9` (`> 219 h`) are outside the initial MVP scope.
  4. The `10–16`-day `0.50°` hybrid approach is not selected.
  5. `C2` approval does not establish model skill, calibration quality, or forecast reliability.
- **Decision Question:** Should IMD-verified daily precipitation `P(BUST)` evaluation be capped strictly at **Lead Days `1–9` (`003–219 h` after `00 UTC` initialization)**?
- **Evaluated Options (Option A Selected):**
  - **Option A — Hard Cap at Lead Days `1–9` (`003–219 h`) [SELECTED]:** Exact `03:00–03:00 UTC` (`08:30–08:30 IST`) lossless alignment on native `0.25°` 3-hourly grid; unconditionally reject Lead `0` (non-causal) and Leads `10–16`.
  - **Option B — Extend Beyond Day 9 (`Leads 10–16`) [NOT SELECTED FOR MVP]:** Coarsened `0.50°` 6-hourly forecasts verified against shifted `00Z–00Z` satellite data (`GPM IMERG`) or temporal interpolation across `03 UTC`.
- **Supporting Evidence:**
  - [time_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/time_alignment_report.json) proves exact causal `03:00–03:00 UTC` matching holds ONLY for **Leads `1–9`**. Lead `10+` fails with `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE` and drops to `0.50°` grid spacing. Naive `00Z` vs `03Z` boundary shift produces up to **`86.15 mm`** single-cell mismatch (`MAE = 1.326 mm`).
- **Consequences:** Locks max horizon `k_max = 9`, minimum chronological purge gap ($\ge 9$ days), and runtime `ABSTAIN_OUT_OF_HORIZON` enforcement for `k > 9` (while preserving `C1 = Option A` and leaving `C3–C5` open).
- **Approval Date:** `2026-12-02`

---

## `C3` — Spatial Domain & Basins (`APPROVED_BY_PROJECT_OWNER`)

- **Decision ID:** `C3`
- **Decision Name:** Spatial Domain & Basins
- **Selected Option:** **`Option A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Approved Spatial Contract:**
  - **Geographic Domain:** **Indian mainland**
  - **Spatial Grid:** **`4,964` grid cells** *(verified constant across `2019` in `ind2019_rfp25.nc`; multi-year `2000–2019` IMD mask invariance/cell validity still subject to Phase 3 ingestion QA without assuming every cell/day holds non-missing gauges)*
  - **Spatial Resolution:** **`0.25°`** (`0.25° × 0.25°`)
  - **Initial MVP Scope:** **Indian mainland grid-cell evaluation** *(hydrological river basin polygons NOT required as input for Option A; transboundary basin expansion is OUT OF INITIAL MVP SCOPE; GPM IMERG + Earthdata Login integration is NOT selected)*
- **Decision Rationale:**
  1. A bounded Indian mainland spatial domain is selected for the initial MVP.
  2. The `4,964`-cell, `0.25°` grid provides a defined spatial evaluation scope.
  3. A verified basin boundary file is not currently available in the project workspace.
  4. The known IMD transboundary headwater masking limitations must remain explicitly documented (`~32.1%–49.9%` masked in northern/NE boxes).
  5. `C3` approval does not establish spatial completeness, model skill, forecast reliability, or calibration quality.
- **Preserved Spatial Limitations & Provenance Flags:**
  - IMD masks **`32.1%`** (`26–28°N, 88–90°E`: `26/81` cells) to **`49.9%`** (`24–30°N, 88–97°E`: `462/925` cells) of northern/NE catchment boxes; Indian mainland grid cells do **not** represent complete river-basin or transboundary headwater coverage.
  - `basin_boundary_file_present = false`; no basin polygon is fabricated or inferred.
  - `4,964` valid cells are verified strictly on `ind2019_rfp25.nc`; `2000–2019` annual mask stability and per-cell valid gauge support remain flagged for Phase 3 verification.
- **Evaluated Options (Option A Selected):**
  - **Option A — Indian Mainland `0.25°` Grid Cells (`4,964` IMD Valid Cells) [SELECTED]:** Native exact grid registration (`0.00000000°` offset), zero interpolation.
  - **Option B — Internal Indian River Basin Polygons [NOT SELECTED FOR MVP]:** Requires Project Owner-supplied polygon inside IMD's `4,964`-cell mainland mask (`basin_boundary_file_present = false`).
  - **Option C — Transboundary Basins + Satellite/Gauge Hybrid (`GPM IMERG`) [NOT SELECTED]:** Requires basin polygons plus NASA Earthdata credentials (`AUD-008`) — explicitly excluded under `C3 = Option A`.
- **Supporting Evidence:**
  - [spatial_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/spatial_alignment_report.json) confirms `basin_boundary_file_present = false`, `valid_mainland_cells = 4,964` (`constant_mask_across_2019 = true`, `129 × 135` bounds `6.5°N..38.5°N`, `66.5°E..100.0°E`), and documents `32.1%–49.9%` transboundary masking.
- **Consequences:** Locks Phase 3 MVP spatial scope (`0.25°` Indian mainland grid cells, `(lat, lon)` query keys, IMD verification source only), avoids Earthdata/`IMERG` and shapefile prerequisites for initial MVP, preserves `C1` & `C2`, and leaves `C4–C5` open.
- **Approval Date:** `2026-12-02`

---

## `C4` — Bust Target Definition & Approved Error Threshold ($\tau$)

- **Decision Question:** What exact mathematical bust indicator $Y$ and precipitation error threshold $\tau$ (`mm/day`) define a forecast bust (`P(BUST)`)?
- **Available Options:**
  - **Option A — Symmetric Fixed Absolute Error (`T1`):** $Y = \mathbb{I}(|F - O| > \tau)$ for fixed $\tau \in \mathbb{R}_{>0}\text{ mm/day}$ (sensitivity bands to be evaluated on training years prior to freezing, e.g., domain policy choices around `25`, `35`, `50`, or `64.5 mm/day`).
  - **Option B — Asymmetric Heavy-Rain Underprediction (`T2`):** $Y = \mathbb{I}((O - F) > \tau_{\text{under}} \land O \ge R_{\min})$ targeting catastrophic missed heavy rainfall.
  - **Option C — Regime-Normalized / Dual-Head Contract (`T3`):** Climatology-normalized threshold $\tau(r)$ or separate `(Symmetric Bust, Missed-Heavy-Rain Bust)` probability heads.
- **Supporting Evidence:**
  - [matched_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_cases.csv) stores continuous errors (`obs_max = 374.26 mm`, `fcst_ens_mean_max = 240.29 mm`, eventwise cell MAE `7.41–12.52 mm` in [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv)) without unapproved binary labels.
  - [2.4_bust_target_definition.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.4_bust_target_definition.md) demonstrates on real case `20190710T00Z__L01__lat27.00_lon090.50` (`fcst = 240.29 mm`, `obs = 90.15 mm`) that symmetric `T1` flags $+150.14\text{ mm}$ error as `Y=1` while underprediction-only `T2` labels it `Y=0`.
- **Benefits:** Option A preserves symmetric reliability semantics (`"Know when the forecast cannot be trusted"`). Option B focuses strictly on false dry security. Option C adapts to India's extreme precipitation climatology gradient.
- **Risks:** Choosing $\tau$ after inspecting validation/test performance invalidates out-of-sample calibration (`2.5`). Extremely high $\tau$ creates extreme class sparsity in semi-arid regions; too-low $\tau$ flags minor convective timing noise as `"CAUTION"`.
- **Engineering Recommendation (Non-Binding):** Approve **Option A (fixed physical `mm/day` threshold $\tau$ under invariant lead policy)** or **Option C (Dual-Head `|F-O| > tau` + `O-F > tau_under`)** jointly with meteorologist domain review, **frozen strictly before viewing test years**.
- **Consequences:** Directly governs ground-truth label generation, positive class base rate, calibration curve shape, and downstream `CAUTION` alert thresholds (`2.7`).
- **Exact Project Owner Response Required:** Specify exact target formula (`T1`, `T2`, or `T3`), exact frozen numeric value/rule for $\tau$ (`mm/day`), and any spatial-scale distinction ($\tau_{\text{cell}}$ vs $\tau_{\text{basin}}$ if `C3 != A`). See detailed scientific comparison & leakage-free selection protocol in [PHASE_2_C4_SCIENTIFIC_RECOMMENDATION.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/governance/PHASE_2_C4_SCIENTIFIC_RECOMMENDATION.md).
- **Status:** **`OPEN`** *(Parallel Track A investigation complete; awaiting Project Owner approval)*

---

## `C5` — IMD Data Governance, Derived Summary Clearance & Licensing Scope

- **Decision Question:** What repository, derived-artifact, and deployment-licensing boundaries apply to IMD `0.25°` gridded observations and derived datasets (`matched_cases.csv`, `matched_events_summary.csv`)?
- **Available Options:**
  - **Option A — Strict Internal Research Lock (Currently Enforced):** Raw IMD `.nc`/`.grd` and **all** derived CSV/Parquet tables (`data/processed/` incl. `matched_cases.csv` and `matched_events_summary.csv`) remain `.gitignore`-blocked and strictly local/internal; public/SaaS/operational deployment requires separate procurement via `https://dsp.imdpune.gov.in/`.
  - **Option B — Permit Aggregate Domain Summary Tracking:** Keep raw IMD files and cell-level `matched_cases.csv` strictly ignored/internal, while authorizing non-invertible domain-aggregate telemetry (`matched_events_summary.csv`) inside private project repository after written policy confirmation.
- **Supporting Evidence:**
  - [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md), [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore), and `AUD-008` in [PHASE_0_FINAL_ISSUE_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/registers/PHASE_0_FINAL_ISSUE_REGISTER.md).
- **Benefits:** Option A ensures zero non-redistribution compliance risk. Option B simplifies internal aggregate audit tracking across team clones.
- **Risks:** Exposing raw or cell-invertible IMD rainfall violates IMD non-redistribution rules; legal permissibility of tracking derived spatial averages in Option B is unverified without formal IMD/counsel sign-off.
- **Engineering Recommendation (Non-Binding):** Retain **Option A** until formal written clearance is obtained for Option B or commercial licensing via `dsp.imdpune.gov.in`.
- **Consequences:** Governs `.gitignore` rules, storage encryption/ACLs in Phase 3, and whether future replay endpoints expose cell-level verification residuals or strictly `P(BUST)` reliability metadata.
- **Exact Project Owner Response Required:** Confirm `Option A` (internal research lock) or `Option B`, confirm target deployment licensing path (`internal research MVP` vs `dsp.imdpune.gov.in` commercial procurement), and re-verify Pai et al. (2014) attribution compliance. See asset & Git audit in [PHASE_2_C5_DATA_GOVERNANCE_RECOMMENDATION.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/governance/PHASE_2_C5_DATA_GOVERNANCE_RECOMMENDATION.md).
- **Status:** **`OPEN`** *(Parallel Track B investigation complete; awaiting Project Owner approval)*

---

## Project Owner Sign-Off Block

- **Decision Maker Name / Role:** `Project Owner (C1, C2 & C3 Approved)` / `[PENDING C4–C5]`
- **Signed Choices:** `C1=[OPTION A — APPROVED_BY_PROJECT_OWNER]  C2=[OPTION A — APPROVED_BY_PROJECT_OWNER]  C3=[OPTION A — APPROVED_BY_PROJECT_OWNER]  C4=[ ]  C5=[ ]`
- **External Planning Docs Disposition (`AUD-013`):** `[UNRESOLVED — See PHASE_2_AUD013_DISPOSITION_REPORT.md]`
- **Date:** `2026-12-02` (`C1–C3 Approved; C4/C5/AUD-013 Investigated`) / `[PENDING C4–C5]`
- **Separate Phase 3 Authorization?** `[SELECTIVE WORKABILITY-GATED PHASE 3 AUTHORIZED — Independent 3.1-3.6 Safe Foundations Active; C4/C5-Blocked Ops Remained Blocked]`
