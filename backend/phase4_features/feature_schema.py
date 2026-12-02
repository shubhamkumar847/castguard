"""CASTGUARD Phase 4.7 — Authoritative Versioned Feature Schema Contract."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.pipelines.contracts import APPROVED_C1_PRODUCT, ContractValidationError

FEATURE_SCHEMA_VERSION = "4.7_feature_schema_v1"

FeatureDtype = Literal["int", "float", "bool", "str"]
FeatureUnit = Literal["mm/day", "day", "hour", "count", "ratio", "dimensionless", "bool", "status_code"]
FeatureGroup = Literal["lead_time", "centre", "spread", "agreement", "cycle_stability", "data_quality"]
FeatureRole = Literal["model_input", "quality_metadata"]
MissingPolicy = Literal[
    "must_be_present",
    "nullable_if_insufficient_members",
    "nullable_if_mean_zero_or_insufficient",
    "nullable_if_no_reference_level",
    "nullable_if_cycle_unavailable",
]

# Backward-compatible Phase 3 causal_v1 key projection order
PHASE3_CAUSAL_V1_COLUMNS: tuple[str, ...] = (
    "lead_day",
    "fcst_c00_mm",
    "fcst_ens_mean_mm",
    "fcst_ens_std_mm",
    "fcst_ens_min_mm",
    "fcst_ens_max_mm",
    "fcst_ens_iqr_mm",
)


class FeatureDefinition(BaseModel):
    """Contract metadata for a single feature or explicit quality indicator."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(..., min_length=2, max_length=64)
    dtype: FeatureDtype
    unit: FeatureUnit
    group: FeatureGroup
    role: FeatureRole
    mandatory: bool
    source_dataset: str = APPROVED_C1_PRODUCT
    source_field: str
    calculation_method: str
    description: str
    min_value: float | None = None
    max_value: float | None = None
    missing_policy: MissingPolicy
    temporal_availability_rule: str = "available_at_or_before_t0"
    feature_version: str = FEATURE_SCHEMA_VERSION


