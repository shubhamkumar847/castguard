# CASTGUARD — System Architecture Blueprint
## Architecture Baseline for the HexArk Team

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Problem statement:** Real-Time Multi-Source Flood Early Warning for River Basins  
**Architecture version:** 1.0  
**Status:** Proposed architecture for team review  
**Reference baseline:** CASTGUARD Revised Master Plan v2.0

> **Core principle:** CASTGUARD evaluates the reliability of an existing weather forecast. It does not generate a new weather forecast, calculate flood probability, or issue official warnings.

---

# 1. Architecture Goals

This architecture defines how the team will build, connect, test, and demonstrate CASTGUARD. It is intentionally narrower than a production meteorological platform.

The MVP must prove one complete and reproducible path:

1. Retrieve one selected historical NWP forecast product.
2. Retrieve its corresponding rainfall verification dataset.
3. validate and align forecast and observation data in time and space.
4. Build issue-time-safe forecast features.
5. Generate historical forecast-bust labels using an approved target definition.
6. Train and compare two baselines and one LightGBM model.
7. Calibrate probabilities and apply input-quality/OOD/abstention controls.
8. Expose the result through FastAPI.
9. Display the reliability state, evidence, and provenance in one React dashboard view.

**MVP operating mode:** historical replay. Automated live ingestion is a stretch goal, not a dependency.

# 2. System Context

CASTGUARD sits between existing NWP forecast products and a human forecaster's review workflow.

```mermaid
flowchart LR
    NWP[Existing NWP product<br/>GEFSv12 candidate]
    OBS[Verification dataset<br/>IMD rainfall candidate]
    CAST[CASTGUARD<br/>Forecast reliability layer]
    HUMAN[Forecaster / reviewer]
    GAUGE[River gauges]
    HYDRO[Hydrological model]
    OFFICIAL[Official forecasts and warnings]

    NWP -->|Forecast fields and ensemble members| CAST
    OBS -->|Historical verification only| CAST
    CAST -->|P(BUST), state, evidence, provenance| HUMAN
    GAUGE --> HUMAN
    HYDRO --> HUMAN
    OFFICIAL --> HUMAN
```

The diagram shows the advisory relationship. CASTGUARD's output is one input to human review alongside gauges, hydrological analysis, and official information.

## 2.1 Explicit non-goals

The MVP will not:
- predict river water level or discharge;
- estimate flood probability;
- generate rainfall forecasts;
- automatically issue public alerts or evacuation instructions;
- replace official meteorological or disaster-management agencies;
- claim operational readiness or independent certification.

# 3. Logical Architecture — Five Layers

```mermaid
flowchart TB
  subgraph L1["Layer 1 — Data Sources"]
    A["GEFSv12 reforecast candidate"]
    B["IMD daily gridded rainfall candidate"]
  end

  subgraph L2["Layer 2 — Data Engineering"]
    C["Retrieval and file parser"]
    D["Metadata and schema validation"]
    E["Time / space alignment"]
    F["Matched historical cases"]
    G["Bust-label generation"]
  end

  subgraph L3["Layer 3 — Feature and Model"]
    H["Issue-time-safe feature builder"]
    I["Historical-rate baseline"]
    J["Spread-only baseline"]
    K["LightGBM reliability model"]
    M["Probability calibration"]
  end

  subgraph L4["Layer 4 — Reliability Safety"]
    N["Input-quality checks"]
    O["Validated-scope / OOD gate"]
    P["Abstention and state logic"]
    Q["Evidence and provenance builder"]
  end

  subgraph L5["Layer 5 — Application"]
    R["FastAPI"]
    S["React + TypeScript dashboard"]
    T["Human review"]
  end

  A --> C
  B --> C
  C --> D --> E --> F --> G
  F --> H
  H --> I
  H --> J
  H --> K --> M
  I --> P
  J --> P
  M --> P
  D --> N
  N --> O --> P
  P --> Q --> R --> S --> T
```

## 3.1 Layer responsibilities

| Layer | Responsibility | Primary owner(s) | Output |
|---|---|---|---|
| Data sources | Obtain the selected forecast and verification files | Parinidhi | Source files and source notes |
| Data engineering | Parse, validate, align, match, and label historical cases | Parinidhi + Project Owner | Reproducible matched dataset |
| Feature and model | Build features, train baselines/model, calibrate | Project Owner | Versioned model artefacts and evaluation report |
| Reliability safety | Reject invalid/out-of-scope inputs, abstain where necessary, record reasons | Project Owner; Priyanshu reviews | Safe score/abstention decision |
| Application | Serve the contract and present results | Project Owner + Aditya | API and dashboard |

