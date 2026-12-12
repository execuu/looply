"""Exercise the HTTP boundary without opening a window or connecting to cloud data."""

import pytest
from fastapi.testclient import TestClient

from host import create_app
from services.contracts import ServiceFailure


class FakeGateway:
    """Minimal protocol implementation for the host boundary tests."""

    def bootstrap_available(self):
        return False

    def bootstrap(self, fields):
        return {}

    def login(self, fields):
        return {"token": "fixture-token"}

    def register(self, fields):
        return {}

    def logout(self, credential):
        return {}

    def workspace(self, credential):
        if credential.removeprefix("Bearer ").strip() != "fixture-token":
            raise ServiceFailure(401, "Sign in again.")
        return {"account_id": "demo-account", "capabilities": [], "submissions": []}

    def command(self, credential, operation, fields):
        return {"id": 1, "version": 1, "undo_id": None}


def test_first_host_start_creates_nested_data_directory(tmp_path, monkeypatch):
    import logging
    import sys

    import host

    folder = tmp_path / "new-user" / "share"
    monkeypatch.setenv("XDG_DATA_HOME", str(folder))
    monkeypatch.setattr(sys, "argv", ["looply-host"])
    monkeypatch.setattr(host.uvicorn, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(logging, "basicConfig", lambda **kw: kw["handlers"][0].close())
    host.run()
    assert (folder / "looply" / "host.log").is_file()


@pytest.fixture
def client():
    with TestClient(create_app()) as app_client:
        yield app_client


def test_public_health_explains_the_available_host(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["accounts_available"] is False
    assert response.json()["bootstrap_available"] is False


@pytest.mark.parametrize(("method", "path"), [
    ("get", "/api/workspace"), ("post", "/api/login"), ("post", "/api/register"), ("post", "/api/bootstrap"),
    ("post", "/api/logout"), ("post", "/api/commands/submission.verify"),
])
def test_missing_student_gateway_cannot_access_records(client, method, path):
    fields = {"json": {}} if method == "post" else {}
    response = client.request(method, path, **fields)
    assert response.status_code == 503


def test_invalid_input_does_not_echo_credentials(client):
    response = client.post("/api/login", json=["synthetic-secret"])
    assert response.status_code == 422
    assert "synthetic-secret" not in response.text


def test_configured_gateway_serves_health_and_workspace():
    """A supplied gateway turns on account services without changing the route shape."""
    with TestClient(create_app(FakeGateway())) as app_client:
        health = app_client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["accounts_available"] is True

        workspace = app_client.get(
            "/api/workspace", headers={"Authorization": "Bearer fixture-token"}
        )
        assert workspace.status_code == 200
        assert workspace.json()["account_id"] == "demo-account"
