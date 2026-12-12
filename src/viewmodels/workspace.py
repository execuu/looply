"""Presentation state and non-security rules for LOOPLY's shared workspace."""

import json
import logging
from collections.abc import Callable
from uuid import uuid4

from services.client import ClientError, LooplyClient, UnconfirmedWrite, clean_url
from viewmodels.preferences import (
    DISPLAY_DEFAULTS,
    DISPLAY_OPTIONS,
    GUEST_KEY,
    load_display,
    profile_key,
    write_setting,
)

SECTIONS = ("Overview", "Collections", "Incentives", "Settings", "About", "Accounts", "Audit")
NEXT_STATES = {
    "draft": ("submitted", "cancelled"),
    "submitted": ("approved", "rejected", "cancelled"),
    "approved": ("applied",),
}
PREF_DEFAULTS = {**DISPLAY_DEFAULTS, "server": "", "trust": ""}


CREATE_OPERATIONS = {"submission.create", "incentive.create", "request.create"}


class SavedChange(ClientError):
    """The host confirmed the change even though the subsequent refresh failed."""


def whole_number(value, name: str, minimum: int = 1) -> int:
    """Read an integer input and reject fractional, negative or blank values."""
    raw = str(value).strip()
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 9 or int(raw) < minimum:
        raise ClientError(f"{name} must be a whole number of at least {minimum}.")
    return int(raw)


def command_payload(operation: str, fields: dict) -> dict:
    """Validate a form and convert its fields to the service's expected types."""
    result = dict(fields)
    for key, name in (
        ("quantity", "Bottle count"),
        ("cost", "EcoPoint cost"),
        ("quiz_points", "Quiz points"),
        ("stock", "Available places"),
        ("minimum_bottles", "Minimum verified bottles"),
        ("incentive_id", "Incentive"),
        ("accepted", "Accepted count"),
    ):
        if key in result:
            result[key] = whole_number(
                result[key], name, 0 if key in {"accepted", "stock", "minimum_bottles"} else 1
            )
    for key in ("course", "title"):
        if key in result:
            result[key] = str(result[key]).strip()
            if not result[key]:
                raise ClientError(f"Enter the {key}.")
    if operation == "request.transition":
        current = result.pop("current_status", "")
        if result.get("target") not in NEXT_STATES.get(current, ()):
            raise ClientError("This status change is unavailable for the current request.")
    if operation == "submission.verify":
        declared = result.pop("declared_quantity", None)
        if declared is not None and result["accepted"] > declared:
            raise ClientError("Accepted bottles cannot exceed the submitted count.")
    return result


