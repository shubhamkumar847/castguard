"""End-to-end integration tests for CASTGUARD Phase 3 connected pipeline (Stages 3.4 -> 3.11)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np

from backend.pipelines.adapters import compute_file_sha256
from backend.pipelines.contracts import DatasetManifest, ManifestEntry
from backend.pipelines.orchestrator import (
    Phase3PipelineOrchestrator,
    build_synthetic_replay_inputs,
    main as orchestrator_cli_main,
)
from backend.pipelines.stage_contracts import PipelineExecutionAudit, PipelineRunConfig


def _write_dummy_manifest(tmp_path: Path, *, corrupt_hash: bool = False) -> tuple[DatasetManifest, Path]:
    base_dir = tmp_path / "data" / "raw"
    rel_path = "gefsv12_reforecast/2019/2019070800/Days_1-10__apcp_sfc_2019070800_c00.grib2.idx"
    file_path = base_dir / rel_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(b"synthetic-gefs-idx-content")
    sha = "0" * 64 if corrupt_hash else compute_file_sha256(file_path)
    manifest = DatasetManifest(
        entries=[
            ManifestEntry(
                dataset="GEFSv12_reforecast_idx",
                source_url="https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/2019/2019070800/c00/Days%3A1-10/apcp_sfc_2019070800_c00.grib2.idx",
                local_rel_path=rel_path,
                bytes=file_path.stat().st_size,
                sha256=sha,
                init_utc="2019070800",
                member="c00",
                restricted_data=False,
            )
        ]
    )
    return manifest, base_dir


def test_end_to_end_pipeline_happy_path_with_gated_halts(tmp_path: Path) -> None:
    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    manifest, base_dir = _write_dummy_manifest(tmp_path)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=3, constant_precip_per_step_mm=1.0)
    inputs.manifest = manifest
    inputs.manifest_base_dir = base_dir

    # Inject a small quantization artifact (-0.05 mm inside [-0.15, 0)) on c00's 6h segment
    s0 = 24 * (3 - 1)
    inputs.member_step_fields["c00"][(s0, s0 + 6)][:] = (
        inputs.member_step_fields["c00"][(s0, s0 + 3)] - 0.05
    )

    config = PipelineRunConfig(
        run_id="e2e_happy_01",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=3,
        allow_synthetic_fixture=True,
        emit_audit_json=True,
    )
    audit = Phase3PipelineOrchestrator().run(config, inputs)

    assert audit.overall_status == "COMPLETED_WITH_GATED_HALTS"
    by_stage = {s.stage_id: s for s in audit.stages}
    assert by_stage["3.4"].status == "PASSED"
    assert by_stage["3.5"].status == "PASSED"
    assert by_stage["3.6"].status == "PASSED"
    assert by_stage["3.7"].status == "BLOCKED"
    assert by_stage["3.8"].status == "BLOCKED"
    assert by_stage["3.9"].status == "BLOCKED"
    assert by_stage["3.10"].status == "BLOCKED"
    assert by_stage["3.11"].status == "PASSED"

    # Cross-stage handoff integrity checks
    assert audit.stage_34 is not None and audit.stage_34.verified_file_count == 1
    assert audit.stage_35 is not None
    assert audit.stage_35.event_header is not None
    assert audit.stage_35.event_header.source_manifest_sha256 == audit.stage_34.source_manifest_sha256
    assert audit.stage_35.valid_cell_records_count == 4964
    assert audit.stage_35.data_quality is not None
    assert audit.stage_35.data_quality.quantization_clamp_count > 0
    assert audit.stage_35.mask_drift_report is not None
    assert audit.stage_35.mask_drift_report["identical"] is True

    # Causal Stage 3.6 vector math check (c00 had 6h clamped to 0.0 + four 1.0 segments = 4.0 mm)
    assert audit.stage_36 is not None and audit.stage_36.evaluated_cells == 5
    first_vec = audit.stage_36.sample_feature_vectors[0]
    assert first_vec["fcst_c00_mm"] == 4.0
    assert "y_bust" in audit.stage_36.leakage_fields_checked

    # Persisted JSON audit round-trip & safety invariants
    assert len(audit.artifacts_written) == 1
    audit_path = Path(audit.artifacts_written[0])
    assert audit_path.is_file()
    loaded = PipelineExecutionAudit.model_validate_json(audit_path.read_text(encoding="utf-8"))
    assert loaded.run_id == "e2e_happy_01"
    assert "NOT a flood warning" in loaded.safety_notice


def test_end_to_end_corrupt_manifest_halts_downstream_stages(tmp_path: Path) -> None:
    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    manifest, base_dir = _write_dummy_manifest(tmp_path, corrupt_hash=True)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=2)
    inputs.manifest = manifest
    inputs.manifest_base_dir = base_dir

    config = PipelineRunConfig(
        run_id="e2e_bad_hash",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=2,
        allow_synthetic_fixture=True,
        emit_audit_json=False,
    )
    audit = Phase3PipelineOrchestrator().run(config, inputs)
    by_stage = {s.stage_id: s for s in audit.stages}

    assert audit.overall_status == "FAILED"
    assert by_stage["3.4"].status == "FAILED"
    assert by_stage["3.5"].status == "FAILED"
    assert by_stage["3.5"].error_code == "UPSTREAM_STAGE_34_FAILED"
    assert by_stage["3.6"].status == "FAILED"
    assert by_stage["3.6"].error_code == "UPSTREAM_STAGE_35_FAILED"
    assert by_stage["3.11"].status == "FAILED"


def test_end_to_end_live_imd_and_c4_bust_labeling_fail_closed(tmp_path: Path) -> None:
    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=2)

    # Attempt unapproved live IMD ingestion -> C5_OPEN halt at Stage 3.4
    cfg_imd = PipelineRunConfig(
        run_id="e2e_c5_block",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=2,
        attempt_live_imd_ingestion=True,
        emit_audit_json=False,
    )
    audit_imd = Phase3PipelineOrchestrator().run(cfg_imd, inputs)
    by_stage_imd = {s.stage_id: s for s in audit_imd.stages}
    assert audit_imd.overall_status == "FAILED"
    assert by_stage_imd["3.4"].status == "FAILED"
    assert by_stage_imd["3.4"].error_code == "C5_OPEN_BLOCKED"

    # Attempt unapproved BUST labeling -> C4_OPEN halt at Stage 3.7
    cfg_bust = PipelineRunConfig(
        run_id="e2e_c4_block",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=2,
        allow_synthetic_fixture=True,
        attempt_bust_labeling=True,
        emit_audit_json=False,
    )
    audit_bust = Phase3PipelineOrchestrator().run(cfg_bust, inputs)
    by_stage_bust = {s.stage_id: s for s in audit_bust.stages}
    assert audit_bust.overall_status == "FAILED"
    assert by_stage_bust["3.4"].status == "PASSED"
    assert by_stage_bust["3.5"].status == "PASSED"
    assert by_stage_bust["3.6"].status == "PASSED"
    assert by_stage_bust["3.7"].status == "FAILED"
    assert by_stage_bust["3.7"].error_code == "C4_OPEN_BLOCKED"


def test_end_to_end_causality_and_horizon_violations_fail_closed(tmp_path: Path) -> None:
    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=2)
    inputs.feature_available_utc = issue_ts + dt.timedelta(hours=1)
    inputs.extra_metadata_keys = ["obs_imd_mm"]

    cfg_causal = PipelineRunConfig(
        run_id="e2e_causal_leak",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=2,
        allow_synthetic_fixture=True,
        emit_audit_json=False,
    )
    audit_causal = Phase3PipelineOrchestrator().run(cfg_causal, inputs)
    by_stage = {s.stage_id: s for s in audit_causal.stages}
    assert audit_causal.overall_status == "FAILED"
    assert by_stage["3.5"].status == "PASSED"
    assert by_stage["3.6"].status == "FAILED"
    assert by_stage["3.11"].status == "FAILED"

    # Out-of-scope C2 lead day 10 fails immediately at Stage 3.4
    cfg_lead10 = PipelineRunConfig(
        run_id="e2e_lead10_block",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=10,
        allow_synthetic_fixture=True,
        emit_audit_json=False,
    )
    audit_lead10 = Phase3PipelineOrchestrator().run(cfg_lead10, build_synthetic_replay_inputs(issue_ts, lead_day=9))
    assert audit_lead10.overall_status == "FAILED"
    assert {s.stage_id: s for s in audit_lead10.stages}["3.4"].status == "FAILED"


def test_orchestrator_cli_fixture_replay_smoke(tmp_path: Path, capsys) -> None:
    rc = orchestrator_cli_main(
        [
            "--workspace-root",
            str(tmp_path),
            "--run-id",
            "cli_smoke_01",
            "--lead-day",
            "4",
            "--fixture-replay",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    payload = json.loads(captured.out)
    assert payload["overall_status"] == "COMPLETED_WITH_GATED_HALTS"
    assert (tmp_path / "data" / "reports" / "phase3_audit_cli_smoke_01.json").is_file()


def test_readonly_phase0_idx_manifest_verification_if_present(tmp_path: Path) -> None:
    repo_root = Path("D:/Jalpaiguri Hackathon")
    manifest_file = repo_root / "data" / "reports" / "phase0" / "access_manifest.json"
    if not manifest_file.is_file():
        return
    raw_meta = json.loads(manifest_file.read_text(encoding="utf-8"))
    idx_entries = [
        item for item in raw_meta.get("files", [])
        if item.get("dataset") == "GEFSv12_reforecast_idx" and (repo_root / item["local_rel_path" if "local_rel_path" in item else "local_path"]).is_file()
    ][:5]
    if not idx_entries:
        return

    manifest = DatasetManifest(
        entries=[
            ManifestEntry(
                dataset="GEFSv12_reforecast_idx",
                source_url=item["url"],
                local_rel_path=item["local_path"],
                bytes=item["bytes"],
                sha256=item["sha256"],
                init_utc=item["init_utc"],
                member=item["member"],
                restricted_data=False,
            )
            for item in idx_entries
        ]
    )
    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=1)
    inputs.manifest = manifest
    inputs.manifest_base_dir = repo_root

    cfg = PipelineRunConfig(
        run_id="e2e_phase0_idx_verify",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=1,
        allow_synthetic_fixture=True,
        emit_audit_json=False,
    )
    audit = Phase3PipelineOrchestrator().run(cfg, inputs)
    assert audit.overall_status == "COMPLETED_WITH_GATED_HALTS"
    assert audit.stage_34 is not None
    assert audit.stage_34.verified_file_count == len(idx_entries)


def test_full_chain_34_to_311_synthetic_non_production_execution(tmp_path: Path) -> None:
    from backend.pipelines.labeling import LabelingApprovalContract, LabelPairInput
    from backend.pipelines.validators import expected_03utc_window

    issue_ts = dt.datetime(2019, 7, 8, 0, 0, tzinfo=dt.timezone.utc)
    inputs = build_synthetic_replay_inputs(issue_ts, lead_day=3, constant_precip_per_step_mm=2.0)

    # Build deterministic 28-date synthetic verification stream (separate from Phase 0 real data)
    rng = np.random.default_rng(77)
    pairs: list[LabelPairInput] = []
    start = dt.datetime(2014, 6, 1, 0, 0, tzinfo=dt.timezone.utc)
    for d in range(28):
        t0 = start + dt.timedelta(days=d * 3)
        lead = (d % 4) + 1
        ws, we = expected_03utc_window(t0, lead)
        ev_id = f"fullchain_ev_{d:03d}"
        for c in range(4):
            spread = 0.4 if c % 2 == 0 else 9.0
            base = 8.0 + float(rng.uniform(0.0, 12.0))
            m_map = {
                "c00": base,
                "p01": max(0.0, base - spread * 0.4),
                "p02": base + spread * 0.7,
                "p03": base + spread * 0.1,
                "p04": max(0.0, base - spread * 0.2),
            }
            obs = base + (32.0 if c % 2 == 1 else float(rng.uniform(-2.0, 2.0)))
            pairs.append(
                LabelPairInput(
                    event_id=ev_id,
                    cell_index=c,
                    issue_time_utc=t0,
                    lead_day=lead,
                    valid_window_start_utc=ws,
                    valid_window_end_utc=we,
                    member_precip_mm=m_map,
                    obs_imd_mm=max(0.0, obs),
                )
            )

    inputs.synthetic_ml_pairs = pairs
    inputs.synthetic_label_contract = LabelingApprovalContract(
        is_synthetic_non_production=True,
        formula_id="T1",
        tau_mm=20.0,
    )

    cfg = PipelineRunConfig(
        run_id="e2e_full_34_311_synth",
        workspace_root=tmp_path,
        issue_time_utc=issue_ts,
        lead_day=3,
        allow_synthetic_fixture=True,
        emit_audit_json=True,
    )
    audit = Phase3PipelineOrchestrator().run(cfg, inputs)

    assert audit.overall_status == "COMPLETED_WITH_GATED_HALTS"
    by_stage = {s.stage_id: s for s in audit.stages}
    for sid in ("3.4", "3.5", "3.6", "3.7", "3.8", "3.9", "3.10", "3.11"):
        assert by_stage[sid].status == "PASSED"

    # Honest non-production / C4-C5 disclosure flags preserved everywhere
    assert audit.stage_37_quality is not None and audit.stage_37_quality["is_synthetic_non_production"] is True
    assert audit.stage_38_report is not None and audit.stage_38_report["scientific_skill_claimed"] is False
    assert audit.stage_39_report is not None and audit.stage_39_report["calibrated_for_production"] is False
    assert audit.qa_report is not None
    assert audit.qa_report["overall_qa_passed"] is True
    assert audit.qa_report["checks_passed"] == 12
    assert audit.qa_report["checks_failed"] == 0