# 4. End-to-End Data Flow

There are two separate flows. They must not be mixed.

## 4.1 Offline historical training and evaluation flow

```mermaid
flowchart TD
    A["Download / obtain historical NWP files"]
    B["Obtain corresponding rainfall verification"]
    C["Parse metadata, units, issue time, valid time, lead"]
    D["Validate coverage and missingness"]
    E["Align forecast and verification in time and space"]
    F["Create matched forecast cases"]
    G["Apply approved bust target definition"]
    H["Chronological train / validation / test split"]
    I["Build issue-time-safe features"]
    J["Train historical-rate baseline"]
    K["Train spread-only baseline"]
    L["Train LightGBM"]
    M["Fit calibrator on validation data"]
    N["Evaluate once on untouched test period"]
    O["Package model, calibrator, schema and metadata"]

    A --> C
    B --> C
    C --> D --> E --> F --> G --> H
    H --> I
    I --> J
    I --> K
    I --> L
    J --> N
    K --> N
    L --> M --> N --> O
```

**Important:** verification observations are used to construct labels and evaluate historical forecasts. They must not leak into the live feature vector for the forecast being assessed.

## 4.2 Online-style scoring / historical replay flow

```mermaid
sequenceDiagram
    participant UI as React Dashboard
    participant API as FastAPI
    participant VAL as Request Validator
    participant FE as Feature / Quality Service
    participant GATE as Scope and OOD Gate
    participant ML as Model + Calibrator
    participant STATE as State / Abstention Logic
    participant LOG as Provenance Logger

    UI->>API: POST /api/v1/reliability/score
    API->>VAL: Validate request schema and metadata
    VAL-->>API: Validated case
    API->>FE: Build / validate issue-time-safe features
    FE-->>API: Feature vector + quality flags
    API->>GATE: Check supported product, version and scope
    GATE-->>API: Pass / fail + reason codes
    alt Invalid or out-of-scope input
        API->>STATE: Abstain
        STATE-->>API: p_bust = null, status = ABSTAIN
    else Eligible input
        API->>ML: Predict probability
        ML-->>API: Raw probability
        API->>ML: Apply fitted calibration
        ML-->>API: Calibrated P(BUST)
        API->>STATE: Apply approved state thresholds
        STATE-->>API: TRUST / CAUTION / ABSTAIN decision
    end
    API->>LOG: Record versions, evidence and decision
    LOG-->>API: Assessment record
    API-->>UI: Structured response
    UI->>UI: Render state, probability, evidence and provenance
```

The scoring service must never silently convert an invalid request into a plausible probability.

# 5. Data Architecture and Storage Zones

Use a simple file-based data layout for the MVP. A database is not required to prove the first end-to-end workflow.

| Zone | Purpose | Example contents | Rule |
|---|---|---|---|
| `data/raw/` | Original downloaded files | NWP GRIB/NetCDF, verification files | Preserve source files; do not edit in place |
| `data/interim/` | Parsed and normalized intermediate data | Extracted fields, normalized timestamps | Re-creatable from raw |
| `data/processed/` | Matched cases and features | Matched case tables, feature tables, labels | Version and document transformations |
| `data/sample/` | Small fixtures for UI/API tests | Clearly labelled sample cases | Never present as real performance evidence |
| `model_training/reports/` | Evaluation outputs | Metrics, calibration plots, sample counts | Include split dates and target definition |
| `backend/app/artifacts/` | Runtime model artefacts | Model, calibrator, feature schema, metadata | Pin versions and verify compatibility |

**Database decision:** defer a database until the team has a concrete need for queryable multi-case history or concurrent users. For the MVP, a reproducible processed dataset plus model artefacts is sufficient. If a database is added later, it should store assessment metadata/results, not become a substitute for raw scientific data provenance.

# 6. ML and Reliability Decision Architecture

## 6.1 Model pipeline

```mermaid
flowchart TD
    X["Issue-time feature vector"]
    Q["Input schema / quality validation"]
    S["Supported product and model scope check"]
    O["OOD / unfamiliar-regime check"]
    B["Baseline predictions"]
    L["LightGBM raw P(BUST)"]
    C["Probability calibrator"]
    R["State and abstention policy"]
    Y["Reliability response"]

    X --> Q --> S --> O
    O -->|Eligible| B
    O -->|Ineligible| R
    B --> L
    L --> C --> R --> Y
```

