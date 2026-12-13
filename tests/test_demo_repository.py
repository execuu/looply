"""Headless acceptance checks for the offline SQLite business repository."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

from data.demo_db import connect_demo, demo_database_path
from data.repositories import BusinessError
from data.sqlite_repository import SQLiteBusinessRepository
from scripts.seed_demo import DEMO_LOCAL_ACCOUNTS, seed_local

STUDENTS = (
    "demo-a",
    "demo-b",
    "demo-c",
    "demo-d",
    "demo-e",
    "demo-f",
    "demo-g",
    "demo-h",
    "demo-minimum",
    "fictional-19",
    "fictional-student",
    "fictional-a",
    "fictional-b",
    "rollback-demo",
)


@pytest.fixture
def demo_path(tmp_path, monkeypatch):
    """Point the demo helper at a disposable per-test database."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    return demo_database_path()


@pytest.fixture
def connection(demo_path):
    """Open one demo connection and close it after the test."""
    connection = connect_demo()
    yield connection
    connection.close()


@pytest.fixture
def repo(connection):
    """Bind a service actor and the fictional students used by the acceptance cases."""
    repository = SQLiteBusinessRepository(connection, "instructor-demo")
    for student in STUDENTS:
        repository.enroll_student(student)
    return repository


def credit(repo, student, amount):
    """Give the fictional student a verified collection at the one-to-one rate."""
    entry = repo.create_submission(student, amount)
    return repo.verify_submission(entry["id"], entry["version"], amount)


def offer(repo, *, title="Quiz 1", course="CS 3110", cost=4, stock=2):
    """Create a fictional incentive offering with a fixed quiz-point benefit."""
    return repo.create_incentive(title, course, cost, 2, stock)


def advance(repo, request, target):
    """Use the most recent receipt to advance a request one permitted step."""
    return repo.transition_request(request["id"], request["version"], target)


@pytest.mark.parametrize("value", [0, -1, 2.5, True, "3"])
def test_invalid_cost_rejected_before_database_access(value):
    """An invalid price cannot persist or require a live connection."""
    with pytest.raises(BusinessError, match="EcoPoint cost"):
        SQLiteBusinessRepository(None, "user").create_incentive("Quiz", "CCCS", value, 1, 1)


def test_repository_write_requires_service_actor():
    """Business writes need the signed-in actor resolved by the service."""
    with pytest.raises(BusinessError, match="service actor"):
        SQLiteBusinessRepository(None).create_submission("fake", 4)


def test_inspection_partial_rejection_retry_and_compensation(repo):
    """Inspection, duplicate attempts, rejection and compensation yield the expected ledger."""
    row = repo.create_submission("demo-a", 25)
    with pytest.raises(BusinessError):
        repo.verify_submission(row["id"], 1, 26)
    verified = repo.verify_submission(row["id"], 1, 20)
    for version in [row["version"], verified["version"]]:
        with pytest.raises(BusinessError):
            repo.verify_submission(row["id"], version, 20)
    assert repo.summary("demo-a") == {
        "balance": 20, "bottles": 20, "submissions": 1, "requests": 0,
    }
    restored = repo.undo(verified["undo_id"])
    assert [entry["amount"] for entry in repo.list_ledger("demo-a")] == [-20, 20]
    with pytest.raises(BusinessError, match="already undone"):
        repo.undo(verified["undo_id"])
    rejected = repo.verify_submission(row["id"], restored["version"], 0)
    assert repo.get_record("submission", rejected["id"])["status"] == "rejected"
    assert repo.summary("demo-a")["balance"] == 0


def test_collection_edit_archive_search_and_undo(repo):
    """A stale quantity edit fails, and an archived record can be restored exactly once."""
    row = repo.create_submission("fictional-19", 4)
    edited = repo.update_submission(row["id"], 1, 5)
    with pytest.raises(BusinessError, match="changed"):
        repo.update_submission(row["id"], 1, 9)
    deleted = repo.delete_submission(row["id"], edited["version"])
    assert repo.list_submissions("fictional-19") == []
    assert repo.list_changes("instructor-demo")[0]["undo_id"]
    repo.undo(deleted["undo_id"])
    assert [record["quantity"] for record in repo.list_submissions("fictional-19", "pending")] == [5]


