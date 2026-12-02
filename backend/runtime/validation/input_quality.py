"""CASTGUARD Phase 6.1 — Runtime Input Quality Validation Layer."""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.phase4_features.feature_schema import AUTHORITATIVE_FEATURE_SCHEMA, FEATURE_SCHEMA_VERSION
from backend.phase4_features.leakage_guard import assert_no_nested_leakage
from backend.pipelines.contracts import (
    APPROVED_C1_CYCLE_UTC,
    APPROVED_C1_MEMBERS,
    APPROVED_C3_RESOLUTION_DEG,
    APPROVED_IMD_SHAPE,
    ContractValidationError,
)
from backend.pipelines.validators import (
    FORBIDDEN_FUTURE_OR_TARGET_FIELDS,
    expected_03utc_window,
    validate_temporal_matching,
)
from backend.runtime.contracts.runtime_request import RuntimeEvaluationRequest

INPUT_QUALITY_VERSION = "6.1_input_quality_v1"

REQUIRED_INPUT_FIELDS: tuple[str, ...] = (
    "product",
    "product_version",
    "variable",
    "issue_time_utc",
    "feature_available_utc",
    "lead_day",
    "basin_id",
    "member_precip_mm",
    "precip_unit",
    "lead_unit",
    "coord_unit",
    "feature_schema_version",
)

SUPPORTED_PRECIP_UNITS = {"mm/day": 1.0, "mm/24h": 1.0}
SUPPORTED_LEAD_UNITS = {"day": 1}
SUPPORTED_COORD_UNITS = {"deg", "degrees_north_east"}
APPROVED_MODEL_INPUT_NAMES: tuple[str, ...] = tuple(
    f.name for f in AUTHORITATIVE_FEATURE_SCHEMA.features if f.role == "model_input"
)


class InputValidationResult(BaseModel):
    """Structured diagnostic result of Phase 6.1 runtime input validation."""

    model_config = ConfigDict(extra="forbid")

    validator_version: str = INPUT_QUALITY_VERSION
    valid: bool
    validation_status: str
    missing_fields: list[str] = Field(default_factory=list)
    invalid_fields: list[str] = Field(default_factory=list)
    unit_errors: list[str] = Field(default_factory=list)
    timestamp_errors: list[str] = Field(default_factory=list)
    ensemble_errors: list[str] = Field(default_factory=list)
    missingness_summary: dict[str, Any] = Field(default_factory=dict)
    reason_codes: list[str] = Field(default_factory=list)
    validation_warnings: list[str] = Field(default_factory=list)
    normalized_request: RuntimeEvaluationRequest | None = None


def _parse_utc_timestamp(raw: Any, field_name: str, timestamp_errors: list[str], reason_codes: list[str]) -> dt.datetime | None:
    if raw is None:
        return None
    if isinstance(raw, dt.datetime):
        parsed = raw
    elif isinstance(raw, str):
        text = raw.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = dt.datetime.fromisoformat(text)
        except ValueError:
            timestamp_errors.append(f"{field_name}: unparseable ISO-8601 datetime '{raw}'.")
            reason_codes.append("TIMESTAMP_INVALID")
            return None
    else:
        timestamp_errors.append(f"{field_name}: expected datetime or ISO string, got {type(raw).__name__}.")
        reason_codes.append("TIMESTAMP_INVALID")
        return None

    if parsed.tzinfo is None:
        timestamp_errors.append(f"{field_name}: naive datetime rejected; explicit UTC timezone required.")
        reason_codes.append("TIMESTAMP_INVALID")
        return None
    return parsed.astimezone(dt.timezone.utc)


def _derive_cell_index(lat: float, lon: float) -> int:
    n_lons = APPROVED_IMD_SHAPE[1]
    row = int(round((lat - 6.5) / APPROVED_C3_RESOLUTION_DEG))
    col = int(round((lon - 66.5) / APPROVED_C3_RESOLUTION_DEG))
    return row * n_lons + col


