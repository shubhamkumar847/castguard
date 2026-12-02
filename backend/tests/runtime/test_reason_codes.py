"""Phase 6.9 — Centralized Reason-Code Registry tests."""

from __future__ import annotations

import pytest

from backend.pipelines.contracts import ContractValidationError
from backend.runtime.decision.reason_codes import DEFAULT_REASON_CODE_REGISTRY, ReasonCodeEntry


def test_reason_code_registry_completeness_and_duplicate_rejection() -> None:
    entries = DEFAULT_REASON_CODE_REGISTRY.list_all()
    assert len(entries) >= 35

    for entry in entries:
        assert entry.code
        assert entry.stable_id
        assert entry.description
        assert entry.severity in ("INFO", "WARNING", "ERROR", "CRITICAL")
        assert entry.expected_behavior in ("PROCEED", "ABSTAIN", "TRUST", "CAUTION")

    # Every ABSTAIN code has requires_abstain=True
    assert DEFAULT_REASON_CODE_REGISTRY.get("POLICY_NOT_APPROVED").requires_abstain is True
    assert DEFAULT_REASON_CODE_REGISTRY.get("DECISION_NO_ELEVATED_BUST_SIGNAL").requires_abstain is False
    assert DEFAULT_REASON_CODE_REGISTRY.any_requires_abstain(["POLICY_NOT_APPROVED"]) is True

    # Duplicate code or stable_id rejected strictly
    with pytest.raises(ContractValidationError, match="DUPLICATE_REASON_CODE"):
        DEFAULT_REASON_CODE_REGISTRY.register(entries[0])

    dup_id = ReasonCodeEntry(
        code="TEMP_TEST_CODE_UNIQUE",
        stable_id=entries[0].stable_id,
        category="SYSTEM",
        severity="INFO",
        message="msg",
        description="desc",
        trigger_condition="cond",
        expected_behavior="PROCEED",
        requires_abstain=False,
    )
    with pytest.raises(ContractValidationError, match="DUPLICATE_STABLE_ID"):
        DEFAULT_REASON_CODE_REGISTRY.register(dup_id)
