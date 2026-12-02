"""CASTGUARD Phase 4.15 — Schema, Numerical, Temporal & Cross-Phase Feature Validator."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict

from backend.phase4_features.feature_schema import (
    AUTHORITATIVE_FEATURE_SCHEMA,
    FEATURE_SCHEMA_VERSION,
    PHASE3_CAUSAL_V1_COLUMNS,
    FeatureSchemaContract,
)
from backend.phase4_features.leakage_guard import assert_no_nested_leakage
from backend.pipelines.contracts import ContractValidationError


class FeatureValidationReport(BaseModel):
    """Machine-readable Stage 4.15 validation receipt."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    schema_version: str
    schema_sha256: str
    features_checked: int
    part1_compatible: bool
    phase3_causal_v1_compatible: bool
    warnings: list[str]
    errors: list[str]


class FeatureValidator:
    """Independent validator enforcing exact 4.7 schema, ranges, causality & compatibility."""

    def __init__(self, schema: FeatureSchemaContract = AUTHORITATIVE_FEATURE_SCHEMA) -> None:
        self.schema = schema

    def validate_feature_dict(self, feature_values: Mapping[str, Any]) -> FeatureValidationReport:
        """Verify names, exact order, types, bounds, nullability & anti-leakage."""
        errors: list[str] = []
        warnings: list[str] = []

        assert_no_nested_leakage(feature_values)

        expected_order = self.schema.ordered_names
        actual_keys = tuple(feature_values.keys())
        if set(actual_keys) - set(expected_order):
            extra = sorted(set(actual_keys) - set(expected_order))
            errors.append(f"UNDOCUMENTED_FEATURES: {extra}")
        if set(expected_order) - set(actual_keys):
            missing = sorted(set(expected_order) - set(actual_keys))
            errors.append(f"MISSING_SCHEMA_KEYS: {missing}")
        if len(actual_keys) == len(expected_order) and actual_keys != expected_order:
            errors.append("INCORRECT_FEATURE_ORDER")

        for feat in self.schema.features:
            if feat.name not in feature_values:
                continue
            val = feature_values[feat.name]
            if val is None:
                if feat.missing_policy == "must_be_present":
                    errors.append(f"NULL_DISALLOWED:{feat.name}")
                continue

            if feat.dtype == "int":
                if isinstance(val, bool) or not isinstance(val, int):
                    errors.append(f"TYPE_MISMATCH:{feat.name}:expected_int_got_{type(val).__name__}")
                    continue
            elif feat.dtype == "float":
                if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
                    errors.append(f"TYPE_OR_FINITE_MISMATCH:{feat.name}")
                    continue
            elif feat.dtype == "bool":
                if not isinstance(val, bool):
                    errors.append(f"TYPE_MISMATCH:{feat.name}:expected_bool")
                    continue
            elif feat.dtype == "str":
                if not isinstance(val, str):
                    errors.append(f"TYPE_MISMATCH:{feat.name}:expected_str")
                    continue

            if isinstance(val, (int, float)) and not isinstance(val, bool):
                fval = float(val)
                if feat.min_value is not None and fval < feat.min_value:
                    errors.append(f"RANGE_VIOLATION_MIN:{feat.name}:{fval}<{feat.min_value}")
                if feat.max_value is not None and fval > feat.max_value:
                    errors.append(f"RANGE_VIOLATION_MAX:{feat.name}:{fval}>{feat.max_value}")

        causal_v1_ok = all(col in feature_values for col in PHASE3_CAUSAL_V1_COLUMNS)
        if errors:
            raise ContractValidationError(f"FEATURE_VALIDATION_FAILED: {'; '.join(errors)}")

        return FeatureValidationReport(
            valid=True,
            schema_version=self.schema.schema_version,
            schema_sha256=self.schema.schema_sha256(),
            features_checked=len(expected_order),
            part1_compatible=True,
            phase3_causal_v1_compatible=causal_v1_ok,
            warnings=warnings,
            errors=errors,
        )

    @staticmethod
    def verify_part1_handoff_compatibility(part1_handoff: Mapping[str, Any]) -> bool:
        """Confirm Part 2 schema version and forbidden-field rules match Part 1 handoff."""
        compat_versions = part1_handoff.get("version_manifest", {}).get("compatible_part2_contract_versions", [])
        if FEATURE_SCHEMA_VERSION not in compat_versions:
            raise ContractValidationError(
                f"PART1_COMPATIBILITY_ERROR: '{FEATURE_SCHEMA_VERSION}' not listed in {compat_versions}."
            )
        p1_forbidden = set(part1_handoff.get("compatibility_contract", {}).get("forbidden_feature_fields", []))
        defined_names = set(AUTHORITATIVE_FEATURE_SCHEMA.ordered_names)
        overlap = p1_forbidden.intersection(defined_names)
        if overlap:
            raise ContractValidationError(f"PART1_FORBIDDEN_FIELD_COLLISION: {sorted(overlap)}")
        return True
