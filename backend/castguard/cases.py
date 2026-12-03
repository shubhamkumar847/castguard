"""Case loading and strict t0 validation for CASTGUARD synthetic replay."""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import CaseValidationError

REQUIRED_CASE_FIELDS = (
    "case_id",
    "issue_time",
    "valid_time",
    "variable",
    "location",
    "features",
    "forecast",
)
ALLOWED_FIXTURE_TYPE = "SYNTHETIC_REPLAY_ONLY"


def _is_valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _parse_iso_datetime(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise CaseValidationError(f"{field_name} must be a non-empty ISO date-time string")
    if "T" not in value and " " not in value:
        raise CaseValidationError(f"{field_name} must be a full ISO date-time string")
    normalized = f"{value[:-1]}+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise CaseValidationError(f"{field_name} is not a valid ISO date-time: {value!r}") from exc


def _validate_location(location: Any) -> None:
    if not isinstance(location, dict):
        raise CaseValidationError("location must be an object with numeric lat and lon")
    if "lat" not in location or "lon" not in location:
        raise CaseValidationError("location must contain lat and lon")
    lat = location["lat"]
    lon = location["lon"]
    if not _is_valid_number(lat) or not _is_valid_number(lon):
        raise CaseValidationError("location.lat and location.lon must be finite numbers")
    if not (-90.0 <= float(lat) <= 90.0):
        raise CaseValidationError("location.lat must be between -90 and 90")
    if not (-180.0 <= float(lon) <= 180.0):
        raise CaseValidationError("location.lon must be between -180 and 180")


def _validate_verification_t0(case: dict[str, Any]) -> None:
    if "verification" not in case or case["verification"] is None:
        return
    verification = case["verification"]
    if not isinstance(verification, dict):
        raise CaseValidationError("verification must be an object or null at t0")
    if verification.get("value") is not None:
        raise CaseValidationError("verification labels cannot enter t0 scoring")


def validate_case(case: Any) -> dict[str, Any]:
    """Validate a replay case dict against t0 schema and causality rules."""
    if not isinstance(case, dict):
        raise CaseValidationError("case must be a JSON object")

    missing = [field for field in REQUIRED_CASE_FIELDS if field not in case]
    if missing:
        raise CaseValidationError(f"missing case fields: {missing}")

    if case.get("fixture_type") != ALLOWED_FIXTURE_TYPE:
        raise CaseValidationError(
            f"fixture_type must be {ALLOWED_FIXTURE_TYPE!r} for the synthetic replay demo"
        )

    _validate_verification_t0(case)

    if not isinstance(case["case_id"], str) or not case["case_id"].strip():
        raise CaseValidationError("case_id must be a non-empty string")
    if not isinstance(case["variable"], str) or not case["variable"].strip():
        raise CaseValidationError("variable must be a non-empty string")

    _validate_location(case["location"])

    issue_dt = _parse_iso_datetime(case["issue_time"], "issue_time")
    valid_dt = _parse_iso_datetime(case["valid_time"], "valid_time")
    if (issue_dt.tzinfo is None) != (valid_dt.tzinfo is None):
        raise CaseValidationError("issue_time and valid_time must have consistent timezone awareness")
    if valid_dt < issue_dt:
        raise CaseValidationError("valid_time must not be earlier than issue_time")

    if not isinstance(case["features"], dict):
        raise CaseValidationError("features must be an object")
    if not isinstance(case["forecast"], dict):
        raise CaseValidationError("forecast must be an object")

    return case


def load_case(path: str | Path) -> dict[str, Any]:
    """Load and validate a single replay case JSON file."""
    file_path = Path(path)
    try:
        raw_text = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CaseValidationError(f"unable to read case file: {file_path}") from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise CaseValidationError(f"invalid JSON in case file: {file_path}") from exc

    return validate_case(data)


def load_cases(path: str | Path) -> dict[str, dict[str, Any]]:
    """Load and validate one or more replay cases from a file or directory."""
    target = Path(path)
    if target.is_dir():
        cases: dict[str, dict[str, Any]] = {}
        for file_path in sorted(target.glob("*.json")):
            case = load_case(file_path)
            case_id = case["case_id"]
            if case_id in cases:
                raise CaseValidationError(f"duplicate case_id {case_id!r} in {target}")
            cases[case_id] = case
        if not cases:
            raise CaseValidationError(f"no JSON case files found in {target}")
        return cases

    try:
        raw_text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise CaseValidationError(f"unable to read cases path: {target}") from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise CaseValidationError(f"invalid JSON in cases file: {target}") from exc

    if isinstance(data, list):
        cases = {}
        for item in data:
            case = validate_case(item)
            case_id = case["case_id"]
            if case_id in cases:
                raise CaseValidationError(f"duplicate case_id {case_id!r} in {target}")
            cases[case_id] = case
        if not cases:
            raise CaseValidationError(f"case list is empty in {target}")
        return cases

    case = validate_case(data)
    return {case["case_id"]: case}
