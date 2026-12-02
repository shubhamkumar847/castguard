"""Unit & integration tests for CASTGUARD Stage 3.8 (LightGBM) and Stage 3.9 (Calibration/OOD/Abstain)."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pytest

from backend.pipelines.calibration import (
    APPROVED_TRUST_WORDING,
    CalibrationAndOodEngine,
    CalibrationConfig,
    detect_ood,
    evaluate_decision_policy,
    load_and_verify_calibration_artifact,
    save_calibration_artifact,
)
from backend.pipelines.causality import CausalFeatureRequest
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError
from backend.pipelines.labeling import BustLabelEngine, LabelingApprovalContract, LabelPairInput
from backend.pipelines.training import (
    FEATURE_COLUMNS,
    LabeledTrainingSample,
    ModelTrainingConfig,
    ModelTrainingPipeline,
    load_and_verify_model_artifact,
    predict_from_booster_str,
    save_model_artifact,
    split_chronological_by_event,
)
from backend.pipelines.validators import expected_03utc_window


def _build_synthetic_samples(n_init_dates: int = 24, day_step: int = 3) -> list[LabeledTrainingSample]:
    """Build deterministic multi-date synthetic rainfall pairs over spanning chronological dates."""
    rng = np.random.default_rng(1234)
    start_date = dt.datetime(2015, 6, 1, 0, 0, tzinfo=dt.timezone.utc)
    pairs: list[LabelPairInput] = []
    reqs: dict[tuple[str, int], CausalFeatureRequest] = {}

    for d_idx in range(n_init_dates):
        t0 = start_date + dt.timedelta(days=d_idx * day_step)
        lead_day = (d_idx % 5) + 1
        w_start, w_end = expected_03utc_window(t0, lead_day)
        ev_id = f"synth_ev_{t0.strftime('%Y%m%d')}_d{lead_day}"
        for cell_idx in range(6):
            spread = 0.5 + 8.0 * float((cell_idx + d_idx) % 2) + float(rng.uniform(0.0, 3.0))
            base = 10.0 + float(rng.uniform(0.0, 20.0))
            members = {
                "c00": base,
                "p01": max(0.0, base - spread * 0.5),
                "p02": base + spread * 0.6,
                "p03": base + spread * 0.2,
                "p04": max(0.0, base - spread * 0.3),
            }
            # Higher spread creates larger forecast-observation difference cleanly on synthetic data
            obs = base + (38.0 if (spread > 5.0 and rng.random() > 0.2) else float(rng.uniform(-4.0, 4.0)))
            pairs.append(
                LabelPairInput(
                    event_id=ev_id,
                    cell_index=cell_idx,
                    issue_time_utc=t0,
                    lead_day=lead_day,
                    valid_window_start_utc=w_start,
                    valid_window_end_utc=w_end,
                    member_precip_mm=members,
                    obs_imd_mm=max(0.0, obs),
                )
            )
            reqs[(ev_id, cell_idx)] = CausalFeatureRequest(
                issue_time_utc=t0,
                lead_day=lead_day,
                feature_available_utc=t0,
                member_precip_mm=members,
            )

    contract = LabelingApprovalContract(is_synthetic_non_production=True, formula_id="T1", tau_mm=20.0)
    lbl_res = BustLabelEngine().generate_labels(pairs, contract)
    return [
        LabeledTrainingSample(
            event_id=r.event_id,
            cell_index=r.cell_index,
            lat=18.0 + 0.25 * r.cell_index,
            lon=74.0 + 0.25 * r.cell_index,
            feature_request=reqs[(r.event_id, r.cell_index)],
            label=r,
        )
        for r in lbl_res.labels
    ]


def test_real_training_blocked_when_c4_c5_open_or_insufficient_events() -> None:
    samples = _build_synthetic_samples(n_init_dates=12, day_step=5)
    # Blocked by C4/C5 open
    cfg_open = ModelTrainingConfig(c4_approved_by_owner=False, c5_approved_by_owner=False, is_synthetic_non_production=False)
    with pytest.raises(BlockedDecisionError, match="C4_C5_OPEN"):
        ModelTrainingPipeline().train_and_evaluate(samples, cfg_open)

    # Even if owner flags set True, Phase-0-scale 12 events fails INSUFFICIENT_INDEPENDENT_EVENTS
    cfg_small = ModelTrainingConfig(
        c4_approved_by_owner=True,
        c5_approved_by_owner=True,
        is_synthetic_non_production=False,
        min_independent_events=60,
    )
    with pytest.raises(BlockedDecisionError, match="INSUFFICIENT_INDEPENDENT_EVENTS"):
        ModelTrainingPipeline().train_and_evaluate(samples, cfg_small)


def test_purged_chronological_split_lightgbm_training_baselines_and_persistence(tmp_path: Path) -> None:
    samples = _build_synthetic_samples(n_init_dates=28, day_step=3)
    train_s, cal_s, val_s, test_s = split_chronological_by_event(samples, purge_gap_days=9)

    def _dates(xs: list[LabeledTrainingSample]) -> list[dt.date]:
        return sorted({x.feature_request.issue_time_utc.date() for x in xs})

    assert (min(_dates(cal_s)) - max(_dates(train_s))).days >= 9
    assert (min(_dates(val_s)) - max(_dates(cal_s))).days >= 9
    assert (min(_dates(test_s)) - max(_dates(val_s))).days >= 9

    cfg = ModelTrainingConfig(
        model_version="lgbm_test_v1",
        is_synthetic_non_production=True,
        n_estimators=25,
    )
    artifact, report, returned_cal = ModelTrainingPipeline().train_and_evaluate(samples, cfg)

    assert artifact.is_synthetic_non_production is True
    assert artifact.scientific_skill_claimed is False
    assert "No real-world scientific skill" in report.limitation_notice
    assert report.test_metrics_lgbm.n_events == len(artifact.test_event_ids)
    assert report.test_metrics_prior_baseline.model_name == "climatology_prior"
    assert report.test_metrics_spread_baseline.model_name == "ensemble_spread_logistic"
    assert len(returned_cal) == len(cal_s)

    # Save & load checksum verification + tamper rejection
    art_path = tmp_path / "lgbm_test.json"
    save_model_artifact(artifact, art_path)
    loaded = load_and_verify_model_artifact(art_path)
    assert loaded.artifact_sha256 == artifact.artifact_sha256

    tampered = artifact.model_copy(update={"booster_model_str": artifact.booster_model_str + "\n# tampered"})
    tampered_path = tmp_path / "tampered_model.json"
    save_model_artifact(tampered, tampered_path)
    with pytest.raises(ContractValidationError, match="MODEL_ARTIFACT_CORRUPT"):
        load_and_verify_model_artifact(tampered_path)


def test_calibration_ood_abstention_trust_wording_and_leakage_rejection(tmp_path: Path) -> None:
    samples = _build_synthetic_samples(n_init_dates=28, day_step=3)
    train_s, _, _, _ = split_chronological_by_event(samples, purge_gap_days=9)

    model_art, _, cal_s = ModelTrainingPipeline().train_and_evaluate(
        samples,
        ModelTrainingConfig(is_synthetic_non_production=True, n_estimators=25),
    )

    # Guard: calibration on training data must fail immediately
    cal_cfg = CalibrationConfig(method="platt", is_synthetic_non_production=True, theta_caution=0.45)
    with pytest.raises(ContractValidationError, match="CAL_DATA_LEAKAGE_DETECTED"):
        CalibrationAndOodEngine().fit_and_evaluate(model_art, train_s, cal_cfg)

    # Disjoint Platt + Isotonic calibration both succeed cleanly
    bundle_platt = CalibrationAndOodEngine().fit_and_evaluate(model_art, cal_s, cal_cfg)
    assert bundle_platt.calibrated_for_production is False
    assert len(bundle_platt.metrics_report.reliability_bins) == 10

    cal_iso_cfg = CalibrationConfig(method="isotonic", is_synthetic_non_production=True, calibration_version="cal_iso_v1")
    bundle_iso = CalibrationAndOodEngine().fit_and_evaluate(model_art, cal_s, cal_iso_cfg)
    assert bundle_iso.isotonic_x_thresholds is not None

    # Save + verify linkage
    cal_path = tmp_path / "cal_bundle.json"
    save_calibration_artifact(bundle_platt, cal_path)
    reloaded = load_and_verify_calibration_artifact(cal_path, model_art)
    assert reloaded.bundle_sha256 == bundle_platt.bundle_sha256

    # Decision policy tests
    in_dist_row = {col: model_art.feature_stats[col].mean for col in FEATURE_COLUMNS}
    in_dist_row["lead_day"] = 2.0

    # 1. Production mode rejects uncalibrated/synthetic artifact fail-closed to ABSTAIN
    out_prod = evaluate_decision_policy(0.10, in_dist_row, bundle_platt, require_production_calibration=True)
    assert out_prod.decision == "ABSTAIN" and out_prod.p_bust is None and out_prod.calibrated is False

    # 2. Missing bundle returns ABSTAIN
    assert evaluate_decision_policy(0.10, in_dist_row, None).decision == "ABSTAIN"

    # 3. With test mode active, low prob returns TRUST with exact APPROVED_TRUST_WORDING, high prob CAUTION
    low_dec = evaluate_decision_policy(0.01, in_dist_row, bundle_platt, require_production_calibration=False)
    if low_dec.p_bust is not None and low_dec.p_bust < bundle_platt.theta_caution:
        assert low_dec.decision == "TRUST"
        assert low_dec.decision_label == APPROVED_TRUST_WORDING

    # Force a synthetic artifact with low theta_caution=0.10 to test CAUTION deterministically
    low_thresh_bundle = bundle_platt.model_copy(update={"theta_caution": 0.10})
    X_sample = np.array([[in_dist_row[c] for c in FEATURE_COLUMNS]], dtype=np.float64)
    p_sample = float(predict_from_booster_str(model_art.booster_model_str, X_sample)[0])
    dec_high = evaluate_decision_policy(max(p_sample, 0.99), in_dist_row, low_thresh_bundle, require_production_calibration=False)
    assert dec_high.decision == "CAUTION"
    assert "NOT" in dec_high.safety_notice and "flood" in dec_high.safety_notice.lower()

    # 4. Extreme OOD rainfall value triggers ABSTAIN
    ood_row = dict(in_dist_row)
    ood_row["fcst_ens_max_mm"] = 9999.0
    ood_res = detect_ood(ood_row, bundle_platt.feature_stats)
    assert ood_res.is_ood is True
    ood_dec = evaluate_decision_policy(0.20, ood_row, bundle_platt, require_production_calibration=False)
    assert ood_dec.decision == "ABSTAIN" and ood_dec.ood_detected is True
