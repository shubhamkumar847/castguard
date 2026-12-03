# CASTGUARD `.brain`

This directory is the project governance and evidence system for **CASTGUARD — Forecast Reliability Intelligence** by Team HexArk.

## Current state

- Lifecycle: `RESEARCH / FOUNDATION NOT STARTED`
- Overall status: `TODO`
- Scientific gate: `PENDING`
- Model training: `NOT_AUTHORIZED`
- Live ingestion: `NOT_AUTHORIZED`
- Integration branch: `main`
- Team execution: parallel member branches with reviewed merges into `main`

These statuses are conservative. The supplied materials define the intended system and roadmap, but they do not prove that implementation, data feasibility, model performance, or production readiness has been completed.

## Product boundary

CASTGUARD estimates when an existing forecast may exceed an approved verification-error threshold. It does not issue an independent weather forecast, official warning, flood probability, production certification, or measured performance claim.

## Read order

1. [`PROJECT.brain.json`](PROJECT.brain.json)
2. [`OPERATING_SYSTEM.md`](OPERATING_SYSTEM.md)
3. [`.research/research_synthesis.md`](.research/research_synthesis.md)
4. [`.work/00_master_plan.md`](.work/00_master_plan.md)
5. [`.work/members/`](.work/members/)
6. [`.work/shared/`](.work/shared/)
7. [`.ORG_research/`](.ORG_research/) for untouched supplied material
8. [`.report/`](.report/) and [`.demo/`](.demo/)

## Source-of-truth rules

- Supplied originals remain in `.ORG_research/attachments/` and are never edited.
- Research synthesis and external evidence live in `.research/`.
- Contracts, decisions, claims, capabilities, ownership, and traceability live in `.work/`.
- Detailed implementation evidence belongs in the owning member workstream or the linked repository task file.
- Integrated readiness is evaluated on the merged `main` branch.

## Team branches

- Priyanshu — `feature/priyanshu-security-testing`
- Rupanjan — `feature/rupanjan-backend`
- Parinidhi — `feature/parinidhi-data-ml`
- Aditya — `feature/aditya-frontend-ui`
- Shubham — `feature/shubham-ppt`

There is no generic worker phase and no shared `finalization` phase. A member finalizes only the artifacts owned by that member, in that member's workstream and branch.