def test_offer_archive_preserves_requests_and_snapshot(repo):
    """Catalog edits keep the original request's terms and require draft review before submission."""
    item = offer(repo)
    req = repo.create_request("demo-b", item["id"])
    edit = repo.update_incentive(item["id"], 1, "Updated", "CS 3110", 5, 3, 2)
    with pytest.raises(BusinessError, match="offering changed"):
        advance(repo, req, "submitted")
    refreshed = repo.update_request(req["id"], req["version"], item["id"])
    assert repo.get_record("request", refreshed["id"])["cost"] == 5
    archive = repo.delete_incentive(item["id"], edit["version"])
    assert not repo.list_incentives("Updated")
    assert repo.get_record("request", req["id"])["course"] == "CS 3110"
    repo.undo(archive["undo_id"])
    assert repo.list_incentives("Updated")[0]["id"] == item["id"]


def test_request_workflow_and_manual_application_undo(repo):
    """Reserve once, deny skipped steps, and require confirmation for an external correction."""
    credit(repo, "demo-c", 6)
    item = offer(repo)
    draft = repo.create_request("demo-c", item["id"])
    for invalid_target in [None, "approved"]:
        with pytest.raises(BusinessError, match="status change is unavailable"):
            advance(repo, draft, invalid_target)
    submitted = advance(repo, draft, "submitted")
    approved = advance(repo, submitted, "approved")
    applied = advance(repo, approved, "applied")
    assert repo.get_record("incentive", item["id"])["stock"] == 1
    assert repo.summary("demo-c")["balance"] == 2
    with pytest.raises(BusinessError, match="gradebook"):
        repo.undo(applied["undo_id"])
    repo.undo(applied["undo_id"], external_reversal_confirmed=True)
    assert repo.get_record("request", draft["id"])["status"] == "approved"
    assert len(repo.list_ledger("demo-c")) == 2


@pytest.mark.parametrize("target", ["cancelled", "rejected"])
def test_release_and_reestablish_reservation(repo, target):
    """A release refunds exactly once; undo reserves again only when funds and capacity allow."""
    credit(repo, "demo-d", 4)
    item = offer(repo, stock=1)
    draft = repo.create_request("demo-d", item["id"])
    queued = advance(repo, draft, "submitted")
    released = advance(repo, queued, target)
    with pytest.raises(BusinessError):
        advance(repo, queued, target)
    assert repo.summary("demo-d")["balance"] == 4
    assert repo.get_record("incentive", item["id"])["stock"] == 1
    new = repo.create_request("demo-d", item["id"])
    other = advance(repo, new, "submitted")
    with pytest.raises(BusinessError, match="available"):
        repo.undo(released["undo_id"])
    assert repo.get_record("request", draft["id"])["status"] == target
    advance(repo, other, "cancelled")
    repo.undo(released["undo_id"])
    assert repo.summary("demo-d")["balance"] == 0
    assert repo.get_record("request", draft["id"])["status"] == "submitted"


def test_insufficient_balance_rolls_back_stock_and_reversal(repo):
    """A failed reservation cannot leave capacity changed or a verified hand-in partially reversed."""
    earned = credit(repo, "demo-e", 2)
    item = offer(repo, cost=3, stock=1)
    draft = repo.create_request("demo-e", item["id"])
    with pytest.raises(BusinessError, match="Insufficient"):
        advance(repo, draft, "submitted")
    assert repo.get_record("incentive", item["id"])["stock"] == 1
    credit(repo, "demo-e", 1)
    advance(repo, draft, "submitted")
    with pytest.raises(BusinessError, match="Insufficient"):
        repo.undo(earned["undo_id"])
    assert repo.get_record("submission", earned["id"])["status"] == "verified"
    assert repo.summary("demo-e")["balance"] == 0


def test_optional_filters_intersect_and_empty_courses_return_nothing(repo):
    """Search and scope filters compose, including empty course assignments and literal wildcards."""
    a = offer(repo, title="Bonus 100%", course="CCCS 106")
    other = offer(repo, title="Quiz", course="CS 319")
    repo.create_request("demo-f", a["id"])
    repo.create_request("demo-g", other["id"])
    assert len(repo.list_incentives("%", courses=["CCCS 106"])) == 1
    assert not repo.list_incentives(courses=[])
    assert not repo.list_requests("demo-g", courses=["CCCS 106"])
    assert not repo.list_requests(instructor_id="different-instructor")
    assert repo.summary("demo-f", courses=["CCCS 106"])["requests"] == 1


