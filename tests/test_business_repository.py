"""Business acceptance checks against a disposable, dedicated local PostgreSQL database."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from data.repositories import BusinessError, BusinessRepository
from services.business import apply_business_command


@pytest.fixture
def dsn():
    """Restrict integration tests to the project's local test database."""
    value = os.environ.get("LOOPLY_TEST_DSN")
    if not value:
        pytest.skip("Set LOOPLY_TEST_DSN to a provisioned local PostgreSQL test database.")
    parsed = conninfo_to_dict(value)
    host = parsed.get("host", "")
    if (host not in {"localhost", "127.0.0.1", "::1"} and not host.startswith("/")) or (
        parsed.get("dbname") != "looply_test" or parsed.get("user") != "looply_app"
    ):
        pytest.fail("LOOPLY_TEST_DSN must target a local looply_test database as looply_app.")
    return value


@pytest.fixture
def repo(dsn):
    """Open a resettable transaction as the real, unprivileged application database login."""
    with psycopg.connect(dsn, autocommit=True) as conn, conn.transaction(force_rollback=True):
        repository = BusinessRepository(conn, "instructor-demo")
        for student in ("demo-a", "demo-b", "demo-c", "demo-d", "demo-e", "demo-f", "demo-g",
                        "demo-h", "demo-minimum", "fictional-19", "fictional-student", "fictional-a", "rollback-demo"):
            repository.enroll_student(student)
        yield repository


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
    """An invalid price cannot persist or trigger a database connection."""
    with pytest.raises(BusinessError, match="EcoPoint cost"):
        BusinessRepository(None, "user").create_incentive("Quiz", "CCCS", value, 1, 1)


def test_repository_write_requires_service_actor():
    """Business writes need the signed-in actor resolved by the service."""
    with pytest.raises(BusinessError, match="service actor"):
        BusinessRepository(None).create_submission("fake", 4)


def test_command_dispatch_uses_repository_methods():
    """The dispatcher resolves same-named methods so the offline repository can implement them."""

    class FakeRepository:
        def update_submission(self, id, version, quantity):
            return {"id": id, "version": version + 1, "undo_id": None, "quantity": quantity}

        def transition_request(self, id, version, target):
            return {"id": id, "version": version + 1, "undo_id": None, "target": target}

    repository = FakeRepository()
    assert apply_business_command(
        repository, "submission.update", {"id": 7, "version": 1, "quantity": 3}
    ) == {"id": 7, "version": 2, "undo_id": None, "quantity": 3}
    assert apply_business_command(
        repository, "request.transition", {"id": 9, "version": 2, "target": "approved"}
    ) == {"id": 9, "version": 3, "undo_id": None, "target": "approved"}

    with pytest.raises(BusinessError, match="Unknown business command"):
        apply_business_command(object(), "submission.update", {"id": 7, "version": 1, "quantity": 3})


