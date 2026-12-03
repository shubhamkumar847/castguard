"""Shared test-only API key helpers for authenticated backend/tests suites."""

from __future__ import annotations

from backend.app.core.security import hash_api_key

TEST_READER_KEY = "castguard-test-reader-key"
TEST_SCORER_KEY = "castguard-test-scorer-key"
TEST_API_KEY_HASHES: dict[str, str] = {
    hash_api_key(TEST_READER_KEY): "reader",
    hash_api_key(TEST_SCORER_KEY): "scorer",
}
TEST_READER_HEADERS = {"Authorization": f"Bearer {TEST_READER_KEY}"}
TEST_SCORER_HEADERS = {"Authorization": f"Bearer {TEST_SCORER_KEY}"}
