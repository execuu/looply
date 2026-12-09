"""Account administration and audit presentation for authorized server sessions."""

import flet as ft

from services.client import ClientError
from views.theme import card, field, picker, text, title


class Administration:
    """Render server-supplied account and audit records without deciding access."""

    def __init__(self, shell):
        self.ui = shell
        self.vm = shell.vm

    def accounts(self):
        """List the visible accounts and request administrative commands from the host."""
        p = self.ui.colors
        if "Accounts" not in self.vm.visible_sections:
            return ft.Column([])
        rows = self.vm.snapshot.get("accounts", [])
        controls = [title(p, ft.Icons.MANAGE_ACCOUNTS_OUTLINED, "Account management")]
        for row in rows:
            who = row.get("display_name") or row.get("username") or str(row["id"])
            commands = []
            for op, caption in (
                ("account.approve", "Approve"),
                ("account.deactivate", "Deactivate"),
                ("account.assign_role", "Assign role"),
            ):
                permitted = row.get("allowed_actions", self.vm.capabilities)
                if op not in self.vm.capabilities or op not in permitted:
                    continue
                if op == "account.assign_role" and not self.vm.snapshot.get("assignable_roles"):
                    continue
                if op == "account.approve" and row.get("status") != "pending":
                    continue
                if op == "account.deactivate" and row.get("status") not in {"active", "approved"}:
                    continue

                def show(_, op=op, caption=caption, row=row, who=who):
                    password = field("Your password", secret=True)
                    fields = [text(who), password]
                    role = None
                    if op == "account.assign_role":
                        values = self.vm.snapshot["assignable_roles"]
                        role = picker("Role", [(r, r) for r in values])
                        fields.insert(1, role)

                    async def commit():
                        if not password.value:
                            raise ClientError("Confirm your password to submit this change.")
                        payload = {
                            "id": row["id"],
                            "version": row.get("version"),
                            "reauth_password": password.value,
                        }
                        if role is not None:
                            if not role.value:
                                raise ClientError("Select a role.")
                            payload["role"] = role.value
                        await self.vm.execute(op, payload)

                    self.ui.dialog(caption + " account", fields, commit, caption)

                commands.append(ft.OutlinedButton(caption, on_click=show))
            controls.append(
                card(
                    p,
                    text(who, 17, p.ink, bold=True),
                    text(
                        " · ".join(
                            str(row.get(key) or "—") for key in ("username", "role", "status")
                        ),
                        14,
                        p.muted,
                    ),
                    *([ft.Row(commands, wrap=True)] if commands else []),
                )
            )
        if not rows:
            controls.append(
                text("No account records are available to this session.", color=p.muted)
            )
        return ft.Column(controls, spacing=12)

    def audit(self):
        """Display authorized audit events and the result of server-side chain verification."""
        p = self.ui.colors
        if "Audit" not in self.vm.visible_sections:
            return ft.Column([])
        controls = [title(p, ft.Icons.HISTORY, "Audit events")]
        if "audit.verify" in self.vm.capabilities:

            async def verify(_):
                await self.ui.perform(self.vm.verify_audit, "Audit verification finished.")

            controls.append(
                ft.OutlinedButton(
                    "Verify audit chain", icon=ft.Icons.FACT_CHECK_OUTLINED, on_click=verify
                )
            )
        if self.vm.audit_result is not None:
            result = self.vm.audit_result
            controls.append(
                text(
                    ("Chain verified" if result["valid"] else "Integrity check failed")
                    + f" · {result['checked']} events checked",
                    color=p.ink,
                    bold=True,
                )
            )
        rows = self.vm.snapshot.get("audit_events", [])
        if not rows:
            controls.append(text("No audit events are available to this session.", color=p.muted))
        for row in rows:
            controls.append(
                card(
                    p,
                    text(row.get("action", "Event"), 16, p.ink, bold=True),
                    text(
                        " · ".join(
                            str(row.get(k) or "—") for k in ("timestamp", "actor", "outcome")
                        ),
                        14,
                        p.muted,
                    ),
                )
            )
        return ft.Column(controls, spacing=12)

    def bootstrap(self):
        """Present the first-administrator form when the trusted host reports eligibility."""
        p = self.ui.colors

        def show(_):
            name, user, password = (
                field("Display name"),
                field("Username"),
                field("New password", secret=True),
            )
            confirm = field("Confirm password", secret=True)

            async def submit():
                if password.value != confirm.value:
                    raise ClientError("The passwords do not match.")
                await self.vm.bootstrap(name.value or "", user.value or "", password.value or "")

            self.ui.dialog(
                "Create first administrator",
                [name, user, password, confirm],
                submit,
                "Create administrator",
            )

        return card(
            p,
            title(p, ft.Icons.MANAGE_ACCOUNTS_OUTLINED, "First-run setup"),
            text("This host is ready for its initial administrator.", color=p.muted),
            ft.FilledButton("Create administrator", on_click=show),
        )
