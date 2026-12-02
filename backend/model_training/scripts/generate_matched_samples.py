"""Phase 0.6 — Reproducible matched forecast-verification sample generator.

Pairs GEFSv12 00 UTC Reforecast core 5-member ensemble (`c00`, `p01..p04`)
accumulated precipitation (`apcp_sfc`) against IMD 0.25° daily gridded rainfall
(`RAINFALL`) using the strictly causal 03:00–03:00 UTC time rules from Phase 0.4
and exact 0.25° mainland lattice alignment from Phase 0.5.

Outputs:
  - data/processed/phase0/matched_cases.csv
  - data/processed/phase0/matched_events_summary.csv
  - data/reports/phase0/excluded_cases.csv
  - data/reports/phase0/matched_samples_dq_summary.json
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import netCDF4
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_spatial_alignment import (  # noqa: E402
    compute_cosine_weighted_mean,
    extract_aligned_india_subgrid,
    load_gefs_grid_metadata,
    load_imd_grid_and_mask,
)
from check_time_alignment import (  # noqa: E402
    build_nonoverlapping_segments,
    compute_segment_field_with_stats,
    evaluate_lead_against_imd,
    load_grib2_values_map,
    load_imd_time_windows,
    match_forecast_to_imd_window,
    read_grib2_step_metadata,
)

CORE_MEMBERS = ("c00", "p01", "p02", "p03", "p04")
ISSUE_DATES_UTC = ("2019070800", "2019070900", "2019071000")
LEAD_DAYS_CORE = (1, 2, 3, 4)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_stable_case_id(issue_utc: dt.datetime, lead_day: int, lat: float, lon: float) -> str:
    """Create a deterministic, human-readable, unique case ID."""
    return (
        f"gefs_v12_reforecast__"
        f"{issue_utc.strftime('%Y%m%dT%HZ')}__"
        f"L{lead_day:02d}__"
        f"lat{lat:05.2f}_lon{lon:06.2f}"
    )


def _load_imd_daily_map(nc_path: Path) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """Return {YYYY-MM-DD: 2D array (float64)} and grid/mask metadata."""
    grid_info = load_imd_grid_and_mask(nc_path)
    windows = load_imd_time_windows(nc_path)
    by_date: dict[str, np.ndarray] = {}
    with netCDF4.Dataset(nc_path, "r") as ds:
        rf = ds.variables["RAINFALL"][:]
        raw = np.asarray(rf.data if np.ma.isMaskedArray(rf) else rf, dtype=np.float64)
        for w in windows:
            by_date[w["imd_date_label"]] = raw[w["time_index"]]
    return by_date, {"grid_info": grid_info, "windows_by_date": {w["imd_date_label"]: w for w in windows}}


def _load_grib_bundle(grib_path: Path) -> dict[str, Any]:
    """Decode GRIB2 metadata, non-overlapping segments, grid, and values once per file."""
    steps = read_grib2_step_metadata([grib_path])
    return {
        "issue_utc": steps[0].issue_utc,
        "segments": build_nonoverlapping_segments(steps),
        "grid": load_gefs_grid_metadata(grib_path),
        "vals_map": load_grib2_values_map([grib_path]),
    }


def _reconstruct_member_24h_field(
    grib_path: Path,
    imd_window: dict[str, Any],
    imd_lats: np.ndarray,
    imd_lons: np.ndarray,
    valid_mask: np.ndarray | None = None,
    bundle_cache: dict[Path, dict[str, Any]] | None = None,
) -> tuple[np.ndarray, dict[str, Any], dict[str, Any]]:
    """Evaluate exact 24-h forecast field aligned to IMD lattice, or return rejection info."""
    if bundle_cache is not None and grib_path in bundle_cache:
        bundle = bundle_cache[grib_path]
    else:
        bundle = _load_grib_bundle(grib_path)
        if bundle_cache is not None:
            bundle_cache[grib_path] = bundle

    issue_utc = bundle["issue_utc"]
    segs = bundle["segments"]
    match_res = match_forecast_to_imd_window(issue_utc, segs, imd_window)
    if match_res["status"] != "VALID":
        return np.empty(0), match_res, {}

    gefs_grid = bundle["grid"]
    vals_map = bundle["vals_map"]

    total_global = np.zeros((gefs_grid["nj"], gefs_grid["ni"]), dtype=np.float64)
    min_raw_diff = 0.0
    clamped_events = 0
    min_raw_diff_india = 0.0
    clamped_events_india = 0

    for seg_info in match_res["segments"]:
        s_h, e_h = (int(x) for x in seg_info["step"].split("-"))
        seg = segs[(s_h, e_h)]
        fld, seg_min, raw_diff = compute_segment_field_with_stats(vals_map, seg)
        if raw_diff is not None:
            min_raw_diff = min(min_raw_diff, seg_min)
            clamped_events += int(np.sum(raw_diff < 0.0))
            if valid_mask is not None:
                diff_india, _ = extract_aligned_india_subgrid(
                    raw_diff,
                    gefs_grid["distinct_lats"],
                    gefs_grid["distinct_lons"],
                    imd_lats,
                    imd_lons,
                )
                valid_diffs = diff_india[valid_mask]
                clamped_events_india += int(np.sum(valid_diffs < 0.0))
                min_raw_diff_india = min(min_raw_diff_india, float(valid_diffs.min()))
        total_global += fld

    aligned_india, align_meta = extract_aligned_india_subgrid(
        total_global,
        gefs_grid["distinct_lats"],
        gefs_grid["distinct_lons"],
        imd_lats,
        imd_lons,
    )
    diag = {
        "min_raw_diff_global_mm": min_raw_diff,
        "clamped_cells_global_count": clamped_events,
        "min_raw_diff_india_mm": min_raw_diff_india,
        "clamped_cells_india_count": clamped_events_india,
        "max_lat_coord_diff_deg": align_meta["max_lat_coord_diff_deg"],
        "max_lon_coord_diff_deg": align_meta["max_lon_coord_diff_deg"],
    }
    return aligned_india, match_res, diag


def _audit_idx_lead_coverage(gefs_dir: Path, issue_dates: tuple[str, ...]) -> dict[str, Any]:
    """Audit downloaded .idx sidecars to document upstream Lead 1-9 availability vs subset bounds."""
    audited = []
    for init_str in issue_dates:
        for idx_p in sorted(gefs_dir.glob(f"Days_1-10__apcp_sfc_{init_str}_*.grib2.idx")):
            lines = idx_p.read_text(encoding="utf-8").splitlines()
            steps_ok = len(lines) == 80 and "234-240 hour acc fcst" in lines[-1]
            member = idx_p.name.split("_")[-1].split(".")[0]
            audited.append(
                {
                    "file": idx_p.name,
                    "init_utc": init_str,
                    "member": member,
                    "message_count": len(lines),
                    "covers_0_240h_leads_1_to_9": steps_ok,
                }
            )
    return {
        "days1_to_10_idx_files_checked": len(audited),
        "all_checked_idx_cover_leads_1_to_9": bool(audited) and all(a["covers_0_240h_leads_1_to_9"] for a in audited),
        "note": (
            "Upstream Days:1-10 .idx files confirm full 0-240h (Lead 1-9) availability across all 5 core members "
            "(and 11 Wed members); local Phase 0 GRIB2s for p01..p04 were byte-range subsetted to 0-102h (Leads 1-4) in 0.2."
        ),
        "files": audited,
    }


def generate_matched_samples(
    raw_dir: Path,
    processed_dir: Path,
    reports_dir: Path,
    issue_dates: tuple[str, ...] | None = None,
    lead_days: tuple[int, ...] | None = None,
) -> dict[str, Any]:
    """Generate deterministic matched forecast-observation dataset and DQ outputs."""
    active_issue_dates = tuple(issue_dates) if issue_dates is not None else ISSUE_DATES_UTC
    active_lead_days = tuple(lead_days) if lead_days is not None else LEAD_DAYS_CORE

    imd_nc = raw_dir / "imd_rainfall" / "ind2019_rfp25.nc"
    gefs_dir = raw_dir / "gefsv12_reforecast"

    imd_arrays, imd_meta = _load_imd_daily_map(imd_nc)
    grid_info = imd_meta["grid_info"]
    windows_by_date = imd_meta["windows_by_date"]
    imd_lats = grid_info["lat"]
    imd_lons = grid_info["lon"]
    valid_mask = grid_info["valid_mask_2d"]
    valid_ij = np.argwhere(valid_mask)
    valid_lats = imd_lats[valid_ij[:, 0]]
    valid_lons = imd_lons[valid_ij[:, 1]]
    n_valid_cells = int(valid_ij.shape[0])
    n_masked_cells = int(valid_mask.size - n_valid_cells)

    excluded_rows: list[dict[str, Any]] = []
    event_rows: list[dict[str, Any]] = []

    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    matched_csv_path = processed_dir / "matched_cases.csv"

    csv_columns = [
        "case_id",
        "product",
        "verification_product",
        "variable",
        "units",
        "issue_time_utc",
        "valid_window_start_utc",
        "valid_window_end_utc",
        "imd_date_label",
        "lead_day",
        "lead_hours",
        "lat",
        "lon",
        "n_members_core",
        "fcst_c00_mm",
        "fcst_p01_mm",
        "fcst_p02_mm",
        "fcst_p03_mm",
        "fcst_p04_mm",
        "fcst_ens_mean_mm",
        "fcst_ens_std_mm",
        "fcst_ens_min_mm",
        "fcst_ens_max_mm",
        "fcst_ens_iqr_mm",
        "obs_imd_mm",
        "fcst_error_mean_minus_obs_mm",
        "abs_error_mean_mm",
        "source_grib_files",
        "source_imd_file",
    ]

    total_clamped_global = 0
    min_quant_diff_observed = 0.0
    total_clamped_india = 0
    min_quant_diff_india_observed = 0.0
    matched_case_count = 0
    nan_fcst_count = 0
    nan_obs_count = 0
    bundle_cache: dict[Path, dict[str, Any]] = {}

    with matched_csv_path.open("w", newline="", encoding="utf-8") as csv_fh:
        writer = csv.writer(csv_fh, lineterminator="\n")
        writer.writerow(csv_columns)

        for init_str in active_issue_dates:
            issue_utc = dt.datetime.strptime(init_str, "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)

            # Explicitly log Lead 0 and Lead 5 exclusions for core subset files
            for bad_k in (0, 5):
                target_d = (issue_utc + dt.timedelta(days=bad_k)).date().isoformat()
                sample_file = gefs_dir / f"subset_0_102h__apcp_sfc_{init_str}_c00.grib2"
                if target_d not in windows_by_date:
                    rej = {
                        "reason": "MISSING_IMD_VERIFICATION_DATE",
                        "detail": f"Verification date {target_d} not present in loaded IMD dataset.",
                    }
                else:
                    _, rej, _ = _reconstruct_member_24h_field(
                        sample_file,
                        windows_by_date[target_d],
                        imd_lats,
                        imd_lons,
                        valid_mask=valid_mask,
                        bundle_cache=bundle_cache,
                    )
                excluded_rows.append(
                    {
                        "scope": "core_5member_subset",
                        "issue_time_utc": issue_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "imd_date_label": target_d,
                        "lead_day": bad_k,
                        "member_or_cells": "c00,p01..p04 (all 5 members)",
                        "exclusion_reason": rej["reason"],
                        "detail": rej["detail"],
                    }
                )

            for lead_day in active_lead_days:
                imd_date = (issue_utc + dt.timedelta(days=lead_day)).date().isoformat()
                if imd_date not in windows_by_date or imd_date not in imd_arrays:
                    excluded_rows.append(
                        {
                            "scope": "core_5member_subset",
                            "issue_time_utc": issue_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "imd_date_label": imd_date,
                            "lead_day": lead_day,
                            "member_or_cells": "c00,p01..p04 (all 5 members)",
                            "exclusion_reason": "MISSING_IMD_VERIFICATION_DATE",
                            "detail": f"Verification date {imd_date} not present in loaded IMD NetCDF file.",
                        }
                    )
                    continue
                imd_win = windows_by_date[imd_date]
                obs_2d = imd_arrays[imd_date]
                obs_valid = obs_2d[valid_mask]

                member_arrays = []
                source_files = []
                match_meta: dict[str, Any] = {}
                for mem in CORE_MEMBERS:
                    gpath = gefs_dir / f"subset_0_102h__apcp_sfc_{init_str}_{mem}.grib2"
                    aligned, match_res, diag = _reconstruct_member_24h_field(
                        gpath,
                        imd_win,
                        imd_lats,
                        imd_lons,
                        valid_mask=valid_mask,
                        bundle_cache=bundle_cache,
                    )
                    if match_res["status"] != "VALID":
                        raise RuntimeError(f"Unexpected rejection for core pair {init_str} {mem} L{lead_day}: {match_res}")
                    member_arrays.append(aligned)
                    source_files.append(gpath.name)
                    match_meta = match_res
                    total_clamped_global += diag["clamped_cells_global_count"]
                    min_quant_diff_observed = min(min_quant_diff_observed, diag["min_raw_diff_global_mm"])
                    total_clamped_india += diag["clamped_cells_india_count"]
                    min_quant_diff_india_observed = min(min_quant_diff_india_observed, diag["min_raw_diff_india_mm"])

                # Log spatial mask exclusion count per matched event
                excluded_rows.append(
                    {
                        "scope": "spatial_mask",
                        "issue_time_utc": issue_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "imd_date_label": imd_date,
                        "lead_day": lead_day,
                        "member_or_cells": f"{n_masked_cells} grid cells",
                        "exclusion_reason": "IMD_OUTSIDE_INDIAN_MAINLAND_MASK",
                        "detail": "IMD RAINFALL == -999.0 (ocean or non-Indian land cells).",
                    }
                )

                # Shape (5, n_valid_cells)
                ens_stack = np.vstack([arr[valid_mask] for arr in member_arrays])
                ens_mean = np.mean(ens_stack, axis=0)
                ens_std = np.std(ens_stack, axis=0, ddof=1)
                ens_min = np.min(ens_stack, axis=0)
                ens_max = np.max(ens_stack, axis=0)
                ens_q75 = np.percentile(ens_stack, 75, axis=0)
                ens_q25 = np.percentile(ens_stack, 25, axis=0)
                ens_iqr = ens_q75 - ens_q25

                err_mean = ens_mean - obs_valid
                abs_err = np.abs(err_mean)

                nan_fcst_count += int(np.sum(np.isnan(ens_stack)))
                nan_obs_count += int(np.sum(np.isnan(obs_valid)))

                s_h, e_h = match_meta["required_step_window_h"]
                lead_hours_str = f"{s_h:03d}-{e_h:03d}"
                issue_str = issue_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                win_start_str = imd_win["window_start_utc"].strftime("%Y-%m-%dT%H:%M:%SZ")
                win_end_str = imd_win["window_end_utc"].strftime("%Y-%m-%dT%H:%M:%SZ")
                src_grib_str = ";".join(source_files)

                # Write rows in deterministic (lat ascending, lon ascending) order
                for idx_c in range(n_valid_cells):
                    lat_v = float(valid_lats[idx_c])
                    lon_v = float(valid_lons[idx_c])
                    cid = build_stable_case_id(issue_utc, lead_day, lat_v, lon_v)
                    writer.writerow(
                        [
                            cid,
                            "GEFSv12_reforecast",
                            "IMD_0p25_daily_gridded",
                            "apcp_sfc",
                            "mm",
                            issue_str,
                            win_start_str,
                            win_end_str,
                            imd_date,
                            lead_day,
                            lead_hours_str,
                            f"{lat_v:.2f}",
                            f"{lon_v:.2f}",
                            len(CORE_MEMBERS),
                            f"{ens_stack[0, idx_c]:.4f}",
                            f"{ens_stack[1, idx_c]:.4f}",
                            f"{ens_stack[2, idx_c]:.4f}",
                            f"{ens_stack[3, idx_c]:.4f}",
                            f"{ens_stack[4, idx_c]:.4f}",
                            f"{ens_mean[idx_c]:.4f}",
                            f"{ens_std[idx_c]:.4f}",
                            f"{ens_min[idx_c]:.4f}",
                            f"{ens_max[idx_c]:.4f}",
                            f"{ens_iqr[idx_c]:.4f}",
                            f"{obs_valid[idx_c]:.4f}",
                            f"{err_mean[idx_c]:.4f}",
                            f"{abs_err[idx_c]:.4f}",
                            src_grib_str,
                            "ind2019_rfp25.nc",
                        ]
                    )
                    matched_case_count += 1

                # Event-level area-weighted summary
                ens_mean_2d = np.mean(np.stack(member_arrays, axis=0), axis=0)
                event_rows.append(
                    {
                        "event_id": f"{issue_utc.strftime('%Y%m%dT%HZ')}__L{lead_day:02d}",
                        "issue_time_utc": issue_str,
                        "valid_window_start_utc": win_start_str,
                        "valid_window_end_utc": win_end_str,
                        "imd_date_label": imd_date,
                        "lead_day": lead_day,
                        "lead_hours": lead_hours_str,
                        "n_members_core": len(CORE_MEMBERS),
                        "n_valid_cells": n_valid_cells,
                        "all_india_cosine_fcst_mean_mm": round(compute_cosine_weighted_mean(ens_mean_2d, imd_lats, valid_mask), 4),
                        "all_india_cosine_obs_mm": round(compute_cosine_weighted_mean(obs_2d, imd_lats, valid_mask), 4),
                        "cellwise_mae_mm": round(float(np.mean(abs_err)), 4),
                        "cellwise_bias_mm": round(float(np.mean(err_mean)), 4),
                        "cellwise_max_abs_err_mm": round(float(np.max(abs_err)), 4),
                        "obs_max_mm": round(float(np.max(obs_valid)), 4),
                        "fcst_ens_mean_max_mm": round(float(np.max(ens_mean)), 4),
                    }
                )

    # Also log exclusions for the full 2019070900 c00 run (Leads 5..16) and Wed extra members (p05..p10)
    full_paths = [
        gefs_dir / "Days_1-10__apcp_sfc_2019070900_c00.grib2",
        gefs_dir / "Days_10-16__apcp_sfc_2019070900_c00.grib2",
    ]
    if ("2019070900" in active_issue_dates or issue_dates is None) and all(p.exists() for p in full_paths):
        full_steps = read_grib2_step_metadata(full_paths)
        full_segs = build_nonoverlapping_segments(full_steps)
        full_issue = full_steps[0].issue_utc
        for k in range(5, 17):
            ev = evaluate_lead_against_imd(full_issue, full_segs, windows_by_date, k)
            if ev["status"] == "REJECTED":
                excluded_rows.append(
                    {
                        "scope": "full_run_c00_2019070900",
                        "issue_time_utc": full_issue.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "imd_date_label": ev["imd_date_label"],
                        "lead_day": k,
                        "member_or_cells": "c00 only",
                        "exclusion_reason": ev["reason"],
                        "detail": ev["detail"],
                    }
                )
            else:
                excluded_rows.append(
                    {
                        "scope": "full_run_c00_2019070900",
                        "issue_time_utc": full_issue.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "imd_date_label": ev["imd_date_label"],
                        "lead_day": k,
                        "member_or_cells": "c00 only",
                        "exclusion_reason": "EXCLUDED_SINGLE_MEMBER_OUTSIDE_CORE_5MEMBER_SCOPE",
                        "detail": "Time-valid for c00, excluded from core 5-member dataset because p01..p04 Phase 0 slices stop at 102h.",
                    }
                )

    if "2019071000" in active_issue_dates or issue_dates is None:
        wed_issue = dt.datetime(2019, 7, 10, 0, 0, tzinfo=dt.timezone.utc)
        for mem in ("p05", "p06", "p07", "p08", "p09", "p10"):
            gpath = gefs_dir / f"subset_0_30h__apcp_sfc_2019071000_{mem}.grib2"
            if not gpath.exists():
                continue
            steps_w = read_grib2_step_metadata([gpath])
            segs_w = build_nonoverlapping_segments(steps_w)
            for k in range(0, 5):
                ev = evaluate_lead_against_imd(wed_issue, segs_w, windows_by_date, k)
                reason = ev["reason"] if ev["status"] == "REJECTED" else "EXCLUDED_WEDNESDAY_EXTRA_MEMBER_NOT_DAILY"
                detail = ev.get("detail", "Time-valid for Wed 11-member run; kept out of uniform daily 5-member core schema.")
                excluded_rows.append(
                    {
                        "scope": "wednesday_extra_members",
                        "issue_time_utc": wed_issue.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "imd_date_label": ev["imd_date_label"],
                        "lead_day": k,
                        "member_or_cells": mem,
                        "exclusion_reason": reason,
                        "detail": detail,
                    }
                )

    events_csv_path = processed_dir / "matched_events_summary.csv"
    pd.DataFrame(event_rows).to_csv(events_csv_path, index=False, lineterminator="\n")

    excluded_csv_path = reports_dir / "excluded_cases.csv"
    pd.DataFrame(excluded_rows).to_csv(excluded_csv_path, index=False, lineterminator="\n")

    # Verify uniqueness & completeness via pandas readback
    df_check = pd.read_csv(matched_csv_path)
    unique_case_ids = int(df_check["case_id"].nunique()) if matched_case_count else 0
    idx_audit = _audit_idx_lead_coverage(gefs_dir, active_issue_dates)
    dq_summary = {
        "schema_version": "phase0_matched_v1",
        "deterministic_inputs": {
            "issue_dates_utc": list(active_issue_dates),
            "lead_days_core": list(active_lead_days),
            "core_members": list(CORE_MEMBERS),
            "imd_file": "ind2019_rfp25.nc",
        },
        "counts": {
            "matched_events_count": len(event_rows),
            "valid_cells_per_event": n_valid_cells,
            "matched_grid_cell_rows": matched_case_count,
            "unique_case_ids": unique_case_ids,
            "duplicate_case_ids": matched_case_count - unique_case_ids,
            "excluded_log_entries": len(excluded_rows),
            "masked_imd_cell_events_excluded": n_masked_cells * len(event_rows),
        },
        "data_quality": {
            "nan_in_forecast_members": nan_fcst_count,
            "nan_in_imd_observations": nan_obs_count,
            "negative_obs_count": int((df_check["obs_imd_mm"] < 0).sum()) if matched_case_count else 0,
            "negative_fcst_count": int((df_check["fcst_ens_min_mm"] < 0).sum()) if matched_case_count else 0,
            "min_preclamp_6h_minus_3h_diff_mm": min_quant_diff_observed,
            "global_quantization_clamped_cell_events": total_clamped_global,
            "india_valid_min_preclamp_6h_minus_3h_diff_mm": min_quant_diff_india_observed,
            "india_valid_quantization_clamped_cell_events": total_clamped_india,
            "obs_min_mm": float(df_check["obs_imd_mm"].min()) if matched_case_count else None,
            "obs_max_mm": float(df_check["obs_imd_mm"].max()) if matched_case_count else None,
            "fcst_ens_mean_min_mm": float(df_check["fcst_ens_mean_mm"].min()) if matched_case_count else None,
            "fcst_ens_mean_max_mm": float(df_check["fcst_ens_mean_mm"].max()) if matched_case_count else None,
            "mean_ens_std_mm": float(df_check["fcst_ens_std_mm"].mean()) if matched_case_count else None,
        },
        "idx_ensemble_coverage_audit": idx_audit,
        "artifacts": {
            "matched_cases_csv": {
                "path": str(matched_csv_path),
                "bytes": matched_csv_path.stat().st_size,
                "sha256": _sha256(matched_csv_path),
            },
            "matched_events_summary_csv": {
                "path": str(events_csv_path),
                "bytes": events_csv_path.stat().st_size,
                "sha256": _sha256(events_csv_path),
            },
            "excluded_cases_csv": {
                "path": str(excluded_csv_path),
                "bytes": excluded_csv_path.stat().st_size,
                "sha256": _sha256(excluded_csv_path),
            },
        },
    }
    dq_path = reports_dir / "matched_samples_dq_summary.json"
    dq_path.write_text(json.dumps(dq_summary, indent=2), encoding="utf-8")
    return dq_summary


def main() -> None:
    root = _repo_root()
    parser = argparse.ArgumentParser(description="Generate Phase 0 reproducible matched forecast-verification samples.")
    parser.add_argument("--raw-dir", type=Path, default=root / "data" / "raw" / "phase0_samples")
    parser.add_argument("--processed-dir", type=Path, default=root / "data" / "processed" / "phase0")
    parser.add_argument("--reports-dir", type=Path, default=root / "data" / "reports" / "phase0")
    args = parser.parse_args()

    dq = generate_matched_samples(args.raw_dir, args.processed_dir, args.reports_dir)
    c = dq["counts"]
    print(f"Matched events: {c['matched_events_count']}, matched rows: {c['matched_grid_cell_rows']} "
          f"(unique IDs: {c['unique_case_ids']}, duplicates: {c['duplicate_case_ids']})")
    print(f"matched_cases.csv sha256: {dq['artifacts']['matched_cases_csv']['sha256']}")
    print(f"matched_events_summary.csv sha256: {dq['artifacts']['matched_events_summary_csv']['sha256']}")
    print(f"DQ summary written to {args.reports_dir / 'matched_samples_dq_summary.json'}")


if __name__ == "__main__":
    main()
