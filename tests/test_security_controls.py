"""Regression tests for the CS 319 security controls added to the demo gateway."""

import base64
import hashlib
import secrets
import sqlite3

import pytest

from security import audit, auth
from security.gateway import DemoGateway
from services.contracts import ServiceFailure

PASSWORD = "correct-horse-battery"


class FakeStore:
    """Minimal account/session store used by the focused security tests."""

    def __init__(self):
        self.accounts = {}
        self.usernames = {}
        self.sessions = {}
        self.audit = []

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

    def set_password_hash(self, account_id, password_hash):
        self.accounts[str(account_id)]["password_hash"] = password_hash

    def assign_role(self, account_id, role):
        if role not in self.accounts[str(account_id)]["roles"]:
            self.accounts[str(account_id)]["roles"].append(role)

    def revoke_role(self, account_id, role):
        if role in self.accounts[str(account_id)]["roles"]:
            self.accounts[str(account_id)]["roles"].remove(role)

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
            self.sessions[token_hash]["revoked_at"] = "now"

    def append_audit(self, actor_id, action, object_name, outcome, **extra):
        self.audit.append(
            {
                "id": len(self.audit) + 1,
                "actor_id": actor_id,
                "action": action,
                "object": object_name,
                "outcome": outcome,
                "at": extra.get("at") or "2026-12-13T00:00:00+00:00",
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
        return {"id": id, "version": version + 1, "undo_id": None}

    def create_incentive(self, title, course, cost, quiz_points, stock, *, minimum_bottles=0, instructor_id=None):
        return {"id": 1, "version": 1, "undo_id": None}

    def create_request(self, student_id, incentive_id):
        return {"id": 1, "version": 1, "undo_id": None}

    def transition_request(self, id, version, target):
        return {"id": id, "version": version + 1, "undo_id": None}


def _legacy_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return "$".join(
        (
            "pbkdf2_sha256",
            "100000",
            base64.urlsafe_b64encode(salt).decode(),
            base64.urlsafe_b64encode(digest).decode(),
        )
    )


def test_new_password_hashes_are_bcrypt():
    encoded = auth.hash_password(PASSWORD)
    assert encoded.startswith("$2b$")
    assert auth.verify_password(PASSWORD, encoded) is True
    assert auth.verify_password("wrong-password", encoded) is False


def test_legacy_hash_verifies_and_is_upgraded_on_login():
    store = FakeStore()
    service = DemoGateway(store=store, seed=False)
    store.create_account("admin-id", "admin", "Admin", _legacy_hash(PASSWORD), "active")
    store.assign_role("admin-id", "administrator")

    token = service.login({"username": "admin", "password": PASSWORD})["token"]
    assert token
    assert store.get_account_by_username("admin")["password_hash"].startswith("$2b$")


def test_login_locks_after_five_failures():
    store = FakeStore()
    service = DemoGateway(store=store, seed=False)
    service.bootstrap({"display_name": "Admin", "username": "admin", "password": PASSWORD})

    for _ in range(4):
        with pytest.raises(ServiceFailure) as error:
            service.login({"username": "admin", "password": "wrong-password"})
        assert error.value.status == 401

    with pytest.raises(ServiceFailure) as error:
        service.login({"username": "admin", "password": "wrong-password"})
    assert error.value.status == 429

    with pytest.raises(ServiceFailure) as error:
        service.login({"username": "admin", "password": PASSWORD})
    assert error.value.status == 429
    assert any(
        row["action"] == "session.login" and row["outcome"] in {"denied", "locked"}
        for row in store.audit
    )


def test_inactive_login_is_audited_as_denied():
    """A correct password for a pending account still produces a denied event."""
    store = FakeStore()
    service = DemoGateway(store=store, seed=False)
    store.create_account(
        "pending-id", "pending.user", "Pending User", auth.hash_password(PASSWORD), "pending"
    )
    store.assign_role("pending-id", "student")
    with pytest.raises(ServiceFailure) as error:
        service.login({"username": "pending.user", "password": PASSWORD})
    assert error.value.status == 403
    assert any(
        row["action"] == "session.login" and row["outcome"] == "denied"
        for row in store.audit
    )


def test_permissions_are_read_from_the_database(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", PASSWORD)
    service = DemoGateway()
    token = service.login({"username": "leaf.student", "password": PASSWORD})["token"]
    assert "submission.read" in service.workspace(token)["capabilities"]

    connection = service._repo(None).connection
    connection.execute(
        "DELETE FROM role_permissions WHERE role='student' AND permission='submission.read'"
    )
    connection.commit()

    assert service._can(["student"], "submission.read") is False
    assert "submission.read" not in service.workspace(token)["capabilities"]

    connection.execute("DELETE FROM role_permissions WHERE role='student'")
    connection.commit()
    assert service._can(["student"], "submission.read") is False
    assert service.workspace(token)["capabilities"] == []


def test_confidential_display_is_encrypted_and_masked(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", PASSWORD)
    service = DemoGateway()
    token = service.login({"username": "pine.admin", "password": PASSWORD})["token"]
    view = service.workspace(token)
    account = next(row for row in view["accounts"] if row["username"] == "leaf.student")
    assert account["display_name"] == "Leaf Student"
    assert account["display_name_masked"] == "L***"
    assert "password_hash" not in account

    connection = service._repo(None).connection
    stored = connection.execute(
        "SELECT display_name FROM accounts WHERE username='leaf.student'"
    ).fetchone()["display_name"]
    ciphertext = connection.execute(
        """SELECT ciphertext FROM confidential_fields
           WHERE account_id=(SELECT account_id FROM accounts WHERE username='leaf.student')
           AND field='display_name'"""
    ).fetchone()["ciphertext"]
    assert stored == "Protected"
    assert "Leaf Student" not in ciphertext
    assert service._cipher.decrypt(ciphertext) == "Leaf Student"


def test_backup_preserves_identity_audit_and_confidential_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", PASSWORD)
    service = DemoGateway()
    token = service.login({"username": "pine.admin", "password": PASSWORD})["token"]
    service.command(token, "audit.verify", {})

    source = service._repo(None).connection
    restored = sqlite3.connect(tmp_path / "restored.db")
    restored.row_factory = sqlite3.Row
    try:
        source.backup(restored)
        assert restored.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] >= 5
        assert restored.execute("SELECT COUNT(*) FROM account_roles").fetchone()[0] >= 5
        assert restored.execute("SELECT COUNT(*) FROM role_permissions").fetchone()[0] >= 12
        assert restored.execute("SELECT COUNT(*) FROM confidential_fields").fetchone()[0] >= 5
        rows = [
            dict(row)
            for row in restored.execute("SELECT * FROM audit_log ORDER BY id").fetchall()
        ]
        assert rows
        assert audit.verify_rows(rows, service._audit_key)[0] is True
    finally:
        restored.close()


def test_invalid_token_and_privileged_command_are_rejected():
    store = FakeStore()
    service = DemoGateway(store=store, seed=False)
    admin = service.bootstrap(
        {"display_name": "Admin", "username": "admin", "password": PASSWORD}
    )["account_id"]
    service.login({"username": "admin", "password": PASSWORD})

    store.create_account("student-id", "student", "Student", auth.hash_password(PASSWORD), "active")
    store.assign_role("student-id", "student")
    student_token = service.login({"username": "student", "password": PASSWORD})["token"]

    with pytest.raises(ServiceFailure) as error:
        service.workspace("not-a-valid-token")
    assert error.value.status == 401

    with pytest.raises(ServiceFailure) as error:
        service.command(
            student_token,
            "account.approve",
            {"id": admin, "reauth_password": PASSWORD},
        )
    assert error.value.status == 403
    assert any(
        row["action"] == "account.approve" and row["outcome"] == "denied"
        for row in store.audit
    )


def test_hmac_chain_detects_tampering(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.setenv("LOOPLY_DEMO_PASSWORD", PASSWORD)
    service = DemoGateway()
    token = service.login({"username": "pine.admin", "password": PASSWORD})["token"]

    result = service.command(token, "audit.verify", {})
    assert result["valid"] is True
    assert result["checked"] > 0

    connection = service._repo(None).connection
    row = connection.execute("SELECT id, entry_hash FROM audit_log LIMIT 1").fetchone()
    assert row["entry_hash"].startswith("hmac-sha256:")
    connection.execute("UPDATE audit_log SET outcome='tampered' WHERE id=?", (row["id"],))
    connection.commit()

    result = service.command(token, "audit.verify", {})
    assert result["valid"] is False


def test_audit_verifier_rejects_legacy_downgrade_and_missing_hash():
    """A keyed verifier must not accept an unkeyed replacement or a blank digest."""
    key = b"review-key" * 4
    row = {
        "id": 1,
        "actor_id": "pine.admin",
        "action": "account.assign_role",
        "object": "leaf.student",
        "outcome": "allowed",
        "at": "2026-12-13T00:00:00+00:00",
        "prev_hash": "",
    }
    row["entry_hash"] = audit.chain_hash(
        "", row["actor_id"], row["action"], row["object"], row["outcome"], row["at"], key
    )
    assert audit.verify_rows([row], key) == (True, 1)

    downgraded = dict(
        row,
        entry_hash=audit.chain_hash(
            "", row["actor_id"], row["action"], row["object"], row["outcome"], row["at"], None
        ),
    )
    assert audit.verify_rows([downgraded], key)[0] is False
    assert audit.verify_rows([dict(row, entry_hash="")], key) == (False, 0)
