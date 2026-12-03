# CASTGUARD — Phase 4.6 Versioning Report

**Subphase:** `4.6` — Versioning  
**Manifest Schema:** `4.6_version_manifest_v1`  
**Status:** **`WORKABLE` *(Versioning Framework)* / `BLOCKED` *(Frozen C4/Multi-Year Tags Pending `C4`/`C5`)***  
**Module:** [versioning.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_target/versioning.py) | **Artifact:** [PHASE_4_PART_1_VERSION_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_1_VERSION_MANIFEST.json)

---

## 1. Version Registry & Compatibility Rules

- Tracks `target_version` (`4.1_target_spec_v1`), `error_engine_version` (`4.2_error_engine_v1`), `threshold_config_version` (`4.3_threshold_config_v1`), `label_engine_version` (`4.4_label_pipeline_v1`), and `label_schema_version` (`4.4_label_schema_v1`).
- Enforces `assert_part1_version_compatibility(...)`, failing closed with `INCOMPATIBLE_PART1_VERSIONS` on mismatched or legacy prefixes (verified via negative unit test mixing `"3.0_legacy"` with `"4.2_*"`).
- Stamps canonical `input_dataset_sha256`, `output_labels_sha256`, `processing_config_digest`, and SHA-256 `manifest_sha256`.