def test_draft_edit_archive_and_undo(repo):
    """A draft can be switched and removed without affecting points or capacity."""
    a = offer(repo)
    b = offer(repo, title="Alternative")
    draft = repo.create_request("demo-h", a["id"])
    update = repo.update_request(draft["id"], 1, b["id"])
    removed = repo.delete_request(draft["id"], update["version"])
    assert not repo.list_requests("demo-h")
    repo.undo(removed["undo_id"])
    assert repo.list_requests("demo-h")[0]["title"] == "Alternative"
    assert not repo.list_ledger("demo-h")


@pytest.mark.parametrize("same_wallet", [True, False])
def test_concurrent_reservations_do_not_overspend_or_overbook(demo_path, repo, same_wallet):
    """BEGIN IMMEDIATE serializes two connections competing for funds or the last place."""
    marker = uuid4().hex[:12]
    students = [marker, marker if same_wallet else marker + "-two"]
    for student in set(students):
        repo.enroll_student(student)
        credit(repo, student, 4)
    first = offer(repo, title=marker, stock=1)
    second = offer(repo, title=marker + "-two", stock=1) if same_wallet else first
    drafts = [
        repo.create_request(student, item["id"])
        for student, item in zip(students, [first, second], strict=True)
    ]
    barrier = Barrier(2, timeout=10)

    def submit(request):
        """Start from two independent connections before competing for wallet or stock."""
        worker = connect_demo()
        try:
            database = SQLiteBusinessRepository(worker, marker)
            barrier.wait()
            try:
                advance(database, request, "submitted")
            except BusinessError:
                return False
            return True
        finally:
            worker.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        accepted = list(pool.map(submit, drafts))
    assert sorted(accepted) == [False, True]
    for student in students:
        assert repo.summary(student)["balance"] in {0, 4}
    states = [repo.get_record("request", draft["id"])["status"] for draft in drafts]
    assert sorted(states) == ["draft", "submitted"]


def test_offering_minimum_verified_bottles_checked_before_reservation(repo):
    """Meeting the price and meeting the instructor's bottle criterion are independent."""
    item = repo.create_incentive("Quiz", "CCCS 106", 2, 1, 1, minimum_bottles=5)
    credit(repo, "demo-minimum", 3)
    draft = repo.create_request("demo-minimum", item["id"])
    with pytest.raises(BusinessError, match="minimum verified"):
        advance(repo, draft, "submitted")
    assert repo.summary("demo-minimum")["balance"] == 3
    assert repo.get_record("incentive", item["id"])["stock"] == 1
    credit(repo, "demo-minimum", 2)
    advance(repo, draft, "submitted")
    assert repo.summary("demo-minimum")["balance"] == 3


def test_create_replays_original_receipt_with_normalized_offer_fields(repo):
    """Lost-response retries retain the original receipt even after the offer changes."""
    fields = {
        "title": "  Practice  ",
        "course": "  SE ",
        "cost": 4,
        "quiz_points": 1,
        "stock": 2,
    }
    key = str(uuid4())
    original = repo.create_once("incentive.create", key, fields)
    repo.update_incentive(original["id"], original["version"], "Different title", "SE", 5, 1, 1)
    equivalent = {**fields, "title": "Practice", "course": "SE", "minimum_bottles": 0}
    assert repo.create_once("incentive.create", key, equivalent) == original
    with pytest.raises(BusinessError, match="different details"):
        repo.create_once("incentive.create", key, {**fields, "cost": 6})
    assert len(repo.list_incentives("Different title", instructor_id=repo.actor_id)) == 1


def test_create_key_scope_includes_actor_operation_and_target_student(repo):
    """A key is private to its actor/command; reassigning a timed-out hand-in cannot duplicate it."""
    key = str(uuid4())
    values = {"quantity": 6}
    a = repo.create_once("submission.create", key, values, student_id="fictional-a")
    assert repo.create_once("submission.create", key, values, student_id="fictional-a") == a
    with pytest.raises(BusinessError, match="different details"):
        repo.create_once("submission.create", key, values, student_id="fictional-b")
    second_actor = SQLiteBusinessRepository(repo.connection, "fictional-collector")
    b = second_actor.create_once("submission.create", key, values, student_id="fictional-a")
    assert b["id"] != a["id"]
    item = offer(repo)
    draft = repo.create_once(
        "request.create", key, {"incentive_id": item["id"]}, student_id="fictional-a"
    )
    assert repo.get_record("request", draft["id"])["status"] == "draft"


