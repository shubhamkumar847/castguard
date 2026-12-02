"""Phase 0.5 — Spatial alignment verification between GEFSv12 0.25° and IMD 0.25° grids.

Verifies exact coordinate lattice alignment, latitude orientation reversal,
CRS/grid metadata, IMD mainland validity mask, edge/border missingness, and
cosine-latitude area weights across the overlapping India domain.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import eccodes
import netCDF4
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_time_alignment import (  # noqa: E402
    build_nonoverlapping_segments,
    compute_segment_field,
    load_grib2_values_map,
    read_grib2_step_metadata,
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _get_fill_value(var: Any, default: float = -999.0) -> float:
    """Resolve NetCDF missing sentinel from _FillValue -> missing_value -> default."""
    for attr in ("_FillValue", "missing_value"):
        if attr in var.ncattrs():
            val = var.getncattr(attr)
            return float(val.item() if hasattr(val, "item") else val)
    return float(default)


def load_imd_grid_and_mask(nc_path: Path) -> dict[str, Any]:
    """Load IMD lat/lon coordinates and mainland validity mask."""
    with netCDF4.Dataset(nc_path, "r") as ds:
        lon = np.asarray(ds.variables["LONGITUDE"][:], dtype=np.float64)
        lat = np.asarray(ds.variables["LATITUDE"][:], dtype=np.float64)
        rf_var = ds.variables["RAINFALL"]
        rf = rf_var[:]
        if np.ma.isMaskedArray(rf):
            mask = np.ma.getmaskarray(rf)
            data = np.asarray(rf.data, dtype=np.float32)
        else:
            data = np.asarray(rf, dtype=np.float32)
            fill_val = _get_fill_value(rf_var)
            mask = data == fill_val
        valid_mask_2d = ~mask[0]
        constant_mask = bool(np.all((~mask) == valid_mask_2d[None, :, :]))
        return {
            "lat": lat,
            "lon": lon,
            "valid_mask_2d": valid_mask_2d,
            "constant_mask_across_time": constant_mask,
            "conventions": str(ds.getncattr("Conventions")) if "Conventions" in ds.ncattrs() else None,
        }


def load_gefs_grid_metadata(grib_path: Path) -> dict[str, Any]:
    """Read grid coordinate arrays and CRS metadata from the first GRIB2 message."""
    with grib_path.open("rb") as fh:
        gid = eccodes.codes_grib_new_from_file(fh)
        if gid is None:
            raise ValueError(f"Empty GRIB2 file: {grib_path}")
        try:
            ni = int(eccodes.codes_get(gid, "Ni"))
            nj = int(eccodes.codes_get(gid, "Nj"))
            grid_type = str(eccodes.codes_get(gid, "gridType"))
            shape_of_earth = int(eccodes.codes_get(gid, "shapeOfTheEarth"))
            i_scans_pos = int(eccodes.codes_get(gid, "iScansPositively"))
            j_scans_pos = int(eccodes.codes_get(gid, "jScansPositively"))
            lat_first = float(eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees"))
            lat_last = float(eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees"))
            lon_first = float(eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees"))
            lon_last = float(eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees"))
            di = float(eccodes.codes_get(gid, "iDirectionIncrementInDegrees"))
            dj = float(eccodes.codes_get(gid, "jDirectionIncrementInDegrees"))
            distinct_lats = np.asarray(eccodes.codes_get_array(gid, "distinctLatitudes"), dtype=np.float64)
            distinct_lons = np.asarray(eccodes.codes_get_array(gid, "distinctLongitudes"), dtype=np.float64)
        finally:
            eccodes.codes_release(gid)

    return {
        "ni": ni,
        "nj": nj,
        "grid_type": grid_type,
        "shape_of_earth": shape_of_earth,
        "i_scans_positively": i_scans_pos,
        "j_scans_positively": j_scans_pos,
        "lat_first": lat_first,
        "lat_last": lat_last,
        "lon_first": lon_first,
        "lon_last": lon_last,
        "di_deg": di,
        "dj_deg": dj,
        "distinct_lats": distinct_lats,
        "distinct_lons": distinct_lons,
    }


def extract_aligned_india_subgrid(
    gefs_global_2d: np.ndarray,
    gefs_lats_desc: np.ndarray,
    gefs_lons_asc: np.ndarray,
    imd_lats_asc: np.ndarray,
    imd_lons_asc: np.ndarray,
    tol_deg: float = 1e-6,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Slice and re-orient a GEFSv12 0.25° global field to match IMD (S->N, W->E) lattice exactly."""
    if gefs_global_2d.ndim != 2:
        raise ValueError(f"Expected 2D GEFSv12 array, got shape {gefs_global_2d.shape}")
    if gefs_global_2d.shape != (gefs_lats_desc.size, gefs_lons_asc.size):
        raise ValueError(
            f"GEFSv12 array shape {gefs_global_2d.shape} does not match coordinate lengths "
            f"({gefs_lats_desc.size}, {gefs_lons_asc.size})"
        )
    if gefs_lats_desc.size < 2 or np.any(np.diff(gefs_lats_desc) >= 0):
        raise ValueError("Expected descending N->S GEFSv12 latitudes")
    if imd_lats_asc.size < 1 or gefs_lons_asc.size < 1 or imd_lons_asc.size < 1:
        raise ValueError("Coordinate arrays must be non-empty")
    if imd_lats_asc.size >= 2 and np.any(np.diff(imd_lats_asc) <= 0):
        raise ValueError("Expected ascending S->N IMD latitudes")

    # Locate matching coordinates within tol_deg
    lat_indices = []
    for target_lat in imd_lats_asc:
        diffs = np.abs(gefs_lats_desc - target_lat)
        idx = int(np.argmin(diffs))
        if diffs[idx] > tol_deg:
            raise ValueError(f"IMD latitude {target_lat} not found on GEFSv12 grid (min diff={diffs[idx]})")
        lat_indices.append(idx)

    lon_indices = []
    imd_lons_wrapped = imd_lons_asc % 360.0
    for target_lon, target_lon_360 in zip(imd_lons_asc, imd_lons_wrapped):
        diffs = np.abs(gefs_lons_asc - target_lon_360)
        idx = int(np.argmin(diffs))
        if diffs[idx] > tol_deg:
            raise ValueError(f"IMD longitude {target_lon} not found on GEFSv12 grid (min diff={diffs[idx]})")
        lon_indices.append(idx)

    lat_idx_arr = np.asarray(lat_indices, dtype=np.int64)
    lon_idx_arr = np.asarray(lon_indices, dtype=np.int64)
    aligned = gefs_global_2d[np.ix_(lat_idx_arr, lon_idx_arr)]

    max_lat_err = float(np.max(np.abs(gefs_lats_desc[lat_idx_arr] - imd_lats_asc)))
    max_lon_err = float(np.max(np.abs(gefs_lons_asc[lon_idx_arr] - imd_lons_wrapped)))
    meta = {
        "gefs_lat_indices_range": [int(lat_idx_arr.min()), int(lat_idx_arr.max())],
        "gefs_lon_indices_range": [int(lon_idx_arr.min()), int(lon_idx_arr.max())],
        "max_lat_coord_diff_deg": max_lat_err,
        "max_lon_coord_diff_deg": max_lon_err,
        "aligned_shape": list(aligned.shape),
    }
    return aligned, meta