The historical-rate and spread-only baselines are used for comparative evaluation. The runtime may expose the selected model's result; baseline outputs need not be shown to end users in the first UI.

## 6.2 Required feature groups

Only features available at forecast issue time `t0` may be used:

- ensemble centre: mean and median;
- ensemble spread: standard deviation and interquartile range;
- ensemble quantiles: Q10, Q25, Q50, Q75, Q90 where supported;
- tail behaviour;
- member agreement across predefined rainfall categories;
- run-to-run stability, only when the previous cycle was already available at `t0`;
- lead time;
- permitted regime/context features;
- missing member/field and data-quality flags.

The feature schema must be versioned. Feature names, units, ordering, and missing-value handling must match the trained model.

## 6.3 Target definition is a gate, not an implementation detail

Before model training, the team must approve and version:
- forecast product/version;
- forecast statistic (proposed: ensemble-mean accumulated precipitation);
- variable and units;
- valid-time/accumulation window;
- spatial support (grid cell, basin mean, or sub-basin);
- verification source;
- error metric or event-category rule;
- bust threshold;
- lead-time buckets.

No threshold should be selected by inspecting final test performance. Keep the target definition fixed for the final evaluation.

## 6.4 State semantics

| State | Meaning | UI wording |
|---|---|---|
| `TRUST` | No elevated bust signal detected within validated scope; not a guarantee | **No elevated bust signal** |
| `CAUTION` | Elevated/conditional forecast-bust risk; additional review is appropriate | **Caution — review forecast** |
| `ABSTAIN` | Insufficient, invalid, unfamiliar, or out-of-scope evidence; no probability issued | **Assessment unavailable — insufficient evidence** |

The numeric probability and state are separate fields. The state thresholds must be set only after calibration and validation. Until approved, do not hard-code arbitrary thresholds.

# 7. Backend Architecture

Recommended implementation: Python + FastAPI + Pydantic.

```text
backend/
└── app/
    ├── main.py
    ├── api/
    │   ├── routes/
    │   │   ├── health.py
    │   │   └── reliability.py
    │   └── schemas/
    │       ├── request.py
    │       └── response.py
    ├── core/
    │   ├── config.py
    │   └── logging.py
    ├── services/
    │   ├── ingestion.py
    │   ├── alignment.py
    │   ├── features.py
    │   └── reliability.py
    ├── ml/
    │   ├── model_loader.py
    │   ├── predict.py
    │   ├── calibrate.py
    │   ├── baselines.py
    │   └── quality_checks.py
    └── tests/
```

## 7.1 Backend module contracts

| Module | Single responsibility | Must not do |
|---|---|---|
| `ingestion.py` | Read selected source files and metadata | Train model or decide status |
| `alignment.py` | Match forecast and verification by time/space | Use future observations as live features |
| `features.py` | Build deterministic, issue-time-safe feature vectors | Read verification labels during inference |
| `quality_checks.py` | Validate schema, missingness and supported scope | Invent substitute values silently |
| `model_loader.py` | Load compatible model/calibrator artefacts | Train at API startup |
| `predict.py` | Return model probability | Decide UI wording or hide errors |
| `calibrate.py` | Apply the fitted calibrator | Fit calibrator on test data |
| `baselines.py` | Implement reference baselines for evaluation | Claim superiority without test evidence |
| `reliability.py` | Orchestrate quality gate, prediction, state and provenance | Issue flood warnings |
| `routes/reliability.py` | Expose the versioned HTTP contract | Contain model-training code |

## 7.2 Required API endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Backend and model readiness |
| `POST` | `/api/v1/reliability/score` | Score one defined forecast case or abstain |

Stretch endpoints only after the MVP is stable:
- `GET /api/v1/reliability/history`
- `GET /api/v1/products`
- `GET /api/v1/metadata`

## 7.3 API request contract (conceptual)

The request must identify the forecast being assessed and provide its feature values or a resolvable case reference.

Required concepts:
- provider and product;
- product/model version;
- issue time in UTC;
- location/grid identifier;
- variable;
- lead time;
- valid-time start and end;
- forecast statistic;
- forecast value and feature values;
- feature schema version.

All numeric values must use declared units. The final Pydantic schema is owned by the Project Owner and shared with Aditya before UI integration.

## 7.4 API response contract (conceptual)

Every response should include:
- `case_id`;
- `status`: `TRUST`, `CAUTION`, or `ABSTAIN`;
- `p_bust`: calibrated probability, or `null` when abstaining;
- `abstained`: boolean;
- `target_definition_id`;
- `evidence`: structured reason/evidence items;
- `reason_codes`;
- `provenance`: source product/version, issue time, model artifact version, feature-pipeline version, calibrator version.

