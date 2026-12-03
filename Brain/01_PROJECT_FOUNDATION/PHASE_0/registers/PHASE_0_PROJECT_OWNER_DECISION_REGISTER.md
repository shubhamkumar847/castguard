# CASTGUARD — Phase 0 Project Owner Decision Register (`C1–C5`)

**Status:** **`ALL 5 DECISIONS OPEN — PROJECT OWNER ACTION REQUIRED`**  
**Rule (Phase 0 Gate Section 7):** None of `C1–C5` may be decided or defaulted by engineering. Phase `0.7` formal closure and any transition to Phase 1 remain **strictly blocked** until the Project Owner records explicit written decisions below.

---

## `C1` — Forecast Archive & Ensemble Member Scope

- **Exact Question:** Which historical GEFSv12 archive and ensemble member configuration shall govern CASTGUARD Phase 1 multi-year ingestion, training, and evaluation?
- **Available Choices:**
  - **Option A — GEFSv12 Reforecast (`2000–2019`):** `20` full monsoon years, initialized once daily at `00 UTC`, uniform **`5` daily members (`c00`, `p01..p04`)** (`11` on Wednesdays, zero auth).
  - **Option B — Operational NOAA GEFSv12 (`noaa-gefs-pds`, Sep 23, 2020–present):** Recent `~5–6` years, **`4` cycles/day (`00/06/12/18 UTC`)**, **`31` members (`gec00 + gep01..gep30`)**, matches pitch-deck 31-member note.
  - **Option C — Split Policy:** Train/replay primary model on Reforecast (`2000–2019`, uniform `5` members) and evaluate generalization/transfer separately on Operational GEFSv12 (`2020–2025`, sub-sampled vs full `31` members with explicit model/version shift tracking).
- **Verified Evidence:** [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md), [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md), `access_manifest.json`, and `21/21` local `.idx` files confirming Reforecast daily `5` / Wednesday `11` structure.
- **Technical Implications:** Option B or C requires updating Phase 0 time alignment (`strict_00utc=False`) and Phase 1 schemas to ingest `31` members and `06/12/18 UTC` cycles cleanly (`AUD-006` already hardened cycle checks).
- **Scientific Implications:** Mixing `5`-member Reforecast and `31`-member operational spread without model/regime stratification leaks ensemble-size variance shift into calibration and `P(BUST)`.
- **Risks:** Option B limits historical depth (~5 monsoons vs 20); Option A ends Dec 31, 2019 (excludes 2020–2025 floods).
- **Engineering Recommendation (Non-Binding):** **Option C (or Option A first for MVP baseline)**—use Reforecast `2000–2019` uniform `5` daily members for deep 20-year replay while never mixing operational `31`-member spread uncalibrated.
- **Project Owner Decision:** `[PENDING PROJECT OWNER DECISION]`
- **Approval Date:** `[PENDING]`

---

## `C2` — Approved Verification Lead-Time Horizon

- **Exact Question:** Should IMD-verified daily rainfall `P(BUST)` targets be formally restricted to **Lead Days `1–9` (`003–219 h` after `00 UTC` issue time)**?
- **Available Choices:**
  - **Option A — Cap at Lead Days `1–9` (`003–219 h`):** Strict non-overlapping `03:00–03:00 UTC` exact matching; exclude Lead `0` (non-causal) and Leads `10–16`.
  - **Option B — Extend beyond Day `9` (`10–16`):** Only viable if using operational `0.50°` 6-hourly fallback (`Days:10-16`) with shifted `00Z–00Z` verification (`IMERG`) OR approximate interpolation across `03 UTC` boundaries.
- **Verified Evidence:** [time_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/time_alignment_report.json) proves exact causal `03Z–03Z` alignment holds ONLY for Leads `1–9`; Lead `10+` triggers `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE` and coarsens to `0.50°`; `00Z` vs `03Z` shift introduces up to **`86.15 mm`** single-cell error (`MAE = 1.326 mm`).
- **Technical & Scientific Implications:** Capping at `1–9` guarantees zero temporal boundary error and preserves native `0.25°` geometry without spatial coarsening.
- **Risks:** Attempting Leads `10–16` against IMD daily observations violates exact window matching and mixes `0.25°` and `0.50°` physics.
- **Engineering Recommendation (Non-Binding):** **Option A (Lead Days `1–9` cap)**.
- **Project Owner Decision:** `[PENDING PROJECT OWNER DECISION]`
- **Approval Date:** `[PENDING]`

---

## `C3` — Spatial Domain & Hydrological Basin Policy

- **Exact Question:** What official spatial aggregation unit and verification dataset apply for MVP scoring and evaluation?
- **Available Choices:**
  - **Option A — Mainland-India `0.25°` Grid Cells (`4,964` valid IMD cells):** Immediate zero-interpolation compatibility with verified lattice (`0.00000000°` offset).
  - **Option B — Fully Internal Indian River Basin(s):** Requires Project Owner to supply an authoritative GeoJSON/Shapefile (e.g., CWC/India-WRIS) lying 100% inside IMD's `4,964`-cell mainland mask.
  - **Option C — Transboundary Basin(s) (e.g., Teesta/Brahmaputra) + Satellite/Gauge Hybrid Verification:** Requires basin polygon(s) **AND** adding NASA GPM IMERG (`0.1°`, `30-min`, requires Earthdata Login `.env` credentials under `AUD-008`) to cover the `32.1%–49.9%` non-Indian catchment area masked (`-999.0`) by IMD.
