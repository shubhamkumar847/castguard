"""CASTGUARD Phase 5 — Chronological Split & Event-Grouping Safeguards (5.1)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.phase4_features.feature_schema import AUTHORITATIVE_FEATURE_SCHEMA, FEATURE_SCHEMA_VERSION
from backend.phase4_features.leakage_guard import assert_no_nested_leakage
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError, compute_config_digest

SPLIT_MODULE_VERSION = "5.1_chronological_split_v1"


class Phase5SampleRecord(BaseModel):
    """Unified Phase 4 Part 1 label + Part 2 feature record entering Phase 5 offline pipeline."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=4, max_length=64)
    cell_index: int = Field(..., ge=0, lt=129 * 135)
    issue_time_utc: dt.datetime
    lead_day: int = Field(..., ge=1, le=9)
    event_group_id: str | None = None
    feature_schema_version: str = FEATURE_SCHEMA_VERSION
    target_version: str = "4.1_target_spec_v1"
    label_version: str = "4.4_label_schema_v1"
    features_ordered: dict[str, Any]
    y_bust: int | None = Field(default=None, ge=0, le=1)
    exclusion_reason: str | None = None

    @model_validator(mode="after")
    def _validate_causality_and_schema(self) -> "Phase5SampleRecord":
        if self.issue_time_utc.tzinfo is None:
            raise ContractValidationError("issue_time_utc must be timezone-aware UTC.")
        if self.feature_schema_version != FEATURE_SCHEMA_VERSION:
            raise ContractValidationError(
                f"FEATURE_SCHEMA_INCOMPATIBLE: expected {FEATURE_SCHEMA_VERSION}, got {self.feature_schema_version}."
            )
        assert_no_nested_leakage(self.features_ordered)
        if tuple(self.features_ordered.keys()) != AUTHORITATIVE_FEATURE_SCHEMA.ordered_names:
            raise ContractValidationError("features_ordered does not match 4.7 authoritative feature schema order.")
        if self.event_group_id is None:
            self.event_group_id = self.issue_time_utc.astimezone(dt.timezone.utc).date().isoformat()
        return self


