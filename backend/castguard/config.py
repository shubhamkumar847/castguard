"""Configuration loading for the CASTGUARD synthetic replay backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_CASES_PATH = ".brain/.testdata/v1/replay_case.json"
DEFAULT_FEATURE_SCHEMA_VERSION = "1.0"
DEFAULT_ALLOWED_ORIGIN = "http://localhost:3000,http://127.0.0.1:3000"


@dataclass(frozen=True)
class CastguardConfig:
    """Immutable runtime configuration for the CASTGUARD backend."""

    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    cases_path: Path = Path(DEFAULT_CASES_PATH)
    feature_schema_version: str = DEFAULT_FEATURE_SCHEMA_VERSION
    allowed_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )


def _parse_port(raw_port: str) -> int:
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"CASTGUARD_PORT must be an integer, got {raw_port!r}") from exc
    if not (1 <= port <= 65535):
        raise ValueError(f"CASTGUARD_PORT must be between 1 and 65535, got {port}")
    return port


def _parse_allowed_origins(raw_origins: str) -> tuple[str, ...]:
    origins = tuple(origin.strip() for origin in raw_origins.split(",") if origin.strip())
    return origins


def load_config(environ: Mapping[str, str] | None = None) -> CastguardConfig:
    """Load configuration from environment variables with safe defaults."""
    env = os.environ if environ is None else environ

    port = _parse_port(env.get("CASTGUARD_PORT", str(DEFAULT_PORT)))
    cases_path = Path(env.get("CASTGUARD_CASES_PATH", DEFAULT_CASES_PATH))

    feature_schema_version = env.get(
        "CASTGUARD_FEATURE_SCHEMA_VERSION", DEFAULT_FEATURE_SCHEMA_VERSION
    ).strip()
    if not feature_schema_version:
        raise ValueError("CASTGUARD_FEATURE_SCHEMA_VERSION must not be empty")

    raw_origins = env.get("CASTGUARD_ALLOWED_ORIGIN", DEFAULT_ALLOWED_ORIGIN)
    allowed_origins = _parse_allowed_origins(raw_origins)

    return CastguardConfig(
        host=DEFAULT_HOST,
        port=port,
        cases_path=cases_path,
        feature_schema_version=feature_schema_version,
        allowed_origins=allowed_origins,
    )
