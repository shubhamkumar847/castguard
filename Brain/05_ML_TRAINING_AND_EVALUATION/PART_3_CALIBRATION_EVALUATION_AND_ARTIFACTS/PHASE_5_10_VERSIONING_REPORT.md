# CASTGUARD Phase 5.10 — Immutable Model Versioning & Lineage Registry Report

**Module:** [`versioning.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/versioning.py)  
**Test Suite:** [`test_model_versioning.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_model_versioning.py)  
**Synthetic Registry Sample:** [`registry.json`](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase5_synthetic_validation/registry.json)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.10_model_versioning_v1`) |
| Testing | `PASSED` (`1/1` comprehensive immutability & tampering test suite) |
| Scientific approval | `PROPOSED` (registered synthetic entries labeled `PROPOSED_SYNTHETIC`) |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`) |
| Production readiness | `BLOCKED` |

## 2. Implemented Behavior

- Implements append-only `ImmutableModelRegistry` rejecting duplicate version overwrites (`IMMUTABLE_VERSION_EXISTS`).
- Enforces `assert_bundle_compatibility()` verifying `feature_schema_version == "4.7_feature_schema_v1"`, `target_version`, `calibrator.base_model_sha256 == lightgbm_model.artifact_sha256`, and on-disk SHA-256 checksums for every bundled artifact (`CHECKSUM_MISMATCH` / `MISSING_BUNDLE_FILE`).
- Separates `PROPOSED_SYNTHETIC`, `PROPOSED_PENDING_OWNER`, and `APPROVED_PRODUCTION` lifecycle states explicitly.
