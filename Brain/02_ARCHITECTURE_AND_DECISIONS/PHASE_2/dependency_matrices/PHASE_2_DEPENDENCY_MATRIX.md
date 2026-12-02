# CASTGUARD — Phase 2 Cross-Phase Dependency Matrix

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`

---

## 1. Decision & Technical Dependency Matrix

| Node / Workstream | Depends On | Blocks What | Current Status | Notes |
|---|---|---|---|---|
| **Phase 0 (`0.1–0.6`) Data Alignment** | NOAA NODD, IMD NetCDF, Python `3.11.9`, `eccodes` | Historical sample validation | **`DONE`** | `23/23` pytest pass; `matched_cases.csv` (`59,568` rows / `12` events) verified |
| **Phase 1 (`1.1–1.10`) Backend Skeleton** | Python `.venv`, FastAPI, Pydantic Settings | HTTP Foundation (`/api/v1/health`, logging, exceptions) | **`DONE`** (`WITH LIMITATIONS`) | `20/20` Phase 1 pytest + live Uvicorn `200 OK`; `AUD-013` noted |
| **`C1` Archive & Member Scope** | Project Owner sign-off | `2.2`, `2.6`, Phase 3 downloader, ensemble spread features, calibration *(C1 gate cleared; C2/C3/C4/C5 still block Phase 3)* | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | **GEFSv12 Reforecast (`2000–2019`, `00 UTC`, `5` members `c00, p01..p04`)** selected as MVP baseline; 31-member Operational GEFS excluded from unstratified mixing |
| **`C2` Lead Horizon Cap (`1–9` Days)** | Project Owner sign-off | `2.2`, `2.8`, Phase 3 target generator, purge-gap validation (`>= 9d`) *(C2 gate cleared; C3/C4/C5 still block Phase 3)* | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | **Days `1–9` (`003–219 h`)** exact `03:00–03:00 UTC` lossless matching locked; `10–16`-day `0.50°` hybrid NOT selected (`AUD-006`) |
| **`C3` Spatial Domain & Basins** | Project Owner sign-off | `2.8`, `2.6`, Phase 3 grid mask & IMD verification *(C3 gate cleared; C4 & C5 still block Phase 3)* | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | **Indian mainland, `4,964` grid cells, `0.25°` resolution** (`C3 = Option A`); no basin polygon required; transboundary basins & `GPM IMERG` + Earthdata NOT selected; `32.1–49.9%` NE gap preserved |
| **`C4` Bust Target & Threshold $\tau$** | Project Owner sign-off | `2.4`, `2.5`, `2.6`, `2.7`, Phase 3 target labeling, calibration, `CAUTION` threshold | **`OPEN`** | Must freeze prior to inspecting Phase 3 test errors |
| **`C5` IMD Governance & Derived Rules** | Project Owner / legal policy sign-off | `2.9`, Phase 3 repo storage & API exposure rules | **`OPEN`** | Option A lock currently enforced by `.gitignore` |
| **`AUD-013` Missing Roadmap Docs** | Project Owner provision or formal supersession | Formal closure alignment | **`UNRESOLVED / ABSENT`** | `CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` absent |
| **`AUD-012` Parquet/Zarr Storage Design** | `C1`, `C2`, `C3` (`ALL APPROVED`), `C4–C5` | Phase 3 multi-year storage scalability | **`DEFERRED TO PHASE 3`** | Avoids `~180 GB` multi-year verbose CSV bloat |
| **Phase 3 Multi-Year Ingestion, ML & Calibration** | `C4–C5` (with `C1–C3` approved), `AUD-013` disposition, explicit Phase 3 authorization | All Phase 3–4 model, calibration, and replay endpoints | **`NOT AUTHORIZED / BLOCKED`** | Zero Phase 3 code started |
