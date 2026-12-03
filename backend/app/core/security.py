"""Minimal API-key authentication and RBAC for CASTGUARD FastAPI endpoints."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Literal

from fastapi import Depends, Request

from backend.app.core.config import Settings, get_settings

RoleName = Literal["reader", "scorer"]
READER_OR_SCORER_ROLES: tuple[RoleName, ...] = ("reader", "scorer")
SCORER_ONLY_ROLES: tuple[RoleName, ...] = ("scorer",)


class UnauthorizedError(Exception):
    """Raised when request authentication credentials are missing or invalid."""


class ForbiddenError(Exception):
    """Raised when an authenticated principal lacks the required role."""


@dataclass(frozen=True)
class AuthPrincipal:
    """Authenticated caller identity without raw secret material."""

    role: RoleName
    key_id: str


def hash_api_key(raw_key: str) -> str:
    """Return the lowercase SHA-256 hex digest of a raw API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _extract_presented_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization")
    if auth_header is not None:
        parts = auth_header.strip().split(None, 1)
        if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
            return parts[1].strip()
        return ""

    api_key_header = request.headers.get("X-API-Key")
    if api_key_header is not None:
        return api_key_header.strip()

    return None


def _resolve_settings(request: Request) -> Settings:
    app_settings = getattr(request.app.state, "settings", None)
    return app_settings if isinstance(app_settings, Settings) else get_settings()


def authenticate_request(request: Request, settings: Settings) -> AuthPrincipal:
    """Authenticate an incoming request using constant-time SHA-256 digest checks."""
    if not settings.auth_enabled or settings.allow_insecure_dev_auth_bypass:
        if settings.environment in ("production", "staging"):
            raise UnauthorizedError()
        return AuthPrincipal(role="scorer", key_id="dev-bypass")

    token = _extract_presented_token(request)
    if not token:
        raise UnauthorizedError()

    presented_digest = hash_api_key(token)
    matched_role: RoleName | None = None
    matched_id = ""
    for expected_digest, role in settings.api_key_hashes.items():
        if hmac.compare_digest(presented_digest, expected_digest):
            matched_role = role
            matched_id = expected_digest[:8]

    if matched_role is None:
        raise UnauthorizedError()

    return AuthPrincipal(role=matched_role, key_id=matched_id)


def require_roles(*allowed_roles: RoleName):
    """Build a FastAPI dependency enforcing authentication and role membership."""

    def _dependency(
        request: Request,
        settings: Settings = Depends(_resolve_settings),
    ) -> AuthPrincipal:
        principal = authenticate_request(request, settings)
        if principal.role not in allowed_roles:
            raise ForbiddenError()
        return principal

    return _dependency
