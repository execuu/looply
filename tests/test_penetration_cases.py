"""Focused penetration-style checks used by the CS 319 test and pentest report."""

import pytest

from data.demo_db import data_directory
from security.gateway import DemoGateway
from services.contracts import ServiceFailure

PASSWORD = "fictional-demo-only"


def service(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", PASSWORD)
    return DemoGateway()


def test_pt01_search_payload_is_treated_as_literal(tmp_path, monkeypatch):
    """A quote-based search payload cannot turn into SQL and return every row."""
    gateway = service(tmp_path, monkeypatch)
    admin = gateway.login({"username": "pine.admin", "password": PASSWORD})["token"]
    checker = gateway.login({"username": "fern.checker", "password": PASSWORD})["token"]
    leaf = gateway.login({"username": "leaf.student", "password": PASSWORD})["token"]
    leaf_id = gateway.workspace(leaf)["account_id"]
    gateway.command(
        checker,
        "submission.create",
        {"student_id": leaf_id, "quantity": 2, "client_request_id": "a3e4f5b6-7c8d-4e9f-8a1b-2c3d4e5f6a7b"},
    )
    rows = gateway._repo(None).list_submissions(search="' OR 1=1 --")
    assert rows == []
    assert gateway.workspace(admin)["account_id"]


def test_pt07_deactivated_account_loses_access_immediately(tmp_path, monkeypatch):
    """The next protected request after deactivation is refused."""
    gateway = service(tmp_path, monkeypatch)
    admin = gateway.login({"username": "pine.admin", "password": PASSWORD})["token"]
    leaf = gateway.login({"username": "leaf.student", "password": PASSWORD})["token"]
    leaf_id = gateway.workspace(leaf)["account_id"]
    gateway.command(
        admin,
        "account.deactivate",
        {"id": leaf_id, "reauth_password": PASSWORD},
    )
    with pytest.raises(ServiceFailure) as error:
        gateway.workspace(leaf)
    assert error.value.status == 401


def test_pt09_keys_live_outside_the_database(tmp_path, monkeypatch):
    """HMAC and field keys are separate files in the user-data folder."""
    service(tmp_path, monkeypatch)
    folder = data_directory()
    assert (folder / "audit.key").is_file()
    assert (folder / "field.key").is_file()
    assert (folder / "audit.key").stat().st_mode & 0o077 == 0
    assert (folder / "field.key").stat().st_mode & 0o077 == 0
    assert (folder / "looply-demo.db").is_file()