**Invariant:** `abstained=true` implies `p_bust=null`. Never return an uncalibrated raw model score as if it were calibrated `P(BUST)`.

# 8. Frontend Architecture

Recommended implementation: React + TypeScript. Keep the first dashboard to one primary workflow.

```mermaid
flowchart TB
    A["Dashboard page"]
    B["Basin / case selector"]
    C["Reliability summary"]
    D["Probability and state panel"]
    E["Evidence and reason codes"]
    F["Forecast metadata and provenance"]
    G["Historical trajectory / replay context"]
    H["API client"]
    API["FastAPI"]

    A --> B
    A --> C
    A --> D
    A --> E
    A --> F
    A --> G
    B --> H
    H --> API
    API --> H
    H --> C
    H --> D
    H --> E
    H --> F
```

## 8.1 Required dashboard components

1. **Case selector:** choose a supported historical case.
2. **Reliability state:** show `No elevated bust signal`, `Caution`, or `Assessment unavailable`.
3. **P(BUST):** show calibrated probability only when not abstained.
4. **Evidence panel:** show ensemble disagreement, lead time, data-quality flags, and reason codes where available.
5. **Provenance panel:** provider, product version, issue time, lead time, valid window, model and feature versions.
6. **Replay context:** show the selected historical case and its timeline; do not imply live monitoring if it is replay data.

## 8.2 Mandatory UI safety language

- Label replay data clearly as **Historical replay**.
- Label fixtures as **Sample / synthetic — not real forecast performance**.
- Explain that `P(BUST)` is forecast-error probability, not flood probability.
- Explain that `ABSTAIN` means no probability is issued.
- Do not use red/green colours alone to imply emergency severity.
- Do not display a flood alert, evacuation message, or “safe from flood” statement.

# 9. Cross-Cutting Controls

| Concern | Required control | Verification |
|---|---|---|
| Issue-time leakage | Strict feature cutoff at `t0` | Automated test that later observations are excluded |
| Data integrity | Preserve source metadata and checksums where practical | Re-download/replay comparison |
| Time alignment | UTC internally; document source accumulation windows | Alignment unit tests |
| Spatial alignment | Document grid/basin aggregation and coordinate reference | Known-cell and boundary tests |
| Model compatibility | Pin feature schema and artefact versions | Startup compatibility test |
| Calibration | Fit on validation data; evaluate on untouched test data | Calibration metrics/plots |
| OOD / unfamiliar input | Supported-scope checks and explicit abstention | Out-of-scope test cases |
| Missing inputs | Missingness thresholds and reason codes | Missing-member/field tests |
| Security | Validate inputs, restrict file paths, keep secrets out of Git | Security checklist |
| Observability | Structured logs with request/case and version identifiers | Inspect sample logs |
| Claims governance | No performance claims without held-out test evidence | Shubham checks presentation against report |

# 10. Repository and Ownership Map

```text
CASTGUARD/
├── backend/                 # Project Owner
├── frontend/                # Aditya
├── data/
│   ├── raw/                 # Parinidhi-managed source data
│   ├── interim/
│   ├── processed/
│   └── sample/
├── model_training/          # Project Owner; Parinidhi supports data preparation
│   ├── scripts/
│   ├── notebooks/
│   └── reports/
├── security/                # Priyanshu
├── docs/                    # Shared; Shubham maintains narrative/presentation docs
└── README.md
```

| Member | Architecture responsibility | Handoff |
|---|---|---|
| Project Owner | Backend, schemas, data/model integration, scoring orchestration, tests, deployment readiness | OpenAPI schema, model artefacts, end-to-end run |
| Aditya | UI/UX and frontend implementation | Dashboard connected to the agreed API contract |
| Shubham | Documentation, PPT, presentation and claims consistency | Demo narrative, screenshots, limitations, source notes |
| Priyanshu | Security architecture and feature planning | Security checklist, input-validation review, risk review |
| Parinidhi | Historical source discovery, rainfall data, cleaning, validation, matching support | Source inventory, sample files, data dictionary, matched-data report |

No member should independently change shared field names, units, status labels, or target-definition semantics.

# 11. Build Sequence and Integration Gates

