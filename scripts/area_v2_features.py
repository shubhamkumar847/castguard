"""Shared, strictly causal (t0-only) feature engineering and input validation for area dataset v2.1.

Scope:
  Offline research-only retrospective GEFSv12 c00 (+3h to +27h) area-mean rainfall
  absolute error estimation across 25 fixed Northeast India HydroBASINS sub-basins.
  NOT flood prediction, NOT calibrated P(BUST), NOT an operational or advisory service.

Design principle:
  One pure, data-independent module imported by both scripts/train_exploratory_area_v2_1.py
  and scripts/infer_exploratory_area_v2.py to guarantee zero training/serving skew.
"""

from __future__ import annotations

import functools
import math
from collections import defaultdict
from typing import Any, Mapping, Sequence

import numpy as np
from sklearn.compose import TransformedTargetRegressor

ALLOWED_MONSOON_MONTHS = frozenset({6, 7, 8, 9})
MIN_MONSOON_DOY = 152  # June 1 (non-leap)
MAX_MONSOON_DOY = 274  # Sept 30 (leap)
INTERVAL_SUM_TOLERANCE_MM = 1e-3
CELL_MAX_TOLERANCE_MM = 1e-3
SYNOPTIC_EPS_MM = 1.0
DEFAULT_NEIGHBOR_K = 4

REQUIRED_FORECAST_INPUT_FIELDS = (
    "area_id",
    "valid_month",
    "valid_day_of_year",
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "fcst_cell_max_mm",
    "fcst_cell_std_mm",
)

STATIC_AREA_METADATA_FIELDS = (
    "polygon_area_km2",
    "imd_valid_cells",
    "imd_valid_fraction",
    "centroid_lat",
    "centroid_lon",
    "hydrobasins_level",
)

FORBIDDEN_POST_T0_FIELDS = frozenset(
    {
        "observed_mm",
        "obs_cell_max_mm",
        "obs_cell_std_mm",
        "signed_error_mm",
        "abs_error_mm",
        "bust_label",
        "bust_threshold",
        "p_bust",
        "flood_probability",
        "warning",
        "danger_level",
        "operational_score",
        "verification",
        "river_discharge_m3s",
        "water_level_m",
    }
)

MODEL_V2_1_FEATURE_NAMES = [
    # 0..18: exact v2 base t0 & static features (area_code at index 12)
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "fcst_cell_max_mm",
    "fcst_cell_std_mm",
    "valid_month",
    "doy_sin",
    "doy_cos",
    "area_code",
    "polygon_area_km2",
    "imd_valid_cells",
    "imd_valid_fraction",
    "centroid_lat",
    "centroid_lon",
    "hydrobasins_level",
    # 19..28: single-basin t0 structural/intensity transforms
    "peak_sub6h_rate_mm_per_h",
    "std_sub6h_rate_mm_per_h",
    "early_half_frac",
    "leadin_0_3h_ratio",
    "spatial_cv",
    "peak_to_mean_cell_ratio",
    "log1p_forecast_mm",
    "log1p_fcst_cell_max_mm",
    "log1p_fcst_0_3h_mm",
    "late_minus_early_mm",
    # 29..38: same-issue-time (t0) 25-basin synoptic & 4-neighbor forecast context
    "regional_fcst_mean_mm",
    "regional_fcst_std_mm",
    "regional_fcst_max_mm",
    "regional_fcst_p90_mm",
    "regional_frac_ge_10mm",
    "regional_frac_ge_25mm",
    "nbr4_idw_fcst_mean_mm",
    "fcst_minus_regional_mean_mm",
    "fcst_minus_nbr4_mean_mm",
    "fcst_to_regional_mean_ratio",
]

AREA_CODE_FEATURE_INDEX = MODEL_V2_1_FEATURE_NAMES.index("area_code")


class CausalityViolationError(ValueError):
    """Raised when a forbidden post-t0 observation, target, or warning field is passed."""


