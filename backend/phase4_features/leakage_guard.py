"""CASTGUARD Phase 4.14 — Centralized Anti-Leakage & Issue-Time Causality Guard."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import Any

from backend.pipelines.contracts import ContractValidationError
from backend.pipelines.validators import FORBIDDEN_FUTURE_OR_TARGET_FIELDS, validate_issue_time_causality

EXTENDED_FORBIDDEN_FEATURE_FIELDS = frozenset(
    set(FORBIDDEN_FUTURE_OR_TARGET_FIELDS)
    | {
        "y_bust_under",
        "bust_category",
        "obs_id",
        "label_version",
        "threshold_mm",
        "tau_mm",
        "future_cycle_precip_mm",
        "verification_error_mm",
    }
)


def _find_forbidden_keys_recursive(obj: Any, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            key_str = str(k)
            path = f"{prefix}.{key_str}" if prefix else key_str
            if key_str in EXTENDED_FORBIDDEN_FEATURE_FIELDS:
                hits.append(path)
            hits.extend(_find_forbidden_keys_recursive(v, path))
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            hits.extend(_find_forbidden_keys_recursive(item, f"{prefix}[{idx}]"))
    return hits


def assert_no_nested_leakage(payload: Any) -> None:
    """Recursively scan nested structures & metadata for forbidden target/obs/future fields."""
    hits = sorted(set(_find_forbidden_keys_recursive(payload)))
    if hits:
        raise ContractValidationError(
            f"NESTED_LEAKAGE_DETECTED: forbidden observation/target/future fields present: {hits}"
        )


def enforce_strict_causality(
    *,
    issue_time_utc: dt.datetime | None,
    feature_available_utc: dt.datetime | None,
    source_timestamps_utc: Mapping[str, dt.datetime | None] | None = None,
    comparison_cycle_init_utc: dt.datetime | None = None,
    comparison_cycle_available_utc: dt.datetime | None = None,
    feature_names: tuple[str, ...] | list[str] = (),
    metadata_payload: Any = None,
) -> None:
    """Fail closed when timestamps are missing, ambiguous, or post-t0, or when target fields leak."""
    if issue_time_utc is None or issue_time_utc.tzinfo is None:
        raise ContractValidationError("CAUSALITY_AMBIGUOUS_TIMESTAMP: issue_time_utc must be timezone-aware UTC.")
    if feature_available_utc is None or feature_available_utc.tzinfo is None:
        raise ContractValidationError(
            "CAUSALITY_MISSING_PROVENANCE: feature_available_utc must be explicitly provided in UTC."
        )

    t0 = issue_time_utc.astimezone(dt.timezone.utc)
    bad_cols = sorted(f for f in feature_names if f in EXTENDED_FORBIDDEN_FEATURE_FIELDS)
    if bad_cols:
        raise ContractValidationError(
            f"TARGET_OR_OBS_IN_FEATURES: forbidden fields {bad_cols} must never enter inference features."
        )

    assert_no_nested_leakage(metadata_payload)

    resolved_sources: dict[str, dt.datetime] = {"feature_generation": feature_available_utc}
    if source_timestamps_utc:
        for src_name, ts in source_timestamps_utc.items():
            if ts is None or ts.tzinfo is None:
                raise ContractValidationError(
                    f"CAUSALITY_MISSING_SOURCE_TIMESTAMP: '{src_name}' missing timezone-aware availability timestamp."
                )
            resolved_sources[src_name] = ts

    validate_issue_time_causality(t0, feature_timestamps_utc=resolved_sources, feature_names=feature_names)

    if comparison_cycle_init_utc is not None or comparison_cycle_available_utc is not None:
        if comparison_cycle_init_utc is None or comparison_cycle_init_utc.tzinfo is None:
            raise ContractValidationError("CYCLE_CAUSALITY_VIOLATION: comparison_cycle_init_utc must be UTC-aware.")
        if comparison_cycle_available_utc is None or comparison_cycle_available_utc.tzinfo is None:
            raise ContractValidationError(
                "CYCLE_CAUSALITY_VIOLATION: comparison_cycle_available_utc required; cannot infer availability from init time alone."
            )
        c_init = comparison_cycle_init_utc.astimezone(dt.timezone.utc)
        c_avail = comparison_cycle_available_utc.astimezone(dt.timezone.utc)
        if c_init >= t0:
            raise ContractValidationError(
                f"FUTURE_OR_SAME_CYCLE_CONTAMINATION: prior cycle init {c_init.isoformat()} must be strictly < t0 {t0.isoformat()}."
            )
        if c_avail > t0:
            raise ContractValidationError(
                f"UNAVAILABLE_PRIOR_CYCLE: prior cycle available {c_avail.isoformat()} > t0 {t0.isoformat()}."
            )
