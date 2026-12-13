"""Trusted demo gateway for the LOOPLY offline SQLite profile."""

import logging
import os
import re
from datetime import UTC, datetime
from uuid import uuid4

from data.repositories import BusinessError
from security import audit, auth, rbac
from services.business import apply_business_command
from services.contracts import Payload, ServiceFailure

LOGGER = logging.getLogger("looply.security")
USERNAME = re.compile(r"^[a-z0-9][a-z0-9._-]{2,39}$")
ACTIVE = {"active", "approved"}
DEMO_ACCOUNTS = (
    ("leaf.student", "Leaf Student", "student"),
    ("fern.checker", "Fern Checker", "checker"),
    ("reed.instructor", "Reed Instructor", "instructor"),
    ("pine.admin", "Pine Administrator", "administrator"),
    ("mint.auditor", "Mint Auditor", "auditor"),
)


def _text(value, label, limit=160):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ServiceFailure(422, f"Enter a valid {label}.")
    return value.strip()


def _username(value):
    value = _text(value, "username", 40).casefold()
    if not USERNAME.fullmatch(value):
        raise ServiceFailure(422, "Use 3–40 lowercase letters, digits, dots, dashes or underscores.")
    return value


def _account_id(row):
    return str(row.get("id") or row.get("account_id") or "")


def _roles(row):
    if not isinstance(row, dict):
        return []
    roles = row.get("roles")
    if roles:
        return rbac.normalize_roles(roles)
    role = row.get("role")
    return rbac.normalize_roles(role)


def _status(row):
    return str(row.get("status") or "").casefold()


def _when(value):
    if not value:
        return ""
    return str(value)


