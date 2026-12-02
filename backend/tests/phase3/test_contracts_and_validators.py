"""Phase 3.1/3.2 tests — Directory layout, manifests, provenance, C1-C3 scope & DQ validators."""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_C3_VALID_CELLS,
    APPROVED_IMD_SHAPE,
    CausalForecastCellRecord,
    ContractValidationError,
    DataDirectoryLayout,
    DatasetManifest,
    ManifestEntry,
    NormalizedEventRecord,
    ProvenanceRecord,
    compute_config_digest,
)
from backend.pipelines.validators import (
    expected_03utc_window,
    validate_and_clamp_quantization_diff,
    validate_forecast_product_identity,
    validate_issue_time_causality,
    validate_lead_day,
    validate_spatial_grid_metadata,
    validate_temporal_matching,
)

UTC = dt.timezone.utc


def test_directory_layout_manifest_and_provenance_valid(tmp_path: Path) -> None:
    layout = DataDirectoryLayout(workspace_root=tmp_path)
    layout.ensure_directories()
    assert layout.raw_gefs_dir.is_dir()
    assert layout.raw_imd_dir.is_dir()
    assert layout.manifests_dir.is_dir()
    assert layout.processed_dir.is_dir()

    sha = hashlib.sha256(b"gefs-sample").hexdigest()
    entry = ManifestEntry(
        dataset="GEFSv12_reforecast",
        source_url="https://noaa-gefs-retrospective.s3.amazonaws.com/sample.grib2",
        local_rel_path="gefsv12_reforecast/sample.grib2",
        bytes=11,
        sha256=sha,
        init_utc="2019070800",
        member="c00",
    )
    manifest = DatasetManifest(entries=[entry])
    assert manifest.total_bytes == 11
    assert "phase3_manifest_v1" in manifest.to_json()

    prov = ProvenanceRecord(
        run_id="run_20261202_001",
        dataset_id="gefsv12_core_2019070800",
        source="s3://noaa-gefs-retrospective",
        version="v12.0",
        retrieval_utc=dt.datetime(2026, 12, 2, 12, 0, tzinfo=UTC),
        checksum_sha256=sha,
        processing_config_hash=compute_config_digest({"c1": "A", "c2": "A", "c3": "A"}),
        code_version="phase3-foundation",
        missingness_rate=0.0,
        quality_flags=[],
    )
    assert prov.c1_product == APPROVED_C1_PRODUCT

    header = NormalizedEventRecord(
        event_id="20190708T00Z__L01",
        issue_time_utc=dt.datetime(2019, 7, 8, 0, 0, tzinfo=UTC),
        lead_day=1,
        valid_window_start_utc=dt.datetime(2019, 7, 8, 3, 0, tzinfo=UTC),
        valid_window_end_utc=dt.datetime(2019, 7, 9, 3, 0, tzinfo=UTC),
        source_manifest_sha256=sha,
    )
    cell = CausalForecastCellRecord(
        event_id=header.event_id,
        cell_index=0,
        lat=26.5,
        lon=88.5,
        fcst_c00_mm=37.5,
        fcst_p01_mm=30.0,
        fcst_p02_mm=40.0,
        fcst_p03_mm=35.0,
        fcst_p04_mm=37.8,
    )
    assert cell.fcst_c00_mm == 37.5


def test_manifest_and_provenance_reject_invalid_traversal_duplicates_and_bad_sha() -> None:
    good_sha = "a" * 64
    with pytest.raises(ValidationError):
        ManifestEntry(
            dataset="GEFSv12_reforecast",
            source_url="https://example.org/file",
            local_rel_path="../escape.grib2",
            bytes=10,
            sha256=good_sha,
        )
    with pytest.raises(ValidationError):
        ManifestEntry(
            dataset="GEFSv12_reforecast",
            source_url="https://example.org/file",
            local_rel_path="a.grib2",
            bytes=10,
            sha256="not_a_sha256",
        )
    e1 = ManifestEntry(
        dataset="GEFSv12_reforecast",
        source_url="https://example.org/a",
        local_rel_path="dup.grib2",
        bytes=10,
        sha256=good_sha,
    )
    with pytest.raises(ValidationError):
        DatasetManifest(entries=[e1, e1])


