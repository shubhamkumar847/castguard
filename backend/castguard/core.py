"""CASTGUARD synthetic replay core facade. No training and no live ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .cases import load_case, load_cases, validate_case
from .responses import build_reliability_response
from .scoring import ALLOWED_STATES, evaluate_reliability

__all__ = [
    "ALLOWED_STATES",
    "load_case",
    "load_cases",
    "score_case",
    "validate_case",
]


def score_case(case: dict[str, Any]) -> dict[str, Any]:
    """Score a single validated replay case using t0 features only.

    Verification data is never read or used during scoring.
    """
    scoring = evaluate_reliability(case["features"])
    return build_reliability_response(case, scoring)
