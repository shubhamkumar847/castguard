"""Independent QC and integrity validator for local-only area-based dataset v2.

Scope: Exploratory retrospective rainfall error-estimation experiment ONLY;
not flood prediction, not P(BUST), and not operational skill.

Verifies:
- Exact 25 distinct non-overlapping HydroBASINS areas (only L7 4070912240 labelled Teesta basin)
- Exact 1 row per area x valid date (no duplicates, no missing/NaN/negative values in clean CSV)
- Exact 24h valid interval (+3h to +27h from 00Z issue time, ending 03Z on valid_date_imd)
- Exact component sum arithmetic and target arithmetic (abs_error_mm = abs(forecast_mm - observed_mm))
- Strict chronological splits with ALL 25 areas on the same date assigned to the same split
- Zero unauthorized bust/P(BUST)/flood-warning columns
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data/processed/area_manifest_v2_25subbasins.json"
CLEAN_CSV_PATH = ROOT / "data/processed/area_dataset_v2_2010_2019_25subbasins.csv"
ALL_CSV_PATH = ROOT / "data/processed/area_dataset_v2_2010_2019_25subbasins_all.csv"

FORBIDDEN_COLUMNS = {
    "bust_label",
    "bust_threshold",
    "p_bust",
    "operational_score",
    "flood_probability",
    "warning",
    "danger_level",
}


def validate_v2() -> dict:
    errors: list[str] = []

    for p in (MANIFEST_PATH, CLEAN_CSV_PATH, ALL_CSV_PATH):
        if not p.exists():
            raise FileNotFoundError(f"Missing v2 local artifact: {p}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if manifest["area_count"] != 25:
        errors.append(f"Manifest area_count={manifest['area_count']}, expected 25")
    if manifest["pairwise_cell_overlaps"] != 0:
        errors.append(f"Manifest reports pairwise_cell_overlaps={manifest['pairwise_cell_overlaps']}")

    # Verify only 4070912240 is labelled Teesta basin
    teesta_labelled = [
        a["hybas_id"] for a in manifest["areas"] if "teesta" in a["area_label"].lower()
    ]
    if teesta_labelled != [4070912240]:
        errors.append(f"Unexpected Teesta labels in manifest: {teesta_labelled}")

    with CLEAN_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        clean_rows = list(reader)

    with ALL_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        all_rows = list(csv.DictReader(f))

    forbidden = sorted(FORBIDDEN_COLUMNS.intersection(fieldnames))
    if forbidden:
        errors.append(f"Forbidden columns present: {forbidden}")

    seen_case_ids: set[str] = set()
    seen_area_dates: set[tuple[str, str]] = set()
    date_to_splits: dict[str, set[str]] = defaultdict(set)
    split_years: dict[str, set[int]] = {"train": set(), "validation": set(), "test": set()}
    area_counts: dict[str, int] = defaultdict(int)
    max_comp_err = 0.0
    max_targ_err = 0.0

    for idx, r in enumerate(clean_rows, start=1):
        cid = r["case_id"]
        aid = r["area_id"]
        vd = r["valid_date_imd"]
        sp = r["split"]
        yr = int(r["valid_year"])
        mo = int(r["valid_month"])

        if cid in seen_case_ids:
            errors.append(f"Row {idx}: duplicate case_id {cid}")
        seen_case_ids.add(cid)
        if (aid, vd) in seen_area_dates:
            errors.append(f"Row {idx}: duplicate (area_id, valid_date_imd) ({aid}, {vd})")
        seen_area_dates.add((aid, vd))
        area_counts[aid] += 1
        date_to_splits[vd].add(sp)

        if r["included_in_modeling"] != "true":
            errors.append(f"Row {idx}: clean row has included_in_modeling={r['included_in_modeling']}")
        if mo not in (6, 7, 8, 9):
            errors.append(f"Row {idx}: unexpected valid_month={mo}")
        if r["units"] != "mm":
            errors.append(f"Row {idx}: unexpected units={r['units']}")
        if float(r["max_grid_match_dist_deg"]) > 1e-6:
            errors.append(f"Row {idx}: grid match distance > 0: {r['max_grid_match_dist_deg']}")
        if float(r["imd_valid_fraction"]) < 0.80:
            errors.append(f"Row {idx}: imd_valid_fraction < 0.80: {r['imd_valid_fraction']}")

        # Temporal check (spot-check every row cleanly via ISO strings + parsed hours)
        t_issue = dt.datetime.fromisoformat(r["issue_time_utc"].replace("Z", "+00:00"))
        t_start = dt.datetime.fromisoformat(r["valid_start_utc"].replace("Z", "+00:00"))
        t_end = dt.datetime.fromisoformat(r["valid_end_utc"].replace("Z", "+00:00"))
        if t_start - t_issue != dt.timedelta(hours=3) or t_end - t_start != dt.timedelta(hours=24):
            errors.append(f"Row {idx}: invalid temporal window ({r['issue_time_utc']} -> {r['valid_start_utc']}/{r['valid_end_utc']})")
        if t_end.date().isoformat() != vd or t_end.hour != 3:
            errors.append(f"Row {idx}: valid_end mismatch ({r['valid_end_utc']} vs {vd})")

        parts = [
            float(r["fcst_3_6h_mm"]),
            float(r["fcst_6_12h_mm"]),
            float(r["fcst_12_18h_mm"]),
            float(r["fcst_18_24h_mm"]),
            float(r["fcst_24_27h_mm"]),
        ]
        fcst = float(r["forecast_mm"])
        obs = float(r["observed_mm"])
        serr = float(r["signed_error_mm"])
        aerr = float(r["abs_error_mm"])

        if any(not math.isfinite(x) for x in parts + [fcst, obs, serr, aerr]):
            errors.append(f"Row {idx}: non-finite numeric value")
        if any(x < -1e-6 for x in parts + [fcst, obs, aerr]):
            errors.append(f"Row {idx}: negative precipitation or abs_error")

        ce = abs(sum(parts) - fcst)
        te = abs(abs(fcst - obs) - aerr)
        max_comp_err = max(max_comp_err, ce)
        max_targ_err = max(max_targ_err, te)
        if ce > 1e-4:
            errors.append(f"Row {idx}: component sum mismatch ({ce})")
        if abs((fcst - obs) - serr) > 1e-4 or te > 1e-4:
            errors.append(f"Row {idx}: target arithmetic mismatch ({te})")

        if sp not in split_years:
            errors.append(f"Row {idx}: invalid split {sp}")
        else:
            split_years[sp].add(yr)

        if len(errors) >= 25:
            errors.append("Stopped collecting further errors after 25 failures")
            break

    # Verify every date belongs to exactly ONE split across all areas
    multi_split_dates = [d for d, sps in date_to_splits.items() if len(sps) != 1]
    if multi_split_dates:
        errors.append(f"Dates assigned to multiple splits: {multi_split_dates[:5]}")

    if split_years["train"] != set(range(2010, 2017)):
        errors.append(f"Unexpected train years: {sorted(split_years['train'])}")
    if split_years["validation"] != {2017}:
        errors.append(f"Unexpected validation years: {sorted(split_years['validation'])}")
    if split_years["test"] != {2018, 2019}:
        errors.append(f"Unexpected test years: {sorted(split_years['test'])}")
    if len(area_counts) != 25:
        errors.append(f"Expected 25 distinct areas in clean CSV, found {len(area_counts)}")

    summary = {
        "status": "PASS" if not errors else "FAIL",
        "distinct_areas": len(area_counts),
        "unique_valid_dates": len(date_to_splits),
        "scheduled_rows": len(all_rows),
        "clean_rows": len(clean_rows),
        "excluded_rows": len(all_rows) - len(clean_rows),
        "all_dates_single_split": len(multi_split_dates) == 0,
        "split_row_counts": {sp: sum(1 for r in clean_rows if r["split"] == sp) for sp in ("train", "validation", "test")},
        "split_unique_dates": {
            sp: len({r["valid_date_imd"] for r in clean_rows if r["split"] == sp}) for sp in ("train", "validation", "test")
        },
        "max_component_sum_diff": round(max_comp_err, 8),
        "max_target_arith_diff": round(max_targ_err, 8),
        "errors": errors,
    }
    return summary


def main() -> int:
    summary = validate_v2()
    print(json.dumps(summary, indent=2))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
