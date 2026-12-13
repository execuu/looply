"""Exercise the trusted demo gateway without opening a window or touching a live database."""

import base64
import hashlib
from datetime import UTC, datetime

import pytest

from security import auth
from security.gateway import DemoGateway
from services.contracts import ServiceFailure


class FakeStore:
    """Small in-memory store implementing the gateway's account, session and audit contract."""

    def __init__(self):
        self.accounts = {}
        self.usernames = {}
        self.sessions = {}
        self.audit = []
        self.actor_id = None

    def list_accounts(self):
        return [dict(row, roles=list(row["roles"])) for row in self.accounts.values()]

    def get_account_by_username(self, username):
        account_id = self.usernames.get(username)
        return dict(self.accounts[account_id]) if account_id else None

    def get_account_by_id(self, account_id):
        row = self.accounts.get(str(account_id))
        return dict(row) if row else None

    def create_account(self, account_id, username, display_name, password_hash, status="pending"):
        self.accounts[str(account_id)] = {
            "id": str(account_id),
            "username": username,
            "display_name": display_name,
            "password_hash": password_hash,
            "status": status,
            "roles": [],
            "version": 1,
        }
        self.usernames[username] = str(account_id)

    def set_account_status(self, account_id, status):
        self.accounts[str(account_id)]["status"] = status
        self.accounts[str(account_id)]["version"] += 1

    def set_password_hash(self, account_id, password_hash):
        self.accounts[str(account_id)]["password_hash"] = password_hash

    def assign_role(self, account_id, role):
        roles = self.accounts[str(account_id)]["roles"]
        if role not in roles:
            roles.append(role)

    def revoke_role(self, account_id, role):
        roles = self.accounts[str(account_id)]["roles"]
        if role in roles:
            roles.remove(role)

    def list_roles(self, account_id):
        return list(self.accounts[str(account_id)]["roles"])

    def create_session(self, token_hash, account_id, expires_at):
        self.sessions[token_hash] = {
            "account_id": str(account_id),
            "expires_at": expires_at,
            "revoked_at": None,
        }

    def find_session(self, token_hash):
        return self.sessions.get(token_hash)

    def revoke_session(self, token_hash):
        if token_hash in self.sessions:
            self.sessions[token_hash]["revoked_at"] = datetime.now(UTC).isoformat()

    def append_audit(self, actor_id, action, object_name, outcome, **extra):
        self.audit.append(
            {
                "id": len(self.audit) + 1,
                "actor_id": actor_id,
                "action": action,
                "object": object_name,
                "outcome": outcome,
                "at": extra.get("at") or datetime.now(UTC).isoformat(),
                "prev_hash": extra.get("prev_hash", ""),
                "entry_hash": extra.get("entry_hash", ""),
            }
        )

    def list_audit(self, limit=200):
        return list(reversed(self.audit[-limit:]))

    def list_submissions(self, student_id=None, search=""):
        return []

    def list_incentives(self, search="", *, instructor_id=None, courses=None):
        return []

    def list_requests(self, student_id=None, search="", *, instructor_id=None, courses=None):
        return []

    def list_ledger(self, student_id=None):
        return []

    def list_changes(self, actor_id):
        return []

    def get_record(self, kind, record_id):
        return {"id": record_id, "version": 1, "status": "pending"}

    def create_submission(self, student_id, quantity):
        return {"id": 1, "version": 1, "undo_id": None}

    def verify_submission(self, id, version, accepted):
        return {"id": id, "version": version + 1, "undo_id": "00000000-0000-0000-0000-000000000001"}

    def create_incentive(self, title, course, cost, quiz_points, stock, *, minimum_bottles=0, instructor_id=None):
        return {"id": 1, "version": 1, "undo_id": None}

    def create_request(self, student_id, incentive_id):
        return {"id": 1, "version": 1, "undo_id": None}

    def transition_request(self, id, version, target):
        return {"id": id, "version": version + 1, "undo_id": None}


class PermissionStore(FakeStore):
    """In-memory store whose role grants can be changed by a test."""

    def __init__(self):
        super().__init__()
        self.permissions = {}

    def list_permissions(self, role):
        return sorted(self.permissions.get(role, set()))


PASSWORD = "correct-horse-battery"
LEGACY_PASSWORD = "legacy-correct-horse"


