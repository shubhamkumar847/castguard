"""CASTGUARD Phase 6.2 — Authoritative Scientific & Operational Scope Validation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from backend.pipelines.contracts import (
    APPROVED_C1_PRODUCT,
    APPROVED_C1_YEARS,
    APPROVED_C2_LEAD_DAYS,
    APPROVED_C3_DOMAIN,
    APPROVED_C3_RESOLUTION_DEG,
    APPROVED_C3_VALID_CELLS,
    APPROVED_IMD_SHAPE,
)
from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest

SCOPE_VALIDATOR_VERSION = "6.2_scope_validator_v1"
TOTAL_LATTICE_CELLS = APPROVED_IMD_SHAPE[0] * APPROVED_IMD_SHAPE[1]


class SupportedScopeConfig(BaseModel):
    """Authoritative runtime scientific boundary matching C1, C2, C3 Option A."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    scope_version: str = SCOPE_VALIDATOR_VERSION
    approved_basins: tuple[str, ...] = (APPROVED_C3_DOMAIN,)
    approved_products: tuple[str, ...] = (APPROVED_C1_PRODUCT,)
    approved_product_versions: tuple[str, ...] = ("v1", "1.0")
    approved_variables: tuple[str, ...] = ("apcp_sfc",)
    min_lead_day: int = APPROVED_C2_LEAD_DAYS[0]
    max_lead_day: int = APPROVED_C2_LEAD_DAYS[1]
    approved_grid_resolution_deg: float = APPROVED_C3_RESOLUTION_DEG
    approved_ensemble_configs: tuple[str, ...] = ("5_member_c00_p01_p04",)
    approved_min_year: int = APPROVED_C1_YEARS[0]
    approved_max_year: int = APPROVED_C1_YEARS[1]
    enforce_c1_temporal_range: bool = True
    total_bounding_cells: int = TOTAL_LATTICE_CELLS
    approved_valid_cell_count: int = APPROVED_C3_VALID_CELLS


class ScopeValidationResult(BaseModel):
    """Structured result determining whether a request lies strictly inside supported MVP scope."""

    model_config = ConfigDict(extra="forbid")

    validator_version: str = SCOPE_VALIDATOR_VERSION
    in_scope: bool
    scope_checks: dict[str, bool] = Field(default_factory=dict)
    out_of_scope_details: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)


def validate_supported_scope(
    request: RuntimeEvaluationRequest,
    *,
    config: SupportedScopeConfig | None = None,
    approved_cell_ids: frozenset[int] | None = None,
) -> ScopeValidationResult:
    """Enforce C1/C2/C3 Option A operational boundaries without silent mapping or interpolation."""
    cfg = config or SupportedScopeConfig()
    checks: dict[str, bool] = {}
    details: list[str] = []
    codes: list[str] = []

    # 1. Basin
    checks["basin"] = request.basin_id in cfg.approved_basins
    if not checks["basin"]:
        details.append(f"Unsupported basin '{request.basin_id}'; only '{cfg.approved_basins}' supported.")
        codes.append("SCOPE_UNSUPPORTED_BASIN")

    # 2. Lattice coordinates & 129x135 bounding index
    lat_on_grid = (
        6.5 <= request.lat <= 38.5
        and abs((request.lat - 6.5) / APPROVED_C3_RESOLUTION_DEG - round((request.lat - 6.5) / APPROVED_C3_RESOLUTION_DEG))
        <= 1e-6
    )
    lon_on_grid = (
        66.5 <= request.lon <= 100.0
        and abs((request.lon - 66.5) / APPROVED_C3_RESOLUTION_DEG - round((request.lon - 66.5) / APPROVED_C3_RESOLUTION_DEG))
        <= 1e-6
    )
    cell_in_lattice = 0 <= request.cell_index < cfg.total_bounding_cells
    checks["lattice_cell"] = lat_on_grid and lon_on_grid and cell_in_lattice
    if not checks["lattice_cell"]:
        details.append(
            f"Cell ({request.cell_index}, lat={request.lat}, lon={request.lon}) outside 129x135 0.25-deg lattice."
        )
        codes.append("SCOPE_UNSUPPORTED_CELL")

    # 3. Valid Indian mainland 4,964-cell mask membership (distinct from bounding lattice)
    mask_ok = bool(request.in_valid_cell_mask)
    if approved_cell_ids is not None:
        mask_ok = mask_ok and (request.cell_index in approved_cell_ids)
    checks["valid_mainland_mask"] = mask_ok
    if not checks["valid_mainland_mask"]:
        details.append(
            f"Cell {request.cell_index} lies outside the approved 4,964-cell Indian mainland valid mask."
        )
        codes.append("SCOPE_OUTSIDE_VALID_MASK")

    # 4. Product & version
    checks["product"] = request.product in cfg.approved_products
    if not checks["product"]:
        details.append(f"Unsupported product '{request.product}'; only {cfg.approved_products} supported.")
        codes.append("SCOPE_UNSUPPORTED_PRODUCT")

    checks["product_version"] = request.product_version in cfg.approved_product_versions
    if not checks["product_version"]:
        details.append(f"Unsupported product_version '{request.product_version}'.")
        codes.append("SCOPE_UNSUPPORTED_VERSION")

    # 5. Forecast variable
    checks["variable"] = request.variable in cfg.approved_variables
    if not checks["variable"]:
        details.append(f"Unsupported variable '{request.variable}'; only {cfg.approved_variables} supported.")
        codes.append("SCOPE_UNSUPPORTED_VARIABLE")

    # 6. Lead horizon (Days 1-9 only)
    checks["lead_day"] = cfg.min_lead_day <= request.lead_day <= cfg.max_lead_day
    if not checks["lead_day"]:
        details.append(f"Lead day {request.lead_day} outside approved C2 Option A range [1, 9].")
        codes.append("SCOPE_UNSUPPORTED_LEAD")

    # 7. Grid resolution
    checks["grid_resolution"] = abs(request.grid_resolution_deg - cfg.approved_grid_resolution_deg) <= 1e-6
    if not checks["grid_resolution"]:
        details.append(f"Unsupported grid_resolution_deg={request.grid_resolution_deg}; only 0.25 supported.")
        codes.append("SCOPE_UNSUPPORTED_GRID")

    # 8. Ensemble configuration
    checks["ensemble_config"] = request.ensemble_config in cfg.approved_ensemble_configs
    if not checks["ensemble_config"]:
        details.append(f"Unsupported ensemble_config '{request.ensemble_config}'.")
        codes.append("SCOPE_UNSUPPORTED_ENSEMBLE")

    # 9. Temporal archive coverage (2000-2019 for C1 reforecast)
    if cfg.enforce_c1_temporal_range:
        yr = request.issue_time_utc.year
        checks["temporal_coverage"] = cfg.approved_min_year <= yr <= cfg.approved_max_year
        if not checks["temporal_coverage"]:
            details.append(
                f"Issue year {yr} outside approved C1 archive [{cfg.approved_min_year}, {cfg.approved_max_year}]."
            )
            codes.append("SCOPE_TEMPORAL_OUT_OF_RANGE")

    dedup_codes = list(dict.fromkeys(codes))
    return ScopeValidationResult(
        in_scope=len(dedup_codes) == 0,
        scope_checks=checks,
        out_of_scope_details=details,
        reason_codes=dedup_codes,
    )
