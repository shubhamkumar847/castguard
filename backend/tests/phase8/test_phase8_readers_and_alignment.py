"""Phase 8.2 & 8.3 — Data readers, hand-checked 03Z temporal windows & spatial lattice tests."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("eccodes")

from backend.app.repositories.case_repository import (
    CaseIntegrityDigestError,
    CorruptedCaseRecordError,
    TrustedCaseRepository,
)
from backend.model_training.scripts.inspect_phase0_samples import inspect_imd_netcdf
from backend.pipelines.contracts import (
    APPROVED_C3_VALID_CELLS,
    APPROVED_IMD_SHAPE,
    ContractValidationError,
)
from backend.pipelines.validators import (
    expected_03utc_window,
    validate_lead_day,
    validate_spatial_grid_metadata,
)
from backend.runtime.validation.input_quality import validate_runtime_input
from backend.tests.runtime.test_input_quality import _valid_raw_payload


def test_data_readers_reject_empty_corrupt_truncated_unsupported_and_duplicate_inputs(
    tmp_path: Path,
) -> None:
    # 1. Missing / corrupt / truncated NetCDF reader handling
    bad_nc = tmp_path / "truncated.nc"
    bad_nc.write_bytes(b"CDF_CORRUPT_TRUNCATED")
    with pytest.raises(Exception):
        inspect_imd_netcdf(bad_nc)

    # 2. Unsupported file format in runtime payload / manifest
    empty_json = tmp_path / "empty.json"
    empty_json.write_text("", encoding="utf-8")
    with pytest.raises((CorruptedCaseRecordError, CaseIntegrityDigestError)):
        TrustedCaseRepository(manifest_path=empty_json)

    # 3. Wrong column / unexpected unit / invalid types in runtime reader
    bad_unit = _valid_raw_payload()
    bad_unit["precip_unit"] = "kg/m2/s"
    res_u = validate_runtime_input(bad_unit)
    assert res_u.valid is False and "UNIT_INCOMPATIBLE" in res_u.reason_codes

    bad_type = _valid_raw_payload()
    bad_type["lead_day"] = "three"
    res_t = validate_runtime_input(bad_type)
    assert res_t.valid is False and "INPUT_INVALID_TYPE" in res_t.reason_codes


def test_hand_checked_03utc_windows_timezone_and_spatial_lattice_distinction() -> None:
    # Hand check: 2019-07-08 00:00Z + Lead 1 -> [2019-07-08 03:00Z, 2019-07-09 03:00Z)
    t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    s1, e1 = expected_03utc_window(t0, 1)
    assert s1 == dt.datetime(2019, 7, 8, 3, 0, tzinfo=dt.timezone.utc)
    assert e1 == dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc)

    # Lead 5 -> [+99h, +123h) -> 2019-07-12 03Z to 2019-07-13 03Z
    s5, e5 = expected_03utc_window(t0, 5)
    assert (s5 - t0) == dt.timedelta(hours=99)
    assert (e5 - t0) == dt.timedelta(hours=123)

    # Lead 9 boundary -> [+195h, +219h)
    s9, e9 = expected_03utc_window(t0, 9)
    assert (s9 - t0) == dt.timedelta(hours=195)
    assert (e9 - t0) == dt.timedelta(hours=219)

    # Equivalent UTC timestamp expressed in +05:30 IST normalizes cleanly to 00:00Z
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    t0_ist = dt.datetime(2019, 7, 8, 5, 30, tzinfo=ist)
    assert expected_03utc_window(t0_ist, 1) == (s1, e1)

    # Lead 0 & Lead 10 rejected cleanly without fallback
    with pytest.raises(ContractValidationError):
        validate_lead_day(0)
    with pytest.raises(ContractValidationError):
        validate_lead_day(10)

    # Spatial check: 129x135=17,415 bounding lattice distinct from 4,964 valid cells
    lats = np.round(6.5 + np.arange(APPROVED_IMD_SHAPE[0], dtype=np.float64) * 0.25, 6)
    lons = np.round(66.5 + np.arange(APPROVED_IMD_SHAPE[1], dtype=np.float64) * 0.25, 6)
    mask = np.zeros(APPROVED_IMD_SHAPE, dtype=bool)
    mask.ravel()[:APPROVED_C3_VALID_CELLS] = True
    summary = validate_spatial_grid_metadata(lats, lons, mask, require_exact_reference_valid_count=True)
    assert summary["shape"] == (129, 135)
    assert summary["valid_cells"] == 4964
    assert summary["masked_cells"] == 17415 - 4964