class Workspace:
    """Share one authorized snapshot, its preferences, and its derived presentation values."""

    def __init__(self, client: LooplyClient, *, fixed_origin=False, hosted=False, preference_store=None):
        self.client = client
        self.fixed_origin = fixed_origin
        self.hosted = hosted
        self.prefs = {**PREF_DEFAULTS, "server": client.base_url}
        self.preference_store = preference_store
        self._display_key = GUEST_KEY
        self._guest_display = dict(DISPLAY_DEFAULTS)
        self.section = SECTIONS[0]
        self.snapshot = {}
        self.credential = ""
        self.health = {"checking": True} if client.base_url else {}
        self.audit_result = None
        self.latest_undo = None
        self.last_estimate = None
        self._subscribers = []
        self.session_generation = 0
        self._read_sequence = 0

    def subscribe(self, listener: Callable) -> None:
        """Register a view that must redraw after a state change."""
        self._subscribers.append(listener)

    def publish(self) -> None:
        """Refresh all consumers of the current snapshot."""
        for listener in self._subscribers:
            listener()

    @property
    def signed_in(self):
        """Whether this client currently holds a server-issued session credential."""
        return bool(self.credential)

    @property
    def capabilities(self):
        """Command hints supplied by the host for rendering controls."""
        return set(self.snapshot.get("capabilities", []))

    @property
    def visible_sections(self):
        """Expose optional staff screens only when the host grants their read capabilities."""
        sections = list(SECTIONS[:5])
        if self.signed_in and "account.read" in self.capabilities:
            sections.append("Accounts")
        if self.signed_in and "audit.read" in self.capabilities:
            sections.append("Audit")
        return sections

    @property
    def summary(self):
        """Compute counts from visible records and use server-scoped aggregates."""
        submissions = self.snapshot.get("submissions", [])
        requests = self.snapshot.get("requests", [])
        return {
            "EcoPoint balance": self.snapshot.get("balance", 0),
            "Accepted bottles": self.snapshot.get(
                "bottles", sum(row.get("accepted") or 0 for row in submissions)
            ),
            "Participating students": self.snapshot.get(
                "participation",
                len(
                    {
                        row["student_id"]
                        for row in submissions
                        if (row.get("accepted") or 0) > 0 and row.get("student_id")
                    }
                ),
            ),
            "Pending requests": sum(row.get("status") == "submitted" for row in requests),
            "Applied incentives": sum(row.get("status") == "applied" for row in requests),
        }

    @property
    def undo_operations(self):
        """List the actor's reversible changes, including any freshly acknowledged action."""
        if "undo_operations" not in self.snapshot:
            return [self.latest_undo] if self.latest_undo else []
        rows = []
        for change in self.snapshot["undo_operations"]:
            identifier = change.get("id") or change.get("undo_id")
            if identifier is not None:
                rows.append({**change, "id": identifier})
        return rows

    def rows(self, kind: str, query: str = "") -> list:
        """Filter and sort the records visible to this user."""
        rows = self.snapshot.get(
            kind, self.snapshot.get("incentives", []) if kind == "offers" else []
        )
        search = query.casefold().strip()
        allowed = self.prefs.get("filter", "All").casefold()
        results = [
            row
            for row in rows
            if (kind != "requests" or allowed == "all" or row.get("status") == allowed)
            and (not search or any(search in str(v).casefold() for v in row.values()))
        ]
        return sorted(
            results, key=lambda row: int(row["id"]), reverse=self.prefs["order"] == "Newest first"
        )

    def estimate(self, value: str) -> int:
        """Estimate EcoPoints at the prototype rate without issuing any credits."""
        self.last_estimate = whole_number(value, "Accepted bottles", 0)
        self.publish()
        return self.last_estimate

    def navigate(self, section: str) -> None:
        """Switch to a known application section."""
        if section in self.visible_sections:
            self.section = section
            self.publish()

    def clear_session(self) -> None:
        """Discard private workspace data and the in-memory credential together."""
        self.session_generation += 1
        self.credential = ""
        self.snapshot = {}
        self._display_key = GUEST_KEY
        self.prefs.update(self._guest_display)
        self.latest_undo = None
        self.audit_result = None
        if self.section not in self.visible_sections:
            self.section = "Overview"
        self.publish()

    async def sync(self, *, quiet=False) -> None:
        """Publish only the newest response belonging to the current sign-in."""
        generation = self.session_generation
        self._read_sequence += 1
        sequence = self._read_sequence
        try:
            snapshot = await self.client.send("GET", "/api/workspace", credential=self.credential)
        except ClientError as error:
            if generation != self.session_generation or sequence != self._read_sequence:
                return
            if error.status in {401, 403}:
                self.clear_session()
            raise
        if generation != self.session_generation or sequence != self._read_sequence:
            return
        key = profile_key(self.client.base_url, snapshot.get("account_id"))
        if self.signed_in and key != self._display_key:
            try:
                display = await load_display(self.preference_store, key)
            except (RuntimeError, TimeoutError, OSError):
                logging.getLogger("looply.ui").info("Stored account preferences could not be read.")
                display = DISPLAY_DEFAULTS
            if generation != self.session_generation or sequence != self._read_sequence:
                return
            self._display_key = key
            self.prefs.update(display)
        changed = self.snapshot != snapshot
        self.snapshot = snapshot
        if self.section not in self.visible_sections:
            self.section = "Overview"
        if changed or not quiet:
            self.publish()

    async def login(self, username: str, password: str) -> None:
        """Exchange the sign-in form for a host session and load its workspace."""
        if not username.strip() or not password:
            raise ClientError("Enter your username and password.")
        self.session_generation += 1
        generation = self.session_generation
        result = await self.client.send(
            "POST", "/api/login", {"username": username.strip(), "password": password}
        )
        if generation != self.session_generation:
            return
        credential = result.get("token") or result.get("access_token")
        if not isinstance(credential, str) or not credential:
            raise ClientError("The server did not open a session. Contact your administrator.")
        self.credential = credential
        self.latest_undo = None
        try:
            await self.sync()
        except ClientError:
            if generation == self.session_generation:
                self.clear_session()
            raise

    async def register(self, name: str, username: str, password: str) -> None:
        """Submit a student registration to the host's registration service."""
        if not name.strip() or not username.strip() or not password:
            raise ClientError("Enter your display name, username, and password.")
        await self.client.send(
            "POST",
            "/api/register",
            {
                "display_name": name.strip(),
                "username": username.strip(),
                "password": password,
            },
        )

    async def check_host(self) -> None:
        """Read public availability, accepting only an explicit bootstrap signal."""
        origin = self.client.base_url
        if not origin:
            return
        try:
            health = await self.client.send("GET", "/api/health")
        except ClientError:
            health = {"unreachable": True}
        if self.client.base_url == origin:
            self.health = health
            self.publish()

    async def bootstrap(self, name: str, username: str, password: str) -> None:
        """Forward the first-account form for the host's one-time setup transaction."""
        if self.health.get("bootstrap_available") is not True:
            raise ClientError("This server is not offering first-run setup.")
        if not name.strip() or not username.strip() or not password:
            raise ClientError("Enter a display name, username and password.")
        await self.client.send(
            "POST",
            "/api/bootstrap",
            {
                "display_name": name.strip(),
                "username": username.strip(),
                "password": password,
            },
        )
        self.health = {}
        await self.check_host()

    async def verify_audit(self) -> None:
        """Show only the chain-verification result reported by the host."""
        generation = self.session_generation
        result = await self.execute("audit.verify", {})
        if generation != self.session_generation:
            return
        if (
            not isinstance(result, dict)
            or type(result.get("valid")) is not bool
            or type(result.get("checked")) is not int
        ):
            raise ClientError("The server did not return a verification result.")
        self.audit_result = {"valid": result["valid"], "checked": result["checked"]}
        self.publish()

    async def logout(self) -> None:
        """Ask the service to end the session and always clear private data locally."""
        credential = self.credential
        self.clear_session()
        await self.client.send("POST", "/api/logout", credential=credential)

    def form_command(self, operation: str):
        """Bind one submission intent to an open form for safe acknowledgement retries."""
        identifier = str(uuid4()) if operation in CREATE_OPERATIONS else None
        uncertain_fields = None
        generation = self.session_generation

        async def submit(fields):
            nonlocal uncertain_fields
            if generation != self.session_generation:
                raise ClientError("Your account changed. Close this form and sign in again.")
            if identifier is None:
                return await self.execute(operation, fields)
            payload = command_payload(operation, fields)
            if uncertain_fields is not None and payload != uncertain_fields:
                raise ClientError(
                    "This entry may already be saved. Check your records before starting a new entry with different details."
                )
            try:
                return await self.execute(operation, {**payload, "client_request_id": identifier})
            except UnconfirmedWrite as exc:
                uncertain_fields = payload
                raise ClientError(
                    "The server could not confirm this entry. Retry this form unchanged to retrieve its receipt, or check your records before starting a new entry."
                ) from exc

        return submit

    async def execute(self, operation: str, fields: dict) -> dict | None:
        """Submit a business command and refresh the views observing the workspace."""
        generation = self.session_generation
        payload = command_payload(operation, fields)
        if operation == "submission.create" and "eligible_students" in self.snapshot:
            choices = {str(row["id"]) for row in self.snapshot["eligible_students"]}
            if str(payload.get("student_id") or "") not in choices:
                raise ClientError("Select the student handing in the bottles.")
        try:
            result = await self.client.send(
                "POST", "/api/commands/" + operation, payload, self.credential
            )
        except ClientError as error:
            if error.status == 401 and generation == self.session_generation:
                self.clear_session()
            raise
        if generation != self.session_generation:
            return
        if operation == "change.undo":
            self.latest_undo = None
        elif result.get("undo_id") is not None:
            self.latest_undo = {"id": result["undo_id"], "label": operation.replace(".", " ")}
        try:
            await self.sync()
        except ClientError as error:
            raise SavedChange(
                "The server saved your change. The workspace will refresh when the connection returns."
            ) from error

        return result

    async def load_guest_settings(self, legacy: dict) -> None:
        """Use earlier device-wide display settings only for the guest profile."""
        fallback = {
            key: legacy[key] if legacy.get(key) in choices else DISPLAY_DEFAULTS[key]
            for key, choices in DISPLAY_OPTIONS.items()
        }
        self._guest_display = await load_display(self.preference_store, GUEST_KEY, fallback)
        self.restore_preferences({**legacy, **self._guest_display})

    async def save_settings(self, theme, order, status, server, **connection):
        """Persist display choices for the form's original account and connection locally."""
        key = self._display_key
        if self.signed_in and key in (None, GUEST_KEY):
            raise ClientError("Reopen your account workspace before saving personal settings.")
        self.set_preferences(theme, order, status, server, **connection)
        display = {"theme": theme, "order": order, "filter": status}
        if key != self._display_key:
            # Changing the server signs out; show the guest's settings immediately.
            self.prefs.update(self._guest_display)
            self.publish()
        store = self.preference_store
        if store is None:
            raise ClientError("Local preference storage is unavailable.")
        device = {k: self.prefs[k] for k in ("server", "trust")}
        await write_setting(store, key, json.dumps(display))
        if key == GUEST_KEY:
            self._guest_display = display
        if not self.fixed_origin:
            for name, value in device.items():
                await write_setting(store, "looply." + name, value)

    def restore_preferences(self, values: dict) -> None:
        """Restore additional trust only when the saved origin matches the saved server."""
        try:
            trust = json.loads(values.get("trust") or "{}") if not self.fixed_origin else {}
        except (ValueError, TypeError):
            trust = {}
        if not isinstance(trust, dict) or not all(isinstance(v, str) for v in trust.values()):
            trust = {}
        self.set_preferences(values["theme"], values["order"], values["filter"], values["server"],
                             ca_pem=trust.get("pem", ""), ca_for=trust.get("origin", ""))

    def set_preferences(self, theme: str, order: str, status: str, server: str,
                        *, ca_pem: str | None = None, ca_for: str = "") -> None:
        """Apply validated device preferences and disconnect before changing origin."""
        normalized = self.client.base_url if self.fixed_origin else clean_url(server)
        display = {"theme": theme, "order": order, "filter": status}
        if any(value not in DISPLAY_OPTIONS[key] for key, value in display.items()):
            raise ClientError("Select a supported theme, order and request filter.")
        if self.fixed_origin:
            ca_pem = ""
        elif ca_pem is None:
            ca_pem = self.client.ca_pem if normalized == self.client.ca_origin else ""
        elif ca_pem and normalized != clean_url(ca_for):
            ca_pem = ""
        changed = normalized != self.client.base_url or ca_pem.strip() != self.client.ca_pem
        if changed:
            self.client.configure(normalized, ca_pem)
            self.health = {"checking": True} if normalized else {}
            self.clear_session()
        trust = json.dumps({"origin": normalized, "pem": self.client.ca_pem}) if self.client.ca_pem else ""
        self.prefs.update(theme=theme, order=order, filter=status, server=normalized, trust=trust)
        self.publish()