def validate_runtime_input(raw_payload: Mapping[str, Any] | RuntimeEvaluationRequest) -> InputValidationResult:
    """Validate incoming forecast evaluation request strictly without unsafe coercion or imputation."""
    raw: dict[str, Any] = (
        raw_payload.model_dump() if isinstance(raw_payload, RuntimeEvaluationRequest) else dict(raw_payload)
    )

    missing_fields: list[str] = []
    invalid_fields: list[str] = []
    unit_errors: list[str] = []
    timestamp_errors: list[str] = []
    ensemble_errors: list[str] = []
    reason_codes: list[str] = []
    warnings: list[str] = []

    # 1. Leakage/forbidden future keys check on top-level & extra metadata
    top_bad = sorted(k for k in raw if k in FORBIDDEN_FUTURE_OR_TARGET_FIELDS)
    if top_bad:
        timestamp_errors.append(f"forbidden_future_fields: {top_bad}")
        reason_codes.append("TIMESTAMP_FUTURE_LEAKAGE")

    try:
        assert_no_nested_leakage(raw)
    except ContractValidationError as exc:
        timestamp_errors.append(str(exc))
        reason_codes.append("TIMESTAMP_FUTURE_LEAKAGE")

    # 2. Required field presence & non-null checks
    for req_key in REQUIRED_INPUT_FIELDS:
        if req_key not in raw:
            missing_fields.append(req_key)
            reason_codes.append("INPUT_MISSING_REQUIRED")
        elif raw[req_key] is None:
            invalid_fields.append(f"{req_key}: null value not permitted")
            reason_codes.append("INPUT_NULL_VALUE")

    # Spatial identifier requirement: either cell_index OR (lat and lon)
    has_cell = raw.get("cell_index") is not None
    has_lat_lon = raw.get("lat") is not None and raw.get("lon") is not None
    if not has_cell and not has_lat_lon:
        if "cell_index" not in raw and ("lat" not in raw or "lon" not in raw):
            missing_fields.append("cell_index|lat,lon")
            reason_codes.append("INPUT_MISSING_REQUIRED")
        else:
            invalid_fields.append("cell_index|lat,lon: null spatial coordinate")
            reason_codes.append("INPUT_NULL_VALUE")

    # Reject duplicate timestamps if supplied in metadata list
    if isinstance(raw.get("timestamps_seen"), list):
        seen_list = [str(x) for x in raw["timestamps_seen"]]
        if len(seen_list) != len(set(seen_list)):
            timestamp_errors.append("timestamps_seen contains duplicate timestamps.")
            reason_codes.append("TIMESTAMP_DUPLICATE_OR_CONTRADICTORY")

    # 3. Units checks
    precip_unit = raw.get("precip_unit")
    if isinstance(precip_unit, str) and precip_unit not in SUPPORTED_PRECIP_UNITS:
        unit_errors.append(f"precip_unit: unsupported unit '{precip_unit}', expected one of {sorted(SUPPORTED_PRECIP_UNITS)}.")
        reason_codes.append("UNIT_INCOMPATIBLE")
    elif precip_unit is not None and not isinstance(precip_unit, str):
        unit_errors.append("precip_unit must be a string.")
        reason_codes.append("UNIT_INCOMPATIBLE")

    lead_unit = raw.get("lead_unit")
    if isinstance(lead_unit, str) and lead_unit not in SUPPORTED_LEAD_UNITS:
        unit_errors.append(f"lead_unit: unsupported unit '{lead_unit}', expected 'day'.")
        reason_codes.append("UNIT_INCOMPATIBLE")

    coord_unit = raw.get("coord_unit")
    if isinstance(coord_unit, str) and coord_unit not in SUPPORTED_COORD_UNITS:
        unit_errors.append(f"coord_unit: unsupported unit '{coord_unit}', expected 'deg'.")
        reason_codes.append("UNIT_INCOMPATIBLE")

    # 4. Schema version check (if mismatch present at input level)
    schema_ver = raw.get("feature_schema_version")
    if isinstance(schema_ver, str) and schema_ver != FEATURE_SCHEMA_VERSION:
        invalid_fields.append(f"feature_schema_version: expected '{FEATURE_SCHEMA_VERSION}', got '{schema_ver}'.")
        reason_codes.append("SCHEMA_MISMATCH")

    # 5. Timestamp parsing, causality & window consistency
    issue_ts = _parse_utc_timestamp(raw.get("issue_time_utc"), "issue_time_utc", timestamp_errors, reason_codes)
    avail_ts = _parse_utc_timestamp(raw.get("feature_available_utc"), "feature_available_utc", timestamp_errors, reason_codes)
    win_start = _parse_utc_timestamp(raw.get("valid_window_start_utc"), "valid_window_start_utc", timestamp_errors, reason_codes)
    win_end = _parse_utc_timestamp(raw.get("valid_window_end_utc"), "valid_window_end_utc", timestamp_errors, reason_codes)
    prior_ts = _parse_utc_timestamp(raw.get("prior_cycle_issue_time_utc"), "prior_cycle_issue_time_utc", timestamp_errors, reason_codes)

    if issue_ts is not None:
        if issue_ts.hour != APPROVED_C1_CYCLE_UTC or issue_ts.minute != 0 or issue_ts.second != 0:
            timestamp_errors.append(f"issue_time_utc '{issue_ts.isoformat()}' is not 00:00:00 UTC.")
            reason_codes.append("TIMESTAMP_MISMATCH")
        if avail_ts is not None and avail_ts > issue_ts:
            timestamp_errors.append(
                f"feature_available_utc '{avail_ts.isoformat()}' exceeds issue_time_utc '{issue_ts.isoformat()}'."
            )
            reason_codes.append("TIMESTAMP_FUTURE_LEAKAGE")
        if prior_ts is not None and prior_ts >= issue_ts:
            timestamp_errors.append("prior_cycle_issue_time_utc must strictly precede issue_time_utc.")
            reason_codes.append("TIMESTAMP_FUTURE_LEAKAGE")

    # Extra metadata keys leakage check
    extra_keys = raw.get("extra_metadata_keys") or []
    if isinstance(extra_keys, list):
        bad_extra = [k for k in extra_keys if str(k) in FORBIDDEN_FUTURE_OR_TARGET_FIELDS]
        if bad_extra:
            timestamp_errors.append(f"extra_metadata_keys contains forbidden leakage keys: {bad_extra}")
            reason_codes.append("TIMESTAMP_FUTURE_LEAKAGE")

    # 6. Numeric type & finiteness checks (lead_day, lat, lon, cell_index, grid_resolution_deg)
    lead_raw = raw.get("lead_day")
    lead_val: int | None = None
    if lead_raw is not None:
        if isinstance(lead_raw, bool) or not isinstance(lead_raw, int):
            invalid_fields.append(f"lead_day: expected int, got {type(lead_raw).__name__}.")
            reason_codes.append("INPUT_INVALID_TYPE")
        else:
            lead_val = lead_raw

    if (win_start is None) ^ (win_end is None):
        timestamp_errors.append("Both valid_window_start_utc and valid_window_end_utc must be supplied together.")
        reason_codes.append("TIMESTAMP_DUPLICATE_OR_CONTRADICTORY")
    elif win_start is not None and win_end is not None:
        if win_end <= win_start:
            timestamp_errors.append("valid_window_end_utc must exceed valid_window_start_utc.")
            reason_codes.append("TIMESTAMP_DUPLICATE_OR_CONTRADICTORY")
        elif issue_ts is not None and lead_val is not None and 1 <= lead_val <= 9 and issue_ts.hour == 0:
            try:
                validate_temporal_matching(issue_ts, lead_val, win_start, win_end)
            except ContractValidationError as exc:
                timestamp_errors.append(str(exc))
                reason_codes.append("TIMESTAMP_MISMATCH")

    # Coordinates & cell_index parsing
    lat_val: float | None = None
    lon_val: float | None = None
    cell_val: int | None = None
    if raw.get("lat") is not None:
        try:
            lv = float(raw["lat"])
            if not math.isfinite(lv):
                invalid_fields.append("lat: non-finite float")
                reason_codes.append("INPUT_NON_FINITE")
            else:
                lat_val = lv
        except (TypeError, ValueError):
            invalid_fields.append("lat: expected numeric coordinate")
            reason_codes.append("INPUT_INVALID_TYPE")
    if raw.get("lon") is not None:
        try:
            lnv = float(raw["lon"])
            if not math.isfinite(lnv):
                invalid_fields.append("lon: non-finite float")
                reason_codes.append("INPUT_NON_FINITE")
            else:
                lon_val = lnv
        except (TypeError, ValueError):
            invalid_fields.append("lon: expected numeric coordinate")
            reason_codes.append("INPUT_INVALID_TYPE")
    if raw.get("cell_index") is not None:
        c_raw = raw["cell_index"]
        if isinstance(c_raw, bool) or not isinstance(c_raw, int):
            invalid_fields.append("cell_index: expected integer")
            reason_codes.append("INPUT_INVALID_TYPE")
        else:
            cell_val = c_raw

    # Infer missing pair deterministically if on 0.25-deg lattice & one form omitted
    if cell_val is None and lat_val is not None and lon_val is not None:
        cell_val = _derive_cell_index(lat_val, lon_val)
    elif (lat_val is None or lon_val is None) and cell_val is not None and cell_val >= 0:
        row, col = divmod(cell_val, APPROVED_IMD_SHAPE[1])
        lat_val = round(6.5 + row * APPROVED_C3_RESOLUTION_DEG, 4)
        lon_val = round(66.5 + col * APPROVED_C3_RESOLUTION_DEG, 4)

    grid_res = raw.get("grid_resolution_deg", 0.25)
    try:
        grid_res_f = float(grid_res)
        if not math.isfinite(grid_res_f):
            invalid_fields.append("grid_resolution_deg: non-finite")
            reason_codes.append("INPUT_NON_FINITE")
    except (TypeError, ValueError):
        invalid_fields.append("grid_resolution_deg: expected float")
        reason_codes.append("INPUT_INVALID_TYPE")
        grid_res_f = 0.25

    # 7. Ensemble member integrity validation
    normalized_members: dict[str, float] = {}
    members_raw = raw.get("member_precip_mm")
    if isinstance(members_raw, list):
        # Optional list-of-dicts format catches duplicate member IDs explicitly
        seen_members: set[str] = set()
        for item in members_raw:
            if not isinstance(item, Mapping) or "member_id" not in item or "value" not in item:
                ensemble_errors.append("Ensemble list entry must contain member_id and value.")
                reason_codes.append("INPUT_INVALID_TYPE")
                continue
            mid = str(item["member_id"]).strip()
            if mid in seen_members:
                ensemble_errors.append(f"Duplicate ensemble member '{mid}'.")
                reason_codes.append("ENSEMBLE_DUPLICATE_MEMBERS")
                continue
            seen_members.add(mid)
            members_raw_dict_item = item["value"]
            if members_raw_dict_item is None:
                ensemble_errors.append(f"Member '{mid}' has null precipitation value.")
                reason_codes.append("INPUT_NULL_VALUE")
            else:
                try:
                    fv = float(members_raw_dict_item)
                    if not math.isfinite(fv) or fv < 0.0:
                        ensemble_errors.append(f"Member '{mid}' non-finite or < 0.0 mm ({fv}).")
                        reason_codes.append("INPUT_NON_FINITE")
                    else:
                        normalized_members[mid] = fv
                except (TypeError, ValueError):
                    ensemble_errors.append(f"Member '{mid}' invalid numeric type.")
                    reason_codes.append("INPUT_INVALID_TYPE")
    elif isinstance(members_raw, Mapping):
        for k, v in members_raw.items():
            mid = str(k).strip()
            if mid in normalized_members:
                ensemble_errors.append(f"Duplicate ensemble member '{mid}'.")
                reason_codes.append("ENSEMBLE_DUPLICATE_MEMBERS")
                continue
            if v is None:
                ensemble_errors.append(f"Member '{mid}' has null value.")
                reason_codes.append("INPUT_NULL_VALUE")
            else:
                try:
                    fv = float(v)
                    if not math.isfinite(fv) or fv < 0.0:
                        ensemble_errors.append(f"Member '{mid}' non-finite or < 0.0 mm ({fv}).")
                        reason_codes.append("INPUT_NON_FINITE")
                    else:
                        normalized_members[mid] = fv
                except (TypeError, ValueError):
                    ensemble_errors.append(f"Member '{mid}' invalid numeric type.")
                    reason_codes.append("INPUT_INVALID_TYPE")
    elif members_raw is not None:
        ensemble_errors.append(f"member_precip_mm must be mapping or record list, got {type(members_raw).__name__}.")
        reason_codes.append("INPUT_INVALID_TYPE")

    if members_raw is not None and not any(rc == "INPUT_INVALID_TYPE" for rc in reason_codes if members_raw is None):
        present_keys = set(normalized_members.keys())
        # Also include keys whose values failed numeric checks if Mapping
        if isinstance(members_raw, Mapping):
            all_keys = {str(k).strip() for k in members_raw.keys()}
        else:
            all_keys = present_keys
        expected_set = set(APPROVED_C1_MEMBERS)
        missing_m = sorted(expected_set - all_keys)
        unexpected_m = sorted(all_keys - expected_set)
        if missing_m:
            ensemble_errors.append(f"Missing approved C1 members: {missing_m}")
            reason_codes.append("ENSEMBLE_MISSING_MEMBERS")
        if unexpected_m:
            ensemble_errors.append(f"Unexpected non-C1 members: {unexpected_m}")
            reason_codes.append("ENSEMBLE_UNEXPECTED_MEMBERS")

    # 8. Precomputed features validation (if supplied, must be complete & finite without silent imputation)
    precomp = raw.get("precomputed_features")
    precomp_missing_cnt = 0
    if precomp is not None:
        if not isinstance(precomp, Mapping):
            invalid_fields.append("precomputed_features: expected mapping")
            reason_codes.append("INPUT_INVALID_TYPE")
        else:
            for fn in APPROVED_MODEL_INPUT_NAMES:
                if fn not in precomp or precomp[fn] is None:
                    precomp_missing_cnt += 1
                    invalid_fields.append(f"precomputed_features.{fn}: missing or null required feature")
                    reason_codes.append("INPUT_INCOMPLETE_FEATURES")
                elif isinstance(precomp[fn], (int, float)) and not isinstance(precomp[fn], bool):
                    if not math.isfinite(float(precomp[fn])):
                        invalid_fields.append(f"precomputed_features.{fn}: non-finite")
                        reason_codes.append("INPUT_NON_FINITE")

    dedup_codes = list(dict.fromkeys(reason_codes))
    is_valid = len(dedup_codes) == 0

    missingness_summary = {
        "required_missing_count": len(missing_fields),
        "invalid_or_null_count": len(invalid_fields),
        "ensemble_valid_member_count": len([m for m in normalized_members if m in APPROVED_C1_MEMBERS]),
        "ensemble_expected_member_count": len(APPROVED_C1_MEMBERS),
        "precomputed_missing_model_input_count": precomp_missing_cnt,
        "prior_cycle_present": prior_ts is not None and raw.get("prior_cycle_member_precip_mm") is not None,
    }
    if not missingness_summary["prior_cycle_present"]:
        warnings.append("OPTIONAL_PRIOR_CYCLE_ABSENT: cycle stability features evaluated cleanly as null/unavailable.")

    normalized_req: RuntimeEvaluationRequest | None = None
    if is_valid:
        assert issue_ts is not None and avail_ts is not None and lead_val is not None
        assert cell_val is not None and lat_val is not None and lon_val is not None
        # Deterministic valid window fill ONLY when not conflicting; else exact check already passed
        if win_start is None and win_end is None and 1 <= lead_val <= 9:
            exp_start, exp_end = expected_03utc_window(issue_ts, lead_val)
            win_start, win_end = exp_start, exp_end

        normalized_req = RuntimeEvaluationRequest(
            request_id=str(raw["request_id"]) if raw.get("request_id") is not None else None,
            product=str(raw["product"]),
            product_version=str(raw["product_version"]),
            variable=str(raw["variable"]),
            issue_time_utc=issue_ts,
            valid_window_start_utc=win_start,
            valid_window_end_utc=win_end,
            feature_available_utc=avail_ts,
            lead_day=lead_val,
            lead_unit=str(raw["lead_unit"]),
            basin_id=str(raw["basin_id"]),
            cell_index=cell_val,
            lat=lat_val,
            lon=lon_val,
            grid_resolution_deg=grid_res_f,
            coord_unit=str(raw["coord_unit"]),
            in_valid_cell_mask=bool(raw.get("in_valid_cell_mask", True)),
            ensemble_config=str(raw.get("ensemble_config", "5_member_c00_p01_p04")),
            member_precip_mm=normalized_members,
            precip_unit=str(raw["precip_unit"]),
            feature_schema_version=str(raw["feature_schema_version"]),
            precomputed_features=dict(precomp) if isinstance(precomp, Mapping) else None,
            extra_metadata_keys=[str(k) for k in extra_keys] if isinstance(extra_keys, list) else [],
            prior_cycle_issue_time_utc=prior_ts,
            prior_cycle_member_precip_mm=raw.get("prior_cycle_member_precip_mm"),
            runtime_mode=str(raw.get("runtime_mode", "production")),
        )

    return InputValidationResult(
        valid=is_valid,
        validation_status="VALID" if is_valid else "FAILED_ABSTAIN_REQUIRED",
        missing_fields=missing_fields,
        invalid_fields=invalid_fields,
        unit_errors=unit_errors,
        timestamp_errors=timestamp_errors,
        ensemble_errors=ensemble_errors,
        missingness_summary=missingness_summary,
        reason_codes=dedup_codes,
        validation_warnings=warnings,
        normalized_request=normalized_req,
    )
