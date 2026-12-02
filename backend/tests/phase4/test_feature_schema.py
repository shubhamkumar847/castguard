"""Tests for CASTGUARD Phase 4.7 Authoritative Feature Schema & 4.15 Schema Validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.phase4_features.feature_schema import (
    AUTHORITATIVE_FEATURE_DEFINITIONS,
    AUTHORITATIVE_FEATURE_SCHEMA,
    FEATURE_SCHEMA_VERSION,
    FeatureDefinition,
    FeatureSchemaContract,
)
from backend.phase4_features.feature_validator import FeatureValidator
from backend.pipelines.contracts import ContractValidationError


def _valid_full_feature_dict() -> dict:
    return {
        "lead_day": 3,
        "lead_window_end_hour": 75,
        "fcst_c00_mm": 10.0,
        "fcst_ens_mean_mm": 10.0,
        "fcst_ens_median_mm": 10.0,
        "fcst_ens_std_mm": 2.0,
        "fcst_ens_min_mm": 8.0,
        "fcst_ens_max_mm": 12.0,
        "fcst_ens_q25_mm": 9.0,
        "fcst_ens_q75_mm": 11.0,
        "fcst_ens_q90_mm": 11.6,
        "fcst_ens_iqr_mm": 2.0,
        "fcst_ens_range_mm": 4.0,
        "fcst_pairwise_mad_mm": 2.2,
        "fcst_cv_dimensionless": 0.2,
        "fcst_dry_zero_agreement_frac": 0.0,
        "fcst_ref_exceedance_frac": None,
        "cycle_comparison_available": False,
        "cycle_diff_mean_mm": None,
        "cycle_abs_change_mean_mm": None,
        "valid_member_count": 5,
        "missing_member_count": 0,
        "valid_member_fraction": 1.0,
        "invalid_value_count": 0,
        "spatial_valid": True,
        "temporal_aligned": True,
        "source_quality_ok": True,
        "feature_status": "COMPLETE",
    }


def test_authoritative_schema_valid_and_rejects_duplicates_bad_types_and_units() -> None:
    assert AUTHORITATIVE_FEATURE_SCHEMA.schema_version == FEATURE_SCHEMA_VERSION
    assert len(AUTHORITATIVE_FEATURE_SCHEMA.ordered_names) == 28
    assert len(AUTHORITATIVE_FEATURE_SCHEMA.schema_sha256()) == 64

    d0 = AUTHORITATIVE_FEATURE_DEFINITIONS[0]
    with pytest.raises((ValidationError, ContractValidationError), match="DUPLICATE_FEATURE_NAME"):
        FeatureSchemaContract(features=(d0, d0))

    with pytest.raises(ValidationError):
        FeatureDefinition(
            name="bad_unit_feat",
            dtype="complex64",  # type: ignore[arg-type]
            unit="kelvin",      # type: ignore[arg-type]
            group="centre",
            role="model_input",
            mandatory=True,
            source_field="x",
            calculation_method="x",
            description="x",
            missing_policy="must_be_present",
        )


def test_validator_rejects_wrong_order_extra_keys_missing_required_and_bad_types() -> None:
    validator = FeatureValidator(AUTHORITATIVE_FEATURE_SCHEMA)
    valid = _valid_full_feature_dict()
    assert validator.validate_feature_dict(valid).valid is True

    # 1. Undocumented extra feature rejected
    extra = dict(valid)
    extra["undocumented_feature"] = 1.0
    with pytest.raises(ContractValidationError, match="UNDOCUMENTED_FEATURES"):
        validator.validate_feature_dict(extra)

    # 2. Incorrect key ordering rejected
    items = list(valid.items())
    items[0], items[1] = items[1], items[0]
    with pytest.raises(ContractValidationError, match="INCORRECT_FEATURE_ORDER"):
        validator.validate_feature_dict(dict(items))

    # 3. Missing required key rejected
    missing = dict(valid)
    missing.pop("lead_day")
    with pytest.raises(ContractValidationError, match="MISSING_SCHEMA_KEYS"):
        validator.validate_feature_dict(missing)

    # 4. Null disallowed on mandatory field
    null_req = dict(valid)
    null_req["lead_day"] = None
    with pytest.raises(ContractValidationError, match="NULL_DISALLOWED:lead_day"):
        validator.validate_feature_dict(null_req)

    # 5. Wrong type (e.g. bool for int lead_day) rejected
    bad_type = dict(valid)
    bad_type["lead_day"] = True
    with pytest.raises(ContractValidationError, match="TYPE_MISMATCH:lead_day"):
        validator.validate_feature_dict(bad_type)
