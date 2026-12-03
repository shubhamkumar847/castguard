"""Tests for Phase 1.4 configuration loading, validation, and secret safety."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from backend.app.core.config import Settings


def test_default_settings_load_cleanly_without_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CASTGUARD_ENVIRONMENT", raising=False)
    monkeypatch.delenv("CASTGUARD_LOG_LEVEL", raising=False)
    monkeypatch.delenv("CASTGUARD_CORS_ORIGINS", raising=False)
    settings = Settings(_env_file=None)
    assert settings.app_name == "CASTGUARD"
    assert settings.app_version == "1.0.0"
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.cors_origins == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    assert "*" not in settings.cors_origins


def test_settings_load_from_dotenv_file_and_comma_cors(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "CASTGUARD_ENVIRONMENT=staging",
                "CASTGUARD_LOG_LEVEL=debug",
                "CASTGUARD_CORS_ORIGINS=https://app.example.com,https://admin.example.com",
                "CASTGUARD_NASA_EARTHDATA_TOKEN=topsecret_earthdata_value_12345",
            ]
        ),
        encoding="utf-8",
    )
    settings = Settings(_env_file=env_file)
    assert settings.environment == "staging"
    assert settings.log_level == "DEBUG"
    assert settings.cors_origins == ["https://app.example.com", "https://admin.example.com"]
    assert isinstance(settings.nasa_earthdata_token, SecretStr)

    # Secret must NEVER leak in str(), repr(), or safe_summary()
    summary = settings.safe_summary()
    assert summary["nasa_earthdata_token"] == "[REDACTED]"
    assert summary["has_earthdata_credentials"] is True
    assert "topsecret_earthdata_value_12345" not in str(summary)
    assert "topsecret_earthdata_value_12345" not in repr(settings)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"environment": "invalid_env"},
        {"log_level": "VERBOSE"},
        {"api_v1_prefix": "api/v1"},
        {"api_v1_prefix": "/api/v1/"},
        {"cors_origins": ["ftp://invalid.example.com"]},
        {"environment": "production", "cors_origins": ["*"]},
        {"environment": "staging", "cors_origins": ["*"]},
        {"environment": "production", "debug": True},
        {"environment": "production", "auth_enabled": False},
        {"environment": "staging", "allow_insecure_dev_auth_bypass": True},
        {"api_key_hashes": {"not-a-sha256": "scorer"}},
        {"api_key_hashes": {"a" * 64: "admin"}},
    ],
)
def test_invalid_configuration_rejected_cleanly(kwargs: dict) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **kwargs)


def test_auth_settings_defaults_and_key_hash_parsing() -> None:
    defaults = Settings(_env_file=None)
    assert defaults.auth_enabled is True
    assert defaults.allow_insecure_dev_auth_bypass is False

    digest = "a" * 64
    parsed = Settings(_env_file=None, api_key_hashes=f"reader:{digest}")
    assert parsed.api_key_hashes == {digest: "reader"}
    summary = parsed.safe_summary()
    assert summary["auth_enabled"] is True
    assert summary["configured_principal_count"] == 1
    assert digest not in str(summary)
