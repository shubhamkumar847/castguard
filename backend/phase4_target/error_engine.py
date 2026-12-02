"""CASTGUARD Phase 4.2 — Verified Forecast Error Calculation Engine."""

from __future__ import annotations

import datetime as dt
import math
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from backend.phase4_target.target_spec import (
    TargetDefinitionSpec,
    select_target_metric_mm,
    validate_target_inputs,
)
from backend.pipelines.contracts import APPROVED_C1_MEMBERS, APPROVED_C1_PRODUCT, ContractValidationError

ERROR_ENGINE_VERSION = "4.2_error_engine_v1"
SIGN_CONVENTION = "signed_error_mm = F_ens_mean - O_imd; positive=overprediction, negative=underprediction"


class ErrorInputRecord(BaseModel):
    """Single temporally & spatially matched forecast/observation record for Stage 4.2."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    lat: float
    lon: float
    product: str = APPROVED_C1_PRODUCT
    issue_time_utc: dt.datetime
    lead_day: int
    valid_window_start_utc: dt.datetime
    valid_window_end_utc: dt.datetime
    member_precip_mm: dict[str, float]
    obs_imd_mm: float | None
    event_complete: bool = True


class ErrorCalculationRecord(BaseModel):
    """Validated continuous forecast error calculation result in mm/day."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    cell_index: int
    lat: float
    lon: float
    issue_time_utc: dt.datetime
    lead_day: int
    units: Literal["mm/day"] = "mm/day"
    sign_convention: str = SIGN_CONVENTION
    error_engine_version: str = ERROR_ENGINE_VERSION
    target_version: str
    fcst_ens_mean_mm: float
    obs_imd_mm: float
    signed_error_mm: float
    abs_error_mm: float
    underprediction_excess_mm: float
    target_metric_primary_mm: float
    target_metric_secondary_mm: float | None = None


class HandCalculatedCase(BaseModel):
    """Independent reference case for Stage 4.2 numerical tolerance checks."""

    model_config = ConfigDict(extra="forbid")

    case_name: str
    members_mm: dict[str, float]
    obs_mm: float
    expected_fcst_mean_mm: float
    expected_signed_error_mm: float
    expected_abs_error_mm: float
    expected_under_excess_mm: float


HAND_CALCULATED_ERROR_EXAMPLES: tuple[HandCalculatedCase, ...] = (
    HandCalculatedCase(
        case_name="exact_zero_dry",
        members_mm={"c00": 0.0, "p01": 0.0, "p02": 0.0, "p03": 0.0, "p04": 0.0},
        obs_mm=0.0,
        expected_fcst_mean_mm=0.0,
        expected_signed_error_mm=0.0,
        expected_abs_error_mm=0.0,
        expected_under_excess_mm=0.0,
    ),
    HandCalculatedCase(
        case_name="exact_agreement_wet",
        members_mm={"c00": 10.0, "p01": 12.0, "p02": 14.0, "p03": 8.0, "p04": 16.0},
        obs_mm=12.0,
        expected_fcst_mean_mm=12.0,
        expected_signed_error_mm=0.0,
        expected_abs_error_mm=0.0,
        expected_under_excess_mm=0.0,
    ),
    HandCalculatedCase(
        case_name="phase0_inspired_overprediction",
        members_mm={"c00": 200.0, "p01": 220.0, "p02": 240.0, "p03": 260.0, "p04": 280.0},
        obs_mm=90.0,
        expected_fcst_mean_mm=240.0,
        expected_signed_error_mm=150.0,
        expected_abs_error_mm=150.0,
        expected_under_excess_mm=-150.0,
    ),
    HandCalculatedCase(
        case_name="extreme_underprediction",
        members_mm={"c00": 50.0, "p01": 60.0, "p02": 70.0, "p03": 80.0, "p04": 90.0},
        obs_mm=370.0,
        expected_fcst_mean_mm=70.0,
        expected_signed_error_mm=-300.0,
        expected_abs_error_mm=300.0,
        expected_under_excess_mm=300.0,
    ),
)