```mermaid
flowchart TD
    A["Gate 0: agree basin, product, variable and target"]
    B["Gate 1: data-access spike"]
    C{"Can a defensible matched sample be built?"}
    D["Revise basin / product / verification pairing"]
    E["Gate 2: reproducible historical replay"]
    F["Gate 3: baselines + LightGBM + calibration + evaluation"]
    G["Gate 4: FastAPI contract and dashboard integration"]
    H["Gate 5: end-to-end demo freeze"]

    A --> B --> C
    C -->|No| D --> B
    C -->|Yes| E --> F --> G --> H
```

| Gate | Exit condition | Required evidence |
|---|---|---|
| 0 — Scope | Team approves MVP contract | Completed `MVP_CONTRACT.md` |
| 1 — Data | Matched sample is defensible | Sample files, coverage/missingness report, alignment script |
| 2 — Replay | Same inputs reproduce same cases and labels | Replay report and target-definition version |
| 3 — Model | Baselines and LightGBM are evaluated fairly | Chronological split, sample counts, metrics, calibration report |
| 4 — Integration | UI can request and render a score or abstention | OpenAPI, sample request/response, integration test |
| 5 — Demo | Clean-start demo works and claims are supported | Runbook, screenshots, test results, limitations |

**Stop rule:** do not move to model training if Gate 1 or the target-definition gate has failed. Do not move to UI polish while the API contract is changing.

# 12. Deployment Shape for the MVP

```mermaid
flowchart LR
    USER["Reviewer / judge browser"]
    FRONT["React frontend<br/>static hosting"]
    BACK["FastAPI backend<br/>Python hosting"]
    ART["Versioned model artefacts"]
    DATA["Small processed replay dataset"]
    LOG["Application logs"]

    USER --> FRONT
    FRONT -->|HTTPS API request| BACK
    BACK --> ART
    BACK --> DATA
    BACK --> LOG
```

Deployment is optional until the local end-to-end demo is reliable. The frontend may be hosted separately from the backend. Configure the backend base URL through environment variables, enable CORS only for the required frontend origin, and never put secrets in frontend code.

For a hackathon demonstration, local execution is an acceptable fallback if hosting or data transfer is unreliable. A hosted dashboard must not be described as a live operational warning service.

# 13. Testing Architecture

Minimum test layers:

1. **Data tests:** file readability, units, timestamps, coordinates, member counts, missingness.
2. **Alignment tests:** correct valid-window matching and spatial aggregation.
3. **Leakage tests:** no post-issue observations or later forecast cycles in features.
4. **Label tests:** target-definition version, threshold/category rule, positive/negative counts.
5. **ML tests:** chronological split integrity, baseline reproducibility, calibration separation.
6. **API tests:** valid request, malformed request, unsupported product, missing features, abstention response.
7. **Frontend tests:** loading, score, caution, abstention, API error, historical/sample labels.
8. **End-to-end test:** select a historical case → request score → display state/evidence/provenance.

# 14. Decisions Still Open

This architecture deliberately does not invent unresolved scientific or product decisions. The team must close these before implementation depends on them.

| Decision | Status | Decision owner(s) |
|---|---|---|
| Selected river basin/sub-region | OPEN | Project Owner + Parinidhi |
| Exact GEFSv12 files, fields and lead-time coverage | OPEN / data spike | Parinidhi + Project Owner |
| IMD access route and usage terms | OPEN / data spike | Parinidhi |
| Forecast accumulation window | OPEN | Project Owner + Parinidhi |
| Spatial support: grid, basin mean, or sub-basin | OPEN | Project Owner + Parinidhi |
| Bust metric and threshold/category rule | OPEN | Project Owner + Parinidhi |
| Lead-time buckets | OPEN | Project Owner |
| Minimum matched sample requirement | OPEN | Project Owner |
| Calibration method and minimum evidence | OPEN | Project Owner |
| OOD method and state thresholds | OPEN | Project Owner + Priyanshu |
| Final deployment provider | DEFERRED | Project Owner + Aditya |

# 15. Definition of Architecture Complete

The architecture is ready to guide task assignment when:
- all five layers and their responsibilities are understood;
- the offline data/training flow is separate from the scoring flow;
- issue-time causality is explicit;
- API request/response concepts are agreed;
- team handoffs and ownership are accepted;
- MVP gates and stop rules are understood;
- unresolved decisions are recorded rather than silently assumed.

**This document is an architecture baseline, not an instruction to start every task immediately.** The Project Owner should approve the open decisions and then issue work packages checkpoint by checkpoint.

---

**Final system definition:** CASTGUARD is a provenance-aware, calibrated forecast-reliability layer that assesses a defined existing rainfall forecast, applies quality and abstention controls, and presents an advisory reliability state to support human review in river-basin workflows.
