# CASTGUARD Generated Brain.

The project governance folder is at `.brain/`. It was generated from the supplied CASTGUARD package and uses named parallel team branches.

See [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) for the current implementation status, [`docs/REAL_DATA_FEASIBILITY_CHECK.md`](docs/REAL_DATA_FEASIBILITY_CHECK.md) for the provisional point-scale real-data smoke test, and [`data/PROVENANCE_MANIFEST.json`](data/PROVENANCE_MANIFEST.json) for raw-source provenance.

## Current status

- The runnable application under `backend/` and `frontend/` is a **synthetic rule-based replay** on fixture `demo-001` (`SYNTHETIC_REPLAY_ONLY`).
- In synthetic mode, **`p_bust` is `null`** across all states (`TRUST`, `CAUTION`, `ABSTAIN`).
- One provisional single-cell retrospective alignment smoke test (`26.5°N, 88.75°E`, `2019-07-10 00 UTC` GEFSv12 `c00` total precipitation vs. IMD `2019-07-11` rainfall) is documented; it is **not** a Teesta basin average, **not** a passed basin-data gate, and **no real-data model skill has been evaluated**.
- Model training, live ingestion, and production deployment remain `NOT_AUTHORIZED`.
- CASTGUARD estimates forecast-error reliability (`P(BUST)`); it does **not** predict flood probability or issue official flood warnings.

## Final upgraded package

The package includes the presentation and PDF under `deliverables/`, machine-readable contracts under `.brain/.work/contracts/v1/`, a synthetic replay fixture, a model specification, an evaluation protocol, a demo script, and a deterministic validator.

Run: `python3 .brain/tools/validate_brain.py`

## Runnable prototype

The package includes a deterministic synthetic rule-based replay API under `backend/`, a static dashboard under `frontend/`, tests under `tests/test_synthetic_replay_unittest.py` (plus opt-in smoke test `tests/test_real_alignment_smoke_unittest.py`), and a runbook under `docs/SYNTHETIC_REPLAY_RUNBOOK.md`. These verify software-path and contract behavior only; they do not establish real-world forecast skill.