def test_inspection_partial_rejection_retry_and_compensation(repo):
    """Inspection, duplicate attempts, rejection and compensation yield the expected ledger."""
    row = repo.create_submission("demo-a", 25)
    with pytest.raises(BusinessError):
        repo.verify_submission(row["id"], 1, 26)
    verified = repo.verify_submission(row["id"], 1, 20)
    for version in [row["version"], verified["version"]]:
        with pytest.raises(BusinessError):
            repo.verify_submission(row["id"], version, 20)
    assert repo.summary("demo-a") == {"balance": 20, "bottles": 20, "submissions": 1, "requests": 0}
    restored = repo.undo(verified["undo_id"])
    assert [e["amount"] for e in repo.list_ledger("demo-a")] == [-20, 20]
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
    assert repo.list_changes("instructor-demo")[0]["undo_id"].hex
    repo.undo(deleted["undo_id"])
    assert [r["quantity"] for r in repo.list_submissions("fictional-19", "pending")] == [5]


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
def test_concurrent_reservations_do_not_overspend_or_overbook(dsn, same_wallet):
    """Separate connections compete for one student's funds or the last place in an offer."""
    marker = uuid4().hex[:12]
    students = [marker, marker if same_wallet else marker + "-two"]
    with psycopg.connect(dsn, autocommit=True) as conn:
        db = BusinessRepository(conn, marker)
        for student in set(students):
            db.enroll_student(student)
            credit(db, student, 4)
        first = offer(db, title=marker, stock=1)
        second = offer(db, title=marker + "-two", stock=1) if same_wallet else first
        drafts = [
            db.create_request(stud, item["id"])
            for stud, item in zip(students, [first, second], strict=True)
        ]

    barrier = Barrier(2, timeout=10)

    def submit(request):
        """Start from two independent transactions before competing for wallet or stock."""
        with psycopg.connect(dsn, autocommit=True) as conn:
            db = BusinessRepository(conn, marker)
            barrier.wait()
            try:
                advance(db, request, "submitted")
            except BusinessError:
                return False
            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        accepted = list(pool.map(submit, drafts))
    assert sorted(accepted) == [False, True]
    with psycopg.connect(dsn, autocommit=True) as conn:
        db = BusinessRepository(conn)
        for student in students:
            assert db.summary(student)["balance"] in {0, 4}
        states = [db.get_record("request", draft["id"])["status"] for draft in drafts]
        assert sorted(states) == ["draft", "submitted"]


def test_offering_minimum_verified_bottles_checked_before_reservation(repo):
    """Meeting the price and meeting the instructor's bottle criterion are independent."""
    offer = repo.create_incentive("Quiz", "CCCS 106", 2, 1, 1, minimum_bottles=5)
    credit(repo, "demo-minimum", 3)
    draft = repo.create_request("demo-minimum", offer["id"])
    with pytest.raises(BusinessError, match="minimum verified"):
        advance(repo, draft, "submitted")
    assert repo.summary("demo-minimum")["balance"] == 3
    assert repo.get_record("incentive", offer["id"])["stock"] == 1
    credit(repo, "demo-minimum", 2)
    advance(repo, draft, "submitted")
    assert repo.summary("demo-minimum")["balance"] == 3


@pytest.mark.parametrize(
    ("operation", "fields", "message"),
    [
        ("submission.create", {"quantity": 2, "student_id": "other"}, "unexpected field"),
        ("request.create", {"incentive_id": 1, "actor_id": "other"}, "unexpected field"),
        ("incentive.create", {"owner": "other"}, "unexpected field"),
        (
            "submission.create",
            {"quantity": 2, "client_request_id": str(uuid4())},
            "service-selected student",
        ),
        ("submission.verify", {"id": 1, "accepted": 2}, "required form field"),
        (
            "change.undo",
            {"undo_id": "unused", "external_reversal_confirmed": "true"},
            "true or false",
        ),
        ("unregistered.command", {}, "Unknown business command"),
    ],
)
def test_command_form_ignores_no_overposted_identity_or_unknown_fields(operation, fields, message):
    """The business decoder refuses malformed forms before touching the repository."""
    with pytest.raises(BusinessError, match=message):
        apply_business_command(BusinessRepository(None, "service-actor"), operation, fields)


