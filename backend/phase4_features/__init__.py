"""CASTGUARD Phase 4 Part 2 (`4.7`–`4.15`) — Feature Engineering, Causality & Validation."""

from backend.phase4_features.cycle_stability import CycleStabilityResult, PriorCycleInput, compute_cycle_stability
from backend.phase4_features.data_quality import DataQualityAssessment, assess_forecast_data_quality
from backend.phase4_features.ensemble_agreement import EnsembleAgreementResult, compute_ensemble_agreement
from backend.phase4_features.ensemble_centre import EnsembleCentreResult, compute_ensemble_centre
from backend.phase4_features.ensemble_spread import EnsembleSpreadResult, compute_ensemble_spread
from backend.phase4_features.feature_schema import (
    AUTHORITATIVE_FEATURE_DEFINITIONS,
    AUTHORITATIVE_FEATURE_SCHEMA,
    FEATURE_SCHEMA_VERSION,
    PHASE3_CAUSAL_V1_COLUMNS,
    FeatureDefinition,
    FeatureSchemaContract,
)
from backend.phase4_features.feature_validator import FeatureValidationReport, FeatureValidator
from backend.phase4_features.lead_time import LeadTimeFeatureResult, compute_lead_time_features
from backend.phase4_features.leakage_guard import (
    EXTENDED_FORBIDDEN_FEATURE_FIELDS,
    assert_no_nested_leakage,
    enforce_strict_causality,
)
from backend.phase4_features.part2_pipeline import Part2FeatureOutput, Part2FeatureRequest, Phase4Part2Pipeline

__all__ = [
    "AUTHORITATIVE_FEATURE_DEFINITIONS",
    "AUTHORITATIVE_FEATURE_SCHEMA",
    "EXTENDED_FORBIDDEN_FEATURE_FIELDS",
    "FEATURE_SCHEMA_VERSION",
    "PHASE3_CAUSAL_V1_COLUMNS",
    "CycleStabilityResult",
    "DataQualityAssessment",
    "EnsembleAgreementResult",
    "EnsembleCentreResult",
    "EnsembleSpreadResult",
    "FeatureDefinition",
    "FeatureSchemaContract",
    "FeatureValidationReport",
    "FeatureValidator",
    "LeadTimeFeatureResult",
    "Part2FeatureOutput",
    "Part2FeatureRequest",
    "Phase4Part2Pipeline",
    "PriorCycleInput",
    "assert_no_nested_leakage",
    "assess_forecast_data_quality",
    "compute_cycle_stability",
    "compute_ensemble_agreement",
    "compute_ensemble_centre",
    "compute_ensemble_spread",
    "compute_lead_time_features",
    "enforce_strict_causality",
]
