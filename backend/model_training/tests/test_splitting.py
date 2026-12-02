"""Unit tests for Phase 5.1 chronological split & event-grouping safeguards."""

from __future__ import annotations

import datetime as dt

import pytest
from pydantic import ValidationError

from backend.model_training.splitting import (
    Phase5SampleRecord,
    SplitPolicyConfig,
    generate_chronological_split,
)
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError


def test_chronological_order_group_integrity_and_purge_gap() -> None:
    samples = make_synthetic_samples(n_days=70, cells_per_day=3)
    res = generate_chronological_split(samples, synthetic_split_policy())
    m = res.manifest

    assert m.is_synthetic_non_production is True
    assert m.policy_status == "PROPOSED"
    assert m.purge_gap_days == 9

    tr_max = dt.date.fromisoformat(m.train.max_issue_date)
    va_min = dt.date.fromisoformat(m.val.min_issue_date)
    va_max = dt.date.fromisoformat(m.val.max_issue_date)
    te_min = dt.date.fromisoformat(m.test.min_issue_date)

    # Strict chronological order with >= 9d purge gap across boundaries
    assert (va_min - tr_max).days >= 9
    assert (te_min - va_max).days >= 9

    # Zero group/event overlap across partitions
    assert set(m.train.group_ids).isdisjoint(m.val.group_ids)
    assert set(m.train.group_ids).isdisjoint(m.test.group_ids)
    assert set(m.val.group_ids).isdisjoint(m.test.group_ids)

    # Same-day event stays atomic inside single partition
    assert len(res.train_records) + len(res.val_records) + len(res.test_records) < len(samples)


def test_split_determinism_and_record_order_invariance() -> None:
    samples = make_synthetic_samples(n_days=80, cells_per_day=2)
    reversed_samples = list(reversed(samples))

    r1 = generate_chronological_split(samples, synthetic_split_policy())
    r2 = generate_chronological_split(reversed_samples, synthetic_split_policy())

    assert r1.manifest.manifest_sha256 == r2.manifest.manifest_sha256
    assert r1.manifest.train.partition_sha256 == r2.manifest.train.partition_sha256
    assert r1.manifest.val.partition_sha256 == r2.manifest.val.partition_sha256
    assert r1.manifest.test.partition_sha256 == r2.manifest.test.partition_sha256


def test_production_split_blocked_without_c4_c5_or_approval() -> None:
    samples = make_synthetic_samples(n_days=70, cells_per_day=2)
    with pytest.raises(BlockedDecisionError, match="C4_C5_OPEN"):
        generate_chronological_split(
            samples,
            SplitPolicyConfig(is_synthetic_non_production=False),
        )

    with pytest.raises(BlockedDecisionError, match="SPLIT_POLICY_NOT_APPROVED"):
        generate_chronological_split(
            samples,
            SplitPolicyConfig(
                is_synthetic_non_production=False,
                c4_approved_by_owner=True,
                c5_approved_by_owner=True,
                policy_status="PROPOSED",
            ),
        )


def test_rejects_empty_duplicate_conflict_short_span_and_leakage() -> None:
    policy = synthetic_split_policy()

    with pytest.raises(ContractValidationError, match="EMPTY_DATASET"):
        generate_chronological_split([], policy)

    samples = make_synthetic_samples(n_days=10, cells_per_day=1)
    with pytest.raises(ContractValidationError, match="DUPLICATE_CASE_LEAKAGE"):
        generate_chronological_split(samples + [samples[0]], policy)

    # Insufficient span after >=9d purge gaps
    short = make_synthetic_samples(n_days=12, cells_per_day=2)
    with pytest.raises(ContractValidationError, match="PURGE_GAP_EXHAUSTS_DATA|EMPTY_TEST_PARTITION_AFTER_PURGE"):
        generate_chronological_split(short, policy)

    # Leakage key inside features_ordered must be rejected at Phase5SampleRecord construction
    bad_feats = dict(samples[0].features_ordered)
    bad_feats["obs_precip_mm"] = 10.0  # type: ignore[assignment]
    with pytest.raises((ValidationError, ContractValidationError)):
        Phase5SampleRecord(
            event_id="BAD_LEAK_001",
            cell_index=10,
            issue_time_utc=dt.datetime(2015, 6, 1, 0, 0, tzinfo=dt.timezone.utc),
            lead_day=1,
            features_ordered=bad_feats,
            y_bust=1,
        )

    # Purge gap < 9 forbidden by SplitPolicyConfig
    with pytest.raises((ValidationError, ContractValidationError)):
        SplitPolicyConfig(purge_gap_days=8, is_synthetic_non_production=True)
