"""Ensure repo root (castguard/) is on sys.path and cwd even when pytest runs from parent folders."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def _ensure_castguard_cwd(monkeypatch: pytest.MonkeyPatch) -> None:
    """Resolve repo-relative data/ and Brain/ paths cleanly when invoked from parent folder."""
    if Path.cwd() != ROOT:
        monkeypatch.chdir(ROOT)
