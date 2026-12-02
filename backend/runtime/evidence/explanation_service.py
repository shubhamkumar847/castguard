"""CASTGUARD Phase 6.10 — Structured Evidence-Grounded Explanation Generator."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.runtime.decision.decision_engine import DecisionOutcome
from backend.runtime.evidence.evidence_builder import EvidenceItem

EXPLANATION_SERVICE_VERSION = "6.10_explanation_service_v1"

FORBIDDEN_UNSAFE_PHRASES: tuple[str, ...] = (
    "the area is safe",
    "area is safe",
    "there will be no heavy rainfall",
    "flood risk is zero",
    "guaranteed accurate",
    "no possibility of forecast error",
)


class StructuredExplanation(BaseModel):
    """Explicit 5-section explanation separating observed facts, features, model outputs, policy & limits."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    service_version: str = EXPLANATION_SERVICE_VERSION
    direct_input_facts: list[str]
    derived_feature_facts: list[str]
    model_calibrator_outputs: list[str]
    policy_interpretation: str
    limitations: list[str]
    summary_text: str


def build_structured_explanation(
    *,
    decision: DecisionOutcome,
    evidence_items: list[EvidenceItem],
    is_synthetic: bool,
    extra_limitations: list[str] | None = None,
) -> StructuredExplanation:
    """Format grounded explanation distinguishing facts, derived features, model scores & limitations."""
    direct_facts: list[str] = []
    derived_facts: list[str] = []
    model_outputs: list[str] = []
    limitations: list[str] = [
        "P(BUST) estimates probability that forecast error exceeds an approved BUST threshold; it is NOT flood probability or rainfall likelihood.",
        "Basic schema/range/missingness checks do NOT guarantee full out-of-distribution meteorological regime protection.",
    ]
    if is_synthetic:
        limitations.append(
            "SYNTHETIC_NON_PRODUCTION_EXECUTION: Evaluated using synthetic software-test artifact; zero real-world skill implied."
        )
    if decision.state == "TRUST":
        limitations.append(
            "TRUST ('No elevated bust signal') means the policy threshold was not crossed; it does NOT guarantee forecast accuracy or physical safety."
        )
    if decision.state == "CAUTION":
        limitations.append(
            "CAUTION reflects elevated calibrated forecast-error risk only; it is NOT an official weather warning or flood warning."
        )
    if extra_limitations:
        limitations.extend(extra_limitations)

    for item in evidence_items:
        if item.category == "direct_input_fact":
            direct_facts.append(
                f"{item.source_field} ({item.unit}) at {item.timestamp_utc}: {item.observed_value}"
            )
        elif item.category == "derived_feature":
            derived_facts.append(
                f"{item.source_field}={item.observed_value} {item.unit}"
            )
        elif item.category == "model_calibrator_output":
            model_outputs.append(
                f"{item.source_field}: {item.observed_value} [{item.provenance_ref}]"
            )

    if decision.state == "ABSTAIN":
        codes_str = ", ".join(decision.reason_codes) if decision.reason_codes else "UNSPECIFIED"
        summary = (
            f"Decision ABSTAIN (abstained=True, p_bust=None). Reason code(s): {codes_str}. "
            f"{decision.summary_explanation}"
        )
    else:
        summary = decision.summary_explanation

    lower_summary = summary.lower()
    for banned in FORBIDDEN_UNSAFE_PHRASES:
        if banned in lower_summary:
            raise ValueError(f"Unsafe phrase '{banned}' detected in explanation summary.")

    return StructuredExplanation(
        direct_input_facts=direct_facts,
        derived_feature_facts=derived_facts,
        model_calibrator_outputs=model_outputs,
        policy_interpretation=decision.summary_explanation,
        limitations=list(dict.fromkeys(limitations)),
        summary_text=summary,
    )
