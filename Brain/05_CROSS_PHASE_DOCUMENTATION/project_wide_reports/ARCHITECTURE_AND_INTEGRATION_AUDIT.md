# CASTGUARD — Architecture and Integration Audit

**Audit Date:** `2026-12-02`  
**Target Reference Documents:** [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf) (6 slides), [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md), Missing Approved Master Plan & Phase 1 Roadmap (`AUD-013`)

---

## 1. Current Structural Topology vs Target Architecture

### Implemented Layer (Only `backend/model_training/` Phase 0 Scripts Exist)
- `backend/model_training/scripts/` (`4` scripts):
  - `inspect_phase0_samples.py`: standalone GRIB2/NetCDF inspector (clean dependency on `eccodes`, `netCDF4`, `numpy`).
  - `check_time_alignment.py`: temporal partitioning & de-accumulation utility (`eccodes`, `netCDF4`, `numpy`).
  - `check_spatial_alignment.py`: coordinate lattice & area-weight utility (contains `AUD-011` mid-function `sys.path.insert` import of `check_time_alignment` inside `run_spatial_alignment_check`).
  - `generate_matched_samples.py`: orchestrates `check_spatial_alignment` and `check_time_alignment` via `sys.path.insert` imports (functional scripts, not packaged as an importable Python package).

### Unstarted / Missing Target Architecture Layers (`CASTGUARD_HexArk_v2  final 2026.pdf` Slide 3 & Section 8 Checks)
| Architecture Layer / Component | Expected Stack (Slide 3 / Phase 1 Spec) | Current Workspace State | Audit Status |
|---|---|---|---|
| **Python Packaging & Dependency Manifest** | Pinned `requirements.txt` / `pyproject.toml`, installable package (`backend/`) | Missing (`requirements.txt=False`, `pyproject.toml=False`, no `__init__.py` files; `.venv` has 24 scientific packages only) | **MISSING (`AUD-002`)** |
| **Approved Master Plan & Phase 1 Contract** | `CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` | **NOT PRESENT** (`exists=False`) — approved DB technology, `1.1–1.10` specs, and FastAPI contract undefined locally | **MISSING (`AUD-013`, Blocker)** |
| **FastAPI Application & Entry Point** | `FastAPI`, `Uvicorn`, routers, lifespan startup/shutdown, `/health` | **Not installed (`0` files)** | **NOT_STARTED** |
| **Configuration, Env & Secrets Management** | `.env`, `.env.example`, validated settings (`pydantic-settings`), `.env*` gitignore | No config loader, no `.env`, no `.env.example`; `.gitignore` lacks `.env*` and Git is not initialized | **MISSING (`AUD-002`, `AUD-008`)** |
| **Pydantic Contracts & Validation Layer** | Request/response schemas, enum `TRUST` (`NO ELEVATED BUST SIGNAL`) / `CAUTION` / `ABSTAIN`, OOD flags | **Not installed (`0` files)** | **NOT_STARTED** |
| **Service & ML Inference Layers** | Causal feature pipeline (`02`, `03`), `LightGBM` (`04`), OOD screening (`05`), calibration/abstention (`06`) | **Not installed / `0` files** (`scikit-learn` & `lightgbm` absent) | **NOT_STARTED** |
| **Structured Logging & Error Handling** | Global HTTP exception handlers, structured JSON logging, provenance trace IDs | **None (`0` files)** | **NOT_STARTED** |
| **Database Layer** | *Undefined* (approved DB technology awaits missing roadmap) | **None (`0` files)** | **NOT_STARTED / UNSPECIFIED** |
| **Frontend Integration** | `React · TypeScript · Leaflet · Chart.js` (Slide 3) | **None (`0` files)** | **NOT_STARTED** |

---

## 2. Structural & Integration Risks Discovered

1. **Non-Packaged `sys.path.insert` Coupling (`backend/model_training/`):** Scripts import sibling modules by mutating `sys.path` (`check_spatial_alignment.py:203-204`, `generate_matched_samples.py:30-32`, and all 4 test files). Without a proper `pyproject.toml`/package hierarchy, Phase 1 FastAPI services would struggle to import shared alignment/causality validators cleanly.
2. **Storage Scaling Incompatibility (`AUD-012`):** `generate_matched_samples.py` emits unnormalized 29-column CSVs (`~550 B/row`; `32.64 MB` for `12` events). Reusing CSV for 20-year Phase 1 replay (`~326M` rows) projects `~180 GB` of raw CSV text; Parquet/Zarr/NetCDF keyed on `event_id` is required before multi-year ingestion.
3. **Ensemble & Multi-Cycle Schema Contract Gap (`AUD-006`, `C1`):** Current schema hardcodes `CORE_MEMBERS = ("c00", "p01", "p02", "p03", "p04")` (`5` members) and `00 UTC` cycle math (`req_end_h // 24`), whereas Slide 1/6 assumes `31` operational GEFS members (`00/06/12/18 UTC`). Proceeding without closing `C1` creates schema drift between Phase 0 and Phase 1.
4. **Basin vs Grid Architectural Gap (`C3`):** Slide 1/5 highlights river-basin flood early warning, whereas Phase 0 validates mainland `0.25°` grid cells only because zero basin GeoJSON/shapefiles exist (`basin_boundary_file_present: false`).
5. **No Circular Dependencies or Active Broken Imports in Existing Code:** Existing Phase 0 scripts (`inspect_phase0_samples`, `check_time_alignment`, `check_spatial_alignment`, `generate_matched_samples`) form a clean acyclic DAG (`generate` &rarr; `spatial` &rarr; `time`), parse cleanly (`ast.parse` exit `0`), and pass `10/10` unit tests.
