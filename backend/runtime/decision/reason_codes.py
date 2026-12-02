"""CASTGUARD Phase 6.9 — Centralized Machine-Readable Reason-Code Registry."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.pipelines.contracts import ContractValidationError

REASON_CODES_REGISTRY_VERSION = "6.9_reason_codes_v1"

ReasonCategory = Literal[
    "INPUT",
    "TIMESTAMP",
    "UNIT",
    "ENSEMBLE",
    "SCOPE",
    "SCHEMA",
    "MODEL",
    "TARGET",
    "CALIBRATOR",
    "ARTIFACT",
    "POLICY",
    "PREDICTION",
    "EVIDENCE",
    "DECISION",
    "SYSTEM",
]
ReasonSeverity = Literal["INFO", "WARNING", "ERROR", "CRITICAL"]
ExpectedDecisionBehavior = Literal["PROCEED", "ABSTAIN", "TRUST", "CAUTION"]


class ReasonCodeEntry(BaseModel):
    """Canonical metadata definition for a single stable runtime reason code."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    stable_id: str
    category: ReasonCategory
    severity: ReasonSeverity
    message: str
    description: str
    trigger_condition: str
    expected_behavior: ExpectedDecisionBehavior
    requires_abstain: bool
    doc_ref: str = "Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_3_EVIDENCE_AND_SAFETY/PHASE_6_9_REASON_CODES_REPORT.md"


class ReasonCodeRegistry:
    """Versioned, duplicate-free lookup registry of approved CASTGUARD reason codes."""

    def __init__(self, version: str = REASON_CODES_REGISTRY_VERSION) -> None:
        self.version = version
        self._entries: dict[str, ReasonCodeEntry] = {}

    def register(self, entry: ReasonCodeEntry) -> None:
        if entry.code in self._entries:
            raise ContractValidationError(f"DUPLICATE_REASON_CODE: '{entry.code}' already registered.")
        if any(e.stable_id == entry.stable_id for e in self._entries.values()):
            raise ContractValidationError(f"DUPLICATE_STABLE_ID: '{entry.stable_id}' already registered.")
        self._entries[entry.code] = entry

    def get(self, code: str) -> ReasonCodeEntry:
        if code not in self._entries:
            raise ContractValidationError(f"UNKNOWN_REASON_CODE: '{code}' is not in registry.")
        return self._entries[code]

    def has(self, code: str) -> bool:
        return code in self._entries

    def list_all(self) -> list[ReasonCodeEntry]:
        return [self._entries[k] for k in sorted(self._entries)]

    def any_requires_abstain(self, codes: list[str]) -> bool:
        return any(self.get(c).requires_abstain for c in codes)


