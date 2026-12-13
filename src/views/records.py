"""Bound forms for collection records, academic incentives and requests."""

import flet as ft

from viewmodels.workspace import NEXT_STATES, ClientError
from views.instructor import instructor_console
from views.theme import card, field, picker, text, title


class RecordViews:
    """Draw the host's permitted records and route form submissions to the ViewModel."""

    def __init__(self, shell):
        self.ui = shell
        self.vm = shell.vm
        self.queries = {"submissions": "", "offers": "", "requests": ""}

    def _can(self, op, row=None):
        if op not in self.vm.capabilities:
            return False
        allowed = (row or {}).get("allowed_actions")
        return allowed is None or op in allowed

    def _can_start_request(self):
        """Starting a request is a workspace capability, not an incentive-row action.

        The host lists only update/delete actions on an offer row. Requiring
        ``request.create`` in that row would hide the control for every student.
        """
        return "request.create" in self.vm.capabilities

    def _button(self, label, action):
        return ft.OutlinedButton(label, on_click=action)

    def _editor(self, op, heading, fields, fixed=None):
        def show(_):
            controls = {key: factory() for key, factory in fields}
            command = self.vm.form_command(op)

            async def submit():
                await command({**(fixed or {}), **{k: c.value for k, c in controls.items()}})

            self.ui.dialog(heading, list(controls.values()), submit, "Save")

        return show

    def _confirm(self, op, title_text, message, fixed, label="Confirm"):
        def show(_):
            command = self.vm.form_command(op)
            self.ui.dialog(title_text, [text(message)], lambda: command(fixed), label)

        return show

    def _filter(self, kind):
        control = field("Search records", self.queries[kind])

        def search(_):
            self.queries[kind] = control.value or ""
            self.vm.publish()

        control.expand = True
        control.on_submit = search
        return ft.Row(
            [control, ft.IconButton(ft.Icons.SEARCH, tooltip="Run search", on_click=search)]
        )

    def _list(self, kind, make):
        rows = self.vm.rows(kind, self.queries[kind])
        body = [make(row) for row in rows]
        if not body:
            body = [
                text(
                    "No matching records." if self.queries[kind] else "No records to show.",
                    color=self.ui.colors.muted,
                )
            ]
        return [self._filter(kind), *body]

    def collections(self):
        """Draw bottle submissions and quantity/verification actions."""
        p = self.ui.colors
        controls = [title(p, ft.Icons.LOCAL_DRINK_OUTLINED, "Bottle submissions")]
        if not self.vm.signed_in:
            controls += [
                self.ui.locked("Sign in to see bottle hand-ins and their verification status."),
                self.ui.estimator(),
            ]
            return ft.Column(controls, spacing=14)
        if self._can("submission.create"):
            inputs = [("quantity", lambda: field("Submitted bottles", numeric=True))]
            students = self.vm.snapshot.get("eligible_students")
            if students is not None:
                choices = [
                    (person["id"], f"{person['display_name']} · {person['id']}")
                    for person in students
                ]
                inputs.insert(
                    0, ("student_id", lambda: picker("Student handing in bottles", choices))
                )
            if students == []:
                controls.append(
                    text("No eligible students are available to record a hand-in.", color=p.muted)
                )
            else:
                controls.append(
                    ft.FilledButton(
                        "Record a hand-in",
                        icon=ft.Icons.ADD,
                        on_click=self._editor(
                            "submission.create", "Record a bottle hand-in", inputs
                        ),
                    )
                )
        controls.extend(self._list("submissions", self._submission))
        return ft.Column(controls, spacing=14)

    def _submission(self, row):
        p = self.ui.colors
        fixed = {"id": row["id"], "version": row.get("version")}
        quantity = row.get("quantity") or 0
        buttons = []
        pending = row.get("status") in {"recorded", "pending", "submitted", "draft"}
        if pending and self._can("submission.update", row):
            buttons.append(
                self._button(
                    "Edit",
                    self._editor(
                        "submission.update",
                        "Edit bottle count",
                        [("quantity", lambda: field("Submitted bottles", quantity, numeric=True))],
                        fixed,
                    ),
                )
            )
        if pending and self._can("submission.verify", row):
            buttons.append(
                self._button(
                    "Verify",
                    self._editor(
                        "submission.verify",
                        "Verify accepted bottles",
                        [("accepted", lambda: field("Accepted bottles", quantity, numeric=True))],
                        {**fixed, "declared_quantity": quantity},
                    ),
                )
            )
        if pending and self._can("submission.delete", row):
            buttons.append(
                self._button(
                    "Delete",
                    self._confirm(
                        "submission.delete",
                        "Delete hand-in?",
                        "Remove this pending bottle record from the collection list.",
                        fixed,
                        "Delete",
                    ),
                )
            )
        return self._row(
            f"Hand-in #{row['id']}",
            row.get("status", ""),
            f"{quantity} submitted  ·  {row.get('accepted') or 0} accepted"
            + (
                f"  ·  {row.get('student_name') or row['student_id']}"
                if row.get("student_id")
                else ""
            ),
            buttons,
            p,
        )

    def incentives(self):
        """Draw the academic incentive catalog and the visible request workflow."""
        p = self.ui.colors
        controls = [title(p, ft.Icons.SCHOOL_OUTLINED, "Academic incentives")]
        if not self.vm.signed_in:
            controls += [
                self.ui.locked(
                    "Sign in to browse course offers and follow academic incentive requests."
                ),
                card(
                    p,
                    text("How requests work", 18, p.ink, bold=True),
                    text(
                        "Choose an instructor's offer, submit your request, and check its status. "
                        "Your instructor records when an approved benefit has been applied.",
                        color=p.muted,
                    ),
                ),
            ]
            return ft.Column(controls, spacing=14)
        if self._can("incentive.create"):
            controls.append(
                ft.FilledButton(
                    "Add incentive",
                    icon=ft.Icons.ADD,
                    on_click=self._editor(
                        "incentive.create", "Create an incentive", self._offer_fields({})
                    ),
                )
            )
        controls.extend(self._list("offers", self._offer))
        controls += [ft.Divider(), title(p, ft.Icons.FACT_CHECK_OUTLINED, "Incentive requests")]
        controls.extend(self._list("requests", self._request))
        controls.append(instructor_console(self.ui))
        return ft.Column(controls, spacing=14)

    def _offer_fields(self, row):
        return [
            (
                key,
                lambda key=key, label=label, numeric=numeric: field(
                    label, row.get(key, 0 if key == "minimum_bottles" else ""), numeric=numeric
                ),
            )
            for key, label, numeric in [
                ("title", "Incentive title", False),
                ("course", "Course", False),
                ("cost", "EcoPoint cost", True),
                ("quiz_points", "Quiz points", True),
                ("stock", "Available places", True),
                ("minimum_bottles", "Minimum verified bottles", True),
            ]
        ]

    def _offer(self, row):
        p = self.ui.colors
        fixed = {"id": row["id"], "version": row.get("version")}
        buttons = []
        if self._can_start_request():
            buttons.append(
                self._button(
                    "Start request",
                    self._confirm(
                        "request.create",
                        "Start a draft request?",
                        f"Request {row['title']} for {row['cost']} EcoPoints.",
                        {"incentive_id": row["id"]},
                        "Create draft",
                    ),
                )
            )
        if self._can("incentive.update", row):
            buttons.append(
                self._button(
                    "Edit",
                    self._editor(
                        "incentive.update", "Edit incentive", self._offer_fields(row), fixed
                    ),
                )
            )
        if self._can("incentive.delete", row):
            buttons.append(
                self._button(
                    "Archive",
                    self._confirm(
                        "incentive.delete",
                        "Archive incentive?",
                        "Remove this offer from the available catalog.",
                        fixed,
                        "Archive",
                    ),
                )
            )
        return self._row(
            row["title"],
            f"{row['cost']} EP",
            f"{row.get('course', '')}  ·  {row.get('quiz_points', 0)} quiz points  ·  "
            f"{row.get('stock', 0)} places  ·  {row.get('minimum_bottles', 0)} verified bottles required",
            buttons,
            p,
        )

    def _request(self, row):
        p = self.ui.colors
        fixed = {"id": row["id"], "version": row.get("version")}
        status = row.get("status", "")
        buttons = []
        if status == "draft" and self._can("request.update", row) and self.vm.rows("offers"):
            buttons.append(
                self._button(
                    "Edit",
                    self._editor(
                        "request.update",
                        "Change draft incentive",
                        [
                            (
                                "incentive_id",
                                lambda: picker(
                                    "Incentive",
                                    [(o["id"], o["title"]) for o in self.vm.rows("offers")],
                                    row.get("incentive_id", row.get("offer_id")),
                                ),
                            )
                        ],
                        fixed,
                    ),
                )
            )
        if status == "draft" and self._can("request.delete", row):
            buttons.append(
                self._button(
                    "Delete",
                    self._confirm(
                        "request.delete",
                        "Delete draft?",
                        "Remove this draft academic incentive request.",
                        fixed,
                        "Delete",
                    ),
                )
            )
        names = {
            "submitted": "Submit",
            "cancelled": "Cancel",
            "approved": "Approve",
            "applied": "Mark applied",
            "rejected": "Reject",
        }
        targets = row.get("allowed_targets", NEXT_STATES.get(status, ()))
        if self._can("request.transition", row):
            for target in targets:
                if target not in NEXT_STATES.get(status, ()):
                    continue
                label = names[target]
                prompt = (
                    "Confirm the benefit was applied outside LOOPLY."
                    if target == "applied"
                    else f"Change request #{row['id']} from {status} to {target}?"
                )
                buttons.append(
                    self._button(
                        label,
                        self._confirm(
                            "request.transition",
                            label + " request",
                            prompt,
                            {**fixed, "current_status": status, "target": target},
                            label,
                        ),
                    )
                )
        return self._row(
            row.get("title") or f"Request #{row['id']}",
            status,
            f"Request #{row['id']}  ·  {row.get('course', '')}",
            buttons,
            p,
        )

    @staticmethod
    def _row(heading, status, detail, actions, p):
        controls = [
            ft.Row(
                [
                    text(heading, 17, p.ink, bold=True),
                    ft.Container(
                        text(str(status).replace("_", " ").title(), 12, p.accent, bold=True),
                        bgcolor=p.pale,
                        padding=6,
                        border_radius=6,
                    ),
                ],
                wrap=True,
            ),
            text(detail, 14, p.muted),
        ]
        if actions:
            controls.append(ft.Row(actions, wrap=True, run_spacing=6))
        return card(p, *controls)

    def undo(self):
        """Draw actor-scoped undo actions with explicit confirmation for manual corrections."""
        p = self.ui.colors
        if not self.vm.signed_in or not self._can("change.undo"):
            return []
        controls = [title(p, ft.Icons.UNDO, "Undo changes")]
        for change in self.vm.undo_operations:

            def show(_, change=change):
                label = change.get("label") or change.get("action") or "Recorded change"
                requires = bool(change.get("requires_external_reversal"))
                external = ft.Checkbox(label="I corrected the external gradebook.")
                dialog_controls = [text(label)]
                if requires:
                    dialog_controls.append(
                        text(
                            "Confirm any applied benefit was reversed in the external gradebook.",
                            13,
                            p.muted,
                        )
                    )
                    dialog_controls.append(external)

                async def run():
                    if requires and not external.value:
                        raise ClientError("Confirm the external gradebook correction first.")
                    await self.vm.execute(
                        "change.undo",
                        {
                            "undo_id": change["id"],
                            "external_reversal_confirmed": bool(external.value),
                        },
                    )

                self.ui.dialog("Undo change?", dialog_controls, run, "Undo")

            controls.append(
                ft.OutlinedButton(
                    f"Undo {change.get('label') or change.get('action') or 'change'}",
                    icon=ft.Icons.UNDO,
                    on_click=show,
                )
            )
        if len(controls) == 1:
            controls.append(text("No reversible changes available.", color=p.muted))
        return [card(p, *controls)]
