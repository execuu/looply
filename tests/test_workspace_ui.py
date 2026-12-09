"""Headless checks for the client, business presentation, and responsive view tree."""

import asyncio
import json
from types import SimpleNamespace
from uuid import UUID

import httpx
import pytest

from services.client import ClientError, LooplyClient, clean_url
from viewmodels.workspace import SECTIONS, Workspace, command_payload
from views.shell import Shell


def client(handler):
    """Build a native client with an isolated in-process HTTP transport."""
    return LooplyClient("https://test.example", httpx.MockTransport(handler))


@pytest.mark.parametrize(
    "address",
    [
        "http://test.example",
        "ftp://test.example",
        "https://user:pass@test.example",
        "https://test.example?token=1",
        "https://test.example/path",
        "https://test.example:99999",
        "https://test.example:0",
    ],
)
def test_rejects_unsafe_origin(address):
    with pytest.raises(ClientError):
        clean_url(address)


def test_uses_validated_https_origin():
    assert clean_url("  https://test.example:9000/ ") == "https://test.example:9000"
    assert clean_url(" ") == ""


@pytest.mark.parametrize(("response", "expected"), [
    (httpx.Response(403, text="<html>access error</html>"), "Your account cannot"),
    (httpx.Response(409, json={"detail": "The selected offer was updated."}), "selected offer"),
    (httpx.Response(500, json={"error": "internal\ntrace"}), "could not complete"),
    (httpx.Response(200, content=b"invalid-json"), "unreadable response"),
    (httpx.Response(200, json=[]), "unexpected response"),
])
def test_service_translates_malformed_and_error_responses(response, expected):
    api = client(lambda _: response)
    with pytest.raises(ClientError, match=expected):
        asyncio.run(api.send("GET", "/api/workspace"))


def test_missing_server_and_empty_success():
    with pytest.raises(ClientError, match="server address"):
        asyncio.run(LooplyClient().send("GET", "/api/health"))
    with pytest.raises(ClientError, match="server address"):
        LooplyClient().configure("", "example")
    assert asyncio.run(client(lambda _: httpx.Response(204)).send("POST", "/api/logout")) == {}


@pytest.mark.parametrize("invalid", ["", "4.5", "-1", "0000000001", "NaN"])
def test_estimate_rejects_invalid_counts(invalid):
    vm = Workspace(LooplyClient())
    with pytest.raises(ClientError):
        vm.estimate(invalid)
    assert vm.last_estimate is None


def test_estimate_is_local_and_does_not_credit_balance():
    vm = Workspace(LooplyClient())
    listeners = []
    for view in ["overview", "collections", "incentives"]:
        vm.subscribe(lambda view=view: listeners.append(view))
    assert vm.estimate("25") == 25
    assert listeners == ["overview", "collections", "incentives"]
    assert vm.summary["EcoPoint balance"] == 0


def test_verification_validates_count_against_submission():
    with pytest.raises(ClientError, match="exceed"):
        command_payload("submission.verify", {"declared_quantity": 2, "accepted": 3})
    assert command_payload("submission.verify", {"declared_quantity": 2, "accepted": "0"}) == {
        "accepted": 0
    }


def test_request_transition_rejects_status_jump():
    with pytest.raises(ClientError, match="unavailable"):
        command_payload("request.transition", {"current_status": "draft", "target": "applied"})
    assert command_payload(
        "request.transition", {"current_status": "submitted", "target": "approved"}
    ) == {"target": "approved"}


def test_offer_fields_trim_and_normalize():
    result = command_payload(
        "incentive.create",
        {
            "title": " Quiz review ",
            "course": " CS ",
            "cost": "9",
            "stock": "0",
            "quiz_points": "2",
            "minimum_bottles": "0",
        },
    )
    assert result == {
        "title": "Quiz review",
        "course": "CS",
        "cost": 9,
        "stock": 0,
        "quiz_points": 2,
        "minimum_bottles": 0,
    }
    with pytest.raises(ClientError, match="course"):
        command_payload("incentive.update", {"course": "  "})


def test_native_preference_change_clears_private_records():
    vm = Workspace(LooplyClient("https://old.example"))
    vm.credential = "fixture"
    vm.snapshot = {"requests": [{"id": 1}]}
    vm.set_preferences("Dark", "Oldest first", "Draft", "https://new.example")
    assert (vm.client.base_url, vm.prefs["theme"], vm.signed_in, vm.snapshot) == (
        "https://new.example",
        "Dark",
        False,
        {},
    )