def test_command_flow_from_checker_to_instructor(repo):
    """Exercise actual form inputs over PostgreSQL after the gateway has resolved each actor."""
    checker = BusinessRepository(repo.connection, "fictional-checker")
    student = BusinessRepository(repo.connection, "fictional-student")
    instructor = BusinessRepository(repo.connection, "fictional-instructor")

    hand_in = apply_business_command(
        checker,
        "submission.create",
        {"quantity": 3, "client_request_id": str(uuid4())},
        student_id=student.actor_id,
    )
    apply_business_command(
        checker, "submission.verify", {"id": hand_in["id"], "version": 1, "accepted": 2}
    )
    assert checker.get_record("submission", hand_in["id"])["recorder_id"] == checker.actor_id
    item = apply_business_command(
        instructor,
        "incentive.create",
        {
            "client_request_id": str(uuid4()),
            "title": "Practice quiz",
            "course": "CCCS 106",
            "cost": 2,
            "quiz_points": 1,
            "stock": 1,
            "minimum_bottles": 2,
        },
    )
    form = {"incentive_id": item["id"], "client_request_id": str(uuid4())}
    draft = apply_business_command(student, "request.create", form, student_id=student.actor_id)
    archived = apply_business_command(student, "request.delete", {"id": draft["id"], "version": 1})
    restored = apply_business_command(student, "change.undo", {"undo_id": archived["undo_id"]})
    row = restored
    for actor, target in [
        (student, "submitted"),
        (instructor, "approved"),
        (instructor, "applied"),
    ]:
        row = apply_business_command(
            actor,
            "request.transition",
            {"id": row["id"], "version": row["version"], "target": target},
        )
    assert student.summary(student.actor_id)["balance"] == 0
    assert student.get_record("request", draft["id"])["status"] == "applied"
    assert instructor.get_record("incentive", item["id"])["stock"] == 0


def test_create_replays_original_receipt_with_normalized_offer_fields(repo):
    """Lost-response retries retain the original receipt even after the offer changes."""
    fields = {
        "client_request_id": str(uuid4()),
        "title": "  Practice  ",
        "course": "  SE ",
        "cost": 4,
        "quiz_points": 1,
        "stock": 2,
    }
    original = apply_business_command(repo, "incentive.create", fields)
    repo.update_incentive(original["id"], original["version"], "Different title", "SE", 5, 1, 1)
    equivalent = {**fields, "title": "Practice", "course": "SE", "minimum_bottles": 0}
    assert apply_business_command(repo, "incentive.create", equivalent) == original
    with pytest.raises(BusinessError, match="different details"):
        apply_business_command(repo, "incentive.create", {**fields, "cost": 6})
    assert len(repo.list_incentives("Different title", instructor_id=repo.actor_id)) == 1


def test_create_key_scope_includes_actor_operation_and_target_student(repo):
    """A key is private to its actor/command; reassigning a timed-out hand-in cannot duplicate it."""
    key = str(uuid4())
    values = {"client_request_id": key, "quantity": 6}
    a = apply_business_command(repo, "submission.create", values, student_id="fictional-a")
    assert apply_business_command(repo, "submission.create", values, student_id="fictional-a") == a
    with pytest.raises(BusinessError, match="different details"):
        apply_business_command(repo, "submission.create", values, student_id="fictional-b")
    second_actor = BusinessRepository(repo.connection, "fictional-collector")
    b = apply_business_command(second_actor, "submission.create", values, student_id="fictional-a")
    assert b["id"] != a["id"]
    # Another supported operation can independently use the same UUID.
    item = offer(repo)
    draft = apply_business_command(
        repo,
        "request.create",
        {"incentive_id": item["id"], "client_request_id": key},
        student_id="fictional-a",
    )
    assert repo.get_record("request", draft["id"])["status"] == "draft"


@pytest.mark.parametrize("bad_key", [None, "not-a-uuid", 1234])
def test_invalid_create_keys_never_insert(repo, bad_key):
    """Only a well-formed form-generated UUID can claim a request receipt."""
    with pytest.raises(BusinessError, match="request ID"):
        apply_business_command(
            repo,
            "submission.create",
            {"client_request_id": bad_key, "quantity": 1},
            student_id="invalid-key-demo",
        )
    assert repo.list_submissions("invalid-key-demo") == []


def test_outer_rollback_removes_resource_and_idempotency_receipt(repo):
    """A failed surrounding gateway transaction leaves an identical retry free to complete."""
    form = {"quantity": 5, "client_request_id": str(uuid4())}
    with repo.connection.transaction(force_rollback=True):
        lost = apply_business_command(repo, "submission.create", form, student_id="rollback-demo")
    assert not repo.list_submissions("rollback-demo")
    retry = apply_business_command(repo, "submission.create", form, student_id="rollback-demo")
    assert retry["id"] != lost["id"]
    assert len(repo.list_submissions("rollback-demo")) == 1