class FeatureSchemaContract(BaseModel):
    """Ordered, deduplicated registry of all permitted Phase 4.7 features."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = FEATURE_SCHEMA_VERSION
    compatible_part1_version: str = "4.4_label_schema_v1"
    features: tuple[FeatureDefinition, ...]

    @model_validator(mode="after")
    def _validate_unique_names_and_order(self) -> "FeatureSchemaContract":
        seen: set[str] = set()
        for feat in self.features:
            if feat.name in seen:
                raise ContractValidationError(f"DUPLICATE_FEATURE_NAME: '{feat.name}' registered twice.")
            seen.add(feat.name)
        if not self.features:
            raise ContractValidationError("FeatureSchemaContract cannot be empty.")
        return self

    @property
    def ordered_names(self) -> tuple[str, ...]:
        return tuple(f.name for f in self.features)

    @property
    def by_name(self) -> dict[str, FeatureDefinition]:
        return {f.name: f for f in self.features}

    def schema_sha256(self) -> str:
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def export_json(self, path: Path) -> str:
        payload = self.model_dump(mode="json")
        payload["schema_sha256"] = self.schema_sha256()
        text = json.dumps(payload, indent=2)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return payload["schema_sha256"]


AUTHORITATIVE_FEATURE_DEFINITIONS: tuple[FeatureDefinition, ...] = (
    # 4.11 Lead Time
    FeatureDefinition(
        name="lead_day",
        dtype="int",
        unit="day",
        group="lead_time",
        role="model_input",
        mandatory=True,
        source_field="forecast_horizon",
        calculation_method="Exact integer forecast lead day k in [1, 9] from 00 UTC cycle",
        description="Approved forecast lead day index matching 03:00-03:00 UTC window",
        min_value=1.0,
        max_value=9.0,
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="lead_window_end_hour",
        dtype="int",
        unit="hour",
        group="lead_time",
        role="model_input",
        mandatory=True,
        source_field="forecast_horizon_hour",
        calculation_method="24 * lead_day + 3 (exact C2 range 27..219 h from 00 UTC)",
        description="Forecast hour at end of lossless 24-h 03:00-03:00 UTC accumulation window",
        min_value=27.0,
        max_value=219.0,
        missing_policy="must_be_present",
    ),
    # 4.8 Ensemble Centre
    FeatureDefinition(
        name="fcst_c00_mm",
        dtype="float",
        unit="mm/day",
        group="centre",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_c00",
        calculation_method="24-h lossless de-accumulated control member c00 value (None if c00 missing)",
        description="GEFSv12 control member 24-h precipitation accumulation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_mean_mm",
        dtype="float",
        unit="mm/day",
        group="centre",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Arithmetic mean over valid non-missing approved members",
        description="Ensemble arithmetic mean precipitation over valid approved members",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_median_mm",
        dtype="float",
        unit="mm/day",
        group="centre",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Median over valid non-missing approved members",
        description="Ensemble median precipitation over valid approved members",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    # 4.9 Ensemble Spread
    FeatureDefinition(
        name="fcst_ens_std_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Sample standard deviation with ddof=1 over >= 2 valid members",
        description="Sample ensemble dispersion (ddof=1); not calibrated reliability",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_min_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Minimum across valid approved members",
        description="Ensemble minimum precipitation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_max_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Maximum across valid approved members",
        description="Ensemble maximum precipitation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_q25_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Linear 25th percentile over valid members (method='linear')",
        description="Ensemble lower quartile precipitation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_q75_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Linear 75th percentile over valid members (method='linear')",
        description="Ensemble upper quartile precipitation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_q90_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Linear 90th percentile over valid members (method='linear')",
        description="Ensemble 90th percentile precipitation",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_iqr_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="q75 - q25 linear interquartile range over valid members",
        description="Ensemble interquartile spread",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ens_range_mm",
        dtype="float",
        unit="mm/day",
        group="spread",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="max - min over valid members",
        description="Full ensemble range",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    # 4.10 Ensemble Agreement & Disagreement
    FeatureDefinition(
        name="fcst_pairwise_mad_mm",
        dtype="float",
        unit="mm/day",
        group="agreement",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Mean absolute difference across all ordered distinct pairs (i != j) for valid n >= 2",
        description="Mean pairwise member disagreement (Gini mean difference)",
        min_value=0.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_cv_dimensionless",
        dtype="float",
        unit="dimensionless",
        group="agreement",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="std / mean when valid n >= 2 and mean > 0.0 else None",
        description="Normalized coefficient of variation across wet ensemble members",
        min_value=0.0,
        missing_policy="nullable_if_mean_zero_or_insufficient",
    ),
    FeatureDefinition(
        name="fcst_dry_zero_agreement_frac",
        dtype="float",
        unit="ratio",
        group="agreement",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Count(member == 0.0) / valid_member_count",
        description="Physical zero-rain agreement fraction across valid members",
        min_value=0.0,
        max_value=1.0,
        missing_policy="nullable_if_insufficient_members",
    ),
    FeatureDefinition(
        name="fcst_ref_exceedance_frac",
        dtype="float",
        unit="ratio",
        group="agreement",
        role="model_input",
        mandatory=False,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Count(member > explicit_ref_mm) / valid_member_count (None unless caller supplies documented ref)",
        description="Optional exceedance fraction relative to caller-supplied documented reference threshold",
        min_value=0.0,
        max_value=1.0,
        missing_policy="nullable_if_no_reference_level",
    ),
    # 4.12 Cycle Stability
    FeatureDefinition(
        name="cycle_comparison_available",
        dtype="bool",
        unit="bool",
        group="cycle_stability",
        role="quality_metadata",
        mandatory=True,
        source_field="prior_00Z_cycle_forecast",
        calculation_method="True iff causally verified earlier cycle available <= t0 overlaps identical target window",
        description="Indicator whether earlier forecast cycle comparison is genuinely available",
        missing_policy="must_be_present",
        temporal_availability_rule="prior_cycle_available_utc <= t0",
    ),
    FeatureDefinition(
        name="cycle_diff_mean_mm",
        dtype="float",
        unit="mm/day",
        group="cycle_stability",
        role="model_input",
        mandatory=False,
        source_field="prior_00Z_cycle_forecast",
        calculation_method="fcst_current_ens_mean_mm - fcst_prior_ens_mean_mm (None when unavailable)",
        description="Signed jump vs causally available earlier forecast cycle",
        missing_policy="nullable_if_cycle_unavailable",
        temporal_availability_rule="prior_cycle_available_utc <= t0",
    ),
    FeatureDefinition(
        name="cycle_abs_change_mean_mm",
        dtype="float",
        unit="mm/day",
        group="cycle_stability",
        role="model_input",
        mandatory=False,
        source_field="prior_00Z_cycle_forecast",
        calculation_method="|fcst_current_ens_mean_mm - fcst_prior_ens_mean_mm| (None when unavailable)",
        description="Absolute cycle-to-cycle jump magnitude",
        min_value=0.0,
        missing_policy="nullable_if_cycle_unavailable",
        temporal_availability_rule="prior_cycle_available_utc <= t0",
    ),
    # 4.13 Missingness & Data Quality
    FeatureDefinition(
        name="valid_member_count",
        dtype="int",
        unit="count",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Count of approved 5 members with finite values >= 0.0 mm",
        description="Number of valid non-missing approved members",
        min_value=0.0,
        max_value=5.0,
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="missing_member_count",
        dtype="int",
        unit="count",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Count of approved 5 members missing or None",
        description="Explicit missing member count",
        min_value=0.0,
        max_value=5.0,
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="valid_member_fraction",
        dtype="float",
        unit="ratio",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="valid_member_count / 5.0",
        description="Fraction of approved 5-member ensemble available and valid",
        min_value=0.0,
        max_value=1.0,
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="invalid_value_count",
        dtype="int",
        unit="count",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="apcp_sfc_{c00,p01..p04}",
        calculation_method="Count of present member values failing finite >= 0.0 mm checks",
        description="Number of corrupt/negative/NaN member values distinct from missing",
        min_value=0.0,
        max_value=5.0,
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="spatial_valid",
        dtype="bool",
        unit="bool",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="spatial_mask_c3",
        calculation_method="True iff grid coordinates lie on C3 0.25-deg India lattice & valid mask is True",
        description="Spatial validity flag distinguishing masked/off-grid points",
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="temporal_aligned",
        dtype="bool",
        unit="bool",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="temporal_window_c2",
        calculation_method="True iff exact 03:00-03:00 UTC lossless alignment confirmed",
        description="Temporal alignment status indicator",
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="source_quality_ok",
        dtype="bool",
        unit="bool",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="upstream_stage_34_35_qa",
        calculation_method="Upstream source & de-accumulation integrity status",
        description="Upstream source quality flag",
        missing_policy="must_be_present",
    ),
    FeatureDefinition(
        name="feature_status",
        dtype="str",
        unit="status_code",
        group="data_quality",
        role="quality_metadata",
        mandatory=True,
        source_field="phase4_feature_pipeline",
        calculation_method="'COMPLETE' iff valid_member_count==5 & invalid_value_count==0 & spatial_valid & temporal_aligned & source_quality_ok; else 'PARTIAL' or 'INVALID'",
        description="Operational feature record status for downstream fail-closed checks",
        missing_policy="must_be_present",
    ),
)

AUTHORITATIVE_FEATURE_SCHEMA = FeatureSchemaContract(features=AUTHORITATIVE_FEATURE_DEFINITIONS)