def make_nonnegative_regressor(est: Any) -> TransformedTargetRegressor:
    """Wrap any sklearn-compatible regressor in a portable TransformedTargetRegressor clipping >= 0.0."""
    return TransformedTargetRegressor(
        regressor=est,
        func=np.asarray,
        inverse_func=functools.partial(np.clip, a_min=0.0, a_max=None),
        check_inverse=False,
    )


def compute_neighbor_graph(
    area_metadata: Mapping[str, Mapping[str, Any]],
    k: int = DEFAULT_NEIGHBOR_K,
) -> dict[str, list[tuple[str, float]]]:
    """Build deterministic k-nearest-neighbor inverse-distance weights from static basin centroids."""
    area_ids = sorted(area_metadata.keys())
    if len(area_ids) <= 1:
        return {aid: [] for aid in area_ids}
    k_eff = min(k, len(area_ids) - 1)
    graph: dict[str, list[tuple[str, float]]] = {}
    for aid in area_ids:
        la = float(area_metadata[aid]["centroid_lat"])
        lo = float(area_metadata[aid]["centroid_lon"])
        dists: list[tuple[float, str]] = []
        for bid in area_ids:
            if bid == aid:
                continue
            lb = float(area_metadata[bid]["centroid_lat"])
            lob = float(area_metadata[bid]["centroid_lon"])
            cos_lat = math.cos(math.radians(0.5 * (la + lb)))
            d = math.hypot(la - lb, (lo - lob) * cos_lat)
            dists.append((d, bid))
        dists.sort(key=lambda item: (item[0], item[1]))
        top_k = dists[:k_eff]
        raw_weights = [1.0 / (d + 0.1) for d, _ in top_k]
        w_sum = sum(raw_weights)
        graph[aid] = [(bid, w / w_sum) for (_, bid), w in zip(top_k, raw_weights)]
    return graph


def assert_no_forbidden_keys(record: Mapping[str, Any]) -> None:
    """Raise CausalityViolationError if any post-t0 observation, target, or warning field is present."""
    present = sorted(FORBIDDEN_POST_T0_FIELDS.intersection(record.keys()))
    if present:
        raise CausalityViolationError(
            f"Forbidden post-t0 / unauthorized fields present in input record: {present}"
        )


def validate_forecast_record(
    record: Mapping[str, Any],
    allowed_area_ids: frozenset[str] | set[str],
    *,
    reject_forbidden_keys: bool = True,
) -> list[str]:
    """Validate one t0 forecast record; returns a list of structured reason codes (empty if valid)."""
    if reject_forbidden_keys:
        assert_no_forbidden_keys(record)

    reasons: list[str] = []

    missing = [f for f in REQUIRED_FORECAST_INPUT_FIELDS if f not in record or record[f] is None]
    if missing:
        reasons.append(f"MISSING_REQUIRED_FIELDS:{','.join(missing)}")
        return reasons

    aid = str(record["area_id"])
    if aid not in allowed_area_ids:
        reasons.append("UNSUPPORTED_AREA_ID")

    try:
        month = int(record["valid_month"])
        doy = int(record["valid_day_of_year"])
    except (TypeError, ValueError):
        reasons.append("INVALID_CALENDAR_FIELD")
        return reasons

    if month not in ALLOWED_MONSOON_MONTHS:
        reasons.append("OUT_OF_SEASON_MONTH")
    if not (MIN_MONSOON_DOY <= doy <= MAX_MONSOON_DOY):
        reasons.append("OUT_OF_SEASON_DOY")

    numeric_fields = (
        "forecast_mm",
        "fcst_0_3h_mm",
        "fcst_3_6h_mm",
        "fcst_6_12h_mm",
        "fcst_12_18h_mm",
        "fcst_18_24h_mm",
        "fcst_24_27h_mm",
        "fcst_cell_max_mm",
        "fcst_cell_std_mm",
    )
    vals: dict[str, float] = {}
    for field in numeric_fields:
        try:
            v = float(record[field])
        except (TypeError, ValueError):
            reasons.append(f"NON_NUMERIC_FIELD:{field}")
            continue
        if not math.isfinite(v):
            reasons.append(f"NON_FINITE_FIELD:{field}")
        elif v < 0.0:
            reasons.append(f"NEGATIVE_VALUE:{field}")
        else:
            vals[field] = v

    if len(vals) == len(numeric_fields):
        comp_sum = (
            vals["fcst_3_6h_mm"]
            + vals["fcst_6_12h_mm"]
            + vals["fcst_12_18h_mm"]
            + vals["fcst_18_24h_mm"]
            + vals["fcst_24_27h_mm"]
        )
        if abs(comp_sum - vals["forecast_mm"]) > INTERVAL_SUM_TOLERANCE_MM:
            reasons.append("INTERVAL_SUM_MISMATCH")
        if vals["fcst_cell_max_mm"] + CELL_MAX_TOLERANCE_MM < vals["forecast_mm"]:
            reasons.append("CELL_MAX_BELOW_AREA_MEAN")

    return reasons


