"""Responsive Flet presentation for the LOOPLY recycling workspace."""

import asyncio
import logging

import flet as ft

from app_info import APP_NAME, TEAM, VERSION
from viewmodels.workspace import SECTIONS, ClientError, SavedChange
from views.administration import Administration
from views.records import RecordViews
from views.theme import Palette, card, field, picker, text, title

LOG = logging.getLogger("looply.ui")
ICONS = (
    ft.Icons.SPACE_DASHBOARD_OUTLINED,
    ft.Icons.LOCAL_DRINK_OUTLINED,
    ft.Icons.SCHOOL_OUTLINED,
    ft.Icons.TUNE,
    ft.Icons.INFO_OUTLINE,
    ft.Icons.MANAGE_ACCOUNTS_OUTLINED,
    ft.Icons.HISTORY,
)


class Shell:
    """Bind independent screens to the shared workspace and handle navigation."""

    def __init__(self, page, vm, preferences):
        self.page = page
        self.vm = vm
        self.preferences = preferences
        self.colors = Palette(False)
        self.wide = (page.width or 360) >= 800
        self.content = ft.Container(expand=True)
        self.feedback = ft.Text(visible=False)
        self.progress = ft.ProgressBar(visible=False, height=3)
        self.busy = False
        self.poll_task = None
        self.connected = True
        self.records = RecordViews(self)
        self.administration = Administration(self)
        self.slots = {}
        self.estimate_text = ""
        self.estimate_result = ""
        # Each screen observes the shared model, including screens outside the current route.
        vm.subscribe(self._set_palette)
        for heading, builder in zip(
            SECTIONS,
            (
                self.overview,
                self.records.collections,
                self.records.incentives,
                self.settings,
                self.about,
                self.administration.accounts,
                self.administration.audit,
            ),
            strict=True,
        ):
            slot = ft.Container()
            self.slots[heading] = slot
            vm.subscribe(lambda slot=slot, builder=builder: setattr(slot, "content", builder()))
        vm.subscribe(self.render)

    def start(self):
        """Mount the tablet/desktop or phone shell and subscribe to window changes."""
        self.page.title = APP_NAME
        self.page.padding = 0
        self.page.theme = ft.Theme(color_scheme_seed="#266644")
        self.page.on_resize = self._resize
        self.page.on_disconnect = self._disconnect
        self.page.on_connect = self._connect
        self.vm.subscribe(self._manage_polling)
        self.page.add(self.content)
        self.vm.publish()

    def _manage_polling(self):
        if self.vm.signed_in and self.connected and self.poll_task is None:
            self.poll_task = self.page.run_task(self._watch_workspace)
        elif (not self.vm.signed_in or not self.connected) and self.poll_task is not None:
            self.poll_task.cancel()
            self.poll_task = None

    def _disconnect(self, _):
        self.connected = False
        self._manage_polling()

    def _connect(self, _):
        self.connected = True
        self._manage_polling()

    async def _watch_workspace(self):
        stale = False
        while self.vm.signed_in and self.connected:
            await asyncio.sleep(12)
            if self.busy or not self.vm.signed_in or not self.connected:
                continue
            try:
                await self.vm.sync(quiet=True)
            except ClientError as exc:
                if not self.vm.signed_in:
                    self.notice("Your session ended. Sign in again.", True)
                    return
                if not stale:
                    self.notice(
                        "Connection interrupted. Showing your last loaded records; retrying.", True
                    )
                    LOG.info("Workspace poll failed (%s)", type(exc).__name__)
                stale = True
            else:
                if stale and self.vm.signed_in:
                    self.notice("Connection restored. Your workspace is up to date.")
                stale = False

    def _set_palette(self):
        self.colors = Palette(self.vm.prefs["theme"] == "Dark")
        self.page.theme_mode = (
            ft.ThemeMode.DARK if self.vm.prefs["theme"] == "Dark" else ft.ThemeMode.LIGHT
        )
        self.page.bgcolor = self.colors.canvas

    def _resize(self, _):
        wide = (self.page.width or 360) >= 800
        if self.wide != wide:
            self.wide = wide
            self.vm.publish()

    def _navigate(self, section):
        self.feedback.visible = False
        self.vm.navigate(section)

    def _action(self, section):
        return lambda _: self._navigate(section)

    def _brand(self):
        return ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.Icons.RECYCLING, size=27, color="#173E2B"),
                    padding=5,
                    border_radius=10,
                    bgcolor="#C9F5A6",
                ),
                ft.Text(APP_NAME, size=23, weight=ft.FontWeight.W_900, color="#FFFFFF"),
            ],
            spacing=9,
        )

    def render(self):
        """Render the active screen with a wide sidebar or narrow navigation bar."""
        p, selected = self.colors, self.vm.section
        headline = ft.Column(
            [
                text(selected, 32 if self.wide else 27, p.ink, bold=True),
                self.feedback,
                self.progress,
            ],
            spacing=4,
        )
        body = ft.Container(
            ft.Column(
                [headline, self.slots[selected]], scroll=ft.ScrollMode.AUTO, spacing=14, expand=True
            ),
            padding=26 if self.wide else 14,
            expand=True,
        )
        if self.wide:
            links = []
            for name, icon in zip(SECTIONS, ICONS, strict=True):
                if name not in self.vm.visible_sections:
                    continue
                active = name == selected
                links.append(
                    ft.Container(
                        ft.Row(
                            [
                                ft.Icon(icon, color="#E5F4E2", size=21),
                                text(name, 15, "#FFFFFF", bold=active),
                            ]
                        ),
                        padding=11,
                        bgcolor="#356247" if active else None,
                        border_radius=9,
                        ink=True,
                        on_click=self._action(name),
                    )
                )
            sidebar = ft.Container(
                ft.Column(
                    [
                        self._brand(),
                        ft.Container(height=18),
                        *links,
                        ft.Container(expand=True),
                        text("CCS  /  Team 2", 13, "#D1E7D2"),
                    ]
                ),
                width=205,
                padding=18,
                bgcolor="#183D2B",
            )
            layout = ft.Row(
                [sidebar, body],
                spacing=0,
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            header = ft.Container(
                self._brand(),
                padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                bgcolor="#183D2B",
            )
            mobile_sections = SECTIONS[:4]
            nav = ft.NavigationBar(
                destinations=[
                    ft.NavigationBarDestination(icon, name)
                    for name, icon in zip(mobile_sections, ICONS[:4], strict=True)
                ],
                selected_index=mobile_sections.index(selected)
                if selected in mobile_sections
                else 3,
                on_change=lambda e: self._navigate(mobile_sections[e.control.selected_index]),
            )
            layout = ft.Column([header, body, nav], spacing=0, expand=True)
        self.content.content = ft.SafeArea(layout, expand=True)
        self.page.update()

    def notice(self, value, error=False):
        """Display operation feedback within the active page."""
        self.feedback.value = value
        self.feedback.color = (
            ("#F9B9AF" if self.vm.prefs["theme"] == "Dark" else "#962F26")
            if error
            else self.colors.accent
        )
        self.feedback.visible = True
        self.page.update()

    async def perform(self, work, success, target=None):
        """Show progress, prevent duplicate submissions and keep service failures readable."""
        if self.busy:
            return False
        self.busy = self.progress.visible = True
        self.page.update()
        try:
            await work()
        except SavedChange as exc:
            self.notice(str(exc))
            return True
        except (ClientError, ValueError, OSError) as exc:
            LOG.info("Interface operation failed (%s)", type(exc).__name__)
            if target is not None:
                target.value = str(exc)
                target.visible = True
            self.notice(str(exc), True)
            return False
        finally:
            self.busy = self.progress.visible = False
            self.page.update()
        self.notice(success)
        return True

    def dialog(self, heading, controls, work, label):
        """Present a scrollable form and close it only after a successful action."""
        warning = ft.Text(visible=False, color=ft.Colors.ERROR)

        async def confirm(_):
            if await self.perform(work, "Saved.", warning):
                self.page.pop_dialog()

        self.page.show_dialog(
            ft.AlertDialog(
                title=text(heading, 20, bold=True),
                scrollable=True,
                content=ft.Column([*controls, warning], tight=True, spacing=12, width=320),
                actions=[
                    ft.TextButton("Back", on_click=lambda _: self.page.pop_dialog()),
                    ft.FilledButton(label, on_click=confirm),
                ],
            )
        )

    def locked(self, message):
        """Explain the current sign-in requirement and provide navigation."""
        p = self.colors
        return card(
            p,
            title(p, ft.Icons.ACCOUNT_CIRCLE_OUTLINED, "Account access"),
            text(message, color=p.muted),
            ft.OutlinedButton(
                "Go to sign in", icon=ft.Icons.ARROW_FORWARD, on_click=self._action("Overview")
            ),
        )

    def estimator(self):
        """Show a local calculation, keeping estimated values separate from recorded credits."""
        p = self.colors
        quantity = field("Accepted bottles", self.estimate_text, numeric=True)
        result = text(self.estimate_result or "1 accepted bottle = 1 EcoPoint", 14, p.muted)

        def calculate(_):
            self.estimate_text = quantity.value or ""
            try:
                value = self.vm.estimate(self.estimate_text)
            except ClientError as exc:
                quantity.error = str(exc)
                LOG.info("Invalid bottle estimate.")
                self.page.update()
                return
            self.estimate_result = (
                f"Estimated value: {value:,} EcoPoint{'s' if value != 1 else ''}."
            )
            self.vm.publish()

        quantity.on_submit = calculate
        return card(
            p,
            title(p, ft.Icons.ECO_OUTLINED, "EcoPoint estimator"),
            text(
                "Plan a hand-in using the prototype conversion rate. A checker confirms the actual credit.",
                14,
                p.muted,
            ),
            quantity,
            ft.OutlinedButton("Calculate", on_click=calculate),
            result,
        )

    async def ui_host_check(self):
        """Reconnect public service discovery without submitting account data."""
        await self.perform(self.vm.check_host, "Connection check finished.")

    def _account(self):
        p = self.colors
        username, password = field("Username"), field("Password", secret=True)

        async def signin(_):
            await self.perform(
                lambda: self.vm.login(username.value or "", password.value or ""), "Signed in."
            )

        password.on_submit = signin

        def register(_):
            name, handle, secret = (
                field("Display name"),
                field("Username"),
                field("Password", secret=True),
            )

            async def create():
                await self.vm.register(name.value or "", handle.value or "", secret.value or "")

            self.dialog("Register a student account", [name, handle, secret], create, "Register")

        if self.vm.health.get("checking"):
            return card(
                p,
                title(p, ft.Icons.ACCOUNT_CIRCLE_OUTLINED, "Connecting to the workspace"),
                ft.ProgressBar(),
                text("Checking the team's service.", color=p.muted),
            )
        if self.vm.health.get("bootstrap_available") is True:
            return self.administration.bootstrap()
        if self.vm.health.get("accounts_available") is False or self.vm.health.get("unreachable"):

            async def reconnect(_):
                await self.ui_host_check()

            reason = (
                "The server could not be reached securely."
                if self.vm.health.get("unreachable")
                else "The host is online. Its student-authored account service is unavailable."
            )
            return card(
                p,
                title(p, ft.Icons.ACCOUNT_CIRCLE_OUTLINED, "Account service unavailable"),
                text(reason, color=p.muted),
                ft.OutlinedButton("Check connection", on_click=reconnect),
            )
        if not self.vm.client.base_url:
            return card(
                p,
                title(p, ft.Icons.ACCOUNT_CIRCLE_OUTLINED, "Connect your workspace"),
                text(
                    (
                        "The host has not configured the workspace connection. Contact the team operating this site."
                        if self.vm.fixed_origin
                        else "Add the team's HTTPS server address to sign in and access your records."
                    ),
                    color=p.muted,
                ),
                ft.FilledButton(
                    "Open connection settings",
                    icon=ft.Icons.TUNE,
                    on_click=self._action("Settings"),
                ),
            )
        return card(
            p,
            title(p, ft.Icons.ACCOUNT_CIRCLE_OUTLINED, "Sign in"),
            text("Use the account for your LOOPLY server.", 14, p.muted),
            username,
            password,
            ft.Row(
                [
                    ft.FilledButton("Sign in", on_click=signin),
                    ft.TextButton("Register", on_click=register),
                ],
                wrap=True,
            ),
        )

    def overview(self):
        """Display a recycling summary or a public introduction before sign-in."""
        p = self.colors
        account = (
            self.vm.snapshot.get("student_name")
            or self.vm.snapshot.get("display_name")
            or "Your workspace"
        )
        if self.vm.signed_in:
            headline, caption = account, "Your recycling activity and academic incentives."
        else:
            headline, caption = (
                "Return. Reuse. Reward.",
                "Turn accepted plastic bottles into EcoPoints for instructor-approved academic incentives.",
            )
        hero = ft.Container(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.RECYCLING, size=22, color="#CAEFA7"),
                            text("CCS RECYCLING PROGRAM", 12, "#CAEFA7", bold=True),
                        ]
                    ),
                    text(headline, 32 if self.wide else 25, "#FFFFFF", bold=True),
                    text(caption, 15, "#E0EDE1"),
                ],
                spacing=8,
            ),
            bgcolor="#244F38",
            padding=20,
            border_radius=16,
        )
        if self.vm.signed_in:
            summary = ft.DataTable(
                columns=[
                    ft.DataColumn(text("Metric", 13)),
                    ft.DataColumn(text("Total", 13), numeric=True),
                ],
                rows=[
                    ft.DataRow(
                        cells=[ft.DataCell(text(k, 14)), ft.DataCell(text(f"{v:,}", 15, bold=True))]
                    )
                    for k, v in self.vm.summary.items()
                ],
                horizontal_margin=6,
                column_spacing=18,
            )
            account_card = card(
                p, title(p, ft.Icons.SPACE_DASHBOARD_OUTLINED, "Activity summary"), summary
            )
        else:
            account_card = self._account()
        estimate = self.estimator()
        paired = (
            ft.Row(
                [ft.Container(account_card, expand=True), ft.Container(estimate, expand=True)],
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
            if self.wide
            else ft.Column([account_card, estimate], spacing=14)
        )
        return ft.Column([hero, paired, *self.records.undo()], spacing=14)

    def settings(self):
        """Edit device-scoped preferences and the server used for sign-in."""
        p = self.colors
        prefs = self.vm.prefs

        def select(label, choices, key):
            return picker(label, [(s, s) for s in choices], prefs[key])

        server = field(
            "Workspace connection" if self.vm.hosted else "HTTPS server address",
            "This host" if self.vm.hosted else prefs["server"],
        )
        server.read_only = self.vm.fixed_origin
        ca = ft.TextField(
            label="Classroom CA certificate (optional)", multiline=True, min_lines=2, max_lines=5,
            value=self.vm.client.ca_pem, visible=not self.vm.fixed_origin,
            hint_text="Paste the public certificate supplied by your team",
        )

        def clear_previous_trust(_):
            if (server.value or "").strip().rstrip("/") != self.vm.client.ca_origin:
                ca.value = ""
                ca.update()

        server.on_change = clear_previous_trust
        theme = select("Appearance", ["Light", "Dark"], "theme")
        order = select("Record order", ["Newest first", "Oldest first"], "order")
        status = select(
            "Default request filter",
            ["All", "Draft", "Submitted", "Approved", "Applied", "Rejected", "Cancelled"],
            "filter",
        )

        async def save(_):
            async def apply():
                self.vm.set_preferences(theme.value, order.value, status.value, server.value or "",
                                        ca_pem=ca.value or "", ca_for=server.value or "")
                for key, value in self.vm.prefs.items():
                    if key in {"server", "trust"} and self.vm.fixed_origin:
                        continue
                    if await self.preferences.set("looply." + key, value) is False:
                        raise ClientError("Preferences could not be saved on this device.")

            await self.perform(apply, "Device preferences saved.")
            if not self.vm.signed_in:
                await self.vm.check_host()

        controls = [
            card(
                p,
                title(p, ft.Icons.TUNE, "Device preferences"),
                theme,
                order,
                status,
                server,
                ca,
                text(
                    "The workspace host configures the browser server address."
                    if self.vm.fixed_origin
                    else "Changing servers signs you out of this device.",
                    13,
                    p.muted,
                ),
                ft.FilledButton("Save preferences", on_click=save),
            )
        ]
        if self.vm.signed_in:

            async def logout(_):
                await self.perform(self.vm.logout, "Signed out.")

            async def sync(_):
                await self.perform(self.vm.sync, "Workspace reopened.")

            controls.append(
                card(
                    p,
                    title(p, ft.Icons.PERSON_OUTLINE, "Account"),
                    ft.Row(
                        [
                            ft.OutlinedButton("Reopen workspace", on_click=sync),
                            ft.OutlinedButton("Sign out", on_click=logout),
                        ],
                        wrap=True,
                    ),
                )
            )
        for section in self.vm.visible_sections[5:]:
            controls.append(ft.OutlinedButton(section, on_click=self._action(section)))
        controls.append(
            ft.TextButton(
                "About LOOPLY", icon=ft.Icons.INFO_OUTLINE, on_click=self._action("About")
            )
        )
        return ft.Column(controls, spacing=14)

    def about(self):
        """Identify the application, its prototype scope, version, and creators."""
        p = self.colors
        return ft.Column(
            [
                card(
                    p,
                    title(p, ft.Icons.RECYCLING, APP_NAME),
                    text("Return. Reuse. Reward.", 20, p.ink, bold=True),
                    text(
                        "A plastic bottle recycling and academic incentive prototype for the College of Computer "
                        "Studies at Camarines Sur Polytechnic Colleges.",
                        color=p.muted,
                    ),
                    text("Version " + VERSION, 14, p.accent, bold=True),
                ),
                card(
                    p,
                    title(p, ft.Icons.SCHOOL_OUTLINED, "Team 2"),
                    *[text(member, color=p.ink) for member in TEAM],
                ),
                ft.TextButton(
                    "Back to settings", icon=ft.Icons.ARROW_BACK, on_click=self._action("Settings")
                ),
            ],
            spacing=14,
        )
