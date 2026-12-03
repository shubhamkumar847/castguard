"""Unit and integration tests for Phase 0.4 time-alignment, guards, and boundary edge cases."""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("eccodes")

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from check_time_alignment import (  # noqa: E402
    ForecastSegment,
    ForecastStepMeta,
    build_nonoverlapping_segments,
    compute_segment_field,
    compute_segment_field_with_stats,
    evaluate_lead_against_imd,
    load_grib2_values_map,
    match_forecast_to_imd_window,
    read_grib2_step_metadata,
    run_time_alignment_check,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "phase0_samples"


def _make_step(
    issue: dt.datetime,
    s: int,
    e: int,
    nj: int = 721,
    ni: int = 1440,
    pert: int = 0,
    path_name: str = "dummy.grib2",
) -> ForecastStepMeta:
    return ForecastStepMeta(
        path=Path(path_name),
        msg_index=1,
        issue_utc=issue,
        start_step_h=s,
        end_step_h=e,
        valid_start_utc=issue + dt.timedelta(hours=s),
        valid_end_utc=issue + dt.timedelta(hours=e),
        ni=ni,
        nj=nj,
        perturbation_number=pert,
    )


def test_exact_lead1_match_and_noncausal_rejection() -> None:
    issue = dt.datetime(2019, 7, 9, 0, 0, tzinfo=dt.timezone.utc)
    steps = [
        _make_step(issue, 0, 3),
        _make_step(issue, 0, 6),
        _make_step(issue, 6, 12),
        _make_step(issue, 12, 18),
        _make_step(issue, 18, 24),
        _make_step(issue, 24, 27),
    ]
    segs = build_nonoverlapping_segments(steps)

    w0 = {
        "imd_date_label": "2019-07-09",
        "window_start_utc": dt.datetime(2019, 7, 8, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc),
    }
    res0 = match_forecast_to_imd_window(issue, segs, w0)
    assert res0["status"] == "REJECTED"
    assert res0["reason"] == "NON_CAUSAL_PRE_ISSUE_WINDOW"

    w1 = {
        "imd_date_label": "2019-07-10",
        "window_start_utc": dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 10, 3, 0, tzinfo=dt.timezone.utc),
    }
    res1 = match_forecast_to_imd_window(issue, segs, w1)
    assert res1["status"] == "VALID"
    assert [s["step"] for s in res1["segments"]] == ["3-6", "6-12", "12-18", "18-24", "24-27"]


def test_quantization_clamp_and_excessive_negative_rejection() -> None:
    seg = ForecastSegment(
        start_step_h=3,
        end_step_h=6,
        operation="subtract_3h_from_6h",
        source_steps=((0, 6), (0, 3)),
        ni=2,
        nj=1,
    )
    vals_ok = {(0, 6): np.array([[0.0, 10.0]]), (0, 3): np.array([[0.10, 2.5]])}
    out, min_raw = compute_segment_field(vals_ok, seg)
    assert np.isclose(min_raw, -0.10)
    assert np.allclose(out, [[0.0, 7.5]])

    out2, min_raw2, raw_diff = compute_segment_field_with_stats(vals_ok, seg)
    assert raw_diff is not None
    assert np.allclose(raw_diff, [[-0.10, 7.5]])
    assert np.allclose(out2, out) and np.isclose(min_raw2, min_raw)

    vals_bad = {(0, 6): np.array([[0.0, 1.0]]), (0, 3): np.array([[0.50, 0.0]])}
    with pytest.raises(ValueError, match="exceeds quantization tolerance"):
        compute_segment_field(vals_bad, seg)


def test_lead9_valid_vs_lead10_boundary_and_truncated_rejection() -> None:
    """Verify AUD-007: Lead 9 [195,219]h valid vs Lead 10 [219,243]h MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE."""
    issue = dt.datetime(2019, 7, 9, 0, 0, tzinfo=dt.timezone.utc)
    steps: list[ForecastStepMeta] = []
    for h in range(0, 240, 6):
        steps.append(_make_step(issue, h, h + 3, nj=721, ni=1440))
        steps.append(_make_step(issue, h, h + 6, nj=721, ni=1440))
    for h in range(240, 384, 6):
        steps.append(_make_step(issue, h, h + 6, nj=361, ni=720))

    segs = build_nonoverlapping_segments(steps)

    w9 = {
        "imd_date_label": "2019-07-18",
        "window_start_utc": dt.datetime(2019, 7, 17, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 18, 3, 0, tzinfo=dt.timezone.utc),
    }
    res9 = match_forecast_to_imd_window(issue, segs, w9)
    assert res9["status"] == "VALID"
    assert res9["lead_day"] == 9
    assert [s["step"] for s in res9["segments"]] == ["195-198", "198-204", "204-210", "210-216", "216-219"]

    w10 = {
        "imd_date_label": "2019-07-19",
        "window_start_utc": dt.datetime(2019, 7, 18, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 19, 3, 0, tzinfo=dt.timezone.utc),
    }
    res10 = match_forecast_to_imd_window(issue, segs, w10)
    assert res10["status"] == "REJECTED"
    assert res10["reason"] == "MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE"

    # Truncated 0..102h at Lead 5
    steps_trunc = [s for s in steps if s.end_step_h <= 102]
    segs_trunc = build_nonoverlapping_segments(steps_trunc)
    w5 = {
        "imd_date_label": "2019-07-14",
        "window_start_utc": dt.datetime(2019, 7, 13, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 14, 3, 0, tzinfo=dt.timezone.utc),
    }
    res5 = match_forecast_to_imd_window(issue, segs_trunc, w5)
    assert res5["status"] == "REJECTED"
    assert res5["reason"] == "TRUNCATED_OR_MISSING_FORECAST_STEP"


