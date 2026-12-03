"""Deterministic synthetic replay scoring logic for CASTGUARD."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .errors import CaseValidationError

ALLOWED_STATES = frozenset({"TRUST", "CAUTION", "ABSTAIN"})


@dataclass(frozen=True)
class ScoringResult:
    """Deterministic reliability decision produced from t0 features only."""

    state: str
    p_bust: float | None
    reason_codes: tuple[str, ...]


def _to_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CaseValidationError(f"features.{field_name} must be a finite number")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise CaseValidationError(f"features.{field_name} must be a finite number")
    return numeric


def evaluate_reliability(features: dict[str, Any]) -> ScoringResult:
    """Compute a deterministic synthetic replay reliability decision from t0 features.

    Verification data is never accepted or consulted by this function.
    """
    if not isinstance(features, dict):
        raise CaseValidationError("features must be an object")

    if not features.get("source_complete", False):
        return ScoringResult(
            state="ABSTAIN",
            p_bust=None,
            reason_codes=("INPUT_INCOMPLETE",),
        )

    ood_score = _to_float(features.get("ood_score", 1.0), "ood_score")
    if ood_score >= 0.8:
        return ScoringResult(
            state="ABSTAIN",
            p_bust=None,
            reason_codes=("OUT_OF_SUPPORTED_SCOPE",),
        )

    ensemble_spread = _to_float(features.get("ensemble_spread", 0.0), "ensemble_spread")
    model_disagreement = _to_float(features.get("model_disagreement", 0.0), "model_disagreement")
    if ensemble_spread >= 1.5 or model_disagreement >= 2.0:
        # Synthetic mode withholds p_bust (null) because no trained model exists.
        return ScoringResult(
            state="CAUTION",
            p_bust=None,
            reason_codes=("ELEVATED_DISAGREEMENT",),
        )

    return ScoringResult(
        state="TRUST",
        p_bust=None,
        reason_codes=("NO_ELEVATED_SIGNAL",),
    )
