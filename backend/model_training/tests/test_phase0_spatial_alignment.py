"""Unit and integration tests for Phase 0.5 spatial alignment utilities and edge cases."""

from __future__ import annotations

import sys
from pathlib import Path

import netCDF4
import numpy as np
import pytest

pytest.importorskip("eccodes")

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from check_spatial_alignment import (  # noqa: E402
    compute_cosine_weighted_mean,
    extract_aligned_india_subgrid,
    load_imd_grid_and_mask,
    run_spatial_alignment_check,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "phase0_samples"


def test_extract_aligned_india_subgrid_flips_latitude_orientation() -> None:
    gefs_lats_desc = np.array([40.0, 38.5, 38.25, 6.5, 6.0])
    gefs_lons_asc = np.array([66.0, 66.5, 66.75, 100.0])
    global_field = gefs_lats_desc[:, None] * 1000.0 + gefs_lons_asc[None, :]

    imd_lats_asc = np.array([6.5, 38.25, 38.5])
    imd_lons_asc = np.array([66.5, 66.75, 100.0])

    aligned, meta = extract_aligned_india_subgrid(
        global_field, gefs_lats_desc, gefs_lons_asc, imd_lats_asc, imd_lons_asc
    )
    assert aligned.shape == (3, 3)
    assert meta["max_lat_coord_diff_deg"] == 0.0
    assert meta["max_lon_coord_diff_deg"] == 0.0
    assert aligned[0, 0] == pytest.approx(6.5 * 1000.0 + 66.5)
    assert aligned[-1, -1] == pytest.approx(38.5 * 1000.0 + 100.0)


def test_cosine_weighted_mean_respects_mask_and_latitude() -> None:
    lats = np.array([0.0, 60.0])  # cos(0)=1.0, cos(60)=0.5
    field = np.array([[10.0, 999.0], [4.0, 8.0]])
    mask = np.array([[True, False], [True, True]])
    assert compute_cosine_weighted_mean(field, lats, mask) == pytest.approx(8.0)


def test_extract_aligned_india_subgrid_error_branches_and_lon_wrapping() -> None:
    """Verify AUD-007 & AUD-015: coordinate mismatches, shape errors, and western lon wrapping."""
    gefs_lats = np.array([30.0, 20.0, 10.0])
    gefs_lons = np.array([70.0, 80.0, 350.0])
    fld = gefs_lats[:, None] * 100.0 + gefs_lons[None, :]

    # Wrong GEFS latitude order (ascending instead of descending)
    with pytest.raises(ValueError, match="descending N->S"):
        extract_aligned_india_subgrid(fld, np.array([10.0, 20.0, 30.0]), gefs_lons, np.array([10.0, 20.0]), np.array([70.0]))

    # Wrong IMD latitude order (descending)
    with pytest.raises(ValueError, match="ascending S->N"):
        extract_aligned_india_subgrid(fld, gefs_lats, gefs_lons, np.array([20.0, 10.0]), np.array([70.0]))

    # Mismatched 2D array shape
    with pytest.raises(ValueError, match="does not match coordinate lengths"):
        extract_aligned_india_subgrid(np.zeros((2, 2)), gefs_lats, gefs_lons, np.array([10.0, 20.0]), np.array([70.0]))

    # Unmatched coordinate outside tol_deg
    with pytest.raises(ValueError, match="IMD latitude 15.0 not found"):
        extract_aligned_india_subgrid(fld, gefs_lats, gefs_lons, np.array([10.0, 15.0]), np.array([70.0]))
    with pytest.raises(ValueError, match="IMD longitude 75.0 not found"):
        extract_aligned_india_subgrid(fld, gefs_lats, gefs_lons, np.array([10.0, 20.0]), np.array([75.0]))

    # Western longitude -10.0 wraps cleanly to 350.0 with 0.0 error (AUD-015 fix)
    aligned_west, meta_west = extract_aligned_india_subgrid(
        fld, gefs_lats, gefs_lons, np.array([20.0]), np.array([-10.0])
    )
    assert aligned_west[0, 0] == pytest.approx(20.0 * 100.0 + 350.0)
    assert meta_west["max_lon_coord_diff_deg"] == 0.0


def test_compute_cosine_weighted_mean_raises_on_empty_mask() -> None:
    with pytest.raises(ValueError, match="Zero positive area weight"):
        compute_cosine_weighted_mean(np.array([[1.0]]), np.array([20.0]), np.array([[False]]))


def test_load_imd_grid_and_mask_missing_value_fallback(tmp_path: Path) -> None:
    """Verify AUD-015 fallback when _FillValue is omitted and only missing_value exists."""
    nc_path = tmp_path / "imd_missing_val_only.nc"
    with netCDF4.Dataset(nc_path, "w", format="NETCDF3_CLASSIC") as ds:
        ds.createDimension("TIME", 2)
        ds.createDimension("LATITUDE", 2)
        ds.createDimension("LONGITUDE", 2)
        ds.createVariable("LATITUDE", "f8", ("LATITUDE",))[:] = [20.0, 20.25]
        ds.createVariable("LONGITUDE", "f8", ("LONGITUDE",))[:] = [80.0, 80.25]
        rf = ds.createVariable("RAINFALL", "f4", ("TIME", "LATITUDE", "LONGITUDE"))
        rf.missing_value = np.float32(-999.0)
        rf.set_auto_mask(False)
        rf[:] = np.array([[[1.0, -999.0], [2.0, 3.0]], [[4.0, -999.0], [5.0, 6.0]]], dtype=np.float32)

    res = load_imd_grid_and_mask(nc_path)
    assert res["constant_mask_across_time"] is True
    assert int(np.sum(res["valid_mask_2d"])) == 3


def test_run_spatial_alignment_check_on_real_samples(tmp_path: Path) -> None:
    if not (RAW_DIR / "imd_rainfall" / "ind2019_rfp25.nc").exists():
        pytest.skip("Real Phase 0 sample files not present")
    rep_out = tmp_path / "spatial_test.json"
    rep = run_spatial_alignment_check(RAW_DIR, rep_out)
    assert rep_out.exists()
    assert rep["imd_grid"]["valid_mainland_cells"] == 4964
    assert rep["imd_grid"]["constant_mask_across_2019"] is True
    assert rep["exact_lattice_registration_0p25"]["max_lat_coord_diff_deg"] == 0.0
    assert rep["exact_lattice_registration_0p25"]["max_lon_coord_diff_deg"] == 0.0
