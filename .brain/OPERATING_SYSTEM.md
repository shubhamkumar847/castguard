# CASTGUARD Brain Operating System

## Core principles

1. Evidence before claims.
2. Historical replay before live ingestion.
3. Issue-time causality: future verification data cannot enter the decision at `t0`.
4. `P(BUST)` is forecast-error probability, not flood probability.
5. Unsupported or insufficient evidence produces `ABSTAIN`.
6. A file existing is not proof that work is implemented, tested, or done.
7. Every member works in a separate branch; `main` is the integration branch.

## Evidence labels

Use `CONFIRMED_BY_REPOSITORY`, `CONFIRMED_BY_TEST`, `VERIFIED_EXTERNAL`, `PROPOSED`, `ASSUMED`, `OPEN`, `BLOCKED`, or `UNKNOWN`.

## Status transitions

`TODO → IN_PROGRESS → IMPLEMENTED → TESTING → VERIFIED → DONE` is the normal path. A task may become `BLOCKED`, `DEFERRED`, or `NOT_AUTHORIZED`. Regress a status when evidence is lost.

## Ownership and branches

- Priyanshu owns security and testing work.
- Rupanjan owns backend work.
- Parinidhi owns data and ML work.
- Aditya owns frontend and UI work.
- Shubham owns presentation and PPT work.

Shared contracts must be versioned before dependent branches rely on them. A member must not silently edit another member's owned files. Each branch records its own commands, tests, limitations, and handoffs. Before merging, update from `main`, resolve conflicts on the member branch, run relevant checks, and identify the PR or merge commit.

## Finalization policy

There is no general finalization phase. Finalization means the last verified step for an artifact owned by a specific member. Record it in that member's workstream with evidence, reviewer, branch, commit/PR, limitations, and handoff to `main`.
