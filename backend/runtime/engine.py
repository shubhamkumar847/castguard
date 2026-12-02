"""CASTGUARD Phase 6 — Unified Fail-Closed Runtime Reliability Decision Engine."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections.abc import Mapping
from typing import Any

from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.decision_engine import (
    ABSTAIN_LABEL,
    DecisionOutcome,
    evaluate_reliability_decision,
)
from backend.runtime.decision.threshold_policy import (
    ThresholdPolicyArtifact,
    validate_threshold_policy,
)
from backend.runtime.evidence.evidence_builder import build_runtime_evidence
from backend.runtime.evidence.explanation_service import build_structured_explanation
from backend.runtime.inference.calibration_service import apply_runtime_calibration
from backend.runtime.inference.prediction_service import run_raw_model_prediction
from backend.runtime.safeguards.artifact_integrity import ArtifactIntegrityOutcome, RuntimeMode
from backend.runtime.safeguards.response_invariants import enforce_response_invariants
from backend.runtime.validation.compatibility import check_runtime_compatibility
from backend.runtime.validation.input_quality import InputValidationResult, validate_runtime_input
from backend.runtime.validation.scope_validator import (
    ScopeValidationResult,
    SupportedScopeConfig,
    validate_supported_scope,
)


def _hash_payload(raw_payload: Mapping[str, Any] | RuntimeEvaluationRequest) -> str:
    data = raw_payload.model_dump(mode="json") if isinstance(raw_payload, RuntimeEvaluationRequest) else dict(raw_payload)
    try:
        encoded = json.dumps(data, sort_keys=True, default=str).encode("utf-8")
    except Exception:
        encoded = repr(data).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class RuntimeReliabilityEngine:
    """Orchestrates 6.1 -> 6.2 -> 6.3 -> 6.4 -> 6.5 -> 6.6-6.8 -> 6.9 -> 6.10 -> 6.11 fail-closed."""

    @staticmethod
    def evaluate(
        raw_payload: Mapping[str, Any] | RuntimeEvaluationRequest,
        *,
        integrity_outcome: ArtifactIntegrityOutcome | None,
        policy: ThresholdPolicyArtifact | None = None,
        runtime_mode: RuntimeMode = "production",
        c4_approved_gate: bool = False,
        allow_synthetic_test_policy: bool = False,
        scope_config: SupportedScopeConfig | None = None,
        approved_cell_ids: frozenset[int] | None = None,
        predictor_fn=None,
        calibrator_fn=None,
        correlation_id: str | None = None,
    ) -> RuntimeDecisionResponse:
        now_utc = dt.datetime.now(dt.timezone.utc).isoformat()
        input_sha = _hash_payload(raw_payload)
        is_synth = runtime_mode == "synthetic_test"

        # Top-level safety net converting any unexpected internal failure into safe ABSTAIN
        try:
            # 6.1 Input quality validation
            inp_res: InputValidationResult = validate_runtime_input(raw_payload)
            blocking_codes: list[str] = list(inp_res.reason_codes)

            scope_res: ScopeValidationResult | None = None
            if inp_res.valid and inp_res.normalized_request is not None:
                # 6.2 Operational scientific scope validation
                scope_res = validate_supported_scope(
                    inp_res.normalized_request,
                    config=scope_config,
                    approved_cell_ids=approved_cell_ids,
                )
                blocking_codes.extend(scope_res.reason_codes)

            # 6.3 Compatibility & integrity verification
            bundle = integrity_outcome.bundle if (integrity_outcome and integrity_outcome.valid) else None
            compat_res = check_runtime_compatibility(
                bundle,
                request_feature_schema_version=(
                    inp_res.normalized_request.feature_schema_version
                    if inp_res.normalized_request
                    else "4.7_feature_schema_v1"
                ),
                artifact_integrity_valid=bool(integrity_outcome and integrity_outcome.valid),
                preexisting_reason_codes=integrity_outcome.reason_codes if integrity_outcome else ["ARTIFACT_MISSING"],
                preexisting_details=integrity_outcome.mismatch_details if integrity_outcome else ["No bundle outcome."],
            )
            blocking_codes.extend(compat_res.reason_codes)

            if bundle is not None:
                is_synth = is_synth or bundle.bundle_manifest.is_synthetic_non_production

            # 6.5 Threshold policy validation (never trusts unapproved / C4-open policies in production)
            pol_outcome = validate_threshold_policy(
                policy,
                bundle=bundle,
                runtime_mode=runtime_mode,
                c4_approved_gate=c4_approved_gate,
                allow_synthetic_test_policy=allow_synthetic_test_policy,
            )
            blocking_codes.extend(pol_outcome.reason_codes)

            raw_prob: float | None = None
            features_ordered: dict[str, Any] = {}
            cal_prob: float | None = None
            cal_ok = False

            # 6.4 Execute prediction & calibration ONLY when 6.1, 6.2, 6.3 and 6.5 all pass!
            if (
                inp_res.valid
                and inp_res.normalized_request is not None
                and scope_res is not None
                and scope_res.in_scope
                and compat_res.compatible
                and bundle is not None
                and pol_outcome.valid
            ):
                raw_out = run_raw_model_prediction(
                    inp_res.normalized_request, bundle, predictor_fn=predictor_fn
                )
                features_ordered = raw_out.features_ordered
                raw_prob = raw_out.raw_prob
                blocking_codes.extend(raw_out.reason_codes)

                if raw_out.success and raw_out.raw_prob is not None:
                    cal_out = apply_runtime_calibration(
                        raw_out.raw_prob, bundle, transform_fn=calibrator_fn
                    )
                    blocking_codes.extend(cal_out.reason_codes)
                    if cal_out.success and cal_out.calibrated:
                        cal_prob = cal_out.p_bust
                        cal_ok = True

            dedup_blockers = list(dict.fromkeys(blocking_codes))

            # 6.6 / 6.7 / 6.8 Decision state selection
            decision_out = evaluate_reliability_decision(
                calibrated_prob=cal_prob,
                is_calibrated=cal_ok,
                policy=pol_outcome.policy or policy,
                blocking_reason_codes=dedup_blockers,
            )

            # 6.10 Evidence & grounded explanation
            ev_items, ev_errors = build_runtime_evidence(
                request=inp_res.normalized_request,
                features_ordered=features_ordered,
                bundle=bundle,
                raw_prob=raw_prob,
                decision=decision_out,
                is_synthetic=is_synth,
            )
            if ev_errors and decision_out.state != "ABSTAIN":
                dedup_blockers.extend(ev_errors)
                decision_out = evaluate_reliability_decision(
                    calibrated_prob=None,
                    is_calibrated=False,
                    policy=policy,
                    blocking_reason_codes=list(dict.fromkeys(dedup_blockers)),
                )

            structured_expl = build_structured_explanation(
                decision=decision_out,
                evidence_items=ev_items,
                is_synthetic=is_synth,
            )

            provenance = (
                {
                    "bundle_id": bundle.bundle_manifest.bundle_id,
                    "package_sha256": bundle.bundle_manifest.package_sha256,
                    "split_manifest_sha256": bundle.split_manifest.manifest_sha256,
                    "model_sha256": bundle.model_artifact.artifact_sha256,
                    "calibrator_sha256": bundle.calibrator_artifact.artifact_sha256,
                    "policy_sha256": pol_outcome.policy.policy_sha256 if pol_outcome.policy else None,
                    "is_synthetic_non_production": is_synth,
                }
                if bundle is not None
                else {"bundle_id": None, "is_synthetic_non_production": is_synth}
            )

            resp = RuntimeDecisionResponse(
                state=decision_out.state,
                abstained=decision_out.abstained,
                p_bust=decision_out.p_bust,
                label=decision_out.label,
                reason_codes=decision_out.reason_codes,
                explanation=structured_expl.summary_text,
                structured_explanation=structured_expl,
                evidence=ev_items,
                input_validation=inp_res,
                scope_validation=scope_res,
                compatibility=compat_res,
                model_id=bundle.model_artifact.model_id if bundle else None,
                model_version=bundle.model_artifact.model_version if bundle else None,
                target_id="bust_binary_event" if bundle else None,
                target_version=bundle.model_artifact.target_version if bundle else None,
                calibrator_id=bundle.calibrator_artifact.calibrator_id if bundle else None,
                calibrator_version=bundle.calibrator_artifact.calibration_version if bundle else None,
                policy_id=decision_out.policy_id,
                policy_version=decision_out.policy_version,
                artifact_provenance=provenance,
                input_provenance_sha256=input_sha,
                decision_timestamp_utc=now_utc,
                is_synthetic_non_production=is_synth,
                limitations=structured_expl.limitations,
                correlation_id=correlation_id,
            )

            # 6.11 Global boundary invariants check
            return enforce_response_invariants(
                resp,
                calibrated_confirmed=cal_ok,
                compatible_confirmed=compat_res.compatible,
                policy_approved_confirmed=pol_outcome.valid,
            )
        except Exception:
            # Intercept any unexpected exception or invariant fault strictly fail-closed to ABSTAIN
            fallback_inp = InputValidationResult(
                valid=False,
                validation_status="INTERNAL_SAFEGUARD_ABORT",
                reason_codes=["SYSTEM_UNEXPECTED_ERROR"],
            )
            fallback_dec = DecisionOutcome(
                state="ABSTAIN",
                abstained=True,
                p_bust=None,
                label=ABSTAIN_LABEL,
                reason_codes=["SYSTEM_UNEXPECTED_ERROR"],
                summary_explanation="Internal safety boundary aborted scoring to fail-closed ABSTAIN.",
            )
            ev_items, _ = build_runtime_evidence(
                request=None,
                features_ordered={},
                bundle=None,
                raw_prob=None,
                decision=fallback_dec,
                is_synthetic=is_synth,
            )
            expl = build_structured_explanation(
                decision=fallback_dec, evidence_items=ev_items, is_synthetic=is_synth
            )
            safe_resp = RuntimeDecisionResponse(
                state="ABSTAIN",
                abstained=True,
                p_bust=None,
                label=ABSTAIN_LABEL,
                reason_codes=["SYSTEM_UNEXPECTED_ERROR"],
                explanation=expl.summary_text,
                structured_explanation=expl,
                evidence=ev_items,
                input_validation=fallback_inp,
                artifact_provenance={"is_synthetic_non_production": is_synth},
                input_provenance_sha256=input_sha,
                decision_timestamp_utc=now_utc,
                is_synthetic_non_production=is_synth,
                limitations=expl.limitations,
                correlation_id=correlation_id,
            )
            return enforce_response_invariants(safe_resp)
