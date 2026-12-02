"""CASTGUARD Phase 5 — Offline ML Training, Baselines, Calibration & Versioning Package."""

from backend.model_training.artifact_packager import PackagedBundleManifest, package_experiment_bundle
from backend.model_training.baselines.historical import (
    HistoricalBaselineArtifact,
    HistoricalBaselineEstimator,
)
from backend.model_training.baselines.spread_only import (
    APPROVED_SPREAD_FEATURES,
    FrozenSpreadBaselineArtifact,
    SpreadBaselineConfig,
    SpreadOnlyBaselineEstimator,
)
from backend.model_training.calibration import CalibratorFitter, FittedCalibratorArtifact
from backend.model_training.calibration_review import (
    CalibrationReviewReport,
    generate_calibration_review,
    render_reliability_diagram_png,
)
from backend.model_training.comparison import ModelComparisonReport, compare_models_on_identical_test_set
from backend.model_training.lightgbm_trainer import (
    APPROVED_MODEL_INPUT_FEATURES,
    LightGBMTrainer,
    LightGBMTrainingConfig,
    TrainedLightGBMArtifact,
    load_lightgbm_config,
)
from backend.model_training.metrics import PerformanceMetricsReport, evaluate_binary_metrics
from backend.model_training.splitting import (
    ChronologicalSplitResult,
    PartitionSummary,
    Phase5SampleRecord,
    SplitManifest,
    SplitPolicyConfig,
    generate_chronological_split,
)
from backend.model_training.versioning import (
    ImmutableModelRegistry,
    ModelVersionRecord,
    assert_bundle_compatibility,
)

__all__ = [
    "APPROVED_MODEL_INPUT_FEATURES",
    "APPROVED_SPREAD_FEATURES",
    "CalibrationReviewReport",
    "CalibratorFitter",
    "ChronologicalSplitResult",
    "FittedCalibratorArtifact",
    "FrozenSpreadBaselineArtifact",
    "HistoricalBaselineArtifact",
    "HistoricalBaselineEstimator",
    "ImmutableModelRegistry",
    "LightGBMTrainer",
    "LightGBMTrainingConfig",
    "ModelComparisonReport",
    "ModelVersionRecord",
    "PackagedBundleManifest",
    "PartitionSummary",
    "PerformanceMetricsReport",
    "Phase5SampleRecord",
    "SplitManifest",
    "SplitPolicyConfig",
    "SpreadBaselineConfig",
    "SpreadOnlyBaselineEstimator",
    "TrainedLightGBMArtifact",
    "assert_bundle_compatibility",
    "compare_models_on_identical_test_set",
    "evaluate_binary_metrics",
    "generate_calibration_review",
    "generate_chronological_split",
    "load_lightgbm_config",
    "package_experiment_bundle",
    "render_reliability_diagram_png",
]
