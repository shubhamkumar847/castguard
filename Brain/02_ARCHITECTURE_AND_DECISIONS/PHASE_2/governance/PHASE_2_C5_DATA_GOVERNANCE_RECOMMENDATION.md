# CASTGUARD — Phase 2 C5 Data Governance & Git Hygiene Recommendation

**Decision ID:** `C5` — IMD Data Governance, Derived Summary Clearance & Licensing Scope  
**Investigation Date:** `2026-12-02`  
**Decision Status:** **`OPEN`** *(Technical locks & Git audits verified; legal licensing disposition awaits Project Owner confirmation without assuming commercial or redistribution rights.)*

---

## 1. Asset-by-Asset Governance & Exposure Audit

| Asset Class | Current Workspace State | Risk Classification | Governed Handling Rule (`C5 = Option A` Safe Default) |
|---|---|---|---|
| **Raw IMD Data (`*.nc`, `*.grd`)** | `1` file: `ind2019_rfp25.nc` (`25,431,832 B`, `data/raw/phase0_samples/imd_rainfall/`). **`2000–2018` NOT downloaded.** | **HIGH (Restricted)** | Cite `Pai et al. (2014)`; keep inside gitignored local storage; zero redistribution or external downloads without verified clearance |
| **Processed CSV Data (`data/processed/phase0/`)** | `matched_cases.csv` (`32.64 MB`, embeds cell-level `obs_imd_mm`) & `matched_events_summary.csv` (`2.24 KB`) | **HIGH / MEDIUM** | `data/processed/` gitignored (`Option A`). `matched_cases.csv` is cell-invertible IMD copy -> permanent lock; `matched_events_summary.csv` awaits `C5` ruling |
| **Future Parquet / Zarr Stores (`AUD-012`)** | Not yet created (Phase 3 design) | **HIGH (If verification obs stored)** | Strictly separate `forecast_features_causal.parquet` (public NOAA predictors) from `verification_targets_restricted.parquet` (contains IMD obs/labels); keep verification stores gitignored & ACL-locked |
| **Derived Features (`t <= t0`)** | Interface only (no production files yet) | **LOW** | Computed strictly from public NOAA NODD GEFSv12 + static lat/lon (`C1`, `C3`); zero IMD data embedded (safe once separated from `O_d`) |
| **Model Artifacts (`LightGBM`, Calibrators)** | `0` models built | **MEDIUM** | Trained weights & calibrators do not directly expose raw IMD grids, but training manifest must record provenance (`C5`) and avoid storing raw error residuals verbatim inside public weights |
| **Application & Pipeline Logs** | Phase 1 [logging.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/logging.py) + `*.log` gitignored | **MEDIUM** | Never log cell-level verification values or tokens; redact via [redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/redaction.py) |
| **Aggregate Telemetry & DQ Reports** | `data/reports/phase0/` JSON/CSVs (`access_manifest.json`, `matched_samples_dq_summary.json`, etc.) | **LOW / MEDIUM** | Ensure aggregate statistics are non-invertible (domain means/min/max only) and never publish cell coordinates paired with raw `obs_imd_mm` |
| **Data Manifests** | [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) (`46` files, SHA-256) | **LOW** | Contains hashes, byte lengths, and source URLs only; safe for audit |
| **Data Retention & Access Control** | Local workstation disk (`backups/` gitignored) | **MEDIUM** | Enforce separate offline storage directories (`data/raw/`, `data/processed/`), zero `.env` commits, and private encrypted storage for multi-year Phase 3 ingestion |

---

## 2. Option A vs. Option B Evaluation (Evidence-Based Legal Posture)

Verified directly from IMD CRS Pune portal documentation ([0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md)) and `AUD-008`:
- **Verified Portal Facts:** `cmpg/Griddata` (`Rainfall_25_NetCDF.html`) allows direct downloads for declared research without login/CAPTCHA, mandates citing **Pai et al. (2014), *Mausam* 65(1):1–18**, provides data as-is, and states data are for recipient use without third-party redistribution or unapproved commercial rights (`https://dsp.imdpune.gov.in/` handles formal/commercial supply).
- **Verified Workspace Gap:** No formal IMD commercial license agreement or legal memo permitting derived dataset redistribution exists in the workspace. **Zero commercial-use or public-redistribution permission may be claimed.**
- **Comparison:**
  - **Option A — Strict Internal Research Lock:** Keeps raw IMD `.nc`/`.grd`, `matched_cases.csv`, `matched_events_summary.csv`, and future verification Parquet/Zarr strictly `.gitignore`-excluded and offline-internal; zero public API exposure of raw/cell IMD observations; requires formal `dsp.imdpune.gov.in` procurement before any external/commercial service.
  - **Option B — Aggregate Telemetry Under Verified Licensing Terms:** Retains strict raw + cell lock while permitting non-invertible domain-aggregate telemetry (`matched_events_summary.csv`, model Brier/ECE metrics) in internal/private project tracking **only after** Project Owner verifies applicable licensing terms.
- **Engineering Recommendation (Non-Binding):** Maintain **Option A** strictly across all code and `.gitignore` rules until the Project Owner signs `C5` (and obtains written IMD/counsel license confirmation if transitioning beyond internal research or under Option B).

---

## 3. Repository & Git Tracking Audit (Non-Destructive Inspection)

Inspected via `git -C "D:\Jalpaiguri Hackathon" ls-files`, `git log --all`, and `git status --short`:
- **Already Tracked Datasets:** **`0` files** (repository has `0` commits; `git ls-files` is empty — zero restricted files are committed in Git history).
- **Secrets (`0` Exposed):** `.env` does not exist on disk (`env_absent=True`); `.env.example` contains placeholders only.
- **Restricted Datasets / Backups / Temp Files Protected by `.gitignore`:** `data/raw/` (`46` sample files incl. `ind2019_rfp25.nc`, `.grib2`, `.idx`), `data/processed/` (`matched_cases.csv`, `matched_events_summary.csv`), `data/interim/`, `backups/` (`phase0_pre_remediation_20261202T161500/`), `*.log`, `.venv/`, `.pytest_cache/`, `__pycache__/`.
- **Untracked Non-Restricted Paths Reported by `git status --short` (`36` Top-Level Entries):** `.env.example`, `.gitignore`, root Phase 0/1/2 documentation, `audit/`, `backend/`, `data/` *(directory contains only gitignored `raw/` & `processed/` + tracked-eligible `reports/phase0/` metadata)*, `docs/`, `requirements.txt`.
- **Safe Proposed `.gitignore` Hardening Additions (Recommended prior to future Phase 3 multi-year storage/training, zero data deletion):**
  - `*.parquet`, `*.zarr/`, `data/restricted/`, `data/external/`
  - `artifacts/models/`, `*.lgb`, `*.pkl`, `*.joblib` *(protecting binary weights if trained on restricted verification labels pending `C5`)*
