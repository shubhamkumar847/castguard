"""Independent quality-check and causality validator for point-scale dataset v1.

Verifies schema, exact spatial/temporal alignment, GRIB2 component arithmetic,
absence of missing/invalid/duplicate rows in the clean dataset, chronological
split separation, single inclusion of the 2019-07-10 smoke case in test, and
absence of unauthorized bust/P(BUST)/warning fields.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV_PATH = ROOT / "data/processed/point_dataset_v1_2010_2019_26.5N_88.75E.csv"
ALL_CSV_PATH = ROOT / "data/processed/point_dataset_v1_2010_2019_26.5N_88.75E_all.csv"
COVERAGE_REPORT_PATH = ROOT / "data/DATASET_V1_COVERAGE_REPORT.json"

FORBIDDEN_COLUMNS = {
    "bust_label",
    "bust_threshold",
    "p_bust",
    "operational_score",
    "flood_probability",
    "warning",
}


def validate_dataset(clean_path: Path = CLEAN_CSV_PATH, all_path: Path = ALL_CSV_PATH) -> dict:
    errors: list[str] = []

    if not clean_path.exists():
        raise FileNotFoundError(f"Clean dataset missing: {clean_path}")
    if not all_path.exists():
        raise FileNotFoundError(f"Full audit dataset missing: {all_path}")

    with clean_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        clean_rows = list(reader)

    with all_path.open("r", encoding="utf-8", newline="") as f:
        all_rows = list(csv.DictReader(f))

    forbidden_present = sorted(FORBIDDEN_COLUMNS.intersection(fieldnames))
    if forbidden_present:
        errors.append(f"Forbidden unauthorized columns present: {forbidden_present}")

    if not clean_rows:
        errors.append("Clean dataset has 0 rows")

    seen_case_ids: set[str] = set()
    seen_issue_times: set[str] = set()
    seen_valid_dates: set[str] = set()
    split_years: dict[str, set[int]] = {"train": set(), "validation": set(), "test": set()}
    smoke_rows: list[dict] = []

    for idx, r in enumerate(clean_rows, start=1):
        cid = r["case_id"]
        issue_ts = r["issue_time_utc"]
        valid_d = r["valid_date_imd"]
        v_start = r["valid_start_utc"]
        v_end = r["valid_end_utc"]
        split = r["split"]
        yr = int(r["valid_year"])
        mo = int(r["valid_month"])

        if cid in seen_case_ids:
            errors.append(f"Row {idx}: duplicate case_id {cid}")
        seen_case_ids.add(cid)
        if issue_ts in seen_issue_times:
            errors.append(f"Row {idx}: duplicate issue_time_utc {issue_ts}")
        seen_issue_times.add(issue_ts)
        if valid_d in seen_valid_dates:
            errors.append(f"Row {idx}: duplicate valid_date_imd {valid_d}")
        seen_valid_dates.add(valid_d)

        if r["included_in_modeling"] != "true":
            errors.append(f"Row {idx}: clean row has included_in_modeling={r['included_in_modeling']}")
        if mo not in (6, 7, 8, 9):
            errors.append(f"Row {idx}: unexpected valid_month={mo}")
        if r["units"] != "mm":
            errors.append(f"Row {idx}: unexpected units={r['units']}")

        # Exact point alignment
        for k_lat, k_lon in (("lat", "lon"), ("gefs_lat", "gefs_lon"), ("imd_lat", "imd_lon")):
            lat_v = float(r[k_lat])
            lon_v = float(r[k_lon])
            if abs(lat_v - 26.5) > 1e-6 or abs(lon_v - 88.75) > 1e-6:
                errors.append(f"Row {idx}: coordinate mismatch in {k_lat}/{k_lon}: ({lat_v}, {lon_v})")

        # Exact 24h temporal alignment: issue_time (D-1 00Z) + 3h == valid_start (D-1 03Z), +27h == valid_end (D 03Z)
        t_issue = dt.datetime.fromisoformat(issue_ts.replace("Z", "+00:00"))
        t_start = dt.datetime.fromisoformat(v_start.replace("Z", "+00:00"))
        t_end = dt.datetime.fromisoformat(v_end.replace("Z", "+00:00"))
        if t_start - t_issue != dt.timedelta(hours=3):
            errors.append(f"Row {idx}: valid_start != issue_time + 3h ({issue_ts} vs {v_start})")
        if t_end - t_start != dt.timedelta(hours=24):
            errors.append(f"Row {idx}: valid duration != 24h ({v_start} to {v_end})")
        if t_end.date().isoformat() != valid_d or t_end.hour != 3:
            errors.append(f"Row {idx}: valid_end mismatch with valid_date_imd ({v_end} vs {valid_d})")

        # Numeric finiteness, non-negativity, and arithmetic consistency
        fcst_parts = [
            float(r["fcst_3_6h_mm"]),
            float(r["fcst_6_12h_mm"]),
            float(r["fcst_12_18h_mm"]),
            float(r["fcst_18_24h_mm"]),
            float(r["fcst_24_27h_mm"]),
        ]
        fcst_0_3 = float(r["fcst_0_3h_mm"])
        fcst_0_6 = float(r["fcst_0_6h_mm"])
        fcst_tot = float(r["forecast_mm"])
        obs = float(r["observed_mm"])
        serr = float(r["signed_error_mm"])
        aerr = float(r["abs_error_mm"])

        all_nums = fcst_parts + [fcst_0_3, fcst_0_6, fcst_tot, obs, serr, aerr]
        if any(not math.isfinite(x) for x in all_nums):
            errors.append(f"Row {idx}: non-finite numeric value")
        if any(x < -1e-6 for x in fcst_parts + [fcst_0_3, fcst_0_6, fcst_tot, obs, aerr]):
            errors.append(f"Row {idx}: negative precipitation or abs_error value")
        if abs(sum(fcst_parts) - fcst_tot) > 1e-4:
            errors.append(f"Row {idx}: forecast_mm ({fcst_tot}) != sum of components ({sum(fcst_parts)})")
        if abs((fcst_tot - obs) - serr) > 1e-4:
            errors.append(f"Row {idx}: signed_error_mm mismatch ({serr} vs {fcst_tot - obs})")
        if abs(abs(serr) - aerr) > 1e-4:
            errors.append(f"Row {idx}: abs_error_mm mismatch ({aerr} vs {abs(serr)})")

        if split not in split_years:
            errors.append(f"Row {idx}: invalid split {split}")
        else:
            split_years[split].add(yr)

        if issue_ts == "2019-07-10T00:00:00Z":
            smoke_rows.append(r)

    # Chronological split boundary check (2010-2019 schedule)
    if split_years["train"] and max(split_years["train"]) > 2016:
        errors.append(f"Train split contains year > 2016: {sorted(split_years['train'])}")
    if split_years["validation"] and split_years["validation"] != {2017}:
        errors.append(f"Validation split expected {{2017}}, got {sorted(split_years['validation'])}")
    if split_years["test"] and min(split_years["test"]) < 2018:
        errors.append(f"Test split contains year < 2018: {sorted(split_years['test'])}")
    if (
        (split_years["train"] & split_years["validation"])
        or (split_years["train"] & split_years["test"])
        or (split_years["validation"] & split_years["test"])
    ):
        errors.append(f"Overlapping years across splits: {split_years}")

    # Smoke case check
    if len(smoke_rows) != 1:
        errors.append(f"Expected 2019-07-10 smoke case exactly once in clean dataset, found {len(smoke_rows)}")
    else:
        sm = smoke_rows[0]
        if sm["split"] != "test":
            errors.append(f"Smoke case split is {sm['split']}, expected test")
        if abs(float(sm["forecast_mm"]) - 42.39) > 1e-3:
            errors.append(f"Smoke case forecast_mm={sm['forecast_mm']}, expected ~42.39")
        if abs(float(sm["observed_mm"]) - 43.4558) > 1e-3:
            errors.append(f"Smoke case observed_mm={sm['observed_mm']}, expected ~43.4558")

    summary = {
        "status": "PASS" if not errors else "FAIL",
        "scheduled_rows": len(all_rows),
        "clean_rows": len(clean_rows),
        "excluded_rows": len(all_rows) - len(clean_rows),
        "split_counts": {
            sp: sum(1 for r in clean_rows if r["split"] == sp) for sp in ("train", "validation", "test")
        },
        "split_years": {sp: sorted(yrs) for sp, yrs in split_years.items()},
        "smoke_case_verified": len(smoke_rows) == 1 and not any("Smoke case" in e for e in errors),
        "errors": errors,
    }
    return summary


def main() -> int:
    summary = validate_dataset()
    print(json.dumps(summary, indent=2))
    if summary["status"] != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