class DemoGateway:
    """Implement the host protocol with the offline SQLite repository."""

    def __init__(self, store=None, store_factory=None, *, seed=True, password=None,
                 throttle=None):
        self._store = store
        self._store_factory = store_factory
        self._unavailable = None
        self._throttle = throttle or auth.LoginThrottle()
        self._seed_password = password or os.getenv("LOOPLY_DEMO_PASSWORD", "")
        if store is None and store_factory is None:
            try:
                from data.demo_db import connect_demo
                from data.sqlite_repository import SQLiteBusinessRepository
            except ModuleNotFoundError:
                self._unavailable = "The offline demo database is not available yet."
            else:
                try:
                    probe = connect_demo()
                    probe.close()
                except Exception as exc:  # noqa: BLE001 -- deferred host startup failure
                    LOGGER.warning("Offline demo database could not start (%s).", type(exc).__name__)
                    self._unavailable = "The offline demo database could not start."
                else:
                    self._store_factory = lambda actor_id=None: SQLiteBusinessRepository(
                        connect_demo(), actor_id
                    )
        if seed and not self._unavailable and self._seed_password:
            try:
                self._seed_demo()
            except Exception as exc:  # noqa: BLE001 -- seed failure must not crash the host
                LOGGER.warning("Demo seed failed (%s).", type(exc).__name__)

    # ------------------------------------------------------------------ store
    def _repo(self, actor_id=None):
        if self._unavailable:
            raise ServiceFailure(503, self._unavailable)
        if self._store_factory is not None:
            return self._store_factory(actor_id)
        if self._store is not None:
            if actor_id is not None and hasattr(self._store, "actor_id"):
                self._store.actor_id = actor_id
            return self._store
        raise ServiceFailure(503, "The offline demo database is not available yet.")

    @staticmethod
    def _method(store, name):
        method = getattr(store, name, None)
        if not callable(method):
            raise ServiceFailure(503, "The offline demo database is missing a required operation.")
        return method

    def _accounts(self):
        store = self._repo(None)
        rows = self._method(store, "list_accounts")()
        for row in rows:
            row["roles"] = self._method(store, "list_roles")(_account_id(row))
        return rows

    def _account_by_username(self, username):
        store = self._repo(None)
        row = self._method(store, "get_account_by_username")(username)
        if row is not None:
            row["roles"] = self._method(store, "list_roles")(_account_id(row))
        return row

    def _account_by_id(self, account_id):
        store = self._repo(None)
        row = self._method(store, "get_account_by_id")(account_id)
        if row is not None:
            row["roles"] = self._method(store, "list_roles")(_account_id(row))
        return row

    def _sessions(self):
        return self._repo(None)

    def _permissions(self, roles):
        """Load role grants from the store, falling back only when no grant rows exist."""
        try:
            store = self._repo(None)
        except ServiceFailure:
            return None
        method = getattr(store, "list_permissions", None)
        if not callable(method):
            return None
        mapping = {}
        try:
            for role in rbac.normalize_roles(roles):
                mapping[role] = {str(value) for value in method(role)}
        except Exception as exc:  # noqa: BLE001 -- fail closed if the permission store breaks
            LOGGER.warning("Role permissions could not be loaded (%s).", type(exc).__name__)
            return {}
        return mapping if any(mapping.values()) else None

    def _audit_rows(self, limit=200):
        store = self._repo(None)
        return self._method(store, "list_audit")(limit)

    def _append_audit(self, actor_id, action, object_name, outcome):
        store = self._repo(None)
        append = self._method(store, "append_audit")
        at = datetime.now(UTC).isoformat()
        rows = self._audit_rows(1)
        previous = _when(rows[0].get("entry_hash")) if rows else ""
        try:
            key = audit.load_key()
        except OSError as exc:
            raise ServiceFailure(503, "The audit key is unavailable.") from exc
        entry = audit.chain_hash(previous, actor_id, action, object_name, outcome, at, key)
        try:
            append(
                actor_id,
                action,
                object_name,
                outcome,
                at=at,
                prev_hash=previous,
                entry_hash=entry,
            )
        except TypeError:
            append(actor_id, action, object_name, outcome)

    # ------------------------------------------------------------------ auth
    def bootstrap_available(self) -> bool:
        try:
            return not self._accounts()
        except ServiceFailure:
            return False

    def bootstrap(self, fields: Payload) -> Payload:
        if self._accounts():
            raise ServiceFailure(409, "This host already has an administrator.")
        display = _text(fields.get("display_name"), "display name", 120)
        username = _username(fields.get("username"))
        try:
            password_hash = auth.hash_password(fields.get("password") or "")
        except ValueError as exc:
            raise ServiceFailure(422, str(exc)) from exc
        account_id = str(uuid4())
        store = self._repo(None)
        self._method(store, "create_account")(
            account_id, username, display, password_hash, "active"
        )
        self._method(store, "assign_role")(account_id, "administrator")
        self._append_audit(account_id, "account.bootstrap", username, "success")
        return {"account_id": account_id}

    def register(self, fields: Payload) -> Payload:
        display = _text(fields.get("display_name"), "display name", 120)
        username = _username(fields.get("username"))
        if self._account_by_username(username):
            raise ServiceFailure(409, "That username is already in use.")
        try:
            password_hash = auth.hash_password(fields.get("password") or "")
        except ValueError as exc:
            raise ServiceFailure(422, str(exc)) from exc
        account_id = str(uuid4())
        store = self._repo(None)
        self._method(store, "create_account")(
            account_id, username, display, password_hash, "pending"
        )
        self._method(store, "assign_role")(account_id, "student")
        self._append_audit(account_id, "account.register", username, "pending")
        return {"account_id": account_id}

    def login(self, fields: Payload) -> Payload:
        username = str(fields.get("username") or "").strip().casefold()
        password = fields.get("password")
        key = username or "<missing>"
        if self._throttle.locked(key):
            self._append_audit("anonymous", "session.login", key, "denied")
            raise ServiceFailure(429, "Too many sign-in attempts. Try again later.")
        account = self._account_by_username(username) if username else None
        stored_hash = account.get("password_hash") if account else auth.DUMMY_PASSWORD_HASH
        accepted = auth.verify_password(password or "", stored_hash or "")
        if not account or not accepted:
            self._throttle.failure(key)
            self._append_audit(
                _account_id(account) if account else "anonymous",
                "session.login",
                username or "unknown",
                "denied",
            )
            raise ServiceFailure(401, "The username or password was not accepted.")
        account_id = _account_id(account)
        if _status(account) not in ACTIVE:
            self._append_audit(account_id, "session.login", username, "denied")
            raise ServiceFailure(403, "This account is not active yet.")
        if auth.needs_rehash(account.get("password_hash")):
            try:
                upgraded = auth.hash_password(password)
            except ValueError:
                pass
            else:
                self._method(self._repo(None), "set_password_hash")(account_id, upgraded)
        self._throttle.success(key)
        token = auth.new_token()
        store = self._sessions()
        self._method(store, "create_session")(
            auth.token_hash(token), account_id, auth.session_expiry()
        )
        self._append_audit(account_id, "session.login", username, "success")
        return {"token": token, "account_id": account_id}

    def logout(self, credential: str) -> Payload:
        if credential:
            store = self._sessions()
            token = auth.token_hash(credential.removeprefix("Bearer ").strip())
            row = self._method(store, "find_session")(token)
            if row:
                self._append_audit(_account_id(row), "session.logout", "session", "success")
                self._method(store, "revoke_session")(token)
        return {}

    def _session(self, credential: str) -> dict:
        credential = str(credential or "").removeprefix("Bearer ").strip()
        if not credential:
            raise ServiceFailure(401, "Sign in to continue.")
        store = self._sessions()
        row = self._method(store, "find_session")(auth.token_hash(credential))
        if not row or row.get("revoked_at") or auth.expired(row.get("expires_at")):
            raise ServiceFailure(401, "Your session has ended. Sign in again.")
        account = self._account_by_id(_account_id(row))
        if not account or _status(account) not in ACTIVE:
            raise ServiceFailure(401, "Your account is not available. Sign in again.")
        return account

    # --------------------------------------------------------------- workspace
    def workspace(self, credential: str) -> Payload:
        account = self._session(credential)
        account_id = _account_id(account)
        roles = _roles(account)
        permissions = self._permissions(roles)
        capabilities = sorted(rbac.capabilities_for(roles, permissions))
        store = self._repo(account_id)
        is_student = "student" in roles
        is_instructor = "instructor" in roles and "administrator" not in roles
        can_read_all = bool({"administrator", "auditor", "checker"} & set(roles))

        try:
            submissions = self._method(store, "list_submissions")(
                account_id if is_student else None
            )
            incentives = self._method(store, "list_incentives")(
                instructor_id=account_id if is_instructor else None
            )
            requests = self._method(store, "list_requests")(
                account_id if is_student else None,
                instructor_id=account_id if is_instructor else None,
            )
            ledger = (
                self._method(store, "list_ledger")(account_id)
                if is_student
                else self._method(store, "list_ledger")()
                if can_read_all
                else []
            )
        except TypeError as exc:
            raise ServiceFailure(503, "The offline demo database is not compatible yet.") from exc

        accounts = []
        if "account.read" in capabilities:
            accounts = self._accounts()
        names = {_account_id(row): row.get("display_name") or row.get("username") for row in accounts}
        for row in submissions:
            row["allowed_actions"] = rbac.allowed_actions(
                roles, "submission", row, account_id, capabilities
            )
            row["student_name"] = names.get(str(row.get("student_id")), row.get("student_id"))
        for row in incentives:
            row["allowed_actions"] = rbac.allowed_actions(
                roles, "incentive", row, account_id, capabilities
            )
        for row in requests:
            row["allowed_actions"] = rbac.allowed_actions(
                roles, "request", row, account_id, capabilities
            )
            row["allowed_targets"] = list(
                rbac.allowed_targets(roles, row, account_id, capabilities)
            )
            row["student_name"] = names.get(str(row.get("student_id")), row.get("student_id"))

        eligible = []
        if "student.read" in capabilities:
            eligible = [
                {
                    "id": _account_id(row),
                    "display_name": row.get("display_name") or row.get("username"),
                    "username": row.get("username"),
                }
                for row in self._accounts()
                if "student" in _roles(row) and _status(row) in ACTIVE
            ]

        account_rows = []
        if "account.read" in capabilities:
            for row in accounts:
                row = dict(row)
                row.pop("password_hash", None)
                row["role"] = rbac.primary_role(_roles(row))
                row["roles"] = _roles(row)
                row["version"] = row.get("version", 1)
                row["allowed_actions"] = rbac.account_actions(roles, row, capabilities)
                account_rows.append(row)

        audit_events = []
        if "audit.read" in capabilities:
            for row in self._audit_rows(200):
                audit_events.append(
                    {
                        "id": row.get("id"),
                        "timestamp": row.get("at") or row.get("timestamp"),
                        "actor": row.get("actor_id") or row.get("actor"),
                        "action": row.get("action"),
                        "outcome": row.get("outcome"),
                        "object": row.get("object") or row.get("object_name"),
                    }
                )

        balance = sum(int(row.get("amount") or 0) for row in ledger)
        bottles = sum(int(row.get("accepted") or 0) for row in submissions)
        participation = len(
            {
                str(row.get("student_id"))
                for row in submissions
                if int(row.get("accepted") or 0) > 0 and row.get("student_id")
            }
        )
        undo = []
        try:
            for change in self._method(store, "list_changes")(account_id):
                kind = str(change.get("kind") or "")
                action = str(change.get("action") or "")
                requires = False
                if kind == "request" and action == "transition":
                    try:
                        current = self._record(store, "request", change.get("record_id"))
                        requires = current.get("status") == "applied"
                    except ServiceFailure:
                        requires = False
                undo.append(
                    {
                        "id": change.get("undo_id") or change.get("id"),
                        "label": action.replace("_", " ").title() or "Change",
                        "kind": kind or "request",
                        "requires_external_reversal": requires,
                    }
                )
        except ServiceFailure:
            pass

        return {
            "account_id": account_id,
            "username": account.get("username"),
            "display_name": account.get("display_name") or account.get("username"),
            "role": rbac.primary_role(roles),
            "roles": roles,
            "capabilities": capabilities,
            "submissions": submissions,
            "incentives": incentives,
            "requests": requests,
            "ledger": ledger,
            "balance": balance,
            "bottles": bottles,
            "participation": participation,
            "eligible_students": eligible,
            "accounts": account_rows,
            "assignable_roles": rbac.assignable_roles(roles, capabilities),
            "audit_events": audit_events,
            "undo_operations": undo,
        }

    # ----------------------------------------------------------------- command
    def command(self, credential: str, operation: str, fields: Payload) -> Payload:
        account = self._session(credential)
        account_id = _account_id(account)
        roles = _roles(account)
        permissions = self._permissions(roles)
        if not isinstance(operation, str) or not operation:
            raise ServiceFailure(422, "Unknown business command.")
        if not isinstance(fields, dict):
            raise ServiceFailure(422, "Expected a form with named fields.")
        try:
            if operation.startswith("account."):
                result = self._account_command(account, roles, operation, fields, permissions)
            elif operation == "audit.verify":
                result = self._audit_verify(roles, permissions)
            else:
                result = self._business_command(
                    account_id, roles, operation, fields, permissions
                )
        except BusinessError as exc:
            self._audit_denial(account_id, operation, fields)
            raise ServiceFailure(400, str(exc)) from exc
        except ValueError as exc:
            self._audit_denial(account_id, operation, fields)
            raise ServiceFailure(422, str(exc)) from exc
        except ServiceFailure:
            self._audit_denial(account_id, operation, fields)
            raise
        except Exception as exc:
            self._audit_denial(account_id, operation, fields, "error")
            LOGGER.exception("Gateway command failed (%s)", type(exc).__name__)
            raise ServiceFailure(503, "The operation could not be completed.") from exc
        self._append_audit(account_id, operation, str(result.get("id") or operation), "allowed")
        return result

    def _audit_denial(self, actor_id, operation, fields, outcome="denied"):
        """Record a refused command without masking the original public failure."""
        target = fields.get("id") or fields.get("username") or operation
        try:
            self._append_audit(actor_id, operation, str(target), outcome)
        except Exception as exc:  # noqa: BLE001 -- the original failure is more useful
            LOGGER.warning("Denial audit could not be recorded (%s).", type(exc).__name__)

    def _business_command(self, account_id, roles, operation, fields, permissions=None):
        if operation not in {
            "submission.create",
            "submission.update",
            "submission.delete",
            "submission.verify",
            "incentive.create",
            "incentive.update",
            "incentive.delete",
            "request.create",
            "request.update",
            "request.delete",
            "request.transition",
            "change.undo",
        }:
            raise ServiceFailure(400, "Unknown business command.")
        if not rbac.can(roles, operation, permissions):
            raise ServiceFailure(403, "Your account cannot perform this action.")
        store = self._repo(account_id)
        student_id = None
        if operation in {"submission.create", "request.create"}:
            if "student" in roles:
                student_id = account_id
            else:
                student_id = self._eligible_student(fields.pop("student_id", None))
        elif operation in {"submission.update", "submission.delete", "submission.verify"}:
            row = self._record(store, "submission", fields.get("id"))
            if "student" in roles and (
                str(row.get("student_id")) != account_id or row.get("status") != "pending"
            ):
                raise ServiceFailure(403, "You may only change your own pending hand-ins.")
            if operation == "submission.verify" and "checker" not in roles and "administrator" not in roles:
                raise ServiceFailure(403, "Only a checker may verify a hand-in.")
        elif operation in {"incentive.update", "incentive.delete"}:
            row = self._record(store, "incentive", fields.get("id"))
            if "instructor" in roles and str(row.get("instructor_id")) != account_id:
                raise ServiceFailure(403, "You may only change your own course offers.")
        elif operation in {"request.update", "request.delete"}:
            row = self._record(store, "request", fields.get("id"))
            if "student" in roles and (
                str(row.get("student_id")) != account_id or row.get("status") != "draft"
            ):
                raise ServiceFailure(403, "You may only change your own draft requests.")
        elif operation == "request.transition":
            row = self._record(store, "request", fields.get("id"))
            capabilities = rbac.capabilities_for(roles, permissions)
            targets = rbac.allowed_targets(roles, row, account_id, capabilities)
            if fields.get("target") not in targets:
                raise ServiceFailure(403, "This status change is unavailable.")
        return apply_business_command(store, operation, fields, student_id=student_id)

    @staticmethod
    def _record(store, kind, record_id):
        method = getattr(store, "get_record", None)
        if not callable(method):
            raise ServiceFailure(503, "The offline demo database is missing a required operation.")
        try:
            return method(kind, record_id)
        except BusinessError as exc:
            raise ServiceFailure(400, str(exc)) from exc

    def _eligible_student(self, value):
        account_id = str(value or "")
        if not account_id:
            raise ServiceFailure(422, "Select the student for this hand-in.")
        account = self._account_by_id(account_id)
        if not account or "student" not in _roles(account) or _status(account) not in ACTIVE:
            raise ServiceFailure(403, "Select an active student.")
        return account_id

    def _audit_verify(self, roles, permissions=None):
        if not rbac.can(roles, "audit.verify", permissions):
            raise ServiceFailure(403, "Your account cannot verify the audit chain.")
        try:
            key = audit.load_key()
        except OSError as exc:
            raise ServiceFailure(503, "The audit key is unavailable.") from exc
        valid, checked = audit.verify_rows(self._audit_rows(1000), key)
        return {"valid": valid, "checked": checked}

    # ----------------------------------------------------------------- accounts
    def _account_command(self, actor, roles, operation, fields, permissions=None):
        if not rbac.can(roles, operation, permissions):
            raise ServiceFailure(403, "Your account cannot manage accounts.")
        self._reauth(actor, fields.pop("reauth_password", ""))
        store = self._repo(None)
        if operation == "account.create":
            display = _text(fields.get("display_name"), "display name", 120)
            username = _username(fields.get("username"))
            role = str(fields.get("role") or "").casefold()
            if role not in rbac.ROLE_CAPABILITIES:
                raise ServiceFailure(422, "Choose a valid role.")
            if self._account_by_username(username):
                raise ServiceFailure(409, "That username is already in use.")
            try:
                password_hash = auth.hash_password(fields.get("password") or "")
            except ValueError as exc:
                raise ServiceFailure(422, str(exc)) from exc
            account_id = str(uuid4())
            self._method(store, "create_account")(
                account_id, username, display, password_hash, "pending"
            )
            self._method(store, "assign_role")(account_id, role)
            return {"id": account_id}
        account_id = str(fields.get("id") or "")
        account = self._account_by_id(account_id)
        if not account:
            raise ServiceFailure(404, "The account was not found.")
        if operation == "account.approve":
            self._method(store, "set_account_status")(account_id, "active")
        elif operation == "account.deactivate":
            self._guard_last_admin(account_id)
            self._method(store, "set_account_status")(account_id, "disabled")
        elif operation == "account.reactivate":
            self._method(store, "set_account_status")(account_id, "active")
        elif operation == "account.assign_role":
            role = str(fields.get("role") or "").casefold()
            if role not in rbac.ROLE_CAPABILITIES:
                raise ServiceFailure(422, "Choose a valid role.")
            self._method(store, "assign_role")(account_id, role)
        elif operation == "account.revoke_role":
            role = str(fields.get("role") or "").casefold()
            if role == "administrator":
                self._guard_last_admin(account_id)
            self._method(store, "revoke_role")(account_id, role)
        elif operation == "account.reset_password":
            try:
                password_hash = auth.hash_password(fields.get("new_password") or "")
            except ValueError as exc:
                raise ServiceFailure(422, str(exc)) from exc
            self._method(store, "set_password_hash")(account_id, password_hash)
        else:
            raise ServiceFailure(400, "Unknown account command.")
        return {"id": account_id}

    def _reauth(self, actor, password):
        if not auth.verify_password(password or "", actor.get("password_hash") or ""):
            raise ServiceFailure(403, "Confirm your administrator password.")

    def _guard_last_admin(self, account_id):
        accounts = self._accounts()
        admins = [
            _account_id(row)
            for row in accounts
            if "administrator" in _roles(row) and _status(row) in ACTIVE
        ]
        if account_id in admins and len(admins) <= 1:
            raise ServiceFailure(409, "The last administrator cannot be removed.")

    # -------------------------------------------------------------------- seed
    def _seed_permissions(self):
        """Install the default role grants when the backing store supports them."""
        store = self._repo(None)
        grant = getattr(store, "grant_permission", None)
        if not callable(grant):
            return
        for role, permissions in rbac.ROLE_CAPABILITIES.items():
            for permission in permissions:
                grant(role, permission)

    def _seed_demo(self):
        password = self._seed_password
        if not password:
            return
        created = {}
        for username, display, role in DEMO_ACCOUNTS:
            row = self._account_by_username(username)
            if row:
                account_id = _account_id(row)
                if not row.get("password_hash"):
                    self._method(self._repo(None), "set_password_hash")(
                        account_id, auth.hash_password(password)
                    )
                self._method(self._repo(None), "assign_role")(account_id, role)
                created[username] = account_id
                continue
            account_id = str(uuid4())
            self._method(self._repo(None), "create_account")(
                account_id, username, display, auth.hash_password(password), "active"
            )
            self._method(self._repo(None), "assign_role")(account_id, role)
            created[username] = account_id
        self._seed_permissions()
        student = created.get("leaf.student")
        checker = created.get("fern.checker")
        instructor = created.get("reed.instructor")
        if not student or not checker or not instructor:
            return
        instructor_repo = self._repo(instructor)
        self._method(instructor_repo, "enroll_student")(student)
        store = self._repo(checker)
        if not self._method(store, "list_submissions")(student):
            submission = self._method(store, "create_submission")(student, 20)
            self._method(store, "verify_submission")(
                submission["id"], submission["version"], 20
            )
        if not self._method(instructor_repo, "list_incentives")("", instructor_id=instructor):
            offer = self._method(instructor_repo, "create_incentive")(
                "Quiz 1", "CS 3110", 4, 2, 2
            )
            self._method(self._repo(student), "create_request")(student, offer["id"])


def create_gateway():
    """Create the demo gateway, or report that the offline profile is not ready."""
    gateway = DemoGateway()
    return None if gateway._unavailable else gateway
