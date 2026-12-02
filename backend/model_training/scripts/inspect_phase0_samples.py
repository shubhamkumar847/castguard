"""Phase 0.3 — Reproducible data structure inspection for GEFSv12 GRIB2 and IMD NetCDF samples.

Reads the real Phase 0 sample files under ``data/raw/phase0_samples`` and emits a
structured JSON audit report summarizing schemas, coordinate grids, units,
missingness, GRIB2 step/accumulation conventions, ensemble metadata, and
data-integrity checks. Fails explicitly on missing, corrupt, or unsupported files.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

import eccodes
import netCDF4
import numpy as np


class UnsupportedOrCorruptDataError(RuntimeError):
    """Raised when an input sample is missing, corrupt, or in an unsupported format."""


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _validate_magic_header(path: Path, expected_prefixes: tuple[bytes, ...]) -> None:
    if not path.is_file():
        raise UnsupportedOrCorruptDataError(f"Sample file does not exist: {path}")
    size = path.stat().st_size
    if size < 16:
        raise UnsupportedOrCorruptDataError(f"Sample file is truncated ({size} bytes): {path}")
    with path.open("rb") as fh:
        head = fh.read(8)
    if not any(head.startswith(prefix) for prefix in expected_prefixes):
        raise UnsupportedOrCorruptDataError(
            f"Unsupported or corrupt file signature {head!r} in {path}; expected one of {expected_prefixes!r}"
        )


def _get_fill_value(var: Any, default: float = -999.0) -> float:
    """Resolve NetCDF missing/fill sentinel from _FillValue -> missing_value -> default."""
    for attr in ("_FillValue", "missing_value"):
        if attr in var.ncattrs():
            val = var.getncattr(attr)
            return float(val.item() if hasattr(val, "item") else val)
    return float(default)


def inspect_imd_netcdf(path: Path) -> dict[str, Any]:
    """Inspect an IMD daily gridded rainfall NetCDF file."""
    _validate_magic_header(path, (b"CDF\x01", b"CDF\x02", b"\x89HDF\r\n\x1a\n"))
    try:
        ds = netCDF4.Dataset(path, "r")
    except Exception as exc:
        raise UnsupportedOrCorruptDataError(f"Failed to open NetCDF file {path}: {exc}") from exc

    with ds:
        required_vars = {"LONGITUDE", "LATITUDE", "TIME", "RAINFALL"}
        missing_vars = sorted(required_vars - set(ds.variables.keys()))
        if missing_vars:
            raise UnsupportedOrCorruptDataError(f"IMD NetCDF missing expected variables {missing_vars}: {path}")

        lon = np.asarray(ds.variables["LONGITUDE"][:], dtype=np.float64)
        lat = np.asarray(ds.variables["LATITUDE"][:], dtype=np.float64)
        tvar = ds.variables["TIME"]
        dates = netCDF4.num2date(tvar[:], tvar.units)
        rf_ma = ds.variables["RAINFALL"][:]

        if np.ma.isMaskedArray(rf_ma):
            mask = np.ma.getmaskarray(rf_ma)
            raw = np.asarray(rf_ma.data, dtype=np.float32)
        else:
            raw = np.asarray(rf_ma, dtype=np.float32)
            fill_val = _get_fill_value(ds.variables["RAINFALL"])
            mask = raw == fill_val

        valid_vals = raw[~mask]
        if valid_vals.size == 0:
            raise UnsupportedOrCorruptDataError(f"IMD NetCDF contains zero valid rainfall cells: {path}")

        daily_valid_counts = np.sum(~mask, axis=(1, 2))
        variables_meta = {}
        for vname, var in ds.variables.items():
            attrs = {}
            for k in var.ncattrs():
                val = var.getncattr(k)
                attrs[k] = val.item() if hasattr(val, "item") else val
            variables_meta[vname] = {
                "dtype": str(var.dtype),
                "dimensions": list(var.dimensions),
                "shape": list(var.shape),
                "attributes": attrs,
            }

        return {
            "path": str(path),
            "bytes": path.stat().st_size,
            "data_model": ds.data_model,
            "global_attributes": {k: ds.getncattr(k) for k in ds.ncattrs()},
            "dimensions": {k: len(v) for k, v in ds.dimensions.items()},
            "variables": variables_meta,
            "coordinates": {
                "longitude_min": float(lon.min()),
                "longitude_max": float(lon.max()),
                "longitude_step": float(np.unique(np.round(np.diff(lon), 6))[0]),
                "longitude_ascending": bool(np.all(np.diff(lon) > 0)),
                "latitude_min": float(lat.min()),
                "latitude_max": float(lat.max()),
                "latitude_step": float(np.unique(np.round(np.diff(lat), 6))[0]),
                "latitude_ascending": bool(np.all(np.diff(lat) > 0)),
                "time_start": str(dates[0]),
                "time_end": str(dates[-1]),
                "time_count": int(len(dates)),
            },
            "data_quality": {
                "total_cells": int(raw.size),
                "masked_cells": int(np.sum(mask)),
                "valid_cells": int(valid_vals.size),
                "daily_valid_cells_min": int(daily_valid_counts.min()),
                "daily_valid_cells_max": int(daily_valid_counts.max()),
                "spatial_mask_constant_across_year": bool(np.all(daily_valid_counts == daily_valid_counts[0])),
                "nan_count_in_valid": int(np.sum(np.isnan(valid_vals))),
                "negative_count_in_valid": int(np.sum(valid_vals < 0)),
                "valid_min_mm": float(valid_vals.min()),
                "valid_max_mm": float(valid_vals.max()),
                "valid_mean_mm": float(valid_vals.mean()),
            },
        }


def inspect_grib2_file(path: Path, check_pair_diffs: bool = False) -> dict[str, Any]:
    """Inspect a GEFSv12 GRIB2 file message-by-message using ecCodes."""
    _validate_magic_header(path, (b"GRIB",))
    messages_summary: list[dict[str, Any]] = []
    cached_values: dict[tuple[int, int], np.ndarray] = {}
    grid_signatures: set[tuple[Any, ...]] = set()
    corrupt_messages = 0

    try:
        fh = path.open("rb")
    except Exception as exc:
        raise UnsupportedOrCorruptDataError(f"Cannot open GRIB2 file {path}: {exc}") from exc

    with fh:
        idx = 0
        while True:
            try:
                gid = eccodes.codes_grib_new_from_file(fh)
            except Exception as exc:
                raise UnsupportedOrCorruptDataError(f"Corrupt GRIB2 stream in {path} at msg {idx + 1}: {exc}") from exc
            if gid is None:
                break
            idx += 1
            try:
                edition = int(eccodes.codes_get(gid, "edition"))
                if edition != 2:
                    raise UnsupportedOrCorruptDataError(f"Unsupported GRIB edition {edition} in {path}")
                short_name = str(eccodes.codes_get(gid, "shortName"))
                units = str(eccodes.codes_get(gid, "units"))
                data_date = int(eccodes.codes_get(gid, "dataDate"))
                data_time = int(eccodes.codes_get(gid, "dataTime"))
                start_step = int(eccodes.codes_get(gid, "startStep"))
                end_step = int(eccodes.codes_get(gid, "endStep"))
                step_range = str(eccodes.codes_get(gid, "stepRange"))
                step_type = str(eccodes.codes_get(gid, "stepType"))
                pert_num = int(eccodes.codes_get(gid, "perturbationNumber"))
                n_ens = int(eccodes.codes_get(gid, "numberOfForecastsInEnsemble"))
                proc_type = str(eccodes.codes_get(gid, "typeOfProcessedData"))
                ni = int(eccodes.codes_get(gid, "Ni"))
                nj = int(eccodes.codes_get(gid, "Nj"))
                lat0 = float(eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees"))
                lat1 = float(eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees"))
                lon0 = float(eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees"))
                lon1 = float(eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees"))
                di = float(eccodes.codes_get(gid, "iDirectionIncrementInDegrees"))
                dj = float(eccodes.codes_get(gid, "jDirectionIncrementInDegrees"))
                bits_per_val = int(eccodes.codes_get(gid, "bitsPerValue"))
                dec_scale = int(eccodes.codes_get(gid, "decimalScaleFactor"))
                packing_type = str(eccodes.codes_get(gid, "packingType"))
                num_missing = int(eccodes.codes_get(gid, "numberOfMissing"))
                vals = eccodes.codes_get_values(gid)
                if vals.size != ni * nj:
                    corrupt_messages += 1
                grid_signatures.add((ni, nj, lat0, lat1, lon0, lon1, di, dj))
                messages_summary.append(
                    {
                        "msg_index": idx,
                        "shortName": short_name,
                        "units": units,
                        "dataDate": data_date,
                        "dataTime": data_time,
                        "startStep": start_step,
                        "endStep": end_step,
                        "stepRange": step_range,
                        "stepType": step_type,
                        "perturbationNumber": pert_num,
                        "numberOfForecastsInEnsemble": n_ens,
                        "typeOfProcessedData": proc_type,
                        "bitsPerValue": bits_per_val,
                        "decimalScaleFactor": dec_scale,
                        "packingType": packing_type,
                        "numberOfMissing": num_missing,
                        "val_min": float(vals.min()),
                        "val_max": float(vals.max()),
                    }
                )
                if check_pair_diffs:
                    cached_values[(start_step, end_step)] = vals
            finally:
                eccodes.codes_release(gid)

    if idx == 0:
        raise UnsupportedOrCorruptDataError(f"No GRIB2 messages decoded from {path}")

    pair_diff_diagnostics = []
    if check_pair_diffs:
        for (s1, e1), v1 in sorted(cached_values.items()):
            if e1 - s1 == 3 and (s1, s1 + 6) in cached_values:
                v2 = cached_values[(s1, s1 + 6)]
                diff = v2 - v1
                neg_mask = diff < 0
                pair_diff_diagnostics.append(
                    {
                        "pair": f"({s1}-{s1+6}) - ({s1}-{e1})",
                        "min_diff_mm": float(diff.min()),
                        "max_diff_mm": float(diff.max()),
                        "negative_cell_count": int(np.sum(neg_mask)),
                    }
                )

    first = messages_summary[0]
    last = messages_summary[-1]
    sig_list = [
        {
            "Ni": s[0],
            "Nj": s[1],
            "lat_first": s[2],
            "lat_last": s[3],
            "lon_first": s[4],
            "lon_last": s[5],
            "di_deg": s[6],
            "dj_deg": s[7],
        }
        for s in sorted(grid_signatures)
    ]
    return {
        "path": str(path),
        "bytes": path.stat().st_size,
        "message_count": idx,
        "corrupt_messages": corrupt_messages,
        "grid_signatures": sig_list,
        "short_names": sorted({m["shortName"] for m in messages_summary}),
        "units": sorted({m["units"] for m in messages_summary}),
        "data_dates": sorted({m["dataDate"] for m in messages_summary}),
        "data_times_hh": sorted({m["dataTime"] for m in messages_summary}),
        "perturbation_numbers": sorted({m["perturbationNumber"] for m in messages_summary}),
        "ensemble_header_counts": sorted({m["numberOfForecastsInEnsemble"] for m in messages_summary}),
        "packing_types": sorted({m["packingType"] for m in messages_summary}),
        "decimal_scale_factors": sorted({m["decimalScaleFactor"] for m in messages_summary}),
        "bits_per_value_set": sorted({m["bitsPerValue"] for m in messages_summary}),
        "total_missing_values": int(sum(m["numberOfMissing"] for m in messages_summary)),
        "first_step_range": first["stepRange"],
        "last_step_range": last["stepRange"],
        "step_ranges": [m["stepRange"] for m in messages_summary],
        "pair_diff_diagnostics": pair_diff_diagnostics,
    }


def run_inspection(raw_dir: Path, report_path: Path) -> dict[str, Any]:
    """Inspect all downloaded Phase 0 raw samples and write summary JSON."""
    imd_path = raw_dir / "imd_rainfall" / "ind2019_rfp25.nc"
    gefs_dir = raw_dir / "gefsv12_reforecast"
    grib_files = sorted(gefs_dir.glob("*.grib2"))
    if not grib_files:
        raise UnsupportedOrCorruptDataError(f"No GRIB2 sample files found in {gefs_dir}")

    imd_summary = inspect_imd_netcdf(imd_path)
    grib_summaries = []
    for gpath in grib_files:
        is_full_d1_10 = gpath.name.startswith("Days_1-10__")
        summary = inspect_grib2_file(gpath, check_pair_diffs=is_full_d1_10)
        grib_summaries.append(summary)

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "imd_sample": imd_summary,
        "gefsv12_file_count": len(grib_summaries),
        "gefsv12_samples": grib_summaries,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    root = _repo_root()
    parser = argparse.ArgumentParser(description="Inspect Phase 0 GEFSv12 GRIB2 and IMD NetCDF samples.")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=root / "data" / "raw" / "phase0_samples",
        help="Path to raw Phase 0 samples directory.",
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=root / "data" / "reports" / "phase0" / "structure_inspection_summary.json",
        help="Output JSON report path.",
    )
    args = parser.parse_args()
    report = run_inspection(args.raw_dir, args.report_out)

    imd = report["imd_sample"]
    print(f"IMD NetCDF OK: {imd['data_model']}, shape={imd['variables']['RAINFALL']['shape']}, "
          f"units={imd['variables']['RAINFALL']['attributes']['units']}, "
          f"valid_cells/day={imd['data_quality']['daily_valid_cells_min']}")
    print(f"GEFSv12 GRIB2 files inspected: {report['gefsv12_file_count']}")
    for g in report["gefsv12_samples"]:
        sig = g["grid_signatures"][0]
        print(f"  {Path(g['path']).name}: msgs={g['message_count']}, grid={sig['Nj']}x{sig['Ni']} ({sig['dj_deg']}deg), "
              f"steps={g['first_step_range']}..{g['last_step_range']}, pert={g['perturbation_numbers']}, "
              f"corrupt={g['corrupt_messages']}, missing={g['total_missing_values']}")
    print(f"Report written: {args.report_out}")


if __name__ == "__main__":
    main()
