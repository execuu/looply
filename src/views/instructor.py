"""Instructor decision console rendered with the shared theme primitives."""

import flet as ft

from viewmodels.instructor import InstructorConsole
from views.theme import card, field, picker, text, title

STATUS_CHOICES = ("All", "Draft", "Submitted", "Approved", "Applied", "Rejected", "Cancelled")
DECISION_LABELS = {"approved": "Approve", "rejected": "Reject", "applied": "Mark applied"}


def _filters(ui, console, state):
    """Keep the console's filters independent from the student record filters."""
    status = picker("Request status", [(name, name) for name in STATUS_CHOICES], state["status"])
    course = picker(
        "Course", [("All", "All courses"), *[(name, name) for name in console.courses()]],
        state["course"],
    )
    search = field("Search requests", state["search"])
    status.expand = course.expand = search.expand = True

    def choose(name):
        def changed(event):
            state[name] = event.control.value or "All"
            ui.vm.publish()

        return changed

    def run_search(_):
        state["search"] = search.value or ""
        ui.vm.publish()

    status.on_change = choose("status")
    course.on_change = choose("course")
    search.on_submit = run_search
    return ft.ResponsiveRow(
        [
            ft.Container(status, col={"xs": 12, "sm": 6, "md": 3}),
            ft.Container(course, col={"xs": 12, "sm": 6, "md": 3}),
            ft.Container(
                ft.Row(
                    [
                        search,
                        ft.IconButton(
                            ft.Icons.SEARCH, tooltip="Run search", on_click=run_search
                        ),
                    ]
                ),
                col={"xs": 12, "md": 6},
            ),
        ],
        spacing=10,
        run_spacing=10,
    )


def _tile(p, label, value, caption=None):
    children = [text(label, 13, p.muted), text(f"{value:,}", 22, p.ink, bold=True)]
    if caption:
        children.append(text(caption, 12, p.muted))
    return ft.Container(card(p, *children), col={"xs": 6, "md": 3})


def _cost(row):
    """Show the quoted cost when the host includes it, without inventing a value."""
    value = row.get("cost")
    if value is None:
        return "Cost not recorded"
    try:
        return f"{int(value):,} EP"
    except (TypeError, ValueError):
        return f"{value} EP"


def _confirm(ui, console, row, target):
    """Ask for confirmation before sending one allowed decision."""
    label = DECISION_LABELS[target]
    prompt = {
        "approved": (
            f"Approve request #{row['id']}? The quoted points are spent once and the student "
            "is notified in their request history."
        ),
        "rejected": (
            f"Reject request #{row['id']}? Any points held for this request are released."
        ),
        "applied": (
            f"Confirm that request #{row['id']} was applied outside LOOPLY. An undo remains "
            "available after this is recorded."
        ),
    }[target]

    def show(_):
        async def run():
            await console.decide(row, target)

        ui.dialog(f"{label} request", [text(prompt, color=ui.colors.muted)], run, label)

    return show


def _card(ui, console, row):
    """Draw one scoped request with only the decisions the host currently permits."""
    p = ui.colors
    status = row.get("status", "")
    student = row.get("student_name") or row.get("student_id") or "Student not recorded"
    age = console.age(row)
    detail = [student, row.get("course") or "Course not recorded", _cost(row)]
    if age:
        detail.append(f"Age: {age}")
    controls = [
        ft.Row(
            [
                text(row.get("title") or f"Request #{row['id']}", 17, p.ink, bold=True),
                ft.Container(
                    text(str(status).replace("_", " ").title() or "Unknown", 12, p.accent, bold=True),
                    bgcolor=p.pale,
                    padding=6,
                    border_radius=6,
                ),
            ],
            wrap=True,
        ),
        text("  ·  ".join(detail), 14, p.muted),
    ]
    buttons = [
        ft.OutlinedButton(
            DECISION_LABELS[target],
            on_click=_confirm(ui, console, row, target),
        )
        for target in DECISION_LABELS
        if console.can_decide(row, target)
    ]
    if buttons:
        controls.append(ft.Row(buttons, wrap=True, run_spacing=6))
    else:
        controls.append(text("No decision is available for this request.", 13, p.muted))
    return ft.Container(card(p, *controls), col={"xs": 12, "md": 6})