def test_validate_forecast_product_ensemble_cycle_and_years() -> None:
    t0 = dt.datetime(2019, 7, 9, 0, 0, tzinfo=UTC)
    assert validate_forecast_product_identity(APPROVED_C1_PRODUCT, APPROVED_C1_MEMBERS, t0) == t0

    # Incorrect forecast product identity
    with pytest.raises(ContractValidationError, match="Unsupported forecast product"):
        validate_forecast_product_identity("GEFSv12_operational", APPROVED_C1_MEMBERS, t0)

    # Incorrect year outside C1 2000-2019
    with pytest.raises(ContractValidationError, match="outside approved C1"):
        validate_forecast_product_identity(APPROVED_C1_PRODUCT, APPROVED_C1_MEMBERS, dt.datetime(2020, 7, 9, 0, 0, tzinfo=UTC))

    # Non-00Z cycle
    with pytest.raises(ContractValidationError, match="non-00Z cycle"):
        validate_forecast_product_identity(APPROVED_C1_PRODUCT, APPROVED_C1_MEMBERS, dt.datetime(2019, 7, 9, 6, 0, tzinfo=UTC))

    # Incorrect ensemble sizes (11 Wednesday members / 31 operational / 4 missing member)
    wed_11 = ("c00", *[f"p{i:02d}" for i in range(1, 11)])
    with pytest.raises(ContractValidationError, match="Ensemble integrity"):
        validate_forecast_product_identity(APPROVED_C1_PRODUCT, wed_11, t0)
    with pytest.raises(ContractValidationError, match="Ensemble integrity"):
        validate_forecast_product_identity(APPROVED_C1_PRODUCT, ("c00", "p01", "p02", "p03"), t0)


def test_validate_lead_day_and_exact_03utc_matching() -> None:
    t0 = dt.datetime(2019, 7, 9, 0, 0, tzinfo=UTC)
    assert validate_lead_day(1) == 1
    assert validate_lead_day(9) == 9
    w_s, w_e = expected_03utc_window(t0, 1)
    assert (w_s, w_e) == validate_temporal_matching(t0, 1, w_s, w_e)

    # Invalid leads: 0 (non-causal) and 10 (beyond Day 9)
    with pytest.raises(ContractValidationError, match="NON_CAUSAL_PRE_ISSUE_WINDOW"):
        validate_lead_day(0)
    with pytest.raises(ContractValidationError, match="OUT_OF_SCOPE_HORIZON"):
        validate_lead_day(10)

    # Temporal mismatch (00Z-00Z shift rejected)
    with pytest.raises(ContractValidationError, match="Temporal mismatch"):
        validate_temporal_matching(
            t0,
            1,
            dt.datetime(2019, 7, 9, 0, 0, tzinfo=UTC),
            dt.datetime(2019, 7, 10, 0, 0, tzinfo=UTC),
        )


def test_spatial_grid_validator_and_quantization_bounds() -> None:
    lats = np.round(6.5 + np.arange(APPROVED_IMD_SHAPE[0]) * 0.25, 6)
    lons = np.round(66.5 + np.arange(APPROVED_IMD_SHAPE[1]) * 0.25, 6)
    mask = np.zeros(APPROVED_IMD_SHAPE, dtype=bool)
    mask.ravel()[:APPROVED_C3_VALID_CELLS] = True

    meta = validate_spatial_grid_metadata(lats, lons, mask, require_exact_reference_valid_count=True)
    assert meta["valid_cells"] == APPROVED_C3_VALID_CELLS

    # Spatial shape mismatch and coordinate offset mismatch
    with pytest.raises(ContractValidationError, match="Spatial shape mismatch"):
        validate_spatial_grid_metadata(lats[:-1], lons, mask)
    with pytest.raises(ContractValidationError, match="0.25-deg Indian mainland grid"):
        validate_spatial_grid_metadata(lats + 0.1, lons, mask)

    # Quantization clamp tolerance [-0.15, 0) ok; < -0.15 rejected; NaN rejected
    diff_ok = np.array([[-0.09, 1.5], [0.0, -0.15]])
    clamped, dq = validate_and_clamp_quantization_diff(diff_ok)
    assert np.all(clamped >= 0.0)
    assert dq.quantization_clamp_count == 2
    assert dq.min_preclamp_diff_mm == pytest.approx(-0.15)

    with pytest.raises(ContractValidationError, match="EXCESSIVE_NEGATIVE_ACCUMULATION"):
        validate_and_clamp_quantization_diff(np.array([[-0.20, 1.0]]))
    with pytest.raises(ContractValidationError, match="NaN"):
        validate_and_clamp_quantization_diff(np.array([[np.nan, 1.0]]))


def test_validate_issue_time_causality_rejects_future_and_target_leakage() -> None:
    t0 = dt.datetime(2019, 7, 9, 0, 0, tzinfo=UTC)
    validate_issue_time_causality(t0, {"apcp": t0, "prev_fcst": t0 - dt.timedelta(days=1)}, ["fcst_ens_mean_mm"])

    with pytest.raises(ContractValidationError, match="ISSUE_TIME_CAUSALITY_VIOLATION"):
        validate_issue_time_causality(t0, {"imd_day_d": t0 + dt.timedelta(hours=3)})

    with pytest.raises(ContractValidationError, match="ISSUE_TIME_CAUSALITY_LEAKAGE"):
        validate_issue_time_causality(t0, {"apcp": t0}, ["fcst_ens_mean_mm", "obs_imd_mm"])
