"""CASTGUARD Phase 6.11 — Global Service-Boundary Response Invariants Guard."""

from __future__ import annotations

import json
import math
import re

from backend.pipelines.contracts import ContractValidationError
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.decision_engine import TRUST_EXACT_LABEL
from backend.runtime.decision.reason_codes import DEFAULT_REASON_CODE_REGISTRY
from backend.runtime.evidence.explanation_service import FORBIDDEN_UNSAFE_PHRASES

INVARIANTS_VERSION = "6.11_response_invariants_v1"
_SECRET_SUBSTRINGS = ("password", "secret_key", "api_key", "earthdata_token", "bearer ")
_PATH_OR_TRACEBACK_RE = re.compile(
    r"(?:traceback \(most recent call last\)|[a-zA-Z]:\\\\[a-zA-Z0-9_ .-]+|/Users/|/home/|/var/)",
    re.IGNORECASE,
)


def enforce_response_invariants(
    response: RuntimeDecisionResponse,
    *,
    calibrated_confirmed: bool = False,
    compatible_confirmed: bool = False,
    policy_approved_confirmed: bool = False,
) -> RuntimeDecisionResponse:
    """Strictly verify all Phase 6 global safety invariants prior to emitting any response."""
    # 1. Verify every reason code exists in registry
    for rc in response.reason_codes:
        if not DEFAULT_REASON_CODE_REGISTRY.has(rc):
            raise ContractValidationError(f"RESPONSE_INVARIANT_VIOLATION: unregistered reason code '{rc}'.")

    # 2. ABSTAIN invariants
    if response.state == "ABSTAIN":
        if response.abstained is not True:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: ABSTAIN must set abstained=True.")
        if response.p_bust is not None:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: ABSTAIN must set p_bust=None.")
        if not response.reason_codes:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: ABSTAIN requires >=1 stable reason code.")
    # 3. TRUST / CAUTION scored-state invariants
    elif response.state in ("TRUST", "CAUTION"):
        if response.abstained is not False:
            raise ContractValidationError(
                f"RESPONSE_INVARIANT_VIOLATION: scored state '{response.state}' cannot have abstained=True."
            )
        if response.p_bust is None or not math.isfinite(response.p_bust) or not (0.0 <= response.p_bust <= 1.0):
            raise ContractValidationError(
                f"RESPONSE_INVARIANT_VIOLATION: scored state '{response.state}' requires finite p_bust in [0, 1]."
            )
        if not calibrated_confirmed:
            raise ContractValidationError(
                "RESPONSE_INVARIANT_VIOLATION: scored state rejected without verified calibration."
            )
        if not compatible_confirmed:
            raise ContractValidationError(
                "RESPONSE_INVARIANT_VIOLATION: scored state rejected without verified artifact compatibility."
            )
        if not policy_approved_confirmed:
            raise ContractValidationError(
                "RESPONSE_INVARIANT_VIOLATION: scored state rejected without approved threshold policy."
            )
        if not response.input_validation.valid:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: scored state with failed input validation.")
        if response.scope_validation is None or not response.scope_validation.in_scope:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: scored state with failed scope validation.")
        if DEFAULT_REASON_CODE_REGISTRY.any_requires_abstain(response.reason_codes):
            raise ContractValidationError(
                "RESPONSE_INVARIANT_VIOLATION: scored state contains abstain-requiring reason code."
            )
        if not response.model_version or not response.calibrator_version or not response.policy_version:
            raise ContractValidationError(
                "RESPONSE_INVARIANT_VIOLATION: scored state missing model/calibrator/policy provenance."
            )
        if len(response.evidence) < 2:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: scored state missing grounded evidence.")
        if response.state == "TRUST" and response.label != TRUST_EXACT_LABEL:
            raise ContractValidationError(
                f"RESPONSE_INVARIANT_VIOLATION: TRUST exact label must be '{TRUST_EXACT_LABEL}'."
            )
        if response.state == "TRUST" and "DECISION_ELEVATED_BUST_SIGNAL" in response.reason_codes:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: TRUST cannot carry elevated bust code.")
        if response.state == "CAUTION" and "DECISION_NO_ELEVATED_BUST_SIGNAL" in response.reason_codes:
            raise ContractValidationError("RESPONSE_INVARIANT_VIOLATION: CAUTION cannot carry no-elevated-signal code.")
    else:
        raise ContractValidationError(f"RESPONSE_INVARIANT_VIOLATION: unknown state '{response.state}'.")

    # 4. Strict JSON serialization guard (no NaN, no Infinity, no secrets, no unsafe phrasing)
    try:
        serialized = json.dumps(response.model_dump(mode="json"), allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise ContractValidationError(f"RESPONSE_INVARIANT_VIOLATION: JSON/NaN serialization failure: {exc}") from exc

    lower_blob = serialized.lower()
    for secret_pat in _SECRET_SUBSTRINGS:
        if secret_pat in lower_blob:
            raise ContractValidationError(f"RESPONSE_INVARIANT_VIOLATION: sensitive token '{secret_pat}' detected.")
    if _PATH_OR_TRACEBACK_RE.search(serialized):
        raise ContractValidationError(
            "RESPONSE_INVARIANT_VIOLATION: stack trace or sensitive local filesystem path detected."
        )

    lower_expl = response.explanation.lower()
    for banned in FORBIDDEN_UNSAFE_PHRASES:
        if banned in lower_expl:
            raise ContractValidationError(f"RESPONSE_INVARIANT_VIOLATION: unsafe phrasing '{banned}' in explanation.")

    return response
