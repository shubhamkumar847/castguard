# CASTGUARD Brain Package

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Team:** HexArk  
**Event:** Paradigm Shift Hackathon 2026  
**Package status:** Submission-ready concept and implementation context; not a production certification.

## What this package contains

This package is a structured project brain for human reviewers and coding agents. It captures the problem, product boundary, scientific meaning, architecture, safety controls, implementation plan, API contracts, testing approach, references, and final presentation assets.

The central product idea is a reliability layer over existing numerical weather prediction (NWP). CASTGUARD does not issue another forecast and does not replace official forecasts or warnings. It estimates the probability that a forecast exceeds a predefined, variable-specific verification-error threshold, then exposes a reliability state: TRUST, CAUTION, or ABSTAIN.

## Evidence discipline

No measured CASTGUARD performance, certification, production deployment, partnership, adoption, or lives-saved claim is made here. Ensemble spread is supporting evidence only; it is not P(BUST). Verification arriving after issue time t₀ cannot enter the t₀ decision.

## Recommended reading order

1. `CASTGUARD.brain` — machine-readable project manifest and invariant list.
2. `docs/1_PRD.md` — problem, users, scope, and acceptance criteria.
3. `docs/2_DESIGN.md` and `docs/3_ARCHITECTURE.md` — product and technical design.
4. `docs/6_AGENTS.md`, `docs/10_FEATURE_DEVELOPMENT.md`, `docs/14_TESTING_QA.md` — implementation context.
5. `docs/16_EVIDENCE_AND_LIMITATIONS.md` — what is and is not verified.
6. `deliverables/` — final editable PPTX and PDF.
