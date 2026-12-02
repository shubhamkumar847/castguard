# CASTGUARD Phase 3 — End-to-End Forecast Reliability Pipeline Architecture

**System Layer:** Phase 3 Integrated Offline Data & Reliability Pipeline (`3.1`–`3.11`)  
**Approved Scientific Baseline:** `C1 = Option A` (`GEFSv12_reforecast`, `2000–2019`, `00 UTC`, `5` members), `C2 = Option A` (Leads `1–9`, `03:00–03:00 UTC` lossless), `C3 = Option A` (Indian mainland, `0.25°`, `129 × 135`, `4,964` reference cells).  
**Open Gates Enforced Fail-Closed:** `C4` (`OPEN`), `C5` (`OPEN`), `AUD-013` (`UNRESOLVED`).  
**Orchestrator Module:** [orchestrator.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/orchestrator.py) (`Phase3PipelineOrchestrator`)

---

## 1. End-to-End Pipeline & Fail-Closed Gate Diagram

```mermaid
flowchart TD
    Cfg["PipelineRunConfig & Phase3ReplayInputs"] --> S34["Stage 3.4: Data Ingestion Adapters & Integrity (PREPARATION_ONLY)"]
    S34 -->|Stage34IngestionOutput + SHA-256 Digest| G34{"3.4 PASSED?"}
    G34 -->|No / C5 Attempt / Bad Hash| FAIL["Fail-Closed Halt -> PipelineExecutionAudit (FAILED)"]
    G34 -->|Yes| S35["Stage 3.5: Temporal 03Z-03Z & Spatial 0.25deg Normalization (WORKABLE_WITH_LIMITATIONS)"]
    S35 -->|Stage35NormalizationOutput + DataQualitySummary| G35{"3.5 PASSED?"}
    G35 -->|No / Lead>=10 / Drift / NaN| FAIL
    G35 -->|Yes| S36["Stage 3.6: Causal t<=t0 Ensemble Features & Anti-Leakage (PREPARATION_ONLY)"]
    S36 -->|Stage36CausalOutput + CausalFeatureVector| G36{"3.6 PASSED?"}
    G36 -->|No / t_avail>t0 / Leakage Key| FAIL
    G36 -->|Yes| S37["Stage 3.7: Supervised Bust Labeler Y & tau (BLOCKED: C4_OPEN)"]
    S37 --> S38["Stage 3.8: LightGBM Training & Chronological Eval (BLOCKED: C4_OPEN, C5_OPEN)"]
    S38 --> S39["Stage 3.9: Probability Calibration & OOD Cutoffs (BLOCKED: C4_OPEN, C5_OPEN)"]
    S39 --> S310["Stage 3.10: Runtime Scoring & Replay Endpoints (BLOCKED: C4_OPEN, C5_OPEN)"]
    S310 --> S311["Stage 3.11: Cross-Stage Audit PASSED + Bulk IMD/DB/UI BLOCKED + Excluded Variants NOT_APPLICABLE"]
    S311 --> Audit["PipelineExecutionAudit JSON (Sanitized Logs + Provenance Chain)"]
```

---

## 2. Cross-Stage Handoff & Integrity Guarantees

1. **Deterministic Digest Lineage:** `compute_config_digest` hashes the validated `PipelineRunConfig` into `config_digest` stamped on every `StageValidationResult` ([stage_contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/stage_contracts.py)).
2. **Manifest-to-Event Binding:** Stage `3.4` computes `source_manifest_sha256` from verified `DatasetManifest` bytes/checksums (or validated dry-run plan hash) and passes it directly into Stage `3.5` `NormalizedEventRecord.source_manifest_sha256`.
3. **Fail-Closed Upstream Enforcement:** Every downstream stage (`3.5`, `3.6`, `3.11`) checks `upstream.validation.status == "PASSED"` before computing any array or statistical feature; failure immediately cascades a controlled halt (`UPSTREAM_STAGE_*_FAILED`).
4. **Gate Boundary Isolation:** Stages `3.7` (`compute_bust_labels_guarded`) through `3.10` remain strictly gated (`StageStatus = "BLOCKED"`) and fail if any bypass flag (`attempt_bust_labeling=True` or `attempt_live_imd_ingestion=True`) is invoked.
5. **Sanitized Audit Serialization:** All audit entries pass through `sanitize_restricted_log_context` ([processors.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/processors.py)), stripping `RESTRICTED_OBS_LOG_KEYS` and credential strings before JSON emission to `data/reports/phase3_audit_<run_id>.json`.
