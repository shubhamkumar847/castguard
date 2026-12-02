# CASTGUARD Generated Brain

The project governance folder is at `.brain/`. It was generated from the supplied CASTGUARD package and uses named parallel team branches.

## Final upgraded package

The final package includes the approved editable presentation and PDF under `deliverables/`, complete machine-readable contracts under `.brain/.work/contracts/v1/`, a synthetic replay fixture, a model specification, an evaluation protocol, a demo script, and a deterministic validator.

Run: `python3 .brain/tools/validate_brain.py`

## Runnable prototype

The package includes a deterministic synthetic replay API under `backend/`, a static dashboard under `frontend/`, tests under `tests/`, and a runbook under `docs/SYNTHETIC_REPLAY_RUNBOOK.md`. These prove software-path behavior only; they do not prove real-world forecast skill.
