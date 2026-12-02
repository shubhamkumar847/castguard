"""CASTGUARD Phase 6.10 — Provenance-Grounded Runtime Evidence Builder."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import APPROVED_C1_MEMBERS
from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest
from backend.runtime.decision.decision_engine import DecisionOutcome
from backend.runtime.safeguards.artifact_integrity import VerifiedRuntimeBundle

EVIDENCE_BUILDER_VERSION = "6.10_evidence_builder_v1"

EvidenceCategory = Literal[
    "direct_input_fact",
    "derived_feature",
    "model_calibrator_output",
    "policy_interpretation",
    "limitation",
]


class EvidenceItem(BaseModel):
    """Single provenance-anchored evidence entry bound strictly to validated runtime facts."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_id: str
    category: EvidenceCategory
    source_field: str
    observed_value: Any
    unit: str
    timestamp_utc: str
    validation_status: Literal["VALIDATED", "COMPUTED", "NOT_APPLICABLE", "REJECTED"]
    interpretation: str
    provenance_ref: str


def build_runtime_evidence(
    *,
    request: RuntimeEvaluationRequest | None,
    features_ordered: dict[str, Any],
    bundle: VerifiedRuntimeBundle | None,
    raw_prob: float | None,
    decision: DecisionOutcome,
    is_synthetic: bool,
) -> tuple[list[EvidenceItem], list[str]]:
    """Construct verifiable evidence items strictly from actual runtime inputs, features & metadata."""
    items: list[EvidenceItem] = []
    missing_errors: list[str] = []
    ts_str = (
        request.issue_time_utc.astimezone(dt.timezone.utc).isoformat()
        if request is not None
        else dt.datetime.now(dt.timezone.utc).isoformat()
    )

    if request is not None:
        ens_vals = {m: request.member_precip_mm[m] for m in APPROVED_C1_MEMBERS if m in request.member_precip_mm}
        items.append(
            EvidenceItem(
                evidence_id="EV-INP-001",
                category="direct_input_fact",
                source_field="member_precip_mm",
                observed_value=ens_vals,
                unit=request.precip_unit,
                timestamp_utc=ts_str,
                validation_status="VALIDATED",
                interpretation="Issue-time 5-member GEFSv12 reforecast precipitation inputs validated at t0.",
                provenance_ref=f"request:{request.product}:cell={request.cell_index}:lead={request.lead_day}",
            )
        )
    elif decision.state != "ABSTAIN":
        missing_errors.append("EVIDENCE_MISSING_REQUIRED")

    # Derived features strictly from computed Phase 4 features_ordered (never fabricated)
    if features_ordered:
        derived_keys = (
            ("EV-FEA-001", "fcst_ens_mean_mm", "mm/day", "Ensemble mean forecast precipitation."),
            ("EV-FEA-002", "fcst_ens_std_mm", "mm/day", "Ensemble spread (sample std across 5 members)."),
            ("EV-FEA-003", "fcst_ens_iqr_mm", "mm/day", "Ensemble interquartile spread (Q75 - Q25)."),
            ("EV-FEA-004", "fcst_ens_range_mm", "mm/day", "Ensemble spread range (max - min)."),
            ("EV-FEA-005", "fcst_pairwise_mad_mm", "mm/day", "Pairwise mean absolute difference among ensemble members."),
        )
        for ev_id, fname, unit, interp in derived_keys:
            if fname in features_ordered and features_ordered[fname] is not None:
                items.append(
                    EvidenceItem(
                        evidence_id=ev_id,
                        category="derived_feature",
                        source_field=fname,
                        observed_value=round(float(features_ordered[fname]), 6),
                        unit=unit,
                        timestamp_utc=ts_str,
                        validation_status="COMPUTED",
                        interpretation=interp,
                        provenance_ref=f"schema:4.7_feature_schema_v1:{fname}",
                    )
                )
    elif decision.state != "ABSTAIN":
        missing_errors.append("EVIDENCE_MISSING_REQUIRED")

    if decision.state != "ABSTAIN":
        if bundle is None or decision.p_bust is None:
            missing_errors.append("EVIDENCE_MISSING_REQUIRED")
        else:
            items.append(
                EvidenceItem(
                    evidence_id="EV-MOD-001",
                    category="model_calibrator_output",
                    source_field="calibrated_p_bust",
                    observed_value={
                        "raw_score": None if raw_prob is None else round(float(raw_prob), 6),
                        "calibrated_p_bust": round(float(decision.p_bust), 6),
                        "calibrator_method": bundle.calibrator_artifact.method,
                    },
                    unit="probability",
                    timestamp_utc=ts_str,
                    validation_status="COMPUTED",
                    interpretation=(
                        "Model and validation-fitted calibrator output estimating P(forecast error > BUST threshold); "
                        "model estimate, NOT a physical observation or flood risk metric."
                    ),
                    provenance_ref=(
                        f"model:{bundle.model_artifact.artifact_sha256[:12]}|"
                        f"calibrator:{bundle.calibrator_artifact.artifact_sha256[:12]}"
                    ),
                )
            )
            items.append(
                EvidenceItem(
                    evidence_id="EV-POL-001",
                    category="policy_interpretation",
                    source_field="threshold_policy",
                    observed_value={"state": decision.state, "policy_id": decision.policy_id},
                    unit="dimensionless",
                    timestamp_utc=ts_str,
                    validation_status="VALIDATED",
                    interpretation=decision.summary_explanation,
                    provenance_ref=f"policy:{decision.policy_id}:{decision.policy_version}",
                )
            )

    items.append(
        EvidenceItem(
            evidence_id="EV-LIM-001",
            category="limitation",
            source_field="operational_boundaries",
            observed_value={
                "is_synthetic_non_production": is_synthetic,
                "ood_range_only_disclaimer": "Basic finite/range/schema checks only; full meteorological regime OOD detection DEFERRED.",
            },
            unit="dimensionless",
            timestamp_utc=ts_str,
            validation_status="VALIDATED",
            interpretation=(
                "P(BUST) applies only to forecast error reliability; NEVER implies flood safety or replaces official warnings."
            ),
            provenance_ref="contract:2.6_probability_semantics",
        )
    )
    return items, missing_errors
