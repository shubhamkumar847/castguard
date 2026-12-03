# CASTGUARD Phase 7 — Reproducibility & Determinism Report

- **Immutable Replay Seeding & Digests:** `build_sealed_scoring_case()` seals every replay case with canonical JSON SHA-256 (`record_sha256`), re-verified on repository load and every `resolve_for_scoring()` call.
- **Versioned Artifact Integrity:** `TrustedModelLoader` invalidates caches whenever `bundle_manifest.json` bytes change and validates SHA-256 across all component files.
- **Synthetic vs Production Isolation:** `v0.1.0-synth` remains strictly isolated (`ARTIFACT_SYNTHETIC_IN_PROD`) and all synthetic tests carry explicit `is_synthetic_non_production: true` & `scientific_skill_claimed: false` flags.
