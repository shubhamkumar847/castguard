# CASTGUARD — Project Documentation Map

**Master Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)  
**Governance Rules:** [DOCUMENTATION_GOVERNANCE.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/DOCUMENTATION_GOVERNANCE.md)  
**Reorganization Mapping JSON:** [BRAIN_REORGANIZATION_FILE_MAPPING.json](file:///D:/Jalpaiguri%20Hackathon/Brain/BRAIN_REORGANIZATION_FILE_MAPPING.json)

---

## 1. Where Documentation Lives Inside `Brain/`

| Location | Authoritative Contents |
|---|---|
| `Brain/00_MASTER_INDEX/` | Master index ([backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)), overview, map & governance rules |
| `Brain/01_PROJECT_FOUNDATION/PHASE_0/` | Phase 0 subphases (`0.1–0.7`), closure/test reports, scientific validation, issue & decision registers, verification matrix (`8` root `.md` + `7` subphase `.md`) |
| `Brain/01_PROJECT_FOUNDATION/PHASE_1/` | Phase 1 subphases (`1.1–1.10`), implementation, inventory, readiness, test reports, changelog & verification matrix (`6` root `.md` + `10` subphase `.md`) |
| `Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/` | System architecture diagrams, scientific contract (`2.1–2.11`), `C1–C3` decision reports, `C4`/`C5`/`AUD-013` governance analyses, dependency matrices & readiness reports |
| `Brain/03_DATA_AND_MODEL_PIPELINE/PHASE_3/` | Phase 3 roadmap, workability assessment, stage contracts & pipeline architecture diagram, `3.7–3.11` completion reports, verification matrix & changelog |
| `Brain/04_TARGET_AND_FEATURE_ENGINEERING/PHASE_4/` | Phase 4 master plans, assumptions & blocker registers, Part 1 (`4.1–4.6`) reports, Part 2 (`4.7–4.15`) reports, and Part 2 handoff contract |
| `Brain/05_ML_TRAINING_AND_EVALUATION/` | Phase 5 pre-execution audit, master plan, assumptions/blocker registers, Part 1–3 (`5.1–5.10`) reports, testing/reproducibility reports & handoff contract |
| `Brain/06_RUNTIME_RELIABILITY_ENGINE/` | Phase 6 pre-execution audit, master plan, registers, Part 1–3 (`6.1–6.12`) reports, safety/regression/security/reproducibility reports & handoff contract |
| `Brain/07_API_AND_SERVING/` | Phase 7 pre-execution audit, Phase 6 remediation register, Part 1–3 (`7.1–7.12`) reports, frontend API handoff, PO presentation & handoff contract |
| `Brain/08_VALIDATION_AND_HANDOFF/` | Phase 8 execution plan, subphase status (`8.1–8.15`), test evidence, security audit, data/provenance audit, operational runbook, frontend handoff & PO presentation |
| `Brain/05_CROSS_PHASE_DOCUMENTATION/` | Cross-phase comprehensive verification audit reports, bug register, governance audit & completion matrix (`9` files) |
| `Brain/06_ARCHIVE/historical_reports/` | Original Phase 0 independent audit baseline (`6` files preserved verbatim, incl. historical `TEST_AND_REPRODUCIBILITY_REPORT.md`) |

---

## 2. Authoritative Documents vs Historical Archives vs External Assets

- **Authoritative Current Master Knowledge:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md), Phase 2 Scientific Contract, `C1–C3` Decision Records, Phase 3 Stage Contracts, Phase 4 Part 1 & Part 2 Final Reports, and [PHASE_5_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/PHASE_5_FINAL_REPORT.md), and [PHASE_6_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PHASE_6_FINAL_REPORT.md), and [PHASE_7_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/07_API_AND_SERVING/PHASE_7_FINAL_REPORT.md), and [PHASE_8_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_FINAL_REPORT.md).
- **Machine-Readable JSON Contracts & Manifests (Kept in Technical Locations Outside `Brain/`):** Root `PHASE_*_FINAL_SUMMARY.json`, `PHASE_4_PART_1_*.json`, [PHASE_4_PART_2_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_2_HANDOFF_MANIFEST.json), [PHASE_5_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/Brain/05_ML_TRAINING_AND_EVALUATION/handoff/PHASE_5_HANDOFF_MANIFEST.json), [PHASE_6_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/handoff/PHASE_6_HANDOFF_MANIFEST.json), [PHASE_7_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/Brain/07_API_AND_SERVING/handoff/PHASE_7_HANDOFF_MANIFEST.json), [feature_schema.json](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.json), and `audit/**/*.json`.
- **Reorganization Audit Traceability:** [BRAIN_REORGANIZATION_PRE_EXECUTION_AUDIT.md](file:///D:/Jalpaiguri%20Hackathon/BRAIN_REORGANIZATION_PRE_EXECUTION_AUDIT.md) (workspace root) and [BRAIN_REORGANIZATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/BRAIN_REORGANIZATION_REPORT.md).
- **Adding Future Phases:** Place Markdown deliverables for Phase $N$ under a dedicated numbered Phase folder inside `Brain/`, place any JSON schemas/artifacts beside `backend/` or workspace manifests, and update [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) in the same change.