def test_concurrent_retried_draft_creation_commits_one_request(dsn):
    """Two independent connections racing the same draft return one persistent request and receipt."""
    actor = "retry-" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as conn:
        repo = BusinessRepository(conn, actor)
        repo.enroll_student(actor)
        item = offer(repo)
    form = {"client_request_id": str(uuid4()), "incentive_id": item["id"]}
    barrier = Barrier(2, timeout=10)

    def start(_):
        """Submit the same stable form key after both connections have opened."""
        with psycopg.connect(dsn, autocommit=True) as conn:
            repo = BusinessRepository(conn, actor)
            barrier.wait()
            return apply_business_command(repo, "request.create", form, student_id=actor)

    with ThreadPoolExecutor(max_workers=2) as pool:
        r1, r2 = pool.map(start, range(2))
    assert r1 == r2
    with psycopg.connect(dsn, autocommit=True) as conn:
        repo = BusinessRepository(conn, actor)
        assert [row["id"] for row in repo.list_requests(actor)] == [r1["id"]]
        assert (
            conn.execute(
                "SELECT count(*) FROM looply.create_receipts WHERE actor_id=%s", (actor,)
            ).fetchone()[0]
            == 1
        )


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
    with pytest.raises(psycopg.errors.ForeignKeyViolation), repo.connection.transaction():
        repo.connection.execute(
            "UPDATE looply.requests SET incentive_id = -1 WHERE id = %s", (req["id"],)
        )
    repo.delete_incentive(item["id"], item["version"])
    assert repo.get_record("request", req["id"])["incentive_id"] == item["id"]


@pytest.mark.parametrize(("accepted", "outcome"), [(0, "rejected"), (5, "verified"), (6, "pending")])
def test_accepted_quantity_boundaries(repo, accepted, outcome):
    """Configuration accepts zero through five bottles and leaves an oversized input pending."""
    entry = repo.create_submission("demo-a", 5)
    fields = {"id": entry["id"], "version": entry["version"], "accepted": accepted}
    if accepted > 5:
        with pytest.raises(BusinessError, match="accepted quantity"):
            apply_business_command(repo, "submission.verify", fields)
    else:
        apply_business_command(repo, "submission.verify", fields)
    row = repo.get_record("submission", entry["id"])
    assert row["status"] == outcome
    assert repo.summary("demo-a")["balance"] == (5 if accepted == 5 else 0)


def test_five_bottles_three_accepted_credited_once(repo):
    """Retrying a five-bottle hand-in and its verification yields exactly three credits."""
    form = {"quantity": 5, "client_request_id": str(uuid4())}
    record = apply_business_command(repo, "submission.create", form, student_id="demo-a")
    retry = apply_business_command(repo, "submission.create", form, student_id="demo-a")
    assert record == retry
    verification = {"id": record["id"], "version": record["version"], "accepted": 3}
    receipt = apply_business_command(repo, "submission.verify", verification)
    with pytest.raises(BusinessError):
        apply_business_command(repo, "submission.verify", verification)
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
    assert [row["amount"] for row in repo.list_ledger("demo-c")] == [-4, 10]


def test_business_seed_retries_without_duplicate_bottles_or_offers(repo):
    """The SQL catalog and Python hand-in fixtures work after identity provisioning."""
    from scripts.seed_demo import DEMO_PROFILES, populate_business_rows

    ids = {name: "fixture-" + name for name, _, _ in DEMO_PROFILES}
    for _ in range(2):
        populate_business_rows(repo.connection, ids)
    assert repo.summary(ids["leaf.student"])["balance"] == 20
    assert len(repo.list_submissions(ids["leaf.student"])) == 1
    assert len(repo.list_incentives(instructor_id=ids["reed.instructor"])) == 1