def test_web_origin_is_immutable_from_user_input():
    vm = Workspace(LooplyClient("https://team.example"), fixed_origin=True)
    vm.set_preferences("Dark", "Newest first", "All", "https://elsewhere.example")
    assert vm.client.base_url == vm.prefs["server"] == "https://team.example"


def test_search_and_status_filters_only_affect_relevant_rows():
    vm = Workspace(LooplyClient())
    vm.snapshot = {
        "requests": [
            {"id": 1, "status": "draft", "title": "Quiz"},
            {"id": 3, "status": "submitted", "title": "Quiz"},
        ],
        "offers": [{"id": 10, "title": "Quiz"}, {"id": 2, "title": "Course credit"}],
    }
    vm.set_preferences("Light", "Oldest first", "Draft", "")
    assert [r["id"] for r in vm.rows("requests", "QUIZ")] == [1]
    assert [r["id"] for r in vm.rows("offers")] == [2, 10]
    assert vm.summary["Pending requests"] == 1


def test_service_command_refreshes_all_observers_and_exposes_undo():
    operations = []

    def handler(r):
        operations.append((r.url.path, r.headers.get("authorization")))
        if r.url.path == "/api/login":
            return httpx.Response(200, json={"token": "fixture"})
        if r.url.path == "/api/workspace":
            return httpx.Response(200, json={"offers": [{"id": 1, "title": "Quiz"}]})
        assert json.loads(r.content) == {"quantity": 4}
        return httpx.Response(200, json={"id": 4, "undo_id": "change-7"})

    vm = Workspace(client(handler))
    events = []
    vm.subscribe(lambda: events.append(vm.rows("offers")))

    async def scenario():
        await vm.login(" s ", "synthetic")
        await vm.execute("submission.create", {"quantity": "4"})

    asyncio.run(scenario())
    assert len(events) == 2
    assert operations == [
        ("/api/login", None),
        ("/api/workspace", "Bearer fixture"),
        ("/api/commands/submission.create", "Bearer fixture"),
        ("/api/workspace", "Bearer fixture"),
    ]
    assert vm.undo_operations[0]["id"] == "change-7"


def test_bad_login_workspace_rolls_back_private_state():
    def handler(r):
        return (
            httpx.Response(200, json={"token": "fiction"})
            if r.url.path == "/api/login"
            else httpx.Response(403)
        )

    vm = Workspace(client(handler))
    with pytest.raises(ClientError):
        asyncio.run(vm.login("student", "synthetic"))
    assert not vm.signed_in
    assert vm.snapshot == {}


def test_logout_discards_session_even_when_host_is_unreachable():
    def handler(r):
        raise httpx.ConnectError("offline", request=r)

    vm = Workspace(client(handler))
    vm.credential, vm.snapshot = "test", {"student_name": "Sam"}
    with pytest.raises(ClientError):
        asyncio.run(vm.logout())
    assert not vm.signed_in
    assert vm.snapshot == {}


@pytest.mark.parametrize("width", [360, 1280])
def test_responsive_screen_tree_accepts_visitor_and_authorized_snapshots(width):
    page = SimpleNamespace(
        width=width,
        update=lambda: None,
        add=lambda _: None,
        run_task=lambda _: SimpleNamespace(cancel=lambda: None),
    )
    vm = Workspace(LooplyClient())
    shell = Shell(page, vm, None)
    shell.start()
    assert shell.wide == (width == 1280)
    for section in SECTIONS:
        vm.navigate(section)
        assert shell.slots[section].content is not None
    vm.credential = "synthetic"
    vm.snapshot = {
        "student_name": "Fictional Student",
        "balance": 22,
        "bottles": 22,
        "offers": [{"id": 1, "title": "Quiz", "course": "CS", "cost": 5, "stock": 2, "version": 1}],
        "requests": [{"id": 2, "incentive_id": 1, "status": "draft", "version": 1}],
        "submissions": [{"id": 3, "quantity": 5, "accepted": 0, "status": "pending", "version": 1}],
        "capabilities": [
            "submission.create",
            "submission.update",
            "submission.verify",
            "submission.delete",
            "incentive.create",
            "incentive.update",
            "incentive.delete",
            "request.create",
            "request.update",
            "request.delete",
            "request.transition",
            "change.undo",
        ],
        "undo_operations": [{"id": "fixture", "label": "Status change"}],
    }
    for section in SECTIONS:
        vm.navigate(section)
        assert shell.slots[section].content is not None


