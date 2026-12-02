"""CASTGUARD Phase 7.4 — Trusted Immutable Case Replay Repository with Label Isolation."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.pipelines.validators import FORBIDDEN_FUTURE_OR_TARGET_FIELDS

CASE_REPOSITORY_VERSION = "7.4_trusted_case_repository_v1"
SAFE_CASE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$")


class CaseRepositoryError(RuntimeError):
    """Base error for trusted case repository resolution failures."""


class InvalidCaseIdError(CaseRepositoryError):
    """Raised when case_id fails safe allowlist syntax or attempts path traversal."""


class UnknownCaseError(CaseRepositoryError):
    """Raised when requested case_id does not exist in the trusted replay store."""


class DuplicateCaseError(CaseRepositoryError):
    """Raised when repository store contains duplicate case_id entries."""


class CorruptedCaseRecordError(CaseRepositoryError):
    """Raised when a case fails required schema, causality, or label-isolation checks."""


class CaseIntegrityDigestError(CaseRepositoryError):
    """Raised when SHA-256 verification detects modification of an immutable case record."""


class TrustedScoringCase(BaseModel):
    """Immutable issue-time scoring case DTO (strictly excludes verification observations & labels)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str = Field(..., min_length=3, max_length=64)
    source_dataset: str
    product: str
    product_version: str = "v1"
    variable: str = "apcp_sfc"
    issue_time_utc: dt.datetime
    valid_window_start_utc: dt.datetime
    valid_window_end_utc: dt.datetime
    feature_available_utc: dt.datetime
    lead_day: int
    lead_unit: str = "day"
    basin_id: str
    cell_index: int
    lat: float
    lon: float
    grid_resolution_deg: float = 0.25
    coord_unit: str = "deg"
    in_valid_cell_mask: bool = True
    ensemble_config: str = "5_member_c00_p01_p04"
    member_precip_mm: dict[str, float]
    precip_unit: str = "mm/day"
    feature_schema_version: str = "4.7_feature_schema_v1"
    prior_cycle_issue_time_utc: dt.datetime | None = None
    prior_cycle_member_precip_mm: dict[str, float] | None = None
    is_synthetic_fixture: bool = False
    record_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")

    @field_validator("case_id")
    @classmethod
    def _validate_case_id_safe(cls, val: str) -> str:
        if not SAFE_CASE_ID_RE.match(val):
            raise InvalidCaseIdError("Invalid case_id format.")
        return val

    def to_runtime_payload(self, *, runtime_mode: str = "production") -> dict[str, Any]:
        """Project strictly onto issue-time runtime evaluation payload (zero verification labels)."""
        return {
            "request_id": self.case_id,
            "product": self.product,
            "product_version": self.product_version,
            "variable": self.variable,
            "issue_time_utc": self.issue_time_utc,
            "valid_window_start_utc": self.valid_window_start_utc,
            "valid_window_end_utc": self.valid_window_end_utc,
            "feature_available_utc": self.feature_available_utc,
            "lead_day": self.lead_day,
            "lead_unit": self.lead_unit,
            "basin_id": self.basin_id,
            "cell_index": self.cell_index,
            "lat": self.lat,
            "lon": self.lon,
            "grid_resolution_deg": self.grid_resolution_deg,
            "coord_unit": self.coord_unit,
            "in_valid_cell_mask": self.in_valid_cell_mask,
            "ensemble_config": self.ensemble_config,
            "member_precip_mm": dict(self.member_precip_mm),
            "precip_unit": self.precip_unit,
            "feature_schema_version": self.feature_schema_version,
            "prior_cycle_issue_time_utc": self.prior_cycle_issue_time_utc,
            "prior_cycle_member_precip_mm": (
                dict(self.prior_cycle_member_precip_mm) if self.prior_cycle_member_precip_mm else None
            ),
            "runtime_mode": runtime_mode,
        }


