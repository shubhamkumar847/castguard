"""Unit tests for Phase 0.3 data structure inspection failure, fallback, and real-sample behavior."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import netCDF4
import numpy as np
import pytest

pytest.importorskip("eccodes")

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from inspect_phase0_samples import (  # noqa: E402
    UnsupportedOrCorruptDataError,
    inspect_grib2_file,
    inspect_imd_netcdf,
    run_inspection,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "phase0_samples"


def test_inspect_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(UnsupportedOrCorruptDataError, match="does not exist"):
        inspect_grib2_file(tmp_path / "missing.grib2")


def test_inspect_rejects_unsupported_signature(tmp_path: Path) -> None:
    fake = tmp_path / "bad.grib2"
    fake.write_bytes(b"NOT_A_GRIB_FILE_1234567890")
    with pytest.raises(UnsupportedOrCorruptDataError, match="Unsupported or corrupt"):
        inspect_grib2_file(fake)


def test_inspect_rejects_missing_vars_netcdf(tmp_path: Path) -> None:
    empty_nc = tmp_path / "empty.nc"
    empty_nc.write_bytes(b"CDF\x01" + b"\x00" * 64)
    with pytest.raises(UnsupportedOrCorruptDataError, match="missing expected variables"):
        inspect_imd_netcdf(empty_nc)


def test_inspect_rejects_corrupt_netcdf(tmp_path: Path) -> None:
    fake_nc = tmp_path / "corrupt.nc"
    fake_nc.write_bytes(b"CDF\x01" + b"\xff" * 64)
    with pytest.raises(UnsupportedOrCorruptDataError, match="Failed to open NetCDF"):
        inspect_imd_netcdf(fake_nc)


def test_cli_exits_nonzero_on_missing_raw_dir(tmp_path: Path) -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "inspect_phase0_samples.py"),
            "--raw-dir",
            str(tmp_path / "nonexistent"),
            "--report-out",
            str(tmp_path / "out.json"),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0


def test_inspect_imd_netcdf_missing_value_fallback_without_fillvalue(tmp_path: Path) -> None:
    """Verify AUD-011 fallback when NetCDF defines missing_value without _FillValue."""
    nc_path = tmp_path / "fallback_missing.nc"
    with netCDF4.Dataset(nc_path, "w", format="NETCDF3_CLASSIC") as ds:
        ds.createDimension("TIME", 2)
        ds.createDimension("LATITUDE", 2)
        ds.createDimension("LONGITUDE", 2)
        tvar = ds.createVariable("TIME", "f8", ("TIME",))
        tvar.units = "days since 1900-12-31 00:00:00"
        tvar[:] = [43289.0, 43290.0]
        lat = ds.createVariable("LATITUDE", "f8", ("LATITUDE",))
        lat[:] = [20.0, 20.25]
        lon = ds.createVariable("LONGITUDE", "f8", ("LONGITUDE",))
        lon[:] = [80.0, 80.25]
        rf = ds.createVariable("RAINFALL", "f4", ("TIME", "LATITUDE", "LONGITUDE"))
        rf.units = "mm"
        rf.missing_value = np.float32(-999.0)
        rf.set_auto_mask(False)
        arr = np.array(
            [
                [[5.0, -999.0], [0.0, 12.5]],
                [[1.0, -999.0], [2.0, 3.0]],
            ],
            dtype=np.float32,
        )
        rf[:] = arr

    info = inspect_imd_netcdf(nc_path)
    assert info["data_quality"]["valid_cells"] == 6
    assert info["data_quality"]["masked_cells"] == 2
    assert info["data_quality"]["negative_count_in_valid"] == 0
    assert info["data_quality"]["valid_max_mm"] == pytest.approx(12.5)


def test_run_inspection_end_to_end_lightweight_copy(tmp_path: Path) -> None:
    src_nc = RAW_DIR / "imd_rainfall" / "ind2019_rfp25.nc"
    src_grib = RAW_DIR / "gefsv12_reforecast" / "Days_10-16__apcp_sfc_2019070900_c00.grib2"
    if not (src_nc.exists() and src_grib.exists()):
        pytest.skip("Real Phase 0 sample files not present")

    # Symlink/copy only 1 small (2.5 MB) GRIB2 and link/reference NetCDF without heavy copy
    raw_sub = tmp_path / "raw"
    (raw_sub / "imd_rainfall").mkdir(parents=True)
    (raw_sub / "gefsv12_reforecast").mkdir(parents=True)
    # Build minimal valid NetCDF reusing inspect_imd_netcdf test setup cleanly, plus real 2.5MB GRIB2
    shutil.copy2(src_grib, raw_sub / "gefsv12_reforecast" / src_grib.name)
    with netCDF4.Dataset(raw_sub / "imd_rainfall" / "ind2019_rfp25.nc", "w", format="NETCDF3_CLASSIC") as ds:
        ds.createDimension("TIME", 1)
        ds.createDimension("LATITUDE", 2)
        ds.createDimension("LONGITUDE", 2)
        tvar = ds.createVariable("TIME", "f8", ("TIME",))
        tvar.units = "days since 1900-12-31 00:00:00"
        tvar[:] = [43289.0]
        lat = ds.createVariable("LATITUDE", "f8", ("LATITUDE",))
        lat[:] = [20.0, 20.25]
        lon = ds.createVariable("LONGITUDE", "f8", ("LONGITUDE",))
        lon[:] = [80.0, 80.25]
        rf = ds.createVariable("RAINFALL", "f4", ("TIME", "LATITUDE", "LONGITUDE"), fill_value=np.float32(-999.0))
        rf[:] = np.array([[[2.0, -999.0], [0.0, 4.0]]], dtype=np.float32)

    out_json = tmp_path / "report.json"
    report = run_inspection(raw_sub, out_json)
    assert out_json.exists()
    assert report["gefsv12_file_count"] == 1
    assert report["gefsv12_samples"][0]["corrupt_messages"] == 0
