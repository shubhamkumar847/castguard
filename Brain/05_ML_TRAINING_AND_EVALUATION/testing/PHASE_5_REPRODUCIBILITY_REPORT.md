# CASTGUARD Phase 5 — Reproducibility & Determinism Report

## 1. Determinism Mechanisms Verified

- **Partitioning (`5.1`):** Sorted event dates and canonical record ordering render `SplitManifest.manifest_sha256` invariant to input list permutation (`test_split_determinism_and_record_order_invariance` PASSED).
- **LightGBM Training (`5.4`):** Fixed `random_seed: 42`, `deterministic=True`, `force_row_wise=True`, `n_jobs=1`, yielding byte-identical `booster_model_str` and `artifact_sha256` across repeat runs (`test_lightgbm_trains_deterministically_on_synthetic_and_excludes_quality_metadata` PASSED).
- **Calibration & Metrics (`5.6–5.8`):** Deterministic `SimpleImputer`, logistic/isotonic persistence without unsafe pickle, pure-Python PNG plotting, and SHA-256 checksummed JSON/CSV exports.
- **Environment Pins:** `pyyaml==6.0.4` added to [`requirements.txt`](file:///D:/Jalpaiguri%20Hackathon/requirements.txt); `pip check` returned `0` broken dependencies.

## 2. Persisted Synthetic Validation Bundle

- Directory: `data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth/`
- Registry: [`registry.json`](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase5_synthetic_validation/registry.json) (`v0.1.0-synth`, `PROPOSED_SYNTHETIC`, `record_sha256`: `55580b92b295c91e9b25db3aae2ff83802cb85d1b3184084c4d82d63b572b70b`)
- Bundle SHA-256: `7e4d5c926e62292c6e2c4a4b8e527b70791b91b0b8450a297b8d1134266c9165`
- Explicit disclaimer: Synthetic non-production fixture only (`is_synthetic_non_production: true`, `SCIENTIFIC_SKILL_CLAIMED: false`).
