"""CASTGUARD Phase 4 Part 1 (`4.1`–`4.6`) — Target Specification, Error Engine, Thresholding & Versioning."""

from backend.phase4_target.error_engine import (
    ERROR_ENGINE_VERSION,
    HAND_CALCULATED_ERROR_EXAMPLES,
    SIGN_CONVENTION,
    ErrorCalculationRecord,
    ErrorInputRecord,
    ForecastErrorEngine,
)
from backend.phase4_target.part1_pipeline import (
    LABEL_PIPELINE_VERSION,
    LABEL_SCHEMA_VERSION,
    Part1ExecutionPackage,
    Part1ValidationSummary,
    build_part1_governance_handoff_manifest,
    execute_part1_pipeline,
)
from backend.phase4_target.target_spec import (
    TARGET_FORMULA_EQUATIONS,
    TARGET_SPEC_VERSION,
    TargetDefinitionSpec,
    TargetInputValidationSummary,
    target_contract_metadata,
    validate_target_inputs,
)
from backend.phase4_target.threshold_engine import (
    THRESHOLD_CONFIG_VERSION,
    ThresholdApplicationEngine,
    ThresholdConfiguration,
    ThresholdedOutcome,
)
from backend.phase4_target.versioning import (
    VERSION_MANIFEST_SCHEMA,
    Part1VersionBundle,
    assert_part1_version_compatibility,
    build_part1_version_manifest,
)

__all__ = [
    "ERROR_ENGINE_VERSION",
    "HAND_CALCULATED_ERROR_EXAMPLES",
    "LABEL_PIPELINE_VERSION",
    "LABEL_SCHEMA_VERSION",
    "SIGN_CONVENTION",
    "TARGET_FORMULA_EQUATIONS",
    "TARGET_SPEC_VERSION",
    "THRESHOLD_CONFIG_VERSION",
    "VERSION_MANIFEST_SCHEMA",
    "ErrorCalculationRecord",
    "ErrorInputRecord",
    "ForecastErrorEngine",
    "Part1ExecutionPackage",
    "Part1ValidationSummary",
    "Part1VersionBundle",
    "TargetDefinitionSpec",
    "TargetInputValidationSummary",
    "ThresholdApplicationEngine",
    "ThresholdConfiguration",
    "ThresholdedOutcome",
    "assert_part1_version_compatibility",
    "build_part1_governance_handoff_manifest",
    "build_part1_version_manifest",
    "execute_part1_pipeline",
    "target_contract_metadata",
    "validate_target_inputs",
]