def legacy_hash(password):
    """Build the retired PBKDF2 representation for the upgrade test."""
    salt = b"0123456789abcdef"
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)
    return "$".join(
        (
            "pbkdf2_sha256",
            "600000",
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def gateway():
    return DemoGateway(store=FakeStore(), seed=False)


def admin_token(gateway):
    gateway.bootstrap({"display_name": "Pine Admin", "username": "pine.admin", "password": PASSWORD})
    return gateway.login({"username": "pine.admin", "password": PASSWORD})["token"]


def add_account(store, username, role, status="active"):
    account_id = f"id-{username}"
    store.create_account(account_id, username, username.replace(".", " ").title(), auth.hash_password(PASSWORD), status)
    store.assign_role(account_id, role)
    return account_id


def test_bootstrap_login_workspace_and_logout():
    service = gateway()
    assert service.bootstrap_available() is True

    service.bootstrap({"display_name": "Pine Admin", "username": "pine.admin", "password": PASSWORD})
    assert service.bootstrap_available() is False

    token = service.login({"username": "pine.admin", "password": PASSWORD})["token"]
    snapshot = service.workspace(token)
    assert snapshot["username"] == "pine.admin"
    assert snapshot["role"] == "administrator"
    assert "account.read" in snapshot["capabilities"]
    assert snapshot["accounts"][0]["username"] == "pine.admin"
    assert "password_hash" not in snapshot["accounts"][0]

    service.logout(token)
    with pytest.raises(ServiceFailure) as error:
        service.workspace(token)
    assert error.value.status == 401


def test_pending_registration_cannot_sign_in():
    service = gateway()
    service.register(
        {"display_name": "Leaf Student", "username": "leaf.student", "password": PASSWORD}
    )
    with pytest.raises(ServiceFailure) as error:
        service.login({"username": "leaf.student", "password": PASSWORD})
    assert error.value.status == 403


def test_role_capabilities_are_scoped():
    service = gateway()
    store = service._store
    admin_token(service)
    for username, role in (
        ("leaf.student", "student"),
        ("fern.checker", "checker"),
        ("reed.instructor", "instructor"),
        ("mint.auditor", "auditor"),
    ):
        add_account(store, username, role)

    student = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    student_view = service.workspace(student)
    assert "request.create" in student_view["capabilities"]
    assert "submission.verify" not in student_view["capabilities"]

    checker = service.login({"username": "fern.checker", "password": PASSWORD})["token"]
    checker_view = service.workspace(checker)
    assert "submission.verify" in checker_view["capabilities"]
    assert "request.create" not in checker_view["capabilities"]

    auditor = service.login({"username": "mint.auditor", "password": PASSWORD})["token"]
    auditor_view = service.workspace(auditor)
    assert "audit.read" in auditor_view["capabilities"]
    assert "submission.verify" not in auditor_view["capabilities"]


def test_account_management_requires_reauth_and_protects_last_admin():
    service = gateway()
    store = service._store
    token = admin_token(service)
    admin_id = store.usernames["pine.admin"]

    with pytest.raises(ServiceFailure) as error:
        service.command(
            token,
            "account.create",
            {
                "display_name": "New Checker",
                "username": "new.checker",
                "password": PASSWORD,
                "role": "checker",
                "reauth_password": "wrong-password",
            },
        )
    assert error.value.status == 403

    service.command(
        token,
        "account.create",
        {
            "display_name": "New Checker",
            "username": "new.checker",
            "password": PASSWORD,
            "role": "checker",
            "reauth_password": PASSWORD,
        },
    )
    assert store.get_account_by_username("new.checker")["status"] == "pending"

    with pytest.raises(ServiceFailure) as error:
        service.command(
            token,
            "account.deactivate",
            {"id": admin_id, "reauth_password": PASSWORD},
        )
    assert error.value.status == 409


def test_audit_verify_returns_the_chain_result():
    service = gateway()
    token = admin_token(service)
    result = service.command(token, "audit.verify", {})
    assert result["valid"] is True
    assert result["checked"] >= 2


def test_student_cannot_verify_a_submission():
    service = gateway()
    store = service._store
    admin_token(service)
    add_account(store, "leaf.student", "student")
    token = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    with pytest.raises(ServiceFailure) as error:
        service.command(
            token,
            "submission.verify",
            {"id": 1, "version": 1, "accepted": 1},
        )
    assert error.value.status == 403


def test_unknown_and_expired_sessions_are_rejected():
    service = gateway()
    with pytest.raises(ServiceFailure) as error:
        service.workspace("not-a-token")
    assert error.value.status == 401

    token = admin_token(service)
    service._store.sessions[auth.token_hash(token)]["expires_at"] = "2000-01-01T00:00:00+00:00"
    with pytest.raises(ServiceFailure) as error:
        service.workspace(token)
    assert error.value.status == 401


def test_unknown_and_wrong_password_fail_with_the_same_message_and_are_audited():
    """Login failures cannot distinguish an unknown username from a bad password."""
    service = gateway()
    add_account(service._store, "leaf.student", "student")
    with pytest.raises(ServiceFailure) as unknown:
        service.login({"username": "nobody.here", "password": PASSWORD})
    with pytest.raises(ServiceFailure) as wrong:
        service.login({"username": "leaf.student", "password": "wrong-password"})
    assert unknown.value.status == wrong.value.status == 401
    assert str(unknown.value) == str(wrong.value)
    denied = [row for row in service._store.audit if row["outcome"] == "denied"]
    assert len(denied) == 2
    assert {row["action"] for row in denied} == {"session.login"}


def test_repeated_failures_lock_the_account_until_the_interval_expires():
    """The throttle blocks even a correct password while a lockout is active."""
    now = [0.0]
    throttle = auth.LoginThrottle(
        limit=3, window=60, lockout=120, clock=lambda: now[0]
    )
    service = DemoGateway(store=FakeStore(), seed=False, throttle=throttle)
    add_account(service._store, "leaf.student", "student")
    for _ in range(3):
        with pytest.raises(ServiceFailure) as error:
            service.login({"username": "leaf.student", "password": "wrong-password"})
        assert error.value.status == 401
    with pytest.raises(ServiceFailure) as locked:
        service.login({"username": "leaf.student", "password": PASSWORD})
    assert locked.value.status == 429
    assert any(row["outcome"] == "denied" for row in service._store.audit)
    now[0] = 121
    token = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    assert token


def test_legacy_password_hash_is_upgraded_after_a_successful_login():
    """A verified PBKDF2 value is replaced with bcrypt in the account store."""
    service = gateway()
    store = service._store
    store.create_account(
        "legacy-account", "leaf.student", "Leaf Student", legacy_hash(LEGACY_PASSWORD),
        "active",
    )
    store.assign_role("legacy-account", "student")
    assert store.get_account_by_id("legacy-account")["password_hash"].startswith("pbkdf2_sha256")
    service.login({"username": "leaf.student", "password": LEGACY_PASSWORD})
    upgraded = store.get_account_by_id("legacy-account")["password_hash"]
    assert upgraded.startswith(("$2a$", "$2b$", "$2y$"))
    assert auth.verify_password(LEGACY_PASSWORD, upgraded)


def test_denied_command_is_audited_with_the_actor_and_operation():
    """A forbidden command leaves a denied row before the public failure is returned."""
    service = gateway()
    store = service._store
    admin_token(service)
    account_id = add_account(store, "leaf.student", "student")
    token = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    with pytest.raises(ServiceFailure) as denied:
        service.command(token, "submission.verify", {"id": 1, "version": 1, "accepted": 1})
    assert denied.value.status == 403
    rows = [
        row
        for row in store.audit
        if row["outcome"] == "denied" and row["action"] == "submission.verify"
    ]
    assert len(rows) == 1
    assert rows[0]["actor_id"] == account_id


def test_database_permission_changes_take_effect_without_restarting():
    """Workspace capabilities and command denial follow the current role grants."""
    store = PermissionStore()
    service = DemoGateway(store=store, seed=False)
    admin_token(service)
    add_account(store, "leaf.student", "student")
    store.permissions = {"student": {"request.read", "submission.read"}}
    token = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    view = service.workspace(token)
    assert view["capabilities"] == ["request.read", "submission.read"]
    with pytest.raises(ServiceFailure) as denied:
        service.command(token, "request.create", {"incentive_id": 1})
    assert denied.value.status == 403

    store.permissions["student"].add("request.create")
    assert "request.create" in service.workspace(token)["capabilities"]
    store.permissions["student"].discard("request.read")
    assert "request.read" not in service.workspace(token)["capabilities"]
