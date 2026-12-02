"""Response construction helpers for CASTGUARD synthetic replay."""

from __future__ import annotations

from typing import Any, Mapping

from .scoring import ALLOWED_STATES, ScoringResult


def build_reliability_response(
    case: Mapping[str, Any], scoring: ScoringResult
) -> dict[str, Any]:
    """Build the API reliability response while enforcing safety invariants."""
    abstained = scoring.state == "ABSTAIN"
    p_bust = None if abstained else scoring.p_bust

    if scoring.state not in ALLOWED_STATES:
        raise ValueError(f"Unsupported reliability state: {scoring.state!r}")
    if abstained and p_bust is not None:
        raise ValueError("ABSTAIN state must return p_bust=None")
    if not abstained and (p_bust is None or not (0.0 <= p_bust <= 1.0)):
        raise ValueError("TRUST and CAUTION states must return p_bust in [0, 1]")

    location = case["location"]
    features = dict(case["features"])

    return {
        "prediction_id": f"replay:{case['case_id']}",
        "case_id": case["case_id"],
        "issue_time": case["issue_time"],
        "valid_time": case["valid_time"],
        "variable": case["variable"],
        "location": {
            "lat": location["lat"],
            "lon": location["lon"],
        },
        "state": scoring.state,
        "p_bust": p_bust,
        "abstained": abstained,
        "advisory_only": True,
        "evidence": [
            {
                "type": "synthetic_replay_feature",
                "fixture_type": case["fixture_type"],
                "features": features,
            }
        ],
        "provenance": [
            {
                "source": "synthetic_fixture",
                "case_id": case["case_id"],
                "model": "deterministic_safety_demo",
                "model_status": "NOT_A_TRAINED_MODEL",
                "note": "Deterministic synthetic replay demo values; not trained-model probabilities.",
            }
        ],
        "reason_codes": list(scoring.reason_codes),
    }


def build_health_response() -> dict[str, str]:
    """Build the health endpoint payload."""
    return {
        "status": "ok",
        "mode": "synthetic_replay_only",
        "model_training": "NOT_AUTHORIZED",
        "live_ingestion": "NOT_AUTHORIZED",
    }


def build_cases_response(cases: Mapping[str, Any]) -> dict[str, list[str]]:
    """Build the deterministic sorted case listing payload."""
    return {"cases": sorted(cases)}


def build_error_response(error_code: str, message: str) -> dict[str, str]:
    """Build a consistent machine-readable API error payload."""
    return {
        "error": error_code,
        "message": message,
    }
