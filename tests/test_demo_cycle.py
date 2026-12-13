"""Exercise the complete offline checker -> student -> instructor cycle."""

from uuid import uuid4

from fastapi.testclient import TestClient

from data.demo_db import connect_demo
from data.sqlite_repository import SQLiteBusinessRepository
from host import create_app
from security.gateway import DemoGateway


def test_offline_demo_cycle(tmp_path, monkeypatch):
    """The packaged demo can run every core role against one temporary SQLite database."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", "fictional-demo-only")

    gateway = DemoGateway()
    assert gateway.bootstrap_available() is False

    admin = gateway.login({"username": "pine.admin", "password": "fictional-demo-only"})["token"]
    admin_view = gateway.workspace(admin)
    assert admin_view["role"] == "administrator"
    assert {row["username"] for row in admin_view["accounts"]} == {
        "leaf.student",
        "fern.checker",
        "reed.instructor",
        "pine.admin",
        "mint.auditor",
    }

    checker = gateway.login({"username": "fern.checker", "password": "fictional-demo-only"})["token"]
    checker_view = gateway.workspace(checker)
    assert len(checker_view["eligible_students"]) == 1
    leaf_id = checker_view["eligible_students"][0]["id"]
    created = gateway.command(
        checker,
        "submission.create",
        {
            "student_id": leaf_id,
            "quantity": 5,
            "client_request_id": str(uuid4()),
        },
    )
    gateway.command(
        checker,
        "submission.verify",
        {"id": created["id"], "version": created["version"], "accepted": 5},
    )

    student = gateway.login({"username": "leaf.student", "password": "fictional-demo-only"})["token"]
    student_view = gateway.workspace(student)
    assert student_view["balance"] == 25
    draft = student_view["requests"][0]
    submitted = gateway.command(
        student,
        "request.transition",
        {"id": draft["id"], "version": draft["version"], "target": "submitted"},
    )

    instructor = gateway.login(
        {"username": "reed.instructor", "password": "fictional-demo-only"}
    )["token"]
    instructor_view = gateway.workspace(instructor)
    request = instructor_view["requests"][0]
    approved = gateway.command(
        instructor,
        "request.transition",
        {"id": request["id"], "version": request["version"], "target": "approved"},
    )
    applied = gateway.command(
        instructor,
        "request.transition",
        {"id": request["id"], "version": approved["version"], "target": "applied"},
    )
    assert submitted["version"] < approved["version"] < applied["version"]

    reopened = DemoGateway(seed=False)
    persisted = reopened.workspace(student)
    assert persisted["balance"] == 21
    assert any(
        row["id"] == draft["id"] and row["status"] == "applied"
        for row in persisted["requests"]
    )
    auditor = reopened.login(
        {"username": "mint.auditor", "password": "fictional-demo-only"}
    )["token"]
    events = reopened.workspace(auditor)["audit_events"]
    assert any(
        row["actor"] == instructor_view["account_id"]
        and row["action"] == "request.transition"
        and row["object"] == str(draft["id"])
        for row in events
    )
    audit = gateway.command(admin, "audit.verify", {})
    assert audit["valid"] is True
    assert audit["checked"] > 0


def test_sqlite_permission_change_takes_effect_without_restart(tmp_path, monkeypatch):
    """A role grant stored in SQLite changes the next workspace's capabilities."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", "fictional-demo-only")
    gateway = DemoGateway()
    student = gateway.login(
        {"username": "leaf.student", "password": "fictional-demo-only"}
    )["token"]
    assert "request.create" in gateway.workspace(student)["capabilities"]
    connection = connect_demo()
    store = SQLiteBusinessRepository(connection)
    try:
        store.revoke_permission("student", "request.create")
        assert "request.create" not in gateway.workspace(student)["capabilities"]
        store.grant_permission("student", "request.create")
    finally:
        connection.close()
    assert "request.create" in gateway.workspace(student)["capabilities"]


def test_offline_host_serves_threaded_routes(tmp_path, monkeypatch):
    """The demo gateway works from the host's worker threads, not only from the main thread."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", "fictional-demo-only")

    with TestClient(create_app(DemoGateway())) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["accounts_available"] is True
        assert health.json()["bootstrap_available"] is False

        login = client.post(
            "/api/login",
            json={"username": "pine.admin", "password": "fictional-demo-only"},
        )
        assert login.status_code == 200
        token = login.json()["token"]
        workspace = client.get(
            "/api/workspace", headers={"Authorization": f"Bearer {token}"}
        )
        assert workspace.status_code == 200
        assert workspace.json()["role"] == "administrator"
        assert len(workspace.json()["accounts"]) == 5
