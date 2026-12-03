# CASTGUARD — Phase 5 Approval & Blocker Register

**Date:** `2026-12-03`

| Gate ID | Item | Status | Phase 5 Impact | Required Action |
|---|---|---|---|---|
| **`C1–C3`** | Forecast archive (`5` members `00Z` 2000–2019), Leads `1–9` `03Z–03Z`, `0.25°` India grid | **`APPROVED`** | Enforced across `5.1–5.10` | Preserve intact |
| **`C4`** | BUST Target (`T1`/`T2`/`T3`) & Frozen Threshold $\tau$ | **`OPEN`** | **BLOCKS** production labels, production baseline fitting (`5.2`/`5.3`), production LightGBM (`5.4`), calibration (`5.6`), and production artifact certification (`5.9`) | Owner formal approval of `C4` |
| **`C5`** | Multi-Year IMD Acquisition & Derived-Data Licensing | **`OPEN`** | **BLOCKS** multi-year `2000–2019` dataset ingestion (`Phase 0` has only `12` July 2019 events, insufficient for ML) | Owner formal approval of `C5` |
| **`P5-SPLIT-POLICY`** | Official Multi-Year Chronological Date Boundaries (`train/val/test`) | **`PROPOSED`** | Engineering uses `PROPOSED` chronological group-split fractions with `>= 9`-day purge; must be approved before official `2000–2019` benchmark | Owner approval of split policy |
| **`P5-LGBM-CFG`** | Default LightGBM Hyperparameter YAML (`configs/lightgbm_config.yaml`) | **`PROPOSED`** | Experimental defaults documented for software pipeline validation; requires validation tuning once real data exist | Owner/research review post-`C4`/`C5` |
| **`AUD-013`** | Missing Legacy Roadmap Docs | **`UNRESOLVED`** | Preserved non-fabricated | Owner disposition |