@pytest.mark.parametrize("bad_key", [None, "not-a-uuid", 1234])
def test_invalid_create_keys_never_insert(repo, bad_key):
    """Only a well-formed form-generated UUID can claim a request receipt."""
    with pytest.raises(BusinessError, match="request ID"):
        repo.create_once(
            "submission.create", bad_key, {"quantity": 1}, student_id="invalid-key-demo"
        )
    assert repo.list_submissions("invalid-key-demo") == []


def test_outer_rollback_removes_resource_and_idempotency_receipt(repo):
    """A failed surrounding transaction leaves an identical retry free to complete."""
    form = {"quantity": 5}
    key = str(uuid4())
    repo.connection.execute("BEGIN IMMEDIATE")
    repo.create_once("submission.create", key, form, student_id="rollback-demo")
    repo.connection.rollback()
    assert not repo.list_submissions("rollback-demo")
    retry = repo.create_once("submission.create", key, form, student_id="rollback-demo")
    assert retry["id"] >= 1
    assert len(repo.list_submissions("rollback-demo")) == 1
    receipts = repo.connection.execute(
        "SELECT count(*) FROM create_receipts WHERE actor_id=?", (repo.actor_id,)
    ).fetchone()[0]
    assert receipts == 1


def test_unknown_student_cannot_receive_points_or_request_an_incentive(repo):
    """A missing student reference is rejected before the ledger or a request can change."""
    item = offer(repo)
    with pytest.raises(BusinessError, match="enrolled recycling student"):
        repo.create_submission("unknown-student", 5)
    with pytest.raises(BusinessError, match="enrolled recycling student"):
        repo.create_request("unknown-student", item["id"])
    assert repo.list_submissions("unknown-student") == []
    assert repo.list_requests("unknown-student") == []
    repo.enroll_student("known-student")
    repo.enroll_student("known-student")
    req = repo.create_request("known-student", item["id"])
    with pytest.raises(sqlite3.IntegrityError):
        repo.connection.execute(
            "UPDATE requests SET incentive_id = -1 WHERE id = ?", (req["id"],)
        )
    repo.delete_incentive(item["id"], item["version"])
    assert repo.get_record("request", req["id"])["incentive_id"] == item["id"]


@pytest.mark.parametrize(
    ("accepted", "outcome"), [(0, "rejected"), (5, "verified"), (6, "pending")]
)
def test_accepted_quantity_boundaries(repo, accepted, outcome):
    """Configuration accepts zero through five bottles and refuses an oversized input."""
    entry = repo.create_submission("demo-a", 5)
    if accepted > 5:
        with pytest.raises(BusinessError, match="accepted quantity"):
            repo.verify_submission(entry["id"], entry["version"], accepted)
    else:
        repo.verify_submission(entry["id"], entry["version"], accepted)
    row = repo.get_record("submission", entry["id"])
    assert row["status"] == outcome
    assert repo.summary("demo-a")["balance"] == (5 if accepted == 5 else 0)


def test_five_bottles_three_accepted_credited_once(repo):
    """Retrying a five-bottle hand-in and its verification yields exactly three credits."""
    key = str(uuid4())
    form = {"quantity": 5}
    record = repo.create_once("submission.create", key, form, student_id="demo-a")
    retry = repo.create_once("submission.create", key, form, student_id="demo-a")
    assert record == retry
    receipt = repo.verify_submission(record["id"], record["version"], 3)
    with pytest.raises(BusinessError):
        repo.verify_submission(record["id"], record["version"], 3)
    assert repo.summary("demo-a")["balance"] == 3
    assert len(repo.list_ledger("demo-a")) == 1
    repo.undo(receipt["undo_id"])
    assert repo.summary("demo-a")["balance"] == 0


def test_ten_credits_and_one_four_point_reservation(repo):
    """A duplicate submit or approval leaves a single four-point debit and six available."""
    credit(repo, "demo-c", 10)
    item = offer(repo, cost=4)
    draft = repo.create_request("demo-c", item["id"])
    submitted = advance(repo, draft, "submitted")
    with pytest.raises(BusinessError):
        advance(repo, draft, "submitted")
    assert repo.summary("demo-c")["balance"] == 6
    advance(repo, submitted, "approved")
    with pytest.raises(BusinessError):
        advance(repo, submitted, "approved")
    assert [entry["amount"] for entry in repo.list_ledger("demo-c")] == [-4, 10]


