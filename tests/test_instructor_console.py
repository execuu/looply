"""Headless checks for the instructor decision console state."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from viewmodels.instructor import NO_AGE, InstructorConsole
from viewmodels.workspace import ClientError


def stamp(**elapsed):
    """Build one host-style timestamp relative to the test run."""
    return (datetime.now(UTC) - timedelta(**elapsed)).isoformat()


def request_row(identifier, *, status="submitted", course="CS 106", cost=4, **extra):
    """Build a scoped request row with the fields the console reads."""
    row = {
        "id": identifier,
        "title": f"Request {identifier}",
        "course": course,
        "student_id": f"student-{identifier}",
        "student_name": f"Fictional Student {identifier}",
        "status": status,
        "cost": cost,
        "version": identifier + 1,
        "created_at": stamp(days=identifier, hours=1),
    }
    row.update(extra)
    return row


def fixture_rows():
    """Return a queue spanning the decision statuses, oldest first."""
    return [
        request_row(
            1,
            status="submitted",
            course="CS 106",
            cost=4,
            title="Quiz review",
            created_at=stamp(days=2, hours=1),
            allowed_targets=["approved", "rejected", "cancelled"],
        ),
        request_row(
            2,
            status="approved",
            course="CS 106",
            cost=6,
            title="Lab credit",
            created_at=stamp(days=1, hours=1),
            allowed_targets=["applied"],
        ),
        request_row(
            3,
            status="applied",
            course="CS 106",
            cost=2,
            title="Poster credit",
            created_at=stamp(hours=3),
            allowed_targets=[],
        ),
        request_row(
            4,
            status="rejected",
            course="CS 3110",
            cost=5,
            title="Field trip",
            created_at=stamp(minutes=30),
            allowed_targets=[],
        ),
        request_row(
            5,
            status="submitted",
            course="CS 3110",
            cost=3,
            title="Exam review",
            created_at=stamp(days=5, hours=1),
            allowed_targets=["approved", "rejected"],
        ),
    ]


class FakeWorkspace:
    """Stand in for the shared workspace without Flet or a network client."""

    def __init__(self, requests=None, undo_operations=None, *, signed_in=True, capabilities=None):
        self.signed_in = signed_in
        self.capabilities = (
            {"request.transition", "change.undo"} if capabilities is None else capabilities
        )
        self.snapshot = {
            "requests": list(requests or []),
            "undo_operations": list(undo_operations or []),
        }
        self.calls = []

    async def execute(self, operation, fields):
        self.calls.append((operation, fields))
        return {"saved": True}


def console_for(rows=None, changes=None, **options):
    workspace = FakeWorkspace(rows if rows is not None else fixture_rows(), changes, **options)
    return workspace, InstructorConsole(workspace)


def test_metrics_count_decisions_and_reserved_points():
    _, console = console_for()
    assert console.metrics() == {
        "pending": 2,
        "approved": 1,
        "applied": 1,
        "rejected": 1,
        "reserved_points": 7,
        "oldest_pending": "5 days",
    }


def test_metrics_handle_an_empty_or_unusual_queue():
    _, empty = console_for([])
    assert empty.metrics() == {
        "pending": 0,
        "approved": 0,
        "applied": 0,
        "rejected": 0,
        "reserved_points": 0,
        "oldest_pending": NO_AGE,
    }

    _, console = console_for(
        [
            request_row(6, status="submitted", cost=None, created_at=stamp(days=1)),
            request_row(7, status="cancelled", created_at=stamp(days=9)),
        ]
    )
    metrics = console.metrics()
    assert metrics["pending"] == 1
    assert metrics["reserved_points"] == 0
    assert metrics["rejected"] == 0


def test_status_course_and_search_filters_stay_independent():
    workspace, console = console_for()
    workspace.prefs = {"filter": "Draft", "order": "Newest first"}

    assert [row["id"] for row in console.rows()] == [5, 1, 2, 3, 4]
    assert [row["id"] for row in console.rows(status="Submitted")] == [5, 1]
    assert [row["id"] for row in console.rows(status="submitted")] == [5, 1]
    assert [row["id"] for row in console.rows(course="cs 3110")] == [5, 4]
    assert [row["id"] for row in console.rows(search="QUIZ")] == [1]
    assert [row["id"] for row in console.rows(search="  lab  ")] == [2]
    assert [row["id"] for row in console.rows(status="Submitted", course="CS 106")] == [1]
    assert console.rows(status="Cancelled") == []
    assert console.rows(search="no such request") == []


def test_courses_lists_only_scoped_course_names():
    _, console = console_for()
    assert console.courses() == ["CS 106", "CS 3110"]


def test_rows_never_invent_cross_instructor_records():
    workspace, console = console_for([request_row(1, course="CS 106")])
    workspace.snapshot["offers"] = [{"id": 99, "title": "Outside offer", "course": "CS 999"}]
    assert [row["id"] for row in console.rows()] == [1]
    assert console.courses() == ["CS 106"]


def test_can_decide_offers_only_allowed_targets():
    workspace, console = console_for()
    submitted, approved = workspace.snapshot["requests"][:2]

    assert console.can_decide(submitted, "approved")
    assert console.can_decide(submitted, "rejected")
    assert not console.can_decide(submitted, "applied")
    assert not console.can_decide(submitted, "submitted")
    assert console.can_decide(approved, "applied")
    assert not console.can_decide(approved, "approved")

    narrow = request_row(6, status="submitted", allowed_targets=["approved"])
    assert console.can_decide(narrow, "approved")
    assert not console.can_decide(narrow, "rejected")

    refused = request_row(7, status="submitted", allowed_actions=["request.update"])
    assert not console.can_decide(refused, "approved")
    assert not console.can_decide({}, "approved")


def test_can_decide_requires_a_session_and_the_transition_capability():
    workspace, console = console_for()
    row = workspace.snapshot["requests"][0]
    assert console.can_decide(row, "approved")

    workspace.capabilities = set()
    assert not console.can_decide(row, "approved")

    workspace.capabilities = {"request.transition"}
    workspace.signed_in = False
    assert not console.can_decide(row, "approved")


def test_invalid_target_raises_friendly_error_without_a_host_call():
    workspace, console = console_for()
    submitted = workspace.snapshot["requests"][0]
    with pytest.raises(ClientError, match="unavailable"):
        asyncio.run(console.decide(submitted, "applied"))
    assert workspace.calls == []

    narrow = request_row(6, status="submitted", allowed_targets=["approved"])
    with pytest.raises(ClientError, match="unavailable"):
        asyncio.run(console.decide(narrow, "rejected"))
    assert workspace.calls == []


@pytest.mark.parametrize(
    ("index", "target"),
    [(0, "approved"), (0, "rejected"), (1, "applied")],
)
def test_approve_reject_and_apply_send_the_versioned_payload(index, target):
    workspace, console = console_for()
    row = workspace.snapshot["requests"][index]
    asyncio.run(console.decide(row, target))
    assert workspace.calls == [
        (
            "request.transition",
            {
                "id": row["id"],
                "version": row["version"],
                "current_status": row["status"],
                "target": target,
            },
        )
    ]


def test_undo_sends_change_undo_with_the_external_confirmation_flag():
    change = {"id": "undo-1", "kind": "request", "label": "Status change"}
    workspace, console = console_for([], [change])
    asyncio.run(console.undo(change))
    assert workspace.calls == [
        ("change.undo", {"undo_id": "undo-1", "external_reversal_confirmed": False})
    ]


def test_undo_requires_explicit_external_reversal_confirmation():
    change = {
        "id": "undo-2",
        "kind": "request",
        "requires_external_reversal": True,
    }
    workspace, console = console_for([], [change])
    with pytest.raises(ClientError, match="external"):
        asyncio.run(console.undo(change))
    assert workspace.calls == []

    asyncio.run(console.undo(change, confirmed=True))
    assert workspace.calls == [
        ("change.undo", {"undo_id": "undo-2", "external_reversal_confirmed": True})
    ]


def test_undo_accepts_the_snapshot_undo_id_field():
    change = {"undo_id": "undo-3", "kind": "request"}
    workspace, console = console_for([], [change])
    asyncio.run(console.undo(change))
    assert workspace.calls == [
        ("change.undo", {"undo_id": "undo-3", "external_reversal_confirmed": False})
    ]


def test_undo_requires_the_capability_and_a_recorded_identifier():
    workspace, console = console_for([], [{"kind": "request"}], capabilities=set())
    with pytest.raises(ClientError, match="unavailable"):
        asyncio.run(console.undo({"id": "undo-4"}))
    assert workspace.calls == []

    workspace.capabilities = {"change.undo"}
    with pytest.raises(ClientError, match="Select"):
        asyncio.run(console.undo({"kind": "request"}))
    assert workspace.calls == []


def test_age_is_human_readable_and_absent_timestamps_are_blank():
    _, console = console_for()
    assert console.age({"created_at": stamp(days=2, hours=1)}) == "2 days"
    assert console.age({"created_at": stamp(hours=2)}) == "2 hours"
    assert console.age({"created_at": stamp(minutes=1)}) == "1 minute"
    assert console.age({"created_at": "not a timestamp"}) == ""
    assert console.age({}) == ""

