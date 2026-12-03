# CASTGUARD Phase 6 — Security, Secret & Integrity Verification Report

1. **Secret Exposure Prevention:** Checked `.env` absence (`DOTENV_EXISTS: False`); `response_invariants.py` actively blocks secret substrings (`password`, `secret_key`, `api_key`, `earthdata_token`, `bearer `) prior to emission; exception interceptors map unexpected faults to `SYSTEM_UNEXPECTED_ERROR` `ABSTAIN` without returning tracebacks.
2. **Artifact Integrity:** `load_and_verify_runtime_bundle()` re-computes `package_sha256`, file SHA-256 checksums (`bundle_manifest.file_checksums`), internal `TrainedLightGBMArtifact.artifact_sha256`, `FittedCalibratorArtifact.artifact_sha256`, and `lightgbm_booster.txt` equality before execution.
3. **Synthetic vs Production Isolation:** `ARTIFACT_SYNTHETIC_IN_PROD` and `POLICY_NOT_APPROVED` block synthetic fixture `v0.1.0-synth` cleanly whenever `runtime_mode == "production"`.
4. **Dependency Health:** `python -m pip check` exited `0` (`No broken requirements found.`); `yaml.safe_load` verified both `lightgbm_config.yaml` and `threshold_policy_default.yaml` carry `PROPOSED` governance status.