def test_account_role_session_and_audit_storage(connection, repo):
    """Storage persists accounts, role links, sessions and audit rows without auth decisions."""
    store = SQLiteBusinessRepository(connection)
    account = store.create_account("acct-leaf", "leaf.account", "Leaf Account", None)
    assert account["status"] == "pending"
    assert account["password_hash"] is None
    assert store.create_account("acct-fern", "fern.account", "Fern Account", None)["status"] == "pending"
    assert [row["account_id"] for row in store.list_accounts()] == ["acct-fern", "acct-leaf"]
    assert store.get_account_by_username("LEAF.ACCOUNT")["account_id"] == "acct-leaf"
    assert store.get_account_by_id("acct-leaf")["display_name"] == "Leaf Account"
    assert store.set_account_status("acct-leaf", "active")["status"] == "active"
    assert store.set_password_hash("acct-leaf", "pbkdf2_sha256$demo$hash")["password_hash"]
    with pytest.raises(BusinessError, match="Unknown account status"):
        store.set_account_status("acct-leaf", "locked")

    store.assign_role("acct-leaf", "Student")
    store.assign_role("acct-leaf", "Student")
    store.assign_role("acct-leaf", "Auditor")
    assert store.list_roles("acct-leaf") == ["Auditor", "Student"]
    store.revoke_role("acct-leaf", "Auditor")
    assert store.list_roles("acct-leaf") == ["Student"]
    store.grant_permission("Student", "submissions.read")
    assert store.list_permissions("Student") == ["submissions.read"]
    store.revoke_permission("Student", "submissions.read")
    assert store.list_permissions("Student") == []
    assert store.list_permissions("Missing") == []

    session = store.create_session("token-hash", "acct-leaf", "2026-12-31T23:59:59Z")
    assert session["revoked_at"] is None
    assert store.find_session("token-hash")["account_id"] == "acct-leaf"
    assert store.revoke_session("token-hash")["revoked_at"]
    assert store.find_session("token-hash")["revoked_at"]
    with pytest.raises(BusinessError, match="Unknown session"):
        store.revoke_session("missing-token")

    first = store.append_audit("pine.admin", "account.activate", "acct-leaf", "allowed")
    second = store.append_audit(
        "pine.admin", "login.denied", "acct-leaf", "denied",
        prev_hash="a" * 64, entry_hash="b" * 64,
    )
    assert second["id"] > first["id"]
    assert store.list_audit(1)[0]["id"] == second["id"]
    assert store.list_audit(2)[1]["action"] == "account.activate"
    assert repo.get_account_by_id("acct-leaf")["status"] == "active"


def test_local_seed_is_idempotent_and_stores_no_password(connection):
    """The --local seed creates fictional data twice without duplicates or secret material."""
    first = seed_local(connection)
    second = seed_local(connection)
    assert first["accounts"] == second["accounts"]
    assert {account[0] for account in DEMO_LOCAL_ACCOUNTS} == set(first["accounts"])
    store = SQLiteBusinessRepository(connection)
    accounts = store.list_accounts()
    assert len(accounts) == len(DEMO_LOCAL_ACCOUNTS)
    assert all(account["password_hash"] is None for account in accounts)
    assert store.summary("leaf.student") == {
        "balance": 20, "bottles": 20, "submissions": 1, "requests": 1,
    }
    assert len(store.list_incentives()) == 2
    assert len(store.list_requests()) == 2
    roles = {
        role for account in accounts for role in store.list_roles(account["account_id"])
    }
    assert roles == {"Student", "Checker", "Instructor", "Administrator", "Auditor"}
    assert len(store.list_permissions("student")) == 8
    assert len(store.list_permissions("administrator")) == 26


def test_local_seed_accepts_a_precomputed_password_hash(connection):
    """A caller may pass a hash computed elsewhere; the seed never stores a password."""
    seed_local(connection, password_hash="pbkdf2_sha256$demo$hash")
    store = SQLiteBusinessRepository(connection)
    assert all(
        account["password_hash"] == "pbkdf2_sha256$demo$hash"
        for account in store.list_accounts()
    )


def test_data_survives_close_and_reopen(demo_path):
    """The demo rows and ledger remain after the SQLite file is closed and opened again."""
    first = connect_demo()
    seed_local(first)
    first.close()
    second = connect_demo()
    try:
        store = SQLiteBusinessRepository(second)
        assert store.summary("leaf.student")["balance"] == 20
        assert store.get_account_by_username("leaf.student")["status"] == "active"
        assert len(store.list_incentives()) == 2
        assert len(store.list_requests()) == 2
        assert len(store.list_audit()) == 0
    finally:
        second.close()
