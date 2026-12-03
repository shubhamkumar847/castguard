# CASTGUARD — Phase 5 Dependency & Status Matrix (`5.1`–`5.10`)

**Date:** `2026-12-03`

| ID | Subphase | Part | Upstream Dependencies | Open Gates | Status Taxonomy Target |
|---|---|---|---|---|---|
| `5.1` | Chronological Split & Grouping | Part 1 | `2.3` (`>=9d` purge), Phase 4 join keys | Official date split policy (`PROPOSED`) + `C5` real span | `IMPLEMENTED_WITH_LIMITATIONS` |
| `5.2` | Historical Baseline | Part 1 | `5.1`, Part 1 `4.4` labels | **`C4`**, **`C5`** for prod labels | `IMPLEMENTED_WITH_LIMITATIONS` |
| `5.3` | Spread-Only Baseline | Part 1 | `5.1`, Part 2 `4.7`/`4.9` schema | **`C4`**, **`C5`** | `IMPLEMENTED_WITH_LIMITATIONS` |
| `5.4` | LightGBM Training | Part 2 | `5.1`, Part 1 labels, Part 2 `4.7` (`18` predictors) | **`C4`**, **`C5`**, `PROPOSED` hyperparams | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` *(prod)* |
| `5.5` | Model Comparison | Part 2 | `5.2`, `5.3`, `5.4`, identical test IDs | **`C4`**, **`C5`** | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` *(prod)* |
| `5.6` | Calibration (Val-Only) | Part 3 | `5.1`, `5.4`/`3.9` calibration logic | **`C4`**, **`C5`**, val sample size | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` *(prod)* |
| `5.7` | Performance Metrics | Part 3 | Model & baseline predictions + test labels | None *(framework)* / **`C4`**, **`C5`** *(real eval)* | `IMPLEMENTED_WITH_LIMITATIONS` |
| `5.8` | Calibration Review & Plots | Part 3 | `5.6`, validation/test predictions | **`C4`**, **`C5`**, sample support | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` *(prod)* |
| `5.9` | Model Artifact Packaging | Part 3 | `5.4`–`5.8`, SHA-256 verification | **`C4`**, **`C5`** for prod approval | `IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` *(prod)* |
| `5.10` | Model Versioning & Lineage | Part 3 | `5.9`, Part 1 `4.6` & Part 2 `4.7` versions | **`C4`**, **`C5`** for prod registry freeze | `IMPLEMENTED_WITH_LIMITATIONS` |
