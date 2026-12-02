"""Hand-calculated & missing-member tests for CASTGUARD Phase 4.8, 4.9 & 4.10."""

from __future__ import annotations

import math

import pytest

from backend.phase4_features.ensemble_agreement import compute_ensemble_agreement
from backend.phase4_features.ensemble_centre import compute_ensemble_centre
from backend.phase4_features.ensemble_spread import compute_ensemble_spread
from backend.pipelines.contracts import ContractValidationError


def test_ensemble_centre_spread_and_hand_calculated_values() -> None:
    # Exact [2, 4, 6, 8, 10] -> mean=6, median=6, var=10, std=sqrt(10), q25=4, q75=8, q90=9.2, iqr=4, range=8
    members = {"c00": 2.0, "p01": 4.0, "p02": 6.0, "p03": 8.0, "p04": 10.0}
    c = compute_ensemble_centre(members)
    s = compute_ensemble_spread(members)
    a = compute_ensemble_agreement(members)

    assert c.fcst_c00_mm == 2.0
    assert math.isclose(c.fcst_ens_mean_mm or -1.0, 6.0, abs_tol=1e-9)
    assert math.isclose(c.fcst_ens_median_mm or -1.0, 6.0, abs_tol=1e-9)
    assert c.valid_member_count == 5 and c.valid_member_fraction == 1.0

    assert math.isclose(s.fcst_ens_std_mm or -1.0, math.sqrt(10.0), abs_tol=1e-9)
    assert s.fcst_ens_min_mm == 2.0 and s.fcst_ens_max_mm == 10.0
    assert math.isclose(s.fcst_ens_q25_mm or -1.0, 4.0, abs_tol=1e-9)
    assert math.isclose(s.fcst_ens_q75_mm or -1.0, 8.0, abs_tol=1e-9)
    assert math.isclose(s.fcst_ens_q90_mm or -1.0, 9.2, abs_tol=1e-9)
    assert math.isclose(s.fcst_ens_iqr_mm or -1.0, 4.0, abs_tol=1e-9)
    assert math.isclose(s.fcst_ens_range_mm or -1.0, 8.0, abs_tol=1e-9)

    # Sum of |xi-xj| over all 20 ordered pairs for [2,4,6,8,10] = 2 * (2+4+6+8 + 2+4+6 + 2+4 + 2) = 80 -> 80/20 = 4.0
    assert math.isclose(a.fcst_pairwise_mad_mm or -1.0, 4.0, abs_tol=1e-9)
    assert math.isclose(a.fcst_cv_dimensionless or -1.0, math.sqrt(10.0) / 6.0, abs_tol=1e-9)
    assert a.fcst_dry_zero_agreement_frac == 0.0
    assert a.fcst_ref_exceedance_frac is None


def test_missing_constant_invalid_and_empty_member_cases() -> None:
    # 1. Constant 5 members (full agreement)
    const_m = {m: 5.0 for m in ("c00", "p01", "p02", "p03", "p04")}
    assert compute_ensemble_spread(const_m).fcst_ens_std_mm == 0.0
    assert compute_ensemble_agreement(const_m).fcst_pairwise_mad_mm == 0.0

    # 2. All zero dry agreement
    zero_m = {m: 0.0 for m in ("c00", "p01", "p02", "p03", "p04")}
    ag_zero = compute_ensemble_agreement(zero_m)
    assert ag_zero.fcst_dry_zero_agreement_frac == 1.0
    assert ag_zero.fcst_cv_dimensionless is None  # mean == 0 does not divide by zero

    # 3. Partial missing (3 members valid, c00 missing -> NOT substituted with zero!)
    partial = {"p01": 10.0, "p02": 20.0, "p03": 30.0}
    c_p = compute_ensemble_centre(partial)
    assert c_p.fcst_c00_mm is None
    assert math.isclose(c_p.fcst_ens_mean_mm or -1.0, 20.0, abs_tol=1e-9)
    assert c_p.valid_member_count == 3 and c_p.valid_member_fraction == 0.6

    # 4. Multiple missing leaving 1 valid member -> dispersion undefined (None), min/max valid
    one_m = {"p04": 12.5}
    s_1 = compute_ensemble_spread(one_m)
    assert s_1.fcst_ens_min_mm == 12.5 and s_1.fcst_ens_max_mm == 12.5
    assert s_1.fcst_ens_std_mm is None and s_1.fcst_ens_iqr_mm is None and s_1.fcst_ens_range_mm is None

    # 5. All missing -> zero valid members, all stats None (never zero!)
    c_0 = compute_ensemble_centre({})
    s_0 = compute_ensemble_spread({})
    assert c_0.valid_member_count == 0 and c_0.fcst_ens_mean_mm is None
    assert s_0.valid_member_count == 0 and s_0.fcst_ens_min_mm is None

    # 6. Partial vs full disagreement with explicit reference threshold vs undefined threshold error
    partial_ref = compute_ensemble_agreement({"c00": 0.0, "p01": 0.0, "p02": 30.0, "p03": 40.0, "p04": 50.0}, reference_threshold_mm=20.0)
    assert math.isclose(partial_ref.fcst_dry_zero_agreement_frac or -1.0, 0.4, abs_tol=1e-9)
    assert math.isclose(partial_ref.fcst_ref_exceedance_frac or -1.0, 0.6, abs_tol=1e-9)

    with pytest.raises(ContractValidationError, match="UNDEFINED_REFERENCE_LEVEL"):
        compute_ensemble_agreement(const_m, reference_threshold_mm=None, require_reference_threshold=True)

    with pytest.raises(ContractValidationError, match="INVALID_REFERENCE_LEVEL"):
        compute_ensemble_agreement(const_m, reference_threshold_mm=-5.0)

    # 7. Invalid NaN/negative rejected
    with pytest.raises(ContractValidationError):
        compute_ensemble_centre({"c00": -1.0})
    with pytest.raises(ContractValidationError):
        compute_ensemble_spread({"c00": math.nan})
