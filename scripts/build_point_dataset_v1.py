"""Build and quality-check the CASTGUARD point-scale dataset v1 (26.5 N, 88.75 E).

Scope (point-scale retrospective experiment ONLY):
- Location: actual IMD 0.25-deg grid cell 26.5 N, 88.75 E (matched to GEFSv12 26.5 N, 88.75 E)
- Forecast: NOAA GEFSv12 00Z control member c00 total precipitation (APCP / tp, +3h to +27h)
- Verification: IMD 0.25-deg daily gridded rainfall (indYYYY_rfp25.nc, 24h ending 03:00 UTC on day D)
- Target: continuous absolute forecast error in mm: abs_error_mm = abs(forecast_mm - observed_mm)
- Coverage: June-September daily cases for 2010-2019 (1,220 scheduled cases; 2000-2019 infeasible
  within time budget at ~1.18 MB/s measured throughput)
- Chronological splits by valid year:
    train: 2010-2016
    validation: 2017
    test: 2018-2019

Does NOT define a bust threshold, bust label, P(BUST), operational score, flood probability,
or warning. Raw and processed datasets remain gitignored under data/raw/ and data/processed/.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime as dt
import hashlib
import json
import math
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

import numpy as np
import scipy.io
import urllib3

ROOT = Path(__file__).resolve().parents[1]
RAW_IMD_DIR = ROOT / "data/raw/imd"
RAW_GEFS_SUBSET_DIR = ROOT / "data/raw/gefsv12_subset"
EXISTING_SMOKE_GRIB = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2"
EXISTING_SMOKE_IDX = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2.idx"
EXISTING_SMOKE_GRIB_SHA256 = "d237fba3be2523c5542c8c6e3c9e1ae20646760f40091b3ce83f993699d98f9a"
EXISTING_SMOKE_IDX_SHA256 = "00b104a81475152c27e8cf3b9819a2d7cee79929fd145248b67579eadae02aae"
EXISTING_IMD_2019_SHA256 = "c551c563b3514d492a2de94c706c1c254d5826656738b4a8e7dbd83841344a5b"

PROCESSED_DIR = ROOT / "data/processed"
ALL_CSV_PATH = PROCESSED_DIR / "point_dataset_v1_2010_2019_26.5N_88.75E_all.csv"
CLEAN_CSV_PATH = PROCESSED_DIR / "point_dataset_v1_2010_2019_26.5N_88.75E.csv"
COVERAGE_REPORT_PATH = ROOT / "data/DATASET_V1_COVERAGE_REPORT.json"

TARGET_LAT = 26.5
TARGET_LON = 88.75
IMD_POST_URL = "https://www.imdpune.gov.in/cmpg/Griddata/RF25.php"
GEFS_S3_BASE = "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast"

NEEDED_IDX_STEPS = {
    "0-3 hour acc fcst",
    "0-6 hour acc fcst",
    "6-12 hour acc fcst",
    "12-18 hour acc fcst",
    "18-24 hour acc fcst",
    "24-27 hour acc fcst",
}

CSV_FIELDS = [
    "case_id",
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
    "lat",
    "lon",
    "gefs_lat",
    "gefs_lon",
    "imd_lat",
    "imd_lon",
    "fcst_0_3h_mm",
    "fcst_0_6h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "forecast_mm",
    "observed_mm",
    "signed_error_mm",
    "abs_error_mm",
    "gefs_decoder",
    "gefs_file_sha256",
    "gefs_idx_sha256",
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


def scheduled_valid_dates(start_year: int, end_year: int) -> list[dt.date]:
    dates: list[dt.date] = []
    for yr in range(start_year, end_year + 1):
        d = dt.date(yr, 6, 1)
        end_d = dt.date(yr, 9, 30)
        while d <= end_d:
            dates.append(d)
            d += dt.timedelta(days=1)
    return dates


def assign_split(valid_year: int, start_year: int, end_year: int) -> str:
    if start_year == 2000 and end_year == 2019:
        if valid_year <= 2015:
            return "train"
        if valid_year <= 2017:
            return "validation"
        return "test"
    if start_year == 2010 and end_year == 2019:
        if valid_year <= 2016:
            return "train"
        if valid_year == 2017:
            return "validation"
        return "test"
    raise ValueError(f"Unsupported year span for chronological split: {start_year}-{end_year}")


def download_imd_years(years: list[int], http: urllib3.PoolManager) -> dict[int, dict[str, Any]]:
    RAW_IMD_DIR.mkdir(parents=True, exist_ok=True)
    meta: dict[int, dict[str, Any]] = {}

    def _download_year(yr: int) -> tuple[int, dict[str, Any]]:
        out_path = RAW_IMD_DIR / f"ind{yr}_rfp25.nc"
        if out_path.exists() and out_path.stat().st_size > 10_000_000:
            with out_path.open("rb") as f:
                magic = f.read(4)
            if magic == b"CDF\x01":
                h = sha256_file(out_path)
                if yr == 2019 and h != EXISTING_IMD_2019_SHA256:
                    raise ValueError(f"IMD 2019 SHA-256 mismatch: {h}")
                return yr, {
                    "path": out_path,
                    "size_bytes": out_path.stat().st_size,
                    "sha256": h,
                    "status": "CACHED",
                }

        body = urllib.parse.urlencode({"RF25": str(yr)}).encode("utf-8")
        last_err = None
        for attempt in range(1, 5):
            try:
                resp = http.request(
                    "POST",
                    IMD_POST_URL,
                    body=body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=urllib3.Timeout(connect=15.0, read=180.0),
                )
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status} for IMD {yr}")
                data = resp.data
                if len(data) < 10_000_000 or data[:4] != b"CDF\x01":
                    raise RuntimeError(
                        f"Unexpected IMD payload for {yr}: len={len(data)}, magic={data[:4]!r}"
                    )
                tmp_path = out_path.with_suffix(".nc.tmp")
                tmp_path.write_bytes(data)
                tmp_path.replace(out_path)
                return yr, {
                    "path": out_path,
                    "size_bytes": len(data),
                    "sha256": sha256_file(out_path),
                    "status": "DOWNLOADED",
                }
            except Exception as exc:
                last_err = exc
                time.sleep(2.0 * attempt)
        return yr, {"path": out_path, "status": f"FAILED:{last_err}"}

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for yr, info in ex.map(_download_year, years):
            meta[yr] = info
            print(f"[IMD {yr}] {info['status']} ({info.get('size_bytes', 0):,} bytes)", flush=True)
    return meta


def parse_idx_and_ranges(idx_text: str) -> tuple[list[tuple[int, int | None]], list[str]]:
    lines = [ln.strip() for ln in idx_text.splitlines() if ln.strip()]
    parsed: list[tuple[int, int, str, str]] = []
    for ln in lines:
        parts = ln.split(":")
        if len(parts) < 6:
            continue
        parsed.append((int(parts[0]), int(parts[1]), parts[3], parts[5]))

    found_steps: list[str] = []
    ranges: list[tuple[int, int | None]] = []
    for k, (_mnum, off, var, fstr) in enumerate(parsed):
        if var == "APCP" and fstr in NEEDED_IDX_STEPS:
            found_steps.append(fstr)
            end_off = parsed[k + 1][1] - 1 if k + 1 < len(parsed) else None
            if ranges and ranges[-1][1] is not None and ranges[-1][1] + 1 == off:
                ranges[-1] = (ranges[-1][0], end_off)
            else:
                ranges.append((off, end_off))
    return ranges, found_steps


def download_gefs_subset(
    issue_dates: list[dt.date], http: urllib3.PoolManager, max_workers: int = 16
) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    t_start = time.time()
    completed = 0
    total = len(issue_dates)

    def _fetch_one(issue_d: dt.date) -> tuple[str, dict[str, Any]]:
        iso = issue_d.isoformat()
        stamp = issue_d.strftime("%Y%m%d") + "00"
        yr = issue_d.strftime("%Y")

        # Reuse validated existing smoke file for 2019-07-10 00Z if SHA-256 matches
        if iso == "2019-07-10" and EXISTING_SMOKE_GRIB.exists() and EXISTING_SMOKE_IDX.exists():
            g_sha = sha256_file(EXISTING_SMOKE_GRIB)
            i_sha = sha256_file(EXISTING_SMOKE_IDX)
            if g_sha == EXISTING_SMOKE_GRIB_SHA256 and i_sha == EXISTING_SMOKE_IDX_SHA256:
                return iso, {
                    "grib_path": EXISTING_SMOKE_GRIB,
                    "idx_path": EXISTING_SMOKE_IDX,
                    "grib_sha256": g_sha,
                    "idx_sha256": i_sha,
                    "size_bytes": EXISTING_SMOKE_GRIB.stat().st_size,
                    "status": "REUSED_SMOKE_FILE",
                }

        day_dir = RAW_GEFS_SUBSET_DIR / yr / stamp / "c00"
        grib_path = day_dir / f"apcp_sfc_{stamp}_c00_subset.grib2"
        idx_path = day_dir / f"apcp_sfc_{stamp}_c00.grib2.idx"

        if grib_path.exists() and idx_path.exists() and grib_path.stat().st_size > 50_000:
            raw_head_tail = grib_path.read_bytes()
            if raw_head_tail[:4] == b"GRIB" and raw_head_tail[-4:] == b"7777":
                return iso, {
                    "grib_path": grib_path,
                    "idx_path": idx_path,
                    "grib_sha256": hashlib.sha256(raw_head_tail).hexdigest(),
                    "idx_sha256": sha256_file(idx_path),
                    "size_bytes": len(raw_head_tail),
                    "status": "CACHED",
                }

        idx_url = f"{GEFS_S3_BASE}/{yr}/{stamp}/c00/Days:1-10/apcp_sfc_{stamp}_c00.grib2.idx"
        grib_url = idx_url[:-4]
        last_err = None

        for attempt in range(1, 5):
            try:
                r_idx = http.request("GET", idx_url, timeout=urllib3.Timeout(connect=10.0, read=25.0))
                if r_idx.status == 404:
                    return iso, {"status": "MISSING_404", "error": f"IDX HTTP 404 ({idx_url})"}
                if r_idx.status != 200:
                    raise RuntimeError(f"IDX HTTP {r_idx.status}")
                idx_bytes = r_idx.data
                idx_text = idx_bytes.decode("utf-8", errors="replace")
                ranges, found_steps = parse_idx_and_ranges(idx_text)
                if set(found_steps) != NEEDED_IDX_STEPS:
                    missing = sorted(NEEDED_IDX_STEPS - set(found_steps))
                    return iso, {
                        "status": "INCOMPLETE_IDX",
                        "error": f"Missing steps in .idx: {missing}",
                    }

                chunks: list[bytes] = []
                for s, e in ranges:
                    hdr = {"Range": f"bytes={s}-{e}" if e is not None else f"bytes={s}-"}
                    rg = http.request(
                        "GET",
                        grib_url,
                        headers=hdr,
                        timeout=urllib3.Timeout(connect=10.0, read=45.0),
                    )
                    if rg.status != 206:
                        raise RuntimeError(f"Range HTTP {rg.status} for bytes={s}-{e}")
                    cr = rg.headers.get("Content-Range", "")
                    if e is not None:
                        expected_len = e - s + 1
                        if len(rg.data) != expected_len:
                            raise RuntimeError(
                                f"Byte length mismatch: got {len(rg.data)}, expected {expected_len}"
                            )
                        if not cr.startswith(f"bytes {s}-{e}/"):
                            raise RuntimeError(f"Unexpected Content-Range: {cr}")
                    if rg.data[:4] != b"GRIB" or rg.data[-4:] != b"7777":
                        raise RuntimeError(f"Invalid GRIB2 framing in range {s}-{e}")
                    chunks.append(rg.data)

                combined = b"".join(chunks)
                day_dir.mkdir(parents=True, exist_ok=True)
                tmp_idx = idx_path.with_suffix(".idx.tmp")
                tmp_grib = grib_path.with_suffix(".grib2.tmp")
                tmp_idx.write_bytes(idx_bytes)
                tmp_grib.write_bytes(combined)
                tmp_idx.replace(idx_path)
                tmp_grib.replace(grib_path)

                return iso, {
                    "grib_path": grib_path,
                    "idx_path": idx_path,
                    "grib_sha256": hashlib.sha256(combined).hexdigest(),
                    "idx_sha256": hashlib.sha256(idx_bytes).hexdigest(),
                    "size_bytes": len(combined),
                    "status": "DOWNLOADED",
                }
            except Exception as exc:
                last_err = exc
                time.sleep(3.0 * attempt)

        return iso, {"status": "FAILED", "error": str(last_err)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(_fetch_one, d): d for d in issue_dates}
        for fut in concurrent.futures.as_completed(futures):
            iso, info = fut.result()
            results[iso] = info
            completed += 1
            if completed % 50 == 0 or completed == total:
                elapsed = time.time() - t_start
                dl_cnt = sum(1 for v in results.values() if v["status"] == "DOWNLOADED")
                cache_cnt = sum(
                    1 for v in results.values() if v["status"] in ("CACHED", "REUSED_SMOKE_FILE")
                )
                err_cnt = completed - dl_cnt - cache_cnt
                rate = completed / max(elapsed, 0.01)
                eta_min = (total - completed) / max(rate, 1e-6) / 60.0
                print(
                    f"[GEFS] {completed}/{total} ({dl_cnt} dl, {cache_cnt} cached, {err_cnt} err) "
                    f"| elapsed={elapsed/60:.1f}m | ETA={eta_min:.1f}m",
                    flush=True,
                )
    return results


def parse_imd_time_origin(units_str: str) -> dt.datetime:
    m = re.match(r"days since (\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}):(\d{2}))?", units_str.strip())
    if not m:
        raise ValueError(f"Unrecognized IMD TIME units: {units_str!r}")
    yr, mo, dy = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hr = int(m.group(4) or 0)
    mn = int(m.group(5) or 0)
    sc = int(m.group(6) or 0)
    return dt.datetime(yr, mo, dy, hr, mn, sc, tzinfo=dt.timezone.utc)


def load_imd_series(
    years: list[int], imd_meta: dict[int, dict[str, Any]]
) -> tuple[dict[str, dict[str, Any]], dict[int, dict[str, Any]]]:
    obs_by_date: dict[str, dict[str, Any]] = {}
    year_audit: dict[int, dict[str, Any]] = {}

    for yr in years:
        info = imd_meta.get(yr, {})
        path = info.get("path")
        if not path or not Path(path).exists() or str(info.get("status", "")).startswith("FAILED"):
            year_audit[yr] = {"status": "MISSING_FILE"}
            continue

        with scipy.io.netcdf_file(str(path), "r", mmap=False) as ds:
            lats = ds.variables["LATITUDE"][:].astype(float)
            lons = ds.variables["LONGITUDE"][:].astype(float)
            times = ds.variables["TIME"][:].astype(float)
            t_units_raw = ds.variables["TIME"]._attributes.get("units", b"")
            t_units = t_units_raw.decode() if isinstance(t_units_raw, bytes) else str(t_units_raw)
            rf_attrs = {
                k: (v.decode() if isinstance(v, bytes) else float(v))
                for k, v in ds.variables["RAINFALL"]._attributes.items()
            }
            rf = ds.variables["RAINFALL"][:]

        origin = parse_imd_time_origin(t_units)
        dates = [(origin + dt.timedelta(days=float(t))).date() for t in times]
        lat_idx = int(np.argmin(np.abs(lats - TARGET_LAT)))
        lon_idx = int(np.argmin(np.abs(lons - TARGET_LON)))
        imd_lat = float(lats[lat_idx])
        imd_lon = float(lons[lon_idx])
        if abs(imd_lat - TARGET_LAT) > 1e-6 or abs(imd_lon - TARGET_LON) > 1e-6:
            raise ValueError(f"IMD {yr} grid mismatch: ({imd_lat}, {imd_lon})")
        missing_val = float(rf_attrs.get("missing_value", -999.0))

        year_audit[yr] = {
            "status": "OK",
            "time_units": t_units,
            "first_date": dates[0].isoformat(),
            "last_date": dates[-1].isoformat(),
            "num_days": len(dates),
            "imd_lat": imd_lat,
            "imd_lon": imd_lon,
            "missing_value_attr": missing_val,
            "sha256": info["sha256"],
            "size_bytes": info["size_bytes"],
        }

        for t_idx, d in enumerate(dates):
            iso = d.isoformat()
            val = float(rf[t_idx, lat_idx, lon_idx])
            is_missing = (not math.isfinite(val)) or abs(val - missing_val) < 1e-6 or val <= -99.0
            is_invalid = (not is_missing) and (val < 0.0)
            if iso in obs_by_date:
                obs_by_date[iso]["duplicate_in_imd"] = True
            else:
                obs_by_date[iso] = {
                    "observed_mm": None if (is_missing or is_invalid) else val,
                    "raw_value": val,
                    "is_missing": is_missing,
                    "is_invalid": is_invalid,
                    "duplicate_in_imd": False,
                    "imd_lat": imd_lat,
                    "imd_lon": imd_lon,
                    "imd_file_sha256": info["sha256"],
                }

    return obs_by_date, year_audit


def decode_gefs_via_wsl_eccodes(gefs_dl: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = PROCESSED_DIR / "_eccodes_tasks.json"
    out_path = PROCESSED_DIR / "_eccodes_decoded.json"

    tasks = []
    for iso in sorted(gefs_dl.keys()):
        info = gefs_dl[iso]
        if "grib_path" in info and Path(info["grib_path"]).exists():
            tasks.append(
                {
                    "issue_date": iso,
                    "grib_path": win_to_wsl_path(Path(info["grib_path"])),
                    "target_lat": TARGET_LAT,
                    "target_lon": TARGET_LON,
                }
            )

    manifest_path.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
    script_wsl = win_to_wsl_path(ROOT / "scripts/decode_gefsv12_eccodes.py")
    manifest_wsl = win_to_wsl_path(manifest_path)
    out_wsl = win_to_wsl_path(out_path)

    cmd = [
        "wsl",
        "-e",
        "bash",
        "-lc",
        f"~/.venvs/eccodes/bin/python '{script_wsl}' --input-json '{manifest_wsl}' --output-json '{out_wsl}' --workers 8",
    ]
    print(f"[ecCodes] Decoding {len(tasks)} GEFSv12 GRIB2 files in WSL2 Ubuntu...", flush=True)
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.stdout:
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        if proc.stderr:
            print(proc.stderr.strip(), file=sys.stderr, flush=True)
        raise RuntimeError(f"WSL ecCodes decoder failed with exit code {proc.returncode}")
    print(f"[ecCodes] Finished in {time.time() - t0:.1f}s", flush=True)

    decoded_list = json.loads(out_path.read_text(encoding="utf-8"))
    return {item["issue_date"]: item for item in decoded_list}


def build_dataset(start_year: int = 2010, end_year: int = 2019, workers: int = 16) -> dict[str, Any]:
    t0 = time.time()
    years = list(range(start_year, end_year + 1))
    valid_dates = scheduled_valid_dates(start_year, end_year)
    issue_dates = [d - dt.timedelta(days=1) for d in valid_dates]

    http = urllib3.PoolManager(
        num_pools=max(32, workers * 2),
        maxsize=max(32, workers * 2),
        retries=False,
    )

    print(
        f"Building point-scale dataset v1: {start_year}-{end_year} Jun-Sep "
        f"({len(valid_dates)} scheduled cases) at ({TARGET_LAT} N, {TARGET_LON} E)",
        flush=True,
    )
    imd_meta = download_imd_years(years, http)
    gefs_dl = download_gefs_subset(issue_dates, http, max_workers=workers)
    obs_by_date, imd_year_audit = load_imd_series(years, imd_meta)
    gefs_decoded = decode_gefs_via_wsl_eccodes(gefs_dl)

    all_rows: list[dict[str, Any]] = []
    clean_rows: list[dict[str, Any]] = []
    seen_case_ids: set[str] = set()
    exclusion_counts: dict[str, int] = {}

    for valid_d in valid_dates:
        issue_d = valid_d - dt.timedelta(days=1)
        valid_iso = valid_d.isoformat()
        issue_iso = issue_d.isoformat()
        case_id = f"gefs-c00-{issue_d.strftime('%Y%m%d')}00-valid-{valid_d.strftime('%Y%m%d')}-pt-26.5N-88.75E"
        split = assign_split(valid_d.year, start_year, end_year)

        flags: list[str] = []
        if case_id in seen_case_ids:
            flags.append("DUPLICATE_CASE_ID")
        seen_case_ids.add(case_id)

        dl_info = gefs_dl.get(issue_iso, {"status": "MISSING_DL"})
        dec = gefs_decoded.get(issue_iso)
        obs = obs_by_date.get(valid_iso)

        if dl_info.get("status") not in ("DOWNLOADED", "CACHED", "REUSED_SMOKE_FILE"):
            flags.append(f"GEFS_FETCH_{dl_info.get('status', 'ERROR')}")
        if dec is None:
            flags.append("MISSING_GEFS_DECODE")
        else:
            if dec.get("status") != "OK":
                flags.extend(dec.get("flags", ["GEFS_DECODE_ERROR"]))
            else:
                # Preserve non-fatal informational flags like QUANTIZATION_NOISE_CLAMPED separately
                pass

        if obs is None:
            flags.append("MISSING_IMD_DATE")
        else:
            if obs["is_missing"]:
                flags.append("MISSING_IMD_VALUE")
            if obs["is_invalid"]:
                flags.append("INVALID_IMD_VALUE")
            if obs["duplicate_in_imd"]:
                flags.append("DUPLICATE_IMD_DATE")

        include = len(flags) == 0
        if include:
            forecast_mm = float(dec["forecast_mm"])
            observed_mm = float(obs["observed_mm"])
            signed_error_mm = round(forecast_mm - observed_mm, 6)
            abs_error_mm = round(abs(signed_error_mm), 6)
            qflag = "OK"
            if dec.get("flags"):
                qflag = "OK|" + "|".join(dec["flags"])
        else:
            forecast_mm = float(dec["forecast_mm"]) if (dec and dec.get("forecast_mm") is not None) else None
            observed_mm = obs["observed_mm"] if obs else None
            signed_error_mm = None
            abs_error_mm = None
            qflag = "|".join(flags)
            for fl in flags:
                exclusion_counts[fl] = exclusion_counts.get(fl, 0) + 1

        row = {
            "case_id": case_id,
            "forecast_source": "NOAA_GEFSv12_reforecast",
            "forecast_version": "GEFSv12",
            "forecast_member": "c00",
            "verification_source": "IMD_RF25_0.25deg_daily",
            "issue_time_utc": f"{issue_iso}T00:00:00Z",
            "valid_date_imd": valid_iso,
            "valid_start_utc": f"{issue_iso}T03:00:00Z",
            "valid_end_utc": f"{valid_iso}T03:00:00Z",
            "valid_year": valid_d.year,
            "valid_month": valid_d.month,
            "valid_day_of_year": valid_d.timetuple().tm_yday,
            "split": split,
            "units": "mm",
            "lat": TARGET_LAT,
            "lon": TARGET_LON,
            "gefs_lat": dec.get("gefs_lat") if dec else None,
            "gefs_lon": dec.get("gefs_lon") if dec else None,
            "imd_lat": obs.get("imd_lat") if obs else None,
            "imd_lon": obs.get("imd_lon") if obs else None,
            "fcst_0_3h_mm": dec.get("fcst_0_3h_mm") if dec else None,
            "fcst_0_6h_mm": dec.get("fcst_0_6h_mm") if dec else None,
            "fcst_3_6h_mm": dec.get("fcst_3_6h_mm") if dec else None,
            "fcst_6_12h_mm": dec.get("fcst_6_12h_mm") if dec else None,
            "fcst_12_18h_mm": dec.get("fcst_12_18h_mm") if dec else None,
            "fcst_18_24h_mm": dec.get("fcst_18_24h_mm") if dec else None,
            "fcst_24_27h_mm": dec.get("fcst_24_27h_mm") if dec else None,
            "forecast_mm": forecast_mm,
            "observed_mm": round(observed_mm, 6) if observed_mm is not None else None,
            "signed_error_mm": signed_error_mm,
            "abs_error_mm": abs_error_mm,
            "gefs_decoder": dec.get("decoder") if dec else None,
            "gefs_file_sha256": dl_info.get("grib_sha256"),
            "gefs_idx_sha256": dl_info.get("idx_sha256"),
            "imd_file_sha256": obs.get("imd_file_sha256") if obs else None,
            "quality_flag": qflag,
            "included_in_modeling": "true" if include else "false",
        }
        all_rows.append(row)
        if include:
            clean_rows.append(row)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for path, rows in ((ALL_CSV_PATH, all_rows), (CLEAN_CSV_PATH, clean_rows)):
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    # Verify 2019-07-10 smoke case appears once and lands in test
    smoke_matches = [r for r in clean_rows if r["issue_time_utc"] == "2019-07-10T00:00:00Z"]
    smoke_check: dict[str, Any] = {
        "matches_in_clean_dataset": len(smoke_matches),
        "expected_forecast_mm": 42.39,
        "expected_observed_mm": 43.4558,
    }
    if len(smoke_matches) == 1:
        sm = smoke_matches[0]
        smoke_check.update(
            {
                "case_id": sm["case_id"],
                "split": sm["split"],
                "forecast_mm": sm["forecast_mm"],
                "observed_mm": sm["observed_mm"],
                "abs_error_mm": sm["abs_error_mm"],
                "forecast_match_within_1e_3": abs(sm["forecast_mm"] - 42.39) < 1e-3,
                "observed_match_within_1e_3": abs(sm["observed_mm"] - 43.4558) < 1e-3,
                "in_test_split": sm["split"] == "test",
            }
        )

    # Compute quality summaries
    by_year: dict[str, dict[str, Any]] = {}
    for yr in years:
        yr_all = [r for r in all_rows if r["valid_year"] == yr]
        yr_clean = [r for r in clean_rows if r["valid_year"] == yr]
        by_year[str(yr)] = {
            "split": assign_split(yr, start_year, end_year),
            "scheduled": len(yr_all),
            "included": len(yr_clean),
            "excluded": len(yr_all) - len(yr_clean),
        }

    by_split: dict[str, dict[str, Any]] = {}
    for sp in ("train", "validation", "test"):
        sp_all = [r for r in all_rows if r["split"] == sp]
        sp_clean = [r for r in clean_rows if r["split"] == sp]
        by_split[sp] = {
            "scheduled": len(sp_all),
            "included": len(sp_clean),
            "excluded": len(sp_all) - len(sp_clean),
        }

    def _stats(vals: list[float]) -> dict[str, Any]:
        if not vals:
            return {"count": 0}
        arr = np.array(vals, dtype=float)
        return {
            "count": int(arr.size),
            "min": round(float(arr.min()), 4),
            "p25": round(float(np.percentile(arr, 25)), 4),
            "median": round(float(np.median(arr)), 4),
            "mean": round(float(arr.mean()), 4),
            "p75": round(float(np.percentile(arr, 75)), 4),
            "p95": round(float(np.percentile(arr, 95)), 4),
            "p99": round(float(np.percentile(arr, 99)), 4),
            "max": round(float(arr.max()), 4),
        }

    quant_clamped_count = sum(
        1 for r in clean_rows if "QUANTIZATION_NOISE_CLAMPED" in str(r["quality_flag"])
    )
    heavy_obs_ge_100 = sum(1 for r in clean_rows if float(r["observed_mm"]) >= 100.0)
    heavy_fcst_ge_100 = sum(1 for r in clean_rows if float(r["forecast_mm"]) >= 100.0)

    report = {
        "report_version": "1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experiment_label": "exploratory point-scale retrospective dataset; NOT a Teesta basin average; NOT operational skill",
        "scope": {
            "point_lat": TARGET_LAT,
            "point_lon": TARGET_LON,
            "spatial_support": "SINGLE_NEAREST_0.25_DEG_GRID_CELL_POINT_SCALE_ONLY",
            "forecast_product": "NOAA GEFSv12 Retrospective Reforecast 00Z control member c00 APCP/tp (+3h to +27h)",
            "verification_product": "IMD 0.25-deg daily gridded rainfall (indYYYY_rfp25.nc, 24h ending 03:00 UTC on valid_date_imd)",
            "target_definition": "abs_error_mm = abs(forecast_mm - observed_mm)",
            "bust_threshold_defined": False,
            "p_bust_defined": False,
        },
        "coverage": {
            "requested_ideal_years": "2000-2019 Jun-Sep (2,440 days)",
            "actual_years": f"{start_year}-{end_year} Jun-Sep ({len(valid_dates)} days)",
            "reduced_coverage_reason": (
                "Measured pooled S3 byte-range throughput was ~1.18 MB/s (~2.13 MB/date for 6 required GRIB2 messages). "
                "2000-2019 (~5.2 GB GEFS + ~457 MB IMD) was estimated at ~85 min; 2010-2019 (~2.6 GB GEFS + ~203 MB IMD) "
                "was selected per fallback rule."
            )
            if start_year == 2010
            else None,
            "first_valid_date_imd": valid_dates[0].isoformat(),
            "last_valid_date_imd": valid_dates[-1].isoformat(),
            "first_issue_time_utc": f"{issue_dates[0].isoformat()}T00:00:00Z",
            "last_issue_time_utc": f"{issue_dates[-1].isoformat()}T00:00:00Z",
            "scheduled_cases": len(all_rows),
            "included_clean_cases": len(clean_rows),
            "excluded_cases": len(all_rows) - len(clean_rows),
            "duplicate_case_ids": len(all_rows) - len(seen_case_ids),
            "quantization_noise_clamped_cases": quant_clamped_count,
            "heavy_rain_preserved": {
                "observed_ge_100mm_cases": heavy_obs_ge_100,
                "forecast_ge_100mm_cases": heavy_fcst_ge_100,
            },
        },
        "splits_chronological": by_split,
        "by_year": by_year,
        "exclusion_reasons": exclusion_counts,
        "value_ranges_clean": {
            "forecast_mm": _stats([float(r["forecast_mm"]) for r in clean_rows]),
            "observed_mm": _stats([float(r["observed_mm"]) for r in clean_rows]),
            "signed_error_mm": _stats([float(r["signed_error_mm"]) for r in clean_rows]),
            "abs_error_mm": _stats([float(r["abs_error_mm"]) for r in clean_rows]),
        },
        "smoke_case_2019_07_10_check": smoke_check,
        "imd_annual_files": {str(k): v for k, v in imd_year_audit.items()},
        "local_gitignored_outputs": {
            "clean_csv": str(CLEAN_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "all_csv": str(ALL_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "clean_csv_sha256": sha256_file(CLEAN_CSV_PATH),
        },
        "elapsed_seconds": round(time.time() - t0, 2),
    }

    COVERAGE_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {CLEAN_CSV_PATH} ({len(clean_rows)} rows) and {COVERAGE_REPORT_PATH}", flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build CASTGUARD point-scale dataset v1.")
    parser.add_argument("--start-year", type=int, default=2010)
    parser.add_argument("--end-year", type=int, default=2019)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    build_dataset(start_year=args.start_year, end_year=args.end_year, workers=args.workers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