def test_signout_discards_an_inflight_workspace_response():
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()

        async def handler(request):
            if request.url.path == "/api/logout":
                return httpx.Response(204)
            started.set()
            await release.wait()
            return httpx.Response(200, json={"student_name": "Previous account"})

        vm = Workspace(client(handler))
        vm.credential = "private"
        pending = asyncio.create_task(vm.sync(quiet=True))
        await started.wait()
        await vm.logout()
        release.set()
        await pending
        assert not vm.signed_in and not vm.snapshot

    asyncio.run(scenario())


def test_newer_workspace_response_wins_over_late_poll():
    async def scenario():
        started, release = asyncio.Event(), asyncio.Event()
        calls = 0

        async def handler(_):
            nonlocal calls
            calls += 1
            if calls == 1:
                started.set()
                await release.wait()
                return httpx.Response(200, json={"balance": 10})
            return httpx.Response(200, json={"balance": 20})

        vm = Workspace(client(handler))
        vm.credential = "fixture"
        old_read = asyncio.create_task(vm.sync(quiet=True))
        await started.wait()
        await vm.sync()
        release.set()
        await old_read
        assert vm.summary["EcoPoint balance"] == 20

    asyncio.run(scenario())


def test_periodic_refresh_publishes_only_changed_authorized_records():
    state = {"balance": 3}
    vm = Workspace(client(lambda _: httpx.Response(200, json=state)))
    vm.credential = "fixture"
    balances = []
    vm.subscribe(lambda: balances.append(vm.summary["EcoPoint balance"]))

    async def scenario():
        await vm.sync(quiet=True)
        await vm.sync(quiet=True)
        state["balance"] = 12
        await vm.sync(quiet=True)

    asyncio.run(scenario())
    assert balances == [3, 12]


def test_checker_form_shows_only_eligible_students_and_sends_selected_target():
    posted = []
    students = [{"id": "fictional-001", "display_name": "Casey Sample"}]
    workspace = {"eligible_students": students, "capabilities": ["submission.create"]}

    def handler(r):
        if r.url.path == "/api/workspace":
            return httpx.Response(200, json=workspace)
        posted.append(json.loads(r.content))
        return httpx.Response(200, json={"id": 1, "version": 1})

    vm = Workspace(client(handler))
    vm.credential, vm.snapshot = "fixture", workspace
    page = SimpleNamespace(width=360, update=lambda: None)
    shell = Shell(page, vm, None)
    captured = []
    shell.dialog = lambda heading, controls, submit, label: captured.extend([controls, submit])
    section = shell.records.collections()
    opener = next(c for c in section.controls if getattr(c, "content", None) == "Record a hand-in")
    opener.on_click(None)
    controls, submit = captured
    assert controls[0].options[0].key == "fictional-001"
    controls[1].value = "6"
    with pytest.raises(ClientError, match="Select the student"):
        asyncio.run(submit())
    controls[0].value = "fictional-001"
    asyncio.run(submit())
    assert len(posted) == 1
    assert UUID(posted[0].pop("client_request_id")).version == 4
    assert posted == [{"student_id": "fictional-001", "quantity": 6}]


def test_staff_sections_follow_server_read_capabilities_and_clear_on_logout():
    vm = Workspace(LooplyClient())
    assert "Audit" not in vm.visible_sections and "Accounts" not in vm.visible_sections
    vm.credential, vm.snapshot = "fixture", {"capabilities": ["account.read", "audit.read"]}
    assert vm.visible_sections[-2:] == ["Accounts", "Audit"]
    vm.navigate("Audit")
    vm.audit_result = {"valid": True, "checked": 4}
    vm.clear_session()
    assert vm.section == "Overview" and vm.audit_result is None


def test_bootstrap_only_opens_after_explicit_server_signal():
    posted = []

    def handler(r):
        if r.url.path == "/api/health":
            return httpx.Response(
                200, json={"bootstrap_available": not posted, "accounts_available": True}
            )
        assert r.url.path == "/api/bootstrap"
        posted.append(json.loads(r.content))
        return httpx.Response(201, json={})

    vm = Workspace(client(handler))

    async def scenario():
        with pytest.raises(ClientError, match="not offering"):
            await vm.bootstrap("Admin", "demo", "fictional")
        await vm.check_host()
        await vm.bootstrap("Admin", "demo", "fictional")
        assert vm.health["bootstrap_available"] is False

    asyncio.run(scenario())
    assert posted == [{"display_name": "Admin", "username": "demo", "password": "fictional"}]


