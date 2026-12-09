"""Exercise the HTTP boundary without opening a window or connecting to cloud data."""

import pytest
from fastapi.testclient import TestClient

from host import create_app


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