def compute_snapshot_feature_rows(
    records_by_area: Mapping[str, Mapping[str, Any]],
    area_metadata: Mapping[str, Mapping[str, Any]],
    area_to_code: Mapping[str, int],
    neighbor_graph: Mapping[str, Sequence[tuple[str, float]]],
    ordered_area_ids: Sequence[str] | None = None,
) -> np.ndarray:
    """Build the (N, 39) strictly t0 feature matrix for one forecast issue-time snapshot across all 25 areas."""
    expected_areas = list(ordered_area_ids) if ordered_area_ids is not None else sorted(area_metadata.keys())
    if set(records_by_area.keys()) != set(expected_areas):
        missing = sorted(set(expected_areas) - set(records_by_area.keys()))
        extra = sorted(set(records_by_area.keys()) - set(expected_areas))
        raise ValueError(
            f"Snapshot must contain exact 25 supported areas for synoptic context. Missing={missing}, Extra={extra}"
        )

    fc_by_area = {aid: float(records_by_area[aid]["forecast_mm"]) for aid in expected_areas}
    fvals = np.asarray([fc_by_area[aid] for aid in expected_areas], dtype=np.float64)
    reg_mean = float(np.mean(fvals))
    reg_std = float(np.std(fvals))
    reg_max = float(np.max(fvals))
    reg_p90 = float(np.percentile(fvals, 90))
    reg_gt10 = float(np.mean(fvals >= 10.0))
    reg_gt25 = float(np.mean(fvals >= 25.0))

    rows_out: list[list[float]] = []
    for aid in expected_areas:
        rec = records_by_area[aid]
        meta = area_metadata[aid]
        fc = fc_by_area[aid]
        f03 = float(rec["fcst_0_3h_mm"])
        f36 = float(rec["fcst_3_6h_mm"])
        f612 = float(rec["fcst_6_12h_mm"])
        f1218 = float(rec["fcst_12_18h_mm"])
        f1824 = float(rec["fcst_18_24h_mm"])
        f2427 = float(rec["fcst_24_27h_mm"])
        fmax = float(rec["fcst_cell_max_mm"])
        fstd = float(rec["fcst_cell_std_mm"])
        month = float(rec["valid_month"])
        doy = float(rec["valid_day_of_year"])
        ang = 2.0 * math.pi * doy / 365.25

        rates = [f36 / 3.0, f612 / 6.0, f1218 / 6.0, f1824 / 6.0, f2427 / 3.0]
        peak_rate = max(rates)
        std_rate = float(np.std(rates))
        early_half = f36 + f612 + 0.5 * f1218
        late_half = 0.5 * f1218 + f1824 + f2427

        nbr_weights = neighbor_graph.get(aid, ())
        nbr_mean = sum(w * fc_by_area[nb] for nb, w in nbr_weights) if nbr_weights else reg_mean

        rows_out.append(
            [
                # 0..18: base v2 features
                fc,
                f03,
                f36,
                f612,
                f1218,
                f1824,
                f2427,
                fmax,
                fstd,
                month,
                math.sin(ang),
                math.cos(ang),
                float(area_to_code[aid]),
                float(meta["polygon_area_km2"]),
                float(meta["imd_valid_cells"]),
                float(meta["imd_valid_fraction"]),
                float(meta["centroid_lat"]),
                float(meta["centroid_lon"]),
                float(meta["hydrobasins_level"]),
                # 19..28: single-basin t0 structural transforms
                peak_rate,
                std_rate,
                early_half / (fc + SYNOPTIC_EPS_MM),
                f03 / (fc + SYNOPTIC_EPS_MM),
                fstd / (fc + SYNOPTIC_EPS_MM),
                fmax / (fc + SYNOPTIC_EPS_MM),
                math.log1p(fc),
                math.log1p(fmax),
                math.log1p(f03),
                late_half - early_half,
                # 29..38: same-issue-time multi-basin synoptic & neighbor context
                reg_mean,
                reg_std,
                reg_max,
                reg_p90,
                reg_gt10,
                reg_gt25,
                nbr_mean,
                fc - reg_mean,
                fc - nbr_mean,
                fc / (reg_mean + SYNOPTIC_EPS_MM),
            ]
        )

    mat = np.asarray(rows_out, dtype=np.float64)
    assert mat.shape == (len(expected_areas), len(MODEL_V2_1_FEATURE_NAMES))
    return mat


