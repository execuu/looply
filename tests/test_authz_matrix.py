"""Check every role against every capability and the row-level transition rules."""

import pytest

from security import rbac

OPERATIONS = {
    "submission.read",
    "submission.create",
    "submission.update",
    "submission.verify",
    "submission.delete",
    "student.read",
    "incentive.read",
    "incentive.create",
    "incentive.update",
    "incentive.delete",
    "request.read",
    "request.create",
    "request.update",
    "request.delete",
    "request.transition",
    "change.undo",
    "account.read",
    "account.create",
    "account.approve",
    "account.deactivate",
    "account.reactivate",
    "account.assign_role",
    "account.revoke_role",
    "account.reset_password",
    "audit.read",
    "audit.verify",
}

EXPECTED = {
    "student": {
        "submission.read",
        "incentive.read",
        "request.read",
        "request.create",
        "request.update",
        "request.delete",
        "request.transition",
        "change.undo",
    },
    "checker": {
        "submission.read",
        "submission.create",
        "submission.update",
        "submission.verify",
        "submission.delete",
        "student.read",
        "incentive.read",
        "request.read",
        "change.undo",
    },
    "instructor": {
        "submission.read",
        "incentive.read",
        "incentive.create",
        "incentive.update",
        "incentive.delete",
        "request.read",
        "request.transition",
        "change.undo",
    },
    "administrator": OPERATIONS,
    "auditor": {
        "submission.read",
        "incentive.read",
        "request.read",
        "account.read",
        "audit.read",
        "audit.verify",
    },
}


@pytest.mark.parametrize("role", sorted(EXPECTED))
def test_every_role_against_every_permission(role):
    """Each role's actual capability set equals the documented matrix, with no extra grants."""
    actual = rbac.capabilities_for([role])
    assert actual == EXPECTED[role]
    for operation in sorted(OPERATIONS):
        assert rbac.can([role], operation) is (operation in EXPECTED[role])


def test_unknown_and_empty_roles_are_denied():
    """Unknown role labels and missing roles receive no capability."""
    assert rbac.capabilities_for([]) == set()
    assert rbac.capabilities_for(["unknown"]) == set()
    assert not rbac.can([], "submission.read")
    assert not rbac.can(["student"], "submission.verify")


def test_student_transition_matrix_is_owned_and_limited():
    """A student may submit or cancel only their own draft and cancel their own submitted request."""
    roles = ["student"]
    draft = {"id": 1, "status": "draft", "student_id": "leaf"}
    submitted = {"id": 2, "status": "submitted", "student_id": "leaf"}
    approved = {"id": 3, "status": "approved", "student_id": "leaf"}
    other = {"id": 4, "status": "draft", "student_id": "other"}
    assert rbac.allowed_targets(roles, draft, "leaf") == ("submitted", "cancelled")
    assert rbac.allowed_targets(roles, submitted, "leaf") == ("cancelled",)
    assert rbac.allowed_targets(roles, approved, "leaf") == ()
    assert rbac.allowed_targets(roles, other, "leaf") == ()
    assert "request.update" in rbac.allowed_actions(roles, "request", draft, "leaf")
    assert "request.update" not in rbac.allowed_actions(roles, "request", draft, "other")


def test_instructor_transition_matrix_is_scoped_to_own_requests():
    """An instructor may approve/reject/apply only the requests assigned to them."""
    roles = ["instructor"]
    submitted = {"id": 1, "status": "submitted", "instructor_id": "reed"}
    approved = {"id": 2, "status": "approved", "instructor_id": "reed"}
    other = {"id": 3, "status": "submitted", "instructor_id": "other"}
    assert rbac.allowed_targets(roles, submitted, "reed") == (
        "cancelled",
        "approved",
        "rejected",
    )
    assert rbac.allowed_targets(roles, approved, "reed") == ("applied",)
    assert rbac.allowed_targets(roles, other, "reed") == ()


def test_administrator_has_the_full_matrix_and_auditor_is_read_only():
    """Administration receives every capability; the auditor receives no write or transition."""
    assert rbac.capabilities_for(["administrator"]) == OPERATIONS
    auditor = rbac.capabilities_for(["auditor"])
    assert auditor <= OPERATIONS
    assert not any(
        operation.endswith((".create", ".update", ".delete", ".transition"))
        for operation in auditor
    )