_CANONICAL_CODES: tuple[ReasonCodeEntry, ...] = (
    # Input quality (6.1)
    ReasonCodeEntry(
        code="INPUT_MISSING_REQUIRED",
        stable_id="RC-INP-001",
        category="INPUT",
        severity="ERROR",
        message="One or more required inference fields are missing.",
        description="Required request inputs could not be located; failing closed to ABSTAIN.",
        trigger_condition="Required key omitted from payload.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="INPUT_NULL_VALUE",
        stable_id="RC-INP-002",
        category="INPUT",
        severity="ERROR",
        message="One or more required inference fields contain null values.",
        description="Null values are not silently imputed during runtime scoring.",
        trigger_condition="Required field value is None.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="INPUT_NON_FINITE",
        stable_id="RC-INP-003",
        category="INPUT",
        severity="ERROR",
        message="Numeric input contains NaN, +/-Infinity, or negative precipitation.",
        description="Invalid numeric precipitation or coordinate value prevents safe inference.",
        trigger_condition="math.isnan, math.isinf, or precip < 0.0 mm.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="INPUT_INVALID_TYPE",
        stable_id="RC-INP-004",
        category="INPUT",
        severity="ERROR",
        message="Input value type violates strict schema contract.",
        description="Malformed payload field data type blocked safe parsing.",
        trigger_condition="Non-numeric where float expected or invalid mapping.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="INPUT_INCOMPLETE_FEATURES",
        stable_id="RC-INP-005",
        category="INPUT",
        severity="ERROR",
        message="Supplied feature vector is incomplete against approved schema.",
        description="Required model input features are missing or null.",
        trigger_condition="Precomputed or derived model_input features incomplete.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Units (6.1)
    ReasonCodeEntry(
        code="UNIT_INCOMPATIBLE",
        stable_id="RC-UNT-001",
        category="UNIT",
        severity="ERROR",
        message="Input physical unit is incompatible with approved contract.",
        description="Unsupported rainfall, lead-time, or spatial coordinate unit provided.",
        trigger_condition="precip_unit, lead_unit, or coord_unit fails approved list.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Timestamps & causality (6.1)
    ReasonCodeEntry(
        code="TIMESTAMP_INVALID",
        stable_id="RC-TMP-001",
        category="TIMESTAMP",
        severity="ERROR",
        message="Timestamp string is unparseable or missing timezone awareness.",
        description="All timestamps must be explicit ISO-8601 UTC datetimes.",
        trigger_condition="Unparseable timestamp or naive datetime without tzinfo.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="TIMESTAMP_MISMATCH",
        stable_id="RC-TMP-002",
        category="TIMESTAMP",
        severity="ERROR",
        message="Cycle or 03:00-03:00 UTC valid window disagrees with C1/C2 contract.",
        description="Non-00Z forecast cycle or misaligned accumulation window detected.",
        trigger_condition="issue_time != 00Z or valid window != expected_03utc_window.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="TIMESTAMP_FUTURE_LEAKAGE",
        stable_id="RC-TMP-003",
        category="TIMESTAMP",
        severity="CRITICAL",
        message="Issue-time causality violation or future observation leakage detected.",
        description="Feature availability exceeds t0 or forbidden observation/target column supplied.",
        trigger_condition="t_avail > t0 or FORBIDDEN_FUTURE_OR_TARGET_FIELDS detected.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="TIMESTAMP_DUPLICATE_OR_CONTRADICTORY",
        stable_id="RC-TMP-004",
        category="TIMESTAMP",
        severity="ERROR",
        message="Duplicate or contradictory timestamp entries present.",
        description="Conflicting timestamps across forecast metadata prevent safe alignment.",
        trigger_condition="Duplicate timestamp records or window_end <= window_start.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Ensemble integrity (6.1)
    ReasonCodeEntry(
        code="ENSEMBLE_MISSING_MEMBERS",
        stable_id="RC-ENS-001",
        category="ENSEMBLE",
        severity="ERROR",
        message="One or more required C1 ensemble members are missing.",
        description="Approved GEFSv12 reforecast requires exact members c00, p01, p02, p03, p04.",
        trigger_condition="Subset of APPROVED_C1_MEMBERS absent.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ENSEMBLE_DUPLICATE_MEMBERS",
        stable_id="RC-ENS-002",
        category="ENSEMBLE",
        severity="ERROR",
        message="Duplicate ensemble member identifiers detected.",
        description="Conflicting or repeated ensemble member records supplied.",
        trigger_condition="Duplicate member IDs in ensemble list payload.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ENSEMBLE_UNEXPECTED_MEMBERS",
        stable_id="RC-ENS-003",
        category="ENSEMBLE",
        severity="ERROR",
        message="Unexpected or operational GEFS ensemble member identifiers detected.",
        description="Additional members (e.g., p05-p30) cannot be silently treated as 5-member C1 reforecast.",
        trigger_condition="Member key not in {c00, p01, p02, p03, p04}.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Supported scope (6.2)
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_BASIN",
        stable_id="RC-SCP-001",
        category="SCOPE",
        severity="ERROR",
        message="Requested basin identifier is outside approved C3 Option A domain.",
        description="Only Indian mainland grid-cell evaluation ('indian_mainland') is supported.",
        trigger_condition="basin_id != 'indian_mainland'.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_CELL",
        stable_id="RC-SCP-002",
        category="SCOPE",
        severity="ERROR",
        message="Cell identifier or lat/lon coordinate lies outside the 129x135 bounding lattice.",
        description="Coordinate or cell index falls outside Indian mainland 0.25-deg lattice bounds.",
        trigger_condition="cell_index out of [0, 17415) or off-lattice lat/lon.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_OUTSIDE_VALID_MASK",
        stable_id="RC-SCP-003",
        category="SCOPE",
        severity="ERROR",
        message="Cell lies in the 129x135 bounding box but outside the 4,964 valid Indian mainland cells.",
        description="Masked ocean or non-mainland grid cell is excluded under approved C3 Option A.",
        trigger_condition="in_valid_cell_mask is False or cell outside valid 4,964 set.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_PRODUCT",
        stable_id="RC-SCP-004",
        category="SCOPE",
        severity="ERROR",
        message="Forecast product is outside approved C1 Option A specification.",
        description="Only 'GEFSv12_reforecast' is authorized; operational products are blocked.",
        trigger_condition="product != 'GEFSv12_reforecast'.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_VERSION",
        stable_id="RC-SCP-005",
        category="SCOPE",
        severity="ERROR",
        message="Forecast product version is unsupported.",
        description="Requested product version does not match approved reforecast contract.",
        trigger_condition="product_version not in approved set.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_VARIABLE",
        stable_id="RC-SCP-006",
        category="SCOPE",
        severity="ERROR",
        message="Forecast meteorological variable is unsupported.",
        description="Only daily precipitation accumulation ('apcp_sfc') is supported.",
        trigger_condition="variable != 'apcp_sfc'.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_LEAD",
        stable_id="RC-SCP-007",
        category="SCOPE",
        severity="ERROR",
        message="Forecast lead day is outside approved C2 Option A range (Days 1-9).",
        description="Leads <= 0 or >= 10 (including Days 10-16) are excluded from MVP scope.",
        trigger_condition="lead_day < 1 or lead_day > 9.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_GRID",
        stable_id="RC-SCP-008",
        category="SCOPE",
        severity="ERROR",
        message="Requested spatial grid resolution differs from approved 0.25 degrees.",
        description="0.50-deg or native non-0.25-deg grids are unsupported without interpolation ban.",
        trigger_condition="grid_resolution_deg != 0.25.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_UNSUPPORTED_ENSEMBLE",
        stable_id="RC-SCP-009",
        category="SCOPE",
        severity="ERROR",
        message="Requested ensemble configuration differs from approved 5-member reforecast.",
        description="Operational 31-member or non-5-member configurations are out of scope.",
        trigger_condition="ensemble_config != '5_member_c00_p01_p04'.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SCOPE_TEMPORAL_OUT_OF_RANGE",
        stable_id="RC-SCP-010",
        category="SCOPE",
        severity="ERROR",
        message="Issue year is outside approved C1 Reforecast archive coverage (2000-2019).",
        description="Real-time operational years or dates outside 2000-2019 fail C1 archive scope.",
        trigger_condition="issue_time_utc.year not in [2000, 2019].",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Schema, model, target, calibrator, artifact compatibility (6.3)
    ReasonCodeEntry(
        code="SCHEMA_MISMATCH",
        stable_id="RC-SCH-001",
        category="SCHEMA",
        severity="CRITICAL",
        message="Feature schema version, feature count, or feature order does not match Phase 4.7.",
        description="Runtime model cannot run on mismatched or reordered feature definitions.",
        trigger_condition="feature_schema_version != '4.7_feature_schema_v1' or predictor list mismatch.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="MODEL_INCOMPATIBLE",
        stable_id="RC-MOD-001",
        category="MODEL",
        severity="CRITICAL",
        message="Model identifier, family, lineage, or input schema is incompatible.",
        description="Artifact failed model identity or training-split provenance checks.",
        trigger_condition="Model metadata or lineage digest disagrees with bundle manifest.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="MODEL_EXECUTION_ERROR",
        stable_id="RC-MOD-002",
        category="MODEL",
        severity="CRITICAL",
        message="Model scoring failed unexpectedly during runtime execution.",
        description="Runtime exception occurred in model inference; decision aborted to ABSTAIN.",
        trigger_condition="Booster prediction raised exception.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="TARGET_INCOMPATIBLE",
        stable_id="RC-TGT-001",
        category="TARGET",
        severity="CRITICAL",
        message="Target or label contract version mismatch across model, calibrator, or policy.",
        description="Two BUST target definitions cannot be treated as interchangeable.",
        trigger_condition="Model, calibrator, and policy disagree on target_version or label_version.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="CALIBRATOR_INCOMPATIBLE",
        stable_id="RC-CAL-001",
        category="CALIBRATOR",
        severity="CRITICAL",
        message="Calibrator does not match the active model checksum, split, or target version.",
        description="Calibrator linkage verification failed; uncalibrated probability is never exposed.",
        trigger_condition="calibrator.base_model_sha256 != model.artifact_sha256 or split/target mismatch.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="CALIBRATOR_MISSING",
        stable_id="RC-CAL-002",
        category="CALIBRATOR",
        severity="CRITICAL",
        message="No compatible fitted calibrator artifact is loaded.",
        description="CASTGUARD never returns a scored state from an uncalibrated probability.",
        trigger_condition="Calibrator artifact absent.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="CALIBRATOR_EXECUTION_ERROR",
        stable_id="RC-CAL-003",
        category="CALIBRATOR",
        severity="CRITICAL",
        message="Calibration transform failed unexpectedly during runtime execution.",
        description="Exception raised while applying fitted calibrator; aborted to ABSTAIN.",
        trigger_condition="Calibrator transform raised exception.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ARTIFACT_MISSING",
        stable_id="RC-ART-001",
        category="ARTIFACT",
        severity="CRITICAL",
        message="Required model, calibrator, or bundle manifest file is missing.",
        description="Runtime scoring cannot operate without verified on-disk artifacts.",
        trigger_condition="Configured artifact path or bundle file absent.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ARTIFACT_CHECKSUM_MISMATCH",
        stable_id="RC-ART-002",
        category="ARTIFACT",
        severity="CRITICAL",
        message="SHA-256 checksum verification failed for a packaged artifact.",
        description="Corrupted or tampered model/calibrator artifact detected; scoring blocked.",
        trigger_condition="Computed SHA-256 != recorded manifest digest.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ARTIFACT_SYNTHETIC_IN_PROD",
        stable_id="RC-ART-003",
        category="ARTIFACT",
        severity="CRITICAL",
        message="Synthetic non-production artifact rejected by production execution mode.",
        description="Artifacts flagged is_synthetic_non_production=True cannot issue operational decisions.",
        trigger_condition="Synthetic artifact supplied under non-synthetic runtime mode.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="ARTIFACT_UNAPPROVED_STATUS",
        stable_id="RC-ART-004",
        category="ARTIFACT",
        severity="CRITICAL",
        message="Artifact approval status is unapproved for production operation.",
        description="Registry or config status is PROPOSED/synthetic without Project Owner approval.",
        trigger_condition="approval_status != 'APPROVED_PRODUCTION' in production mode.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Policy (6.5)
    ReasonCodeEntry(
        code="POLICY_NOT_APPROVED",
        stable_id="RC-POL-001",
        category="POLICY",
        severity="CRITICAL",
        message="The required decision threshold policy or C4 target approval is not approved.",
        description="C4 remains OPEN or threshold policy lacks owner sign-off; failing closed to ABSTAIN.",
        trigger_condition="C4 unresolved or policy.approval_status != 'APPROVED'.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="POLICY_MISSING",
        stable_id="RC-POL-002",
        category="POLICY",
        severity="CRITICAL",
        message="No decision threshold policy is loaded.",
        description="Cannot classify calibrated probability into TRUST/CAUTION without threshold policy.",
        trigger_condition="ThresholdPolicyArtifact is None.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="POLICY_VERSION_MISMATCH",
        stable_id="RC-POL-003",
        category="POLICY",
        severity="CRITICAL",
        message="Threshold policy lineage disagrees with active target or calibration version.",
        description="Policy artifact must match exact target_version and calibration_version.",
        trigger_condition="policy.target_version != model.target_version or calibration mismatch.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="POLICY_INVALID_CONFIG",
        stable_id="RC-POL-004",
        category="POLICY",
        severity="CRITICAL",
        message="Threshold policy parameters or SHA-256 integrity are invalid.",
        description="Corrupted threshold ordering or checksum mismatch forces ABSTAIN.",
        trigger_condition="Invalid cutoff bounds, test-data tuning lineage, or bad policy digest.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    # Prediction & Evidence & Decisions & System (6.4, 6.6-6.11)
    ReasonCodeEntry(
        code="PREDICTION_NON_FINITE",
        stable_id="RC-PRD-001",
        category="PREDICTION",
        severity="CRITICAL",
        message="Model or calibrator produced a NaN or infinite prediction value.",
        description="Non-finite outputs are rejected and converted safely to ABSTAIN.",
        trigger_condition="not math.isfinite(p).",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="PREDICTION_OUT_OF_RANGE",
        stable_id="RC-PRD-002",
        category="PREDICTION",
        severity="CRITICAL",
        message="Prediction probability lies outside valid [0.0, 1.0] bounds.",
        description="Out-of-range probability violates probability semantics; aborted to ABSTAIN.",
        trigger_condition="p < 0.0 or p > 1.0.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="EVIDENCE_MISSING_REQUIRED",
        stable_id="RC-EVD-001",
        category="EVIDENCE",
        severity="ERROR",
        message="Mandatory runtime evidence items could not be constructed from validated features.",
        description="Scored decisions require traceable feature and metadata provenance.",
        trigger_condition="Required evidence item absent or invalid.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="DECISION_NO_ELEVATED_BUST_SIGNAL",
        stable_id="RC-DEC-001",
        category="DECISION",
        severity="INFO",
        message="Calibrated P(BUST) is below the approved CAUTION threshold.",
        description="No elevated bust signal identified under approved policy; does NOT guarantee safety.",
        trigger_condition="0.0 <= p_bust < policy.theta_caution under full checks.",
        expected_behavior="TRUST",
        requires_abstain=False,
    ),
    ReasonCodeEntry(
        code="DECISION_ELEVATED_BUST_SIGNAL",
        stable_id="RC-DEC-002",
        category="DECISION",
        severity="WARNING",
        message="Calibrated P(BUST) meets or exceeds the approved CAUTION threshold.",
        description="Elevated forecast bust signal under approved policy; not a weather/flood warning.",
        trigger_condition="p_bust >= policy.theta_caution under full checks.",
        expected_behavior="CAUTION",
        requires_abstain=False,
    ),
    ReasonCodeEntry(
        code="SYSTEM_UNEXPECTED_ERROR",
        stable_id="RC-SYS-001",
        category="SYSTEM",
        severity="CRITICAL",
        message="Unexpected internal runtime error safely intercepted by fail-closed handler.",
        description="Internal exception terminated scoring and triggered safe ABSTAIN without secret leak.",
        trigger_condition="Unhandled runtime exception inside evaluation boundary.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
    ReasonCodeEntry(
        code="SYSTEM_INVARIANT_VIOLATION",
        stable_id="RC-SYS-002",
        category="SYSTEM",
        severity="CRITICAL",
        message="Global response invariant check rejected an inconsistent response state.",
        description="Response failed global TRUST/CAUTION/ABSTAIN safety constraints before emission.",
        trigger_condition="Service-boundary invariant assertion failed.",
        expected_behavior="ABSTAIN",
        requires_abstain=True,
    ),
)


def build_default_reason_code_registry() -> ReasonCodeRegistry:
    registry = ReasonCodeRegistry()
    for entry in _CANONICAL_CODES:
        registry.register(entry)
    return registry


DEFAULT_REASON_CODE_REGISTRY = build_default_reason_code_registry()
