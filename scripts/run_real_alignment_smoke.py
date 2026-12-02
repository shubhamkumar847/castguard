"""CASTGUARD real retrospective point-scale alignment smoke test.

Reads the downloaded NOAA GEFSv12 reforecast GRIB2 (2019-07-10 00 UTC, c00)
and IMD 0.25-deg daily gridded rainfall NetCDF (2019) from data/raw/,
verifies decoded message intervals and accumulation consistency, aligns the
nearest IMD grid cell (26.5 N, 88.75 E) for the 24h window ending 03 UTC on
2019-07-11, and emits one unlabelled smoke-test record with p_bust=null and
bust_label=null. Does not train a model, generate skill metrics, or claim a
basin-wide average.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
import scipy.io

ROOT = Path(__file__).resolve().parents[1]
IMD_PATH = ROOT / "data/raw/imd/ind2019_rfp25.nc"
GRIB_PATH = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2"
IDX_PATH = ROOT / "data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2.idx"
OUT_PATH = ROOT / "data/processed/real_alignment_smoke_20190710_c00.json"

TARGET_LAT = 26.5
TARGET_LON = 88.7
TARGET_END_DATE = dt.date(2019, 7, 11)

IMD_URL = "https://www.imdpune.gov.in/cmpg/Griddata/RF25.php"
IMD_PAGE_URL = "https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html"
IMD_GEE_DOC_URL = "https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL"
GEFS_GRIB_URL = "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/2019/2019071000/c00/Days:1-10/apcp_sfc_2019071000_c00.grib2"
GEFS_IDX_URL = GEFS_GRIB_URL + ".idx"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def grib_signed_int(raw_bytes: bytes) -> int:
    n = len(raw_bytes)
    val = int.from_bytes(raw_bytes, "big", signed=False)
    sign_bit = 1 << (8 * n - 1)
    return -(val & (sign_bit - 1)) if (val & sign_bit) else val


def decode_grib2_drt53_message(msg: bytes) -> dict:
    """Decode one WMO GRIB2 message packed with Data Representation Template 5.3."""
    if msg[:4] != b"GRIB" or msg[-4:] != b"7777":
        raise ValueError("Invalid GRIB2 framing")
    discipline = msg[6]
    edition = msg[7]
    if edition != 2:
        raise ValueError(f"Expected GRIB edition 2, got {edition}")

    pos = 16
    sec1 = sec3 = sec4 = sec5 = sec6 = sec7 = None
    while pos < len(msg) - 4:
        if msg[pos : pos + 4] == b"7777":
            break
        slen, snum = struct.unpack(">IB", msg[pos : pos + 5])
        sec = msg[pos : pos + slen]
        if snum == 1:
            sec1 = sec
        elif snum == 3:
            sec3 = sec
        elif snum == 4:
            sec4 = sec
        elif snum == 5:
            sec5 = sec
        elif snum == 6:
            sec6 = sec
        elif snum == 7:
            sec7 = sec
        pos += slen

    if any(s is None for s in (sec1, sec3, sec4, sec5, sec6, sec7)):
        raise ValueError("Missing required GRIB2 section")

    yr, mo, dy, hr, mn, sc = struct.unpack(">HBBBBB", sec1[12:19])
    ref_time = dt.datetime(yr, mo, dy, hr, mn, sc, tzinfo=dt.timezone.utc)

    grid_tmpl = struct.unpack(">H", sec3[12:14])[0]
    ni, nj = struct.unpack(">II", sec3[30:38])
    la1 = grib_signed_int(sec3[46:50]) / 1e6
    lo1 = grib_signed_int(sec3[50:54]) / 1e6
    la2 = grib_signed_int(sec3[55:59]) / 1e6
    lo2 = grib_signed_int(sec3[59:63]) / 1e6
    di = struct.unpack(">I", sec3[63:67])[0] / 1e6
    dj = struct.unpack(">I", sec3[67:71])[0] / 1e6
    scan_mode = sec3[71]
    if grid_tmpl != 0 or scan_mode != 0:
        raise ValueError(f"Unsupported grid template/scan mode: {grid_tmpl}/{scan_mode}")

    pdt = struct.unpack(">H", sec4[7:9])[0]
    if pdt != 11:
        raise ValueError(f"Expected PDT 4.11 (ensemble accumulation), got 4.{pdt}")
    cat, param_num = sec4[9], sec4[10]
    fcst_unit, start_step = struct.unpack(">Bi", sec4[17:22])
    pert_type, pert_num, n_ens = sec4[34], sec4[35], sec4[36]
    ey, em, ed, eh, emn, es = struct.unpack(">HBBBBB", sec4[37:44])
    end_time = dt.datetime(ey, em, ed, eh, emn, es, tzinfo=dt.timezone.utc)
    stat_proc, tr_type, len_unit, len_tr = struct.unpack(">BBBi", sec4[49:56])
    if fcst_unit != 1 or len_unit != 1:
        raise ValueError(f"Expected hourly step units (code 1), got {fcst_unit}/{len_unit}")

    npts, drt = struct.unpack(">IH", sec5[5:11])
    if drt != 3:
        raise ValueError(f"Expected DRT 5.3, got 5.{drt}")
    if sec6[5] != 255:
        raise ValueError(f"Unsupported bitmap indicator: {sec6[5]}")

    ref_val = struct.unpack(">f", sec5[11:15])[0]
    bin_scale = grib_signed_int(sec5[15:17])
    dec_scale = grib_signed_int(sec5[17:19])
    nbits = sec5[19]
    ng = struct.unpack(">I", sec5[31:35])[0]
    ref_gw, bits_gw = sec5[35], sec5[36]
    ref_gl, len_inc, true_last_len, bits_gl = struct.unpack(">IBIB", sec5[37:47])
    order_sd, oct_extra = sec5[47], sec5[48]
    if order_sd != 2:
        raise ValueError(f"Expected 2nd-order spatial differencing, got order={order_sd}")

    payload = sec7[5:]
    bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8))
    total_bits = len(bits)
    bit_pos = 0

    def read_uint_scalar(nb: int) -> int:
        nonlocal bit_pos
        if nb == 0:
            return 0
        chunk = bits[bit_pos : bit_pos + nb]
        bit_pos += nb
        val = 0
        for b in chunk:
            val = (val << 1) | int(b)
        return val

    def read_sint_scalar(nb: int) -> int:
        nonlocal bit_pos
        if nb == 0:
            return 0
        sign = int(bits[bit_pos])
        mag = 0
        for b in bits[bit_pos + 1 : bit_pos + nb]:
            mag = (mag << 1) | int(b)
        bit_pos += nb
        return -mag if sign else mag

    def read_uint_vec(count: int, nb: int) -> np.ndarray:
        nonlocal bit_pos
        if nb == 0:
            return np.zeros(count, dtype=np.int64)
        sl = bits[bit_pos : bit_pos + count * nb].reshape(count, nb)
        bit_pos += count * nb
        weights = (1 << np.arange(nb - 1, -1, -1, dtype=np.int64))
        return sl @ weights

    nb_extra = oct_extra * 8
    g_init = [read_uint_scalar(nb_extra) for _ in range(order_sd)]
    g_min = read_sint_scalar(nb_extra)

    group_refs = read_uint_vec(ng, nbits)
    bit_pos = (bit_pos + 7) // 8 * 8
    group_widths = ref_gw + read_uint_vec(ng, bits_gw)
    bit_pos = (bit_pos + 7) // 8 * 8
    group_lens = ref_gl + len_inc * read_uint_vec(ng, bits_gl)
    group_lens[-1] = true_last_len
    bit_pos = (bit_pos + 7) // 8 * 8

    if int(group_lens.sum()) != npts:
        raise ValueError(f"Group length sum {int(group_lens.sum())} != npts {npts}")

    val_gw = np.repeat(group_widths, group_lens)
    vals = np.repeat(group_refs, group_lens).astype(np.int64)
    bit_ends = bit_pos + np.cumsum(val_gw, dtype=np.int64)
    bit_starts = bit_ends - val_gw
    bit_pos = int(bit_ends[-1]) if len(bit_ends) else bit_pos

    for gw in np.unique(val_gw):
        gw_i = int(gw)
        if gw_i == 0:
            continue
        mask = val_gw == gw_i
        idx = bit_starts[mask][:, None] + np.arange(gw_i, dtype=np.int64)[None, :]
        weights = 1 << np.arange(gw_i - 1, -1, -1, dtype=np.int64)
        vals[mask] += bits[idx] @ weights

    bits_remaining = total_bits - bit_pos
    if not (0 <= bits_remaining < 8):
        raise ValueError(f"Unexpected trailing bits in Section 7: {bits_remaining}")

    h = np.empty(npts, dtype=np.int64)
    h[0], h[1] = g_init[0], g_init[1]
    d1 = np.empty(npts - 1, dtype=np.int64)
    d1[0] = h[1] - h[0]
    d1[1:] = d1[0] + np.cumsum(vals[2:] + g_min)
    h[1:] = h[0] + np.cumsum(d1)

    data = ((ref_val + h.astype(np.float64) * (2.0 ** bin_scale)) * (10.0 ** (-dec_scale))).reshape((nj, ni))
    lats = np.linspace(la1, la2, nj)
    lons = np.linspace(lo1, lo2, ni)

    return {
        "lats": lats,
        "lons": lons,
        "data": data,
        "metadata": {
            "discipline": discipline,
            "category": cat,
            "parameter_number": param_num,
            "pdt": pdt,
            "drt": f"5.{drt}",
            "perturbation_type": pert_type,
            "perturbation_number": pert_num,
            "ensemble_total": n_ens,
            "ref_time_utc": ref_time.isoformat().replace("+00:00", "Z"),
            "start_step_hours": start_step,
            "end_step_hours": start_step + len_tr,
            "accumulation_length_hours": len_tr,
            "statistical_process_code": stat_proc,
            "time_range_type_code": tr_type,
            "valid_start_utc": (ref_time + dt.timedelta(hours=start_step)).isoformat().replace("+00:00", "Z"),
            "valid_end_utc": end_time.isoformat().replace("+00:00", "Z"),
            "grid": {"ni": ni, "nj": nj, "la1": la1, "lo1": lo1, "la2": la2, "lo2": lo2, "di": di, "dj": dj, "scan_mode": scan_mode},
            "decimal_scale_D": dec_scale,
            "units_wmo": "kg m-2 (equivalent to mm for liquid water)",
            "section7_bits_remaining": bits_remaining,
        },
    }


def read_first_n_grib2_messages(path: Path, count: int) -> list[dict]:
    decoded = []
    with path.open("rb") as f:
        for _ in range(count):
            sec0 = f.read(16)
            if len(sec0) < 16 or sec0[:4] != b"GRIB":
                raise EOFError("Truncated GRIB2 message header")
            total_len = struct.unpack(">Q", sec0[8:16])[0]
            body = f.read(total_len - 16)
            if len(body) != total_len - 16:
                raise EOFError("Truncated GRIB2 message body")
            decoded.append(decode_grib2_drt53_message(sec0 + body))
    return decoded


def decode_imd_point(path: Path, target_lat: float, target_lon: float, target_date: dt.date) -> dict:
    with scipy.io.netcdf_file(str(path), "r", mmap=False) as ds:
        global_attrs = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in ds._attributes.items()}
        lats = ds.variables["LATITUDE"][:].astype(float)
        lons = ds.variables["LONGITUDE"][:].astype(float)
        times = ds.variables["TIME"][:].astype(float)
        time_attrs = {k: (v.decode() if isinstance(v, bytes) else str(v)) for k, v in ds.variables["TIME"]._attributes.items()}
        rf_attrs = {k: (v.decode() if isinstance(v, bytes) else float(v)) for k, v in ds.variables["RAINFALL"]._attributes.items()}
        rf = ds.variables["RAINFALL"][:]

    origin = dt.datetime(1900, 12, 31, tzinfo=dt.timezone.utc)
    dates = [(origin + dt.timedelta(days=float(t))).date() for t in times]
    matches = [i for i, d in enumerate(dates) if d == target_date]
    if len(matches) != 1:
        raise ValueError(f"Expected 1 IMD record for {target_date}, found {len(matches)}")
    t_idx = matches[0]
    lat_idx = int(np.argmin(np.abs(lats - target_lat)))
    lon_idx = int(np.argmin(np.abs(lons - target_lon)))
    val = float(rf[t_idx, lat_idx, lon_idx])
    missing_val = float(rf_attrs.get("missing_value", -999.0))
    if val == missing_val or np.isnan(val):
        raise ValueError(f"Missing IMD rainfall value at {target_date} ({lats[lat_idx]}, {lons[lon_idx]})")

    return {
        "global_attrs": global_attrs,
        "time_attrs": time_attrs,
        "rainfall_attrs": rf_attrs,
        "grid_shape": {"time": int(rf.shape[0]), "lat": int(rf.shape[1]), "lon": int(rf.shape[2])},
        "lat_bounds": [float(lats[0]), float(lats[-1]), float(lats[1] - lats[0])],
        "lon_bounds": [float(lons[0]), float(lons[-1]), float(lons[1] - lons[0])],
        "matched_time_index": int(t_idx),
        "raw_time_value": float(times[t_idx]),
        "decoded_time_stamp_utc": (origin + dt.timedelta(days=float(times[t_idx]))).isoformat().replace("+00:00", "Z"),
        "nearest_lat": float(lats[lat_idx]),
        "nearest_lon": float(lons[lon_idx]),
        "observed_mm": val,
    }


def run_smoke_test() -> dict:
    imd_info = decode_imd_point(IMD_PATH, TARGET_LAT, TARGET_LON, TARGET_END_DATE)
    msgs = read_first_n_grib2_messages(GRIB_PATH, 10)

    # Verify non-decreasing cumulative pairs across all 1,038,240 grid points
    # within the coarser GRIB2 decimal scaling step 10^(-min(D_short, D_long))
    pair_checks = []
    for i in range(0, 10, 2):
        m3 = msgs[i]
        m6 = msgs[i + 1]
        assert m3["metadata"]["start_step_hours"] == m6["metadata"]["start_step_hours"]
        assert m3["metadata"]["end_step_hours"] - m3["metadata"]["start_step_hours"] == 3
        assert m6["metadata"]["end_step_hours"] - m6["metadata"]["start_step_hours"] == 6
        coarser_d = min(m3["metadata"]["decimal_scale_D"], m6["metadata"]["decimal_scale_D"])
        quant_tol = (10.0 ** (-coarser_d)) + 1e-6
        diff = m6["data"] - m3["data"]
        min_diff = float(diff.min())
        frac_within_tol = float((diff >= -quant_tol).mean())
        if frac_within_tol < 1.0:
            raise AssertionError(
                f"Accumulation monotonicity check failed for pair {i+1}/{i+2}: "
                f"min_diff={min_diff}, frac_within_tol={frac_within_tol}, tol={quant_tol}"
            )
        pair_checks.append(
            {
                "short_step": f"{m3['metadata']['start_step_hours']}-{m3['metadata']['end_step_hours']}h",
                "long_step": f"{m6['metadata']['start_step_hours']}-{m6['metadata']['end_step_hours']}h",
                "short_decimal_scale_D": m3["metadata"]["decimal_scale_D"],
                "long_decimal_scale_D": m6["metadata"]["decimal_scale_D"],
                "quantization_tolerance_mm": round(quant_tol, 6),
                "global_min_diff_mm": round(min_diff, 4),
                "global_within_tolerance_fraction": frac_within_tol,
            }
        )

    lats_g = msgs[0]["lats"]
    lons_g = msgs[0]["lons"]
    g_lat_idx = int(np.argmin(np.abs(lats_g - imd_info["nearest_lat"])))
    g_lon_idx = int(np.argmin(np.abs(lons_g - imd_info["nearest_lon"])))
    gefs_lat = float(lats_g[g_lat_idx])
    gefs_lon = float(lons_g[g_lon_idx])

    # Confirm exact intervals for 2019-07-10T03:00:00Z -> 2019-07-11T03:00:00Z:
    # (0-6h - 0-3h) [03-06Z] + 6-12h + 12-18h + 18-24h + 24-27h [00-03Z next day]
    expected_steps = [(0, 3), (0, 6), (6, 9), (6, 12), (12, 15), (12, 18), (18, 21), (18, 24), (24, 27), (24, 30)]
    actual_steps = [(m["metadata"]["start_step_hours"], m["metadata"]["end_step_hours"]) for m in msgs]
    if actual_steps != expected_steps:
        raise AssertionError(f"Unexpected step sequence: {actual_steps}")

    v_0_3 = float(msgs[0]["data"][g_lat_idx, g_lon_idx])
    v_0_6 = float(msgs[1]["data"][g_lat_idx, g_lon_idx])
    v_3_6 = v_0_6 - v_0_3
    v_6_12 = float(msgs[3]["data"][g_lat_idx, g_lon_idx])
    v_12_18 = float(msgs[5]["data"][g_lat_idx, g_lon_idx])
    v_18_24 = float(msgs[7]["data"][g_lat_idx, g_lon_idx])
    v_24_27 = float(msgs[8]["data"][g_lat_idx, g_lon_idx])
    forecast_mm = v_3_6 + v_6_12 + v_12_18 + v_18_24 + v_24_27

    observed_mm = imd_info["observed_mm"]
    signed_error_mm = forecast_mm - observed_mm
    abs_error_mm = abs(signed_error_mm)

    record = {
        "record_type": "PROVISIONAL_REAL_RETROSPECTIVE_POINT_SCALE_ALIGNMENT_SMOKE_TEST",
        "gate_status": "PROVISIONAL_SMOKE_TEST_ONLY_NOT_PASSED",
        "scope_warning": "Provisional nearest IMD grid cell point-scale smoke test only; NOT a Teesta basin average, NOT a passed basin-data gate, and NOT model skill evidence.",
        "case_id": "smoke-2019071000-c00-pt-26.5N-88.75E",
        "forecast_product": "NOAA GEFSv12 Retrospective Reforecast control member c00 total precipitation (APCP/tp)",
        "verification_product": "IMD 0.25-deg Daily Gridded Rainfall (ind2019_rfp25.nc)",
        "forecast_issue_time_utc": msgs[0]["metadata"]["ref_time_utc"],
        "valid_period_utc": {
            "start": "2019-07-10T03:00:00Z",
            "end": "2019-07-11T03:00:00Z",
            "duration_hours": 24,
        },
        "temporal_definition": {
            "forecast_intervals_used": [
                {"step": "0-6h minus 0-3h", "window_utc": "2019-07-10T03:00:00Z/2019-07-10T06:00:00Z", "value_mm": round(v_3_6, 4)},
                {"step": "6-12h", "window_utc": "2019-07-10T06:00:00Z/2019-07-10T12:00:00Z", "value_mm": round(v_6_12, 4)},
                {"step": "12-18h", "window_utc": "2019-07-10T12:00:00Z/2019-07-10T18:00:00Z", "value_mm": round(v_12_18, 4)},
                {"step": "18-24h", "window_utc": "2019-07-10T18:00:00Z/2019-07-11T00:00:00Z", "value_mm": round(v_18_24, 4)},
                {"step": "24-27h", "window_utc": "2019-07-11T00:00:00Z/2019-07-11T03:00:00Z", "value_mm": round(v_24_27, 4)},
            ],
            "imd_time_coordinate_in_file": {
                "raw_value": imd_info["raw_time_value"],
                "units": imd_info["time_attrs"]["units"],
                "decoded_timestamp": imd_info["decoded_time_stamp_utc"],
                "file_has_cell_methods_or_bounds": False,
                "documented_accumulation_window_note": "IMD/GEE catalog documents YYYY-MM-DD as 24h ending 08:30 IST (03:00 UTC) on that date.",
            },
        },
        "spatial_definition": {
            "requested_candidate_point": {"lat": TARGET_LAT, "lon": TARGET_LON},
            "nearest_imd_grid_cell": {"lat": imd_info["nearest_lat"], "lon": imd_info["nearest_lon"]},
            "matched_gefsv12_grid_cell": {"lat": gefs_lat, "lon": gefs_lon},
            "spatial_support": "SINGLE_NEAREST_0.25_DEG_GRID_CELL_POINT_SCALE_ONLY",
        },
        "variable": "accumulated_precipitation",
        "units": "mm",
        "forecast_value": round(forecast_mm, 4),
        "observed_value": round(observed_mm, 4),
        "continuous_error": {
            "signed_error_forecast_minus_obs_mm": round(signed_error_mm, 4),
            "abs_error_mm": round(abs_error_mm, 4),
        },
        "bust_label": None,
        "p_bust": None,
        "abstained": True,
        "advisory_only": True,
        "reason_codes": ["SMOKE_TEST_ONLY", "NO_TRAINED_MODEL", "BUST_THRESHOLD_OPEN"],
        "provenance": {
            "imd": {
                "url": IMD_URL,
                "page_url": IMD_PAGE_URL,
                "gee_doc_url": IMD_GEE_DOC_URL,
                "local_path": str(IMD_PATH.relative_to(ROOT)).replace("\\", "/"),
                "file_size_bytes": IMD_PATH.stat().st_size,
                "sha256": sha256_file(IMD_PATH),
                "decoder": "scipy.io.netcdf_file (NetCDF-3 classic)",
                "missing_value_convention": imd_info["rainfall_attrs"].get("missing_value"),
                "global_attrs": imd_info["global_attrs"],
            },
            "noaa_gefsv12": {
                "grib2_url": GEFS_GRIB_URL,
                "idx_url": GEFS_IDX_URL,
                "local_grib2_path": str(GRIB_PATH.relative_to(ROOT)).replace("\\", "/"),
                "local_idx_path": str(IDX_PATH.relative_to(ROOT)).replace("\\", "/"),
                "grib2_size_bytes": GRIB_PATH.stat().st_size,
                "idx_size_bytes": IDX_PATH.stat().st_size,
                "idx_sha256": sha256_file(IDX_PATH),
                "grib2_sha256": sha256_file(GRIB_PATH) if GRIB_PATH.stat().st_size == 28169736 else "INCOMPLETE_DOWNLOAD_AT_TIME_OF_RUN",
                "decoder": "Pure-Python WMO GRIB2 DRT 5.3 + NumPy (eccodes/cfgrib/netCDF4 in .venv blocked by Windows Application Control policy)",
                "monotonicity_checks": pair_checks,
            },
        },
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    result = run_smoke_test()
    print(json.dumps(result, indent=2))