class ForecastErrorEngine:
    """Stateless, unit-preserving Stage 4.2 error calculator."""

    def compute_single_error(
        self,
        record: ErrorInputRecord,
        spec: TargetDefinitionSpec,
    ) -> ErrorCalculationRecord:
        """Compute signed, absolute & underprediction error after strict C1–C3 validation."""
        validate_target_inputs(
            event_id=record.event_id,
            cell_index=record.cell_index,
            lat=record.lat,
            lon=record.lon,
            product=record.product,
            members=tuple(record.member_precip_mm.keys()),
            issue_time_utc=record.issue_time_utc,
            lead_day=record.lead_day,
            window_start_utc=record.valid_window_start_utc,
            window_end_utc=record.valid_window_end_utc,
            spec=spec,
        )

        if not record.event_complete:
            raise ContractValidationError(f"INCOMPLETE_EVENT: event '{record.event_id}' marked incomplete.")
        if record.obs_imd_mm is None:
            raise ContractValidationError(f"MISSING_OBSERVATION: obs_imd_mm missing for {record.event_id}.")

        obs = float(record.obs_imd_mm)
        if not math.isfinite(obs) or obs < 0.0:
            raise ContractValidationError(f"INVALID_OBSERVATION_VALUE: obs_imd_mm={obs!r}")

        fcst_vals = [float(record.member_precip_mm[m]) for m in APPROVED_C1_MEMBERS]
        if any((not math.isfinite(v) or v < 0.0) for v in fcst_vals):
            raise ContractValidationError("INVALID_FORECAST_VALUE: non-finite or negative ensemble member value.")

        f_mean = float(np.mean(fcst_vals))
        signed_err = f_mean - obs
        abs_err = abs(signed_err)
        under_excess = obs - f_mean

        primary_m, secondary_m = select_target_metric_mm(
            spec=spec,
            abs_error_mm=abs_err,
            underprediction_excess_mm=under_excess,
        )

        return ErrorCalculationRecord(
            event_id=record.event_id,
            cell_index=record.cell_index,
            lat=record.lat,
            lon=record.lon,
            issue_time_utc=record.issue_time_utc,
            lead_day=record.lead_day,
            target_version=spec.target_version,
            fcst_ens_mean_mm=f_mean,
            obs_imd_mm=obs,
            signed_error_mm=signed_err,
            abs_error_mm=abs_err,
            underprediction_excess_mm=under_excess,
            target_metric_primary_mm=primary_m,
            target_metric_secondary_mm=secondary_m,
        )

    def verify_hand_calculated_examples(
        self,
        spec: TargetDefinitionSpec,
        *,
        tolerance_mm: float = 1e-9,
    ) -> list[dict[str, Any]]:
        """Execute all hand-calculated reference cases and verify numerical equivalence."""
        t0 = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
        w_start = t0 + dt.timedelta(hours=3)
        w_end = t0 + dt.timedelta(hours=27)
        results: list[dict[str, Any]] = []

        for idx, case in enumerate(HAND_CALCULATED_ERROR_EXAMPLES):
            rec = ErrorInputRecord(
                event_id=f"hand_{case.case_name}",
                cell_index=idx,
                lat=20.0,
                lon=78.0,
                issue_time_utc=t0,
                lead_day=1,
                valid_window_start_utc=w_start,
                valid_window_end_utc=w_end,
                member_precip_mm=case.members_mm,
                obs_imd_mm=case.obs_mm,
            )
            out = self.compute_single_error(rec, spec)
            diffs = {
                "fcst_mean": abs(out.fcst_ens_mean_mm - case.expected_fcst_mean_mm),
                "signed_error": abs(out.signed_error_mm - case.expected_signed_error_mm),
                "abs_error": abs(out.abs_error_mm - case.expected_abs_error_mm),
                "under_excess": abs(out.underprediction_excess_mm - case.expected_under_excess_mm),
            }
            if max(diffs.values()) > tolerance_mm:
                raise AssertionError(f"Hand-calculated mismatch on '{case.case_name}': {diffs}")
            results.append(
                {
                    "case_name": case.case_name,
                    "computed_signed_error_mm": out.signed_error_mm,
                    "computed_abs_error_mm": out.abs_error_mm,
                    "max_abs_diff_vs_hand": max(diffs.values()),
                }
            )
        return results
