# CASTGUARD Phase 6 — Dependency Matrix

| Subphase | Depends On (Upstream / Earlier Subphases) | Blocks / Required By | Current Status |
| :--- | :--- | :--- | :--- |
| `6.1` Input Quality Validation | `C1–C3`, `validators.py`, `4.7_feature_schema_v1` | `6.2`, `6.4`, `6.10`, `6.12` | Software Ready |
| `6.2` Supported Scope Validation | `C1–C3`, `6.1` | `6.4`, `6.8`, `6.12` | Software Ready |
| `6.3` Compatibility & Integrity | `4.1–4.7`, `5.9–5.10`, `versioning.py` | `6.4`, `6.11`, `6.12` | Software Ready |
| `6.4` Prediction & Calibration | `6.1–6.3`, `part2_pipeline.py`, `lightgbm_trainer.py`, `calibration.py` | `6.5–6.8`, `6.10`, `6.12` | Software Ready; Prod Blocked (`C4`, `C5`) |
| `6.5` Threshold Policy | `C4`, `5.6` calibrated val lineage | `6.6`, `6.7`, `6.11`, `6.12` | Framework Ready; Policy Blocked (`C4=OPEN`) |
| `6.6` TRUST State | `6.1–6.5`, `6.9–6.11` | `6.12` | Framework Ready; Prod Blocked (`C4`) |
| `6.7` CAUTION State | `6.1–6.5`, `6.9–6.11` | `6.12` | Framework Ready; Prod Blocked (`C4`) |
| `6.8` ABSTAIN State | `6.1–6.5`, `6.9` | `6.11`, `6.12` | Active Fail-Closed Default |
| `6.9` Reason-Code Registry | Phase 3/5 reason codes, `6.1–6.8` | `6.1–6.8`, `6.10–6.12` | Software Ready |
| `6.10` Evidence & Explanations | `6.1`, `6.4–6.8` | `6.11`, `6.12` | Software Ready |
| `6.11` Global Response Invariants | `6.3–6.10` | `6.12`, API boundary | Software Ready |
| `6.12` Comprehensive Safety Testing | `6.1–6.11`, existing Phase 0–5 suites | Phase 6 Handoff | Pending Execution |