class SplitPolicyConfig(BaseModel):
    """Explicit split policy with mandatory >=9-day purge gap & governance status."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    split_policy_version: str = SPLIT_MODULE_VERSION
    policy_status: Literal["PROPOSED", "APPROVED"] = "PROPOSED"
    is_synthetic_non_production: bool = False
    c4_approved_by_owner: bool = False
    c5_approved_by_owner: bool = False
    train_fraction: float = Field(default=0.60, gt=0.1, lt=0.9)
    val_fraction: float = Field(default=0.20, gt=0.05, lt=0.5)
    test_fraction: float = Field(default=0.20, gt=0.05, lt=0.5)
    purge_gap_days: int = Field(default=9, ge=9, description="Mandatory >=9d purge gap per C2.")
    min_independent_groups_production: int = Field(default=60, ge=10)

    @model_validator(mode="after")
    def _check_sum(self) -> "SplitPolicyConfig":
        total = self.train_fraction + self.val_fraction + self.test_fraction
        if abs(total - 1.0) > 1e-6:
            raise ContractValidationError(f"Split fractions must sum to 1.0, got {total}.")
        return self

    def assert_permitted(self, unique_groups: int) -> None:
        if not self.is_synthetic_non_production:
            if not (self.c4_approved_by_owner and self.c5_approved_by_owner):
                raise BlockedDecisionError(
                    "C4_C5_OPEN: Production dataset splitting requires approved C4 and C5."
                )
            if self.policy_status != "APPROVED":
                raise BlockedDecisionError(
                    "SPLIT_POLICY_NOT_APPROVED: SplitPolicyConfig.policy_status is PROPOSED; owner approval required."
                )
            if unique_groups < self.min_independent_groups_production:
                raise BlockedDecisionError(
                    f"INSUFFICIENT_INDEPENDENT_EVENTS: got {unique_groups} independent date groups, "
                    f"need >= {self.min_independent_groups_production}."
                )


class PartitionSummary(BaseModel):
    """Provenance record for a single split partition."""

    model_config = ConfigDict(extra="forbid")

    partition_name: Literal["train", "val", "test"]
    min_issue_date: str
    max_issue_date: str
    group_ids: list[str]
    event_ids: list[str]
    record_count: int
    valid_label_count: int
    positive_count: int
    negative_count: int
    missing_label_count: int
    partition_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class SplitManifest(BaseModel):
    """Deterministic, checksummed Phase 5.1 chronological split manifest."""

    model_config = ConfigDict(extra="forbid")

    split_policy_version: str
    policy_status: Literal["PROPOSED", "APPROVED"]
    is_synthetic_non_production: bool
    purge_gap_days: int
    config_digest: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    dataset_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    train: PartitionSummary
    val: PartitionSummary
    test: PartitionSummary
    manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class ChronologicalSplitResult(BaseModel):
    """Full split bundle holding manifest + strictly disjoint record lists."""

    model_config = ConfigDict(extra="forbid")

    manifest: SplitManifest
    train_records: list[Phase5SampleRecord]
    val_records: list[Phase5SampleRecord]
    test_records: list[Phase5SampleRecord]


def _hash_records(records: list[Phase5SampleRecord]) -> str:
    payload = [
        (r.event_id, r.cell_index, r.issue_time_utc.isoformat(), r.lead_day, r.y_bust, r.target_version, r.label_version)
        for r in records
    ]
    return hashlib.sha256(json.dumps(sorted(payload), sort_keys=True).encode("utf-8")).hexdigest()


def _summarize_partition(name: Literal["train", "val", "test"], records: list[Phase5SampleRecord]) -> PartitionSummary:
    dates = [r.issue_time_utc.astimezone(dt.timezone.utc).date().isoformat() for r in records]
    valid = [r for r in records if r.y_bust is not None]
    pos = sum(1 for r in valid if r.y_bust == 1)
    neg = len(valid) - pos
    return PartitionSummary(
        partition_name=name,
        min_issue_date=min(dates),
        max_issue_date=max(dates),
        group_ids=sorted({r.event_group_id for r in records if r.event_group_id is not None}),
        event_ids=sorted({r.event_id for r in records}),
        record_count=len(records),
        valid_label_count=len(valid),
        positive_count=pos,
        negative_count=neg,
        missing_label_count=len(records) - len(valid),
        partition_sha256=_hash_records(records),
    )


def generate_chronological_split(
    samples: list[Phase5SampleRecord],
    policy: SplitPolicyConfig,
) -> ChronologicalSplitResult:
    """Partition samples into strictly chronological, event-grouped, >=9d-purged train/val/test sets."""
    if not samples:
        raise ContractValidationError("EMPTY_DATASET: Cannot generate chronological split from 0 samples.")

    # Detect exact duplicate (event_id, cell_index) pairs before splitting
    seen_keys: set[tuple[str, int]] = set()
    for s in samples:
        key = (s.event_id, s.cell_index)
        if key in seen_keys:
            raise ContractValidationError(f"DUPLICATE_CASE_LEAKAGE: duplicate (event_id, cell_index)={key}")
        seen_keys.add(key)

    # Group all cases sharing an event_group_id and verify consistent date mapping
    group_dates: dict[str, dt.date] = {}
    for s in samples:
        assert s.event_group_id is not None
        d = s.issue_time_utc.astimezone(dt.timezone.utc).date()
        if s.event_group_id in group_dates and group_dates[s.event_group_id] != d:
            raise ContractValidationError(
                f"GROUP_DATE_CONFLICT: event_group_id '{s.event_group_id}' spans multiple init dates."
            )
        group_dates[s.event_group_id] = d

    policy.assert_permitted(len(group_dates))

    # Sort unique dates chronologically (keeps all groups on the same date together so 0 date overlap exists)
    sorted_dates = sorted(set(group_dates.values()))
    if len(sorted_dates) < 5:
        raise ContractValidationError(
            f"INSUFFICIENT_UNIQUE_DATES_FOR_PURGED_SPLIT: got {len(sorted_dates)}, need >= 5 across span."
        )

    n_dates = len(sorted_dates)
    t_count = max(1, int(round(n_dates * policy.train_fraction)))
    train_dates = set(sorted_dates[:t_count])
    train_max = max(train_dates)

    # Enforce mandatory >= purge_gap_days before validation fold
    post_train_dates = [d for d in sorted_dates[t_count:] if (d - train_max).days >= policy.purge_gap_days]
    if len(post_train_dates) < 2:
        raise ContractValidationError(
            f"PURGE_GAP_EXHAUSTS_DATA: insufficient dates after {policy.purge_gap_days}d train->val purge gap."
        )

    val_share_of_rem = policy.val_fraction / max(policy.val_fraction + policy.test_fraction, 1e-9)
    v_count = max(1, int(round(len(post_train_dates) * val_share_of_rem)))
    val_dates = set(post_train_dates[:v_count])
    val_max = max(val_dates)

    # Enforce mandatory >= purge_gap_days before test fold
    test_dates = {d for d in post_train_dates[v_count:] if (d - val_max).days >= policy.purge_gap_days}
    if not test_dates:
        raise ContractValidationError(
            f"EMPTY_TEST_PARTITION_AFTER_PURGE: insufficient span after {policy.purge_gap_days}d val->test purge gap."
        )

    train_recs = sorted([s for s in samples if group_dates[s.event_group_id or ""] in train_dates], key=lambda r: (r.issue_time_utc, r.event_id, r.cell_index))
    val_recs = sorted([s for s in samples if group_dates[s.event_group_id or ""] in val_dates], key=lambda r: (r.issue_time_utc, r.event_id, r.cell_index))
    test_recs = sorted([s for s in samples if group_dates[s.event_group_id or ""] in test_dates], key=lambda r: (r.issue_time_utc, r.event_id, r.cell_index))

    if not train_recs or not val_recs or not test_recs:
        raise ContractValidationError("EMPTY_PARTITION_DETECTED: train, val, and test must all be non-empty.")

    # Verify zero event / group overlap across partitions
    t_ev = {r.event_id for r in train_recs}
    v_ev = {r.event_id for r in val_recs}
    te_ev = {r.event_id for r in test_recs}
    if t_ev.intersection(v_ev) or t_ev.intersection(te_ev) or v_ev.intersection(te_ev):
        raise ContractValidationError("EVENT_OVERLAP_DETECTED across partitions.")

    tr_sum = _summarize_partition("train", train_recs)
    va_sum = _summarize_partition("val", val_recs)
    te_sum = _summarize_partition("test", test_recs)

    cfg_dig = compute_config_digest(policy.model_dump(mode="json"))
    ds_sha = _hash_records(samples)
    base_manifest = {
        "split_policy_version": policy.split_policy_version,
        "policy_status": policy.policy_status,
        "is_synthetic_non_production": policy.is_synthetic_non_production,
        "purge_gap_days": policy.purge_gap_days,
        "config_digest": cfg_dig,
        "dataset_sha256": ds_sha,
        "train": tr_sum.model_dump(mode="json"),
        "val": va_sum.model_dump(mode="json"),
        "test": te_sum.model_dump(mode="json"),
    }
    m_sha = hashlib.sha256(json.dumps(base_manifest, sort_keys=True).encode("utf-8")).hexdigest()

    manifest = SplitManifest(
        split_policy_version=policy.split_policy_version,
        policy_status=policy.policy_status,
        is_synthetic_non_production=policy.is_synthetic_non_production,
        purge_gap_days=policy.purge_gap_days,
        config_digest=cfg_dig,
        dataset_sha256=ds_sha,
        train=tr_sum,
        val=va_sum,
        test=te_sum,
        manifest_sha256=m_sha,
    )
    return ChronologicalSplitResult(
        manifest=manifest,
        train_records=train_recs,
        val_records=val_recs,
        test_records=test_recs,
    )