def compute_cosine_weighted_mean(field_2d: np.ndarray, lats_1d: np.ndarray, valid_mask_2d: np.ndarray) -> float:
    """Compute Pai et al. (2014) cosine-latitude area-weighted mean over valid cells."""
    cos_w = np.cos(np.deg2rad(lats_1d))[:, None]
    weights = np.where(valid_mask_2d, cos_w, 0.0)
    w_sum = float(np.sum(weights))
    if w_sum <= 0.0:
        raise ValueError("Zero positive area weight over valid mask")
    return float(np.sum(np.where(valid_mask_2d, field_2d * weights, 0.0)) / w_sum)


def run_spatial_alignment_check(raw_dir: Path, report_out: Path) -> dict[str, Any]:
    """Run spatial grid compatibility and domain coverage analysis on real Phase 0 files."""
    imd_path = raw_dir / "imd_rainfall" / "ind2019_rfp25.nc"
    g025_path = raw_dir / "gefsv12_reforecast" / "Days_1-10__apcp_sfc_2019070900_c00.grib2"
    g050_path = raw_dir / "gefsv12_reforecast" / "Days_10-16__apcp_sfc_2019070900_c00.grib2"

    imd_info = load_imd_grid_and_mask(imd_path)
    g025_info = load_gefs_grid_metadata(g025_path)
    g050_info = load_gefs_grid_metadata(g050_path)

    # Check exact lattice alignment on a dummy field / real Lead-1 field
    dummy_global = np.zeros((g025_info["nj"], g025_info["ni"]), dtype=np.float64)
    _, align_meta = extract_aligned_india_subgrid(
        dummy_global,
        g025_info["distinct_lats"],
        g025_info["distinct_lons"],
        imd_info["lat"],
        imd_info["lon"],
    )

    valid_mask = imd_info["valid_mask_2d"]
    lats = imd_info["lat"]
    lons = imd_info["lon"]

    # Boundary / edge analysis of IMD mask
    top_row_valid = int(np.sum(valid_mask[-1, :]))  # 38.5N
    bot_row_valid = int(np.sum(valid_mask[0, :]))   # 6.5N
    left_col_valid = int(np.sum(valid_mask[:, 0]))  # 66.5E
    right_col_valid = int(np.sum(valid_mask[:, -1]))  # 100.0E

    # Diagnostic regional boxes to quantify mainland vs transboundary missingness
    # (Diagnostic regions only; NOT a selection of operational basin)
    lat_grid, lon_grid = np.meshgrid(lats, lons, indexing="ij")
    boxes = {
        "north_bengal_sikkim_bhutan_box_26_28N_88_90E": (lat_grid >= 26.0) & (lat_grid <= 28.0) & (lon_grid >= 88.0) & (lon_grid <= 90.0),
        "central_india_core_box_20_24N_76_82E": (lat_grid >= 20.0) & (lat_grid <= 24.0) & (lon_grid >= 76.0) & (lon_grid <= 82.0),
        "brahmaputra_region_box_24_30N_88_97E": (lat_grid >= 24.0) & (lat_grid <= 30.0) & (lon_grid >= 88.0) & (lon_grid <= 97.0),
    }
    box_stats = {}
    for name, bmask in boxes.items():
        tot = int(np.sum(bmask))
        val = int(np.sum(bmask & valid_mask))
        box_stats[name] = {
            "total_0p25_cells": tot,
            "imd_valid_cells": val,
            "imd_masked_cells": tot - val,
            "valid_fraction": float(val / tot) if tot else 0.0,
        }

    # Check 0.50 deg overlap count (every 2nd point on IMD grid)
    g050_lat_overlap = len(np.intersect1d(np.round(imd_info["lat"], 4), np.round(g050_info["distinct_lats"], 4)))
    g050_lon_overlap = len(np.intersect1d(np.round(imd_info["lon"], 4), np.round(g050_info["distinct_lons"], 4)))

    # Empirical Lead-1 comparison (2019070900 c00 vs IMD 2019-07-10) using 0.4 segments
    steps = read_grib2_step_metadata([g025_path])
    segs = build_nonoverlapping_segments(steps)
    vals_map = load_grib2_values_map([g025_path])
    f_lead1_global = np.zeros((g025_info["nj"], g025_info["ni"]), dtype=np.float64)
    for sk in [(3, 6), (6, 12), (12, 18), (18, 24), (24, 27)]:
        fld, _ = compute_segment_field(vals_map, segs[sk])
        f_lead1_global += fld
    f_lead1_india, _ = extract_aligned_india_subgrid(
        f_lead1_global,
        g025_info["distinct_lats"],
        g025_info["distinct_lons"],
        imd_info["lat"],
        imd_info["lon"],
    )

    with netCDF4.Dataset(imd_path, "r") as ds:
        tvar = ds.variables["TIME"]
        dates = [f"{d.year:04d}-{d.month:02d}-{d.day:02d}" for d in netCDF4.num2date(tvar[:], tvar.units)]
        t_idx = dates.index("2019-07-10")
        rf_slice = ds.variables["RAINFALL"][t_idx, :, :]
        imd_20190710 = np.asarray(rf_slice.data if np.ma.isMaskedArray(rf_slice) else rf_slice, dtype=np.float64)

    fcst_valid = f_lead1_india[valid_mask]
    obs_valid = imd_20190710[valid_mask]
    diff_valid = fcst_valid - obs_valid

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "imd_grid": {
            "shape_lat_lon": [int(lats.size), int(lons.size)],
            "lat_range_asc": [float(lats[0]), float(lats[-1])],
            "lon_range_asc": [float(lons[0]), float(lons[-1])],
            "step_deg": [0.25, 0.25],
            "conventions": imd_info["conventions"],
            "valid_mainland_cells": int(np.sum(valid_mask)),
            "masked_cells": int(np.sum(~valid_mask)),
            "valid_fraction": float(np.sum(valid_mask) / valid_mask.size),
            "constant_mask_across_2019": imd_info["constant_mask_across_time"],
            "perimeter_valid_counts": {
                "lat_6.5N": bot_row_valid,
                "lat_38.5N": top_row_valid,
                "lon_66.5E": left_col_valid,
                "lon_100.0E": right_col_valid,
            },
        },
        "gefsv12_0p25_grid": {
            "shape_lat_lon": [g025_info["nj"], g025_info["ni"]],
            "grid_type": g025_info["grid_type"],
            "shape_of_earth_code": g025_info["shape_of_earth"],
            "i_scans_positively": g025_info["i_scans_positively"],
            "j_scans_positively": g025_info["j_scans_positively"],
            "lat_range_desc": [g025_info["lat_first"], g025_info["lat_last"]],
            "lon_range_asc": [g025_info["lon_first"], g025_info["lon_last"]],
            "step_deg": [g025_info["dj_deg"], g025_info["di_deg"]],
        },
        "gefsv12_0p50_grid": {
            "shape_lat_lon": [g050_info["nj"], g050_info["ni"]],
            "step_deg": [g050_info["dj_deg"], g050_info["di_deg"]],
            "direct_overlap_with_imd_nodes": [g050_lat_overlap, g050_lon_overlap],
        },
        "exact_lattice_registration_0p25": align_meta,
        "regional_mask_diagnostics": box_stats,
        "empirical_lead1_comparison_2019070900_c00_vs_20190710": {
            "forecast_nan_in_valid_imd": int(np.sum(np.isnan(fcst_valid))),
            "obs_nan_in_valid_imd": int(np.sum(np.isnan(obs_valid))),
            "all_india_cosine_mean_fcst_mm": compute_cosine_weighted_mean(f_lead1_india, lats, valid_mask),
            "all_india_cosine_mean_obs_mm": compute_cosine_weighted_mean(imd_20190710, lats, valid_mask),
            "cellwise_mae_mm": float(np.mean(np.abs(diff_valid))),
            "cellwise_bias_fcst_minus_obs_mm": float(np.mean(diff_valid)),
            "cellwise_max_abs_err_mm": float(np.max(np.abs(diff_valid))),
        },
        "external_dependencies": {
            "basin_boundary_file_present": False,
            "required_for_basin_or_subbasin_aggregation": [
                "Authoritative basin/sub-basin polygon vector file (GeoJSON/Shapefile, e.g., CWC / India-WRIS or HydroBASINS) approved by project owner."
            ],
        },
    }
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    root = _repo_root()
    parser = argparse.ArgumentParser(description="Validate Phase 0 spatial alignment between GEFSv12 and IMD.")
    parser.add_argument("--raw-dir", type=Path, default=root / "data" / "raw" / "phase0_samples")
    parser.add_argument(
        "--report-out",
        type=Path,
        default=root / "data" / "reports" / "phase0" / "spatial_alignment_report.json",
    )
    args = parser.parse_args()
    report = run_spatial_alignment_check(args.raw_dir, args.report_out)

    reg = report["exact_lattice_registration_0p25"]
    emp = report["empirical_lead1_comparison_2019070900_c00_vs_20190710"]
    print(f"0.25deg lattice alignment: shape={reg['aligned_shape']}, "
          f"max_lat_err={reg['max_lat_coord_diff_deg']:.8f} deg, "
          f"max_lon_err={reg['max_lon_coord_diff_deg']:.8f} deg")
    print(f"IMD valid cells: {report['imd_grid']['valid_mainland_cells']} / "
          f"{report['imd_grid']['shape_lat_lon'][0] * report['imd_grid']['shape_lat_lon'][1]} "
          f"({report['imd_grid']['valid_fraction']*100:.2f}%)")
    print(f"Empirical Lead-1 (2019070900 c00 -> 2019-07-10): "
          f"All-India cosine mean fcst={emp['all_india_cosine_mean_fcst_mm']:.3f} mm vs "
          f"obs={emp['all_india_cosine_mean_obs_mm']:.3f} mm, cell MAE={emp['cellwise_mae_mm']:.3f} mm")
    print(f"Report written: {args.report_out}")


if __name__ == "__main__":
    main()