class OfflineVerificationRecord(BaseModel):
    """Offline evaluation record strictly inaccessible to runtime scoring paths."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    obs_imd_mm: float | None = None
    y_bust: int | None = None
    verification_note: str = "OFFLINE_VERIFICATION_ONLY"


def _compute_case_digest(data: dict[str, Any]) -> str:
    payload = {k: v for k, v in data.items() if k != "record_sha256"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def build_sealed_scoring_case(**kwargs: Any) -> TrustedScoringCase:
    """Create an immutable TrustedScoringCase sealed with deterministic SHA-256 digest."""
    forbidden = [k for k in kwargs if k in FORBIDDEN_FUTURE_OR_TARGET_FIELDS]
    if forbidden:
        raise CorruptedCaseRecordError(
            f"VERIFICATION_LABEL_LEAKAGE_IN_SCORING_RECORD: forbidden keys {sorted(forbidden)}"
        )
    temp = TrustedScoringCase(**{k: v for k, v in kwargs.items() if k != "record_sha256"}, record_sha256="0" * 64)
    digest = _compute_case_digest(temp.model_dump(mode="json"))
    return temp.model_copy(update={"record_sha256": digest})


class TrustedCaseRepository:
    """Immutable SHA-256-verified case replay store isolating scoring records from verification labels."""

    repository_version: str = CASE_REPOSITORY_VERSION

    def __init__(
        self,
        cases: list[TrustedScoringCase] | None = None,
        *,
        manifest_path: Path | None = None,
        offline_verification_records: dict[str, OfflineVerificationRecord] | None = None,
    ) -> None:
        self._cases: dict[str, TrustedScoringCase] = {}
        # Verification labels kept physically separate & NEVER exposed to resolve_for_scoring
        self._offline_verification_only: dict[str, OfflineVerificationRecord] = dict(
            offline_verification_records or {}
        )
        self._manifest_sha256: str | None = None

        if manifest_path is not None:
            self._load_manifest_file(manifest_path)
        for case in cases or []:
            self._register_case(case)

    def _register_case(self, case: TrustedScoringCase) -> None:
        if case.case_id in self._cases:
            raise DuplicateCaseError(f"DUPLICATE_CASE_ID: '{case.case_id}' already registered.")
        raw_dict = case.model_dump(mode="json")
        if _compute_case_digest(raw_dict) != case.record_sha256:
            raise CaseIntegrityDigestError(f"CASE_INTEGRITY_MISMATCH: SHA-256 mismatch for '{case.case_id}'.")
        self._cases[case.case_id] = case

    def _load_manifest_file(self, path: Path) -> None:
        if not path.exists():
            raise CaseRepositoryError("Configured case repository manifest not found.")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            cases_raw = raw.get("cases", [])
            if not isinstance(cases_raw, list):
                raise CorruptedCaseRecordError("Manifest 'cases' field must be a list.")
            recorded_sha = raw.get("manifest_sha256")
            if recorded_sha is not None:
                calc_sha = hashlib.sha256(
                    json.dumps({"cases": cases_raw}, sort_keys=True).encode("utf-8")
                ).hexdigest()
                if calc_sha != recorded_sha:
                    raise CaseIntegrityDigestError("CASE_MANIFEST_SHA256_MISMATCH")
                self._manifest_sha256 = str(recorded_sha)
            for item in cases_raw:
                if not isinstance(item, dict):
                    raise CorruptedCaseRecordError("Malformed case entry in manifest.")
                bad_keys = [k for k in item if k in FORBIDDEN_FUTURE_OR_TARGET_FIELDS]
                if bad_keys:
                    raise CorruptedCaseRecordError(
                        f"VERIFICATION_LABEL_LEAKAGE_IN_SCORING_RECORD: forbidden fields {sorted(bad_keys)}"
                    )
                case = TrustedScoringCase(**item)
                self._register_case(case)
        except CaseRepositoryError:
            raise
        except Exception as exc:
            raise CorruptedCaseRecordError(f"Failed parsing case manifest: {type(exc).__name__}") from exc

    @staticmethod
    def validate_case_id(case_id: str) -> str:
        if not isinstance(case_id, str) or not case_id or not SAFE_CASE_ID_RE.match(case_id):
            raise InvalidCaseIdError("case_id must match ^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$ without paths.")
        if ".." in case_id or "/" in case_id or "\\" in case_id:
            raise InvalidCaseIdError("Path traversal characters are forbidden in case_id.")
        return case_id

    def resolve_for_scoring(self, case_id: str) -> TrustedScoringCase:
        """Return immutable SHA-256-verified scoring DTO strictly without verification labels."""
        clean_id = self.validate_case_id(case_id)
        if clean_id not in self._cases:
            raise UnknownCaseError(f"Unknown case_id '{clean_id}'.")
        case = self._cases[clean_id]
        # Re-verify SHA-256 on every read so in-memory or backing tamper cannot pass
        if _compute_case_digest(case.model_dump(mode="json")) != case.record_sha256:
            raise CaseIntegrityDigestError(f"CASE_INTEGRITY_MISMATCH on resolve for '{clean_id}'.")
        return case

    def get_offline_verification_only(self, case_id: str) -> OfflineVerificationRecord | None:
        """Strictly offline-only lookup (must NEVER be invoked by runtime scoring services)."""
        clean_id = self.validate_case_id(case_id)
        return self._offline_verification_only.get(clean_id)

    def health_summary(self) -> dict[str, Any]:
        return {
            "status": "healthy",
            "repository_version": self.repository_version,
            "registered_case_count": len(self._cases),
            "manifest_verified": self._manifest_sha256 is not None,
        }