- **Verified Evidence:** [spatial_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/spatial_alignment_report.json) proves `basin_boundary_file_present = false` and quantifies missingness in `26–28°N, 88–90°E` (`32.1%`) and `24–30°N, 88–97°E` (`49.9%`).
- **Technical & Scientific Implications:** Options B/C introduce polygon overlay code (not yet built) and Option C introduces credentialed Earthdata downloads and conservative `0.1° -> 0.25°` regridding.
- **Risks:** Evaluating a transboundary Himalayan basin using IMD-only data leaves up to half of upstream catchment precipitation unobserved.
- **Engineering Recommendation (Non-Binding):** **Option A** for Phase 1 grid-cell MVP baseline (adding **Option B** once an Indian basin shapefile is supplied, or **Option C** if a transboundary basin is mandatory).
- **Project Owner Decision:** `[PENDING PROJECT OWNER DECISION]`
- **Approval Date:** `[PENDING]`

---

## `C4` — Approved `P(BUST)` Error Threshold ($\tau$) & Target Definition

- **Exact Question:** What is the exact approved mathematical definition of a forecast "bust" (`y = 1`) and bust threshold $\tau$ for supervised labeling in Phase 2+?
- **Available Choices (Examples Requiring Formal Selection):**
  - **Option A — Fixed Absolute Error Threshold:** $|F_{\text{mean}} - O| > \tau$ (e.g., $\tau \in \{25, 35, 50\}\text{ mm/day}$) across all valid cells/basins.
  - **Option B — Asymmetric Heavy-Rain Underprediction Bust:** $(O - F_{\text{mean}}) > \tau_1 \;\text{AND}\; O \ge R_{\min}$ (prioritizing missed extreme events relevant to flood-warning double-checking).
  - **Option C — Relative / Quantile-Conditioned or Lead-Specific Threshold:** Regime-normalized or per-lead $\tau(k, \text{basin})$.
- **Verified Evidence:** `matched_cases.csv` contains continuous `fcst_ens_mean_mm`, `obs_imd_mm`, `fcst_error_mean_minus_obs_mm`, and `abs_error_mean_mm` cleanly without pre-manufacturing unapproved binary labels; max observed difference in July 2019 sample reached `374.26 mm` obs vs `73.26 mm` fcst mean.
- **Technical & Scientific Implications:** `tau` dictates positive-class prevalence, calibration behavior, and alert thresholds for `TRUST` (`"NO ELEVATED BUST SIGNAL"`) vs `CAUTION`.
- **Risks:** Choosing $\tau$ purely on the small July 2019 sample causes data leakage and uncalibrated threshold bias; must be frozen by domain policy before multi-year label computation.
- **Engineering Recommendation (Non-Binding):** Formally define a primary $\tau$ policy (e.g., fixed absolute + heavy-rain missed-event sensitivity definition) with domain forecaster review before generating Phase 1/2 labels.
- **Project Owner Decision:** `[PENDING PROJECT OWNER DECISION]`
- **Approval Date:** `[PENDING]`

---

## `C5` — IMD Data Governance & Derived Summary Clearance

- **Exact Question:** Confirm exact IMD non-redistribution compliance boundaries, repository tracking policy for derived `matched_events_summary.csv`, and non-commercial research vs deployment licensing scope.
- **Available Choices:**
  - **Option A — Strict Internal Research Lock (Currently Enforced in `.gitignore`):** Keep raw `.nc`/`.grib2`/`.idx` and **ALL** `data/processed/` outputs (`matched_cases.csv` AND `matched_events_summary.csv`) gitignored and strictly local/internal; pursue formal IMD `dsp.imdpune.gov.in` commercial license prior to any external service deployment.
  - **Option B — Permit Aggregate Event Summary Tracking:** Retain `data/raw/` and `matched_cases.csv` strictly ignored/internal, while explicitly authorizing derived domain-aggregate summary CSVs (`matched_events_summary.csv`) inside private project repository after legal/policy confirmation.
- **Verified Evidence:** [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md), [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore), [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv), and `AUD-008` in [ISSUE_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/ISSUE_REGISTER.md).
- **Technical & Scientific Implications:** Under Option A (safe default already applied), zero IMD raw or derived data can be staged into Git.
- **Risks:** Committing raw IMD `.nc` or cell-level exports publicly violates IMD data supply policy; derived aggregate summary permissibility without written IMD interpretation is `UNVERIFIED` legally.
- **Engineering Recommendation (Non-Binding):** Retain **Option A** until explicit written Project Owner / legal clearance confirms Option B or commercial licensing via `dsp.imdpune.gov.in`.
- **Project Owner Decision:** `[PENDING PROJECT OWNER DECISION]`
- **Approval Date:** `[PENDING]`
