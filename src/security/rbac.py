"""Role and permission data for the trusted LOOPLY service boundary."""

from collections.abc import Iterable

ROLE_ORDER = ("student", "checker", "instructor", "administrator", "auditor")

ROLE_CAPABILITIES: dict[str, frozenset[str]] = {
    "student": frozenset(
        {
            "submission.read",
            "incentive.read",
            "request.read",
            "request.create",
            "request.update",
            "request.delete",
            "request.transition",
            "change.undo",
        }
    ),
    "checker": frozenset(
        {
            "submission.read",
            "submission.create",
            "submission.update",
            "submission.verify",
            "submission.delete",
            "student.read",
            "incentive.read",
            "request.read",
            "change.undo",
        }
    ),
    "instructor": frozenset(
        {
            "submission.read",
            "incentive.read",
            "incentive.create",
            "incentive.update",
            "incentive.delete",
            "request.read",
            "request.transition",
            "change.undo",
        }
    ),
    "administrator": frozenset(
        {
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
    ),
    "auditor": frozenset(
        {
            "submission.read",
            "incentive.read",
            "request.read",
            "account.read",
            "audit.read",
            "audit.verify",
        }
    ),
}

_TRANSITION_ORDER = ("submitted", "cancelled", "approved", "rejected", "applied")
_REQUEST_TRANSITIONS = {
    "draft": {"submitted", "cancelled"},
    "submitted": {"approved", "rejected", "cancelled"},
    "approved": {"applied"},
}


def normalize_roles(value) -> list[str]:
    """Accept the several shapes account rows use and return known roles once each."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates: Iterable = (value,)
    elif isinstance(value, Iterable):
        candidates = value
    else:
        candidates = (value,)
    found: list[str] = []
    for item in candidates:
        role = str(item).strip().casefold()
        if role in ROLE_CAPABILITIES and role not in found:
            found.append(role)
    return found


def primary_role(roles) -> str:
    """Return the first role in display priority order."""
    normalized = set(normalize_roles(roles))
    for role in ROLE_ORDER:
        if role in normalized:
            return role
    return "student"


def capabilities_for(roles) -> set[str]:
    """Union the capabilities of every role held by an account."""
    result: set[str] = set()
    for role in normalize_roles(roles):
        result.update(ROLE_CAPABILITIES[role])
    return result


def can(roles, operation: str) -> bool:
    """Check one named capability, denying unknown operations by default."""
    return operation in capabilities_for(roles)


def assignable_roles(roles) -> list[str]:
    """Administrators may assign every known role."""
    return list(ROLE_ORDER) if "administrator" in normalize_roles(roles) else []


def _has(roles, role: str) -> bool:
    return role in normalize_roles(roles)


def _is_owner(row, account_id) -> bool:
    return str(row.get("student_id") or "") == str(account_id or "")


def _is_instructor(row, account_id) -> bool:
    return str(row.get("instructor_id") or "") == str(account_id or "")


def allowed_targets(roles, row, account_id) -> tuple[str, ...]:
    """Return the workflow targets this actor may request for one row."""
    status = str(row.get("status") or "")
    available = _REQUEST_TRANSITIONS.get(status, set())
    if not available:
        return ()
    if _has(roles, "administrator"):
        permitted = available
    elif _has(roles, "student") and _is_owner(row, account_id):
        permitted = available & {"submitted", "cancelled"}
    elif _has(roles, "instructor") and _is_instructor(row, account_id):
        permitted = available & {"approved", "rejected", "cancelled", "applied"}
    else:
        permitted = set()
    return tuple(target for target in _TRANSITION_ORDER if target in permitted)


def allowed_actions(roles, kind: str, row, account_id) -> list[str]:
    """Return the row-level commands the host may render for this actor."""
    capabilities = capabilities_for(roles)
    actions: list[str] = []
    status = str(row.get("status") or "")

    if kind == "submission":
        if status == "pending":
            if "submission.update" in capabilities and (
                _has(roles, "administrator")
                or _has(roles, "checker")
                or (_has(roles, "student") and _is_owner(row, account_id))
            ):
                actions.append("submission.update")
            if "submission.verify" in capabilities and (
                _has(roles, "administrator") or _has(roles, "checker")
            ):
                actions.append("submission.verify")
            if "submission.delete" in capabilities and (
                _has(roles, "administrator")
                or _has(roles, "checker")
                or (_has(roles, "student") and _is_owner(row, account_id))
            ):
                actions.append("submission.delete")

    elif kind == "incentive":
        if _has(roles, "administrator") or (
            _has(roles, "instructor") and _is_instructor(row, account_id)
        ):
            if "incentive.update" in capabilities:
                actions.append("incentive.update")
            if "incentive.delete" in capabilities:
                actions.append("incentive.delete")

    elif kind == "request":
        if status == "draft" and _has(roles, "student") and _is_owner(row, account_id):
            if "request.update" in capabilities:
                actions.append("request.update")
            if "request.delete" in capabilities:
                actions.append("request.delete")
        if "request.transition" in capabilities and allowed_targets(roles, row, account_id):
            actions.append("request.transition")

    return actions


def account_actions(roles, row) -> list[str]:
    """Return the administration controls the host may render for one account row."""
    if not _has(roles, "administrator"):
        return []
    status = str(row.get("status") or "")
    actions: list[str] = []
    if status in {"pending", "inactive", "deactivated", "disabled"}:
        if status == "pending":
            actions.append("account.approve")
        if status in {"inactive", "deactivated", "disabled"}:
            actions.append("account.reactivate")
    if status in {"active", "approved"}:
        actions.append("account.deactivate")
    actions.extend(("account.assign_role", "account.revoke_role", "account.reset_password"))
    return actions
