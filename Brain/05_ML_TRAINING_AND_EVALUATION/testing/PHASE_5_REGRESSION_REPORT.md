# CASTGUARD Phase 5 — Regression & Isolation Report

**Command:** `.venv\Scripts\python.exe -m pytest backend/tests backend/model_training/tests -v`  
**Result:** **`111 passed, 1 warning in 36.24s`**

## 1. Existing Phase Suites Preserved (`88` Tests)

- **Phase 0 (`backend/model_training/tests/test_phase0_*.py`):** `23/23` passed cleanly with zero edits to Phase 0 scripts or tests.
- **Phase 1 (`backend/tests/test_*.py`):** All existing configuration, logging/redaction, schema, and FastAPI health tests passed.
- **Phase 3 (`backend/tests/phase3/test_*.py`):** All adapters, causality, contracts, labeling, training, calibration, runtime scoring API, and end-to-end tests passed.
- **Phase 4 (`backend/tests/phase4/test_*.py`):** All Part 1 target/label and Part 2 feature schema, ensemble stats, agreement, lead-time, cycle stability, data quality, leakage guard, and validation tests passed.
- **Phase 5 New (`backend/model_training/tests/test_*.py`):** `23/23` passed.
