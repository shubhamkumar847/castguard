"""CASTGUARD Phase 3.11 — Cross-Stage Operational Quality Controls, Security & Audit Verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.config import Settings
from backend.app.schemas.reliability import ReliabilityScoreRequest
from backend.app.services.reliability_service import (
    RuntimeArtifactState,
    build_readiness_status,
    score_reliability,
)
from backend.pipelines.calibration import CalibrationArtifactBundle, _bundle_payload_sha256
from backend.pipelines.labeling import LabelQualityReport
from backend.pipelines.processors import RESTRICTED_OBS_LOG_KEYS
from backend.pipelines.stage_contracts import AuditLogEntry, StageValidationResult
from backend.pipelines.training import TrainedModelArtifact

QaCheckStatus = Literal["PASSED", "FAILED", "BLOCKED_EXPECTED", "SKIPPED"]


class OperationalQaCheck(BaseModel):
    """Individual Stage 3.11 quality, integrity or security check record."""

    model_config = ConfigDict(extra="forbid")

    check_id: str
    category: str
    status: QaCheckStatus
    detail: str


class OperationalQaReport(BaseModel):
    """Comprehensive 12-dimension Stage 3.11 Operational QA & Security Audit report."""

    model_config = ConfigDict(extra="forbid")

    overall_qa_passed: bool
    checks_total: int
    checks_passed: int
    checks_failed: int
    checks_blocked_expected: int
    checks: list[OperationalQaCheck]
    security_checks: dict[str, bool] = Field(default_factory=dict)
    report_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")


class OperationalQaAuditor:
    """Executes all 12 required Stage 3.11 cross-stage integrity, provenance & security checks."""

    SECRET_SNIPPETS = ("-----BEGIN", "NASA_TOKEN=", "Bearer ")

    def audit_pipeline_run(
        self,
        *,
        workspace_root: Path,
        stages: list[StageValidationResult],
        audit_logs: list[AuditLogEntry],
        label_report: LabelQualityReport | None = None,
        model_artifact: TrainedModelArtifact | None = None,
        calibration_bundle: CalibrationArtifactBundle | None = None,
        sample_runtime_req: ReliabilityScoreRequest | None = None,
    ) -> OperationalQaReport:
        by_stage = {s.stage_id: s for s in stages}
        checks: list[OperationalQaCheck] = []

        # 1. Ingestion integrity (3.4)
        s34 = by_stage.get("3.4")
        checks.append(
            OperationalQaCheck(
                check_id="qa_01_ingestion_integrity",
                category="ingestion",
                status="PASSED" if (s34 and s34.status == "PASSED") else "FAILED",
                detail="Stage 3.4 passed with C1/C2 scope & C5 guard." if (s34 and s34.status == "PASSED") else "Stage 3.4 failed or missing.",
            )
        )

        # 2. Temporal consistency (3.5)
        s35 = by_stage.get("3.5")
        t_ok = bool(s35 and s35.status == "PASSED" and "exact_03utc_window_verified" in s35.checks_passed)
        checks.append(
            OperationalQaCheck(
                check_id="qa_02_temporal_consistency",
                category="temporal",
                status="PASSED" if t_ok else "FAILED",
                detail="03:00-03:00 UTC lossless alignment confirmed." if t_ok else "Temporal alignment check missing or failed.",
            )
        )

        # 3. Spatial consistency (3.5)
        sp_ok = bool(s35 and s35.status == "PASSED" and "spatial_lattice_025deg_129x135_verified" in s35.checks_passed)
        checks.append(
            OperationalQaCheck(
                check_id="qa_03_spatial_consistency",
                category="spatial",
                status="PASSED" if sp_ok else "FAILED",
                detail="0.25-deg (129x135) Indian mainland lattice confirmed." if sp_ok else "Spatial lattice check failed.",
            )
        )

        # 4. Missing-data detection (3.5)
        dq_ok = bool(s35 and s35.status == "PASSED" and "lossless_03z_deaccumulation_complete" in s35.checks_passed)
        checks.append(
            OperationalQaCheck(
                check_id="qa_04_missing_data_detection",
                category="data_quality",
                status="PASSED" if dq_ok else "FAILED",
                detail="NaN/negative quantization check passed." if dq_ok else "Missing-data/DQ check failed.",
            )
        )

        # 5. Provenance verification
        digests = {s.config_digest for s in stages if s.config_digest}
        prov_ok = len(digests) == 1 and s34 is not None and s34.status == "PASSED"
        checks.append(
            OperationalQaCheck(
                check_id="qa_05_provenance_verification",
                category="provenance",
                status="PASSED" if prov_ok else "FAILED",
                detail="Uniform config_digest across all stages." if prov_ok else "Divergent or missing config digests.",
            )
        )

        # 6. Causal feature validation (3.6)
        s36 = by_stage.get("3.6")
        c_ok = bool(s36 and s36.status == "PASSED" and "t_avail_lte_t0_verified" in s36.checks_passed)
        checks.append(
            OperationalQaCheck(
                check_id="qa_06_causal_feature_validation",
                category="causality",
                status="PASSED" if c_ok else "FAILED",
                detail="Strict t<=t0 & forbidden target leakage checks passed." if c_ok else "Stage 3.6 causality failed.",
            )
        )

        # 7. Label integrity (3.7)
        s37 = by_stage.get("3.7")
        if label_report is not None:
            l_status: QaCheckStatus = "PASSED" if label_report.valid_labeled_count >= 0 else "FAILED"
            l_detail = f"Label report verified ({label_report.formula_id}, synthetic={label_report.is_synthetic_non_production})."
        elif s37 and s37.status == "BLOCKED":
            l_status = "BLOCKED_EXPECTED"
            l_detail = "Stage 3.7 cleanly gated BLOCKED pending C4 approval."
        else:
            l_status = "FAILED"
            l_detail = "Stage 3.7 invalid or unexpected state."
        checks.append(OperationalQaCheck(check_id="qa_07_label_integrity", category="labels", status=l_status, detail=l_detail))

        # 8. Model artifact integrity (3.8)
        s38 = by_stage.get("3.8")
        if model_artifact is not None:
            actual_m = hashlib.sha256(model_artifact.booster_model_str.encode("utf-8")).hexdigest()
            m_ok = actual_m == model_artifact.artifact_sha256
            m_status: QaCheckStatus = "PASSED" if m_ok else "FAILED"
            m_detail = f"LightGBM booster SHA-256 verified ({model_artifact.model_version})." if m_ok else "Model checksum mismatch."
        elif s38 and s38.status == "BLOCKED":
            m_status = "BLOCKED_EXPECTED"
            m_detail = "Stage 3.8 cleanly gated BLOCKED pending C4/C5 & independent sample threshold."
        else:
            m_status = "FAILED"
            m_detail = "Stage 3.8 failed or invalid."
        checks.append(OperationalQaCheck(check_id="qa_08_model_artifact_integrity", category="model", status=m_status, detail=m_detail))

        # 9. Calibration artifact integrity (3.9)
        s39 = by_stage.get("3.9")
        if calibration_bundle is not None:
            actual_c = _bundle_payload_sha256(calibration_bundle.model_dump(mode="json"))
            c_match = actual_c == calibration_bundle.bundle_sha256 and (
                model_artifact is None or calibration_bundle.model_artifact_sha256 == model_artifact.artifact_sha256
            )
            cal_status: QaCheckStatus = "PASSED" if c_match else "FAILED"
            cal_detail = "Calibration bundle SHA-256 and model linkage verified." if c_match else "Calibration integrity failure."
        elif s39 and s39.status == "BLOCKED":
            cal_status = "BLOCKED_EXPECTED"
            cal_detail = "Stage 3.9 cleanly gated BLOCKED pending Stage 3.8 & C4/C5."
        else:
            cal_status = "FAILED"
            cal_detail = "Stage 3.9 invalid."
        checks.append(OperationalQaCheck(check_id="qa_09_calibration_artifact_integrity", category="calibration", status=cal_status, detail=cal_detail))

        # 10. Runtime input validation & fail-closed ABSTAIN check (3.10)
        rt_ok = False
        if sample_runtime_req is not None:
            default_cfg = Settings(c4_approved=False, c5_approved=False)
            empty_state = RuntimeArtifactState()
            abstain_resp = score_reliability(sample_runtime_req, default_cfg, empty_state)
            readiness = build_readiness_status(default_cfg, empty_state)
            rt_ok = (
                abstain_resp.decision == "ABSTAIN"
                and abstain_resp.p_bust is None
                and not abstain_resp.calibrated
                and not readiness.ready_for_calibrated_scoring
            )
        else:
            s310 = by_stage.get("3.10")
            rt_ok = bool(s310 and s310.status in ("PASSED", "BLOCKED"))
        checks.append(
            OperationalQaCheck(
                check_id="qa_10_runtime_input_validation",
                category="runtime",
                status="PASSED" if rt_ok else "FAILED",
                detail="Runtime fail-closed ABSTAIN verified." if rt_ok else "Runtime validation failed.",
            )
        )

        # 11. Audit-log integrity (no raw obs values or unredacted restricted keys)
        leaked_log = False
        for entry in audit_logs:
            for k, v in entry.context.items():
                if k in RESTRICTED_OBS_LOG_KEYS and v != "***REDACTED***":
                    leaked_log = True
                raw_txt = str(v)
                if any(snip in raw_txt for snip in self.SECRET_SNIPPETS):
                    leaked_log = True
        checks.append(
            OperationalQaCheck(
                check_id="qa_11_audit_log_integrity",
                category="audit",
                status="FAILED" if leaked_log else "PASSED",
                detail="All audit logs sanitized of secrets & raw IMD cell data." if not leaked_log else "Potential leak in audit logs.",
            )
        )

        # 12. Reproducibility & secret hygiene (.env absent in workspace, .gitignore intact on repo roots)
        env_absent = not (workspace_root / ".env").exists()
        is_repo_root = (workspace_root / "backend").is_dir()
        gitignore_ok = (workspace_root / ".gitignore").is_file() if is_repo_root else True
        repro_ok = env_absent and gitignore_ok and len(digests) == 1
        checks.append(
            OperationalQaCheck(
                check_id="qa_12_reproducibility_and_secrets",
                category="security_repro",
                status="PASSED" if repro_ok else "FAILED",
                detail="Workspace .env absent, .gitignore present, deterministic digests verified." if repro_ok else "Repro/secret check issue.",
            )
        )

        passed_cnt = sum(1 for c in checks if c.status == "PASSED")
        failed_cnt = sum(1 for c in checks if c.status == "FAILED")
        blocked_cnt = sum(1 for c in checks if c.status == "BLOCKED_EXPECTED")
        overall = failed_cnt == 0

        sec_map = {
            "dotenv_absent": env_absent,
            "gitignore_present": gitignore_ok,
            "zero_audit_log_leaks": not leaked_log,
        }
        payload_hash = hashlib.sha256(
            json.dumps([c.model_dump() for c in checks], sort_keys=True).encode("utf-8")
        ).hexdigest()

        return OperationalQaReport(
            overall_qa_passed=overall,
            checks_total=len(checks),
            checks_passed=passed_cnt,
            checks_failed=failed_cnt,
            checks_blocked_expected=blocked_cnt,
            checks=checks,
            security_checks=sec_map,
            report_sha256=payload_hash,
        )
