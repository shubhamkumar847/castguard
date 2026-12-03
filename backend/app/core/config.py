"""Environment-based configuration management using Pydantic Settings."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from backend.app.utils.redaction import redact_mapping

EnvironmentName = Literal["development", "staging", "production", "test"]
LogLevelName = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Central validated settings for CASTGUARD Phase 1 backend foundation."""

    model_config = SettingsConfigDict(
        env_prefix="CASTGUARD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="CASTGUARD", min_length=2, max_length=64)
    app_version: str = Field(default="1.0.0", min_length=1, max_length=32)
    environment: EnvironmentName = "development"
    debug: bool = False
    log_level: LogLevelName = "INFO"
    api_v1_prefix: str = Field(default="/api/v1", min_length=2)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )
    nasa_earthdata_token: SecretStr | None = Field(
        default=None,
        description="Optional secret placeholder; unset in Phase 1 and never logged.",
    )
    model_artifact_path: Path | None = Field(
        default=None,
        description="Optional path to checksum-verified Stage 3.8 LightGBM artifact.",
    )
    calibration_artifact_path: Path | None = Field(
        default=None,
        description="Optional path to checksum-verified Stage 3.9 calibration/OOD bundle.",
    )
    runtime_bundle_dir: Path | None = Field(
        default=None,
        description="Optional Phase 5/6 packaged runtime bundle directory.",
    )
    threshold_policy_path: Path | None = Field(
        default=None,
        description="Optional Phase 6 versioned threshold policy YAML path.",
    )
    case_manifest_path: Path | None = Field(
        default=None,
        description="Optional Phase 7 immutable case replay manifest JSON path.",
    )
    c4_approved: bool = Field(
        default=False,
        description="Project Owner C4 approval gate for production BUST semantics.",
    )
    c5_approved: bool = Field(
        default=False,
        description="Project Owner C5 approval gate for unrestricted deployment/IMD ops.",
    )
    auth_enabled: bool = Field(
        default=True,
        description="Require API-key authentication on all protected /api/v1/* endpoints.",
    )
    allow_insecure_dev_auth_bypass: bool = Field(
        default=False,
        description="Explicit local-development auth bypass; off by default and forbidden in staging/production.",
    )
    api_key_hashes: Annotated[dict[str, Literal["reader", "scorer"]], NoDecode] = Field(
        default_factory=dict,
        description="Mapping of lowercase SHA-256 hex API-key digests to roles ('reader' or 'scorer').",
    )

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, v: Any) -> str:
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @field_validator("nasa_earthdata_token", mode="before")
    @classmethod
    def _empty_token_to_none(cls, v: Any) -> Any:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list):
                    raise ValueError("CASTGUARD_CORS_ORIGINS JSON must be a list of URLs.")
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [part.strip() for part in raw.split(",") if part.strip()]
        if isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip()]
        raise ValueError("CASTGUARD_CORS_ORIGINS must be a JSON list or comma-separated string.")

    @field_validator("cors_origins")
    @classmethod
    def _validate_origin_schemes(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            if origin == "*":
                continue
            if not (origin.startswith("http://") or origin.startswith("https://")):
                raise ValueError(f"Invalid CORS origin scheme: '{origin}'. Must start with http:// or https://.")
        return origins

    @field_validator("api_v1_prefix")
    @classmethod
    def _validate_api_prefix(cls, prefix: str) -> str:
        cleaned = prefix.strip()
        if not cleaned.startswith("/") or len(cleaned) < 2 or cleaned.endswith("/"):
            raise ValueError("api_v1_prefix must start with '/' and must not end with '/'.")
        return cleaned

    @field_validator("api_key_hashes", mode="before")
    @classmethod
    def _parse_api_key_hashes(cls, v: Any) -> dict[str, str]:
        if v is None or v == "":
            return {}
        parsed: dict[str, str] = {}
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                return {}
            if raw.startswith("{"):
                loaded = json.loads(raw)
                if not isinstance(loaded, dict):
                    raise ValueError("CASTGUARD_API_KEY_HASHES JSON must be an object.")
                parsed = {str(k).strip(): str(val).strip() for k, val in loaded.items()}
            else:
                for entry in raw.split(","):
                    item = entry.strip()
                    if not item:
                        continue
                    if ":" not in item:
                        raise ValueError(
                            "CASTGUARD_API_KEY_HASHES entries must use '<role>:<sha256_hex>' format."
                        )
                    role_part, digest_part = item.split(":", 1)
                    parsed[digest_part.strip()] = role_part.strip()
        elif isinstance(v, dict):
            parsed = {str(k).strip(): str(val).strip() for k, val in v.items()}
        else:
            raise ValueError("CASTGUARD_API_KEY_HASHES must be a mapping, JSON object, or role:hash list.")

        normalized: dict[str, str] = {}
        for digest, role in parsed.items():
            clean_digest = digest.lower()
            clean_role = role.lower()
            if not re.fullmatch(r"[0-9a-f]{64}", clean_digest):
                raise ValueError("CASTGUARD_API_KEY_HASHES keys must be 64-character SHA-256 hex digests.")
            if clean_role not in ("reader", "scorer"):
                raise ValueError(f"Unsupported API key role '{role}'. Must be 'reader' or 'scorer'.")
            normalized[clean_digest] = clean_role
        return normalized

    @model_validator(mode="after")
    def _enforce_environment_security_rules(self) -> "Settings":
        if self.environment in ("production", "staging") and "*" in self.cors_origins:
            raise ValueError(
                f"Wildcard CORS origin '*' is forbidden in {self.environment} environment."
            )
        if self.environment == "production" and self.debug:
            raise ValueError("CASTGUARD_DEBUG=true is forbidden in production environment.")
        if self.environment in ("production", "staging") and (
            not self.auth_enabled or self.allow_insecure_dev_auth_bypass
        ):
            raise ValueError(
                f"Authentication bypass is forbidden in {self.environment} environment."
            )
        return self

    def safe_summary(self) -> dict[str, Any]:
        """Return sanitized, non-secret diagnostic configuration metadata."""
        raw = {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": self.environment,
            "debug": self.debug,
            "log_level": self.log_level,
            "api_v1_prefix": self.api_v1_prefix,
            "cors_origins": list(self.cors_origins),
            "auth_enabled": self.auth_enabled,
            "configured_principal_count": len(self.api_key_hashes),
            "nasa_earthdata_token": self.nasa_earthdata_token.get_secret_value()
            if self.nasa_earthdata_token is not None
            else None,
            "has_earthdata_credentials": self.nasa_earthdata_token is not None,
        }
        return redact_mapping(raw)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached validated Settings instance."""
    return Settings()