def test_audit_displays_actual_host_result_for_both_chain_outcomes():
    state = {"valid": False, "checked": 7}

    def handler(r):
        if r.url.path == "/api/workspace":
            return httpx.Response(200, json={"capabilities": ["audit.read", "audit.verify"]})
        assert r.url.path == "/api/commands/audit.verify"
        return httpx.Response(200, json=state)

    vm = Workspace(client(handler))
    vm.credential = "fixture"

    async def scenario():
        await vm.verify_audit()
        assert vm.audit_result == {"valid": False, "checked": 7}
        state.update(valid=True)
        await vm.verify_audit()
        assert vm.audit_result == {"valid": True, "checked": 7}

    asyncio.run(scenario())


@pytest.mark.parametrize(
    ("operation", "fields"),
    [
        ("submission.create", {"quantity": 2}),
        ("incentive.create", {"title": "Course review"}),
        ("request.create", {"incentive_id": 5}),
    ],
)
def test_create_retry_keeps_id_and_new_form_gets_new_intent(operation, fields):
    attempts = []

    def handler(r):
        if r.url.path == "/api/workspace":
            return httpx.Response(200, json={})
        body = json.loads(r.content)
        attempts.append(body["client_request_id"])
        if len(attempts) == 1:
            raise httpx.ReadTimeout("Acknowledgement lost", request=r)
        return httpx.Response(200, json={"id": 1, "version": 1})

    vm = Workspace(client(handler))
    form = vm.form_command(operation)

    async def scenario():
        with pytest.raises(ClientError, match="unchanged"):
            await form(fields)
        with pytest.raises(ClientError, match="may already be saved"):
            await form({**fields, "title": "Changed entry"})
        await form(fields)
        await vm.form_command(operation)(fields)

    asyncio.run(scenario())
    assert attempts[0] == attempts[1] and attempts[2] != attempts[1]
    assert all(UUID(i).version == 4 for i in attempts)


def test_confirmed_write_with_lost_refresh_is_not_presented_for_retry():
    def handler(r):
        if r.url.path == "/api/workspace":
            raise httpx.ConnectError("offline", request=r)
        return httpx.Response(200, json={"id": 1, "version": 1})

    vm = Workspace(client(handler))
    ui = Shell(SimpleNamespace(width=360, update=lambda: None), vm, None)
    command = vm.form_command("request.create")
    assert asyncio.run(ui.perform(lambda: command({"incentive_id": 1}), "Updated"))
    assert "server saved" in ui.feedback.value.lower()


def test_admin_sensitive_commands_use_server_options_and_reauthentication():
    sent = []
    roles = ["student", "auditor"]
    account = {
        "id": "s1",
        "version": 3,
        "display_name": "Fictional User",
        "role": "student",
        "status": "inactive",
    }
    operations = [
        "account.create",
        "account.reactivate",
        "account.revoke_role",
        "account.reset_password",
        "account.assign_role",
    ]
    snapshot = {
        "accounts": [account],
        "assignable_roles": roles,
        "capabilities": ["account.read", *operations],
    }

    def handler(r):
        if r.url.path == "/api/workspace":
            return httpx.Response(200, json=snapshot)
        sent.append((r.url.path.rsplit("/", 1)[-1], json.loads(r.content)))
        return httpx.Response(200, json={})

    vm = Workspace(client(handler))
    vm.snapshot, vm.credential = snapshot, "fixture"
    ui = Shell(SimpleNamespace(width=1280, update=lambda: None), vm, None)

    def dialog(heading, controls, submit, label):
        for item in controls:
            if hasattr(item, "label") and item.label == "Role":
                item.value = "student"
            elif hasattr(item, "label"):
                item.value = "synthetic"
        asyncio.run(submit())

    ui.dialog = dialog
    for op in operations:
        ui.administration._account_form(op, op, None if op == "account.create" else account)(None)
    assert [op for op, _ in sent] == operations
    assert all(body["reauth_password"] == "synthetic" for _, body in sent)
    assert sent[3][1]["new_password"] == "synthetic"
    assert sent[2][1]["role"] == "student"


def test_classroom_ca_stays_with_its_origin(tmp_path):
    import subprocess

    key, path = tmp_path / "test.key", tmp_path / "public.crt"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
         "-subj", "/CN=Test Classroom", "-addext", "basicConstraints=critical,CA:TRUE",
         "-keyout", str(key), "-out", str(path)], check=True, capture_output=True,
    )
    pem = path.read_text()
    vm = Workspace(LooplyClient("https://school.example"))
    vm.set_preferences("Light", "Newest first", "All", "https://school.example",
                       ca_pem=pem, ca_for="https://school.example")
    assert vm.client.ca_origin == "https://school.example"
    vm.set_preferences("Light", "Newest first", "All", "https://elsewhere.example")
    assert not vm.client.ca_pem
    with pytest.raises(ClientError):
        vm.client.configure("https://elsewhere.example", "not a public certificate")
