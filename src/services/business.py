"""Decode business form commands after the team's gateway authorizes their exact target."""

from dataclasses import dataclass

from data.repositories import BusinessError


@dataclass(frozen=True)
class _Form:
    """One repository method and its complete list of public input fields."""

    method: str
    required: tuple[str, ...]
    optional: tuple[str, ...] = ()


_KEY = "client_request_id"
_RECORD = ("id", "version")
_OFFER = ("title", "course", "cost", "quiz_points", "stock")
FORMS = {
    "submission.create": _Form("create_submission", ("quantity", _KEY)),
    "submission.update": _Form("update_submission", (*_RECORD, "quantity")),
    "submission.delete": _Form("delete_submission", _RECORD),
    "submission.verify": _Form("verify_submission", (*_RECORD, "accepted")),
    "incentive.create": _Form("create_incentive", (*_OFFER, _KEY), ("minimum_bottles",)),
    "incentive.update": _Form(
        "update_incentive", (*_RECORD, *_OFFER), ("minimum_bottles",)
    ),
    "incentive.delete": _Form("delete_incentive", _RECORD),
    "request.create": _Form("create_request", ("incentive_id", _KEY)),
    "request.update": _Form("update_request", (*_RECORD, "incentive_id")),
    "request.delete": _Form("delete_request", _RECORD),
    "request.transition": _Form("transition_request", (*_RECORD, "target")),
    "change.undo": _Form("undo", ("undo_id",), ("external_reversal_confirmed",)),
}


def apply_business_command(
    repository: object,
    operation: str,
    fields: dict,
    *,
    student_id: str | None = None,
) -> dict:
    """Execute one already-authorized business command inside the gateway's transaction.

    The gateway resolves the student for submission.create or request.create. If a checker picked
    a student, the gateway verifies that selection and removes the raw student_id from fields.
    repository.actor_id identifies the actual recorder, checker, student or instructor. The gateway
    owns session checks, scope, audit and the surrounding transaction. The result contains id,
    version and undo_id (None for commands without an inverse). BusinessError carries a safe message.
    """
    form = FORMS.get(operation) if isinstance(operation, str) else None
    if form is None:
        raise BusinessError("Unknown business command.")
    if not isinstance(fields, dict):
        raise BusinessError("Expected a form with named fields.")
    provided = set(fields)
    if provided - set(form.required + form.optional):
        raise BusinessError("The form contains an unexpected field.")
    if set(form.required) - provided:
        raise BusinessError("A required form field is missing.")
    if (
        "external_reversal_confirmed" in fields
        and type(fields["external_reversal_confirmed"]) is not bool
    ):
        raise BusinessError("The external correction confirmation must be true or false.")
    handler = getattr(repository, form.method, None)
    if not callable(handler):
        raise BusinessError("Unknown business command.")
    if _KEY in form.required:
        if operation in {"submission.create", "request.create"} and student_id is None:
            raise BusinessError("A service-selected student is required.")
        create_once = getattr(repository, "create_once", None)
        if not callable(create_once):
            raise BusinessError("Unknown business command.")
        return create_once(operation, fields[_KEY], fields, student_id=student_id)
    return handler(**fields)
