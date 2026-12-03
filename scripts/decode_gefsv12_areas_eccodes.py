#!/usr/bin/env python3
"""Batch multi-area decoder for cached NOAA GEFSv12 c00 APCP GRIB2 files via ECMWF ecCodes.

Scope: Exploratory retrospective rainfall error-estimation experiment ONLY;
not flood prediction, not P(BUST), and not operational skill.

Runs inside the approved WSL2 Ubuntu ecCodes environment (~/.venvs/eccodes/bin/python)
without bypassing Windows Application Control.

Decodes all 6 required APCP steps ((0,3), (0,6), (6,12), (12,18), (18,24), (24,27))
from each cached GRIB2 file and computes cosine-latitude-weighted rainfall over
common, IMD-valid 0.25-deg grid cells whose centres fall inside each HydroBASINS polygon.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
from pathlib import Path
from typing import Any

import eccodes
import numpy as np

REQUIRED_STEPS = [(0, 3), (0, 6), (6, 12), (12, 18), (18, 24), (24, 27)]

# Shared worker state initialized once per process
_AREAS: list[dict[str, Any]] = []


def _init_worker(areas: list[dict[str, Any]]) -> None:
    global _AREAS
    _AREAS = areas


def _decode_date(task: dict[str, Any]) -> dict[str, Any]:
    issue_date = str(task["issue_date"])
    expected_data_date = int(issue_date.replace("-", ""))
    grib_path = str(task["grib_path"])

    out: dict[str, Any] = {
        "issue_date": issue_date,
        "decoder": f"ecCodes {eccodes.__version__} (WSL2 Ubuntu)",
        "status": "OK",
        "file_flags": [],
        "areas": {},
    }

    if not os.path.exists(grib_path):
        out["status"] = "ERROR"
        out["file_flags"].append("MISSING_GEFS_FILE")
        return out

    grids: dict[tuple[int, int], np.ndarray] = {}
    dec_scales: dict[tuple[int, int], int] = {}
    grid_verified = False

    try:
        with open(grib_path, "rb") as f:
            while True:
                gid = eccodes.codes_grib_new_from_file(f)
                if gid is None:
                    break
                try:
                    ss = int(eccodes.codes_get(gid, "startStep"))
                    es = int(eccodes.codes_get(gid, "endStep"))
                    step_key = (ss, es)
                    if step_key not in REQUIRED_STEPS:
                        if ss > 27 and len(grids) == len(REQUIRED_STEPS):
                            break
                        continue

                    sn = str(eccodes.codes_get(gid, "shortName"))
                    units = str(eccodes.codes_get(gid, "units"))
                    dd = int(eccodes.codes_get(gid, "dataDate"))
                    dt_t = int(eccodes.codes_get(gid, "dataTime"))
                    pn = int(eccodes.codes_get(gid, "perturbationNumber"))
                    step_u = str(eccodes.codes_get(gid, "stepUnits"))
                    stat_p = str(eccodes.codes_get(gid, "typeOfStatisticalProcessing"))
                    dec_d = int(eccodes.codes_get(gid, "decimalScaleFactor"))
                    ni = int(eccodes.codes_get(gid, "Ni"))
                    nj = int(eccodes.codes_get(gid, "Nj"))

                    if sn != "tp":
                        out["file_flags"].append(f"UNEXPECTED_SHORTNAME_{sn}")
                    if units != "kg m**-2":
                        out["file_flags"].append(f"UNEXPECTED_UNITS_{units}")
                    if dd != expected_data_date or dt_t != 0:
                        out["file_flags"].append(f"ISSUE_TIME_MISMATCH_{dd}_{dt_t:04d}")
                    if pn != 0:
                        out["file_flags"].append(f"PERTURBATION_MISMATCH_{pn}")
                    if step_u != "1":
                        out["file_flags"].append(f"STEP_UNITS_NOT_HOUR_{step_u}")
                    if stat_p != "1":
                        out["file_flags"].append(f"STAT_PROC_NOT_ACCUM_{stat_p}")

                    if not grid_verified:
                        la1 = float(eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees"))
                        la2 = float(eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees"))
                        lo1 = float(eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees"))
                        lo2 = float(eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees"))
                        if (
                            ni != 1440
                            or nj != 721
                            or abs(la1 - 90.0) > 1e-6
                            or abs(la2 - (-90.0)) > 1e-6
                            or abs(lo1 - 0.0) > 1e-6
                            or abs(lo2 - 359.75) > 1e-6
                        ):
                            out["file_flags"].append(f"GRID_DEF_MISMATCH_{ni}x{nj}_{la1}_{la2}_{lo1}_{lo2}")
                        grid_verified = True

                    if step_key in grids:
                        out["file_flags"].append(f"DUPLICATE_STEP_{ss}_{es}")
                        continue

                    vals = eccodes.codes_get_values(gid)
                    if vals.size != ni * nj:
                        out["file_flags"].append(f"GRID_SIZE_MISMATCH_{vals.size}")
                        continue
                    grids[step_key] = vals.reshape((nj, ni))
                    dec_scales[step_key] = dec_d
                finally:
                    eccodes.codes_release(gid)
    except Exception as exc:
        out["status"] = "ERROR"
        out["file_flags"].append(f"DECODE_EXCEPTION:{type(exc).__name__}:{exc}")
        return out

    missing_steps = [f"{a}-{b}h" for (a, b) in REQUIRED_STEPS if (a, b) not in grids]
    if missing_steps:
        out["status"] = "ERROR"
        out["file_flags"].append("MISSING_STEPS:" + ",".join(missing_steps))
        return out

    if out["file_flags"]:
        out["status"] = "ERROR"
        return out

    coarser_d = min(dec_scales[(0, 3)], dec_scales[(0, 6)])
    quant_tol = (10.0 ** (-coarser_d)) + 1e-6

    g_0_3 = grids[(0, 3)]
    g_0_6 = grids[(0, 6)]
    g_6_12 = grids[(6, 12)]
    g_12_18 = grids[(12, 18)]
    g_18_24 = grids[(18, 24)]
    g_24_27 = grids[(24, 27)]

    for area in _AREAS:
        aid = area["area_id"]
        li = np.asarray(area["gefs_lat_indices"], dtype=np.int64)
        lo = np.asarray(area["gefs_lon_indices"], dtype=np.int64)
        w = np.asarray(area["cell_weights"], dtype=np.float64)

        c_0_3 = g_0_3[li, lo]
        c_0_6 = g_0_6[li, lo]
        c_6_12 = g_6_12[li, lo]
        c_12_18 = g_12_18[li, lo]
        c_18_24 = g_18_24[li, lo]
        c_24_27 = g_24_27[li, lo]

        a_flags: list[str] = []
        all_c = np.concatenate([c_0_3, c_0_6, c_6_12, c_12_18, c_18_24, c_24_27])
        if not np.all(np.isfinite(all_c)):
            a_flags.append("NON_FINITE_GEFS_CELL")
        if np.any(all_c < -1e-6):
            a_flags.append("NEGATIVE_GEFS_CELL")

        c_3_6_raw = c_0_6 - c_0_3
        min_diff = float(c_3_6_raw.min())
        n_clamped = 0
        if min_diff < -quant_tol:
            a_flags.append(f"MONOTONICITY_VIOLATION:{min_diff:.6f}")
            c_3_6 = c_3_6_raw
        else:
            neg_mask = c_3_6_raw < 0.0
            n_clamped = int(neg_mask.sum())
            if n_clamped > 0:
                a_flags.append(f"QUANTIZATION_NOISE_CLAMPED_CELLS:{n_clamped}")
                c_3_6 = np.where(neg_mask, 0.0, c_3_6_raw)
            else:
                c_3_6 = c_3_6_raw

        c_tot = c_3_6 + c_6_12 + c_12_18 + c_18_24 + c_24_27

        v_0_3 = float(np.dot(w, c_0_3))
        v_0_6 = float(np.dot(w, c_0_6))
        v_3_6 = float(np.dot(w, c_3_6))
        v_6_12 = float(np.dot(w, c_6_12))
        v_12_18 = float(np.dot(w, c_12_18))
        v_18_24 = float(np.dot(w, c_18_24))
        v_24_27 = float(np.dot(w, c_24_27))
        fcst_tot = float(np.dot(w, c_tot))

        hard_err = any(
            fl.startswith(("NON_FINITE_", "NEGATIVE_", "MONOTONICITY_VIOLATION"))
            for fl in a_flags
        )
        out["areas"][aid] = {
            "status": "ERROR" if hard_err else "OK",
            "flags": a_flags,
            "quant_clamped_cells": n_clamped,
            "fcst_0_3h_mm": round(v_0_3, 6),
            "fcst_0_6h_mm": round(v_0_6, 6),
            "fcst_3_6h_mm": round(v_3_6, 6),
            "fcst_6_12h_mm": round(v_6_12, 6),
            "fcst_12_18h_mm": round(v_12_18, 6),
            "fcst_18_24h_mm": round(v_18_24, 6),
            "fcst_24_27h_mm": round(v_24_27, 6),
            "forecast_mm": round(fcst_tot, 6),
            "fcst_cell_max_mm": round(float(c_tot.max()), 6),
            "fcst_cell_std_mm": round(float(np.sqrt(np.dot(w, (c_tot - fcst_tot) ** 2))), 6),
        }

    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch multi-area GEFSv12 GRIB2 decoder via ecCodes.")
    parser.add_argument("--input-json", type=str, required=True)
    parser.add_argument("--output-json", type=str, required=True)
    parser.add_argument("--workers", type=int, default=max(1, min(8, os.cpu_count() or 4)))
    args = parser.parse_args()

    payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    areas = payload["areas"]
    tasks = payload["tasks"]

    if args.workers > 1 and len(tasks) > 1:
        with mp.Pool(processes=args.workers, initializer=_init_worker, initargs=(areas,)) as pool:
            results = pool.map(_decode_date, tasks)
    else:
        _init_worker(areas)
        results = [_decode_date(t) for t in tasks]

    out_path = Path(args.output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results) + "\n", encoding="utf-8")
    ok_files = sum(1 for r in results if r["status"] == "OK")
    print(f"ecCodes multi-area decoded {len(results)} files x {len(areas)} areas: {ok_files} OK, {len(results) - ok_files} ERROR")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
