# CASTGUARD Phase 6 — Reproducibility & Determinism Report

- **Deterministic Inference & Feature Pipeline:** Same validated inputs yield byte-identical `input_provenance_sha256`, deterministic Phase 4.7 features via `Phase4Part2Pipeline`, deterministic LightGBM probabilities, and deterministic Platt/Isotonic calibrated values.
- **Deterministic Checksum-Sealed Policy:** `build_threshold_policy_artifact()` computes canonical sorted-JSON SHA-256 (`policy_sha256`) verified by `validate_threshold_policy()`.
- **Explicit Non-Production Evidence Note:** Runtime integration tests use synthetic fixture `v0.1.0-synth` (`is_synthetic_non_production: true`) purely to verify software correctness and fail-closed safety guarantees; zero real-world skill or production calibration is claimed.
