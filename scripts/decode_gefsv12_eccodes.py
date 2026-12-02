#!/usr/bin/env python3
"""Batch decoder for NOAA GEFSv12 c00 APCP GRIB2 files using standard ECMWF ecCodes.

Intended to run inside the approved WSL2 Ubuntu ecCodes environment
(~/.venvs/eccodes/bin/python) without bypassing Windows Application Control.

Reads a JSON task list from stdin or --input-json:
  [{"issue_date": "2019-07-10", "grib_path": "/mnt/c/.../file.grib2", "target_lat": 26.5, "target_lon": 88.75}, ...]

Outputs a JSON list with decoded components, exact GRIB step metadata,
monotonicity check results, and quality flags for each file.
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
from pathlib import Path
from typing import Any

import eccodes
import numpy as np

REQUIRED_STEPS = [(0, 3), (0, 6), (6, 12), (12, 18), (18, 24), (24, 27)]


def _decode_one(task: dict[str, Any]) -> dict[str, Any]:
    issue_date = str(task["issue_date"])
    expected_data_date = int(issue_date.replace("-", ""))
    grib_path = str(task["grib_path"])
    target_lat = float(task.get("target_lat", 26.5))
    target_lon = float(task.get("target_lon", 88.75))

    result: dict[str, Any] = {
        "issue_date": issue_date,
        "grib_path": grib_path,
        "decoder": f"ecCodes {eccodes.__version__} (WSL2 Ubuntu)",
        "status": "OK",
        "flags": [],
        "steps_found": {},
    }

    if not os.path.exists(grib_path):
        result["status"] = "ERROR"
        result["flags"].append("MISSING_GEFS_FILE")
        return result

    steps_found: dict[tuple[int, int], dict[str, Any]] = {}
    matched_lat = None
    matched_lon = None
    units_seen: set[str] = set()
    short_names_seen: set[str] = set()
    pert_seen: set[int] = set()

    try:
        with open(grib_path, "rb") as f:
            msg_idx = 0
            while True:
                gid = eccodes.codes_grib_new_from_file(f)
                if gid is None:
                    break
                msg_idx += 1
                try:
                    start_step = int(eccodes.codes_get(gid, "startStep"))
                    end_step = int(eccodes.codes_get(gid, "endStep"))
                    step_key = (start_step, end_step)

                    # In a full Days:1-10 file (80 msgs), stop once past +27h if all 6 required steps are collected
                    if step_key not in REQUIRED_STEPS:
                        if start_step > 27 and len(steps_found) == len(REQUIRED_STEPS):
                            break
                        continue

                    short_name = str(eccodes.codes_get(gid, "shortName"))
                    units = str(eccodes.codes_get(gid, "units"))
                    data_date = int(eccodes.codes_get(gid, "dataDate"))
                    data_time = int(eccodes.codes_get(gid, "dataTime"))
                    pert_num = int(eccodes.codes_get(gid, "perturbationNumber"))
                    validity_date = int(eccodes.codes_get(gid, "validityDate"))
                    validity_time = int(eccodes.codes_get(gid, "validityTime"))
                    dec_scale = int(eccodes.codes_get(gid, "decimalScaleFactor"))
                    ni = int(eccodes.codes_get(gid, "Ni"))
                    nj = int(eccodes.codes_get(gid, "Nj"))
                    lat_first = float(eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees"))
                    lat_last = float(eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees"))
                    lon_first = float(eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees"))
                    lon_last = float(eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees"))
                    step_units = str(eccodes.codes_get(gid, "stepUnits"))
                    type_of_stat = str(eccodes.codes_get(gid, "typeOfStatisticalProcessing"))

                    if short_name != "tp":
                        result["flags"].append(f"UNEXPECTED_SHORTNAME_{short_name}")
                    if units != "kg m**-2":
                        result["flags"].append(f"UNEXPECTED_UNITS_{units}")
                    if data_date != expected_data_date or data_time != 0:
                        result["flags"].append(f"ISSUE_TIME_MISMATCH_{data_date}_{data_time:04d}")
                    if pert_num != 0:
                        result["flags"].append(f"PERTURBATION_MISMATCH_{pert_num}")
                    if step_units != "1":
                        result["flags"].append(f"STEP_UNITS_NOT_HOUR_{step_units}")
                    if type_of_stat != "1":
                        result["flags"].append(f"STAT_PROC_NOT_ACCUM_{type_of_stat}")

                    lats = np.linspace(lat_first, lat_last, nj)
                    lons = np.linspace(lon_first, lon_last, ni)
                    lat_idx = int(np.argmin(np.abs(lats - target_lat)))
                    lon_idx = int(np.argmin(np.abs(lons - target_lon)))
                    g_lat = float(lats[lat_idx])
                    g_lon = float(lons[lon_idx])
                    if abs(g_lat - target_lat) > 1e-6 or abs(g_lon - target_lon) > 1e-6:
                        result["flags"].append(f"GRID_MISMATCH_{g_lat}_{g_lon}")

                    values = eccodes.codes_get_values(gid)
                    if values.size != ni * nj:
                        result["flags"].append(f"GRID_SIZE_MISMATCH_{values.size}")
                        continue
                    arr = values.reshape((nj, ni))
                    val = float(arr[lat_idx, lon_idx])

                    if step_key in steps_found:
                        result["flags"].append(f"DUPLICATE_STEP_{start_step}_{end_step}")
                        continue

                    matched_lat = g_lat
                    matched_lon = g_lon
                    units_seen.add(units)
                    short_names_seen.add(short_name)
                    pert_seen.add(pert_num)

                    steps_found[step_key] = {
                        "start_step": start_step,
                        "end_step": end_step,
                        "validity_date": validity_date,
                        "validity_time": validity_time,
                        "decimal_scale_D": dec_scale,
                        "value_mm": val,
                    }
                finally:
                    eccodes.codes_release(gid)
    except Exception as exc:
        result["status"] = "ERROR"
        result["flags"].append(f"DECODE_EXCEPTION:{type(exc).__name__}:{exc}")
        return result

    missing_steps = [f"{a}-{b}h" for (a, b) in REQUIRED_STEPS if (a, b) not in steps_found]
    if missing_steps:
        result["status"] = "ERROR"
        result["flags"].append("MISSING_STEPS:" + ",".join(missing_steps))
        return result

    # Validate finite non-negative values and compute 3-6h = (0-6h) - (0-3h)
    v_0_3 = steps_found[(0, 3)]["value_mm"]
    v_0_6 = steps_found[(0, 6)]["value_mm"]
    v_6_12 = steps_found[(6, 12)]["value_mm"]
    v_12_18 = steps_found[(12, 18)]["value_mm"]
    v_18_24 = steps_found[(18, 24)]["value_mm"]
    v_24_27 = steps_found[(24, 27)]["value_mm"]

    raw_vals = [v_0_3, v_0_6, v_6_12, v_12_18, v_18_24, v_24_27]
    if any((not math.isfinite(v)) for v in raw_vals):
        result["status"] = "ERROR"
        result["flags"].append("NON_FINITE_GEFS_VALUE")
        return result
    if any(v < -1e-6 for v in raw_vals):
        result["status"] = "ERROR"
        result["flags"].append("NEGATIVE_GEFS_COMPONENT")

    coarser_d = min(steps_found[(0, 3)]["decimal_scale_D"], steps_found[(0, 6)]["decimal_scale_D"])
    quant_tol = (10.0 ** (-coarser_d)) + 1e-6
    v_3_6_raw = v_0_6 - v_0_3
    if v_3_6_raw < -quant_tol:
        result["status"] = "ERROR"
        result["flags"].append(f"MONOTONICITY_VIOLATION_0_6_LT_0_3:{v_3_6_raw:.6f}")
        v_3_6 = v_3_6_raw
    elif v_3_6_raw < 0.0:
        # Within GRIB2 decimal packing quantization tolerance; record raw and clamp to 0.0
        result["flags"].append(f"QUANTIZATION_NOISE_CLAMPED:{v_3_6_raw:.6f}")
        v_3_6 = 0.0
    else:
        v_3_6 = v_3_6_raw

    forecast_mm = v_3_6 + v_6_12 + v_12_18 + v_18_24 + v_24_27

    # Check if any hard error flags were added during metadata validation
    hard_prefixes = (
        "UNEXPECTED_",
        "ISSUE_TIME_MISMATCH",
        "PERTURBATION_MISMATCH",
        "STEP_UNITS_NOT_HOUR",
        "STAT_PROC_NOT_ACCUM",
        "GRID_",
        "DUPLICATE_STEP",
        "MISSING_",
        "NON_FINITE_",
        "NEGATIVE_",
        "MONOTONICITY_VIOLATION",
        "DECODE_EXCEPTION",
    )
    if any(f.startswith(hard_prefixes) for f in result["flags"]):
        result["status"] = "ERROR"

    result.update(
        {
            "gefs_lat": matched_lat,
            "gefs_lon": matched_lon,
            "units_wmo": sorted(units_seen)[0] if units_seen else None,
            "short_name": sorted(short_names_seen)[0] if short_names_seen else None,
            "perturbation_number": sorted(pert_seen)[0] if pert_seen else None,
            "fcst_0_3h_mm": round(v_0_3, 6),
            "fcst_0_6h_mm": round(v_0_6, 6),
            "fcst_3_6h_mm": round(v_3_6, 6),
            "fcst_3_6h_raw_mm": round(v_3_6_raw, 6),
            "fcst_6_12h_mm": round(v_6_12, 6),
            "fcst_12_18h_mm": round(v_12_18, 6),
            "fcst_18_24h_mm": round(v_18_24, 6),
            "fcst_24_27h_mm": round(v_24_27, 6),
            "forecast_mm": round(forecast_mm, 6),
            "steps_found": {f"{k[0]}-{k[1]}h": v for k, v in steps_found.items()},
        }
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch decode GEFSv12 GRIB2 files via ecCodes.")
    parser.add_argument("--input-json", type=str, required=True, help="Input JSON manifest of files.")
    parser.add_argument("--output-json", type=str, required=True, help="Output JSON path.")
    parser.add_argument("--workers", type=int, default=max(1, min(8, os.cpu_count() or 4)))
    args = parser.parse_args()

    tasks = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    if args.workers > 1 and len(tasks) > 1:
        with mp.Pool(processes=args.workers) as pool:
            results = pool.map(_decode_one, tasks)
    else:
        results = [_decode_one(t) for t in tasks]

    out_path = Path(args.output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    ok_count = sum(1 for r in results if r["status"] == "OK")
    print(f"ecCodes decoded {len(results)} files: {ok_count} OK, {len(results) - ok_count} ERROR")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
