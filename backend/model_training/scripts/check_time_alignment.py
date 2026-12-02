"""Phase 0.4 — Time alignment verification between GEFSv12 apcp_sfc and IMD daily rainfall.

Implements strict UTC interval matching between GEFSv12 00 UTC forecast
accumulation messages (encoded as alternating 3-h / 6-h overlapping steps in
Days:1-10 and 6-h steps in Days:10-16) and IMD daily rainfall windows
(08:30 IST to 08:30 IST == 03:00 UTC day D-1 to 03:00 UTC day D).

Rejects non-causal, incomplete, overlapping, or boundary-ambiguous pairings.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import eccodes
import netCDF4
import numpy as np


QUANTIZATION_TOLERANCE_MM = -0.15


@dataclass(frozen=True)
class ForecastStepMeta:
    """Metadata for a single GRIB2 accumulation message."""

    path: Path
    msg_index: int
    issue_utc: dt.datetime
    start_step_h: int
    end_step_h: int
    valid_start_utc: dt.datetime
    valid_end_utc: dt.datetime
    ni: int
    nj: int
    perturbation_number: int


@dataclass(frozen=True)
class ForecastSegment:
    """A non-overlapping 3-h or 6-h forecast segment constructed from GRIB2 messages."""

    start_step_h: int
    end_step_h: int
    operation: str  # "direct" or "subtract_3h_from_6h"
    source_steps: tuple[tuple[int, int], ...]
    ni: int
    nj: int


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def load_imd_time_windows(nc_path: Path) -> list[dict[str, Any]]:
    """Decode IMD TIME axis and derive exact [03:00 UTC D-1, 03:00 UTC D) windows."""
    with netCDF4.Dataset(nc_path, "r") as ds:
        tvar = ds.variables["TIME"]
        raw_vals = tvar[:]
        dates = netCDF4.num2date(raw_vals, tvar.units)
        windows = []
        for idx, d in enumerate(dates):
            cal_date = dt.date(d.year, d.month, d.day)
            end_utc = dt.datetime(d.year, d.month, d.day, 3, 0, 0, tzinfo=dt.timezone.utc)
            start_utc = end_utc - dt.timedelta(hours=24)
            windows.append(
                {
                    "time_index": idx,
                    "original_time_raw": float(raw_vals[idx]),
                    "imd_date_label": cal_date.isoformat(),
                    "obs_start_ist": (start_utc + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M IST"),
                    "obs_end_ist": (end_utc + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M IST"),
                    "window_start_utc": start_utc,
                    "window_end_utc": end_utc,
                }
            )
        return windows


def read_grib2_step_metadata(
    grib_paths: list[Path],
    require_uniform_cycle: bool = True,
) -> list[ForecastStepMeta]:
    """Read GRIB2 step metadata across one or more files for the same issue time and member."""
    records: list[ForecastStepMeta] = []
    seen_steps: dict[tuple[int, int], Path] = {}
    for path in grib_paths:
        with path.open("rb") as fh:
            idx = 0
            while True:
                gid = eccodes.codes_grib_new_from_file(fh)
                if gid is None:
                    break
                idx += 1
                try:
                    data_date = int(eccodes.codes_get(gid, "dataDate"))
                    data_time = int(eccodes.codes_get(gid, "dataTime"))
                    start_h = int(eccodes.codes_get(gid, "startStep"))
                    end_h = int(eccodes.codes_get(gid, "endStep"))
                    ni = int(eccodes.codes_get(gid, "Ni"))
                    nj = int(eccodes.codes_get(gid, "Nj"))
                    pert = int(eccodes.codes_get(gid, "perturbationNumber"))
                finally:
                    eccodes.codes_release(gid)

                y, m, d = data_date // 10000, (data_date % 10000) // 100, data_date % 100
                hh, mm = data_time // 100, data_time % 100
                issue_utc = dt.datetime(y, m, d, hh, mm, 0, tzinfo=dt.timezone.utc)
                if require_uniform_cycle:
                    if records:
                        ref = records[0]
                        if issue_utc != ref.issue_utc:
                            raise ValueError(
                                f"Mixed forecast issue_utc in GRIB2 bundle: expected {ref.issue_utc.isoformat()}, "
                                f"got {issue_utc.isoformat()} in {path.name}"
                            )
                        if pert != ref.perturbation_number:
                            raise ValueError(
                                f"Mixed perturbationNumber in GRIB2 bundle: expected {ref.perturbation_number}, "
                                f"got {pert} in {path.name}"
                            )
                    step_key = (start_h, end_h)
                    if step_key in seen_steps:
                        raise ValueError(
                            f"Duplicate GRIB2 step interval {step_key} across bundle: "
                            f"{seen_steps[step_key].name} and {path.name}"
                        )
                    seen_steps[step_key] = path
                records.append(
                    ForecastStepMeta(
                        path=path,
                        msg_index=idx,
                        issue_utc=issue_utc,
                        start_step_h=start_h,
                        end_step_h=end_h,
                        valid_start_utc=issue_utc + dt.timedelta(hours=start_h),
                        valid_end_utc=issue_utc + dt.timedelta(hours=end_h),
                        ni=ni,
                        nj=nj,
                        perturbation_number=pert,
                    )
                )
    if not records:
        raise ValueError(f"No GRIB2 messages found in {grib_paths}")
    return records


def build_nonoverlapping_segments(steps: list[ForecastStepMeta]) -> dict[tuple[int, int], ForecastSegment]:
    """Convert raw GEFSv12 overlapping 3-h/6-h messages into clean non-overlapping segments.

    Preference is to preserve exact 03 UTC boundaries from Days:1-10:
      - First half of 6-h pair: direct (h, h+3)
      - Second half of 6-h pair: (h, h+6) - (h, h+3)
      - Full 6-h block where interior 03 UTC split is not needed: direct (h, h+6)
    """
    if not steps:
        return {}

    ref_issue = steps[0].issue_utc
    ref_pert = steps[0].perturbation_number
    by_interval: dict[tuple[int, int], ForecastStepMeta] = {}
    for s in steps:
        if s.issue_utc != ref_issue:
            raise ValueError(f"Mixed issue_utc in segments input: {s.issue_utc.isoformat()} != {ref_issue.isoformat()}")
        if s.perturbation_number != ref_pert:
            raise ValueError(
                f"Mixed perturbation_number in segments input: {s.perturbation_number} != {ref_pert}"
            )
        key = (s.start_step_h, s.end_step_h)
        if key in by_interval:
            prev = by_interval[key]
            raise ValueError(
                f"Duplicate step interval {key} in segments input ({prev.path.name} vs {s.path.name})"
            )
        by_interval[key] = s
    segments: dict[tuple[int, int], ForecastSegment] = {}

    for (s, e), meta in sorted(by_interval.items()):
        width = e - s
        if width == 3:
            segments[(s, e)] = ForecastSegment(
                start_step_h=s,
                end_step_h=e,
                operation="direct",
                source_steps=((s, e),),
                ni=meta.ni,
                nj=meta.nj,
            )
            if (s, s + 6) in by_interval:
                m6 = by_interval[(s, s + 6)]
                if (m6.ni, m6.nj) == (meta.ni, meta.nj):
                    segments[(s + 3, s + 6)] = ForecastSegment(
                        start_step_h=s + 3,
                        end_step_h=s + 6,
                        operation="subtract_3h_from_6h",
                        source_steps=((s, s + 6), (s, e)),
                        ni=meta.ni,
                        nj=meta.nj,
                    )
        elif width == 6:
            segments[(s, e)] = ForecastSegment(
                start_step_h=s,
                end_step_h=e,
                operation="direct",
                source_steps=((s, e),),
                ni=meta.ni,
                nj=meta.nj,
            )
    return segments


def match_forecast_to_imd_window(
    issue_utc: dt.datetime,
    segments: dict[tuple[int, int], ForecastSegment],
    imd_window: dict[str, Any],
    strict_00utc: bool = True,
) -> dict[str, Any]:
    """Attempt exact, causal 24-hour matching between forecast segments and an IMD window."""
    w_start: dt.datetime = imd_window["window_start_utc"]
    w_end: dt.datetime = imd_window["window_end_utc"]
    imd_label: str = imd_window["imd_date_label"]

    req_start_h = int((w_start - issue_utc).total_seconds() // 3600)
    req_end_h = int((w_end - issue_utc).total_seconds() // 3600)
    # Explicit calendar-day lead label relative to issue date (valid even across non-00Z hours)
    lead_day = (w_end.date() - issue_utc.date()).days

    base = {
        "issue_utc": issue_utc.isoformat(),
        "imd_date_label": imd_label,
        "imd_window_utc": f"{w_start.isoformat()} .. {w_end.isoformat()}",
        "required_step_window_h": [req_start_h, req_end_h],
        "lead_day": lead_day,
    }

    if strict_00utc and (issue_utc.hour != 0 or issue_utc.minute != 0):
        return {
            **base,
            "status": "REJECTED",
            "reason": "UNSUPPORTED_NON_00UTC_ISSUE_CYCLE",
            "detail": f"GEFSv12 Reforecast matcher expects 00:00 UTC issue cycle, got {issue_utc.isoformat()}.",
            "segments": [],
        }

    if req_start_h < 0:
        return {
            **base,
            "status": "REJECTED",
            "reason": "NON_CAUSAL_PRE_ISSUE_WINDOW",
            "detail": f"IMD window starts {abs(req_start_h)}h before forecast issue_utc.",
            "segments": [],
        }

    if (req_end_h - req_start_h) != 24:
        return {
            **base,
            "status": "REJECTED",
            "reason": "INVALID_WINDOW_DURATION",
            "detail": f"Expected 24h window, got {req_end_h - req_start_h}h.",
            "segments": [],
        }

    # Exact greedy contiguous partition preferring 6-h direct segments over split 3-h pairs
    # whenever a 6-h direct segment fits completely inside [req_start_h, req_end_h].
    chosen: list[ForecastSegment] = []
    cur = req_start_h
    while cur < req_end_h:
        if (cur, cur + 6) in segments and cur + 6 <= req_end_h:
            chosen.append(segments[(cur, cur + 6)])
            cur += 6
        elif (cur, cur + 3) in segments and cur + 3 <= req_end_h:
            chosen.append(segments[(cur, cur + 3)])
            cur += 3
        else:
            missing_end = min(cur + 3, req_end_h)
            reason = (
                "MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE"
                if cur >= 240 or missing_end > 240
                else "TRUNCATED_OR_MISSING_FORECAST_STEP"
            )
            return {
                **base,
                "status": "REJECTED",
                "reason": reason,
                "detail": f"No exact forecast segment covering step [{cur}, {missing_end}]h (archived steps end or lack 3h resolution).",
                "segments": [
                    {
                        "step": f"{sg.start_step_h}-{sg.end_step_h}",
                        "op": sg.operation,
                        "grid": f"{sg.nj}x{sg.ni}",
                    }
                    for sg in chosen
                ],
            }

    grids = {(sg.nj, sg.ni) for sg in chosen}
    if len(grids) != 1:
        return {
            **base,
            "status": "REJECTED",
            "reason": "MIXED_SPATIAL_GRID_IN_WINDOW",
            "detail": f"Window mixes incompatible grids {sorted(grids)}.",
            "segments": [],
        }

    nj, ni = next(iter(grids))
    return {
        **base,
        "status": "VALID",
        "reason": "EXACT_24H_03UTC_MATCH",
        "grid_shape": [nj, ni],
        "segments": [
            {
                "step": f"{sg.start_step_h}-{sg.end_step_h}",
                "op": sg.operation,
                "sources": [f"{a}-{b}" for a, b in sg.source_steps],
            }
            for sg in chosen
        ],
    }


def compute_segment_field_with_stats(
    grib_values: dict[tuple[int, int], np.ndarray],
    seg: ForecastSegment,
) -> tuple[np.ndarray, float, np.ndarray | None]:
    """Evaluate a ForecastSegment array (mm), min pre-clamp value, and optional raw diff array."""
    if seg.operation == "direct":
        arr = grib_values[seg.source_steps[0]].astype(np.float64)
        return arr, float(arr.min()), None
    if seg.operation == "subtract_3h_from_6h":
        v6 = grib_values[seg.source_steps[0]].astype(np.float64)
        v3 = grib_values[seg.source_steps[1]].astype(np.float64)
        diff = v6 - v3
        min_raw = float(diff.min())
        if min_raw < QUANTIZATION_TOLERANCE_MM:
            raise ValueError(
                f"Unexpected negative subtraction {min_raw:.4f} mm in {seg.source_steps}; exceeds quantization tolerance"
            )
        return np.clip(diff, 0.0, None), min_raw, diff
    raise ValueError(f"Unknown segment operation: {seg.operation}")


def compute_segment_field(grib_values: dict[tuple[int, int], np.ndarray], seg: ForecastSegment) -> tuple[np.ndarray, float]:
    """Evaluate a ForecastSegment array (mm) and report minimum pre-clamp subtraction residual."""
    clipped, min_raw, _ = compute_segment_field_with_stats(grib_values, seg)
    return clipped, min_raw


def load_grib2_values_map(
    grib_paths: list[Path],
    require_uniform_cycle: bool = True,
) -> dict[tuple[int, int], np.ndarray]:
    """Load {(startStep, endStep): 2D array} from GRIB2 file(s) with collision & cycle guards."""
    out: dict[tuple[int, int], np.ndarray] = {}
    ref_cycle: tuple[int, int, int] | None = None
    for path in grib_paths:
        with path.open("rb") as fh:
            while True:
                gid = eccodes.codes_grib_new_from_file(fh)
                if gid is None:
                    break
                try:
                    data_date = int(eccodes.codes_get(gid, "dataDate"))
                    data_time = int(eccodes.codes_get(gid, "dataTime"))
                    pert = int(eccodes.codes_get(gid, "perturbationNumber"))
                    s = int(eccodes.codes_get(gid, "startStep"))
                    e = int(eccodes.codes_get(gid, "endStep"))
                    ni = int(eccodes.codes_get(gid, "Ni"))
                    nj = int(eccodes.codes_get(gid, "Nj"))
                    vals = eccodes.codes_get_values(gid).reshape((nj, ni))
                finally:
                    eccodes.codes_release(gid)

                if require_uniform_cycle:
                    cur_cycle = (data_date, data_time, pert)
                    if ref_cycle is None:
                        ref_cycle = cur_cycle
                    elif cur_cycle != ref_cycle:
                        raise ValueError(
                            f"Mixed issue/member cycle in load_grib2_values_map: expected {ref_cycle}, "
                            f"got {cur_cycle} in {path.name}"
                        )
                    if (s, e) in out:
                        raise ValueError(
                            f"Duplicate GRIB2 interval {(s, e)} encountered in {path.name}; refusing silent overwrite"
                        )
                out[(s, e)] = vals
    if not out:
        raise ValueError(f"No GRIB2 fields loaded from {grib_paths}")
    return out


def quantify_00z_vs_03z_sensitivity(
    grib_path: Path,
    segments: dict[tuple[int, int], ForecastSegment],
) -> dict[str, Any]:
    """Compare exact [3, 27]h (03Z-03Z) vs naive [0, 24]h (00Z-00Z) over India bbox."""
    vals_map = load_grib2_values_map([grib_path])
    # India lat/lon slice in GEFSv12: lat 90 -> -90 (step -0.25), lon 0 -> 359.75 (step 0.25)
    # 6.5N..38.5N -> rows (90-38.5)/0.25=206 .. (90-6.5)/0.25=334; 66.5E..100E -> cols 266..400
    lat_slice = slice(206, 335)
    lon_slice = slice(266, 401)

    f_03_27 = np.zeros((129, 135), dtype=np.float64)
    for seg_key in [(3, 6), (6, 12), (12, 18), (18, 24), (24, 27)]:
        fld, _ = compute_segment_field(vals_map, segments[seg_key])
        f_03_27 += fld[lat_slice, lon_slice]

    f_00_24 = np.zeros((129, 135), dtype=np.float64)
    for seg_key in [(0, 6), (6, 12), (12, 18), (18, 24)]:
        fld, _ = compute_segment_field(vals_map, segments[seg_key])
        f_00_24 += fld[lat_slice, lon_slice]

    abs_diff = np.abs(f_03_27 - f_00_24)
    return {
        "file": grib_path.name,
        "india_bbox_mean_03_27_mm": float(f_03_27.mean()),
        "india_bbox_mean_00_24_mm": float(f_00_24.mean()),
        "india_bbox_mae_shift_mm": float(abs_diff.mean()),
        "india_bbox_max_abs_shift_mm": float(abs_diff.max()),
        "cells_differing_gt_10mm": int(np.sum(abs_diff > 10.0)),
    }


def evaluate_lead_against_imd(
    issue_utc: dt.datetime,
    segments: dict[tuple[int, int], ForecastSegment],
    imd_by_date: dict[str, dict[str, Any]],
    lead_day: int,
) -> dict[str, Any]:
    """Match a given lead day safely, handling year boundaries missing from a single-year NetCDF."""
    target_date = (issue_utc + dt.timedelta(days=lead_day)).date().isoformat()
    imd_window = imd_by_date.get(target_date)
    if imd_window is None:
        w_end = dt.datetime.combine(
            (issue_utc + dt.timedelta(days=lead_day)).date(),
            dt.time(3, 0),
            tzinfo=dt.timezone.utc,
        )
        w_start = w_end - dt.timedelta(hours=24)
        req_start_h = int((w_start - issue_utc).total_seconds() // 3600)
        req_end_h = int((w_end - issue_utc).total_seconds() // 3600)
        return {
            "issue_utc": issue_utc.isoformat(),
            "imd_date_label": target_date,
            "imd_window_utc": f"{w_start.isoformat()} .. {w_end.isoformat()}",
            "required_step_window_h": [req_start_h, req_end_h],
            "lead_day": lead_day,
            "status": "REJECTED",
            "reason": "MISSING_IMD_VERIFICATION_DATE",
            "detail": f"Verification date {target_date} not present in loaded IMD dataset.",
            "segments": [],
        }
    return match_forecast_to_imd_window(issue_utc, segments, imd_window)


def run_time_alignment_check(raw_dir: Path, report_out: Path) -> dict[str, Any]:
    """Test time alignment across full 1-16d run and all Phase 0 member subsets."""
    imd_windows = load_imd_time_windows(raw_dir / "imd_rainfall" / "ind2019_rfp25.nc")
    imd_by_date = {w["imd_date_label"]: w for w in imd_windows}

    gefs_dir = raw_dir / "gefsv12_reforecast"
    full_paths = [
        gefs_dir / "Days_1-10__apcp_sfc_2019070900_c00.grib2",
        gefs_dir / "Days_10-16__apcp_sfc_2019070900_c00.grib2",
    ]
    full_steps = read_grib2_step_metadata(full_paths)
    full_segments = build_nonoverlapping_segments(full_steps)
    full_issue = full_steps[0].issue_utc

    full_evaluations = [evaluate_lead_against_imd(full_issue, full_segments, imd_by_date, k) for k in range(0, 17)]

    subset_evaluations = []
    for gpath in sorted(gefs_dir.glob("subset_*.grib2")):
        steps = read_grib2_step_metadata([gpath])
        segs = build_nonoverlapping_segments(steps)
        issue = steps[0].issue_utc
        pert = steps[0].perturbation_number
        evals = [evaluate_lead_against_imd(issue, segs, imd_by_date, k) for k in range(0, 6)]
        subset_evaluations.append(
            {
                "file": gpath.name,
                "issue_utc": issue.isoformat(),
                "perturbation_number": pert,
                "valid_lead_days": [e["lead_day"] for e in evals if e["status"] == "VALID"],
                "rejected_lead_days": [
                    {"lead_day": e["lead_day"], "reason": e["reason"]}
                    for e in evals
                    if e["status"] == "REJECTED"
                ],
            }
        )

    sensitivity = quantify_00z_vs_03z_sensitivity(full_paths[0], full_segments)

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "imd_time_convention": {
            "source_units": "days since 1900-12-31 00:00:00 (calendar date label)",
            "physical_accumulation_ist": "08:30 IST (D-1) to 08:30 IST (D)",
            "physical_accumulation_utc": "03:00 UTC (D-1) to 03:00 UTC (D)",
            "sample_count_days": len(imd_windows),
        },
        "full_run_2019070900_c00_d1_to_d16": {
            "valid_count": sum(1 for e in full_evaluations if e["status"] == "VALID"),
            "rejected_count": sum(1 for e in full_evaluations if e["status"] == "REJECTED"),
            "evaluations": full_evaluations,
        },
        "subset_files_evaluation": subset_evaluations,
        "phase_shift_sensitivity_00z_vs_03z_lead1": sensitivity,
    }
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    root = _repo_root()
    parser = argparse.ArgumentParser(description="Validate Phase 0 time alignment rules on real samples.")
    parser.add_argument("--raw-dir", type=Path, default=root / "data" / "raw" / "phase0_samples")
    parser.add_argument(
        "--report-out",
        type=Path,
        default=root / "data" / "reports" / "phase0" / "time_alignment_report.json",
    )
    args = parser.parse_args()
    report = run_time_alignment_check(args.raw_dir, args.report_out)

    full = report["full_run_2019070900_c00_d1_to_d16"]
    print(f"Full 1-16d run (2019070900 c00): valid={full['valid_count']}, rejected={full['rejected_count']}")
    for ev in full["evaluations"]:
        print(f"  Lead {ev['lead_day']:2d} ({ev['imd_date_label']}): {ev['status']:8s} | {ev['reason']} | req={ev['required_step_window_h']}")
    sens = report["phase_shift_sensitivity_00z_vs_03z_lead1"]
    print(f"00Z vs 03Z shift sensitivity (India bbox, Lead 1): MAE={sens['india_bbox_mae_shift_mm']:.3f} mm, "
          f"max={sens['india_bbox_max_abs_shift_mm']:.2f} mm, cells>10mm={sens['cells_differing_gt_10mm']}")
    print(f"Subsets checked: {len(report['subset_files_evaluation'])}")
    print(f"Report written: {args.report_out}")


if __name__ == "__main__":
    main()
