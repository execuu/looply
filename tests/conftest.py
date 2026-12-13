"""Shared test configuration for the trusted service checks."""

import pytest


@pytest.fixture(autouse=True)
def fixed_audit_key(monkeypatch):
    """Keep audit hashes deterministic without writing a key file during tests."""
    monkeypatch.setenv("LOOPLY_AUDIT_KEY", "looply-test-audit-key")
