"""CASTGUARD Phase 3.3/3.4 — Pipeline Protocols, checksum verification, retry wrapper & restricted guards."""

from __future__ import annotations

import datetime as dt
import hashlib
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, TypeVar

from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    BlockedDecisionError,
    ContractValidationError,
    DatasetManifest,
    RestrictedDataAccessError,
)
from backend.pipelines.validators import validate_forecast_product_identity, validate_lead_day

T = TypeVar("T")
logger = logging.getLogger("castguard.pipelines.adapters")


class ForecastSourceAdapter(Protocol):
    """Protocol for forecast archive planners/readers honoring C1 & C2."""

    def build_download_plan(
        self,
        issue_time_utc: dt.datetime,
        members: Sequence[str] = APPROVED_C1_MEMBERS,
    ) -> list[dict[str, str]]:
        """Return deterministic URLs and target paths without network IO."""


class VerificationSourceAdapter(Protocol):
    """Protocol for offline verification sources enforcing C3 & C5 governance."""

    def assert_access_permitted(self) -> None:
        """Verify licensing/governance clearance prior to live ingestion."""


class StorageWriterPort(Protocol):
    """Protocol abstracting normalized Parquet/Zarr offline storage writers (AUD-012)."""

    def write_event_batch(self, event_headers: list[dict[str, Any]], cell_rows: list[dict[str, Any]]) -> Path:
        """Persist event headers and causal cell records cleanly."""


class BustLabelerPort(Protocol):
    """Protocol for offline bust labeling (strictly BLOCKED until C4 approval)."""

    def label_events(self, forecast_mm: Any, observed_mm: Any) -> Any:
        """Compute binary bust labels only once C4 is formally approved."""


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded exponential backoff retry policy for transient network/storage reads."""

    max_attempts: int = 3
    base_delay_sec: float = 0.5
    backoff_factor: float = 2.0

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be >= 1.")
        if self.base_delay_sec < 0.0 or self.backoff_factor < 1.0:
            raise ValueError("Invalid backoff configuration.")


def execute_with_retry(
    operation: Callable[[], T],
    policy: RetryPolicy,
    retryable_exceptions: tuple[type[BaseException], ...] = (OSError, TimeoutError, ConnectionError),
    sleep_fn: Callable[[float], None] | None = None,
) -> T:
    """Execute an idempotent read/fetch callable under bounded retries without silent infinite loops."""
    delay = policy.base_delay_sec
    last_exc: BaseException | None = None
    for attempt in range(1, policy.max_attempts + 1):
        try:
            return operation()
        except retryable_exceptions as exc:
            last_exc = exc
            logger.warning("Attempt %d/%d failed with %s", attempt, policy.max_attempts, type(exc).__name__)
            if attempt < policy.max_attempts and sleep_fn is not None:
                sleep_fn(delay)
            delay *= policy.backoff_factor
    assert last_exc is not None
    raise last_exc


def compute_file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest cleanly for arbitrary file sizes."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing file for checksum verification: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest_files(manifest: DatasetManifest, base_dir: Path) -> dict[str, Any]:
    """Verify every manifest entry on disk for existence, exact byte size, and SHA-256."""
    mismatches: list[str] = []
    missing: list[str] = []
    verified_count = 0
    for entry in manifest.entries:
        target = base_dir / entry.local_rel_path
        if not target.is_file():
            missing.append(entry.local_rel_path)
            continue
        actual_bytes = target.stat().st_size
        actual_hash = compute_file_sha256(target)
        if actual_bytes != entry.bytes or actual_hash.lower() != entry.sha256.lower():
            mismatches.append(entry.local_rel_path)
            continue
        verified_count += 1
    if missing or mismatches:
        raise ContractValidationError(
            f"Manifest verification failed: missing={missing}, checksum_or_size_mismatch={mismatches}"
        )
    return {"verified_count": verified_count, "total_bytes": manifest.total_bytes}


class GEFSv12ReforecastAdapter:
    """Preparation-only URL/path planner for approved C1+C2 GEFSv12 Reforecast (zero downloads)."""

    base_https = "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast"

    def build_download_plan(
        self,
        issue_time_utc: dt.datetime,
        members: Sequence[str] = APPROVED_C1_MEMBERS,
        lead_day_range: tuple[int, int] = (1, 9),
    ) -> list[dict[str, str]]:
        t0 = validate_forecast_product_identity(APPROVED_C1_PRODUCT, members, issue_time_utc)
        validate_lead_day(lead_day_range[0])
        validate_lead_day(lead_day_range[1])
        if lead_day_range[0] > lead_day_range[1]:
            raise ContractValidationError("Invalid lead_day_range ordering.")
        init_str = t0.strftime("%Y%m%d%H")
        year_str = t0.strftime("%Y")
        plan: list[dict[str, str]] = []
        for member in APPROVED_C1_MEMBERS:
            plan.append(
                {
                    "product": APPROVED_C1_PRODUCT,
                    "init_utc": init_str,
                    "member": member,
                    "grib2_url": f"{self.base_https}/{year_str}/{init_str}/{member}/Days%3A1-10/apcp_sfc_{init_str}_{member}.grib2",
                    "idx_url": f"{self.base_https}/{year_str}/{init_str}/{member}/Days%3A1-10/apcp_sfc_{init_str}_{member}.grib2.idx",
                    "local_rel_grib2": f"gefsv12_reforecast/{year_str}/{init_str}/Days_1-10__apcp_sfc_{init_str}_{member}.grib2",
                    "local_rel_idx": f"gefsv12_reforecast/{year_str}/{init_str}/Days_1-10__apcp_sfc_{init_str}_{member}.grib2.idx",
                }
            )
        return plan


class GuardedImdVerificationStub:
    """Verification source guard blocking live restricted IMD ingestion while C5 remains OPEN."""

    def __init__(self, *, c5_cleared: bool = False, allow_synthetic_fixture: bool = False) -> None:
        self.c5_cleared = c5_cleared
        self.allow_synthetic_fixture = allow_synthetic_fixture

    def assert_access_permitted(self) -> None:
        if not self.c5_cleared:
            raise BlockedDecisionError(
                "C5_OPEN: Live multi-year IMD download and redistribution remain blocked pending Project Owner C5 decision."
            )

    def load_synthetic_fixture(self, grid_2d: Any) -> Any:
        if not self.allow_synthetic_fixture:
            raise RestrictedDataAccessError("Synthetic fixture access disabled unless explicitly enabled for unit tests.")
        return grid_2d