def test_mixed_spatial_grid_in_window_rejected() -> None:
    issue = dt.datetime(2019, 7, 9, 0, 0, tzinfo=dt.timezone.utc)
    steps = [
        _make_step(issue, 0, 3, nj=721, ni=1440),
        _make_step(issue, 0, 6, nj=721, ni=1440),
        _make_step(issue, 6, 12, nj=721, ni=1440),
        _make_step(issue, 12, 18, nj=721, ni=1440),
        _make_step(issue, 18, 24, nj=721, ni=1440),
        _make_step(issue, 24, 27, nj=361, ni=720),  # deliberately coarse grid!
    ]
    segs = build_nonoverlapping_segments(steps)
    w1 = {
        "imd_date_label": "2019-07-10",
        "window_start_utc": dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 10, 3, 0, tzinfo=dt.timezone.utc),
    }
    res = match_forecast_to_imd_window(issue, segs, w1)
    assert res["status"] == "REJECTED"
    assert res["reason"] == "MIXED_SPATIAL_GRID_IN_WINDOW"


def test_mixed_issue_member_duplicate_and_non00z_guards() -> None:
    """Verify AUD-006 collision guards & non-00Z handling."""
    i1 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    i2 = dt.datetime(2019, 7, 9, 0, 0, tzinfo=dt.timezone.utc)

    with pytest.raises(ValueError, match="Mixed issue_utc"):
        build_nonoverlapping_segments([_make_step(i1, 0, 3), _make_step(i2, 0, 6)])

    with pytest.raises(ValueError, match="Mixed perturbation_number"):
        build_nonoverlapping_segments([_make_step(i1, 0, 3, pert=0), _make_step(i1, 0, 6, pert=1)])

    with pytest.raises(ValueError, match="Duplicate step interval"):
        build_nonoverlapping_segments([_make_step(i1, 0, 3), _make_step(i1, 0, 3)])

    # Non-00 UTC cycle rejected when strict_00utc=True
    i_06z = dt.datetime(2019, 7, 9, 6, 0, tzinfo=dt.timezone.utc)
    w_any = {
        "imd_date_label": "2019-07-10",
        "window_start_utc": dt.datetime(2019, 7, 9, 3, 0, tzinfo=dt.timezone.utc),
        "window_end_utc": dt.datetime(2019, 7, 10, 3, 0, tzinfo=dt.timezone.utc),
    }
    res_06 = match_forecast_to_imd_window(i_06z, {}, w_any, strict_00utc=True)
    assert res_06["status"] == "REJECTED"
    assert res_06["reason"] == "UNSUPPORTED_NON_00UTC_ISSUE_CYCLE"


def test_binary_grib2_mixed_cycle_and_member_guards(tmp_path: Path) -> None:
    """Test real binary GRIB2 bundle validation guards on read_grib2_step_metadata & load_grib2_values_map."""
    g1 = RAW_DIR / "gefsv12_reforecast" / "subset_0_30h__apcp_sfc_2019071000_p05.grib2"
    g2 = RAW_DIR / "gefsv12_reforecast" / "subset_0_30h__apcp_sfc_2019071000_p06.grib2"
    g3 = RAW_DIR / "gefsv12_reforecast" / "subset_0_102h__apcp_sfc_2019070800_c00.grib2"
    if not (g1.exists() and g2.exists() and g3.exists()):
        pytest.skip("Real Phase 0 sample GRIB2s not present")

    with pytest.raises(ValueError, match="Mixed perturbationNumber"):
        read_grib2_step_metadata([g1, g2])

    with pytest.raises(ValueError, match="Duplicate GRIB2 step interval"):
        read_grib2_step_metadata([g1, g1])

    with pytest.raises(ValueError, match="Mixed issue/member cycle"):
        load_grib2_values_map([g1, g2])

    with pytest.raises(ValueError, match="Mixed forecast issue_utc"):
        read_grib2_step_metadata([g1, g3])

    empty_bin = tmp_path / "empty.grib2"
    empty_bin.write_bytes(b"")
    with pytest.raises(ValueError, match="No GRIB2"):
        read_grib2_step_metadata([empty_bin])


def test_year_boundary_missing_imd_date_resilience() -> None:
    """Verify AUD-016: missing Dec->Jan date produces structured rejection instead of KeyError."""
    dec_issue = dt.datetime(2019, 12, 31, 0, 0, tzinfo=dt.timezone.utc)
    imd_by_date = {
        "2019-12-31": {
            "imd_date_label": "2019-12-31",
            "window_start_utc": dt.datetime(2019, 12, 30, 3, 0, tzinfo=dt.timezone.utc),
            "window_end_utc": dt.datetime(2019, 12, 31, 3, 0, tzinfo=dt.timezone.utc),
        }
    }
    res = evaluate_lead_against_imd(dec_issue, {}, imd_by_date, lead_day=2)
    assert res["status"] == "REJECTED"
    assert res["reason"] == "MISSING_IMD_VERIFICATION_DATE"
    assert res["imd_date_label"] == "2020-01-02"


def test_run_time_alignment_check_on_real_samples(tmp_path: Path) -> None:
    if not (RAW_DIR / "imd_rainfall" / "ind2019_rfp25.nc").exists():
        pytest.skip("Real Phase 0 sample files not present")
    rep_out = tmp_path / "time_alignment_test.json"
    rep = run_time_alignment_check(RAW_DIR, rep_out)
    assert rep_out.exists()
    assert rep["full_run_2019070900_c00_d1_to_d16"]["valid_count"] == 9
    assert rep["full_run_2019070900_c00_d1_to_d16"]["rejected_count"] == 8
    assert rep["phase_shift_sensitivity_00z_vs_03z_lead1"]["india_bbox_mae_shift_mm"] > 1.0