def _undo_card(ui, console):
    """Offer the actor-scoped inversions for recorded request decisions."""
    p = ui.colors
    changes = [
        change
        for change in ui.vm.undo_operations
        if str(change.get("kind") or "request") == "request"
    ]
    controls = [
        title(p, ft.Icons.UNDO, "Undo a decision"),
        text("Reversals keep the original record and compensation in the audit history.", 13, p.muted),
    ]
    for change in changes:
        label = change.get("label") or change.get("action") or "Recorded decision"

        def show(_, change=change, label=label):
            requires = bool(change.get("requires_external_reversal"))
            external = ft.Checkbox(
                label="I corrected the applied benefit in the external gradebook.",
                value=False,
            )
            dialog_controls = [text(label)]
            if requires:
                dialog_controls.append(external)

            async def run():
                await console.undo(
                    change, confirmed=bool(external.value) if requires else False
                )

            ui.dialog("Undo decision?", dialog_controls, run, "Undo")

        controls.append(
            ft.OutlinedButton(f"Undo {label}", icon=ft.Icons.UNDO, on_click=show)
        )
    if not changes:
        controls.append(text("No reversible decisions available.", color=p.muted))
    return card(p, *controls)


def instructor_console(ui):
    """Build the instructor queue, its metrics, decisions and undo controls."""
    p = ui.colors
    if not ui.vm.signed_in:
        return card(
            p,
            title(p, ft.Icons.SUPERVISOR_ACCOUNT_OUTLINED, "Instructor decisions"),
            text("Sign in with an instructor account to decide its course requests.", color=p.muted),
        )
    console = InstructorConsole(ui.vm)
    state = getattr(ui, "_instructor_filters", None)
    if state is None:
        state = {"status": "All", "course": "All", "search": ""}
        ui._instructor_filters = state
    if state["status"] not in STATUS_CHOICES:
        state["status"] = "All"
    if state["course"] not in {"All", *console.courses()}:
        state["course"] = "All"

    metrics = console.metrics()
    rows = console.rows(status=state["status"], course=state["course"], search=state["search"])
    controls = [
        title(p, ft.Icons.SUPERVISOR_ACCOUNT_OUTLINED, "Instructor decisions"),
        text(
            "Review the requests for your courses, approve or reject a submission, record an "
            "applied benefit, and undo a recorded decision when it must be corrected.",
            14,
            p.muted,
        ),
        ft.ResponsiveRow(
            [
                _tile(p, "Pending", metrics["pending"], f"Oldest {metrics['oldest_pending']}"),
                _tile(p, "Approved", metrics["approved"]),
                _tile(p, "Applied", metrics["applied"]),
                _tile(p, "Reserved points", metrics["reserved_points"]),
            ],
            spacing=10,
            run_spacing=10,
        ),
        card(p, text("Filters", 16, p.ink, bold=True), _filters(ui, console, state)),
    ]
    if rows:
        controls.append(
            ft.ResponsiveRow(
                [_card(ui, console, row) for row in rows],
                spacing=10,
                run_spacing=10,
            )
        )
    else:
        empty = (
            "No requests match these filters."
            if state["search"] or state["status"] != "All" or state["course"] != "All"
            else "No requests are waiting in your courses."
        )
        controls.append(card(p, title(p, ft.Icons.INBOX_OUTLINED, "Empty queue"), text(empty, color=p.muted)))
    if "change.undo" in ui.vm.capabilities:
        controls.append(_undo_card(ui, console))
    return ft.Column(controls, spacing=14)
