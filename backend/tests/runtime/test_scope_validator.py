"""Phase 6.2 — Comprehensive unit tests for operational scientific scope validation."""

from __future__ import annotations

import datetime as dt

from backend.runtime.validation.input_quality import validate_runtime_input
from backend.runtime.validation.scope_validator import validate_supported_scope
from backend.tests.runtime.test_input_quality import _valid_raw_payload


def test_supported_scope_valid_request() -> None:
    norm = validate_runtime_input(_valid_raw_payload()).normalized_request
    assert norm is not None
    res = validate_supported_scope(norm)
    assert res.in_scope is True
    assert res.reason_codes == []


def test_scope_validator_rejects_every_unsupported_dimension() -> None:
    base = validate_runtime_input(_valid_raw_payload()).normalized_request
    assert base is not None

    cases = [
        ({"basin_id": "brahmaputra_transboundary"}, "SCOPE_UNSUPPORTED_BASIN"),
        ({"product": "GEFS_operational_31"}, "SCOPE_UNSUPPORTED_PRODUCT"),
        ({"product_version": "v2.5"}, "SCOPE_UNSUPPORTED_VERSION"),
        ({"variable": "t2m_sfc"}, "SCOPE_UNSUPPORTED_VARIABLE"),
        ({"lead_day": 10}, "SCOPE_UNSUPPORTED_LEAD"),
        ({"lead_day": 0}, "SCOPE_UNSUPPORTED_LEAD"),
        ({"grid_resolution_deg": 0.50}, "SCOPE_UNSUPPORTED_GRID"),
        ({"ensemble_config": "31_member_operational"}, "SCOPE_UNSUPPORTED_ENSEMBLE"),
        ({"lat": 20.13}, "SCOPE_UNSUPPORTED_CELL"),
        ({"cell_index": 999999}, "SCOPE_UNSUPPORTED_CELL"),
        ({"in_valid_cell_mask": False}, "SCOPE_OUTSIDE_VALID_MASK"),
        ({"issue_time_utc": dt.datetime(2025, 7, 8, 0, 0, tzinfo=dt.timezone.utc)}, "SCOPE_TEMPORAL_OUT_OF_RANGE"),
    ]
    for updates, expected_code in cases:
        req = base.model_copy(update=updates)
        res = validate_supported_scope(req)
        assert res.in_scope is False
        assert expected_code in res.reason_codes, f"Expected {expected_code} for {updates}, got {res.reason_codes}"

    # Explicit approved_cell_ids distinction inside 129x135 bounding box
    mask_res = validate_supported_scope(base, approved_cell_ids=frozenset({100, 101}))
    assert mask_res.in_scope is False
    assert "SCOPE_OUTSIDE_VALID_MASK" in mask_res.reason_codes
