"""Build local-only area-based rainfall forecast-error dataset v2 (25 HydroBASINS sub-basins).

Scope: Exploratory retrospective rainfall error-estimation experiment ONLY;
not flood prediction, not P(BUST), and not operational skill.

Path A — Stage 1 dataset construction and QC ONLY:
- Reuses existing local cached files only (ZERO weather redownloading):
    * data/raw/hydrobasins/hybas_as_lev06_v1c.zip & hybas_as_lev07_v1c.zip
    * data/raw/imd/ind2010_rfp25.nc .. ind2019_rfp25.nc
    * data/raw/gefsv12_subset/ (1,219 dates) + data/raw/gefsv12/2019071000/c00/ (1 date)
- Pre-specified, performance-blind 25-sub-basin manifest in Northeast/Eastern India:
    * Study box centroid in [84.0E..97.5E, 21.0N..29.5N]
    * IMD-valid cell fraction >= 0.80 across 2010-2019 Jun-Sep
    * IMD-valid cell count >= 12 common 0.25-deg cells
    * All 24 qualifying HydroBASINS v1.c Level-6 polygons + Level-7 Teesta basin (4070912240),
      whose Level-6 parent (4060956230) failed the >= 0.80 rule -> 0 geometric overlap.
- Aggregation: Cosine-latitude-weighted rainfall over common, IMD-valid 0.25-deg grid cells
  whose centres fall inside each HydroBASINS polygon (identical cells/weights for GEFS c00
  +3h..+27h and IMD RF25).
- All outputs remain strictly local and gitignored under data/processed/.
- Preserves v1 dataset, reports, and model completely unchanged.
- Does NOT train a model, define bust thresholds/P(BUST), or claim operational/flood skill.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import scipy.io

ROOT = Path(__file__).resolve().parents[1]
RAW_IMD_DIR = ROOT / "data/raw/imd"
RAW_GEFS_SUBSET_DIR = ROOT / "data/raw/gefsv12_subset"
EXISTING_SMOKE_GRIB = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2"
EXISTING_SMOKE_IDX = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2.idx"
HB_L6_ZIP = ROOT / "data/raw/hydrobasins/hybas_as_lev06_v1c.zip"
HB_L7_ZIP = ROOT / "data/raw/hydrobasins/hybas_as_lev07_v1c.zip"

PROCESSED_DIR = ROOT / "data/processed"
MANIFEST_PATH = PROCESSED_DIR / "area_manifest_v2_25subbasins.json"
ALL_CSV_PATH = PROCESSED_DIR / "area_dataset_v2_2010_2019_25subbasins_all.csv"
CLEAN_CSV_PATH = PROCESSED_DIR / "area_dataset_v2_2010_2019_25subbasins.csv"
QC_REPORT_PATH = PROCESSED_DIR / "AREA_DATASET_V2_QC_REPORT.json"

START_YEAR = 2010
END_YEAR = 2019
MIN_IMD_VALID_FRACTION = 0.80
MIN_IMD_VALID_CELLS = 12
LON_MIN, LON_MAX = 84.0, 97.5
LAT_MIN, LAT_MAX = 21.0, 29.5
TEESTA_L7_HYBAS_ID = 4070912240

# Descriptive geographic labels (strictly non-Teesta except Level-7 Teesta 4070912240)
AREA_LABELS: dict[int, tuple[str, str]] = {
    4070912240: ("Teesta_L7", "Teesta basin (Sikkim-North Bengal, HydroBASINS L7)"),
    4060865930: ("Brahmaputra", "Brahmaputra - Upper Assam / Dibrugarh-Lohit-Siang reach"),
    4060884570: ("Brahmaputra", "Brahmaputra - Central Assam / Kopili-Karbi Anglong"),
    4060838850: ("Brahmaputra", "Brahmaputra - Upper Arunachal / Siang-Dibang"),
    4060900680: ("Brahmaputra", "Brahmaputra - Lower Assam / Goalpara-Manas reach"),
    4060870190: ("Brahmaputra", "Brahmaputra - Dhansiri (Assam-Nagaland)"),
    4060835610: ("Brahmaputra", "Brahmaputra - Lohit / Eastern Arunachal"),
    4060836200: ("Brahmaputra", "Brahmaputra - Subansiri (Arunachal)"),
    4060872230: ("Brahmaputra", "Brahmaputra - Jia Bharali / Kameng (Assam-Arunachal)"),
    4060949690: ("Barak_Meghna", "Barak-Meghna - Tripura / Lower Barak-Manu"),
    4060929440: ("Barak_Meghna", "Barak-Meghna - Southern Barak / Mizoram-Cachar"),
    4060947390: ("Barak_Meghna", "Barak-Meghna - Upper Barak (Manipur-Assam)"),
    4060914430: ("Lower_Ganga", "Lower Ganga - Punpun-Phalgu / South Bihar-Jharkhand"),
    4060909770: ("Lower_Ganga", "Lower Ganga - Burhi Gandak-Bagmati (North Bihar)"),
    4060914420: ("Lower_Ganga", "Lower Ganga - Central Bihar / Patna-Ganga reach"),
    4060921230: ("Lower_Ganga", "Lower Ganga - Mahananda plains (Bihar-North Bengal)"),
    4060911800: ("Lower_Ganga", "Lower Ganga - Lower Kosi-Kamla plains (Bihar)"),
    4060901850: ("Lower_Ganga", "Lower Ganga - Lower Gandak (NW Bihar-E. UP border)"),
    4060911950: ("Lower_Ganga", "Lower Ganga - Bhagalpur-Santhal Pargana reach"),
    4060026610: ("Eastern_Plateau_Coastal", "Eastern Plateau/Bengal - Damodar-Mayurakshi-Lower WB"),
    4060026820: ("Eastern_Plateau_Coastal", "Eastern Plateau - Subarnarekha (Jharkhand-WB-Odisha)"),
    4061033360: ("Eastern_Plateau_Coastal", "Eastern Coastal - Baitarani-Lower Brahmani (Odisha)"),
    4061017890: ("Eastern_Plateau_Coastal", "Eastern Plateau - Upper Brahmani / Sankh-Koel (JH-OD)"),
    4060026830: ("Eastern_Plateau_Coastal", "Eastern Coastal - Budhabalanga-Balasore (Odisha-WB)"),
    4060026260: ("Eastern_Plateau_Coastal", "Lower Bengal Coastal - Hooghly-Sundarbans West"),
}

CSV_FIELDS = [
    "case_id",
    "area_id",
    "hybas_id",
    "hydrobasins_level",
    "pfaf_id",
    "region_group",
    "area_label",
    "polygon_area_km2",
    "total_025_cells",
    "imd_valid_cells",
    "imd_valid_fraction",
    "aggregation_method",
    "centroid_lat",
    "centroid_lon",
    "max_grid_match_dist_deg",
    "forecast_source",
    "forecast_version",
    "forecast_member",
    "verification_source",
    "issue_time_utc",
    "valid_date_imd",
    "valid_start_utc",
    "valid_end_utc",
    "valid_year",
    "valid_month",
    "valid_day_of_year",
    "split",
    "units",
    "fcst_0_3h_mm",
    "fcst_0_6h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "forecast_mm",
    "fcst_cell_max_mm",
    "fcst_cell_std_mm",
    "observed_mm",
    "obs_cell_max_mm",
    "signed_error_mm",
    "abs_error_mm",
    "gefs_decoder",
    "gefs_file_sha256",
    "imd_file_sha256",
    "quality_flag",
    "included_in_modeling",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def win_to_wsl_path(path: Path) -> str:
    resolved = path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    rest = resolved.as_posix().split(":", 1)[1]
    return f"/mnt/{drive}{rest}"


def scheduled_valid_dates(start_year: int = START_YEAR, end_year: int = END_YEAR) -> list[dt.date]:
    dates: list[dt.date] = []
    for yr in range(start_year, end_year + 1):
        d = dt.date(yr, 6, 1)
        end_d = dt.date(yr, 9, 30)
        while d <= end_d:
            dates.append(d)
            d += dt.timedelta(days=1)
    return dates


def assign_split(valid_year: int) -> str:
    if valid_year <= 2016:
        return "train"
    if valid_year == 2017:
        return "validation"
    return "test"


def parse_imd_time_origin(units_str: str) -> dt.datetime:
    m = re.match(r"days since (\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}):(\d{2}))?", units_str.strip())
    if not m:
        raise ValueError(f"Unrecognized IMD TIME units: {units_str!r}")
    yr, mo, dy = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hr, mn, sc = int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0)
    return dt.datetime(yr, mo, dy, hr, mn, sc, tzinfo=dt.timezone.utc)


def _read_dbf(raw: bytes) -> list[dict[str, Any]]:
    nrec, hdr_len, rec_len = struct.unpack("<IHH", raw[4:12])
    fields, pos = [], 32
    while raw[pos] != 0x0D:
        fields.append((raw[pos : pos + 11].split(b"\x00")[0].decode("ascii"), chr(raw[pos + 11]), raw[pos + 16]))
        pos += 32
    recs, pos = [], hdr_len
    for _ in range(nrec):
        rec = raw[pos : pos + rec_len]
        pos += rec_len
        if rec[0:1] == b"*":
            continue
        row, fp = {}, 1
        for fname, ftype, flen in fields:
            val = rec[fp : fp + flen].decode("ascii", errors="replace").strip()
            fp += flen
            if ftype in ("N", "F"):
                row[fname] = float(val) if "." in val else (int(val) if val else 0)
            else:
                row[fname] = val
        recs.append(row)
    return recs


def _read_shp_polygons(raw: bytes) -> list[tuple[tuple[float, float, float, float] | None, list[np.ndarray]]]:
    pos, shapes = 100, []
    while pos < len(raw):
        _, clen = struct.unpack(">II", raw[pos : pos + 8])
        pos += 8
        rec = raw[pos : pos + clen * 2]
        pos += clen * 2
        if struct.unpack("<I", rec[0:4])[0] != 5:
            shapes.append((None, []))
            continue
        bbox = struct.unpack("<4d", rec[4:36])
        nparts, npts = struct.unpack("<II", rec[36:44])
        parts = list(struct.unpack(f"<{nparts}I", rec[44 : 44 + 4 * nparts]))
        pts = np.frombuffer(rec[44 + 4 * nparts : 44 + 4 * nparts + 16 * npts], dtype="<f8").reshape((npts, 2))
        rings = [pts[parts[k] : (parts[k + 1] if k + 1 < nparts else npts)] for k in range(nparts)]
        shapes.append((bbox, rings))
    return shapes


def _pip(x: float, y: float, bbox: tuple[float, float, float, float] | None, rings: list[np.ndarray]) -> bool:
    if bbox is None or not (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]):
        return False
    inside = False
    for r in rings:
        xs, ys = r[:, 0], r[:, 1]
        cond = ((ys[:-1] > y) != (ys[1:] > y)) & (
            x < (xs[1:] - xs[:-1]) * (y - ys[:-1]) / (ys[1:] - ys[:-1] + 1e-30) + xs[:-1]
        )
        if int(np.sum(cond)) % 2 == 1:
            inside = not inside
    return inside


def build_manifest() -> dict[str, Any]:
    for req in (HB_L6_ZIP, HB_L7_ZIP):
        if not req.exists():
            raise FileNotFoundError(f"Required HydroBASINS file missing: {req}")

    with scipy.io.netcdf_file(str(RAW_IMD_DIR / "ind2019_rfp25.nc"), "r", mmap=False) as ds:
        imd_lats = ds.variables["LATITUDE"][:].astype(float)
        imd_lons = ds.variables["LONGITUDE"][:].astype(float)

    # Check IMD 100%-valid mask across all 2010-2019 Jun-Sep dates
    valid_mask = np.ones((len(imd_lats), len(imd_lons)), dtype=bool)
    for yr in range(START_YEAR, END_YEAR + 1):
        with scipy.io.netcdf_file(str(RAW_IMD_DIR / f"ind{yr}_rfp25.nc"), "r", mmap=False) as ds:
            rf = ds.variables["RAINFALL"][:]
            times = ds.variables["TIME"][:].astype(float)
            t_units = ds.variables["TIME"]._attributes["units"].decode()
            mv = float(ds.variables["RAINFALL"]._attributes["missing_value"])
        origin = parse_imd_time_origin(t_units)
        js_idx = [i for i, t in enumerate(times) if (origin + dt.timedelta(days=float(t))).month in (6, 7, 8, 9)]
        sub = rf[js_idx, :, :]
        ok = np.isfinite(sub) & (np.abs(sub - mv) > 1e-6) & (sub >= 0.0)
        valid_mask &= ok.all(axis=0)

    gefs_lats = np.linspace(90.0, -90.0, 721)
    gefs_lons = np.linspace(0.0, 359.75, 1440)

    def _extract_area(level: int, rec: dict[str, Any], bbox: tuple[float, float, float, float], rings: list[np.ndarray]) -> dict[str, Any] | None:
        xmin, ymin, xmax, ymax = bbox
        cx, cy = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
        if level == 6 and not (LON_MIN <= cx <= LON_MAX and LAT_MIN <= cy <= LAT_MAX):
            return None

        all_pts: list[tuple[float, float]] = []
        imd_pts: list[tuple[float, float]] = []
        imd_li: list[int] = []
        imd_lo: list[int] = []
        gefs_li: list[int] = []
        gefs_lo: list[int] = []
        max_dist = 0.0

        for lat in np.arange(np.floor(ymin * 4) / 4, np.ceil(ymax * 4) / 4 + 0.01, 0.25):
            for lon in np.arange(np.floor(xmin * 4) / 4, np.ceil(xmax * 4) / 4 + 0.01, 0.25):
                if _pip(float(lon), float(lat), bbox, rings):
                    all_pts.append((float(lat), float(lon)))
                    li = int(round((lat - imd_lats[0]) / 0.25))
                    lo = int(round((lon - imd_lons[0]) / 0.25))
                    if 0 <= li < len(imd_lats) and 0 <= lo < len(imd_lons) and valid_mask[li, lo]:
                        if abs(imd_lats[li] - lat) > 1e-6 or abs(imd_lons[lo] - lon) > 1e-6:
                            raise ValueError(f"IMD grid alignment error at ({lat}, {lon})")
                        g_li = int(np.argmin(np.abs(gefs_lats - lat)))
                        g_lo = int(np.argmin(np.abs(gefs_lons - lon)))
                        dist = max(abs(float(gefs_lats[g_li]) - lat), abs(float(gefs_lons[g_lo]) - lon))
                        max_dist = max(max_dist, dist)
                        imd_pts.append((float(lat), float(lon)))
                        imd_li.append(li)
                        imd_lo.append(lo)
                        gefs_li.append(g_li)
                        gefs_lo.append(g_lo)

        if not all_pts:
            return None
        frac = len(imd_pts) / len(all_pts)
        if level == 6 and (len(imd_pts) < MIN_IMD_VALID_CELLS or frac < MIN_IMD_VALID_FRACTION):
            return None

        raw_w = np.cos(np.deg2rad([pt[0] for pt in imd_pts]))
        norm_w = (raw_w / raw_w.sum()).tolist()
        hid = int(rec["HYBAS_ID"])
        reg_group, label = AREA_LABELS.get(hid, ("Unlabelled", f"HydroBASINS L{level} {hid}"))

        return {
            "area_id": f"hybas_l{level}_{hid}",
            "hybas_id": hid,
            "hydrobasins_level": level,
            "pfaf_id": int(rec["PFAF_ID"]),
            "main_bas": int(rec["MAIN_BAS"]),
            "region_group": reg_group,
            "area_label": label,
            "polygon_area_km2": round(float(rec["SUB_AREA"]), 1),
            "upstream_area_km2": round(float(rec["UP_AREA"]), 1),
            "total_025_cells": len(all_pts),
            "imd_valid_cells": len(imd_pts),
            "imd_valid_fraction": round(frac, 4),
            "aggregation_method": "cosine_lat_area_weighted_cell_centre_mean_matched_imd_valid",
            "centroid_lat": round(cy, 4),
            "centroid_lon": round(cx, 4),
            "bbox": [round(float(v), 4) for v in bbox],
            "max_grid_match_dist_deg": round(max_dist, 8),
            "contains_v1_point_26.5N_88.75E": (26.5, 88.75) in imd_pts,
            "imd_lat_indices": imd_li,
            "imd_lon_indices": imd_lo,
            "gefs_lat_indices": gefs_li,
            "gefs_lon_indices": gefs_lo,
            "cell_weights": [round(float(x), 10) for x in norm_w],
            "imd_valid_cell_coords": [[pt[0], pt[1]] for pt in imd_pts],
        }

    areas: list[dict[str, Any]] = []
    with zipfile.ZipFile(HB_L7_ZIP, "r") as z7:
        recs7 = _read_dbf(z7.read([n for n in z7.namelist() if n.endswith(".dbf")][0]))
        shapes7 = _read_shp_polygons(z7.read([n for n in z7.namelist() if n.endswith(".shp")][0]))
    for rec, (bbox, rings) in zip(recs7, shapes7):
        if int(rec["HYBAS_ID"]) == TEESTA_L7_HYBAS_ID and bbox is not None:
            item = _extract_area(7, rec, bbox, rings)
            if item is not None:
                areas.append(item)

    with zipfile.ZipFile(HB_L6_ZIP, "r") as z6:
        recs6 = _read_dbf(z6.read([n for n in z6.namelist() if n.endswith(".dbf")][0]))
        shapes6 = _read_shp_polygons(z6.read([n for n in z6.namelist() if n.endswith(".shp")][0]))
    l6_areas = []
    for rec, (bbox, rings) in zip(recs6, shapes6):
        if bbox is not None:
            item = _extract_area(6, rec, bbox, rings)
            if item is not None:
                l6_areas.append(item)
    l6_areas.sort(key=lambda x: (-x["imd_valid_cells"], x["hybas_id"]))
    areas.extend(l6_areas)

    # Strict pairwise zero-overlap guard
    seen_cells: dict[tuple[float, float], str] = {}
    for a in areas:
        for lat, lon in a["imd_valid_cell_coords"]:
            key = (lat, lon)
            if key in seen_cells:
                raise AssertionError(f"Cell overlap detected at {key} between {seen_cells[key]} and {a['area_id']}")
            seen_cells[key] = a["area_id"]

    if len(areas) != 25:
        raise AssertionError(f"Expected exactly 25 pre-specified sub-basins, got {len(areas)}")

    manifest = {
        "manifest_version": "2.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope_note": "Local-only area-based rainfall forecast-error dataset v2 (Path A Stage 1). Not flood prediction, not operational skill.",
        "boundary_source": {
            "name": "WWF / HydroSHEDS HydroBASINS v1.c (Asia standard Pfafstetter polygons)",
            "citation": "Lehner, B. & Grill, G. (2013), Hydrological Processes, 27(15), 2171-2186",
            "url": "https://www.hydrosheds.org/products/hydrobasins",
            "license": "HydroSHEDS data license agreement (free for scientific/educational/commercial use with attribution)",
            "lev06_sha256": sha256_file(HB_L6_ZIP),
            "lev07_sha256": sha256_file(HB_L7_ZIP),
        },
        "selection_criteria_fixed_in_advance": {
            "study_box_centroid": {"lon": [LON_MIN, LON_MAX], "lat": [LAT_MIN, LAT_MAX]},
            "min_imd_valid_fraction": MIN_IMD_VALID_FRACTION,
            "min_imd_valid_cells": MIN_IMD_VALID_CELLS,
            "hierarchy_rule": "All qualifying Level-6 polygons (24) + Level-7 Teesta basin (4070912240) whose L6 parent (4060956230, 62.8% IMD) failed >= 0.80 rule",
            "selected_by_model_performance": False,
        },
        "area_count": len(areas),
        "total_unique_imd_valid_cells": len(seen_cells),
        "pairwise_cell_overlaps": 0,
        "areas": areas,
    }
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_imd_area_series(areas: list[dict[str, Any]]) -> tuple[dict[tuple[str, str], dict[str, Any]], dict[int, str]]:
    obs_map: dict[tuple[str, str], dict[str, Any]] = {}
    imd_hashes: dict[int, str] = {}

    for yr in range(START_YEAR, END_YEAR + 1):
        nc_path = RAW_IMD_DIR / f"ind{yr}_rfp25.nc"
        if not nc_path.exists():
            raise FileNotFoundError(f"Cached IMD file missing: {nc_path}")
        imd_hashes[yr] = sha256_file(nc_path)

        with scipy.io.netcdf_file(str(nc_path), "r", mmap=False) as ds:
            times = ds.variables["TIME"][:].astype(float)
            t_units = ds.variables["TIME"]._attributes["units"].decode()
            mv = float(ds.variables["RAINFALL"]._attributes["missing_value"])
            rf = ds.variables["RAINFALL"][:]

        origin = parse_imd_time_origin(t_units)
        dates = [(origin + dt.timedelta(days=float(t))).date() for t in times]

        for t_idx, d in enumerate(dates):
            if d.month not in (6, 7, 8, 9):
                continue
            valid_iso = d.isoformat()
            grid = rf[t_idx, :, :]
            for a in areas:
                li = np.asarray(a["imd_lat_indices"], dtype=np.int64)
                lo = np.asarray(a["imd_lon_indices"], dtype=np.int64)
                w = np.asarray(a["cell_weights"], dtype=np.float64)
                vals = grid[li, lo].astype(np.float64)
                missing_mask = (~np.isfinite(vals)) | (np.abs(vals - mv) < 1e-6) | (vals <= -99.0)
                invalid_mask = (~missing_mask) & (vals < 0.0)
                if missing_mask.any() or invalid_mask.any():
                    obs_map[(a["area_id"], valid_iso)] = {
                        "status": "ERROR",
                        "flags": (["MISSING_IMD_CELL"] if missing_mask.any() else [])
                        + (["INVALID_IMD_CELL"] if invalid_mask.any() else []),
                        "observed_mm": None,
                        "obs_cell_max_mm": None,
                        "imd_file_sha256": imd_hashes[yr],
                    }
                else:
                    obs_map[(a["area_id"], valid_iso)] = {
                        "status": "OK",
                        "flags": [],
                        "observed_mm": round(float(np.dot(w, vals)), 6),
                        "obs_cell_max_mm": round(float(vals.max()), 6),
                        "imd_file_sha256": imd_hashes[yr],
                    }

    return obs_map, imd_hashes


def decode_gefs_areas_wsl(areas: list[dict[str, Any]], valid_dates: list[dt.date]) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    tasks = []
    grib_hashes: dict[str, str] = {}

    for vd in valid_dates:
        issue_d = vd - dt.timedelta(days=1)
        issue_iso = issue_d.isoformat()
        stamp = issue_d.strftime("%Y%m%d") + "00"
        yr = issue_d.strftime("%Y")
        if issue_iso == "2019-07-10" and EXISTING_SMOKE_GRIB.exists():
            gpath = EXISTING_SMOKE_GRIB
        else:
            gpath = RAW_GEFS_SUBSET_DIR / yr / stamp / "c00" / f"apcp_sfc_{stamp}_c00_subset.grib2"
        if not gpath.exists():
            raise FileNotFoundError(f"Cached GEFSv12 file missing (refusing to redownload): {gpath}")
        grib_hashes[issue_iso] = sha256_file(gpath)
        tasks.append({"issue_date": issue_iso, "grib_path": win_to_wsl_path(gpath)})

    in_path = PROCESSED_DIR / "_v2_eccodes_input.json"
    out_path = PROCESSED_DIR / "_v2_eccodes_output.json"
    in_path.write_text(json.dumps({"areas": areas, "tasks": tasks}), encoding="utf-8")

    script_wsl = win_to_wsl_path(ROOT / "scripts/decode_gefsv12_areas_eccodes.py")
    in_wsl = win_to_wsl_path(in_path)
    out_wsl = win_to_wsl_path(out_path)

    print(f"[ecCodes] Decoding {len(tasks)} cached GEFSv12 files across {len(areas)} sub-basins in WSL2...", flush=True)
    t0 = time.time()
    proc = subprocess.run(
        ["wsl", "-e", "bash", "-lc", f"~/.venvs/eccodes/bin/python '{script_wsl}' --input-json '{in_wsl}' --output-json '{out_wsl}' --workers 8"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.stdout:
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        if proc.stderr:
            print(proc.stderr.strip(), file=sys.stderr, flush=True)
        raise RuntimeError(f"WSL ecCodes multi-area decoder failed (exit {proc.returncode})")
    print(f"[ecCodes] Completed in {time.time() - t0:.1f}s", flush=True)

    decoded = json.loads(out_path.read_text(encoding="utf-8"))
    # Clean temporary IPC JSON files
    in_path.unlink(missing_ok=True)
    out_path.unlink(missing_ok=True)
    return {item["issue_date"]: item for item in decoded}, grib_hashes


def _stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"count": 0}
    arr = np.asarray(vals, dtype=np.float64)
    return {
        "count": int(arr.size),
        "min": round(float(arr.min()), 4),
        "p25": round(float(np.percentile(arr, 25)), 4),
        "median": round(float(np.median(arr)), 4),
        "mean": round(float(arr.mean()), 4),
        "p75": round(float(np.percentile(arr, 75)), 4),
        "p95": round(float(np.percentile(arr, 95)), 4),
        "max": round(float(arr.max()), 4),
    }


def build_v2() -> dict[str, Any]:
    t0 = time.time()
    manifest = build_manifest()
    areas = manifest["areas"]
    valid_dates = scheduled_valid_dates(START_YEAR, END_YEAR)

    print(f"[IMD] Aggregating 10 cached NetCDF files across {len(areas)} sub-basins...", flush=True)
    obs_map, _imd_hashes = load_imd_area_series(areas)
    gefs_map, grib_hashes = decode_gefs_areas_wsl(areas, valid_dates)

    all_rows: list[dict[str, Any]] = []
    clean_rows: list[dict[str, Any]] = []
    exclusion_counts: dict[str, int] = {}
    quant_clamped_rows = 0
    quant_clamped_cells_total = 0

    for vd in valid_dates:
        issue_d = vd - dt.timedelta(days=1)
        valid_iso = vd.isoformat()
        issue_iso = issue_d.isoformat()
        split = assign_split(vd.year)
        g_day = gefs_map.get(issue_iso)

        for a in areas:
            aid = a["area_id"]
            case_id = f"gefs-c00-{issue_d.strftime('%Y%m%d')}00-valid-{vd.strftime('%Y%m%d')}-{aid}"
            obs = obs_map.get((aid, valid_iso))
            g_area = g_day["areas"].get(aid) if (g_day and g_day.get("status") == "OK") else None

            flags: list[str] = []
            if g_day is None:
                flags.append("MISSING_GEFS_DAY")
            elif g_day.get("status") != "OK":
                flags.extend(g_day.get("file_flags", ["GEFS_FILE_ERROR"]))
            elif g_area is None:
                flags.append("MISSING_GEFS_AREA")
            elif g_area.get("status") != "OK":
                flags.extend(g_area.get("flags", ["GEFS_AREA_ERROR"]))

            if obs is None:
                flags.append("MISSING_IMD_DATE")
            elif obs.get("status") != "OK":
                flags.extend(obs.get("flags", ["IMD_ERROR"]))

            include = len(flags) == 0
            if include:
                fcst_mm = float(g_area["forecast_mm"])
                obs_mm = float(obs["observed_mm"])
                serr = round(fcst_mm - obs_mm, 6)
                aerr = round(abs(serr), 6)
                n_cl = int(g_area.get("quant_clamped_cells", 0))
                if n_cl > 0:
                    quant_clamped_rows += 1
                    quant_clamped_cells_total += n_cl
                    qflag = "OK|" + "|".join(g_area["flags"])
                else:
                    qflag = "OK"
            else:
                fcst_mm = float(g_area["forecast_mm"]) if (g_area and g_area.get("forecast_mm") is not None) else None
                obs_mm = obs["observed_mm"] if obs else None
                serr = None
                aerr = None
                qflag = "|".join(flags)
                for fl in flags:
                    exclusion_counts[fl] = exclusion_counts.get(fl, 0) + 1

            row = {
                "case_id": case_id,
                "area_id": aid,
                "hybas_id": a["hybas_id"],
                "hydrobasins_level": a["hydrobasins_level"],
                "pfaf_id": a["pfaf_id"],
                "region_group": a["region_group"],
                "area_label": a["area_label"],
                "polygon_area_km2": a["polygon_area_km2"],
                "total_025_cells": a["total_025_cells"],
                "imd_valid_cells": a["imd_valid_cells"],
                "imd_valid_fraction": a["imd_valid_fraction"],
                "aggregation_method": a["aggregation_method"],
                "centroid_lat": a["centroid_lat"],
                "centroid_lon": a["centroid_lon"],
                "max_grid_match_dist_deg": a["max_grid_match_dist_deg"],
                "forecast_source": "NOAA_GEFSv12_reforecast",
                "forecast_version": "GEFSv12",
                "forecast_member": "c00",
                "verification_source": "IMD_RF25_0.25deg_daily",
                "issue_time_utc": f"{issue_iso}T00:00:00Z",
                "valid_date_imd": valid_iso,
                "valid_start_utc": f"{issue_iso}T03:00:00Z",
                "valid_end_utc": f"{valid_iso}T03:00:00Z",
                "valid_year": vd.year,
                "valid_month": vd.month,
                "valid_day_of_year": vd.timetuple().tm_yday,
                "split": split,
                "units": "mm",
                "fcst_0_3h_mm": g_area["fcst_0_3h_mm"] if g_area else None,
                "fcst_0_6h_mm": g_area["fcst_0_6h_mm"] if g_area else None,
                "fcst_3_6h_mm": g_area["fcst_3_6h_mm"] if g_area else None,
                "fcst_6_12h_mm": g_area["fcst_6_12h_mm"] if g_area else None,
                "fcst_12_18h_mm": g_area["fcst_12_18h_mm"] if g_area else None,
                "fcst_18_24h_mm": g_area["fcst_18_24h_mm"] if g_area else None,
                "fcst_24_27h_mm": g_area["fcst_24_27h_mm"] if g_area else None,
                "forecast_mm": fcst_mm,
                "fcst_cell_max_mm": g_area["fcst_cell_max_mm"] if g_area else None,
                "fcst_cell_std_mm": g_area["fcst_cell_std_mm"] if g_area else None,
                "observed_mm": obs_mm,
                "obs_cell_max_mm": obs["obs_cell_max_mm"] if obs else None,
                "signed_error_mm": serr,
                "abs_error_mm": aerr,
                "gefs_decoder": g_day["decoder"] if g_day else None,
                "gefs_file_sha256": grib_hashes.get(issue_iso),
                "imd_file_sha256": obs["imd_file_sha256"] if obs else None,
                "quality_flag": qflag,
                "included_in_modeling": "true" if include else "false",
            }
            all_rows.append(row)
            if include:
                clean_rows.append(row)

    for path, rows in ((ALL_CSV_PATH, all_rows), (CLEAN_CSV_PATH, clean_rows)):
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    # Per-area, per-year, per-split, and pooled QC summaries (strictly local in data/processed/)
    by_area: dict[str, dict[str, Any]] = {}
    for a in areas:
        aid = a["area_id"]
        a_all = [r for r in all_rows if r["area_id"] == aid]
        a_cl = [r for r in clean_rows if r["area_id"] == aid]
        by_area[aid] = {
            "hybas_id": a["hybas_id"],
            "level": a["hydrobasins_level"],
            "region_group": a["region_group"],
            "area_label": a["area_label"],
            "imd_valid_cells": a["imd_valid_cells"],
            "imd_valid_fraction": a["imd_valid_fraction"],
            "scheduled_rows": len(a_all),
            "included_rows": len(a_cl),
            "excluded_rows": len(a_all) - len(a_cl),
            "quant_clamped_rows": sum(1 for r in a_cl if "QUANTIZATION_NOISE_CLAMPED" in str(r["quality_flag"])),
            "forecast_mm_mean": round(float(np.mean([r["forecast_mm"] for r in a_cl])), 4) if a_cl else None,
            "observed_mm_mean": round(float(np.mean([r["observed_mm"] for r in a_cl])), 4) if a_cl else None,
            "signed_error_mm_mean": round(float(np.mean([r["signed_error_mm"] for r in a_cl])), 4) if a_cl else None,
            "abs_error_mm_median": round(float(np.median([r["abs_error_mm"] for r in a_cl])), 4) if a_cl else None,
            "abs_error_mm_mean": round(float(np.mean([r["abs_error_mm"] for r in a_cl])), 4) if a_cl else None,
            "observed_mm_max": round(float(np.max([r["observed_mm"] for r in a_cl])), 4) if a_cl else None,
        }

    by_year: dict[str, dict[str, Any]] = {}
    for yr in range(START_YEAR, END_YEAR + 1):
        y_all = [r for r in all_rows if r["valid_year"] == yr]
        y_cl = [r for r in clean_rows if r["valid_year"] == yr]
        by_year[str(yr)] = {
            "split": assign_split(yr),
            "unique_dates": len({r["valid_date_imd"] for r in y_cl}),
            "scheduled_rows": len(y_all),
            "included_rows": len(y_cl),
            "excluded_rows": len(y_all) - len(y_cl),
        }

    by_split: dict[str, dict[str, Any]] = {}
    for sp in ("train", "validation", "test"):
        s_all = [r for r in all_rows if r["split"] == sp]
        s_cl = [r for r in clean_rows if r["split"] == sp]
        by_split[sp] = {
            "years": sorted({r["valid_year"] for r in s_all}),
            "unique_dates": len({r["valid_date_imd"] for r in s_cl}),
            "scheduled_rows": len(s_all),
            "included_rows": len(s_cl),
            "excluded_rows": len(s_all) - len(s_cl),
        }

    qc_report = {
        "report_version": "2.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "storage_notice": "LOCAL-ONLY GITIGNORED REPORT under data/processed/ (contains IMD-derived statistics; do NOT commit to public GitHub).",
        "scope_note": "Path A Stage 1 area-based rainfall forecast-error dataset v2 (25 HydroBASINS sub-basins). No model training, no bust threshold/P(BUST), not flood prediction.",
        "counts_distinction": {
            "sub_basin_areas": len(areas),
            "unique_valid_dates": len({r["valid_date_imd"] for r in clean_rows}),
            "total_scheduled_area_date_rows": len(all_rows),
            "total_clean_area_date_rows": len(clean_rows),
            "total_excluded_rows": len(all_rows) - len(clean_rows),
            "independent_weather_events_note": (
                "30,500 area-date rows across 1,220 daily monsoon dates and 25 neighboring NE/Eastern India sub-basins "
                "are strongly correlated in both space and time and MUST NOT be treated as 30,500 or 1,220 independent weather events."
            ),
        },
        "quantization_clamping_audit": {
            "rows_with_cell_quantization_clamp": quant_clamped_rows,
            "total_clamped_cell_days_out_of_585600": quant_clamped_cells_total,
        },
        "exclusion_reasons": exclusion_counts,
        "by_split": by_split,
        "by_year": by_year,
        "pooled_value_ranges_clean": {
            "forecast_mm": _stats([r["forecast_mm"] for r in clean_rows]),
            "observed_mm": _stats([r["observed_mm"] for r in clean_rows]),
            "signed_error_mm": _stats([r["signed_error_mm"] for r in clean_rows]),
            "abs_error_mm": _stats([r["abs_error_mm"] for r in clean_rows]),
        },
        "by_area": by_area,
        "local_outputs": {
            "manifest": str(MANIFEST_PATH.relative_to(ROOT)).replace("\\", "/"),
            "clean_csv": str(CLEAN_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "all_csv": str(ALL_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "clean_csv_sha256": sha256_file(CLEAN_CSV_PATH),
        },
        "elapsed_seconds": round(time.time() - t0, 2),
    }

    QC_REPORT_PATH.write_text(json.dumps(qc_report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {CLEAN_CSV_PATH} ({len(clean_rows)} rows) and {QC_REPORT_PATH} in {qc_report['elapsed_seconds']}s", flush=True)
    return qc_report


def main() -> int:
    build_v2()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