def build_v2_1_feature_matrix(
    rows: Sequence[Mapping[str, Any]],
    area_metadata: Mapping[str, Mapping[str, Any]],
    area_to_code: Mapping[str, int],
    neighbor_graph: Mapping[str, Sequence[tuple[str, float]]],
) -> np.ndarray:
    """Build the (len(rows), 39) feature matrix for a dataset split, preserving row order.

    Groups rows strictly by valid_date_imd (same t0 snapshot, zero cross-date leakage)
    and strips all non-allowlisted fields before feature computation.
    """
    overlap = FORBIDDEN_POST_T0_FIELDS.intersection(MODEL_V2_1_FEATURE_NAMES)
    if overlap:
        raise CausalityViolationError(f"Forbidden feature names in MODEL_V2_1_FEATURE_NAMES: {overlap}")

    n_rows = len(rows)
    out = np.empty((n_rows, len(MODEL_V2_1_FEATURE_NAMES)), dtype=np.float64)
    by_date: dict[str, list[tuple[int, Mapping[str, Any]]]] = defaultdict(list)
    for idx, r in enumerate(rows):
        by_date[str(r["valid_date_imd"])].append((idx, r))

    expected_areas = list(area_to_code.keys())
    for vd, items in by_date.items():
        records_by_area: dict[str, dict[str, Any]] = {}
        idx_by_area: dict[str, int] = {}
        for idx, r in items:
            aid = str(r["area_id"])
            if aid in records_by_area:
                raise ValueError(f"Duplicate area_id={aid} on date {vd}")
            # Project strictly to REQUIRED_FORECAST_INPUT_FIELDS so observed/target columns never enter!
            records_by_area[aid] = {k: r[k] for k in REQUIRED_FORECAST_INPUT_FIELDS}
            idx_by_area[aid] = idx

        snap_mat = compute_snapshot_feature_rows(
            records_by_area=records_by_area,
            area_metadata=area_metadata,
            area_to_code=area_to_code,
            neighbor_graph=neighbor_graph,
            ordered_area_ids=expected_areas,
        )
        for area_pos, aid in enumerate(expected_areas):
            out[idx_by_area[aid]] = snap_mat[area_pos]

    return out
