"""Offline SQLite implementation of the LOOPLY business repository."""

import json
import sqlite3
from contextlib import contextmanager
from uuid import UUID, uuid4

from data.repositories import BusinessError

TABLES = {"submission": "submissions", "incentive": "incentives", "request": "requests"}
REQUEST_TRANSITIONS = {
    "draft": {"submitted", "cancelled"},
    "submitted": {"approved", "rejected", "cancelled"},
    "approved": {"applied"},
}
RESERVED = {"submitted", "approved", "applied"}
ACCOUNT_STATUSES = {"pending", "active", "disabled"}


def _integer(value, label, minimum, maximum):
    """Validate a typed integer and reject booleans."""
    if type(value) is not int or not minimum <= value <= maximum:
        raise BusinessError(f"{label} must be a whole number from {minimum} to {maximum}.")
    return value


def _text(value, label, limit):
    """Validate a nonempty bounded database field."""
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit or "\x00" in value:
        raise BusinessError(f"Enter a valid {label} of up to {limit} characters.")
    return value.strip()


def _identity(value):
    """Normalize opaque IDs issued by the human-owned identity service."""
    if isinstance(value, bool) or not isinstance(value, (str, int, UUID)):
        raise BusinessError("A valid subject identifier is required.")
    return _text(str(value), "subject identifier", 160)


def _check_version(row, expected):
    """Reject stale commands and double clicks before applying their effects."""
    if type(expected) is not int or row["version"] != expected:
        raise BusinessError("This record changed. Refresh and try again.")


def _receipt(row, undo_id=None):
    """Return the resource identity and its optimistic version."""
    return {"id": row["id"], "version": row["version"], "undo_id": undo_id}


class SQLiteBusinessRepository:
    """Persist business commands in the offline demo database.

    The public method names, positional arguments and receipt shapes match
    ``data.repositories.BusinessRepository`` so the host gateway can use either
    implementation. SQLite has no row-level locks; every write transaction starts with
    ``BEGIN IMMEDIATE`` so concurrent reservations are serialized by the database.
    """

    def __init__(self, connection, actor_id=None):
        """Bind the demo connection and the actor resolved by the host gateway."""
        self.connection = connection
        self.actor_id = None if actor_id is None else _identity(actor_id)

    @contextmanager
    def _transaction(self):
        """Run work in an immediate transaction, or a savepoint inside a caller transaction."""
        nested = self.connection.in_transaction
        if nested:
            self.connection.execute("SAVEPOINT looply_write")
        else:
            self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield self.connection
        except BaseException:
            self._finish(nested, rollback=True)
            raise
        else:
            self._finish(nested, rollback=False)

    def _finish(self, nested, *, rollback):
        """Commit or unwind the transaction layer opened by this context manager."""
        if nested:
            if rollback:
                self.connection.execute("ROLLBACK TO looply_write")
            self.connection.execute("RELEASE looply_write")
        elif rollback:
            self.connection.rollback()
        else:
            self.connection.commit()

    @contextmanager
    def _write(self):
        """Group each business command atomically under the service's actor."""
        if self.actor_id is None:
            raise BusinessError("A service actor is required.")
        try:
            with self._transaction() as cursor:
                yield cursor
        except sqlite3.IntegrityError as exc:
            if "FOREIGN KEY constraint failed" in str(exc):
                raise BusinessError("Select an enrolled recycling student.") from exc
            raise

    @contextmanager
    def _store(self):
        """Group one storage change without requiring a signed-in business actor."""
        with self._transaction() as cursor:
            yield cursor

    def get_record(self, kind, id, *, lock=False):
        """Read a target row for service scope checks and tests."""
        _integer(id, "record ID", 1, 2**63 - 1)
        table = TABLES.get(kind)
        if table is None:
            raise BusinessError("Unknown record type.")
        row = self.connection.execute(  # nosec B608 -- table is allowlisted; values are parameters
            "SELECT * FROM " + table + " WHERE id = ?", (id,)  # nosec B608
        ).fetchone()
        if row is None:
            raise BusinessError("Record unavailable.")
        return dict(row)

    def _active(self, kind, id, version=None):
        """Read a live row and optionally validate its version."""
        row = self.get_record(kind, id)
        if row["archived"]:
            raise BusinessError("Record unavailable.")
        if version is not None:
            _check_version(row, version)
        return row

    def _modify(self, cursor, kind, id, **fields):
        """Write caller-selected internal fields and advance the resource version."""
        table = TABLES.get(kind)
        if table is None:
            raise BusinessError("Unknown record type.")
        assignments = ", ".join(name + " = ?" for name in fields)
        row = cursor.execute(  # nosec B608 -- table and fields are allowlisted; values are parameters
            "UPDATE " + table + " SET " + assignments + ", version = version + 1 "  # nosec B608
            "WHERE id = ? RETURNING *",
            (*fields.values(), id),
        ).fetchone()
        return dict(row)

    def _undoable(self, cursor, kind, row, action, prior):
        """Persist the inverse data alongside the successful command."""
        undo_id = str(uuid4())
        cursor.execute(
            """INSERT INTO undo_changes
                (undo_id, actor_id, kind, record_id, action, expected_version, prior)
               VALUES (?,?,?,?,?,?,?)""",
            (undo_id, self.actor_id, kind, row["id"], action, row["version"],
             json.dumps(prior)),
        )
        return _receipt(row, undo_id)

    def _list(self, kind, search, *, student_id=None, instructor_id=None, courses=None):
        """Read only the scope supplied by the authorized service."""
        if not isinstance(search, str) or len(search) > 160 or "\x00" in search:
            raise BusinessError("Use a search term of up to 160 characters.")
        table = TABLES.get(kind)
        if table is None:
            raise BusinessError("Unknown record type.")
        conditions = ["archived = 0"]
        params = []
        for column, value in (("student_id", student_id), ("instructor_id", instructor_id)):
            if value is not None:
                conditions.append(column + " = ?")
                params.append(str(value))
        if courses is not None:
            if isinstance(courses, str):
                raise BusinessError("Course scope must be a collection.")
            values = list(courses)
            if values:
                conditions.append("course IN (" + ", ".join("?" for _ in values) + ")")
                params.extend(str(value) for value in values)
            else:
                conditions.append("1 = 0")
        if search.strip():
            columns = {
                "submission": ("id", "student_id", "status"),
                "incentive": ("id", "title", "course", "instructor_id"),
                "request": ("id", "title", "course", "student_id", "status"),
            }[kind]
            expression = " || ' ' || ".join(
                "lower(CAST(" + column + " AS TEXT))" for column in columns
            )
            conditions.append("instr(" + expression + ", ?) > 0")
            params.append(search.strip().lower())
        rows = self.connection.execute(  # nosec B608 -- table/columns are allowlisted; values are parameters
            "SELECT * FROM " + table + " WHERE " + " AND ".join(conditions)  # nosec B608
            + " ORDER BY id DESC",
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    def enroll_student(self, student_id):
        """Link an already-provisioned student to their recycling history, including on retry."""
        with self._write() as cursor:
            cursor.execute(
                "INSERT INTO student_profiles(student_id) VALUES (?) ON CONFLICT DO NOTHING",
                (_identity(student_id),),
            )

    def list_submissions(self, student_id=None, search=""):
        """Search active bottle records, optionally restricted to one student."""
        return self._list("submission", search, student_id=student_id)

    def list_incentives(self, search="", *, instructor_id=None, courses=None):
        """Search course offerings in the caller's authorized course/instructor scope."""
        return self._list("incentive", search, instructor_id=instructor_id, courses=courses)

    def list_requests(self, student_id=None, search="", *, instructor_id=None, courses=None):
        """Search requests in the intersection of the supplied scopes."""
        return self._list(
            "request", search, student_id=student_id, instructor_id=instructor_id,
            courses=courses,
        )

    def list_ledger(self, student_id=None):
        """Read the immutable EcoPoint entries within the caller's verified student scope."""
        if student_id is None:
            rows = self.connection.execute(
                "SELECT * FROM point_ledger ORDER BY id DESC"
            ).fetchall()
        else:
            rows = self.connection.execute(
                "SELECT * FROM point_ledger WHERE student_id = ? ORDER BY id DESC",
                (str(student_id),),
            ).fetchall()
        return [dict(row) for row in rows]

    def summary(self, student_id=None, *, instructor_id=None, courses=None):
        """Compute counts from scoped rows; course-only scopes receive no wallet or club totals."""
        requests = self.list_requests(student_id, instructor_id=instructor_id, courses=courses)
        result = {"balance": 0, "bottles": 0, "submissions": 0, "requests": len(requests)}
        if instructor_id is None and courses is None:
            submissions = self.list_submissions(student_id)
            result.update(
                submissions=len(submissions),
                bottles=sum(item["accepted"] for item in submissions),
                balance=sum(item["amount"] for item in self.list_ledger(student_id)),
            )
        return result

    def _insert_submission(self, cursor, student_id, quantity):
        """Insert one pending collection and return its receipt."""
        row = cursor.execute(
            """INSERT INTO submissions(student_id, recorder_id, quantity)
               VALUES (?, ?, ?) RETURNING *""",
            (_identity(student_id), self.actor_id, _integer(quantity, "quantity", 1, 10000)),
        ).fetchone()
        return _receipt(dict(row))

    def create_submission(self, student_id, quantity):
        """Record a pending bottle collection for the service-selected student."""
        with self._write() as cursor:
            return self._insert_submission(cursor, student_id, quantity)

    def update_submission(self, id, version, quantity):
        """Edit the quantity while a bottle collection is pending."""
        with self._write() as cursor:
            row = self._active("submission", id)
            _check_version(row, version)
            if row["status"] != "pending":
                raise BusinessError("Only pending collections can be edited.")
            return _receipt(
                self._modify(
                    cursor, "submission", id, quantity=_integer(quantity, "quantity", 1, 10000)
                )
            )

    def _post(self, cursor, student_id, kind, record_id, source_version, amount, reason):
        """Append one ledger entry and reject a negative wallet balance."""
        if amount == 0:
            return
        if amount < 0:
            balance = cursor.execute(
                "SELECT coalesce(sum(amount), 0) AS balance FROM point_ledger "
                "WHERE student_id = ?",
                (student_id,),
            ).fetchone()["balance"]
            if balance + amount < 0:
                raise BusinessError("Insufficient EcoPoints for this change.")
        cursor.execute(
            """INSERT INTO point_ledger
                (student_id, submission_id, request_id, source_version, amount, reason)
               VALUES (?,?,?,?,?,?)""",
            (
                student_id,
                record_id if kind == "submission" else None,
                record_id if kind == "request" else None,
                source_version,
                amount,
                reason,
            ),
        )

    def verify_submission(self, id, version, accepted):
        """Credit exactly one EcoPoint per accepted bottle; accepting none rejects the collection."""
        with self._write() as cursor:
            prior = self._active("submission", id)
            _check_version(prior, version)
            if prior["status"] != "pending":
                raise BusinessError("This collection was already inspected.")
            accepted = _integer(accepted, "accepted quantity", 0, prior["quantity"])
            row = self._modify(
                cursor,
                "submission",
                id,
                accepted=accepted,
                verifier_id=self.actor_id,
                status="verified" if accepted else "rejected",
            )
            self._post(
                cursor,
                row["student_id"],
                "submission",
                id,
                row["version"],
                accepted,
                "Bottle verification",
            )
            return self._undoable(cursor, "submission", row, "verify", {"accepted": 0})

    def _archive(self, kind, id, version):
        """Archive eligible rows while retaining their references and a persistent undo receipt."""
        with self._write() as cursor:
            row = self._active(kind, id)
            _check_version(row, version)
            editable = {"submission": "pending", "request": "draft"}.get(kind)
            if editable and row["status"] != editable:
                raise BusinessError(f"Only {editable} records can be archived.")
            updated = self._modify(cursor, kind, id, archived=True)
            return self._undoable(cursor, kind, updated, "delete", {"archived": False})

    def delete_submission(self, id, version):
        """Archive a pending bottle collection."""
        return self._archive("submission", id, version)

    @staticmethod
    def _offer_values(title, course, cost, quiz_points, stock, minimum_bottles):
        """Validate course incentive values; stock represents remaining available places."""
        return {
            "title": _text(title, "incentive title", 140),
            "course": _text(course, "course", 80),
            "cost": _integer(cost, "EcoPoint cost", 1, 1000000),
            "quiz_points": _integer(quiz_points, "quiz points", 1, 1000),
            "stock": _integer(stock, "available places", 0, 1000000),
            "minimum_bottles": _integer(minimum_bottles, "minimum bottles", 0, 1000000),
        }

    def _insert_incentive(
        self, cursor, title, course, cost, quiz_points, stock, minimum_bottles, *,
        instructor_id=None,
    ):
        """Insert one offering owned by the actor or a service-supplied instructor."""
        fields = self._offer_values(title, course, cost, quiz_points, stock, minimum_bottles)
        owner = self.actor_id if instructor_id is None else _identity(instructor_id)
        row = cursor.execute(
            """INSERT INTO incentives
                (instructor_id, title, course, cost, quiz_points, stock, minimum_bottles)
               VALUES (?,?,?,?,?,?,?) RETURNING *""",
            (owner, *fields.values()),
        ).fetchone()
        return _receipt(dict(row))

    def create_incentive(
        self, title, course, cost, quiz_points, stock, *, minimum_bottles=0, instructor_id=None
    ):
        """Create an offering with a service-supplied instructor association."""
        fields = self._offer_values(title, course, cost, quiz_points, stock, minimum_bottles)
        with self._write() as cursor:
            return self._insert_incentive(cursor, instructor_id=instructor_id, **fields)

    def update_incentive(
        self, id, version, title, course, cost, quiz_points, stock, *, minimum_bottles=None
    ):
        """Update the offering for future requests; previous requests keep their snapshot."""
        with self._write() as cursor:
            row = self._active("incentive", id)
            _check_version(row, version)
            if minimum_bottles is None:
                minimum_bottles = row["minimum_bottles"]
            fields = self._offer_values(title, course, cost, quiz_points, stock, minimum_bottles)
            return _receipt(self._modify(cursor, "incentive", id, **fields))

    def delete_incentive(self, id, version):
        """Withdraw an offering from the catalog without deleting any existing requests."""
        return self._archive("incentive", id, version)

    @staticmethod
    def _snapshot(offer):
        """Copy the course terms a student saw, preserving their meaning after catalog edits."""
        return {
            name: offer[name]
            for name in (
                "instructor_id",
                "course",
                "title",
                "cost",
                "quiz_points",
                "minimum_bottles",
            )
        }

    def _insert_request(self, cursor, student_id, incentive_id):
        """Insert one draft request with the offering's current terms."""
        offer = self._active("incentive", incentive_id)
        row = cursor.execute(
            """INSERT INTO requests
                (student_id, incentive_id, instructor_id, course, title, cost, quiz_points,
                 minimum_bottles)
               VALUES (?,?,?,?,?,?,?,?) RETURNING *""",
            (_identity(student_id), incentive_id, *self._snapshot(offer).values()),
        ).fetchone()
        return _receipt(dict(row))

    def create_request(self, student_id, incentive_id):
        """Save a draft; EcoPoints and an available place are reserved upon submission."""
        with self._write() as cursor:
            return self._insert_request(cursor, student_id, incentive_id)

    def update_request(self, id, version, incentive_id):
        """Change a draft to the currently published terms of the selected offering."""
        with self._write() as cursor:
            row = self._active("request", id)
            _check_version(row, version)
            if row["status"] != "draft":
                raise BusinessError("Only draft requests can be edited.")
            offer = self._active("incentive", incentive_id)
            return _receipt(
                self._modify(
                    cursor, "request", id, incentive_id=incentive_id, **self._snapshot(offer)
                )
            )

    def delete_request(self, id, version):
        """Archive a draft incentive request."""
        return self._archive("request", id, version)

    def _move_request(self, cursor, row, target):
        """Move one workflow step and atomically reserve or release money and capacity."""
        difference = int(target in RESERVED) - int(row["status"] in RESERVED)
        if difference:
            offer = self.get_record("incentive", row["incentive_id"])
            if difference > 0:
                if offer["archived"] or offer["stock"] < 1:
                    raise BusinessError("There are no available places for this incentive.")
                if self._snapshot(offer) != self._snapshot(row):
                    raise BusinessError("The offering changed. Review its current terms.")
                if row["minimum_bottles"]:
                    bottles = cursor.execute(
                        """SELECT coalesce(sum(amount), 0) AS bottles FROM point_ledger
                           WHERE student_id=? AND submission_id IS NOT NULL""",
                        (row["student_id"],),
                    ).fetchone()["bottles"]
                    if bottles < row["minimum_bottles"]:
                        raise BusinessError(
                            "The student has not reached this offer's minimum verified bottles."
                        )
            self._modify(cursor, "incentive", offer["id"], stock=offer["stock"] - difference)
            self._post(
                cursor,
                row["student_id"],
                "request",
                row["id"],
                row["version"] + 1,
                -difference * row["cost"],
                "Incentive reservation" if difference > 0 else "Reservation released",
            )
        return self._modify(cursor, "request", row["id"], status=target)

    def transition_request(self, id, version, target):
        """Advance an incentive claim or release a reservation on rejection/cancellation."""
        with self._write() as cursor:
            row = self._active("request", id)
            _check_version(row, version)
            if not isinstance(target, str) or target not in REQUEST_TRANSITIONS.get(
                row["status"], set()
            ):
                raise BusinessError("This status change is unavailable.")
            updated = self._move_request(cursor, row, target)
            return self._undoable(
                cursor, "request", updated, "transition", {"status": row["status"]}
            )

    def create_once(self, operation, client_request_id, fields, *, student_id=None):
        """Return the original create receipt on replay, scoped to this actor and operation."""
        try:
            key = UUID(client_request_id)
        except (AttributeError, TypeError, ValueError) as exc:
            raise BusinessError("A valid create request ID is required.") from exc
        if key.version != 4:
            raise BusinessError("A valid create request ID is required.")
        if operation == "submission.create":
            normalized = {
                "student_id": _identity(student_id),
                "quantity": _integer(fields["quantity"], "quantity", 1, 10000),
            }
        elif operation == "request.create":
            normalized = {
                "student_id": _identity(student_id),
                "incentive_id": _integer(fields["incentive_id"], "incentive ID", 1, 2**63 - 1),
            }
        elif operation == "incentive.create":
            normalized = self._offer_values(
                fields["title"],
                fields["course"],
                fields["cost"],
                fields["quiz_points"],
                fields["stock"],
                fields.get("minimum_bottles", 0),
            )
        else:
            raise BusinessError("Unknown creation command.")
        with self._write() as cursor:
            prior = cursor.execute(
                """SELECT normalized_fields, record_id AS id, record_version AS version
                   FROM create_receipts
                   WHERE actor_id=? AND operation=? AND client_request_id=?""",
                (self.actor_id, operation, str(key)),
            ).fetchone()
            if prior is not None:
                if json.loads(prior["normalized_fields"]) != normalized:
                    raise BusinessError(
                        "This create request ID was already used for different details."
                    )
                return _receipt(prior)
            if operation == "submission.create":
                result = self._insert_submission(
                    cursor, normalized["student_id"], normalized["quantity"]
                )
            elif operation == "request.create":
                result = self._insert_request(
                    cursor, normalized["student_id"], normalized["incentive_id"]
                )
            else:
                result = self._insert_incentive(cursor, **normalized)
            cursor.execute(
                """INSERT INTO create_receipts
                    (actor_id, operation, client_request_id, normalized_fields, record_id,
                     record_version)
                   VALUES (?,?,?,?,?,?)""",
                (
                    self.actor_id,
                    operation,
                    str(key),
                    json.dumps(normalized),
                    result["id"],
                    result["version"],
                ),
            )
            return result

    def get_change(self, undo_id, *, lock=False):
        """Read persisted actor, action, target and inverse state for the service's authorization."""
        try:
            key = UUID(str(undo_id))
        except (AttributeError, TypeError, ValueError) as exc:
            raise BusinessError("Unknown undo action.") from exc
        row = self.connection.execute(
            "SELECT * FROM undo_changes WHERE undo_id = ?", (str(key),)
        ).fetchone()
        if row is None:
            raise BusinessError("Unknown undo action.")
        change = dict(row)
        change["prior"] = json.loads(change["prior"])
        return change

    def list_changes(self, actor_id):
        """Return the actor's outstanding inverse operations whose target version is still current."""
        rows = self.connection.execute(
            """SELECT u.undo_id, u.kind, u.record_id, u.action, u.prior, u.created_at
               FROM undo_changes u
               LEFT JOIN submissions s ON u.kind='submission' AND s.id=u.record_id
               LEFT JOIN incentives i ON u.kind='incentive' AND i.id=u.record_id
               LEFT JOIN requests r ON u.kind='request' AND r.id=u.record_id
               WHERE u.actor_id=? AND u.undone_at IS NULL
                 AND u.expected_version=coalesce(s.version,i.version,r.version)
               ORDER BY u.created_at DESC, u.undo_id""",
            (_identity(actor_id),),
        ).fetchall()
        changes = [dict(row) for row in rows]
        for change in changes:
            change["prior"] = json.loads(change["prior"])
        return changes

    def undo(self, undo_id, *, external_reversal_confirmed=False):
        """Compensate one authorized command and reject stale or repeated inversions."""
        with self._write() as cursor:
            change = self.get_change(undo_id, lock=True)
            if change["undone_at"] is not None:
                raise BusinessError("This action was already undone.")
            kind = change["kind"]
            id = change["record_id"]
            row = self.get_record(kind, id)
            _check_version(row, change["expected_version"])
            if change["action"] == "delete":
                updated = self._modify(cursor, kind, id, archived=False)
            elif change["action"] == "verify":
                self._post(
                    cursor,
                    row["student_id"],
                    kind,
                    id,
                    row["version"] + 1,
                    -row["accepted"],
                    "Bottle verification reversed",
                )
                updated = self._modify(
                    cursor, kind, id, accepted=0, status="pending", verifier_id=None
                )
            else:
                if row["status"] == "applied" and external_reversal_confirmed is not True:
                    raise BusinessError(
                        "Confirm the instructor corrected the external gradebook first."
                    )
                updated = self._move_request(cursor, row, change["prior"]["status"])
            cursor.execute(
                "UPDATE undo_changes SET undone_at=strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), "
                "undone_by=? WHERE undo_id=?",
                (self.actor_id, change["undo_id"]),
            )
            return _receipt(updated)

    @staticmethod
    def _account_status(status):
        """Validate the persisted account lifecycle state."""
        if status not in ACCOUNT_STATUSES:
            raise BusinessError("Unknown account status.")
        return status

    def list_accounts(self):
        """Return every stored account row for the gateway's administration view."""
        rows = self.connection.execute(
            "SELECT * FROM accounts ORDER BY account_id"
        ).fetchall()
        return [dict(row) for row in rows]

    def get_account_by_username(self, username):
        """Look up one account by its case-insensitive login name."""
        row = self.connection.execute(
            "SELECT * FROM accounts WHERE username = ?", (_text(username, "username", 160),)
        ).fetchone()
        return None if row is None else dict(row)

    def get_account_by_id(self, account_id):
        """Look up one account by the opaque identifier used in business rows."""
        row = self.connection.execute(
            "SELECT * FROM accounts WHERE account_id = ?", (_identity(account_id),)
        ).fetchone()
        return None if row is None else dict(row)

    def create_account(self, account_id, username, display_name, password_hash,
                       status="pending"):
        """Persist a registration; the gateway supplies any password hash."""
        self._account_status(status)
        if password_hash is not None and not isinstance(password_hash, str):
            raise BusinessError("A password hash must be text.")
        with self._store() as cursor:
            row = cursor.execute(
                """INSERT INTO accounts
                    (account_id, username, display_name, password_hash, status)
                   VALUES (?,?,?,?,?) RETURNING *""",
                (
                    _identity(account_id),
                    _text(username, "username", 160),
                    _text(display_name, "display name", 160),
                    password_hash,
                    status,
                ),
            ).fetchone()
            return dict(row)

    def set_account_status(self, account_id, status):
        """Persist an activation, suspension or re-enable decision made by the gateway."""
        self._account_status(status)
        with self._store() as cursor:
            row = cursor.execute(
                "UPDATE accounts SET status=? WHERE account_id=? RETURNING *",
                (status, _identity(account_id)),
            ).fetchone()
            if row is None:
                raise BusinessError("Account unavailable.")
            return dict(row)

    def set_password_hash(self, account_id, password_hash):
        """Persist a hash computed by the gateway; never a plaintext password."""
        if password_hash is not None and not isinstance(password_hash, str):
            raise BusinessError("A password hash must be text.")
        with self._store() as cursor:
            row = cursor.execute(
                "UPDATE accounts SET password_hash=? WHERE account_id=? RETURNING *",
                (password_hash, _identity(account_id)),
            ).fetchone()
            if row is None:
                raise BusinessError("Account unavailable.")
            return dict(row)

    def set_confidential_field(self, account_id, field, ciphertext):
        """Persist an encrypted confidential value separately from the account label."""
        with self._store() as cursor:
            cursor.execute(
                """INSERT INTO confidential_fields(account_id, field, ciphertext)
                   VALUES (?,?,?)
                   ON CONFLICT(account_id, field)
                   DO UPDATE SET ciphertext=excluded.ciphertext""",
                (
                    _identity(account_id),
                    _text(field, "confidential field", 80),
                    _text(ciphertext, "confidential ciphertext", 4096),
                ),
            )

    def get_confidential_field(self, account_id, field):
        """Return one encrypted confidential value, or None when it was not stored."""
        row = self.connection.execute(
            """SELECT ciphertext FROM confidential_fields
               WHERE account_id=? AND field=?""",
            (_identity(account_id), _text(field, "confidential field", 80)),
        ).fetchone()
        return None if row is None else row["ciphertext"]

    def assign_role(self, account_id, role):
        """Link a role label to an account, creating the label if the catalog is new."""
        account = _identity(account_id)
        label = _text(role, "role", 80)
        with self._store() as cursor:
            cursor.execute("INSERT OR IGNORE INTO roles(role) VALUES (?)", (label,))
            cursor.execute(
                "INSERT OR IGNORE INTO account_roles(account_id, role) VALUES (?,?)",
                (account, label),
            )

    def revoke_role(self, account_id, role):
        """Remove one role link without deleting the account or the role catalog row."""
        with self._store() as cursor:
            cursor.execute(
                "DELETE FROM account_roles WHERE account_id=? AND role=?",
                (_identity(account_id), _text(role, "role", 80)),
            )

    def list_roles(self, account_id):
        """Return the role labels linked to an account."""
        rows = self.connection.execute(
            "SELECT role FROM account_roles WHERE account_id=? ORDER BY role",
            (_identity(account_id),),
        ).fetchall()
        return [row["role"] for row in rows]

    def list_permissions(self, role):
        """Return the permission labels assigned to a role by the RBAC seed."""
        rows = self.connection.execute(
            """SELECT permission FROM role_permissions WHERE role=? ORDER BY permission""",
            (_text(role, "role", 80),),
        ).fetchall()
        return [row["permission"] for row in rows]

    def has_permission_catalog(self):
        """Report whether permission rows exist, even if a role currently has no grants."""
        return (
            self.connection.execute("SELECT 1 FROM permissions LIMIT 1").fetchone()
            is not None
        )

    def capabilities_for_roles(self, roles):
        """Return the database-backed permission union for the supplied role labels."""
        found: set[str] = set()
        for role in roles or ():
            found.update(self.list_permissions(role))
        return sorted(found)

    def seed_rbac(self, catalog):
        """Persist the roles, permissions and role-permission matrix as data."""
        if not isinstance(catalog, dict):
            raise BusinessError("The RBAC catalog must be a mapping.")
        with self._store() as cursor:
            for role, permissions in catalog.items():
                label = _text(role, "role", 80)
                cursor.execute("INSERT OR IGNORE INTO roles(role) VALUES (?)", (label,))
                for permission in sorted(permissions):
                    value = _text(permission, "permission", 120)
                    cursor.execute(
                        "INSERT OR IGNORE INTO permissions(permission) VALUES (?)", (value,)
                    )
                    cursor.execute(
                        """INSERT OR IGNORE INTO role_permissions(role, permission)
                           VALUES (?,?)""",
                        (label, value),
                    )

    def create_session(self, token_hash, account_id, expires_at):
        """Persist a session issued by the gateway using a non-reversible token hash."""
        with self._store() as cursor:
            row = cursor.execute(
                """INSERT INTO sessions(token_hash, account_id, expires_at)
                   VALUES (?,?,?) RETURNING *""",
                (
                    _text(token_hash, "session token hash", 256),
                    _identity(account_id),
                    _text(expires_at, "session expiry", 64),
                ),
            ).fetchone()
            return dict(row)

    def find_session(self, token_hash):
        """Return the stored session row, including expiry and revocation state."""
        row = self.connection.execute(
            "SELECT * FROM sessions WHERE token_hash = ?",
            (_text(token_hash, "session token hash", 256),),
        ).fetchone()
        return None if row is None else dict(row)

    def revoke_session(self, token_hash):
        """Mark a session revoked once; the gateway decides when to enforce it."""
        with self._store() as cursor:
            row = cursor.execute(
                """UPDATE sessions
                   SET revoked_at=coalesce(revoked_at, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                   WHERE token_hash=? RETURNING *""",
                (_text(token_hash, "session token hash", 256),),
            ).fetchone()
            if row is None:
                raise BusinessError("Unknown session.")
            return dict(row)

    def append_audit(self, actor_id, action, object_name, outcome, *, prev_hash=None,
                     entry_hash=None, at=None):
        """Append one audit row supplied by the gateway, including optional chain hashes."""
        hashes = (prev_hash, entry_hash)
        if any(value is not None and not isinstance(value, str) for value in hashes):
            raise BusinessError("Audit chain hashes must be text.")
        if at is not None and not isinstance(at, str):
            raise BusinessError("Audit timestamps must be text.")
        with self._store() as cursor:
            row = cursor.execute(
                """INSERT INTO audit_log
                    (actor_id, action, object, outcome, at, prev_hash, entry_hash)
                   VALUES (?,?,?,?,coalesce(?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),?,?)
                   RETURNING *""",
                (
                    _identity(actor_id),
                    _text(action, "audit action", 160),
                    _text(object_name, "audit object", 200),
                    _text(outcome, "audit outcome", 40),
                    at,
                    prev_hash,
                    entry_hash,
                ),
            ).fetchone()
            return dict(row)

    def list_audit(self, limit=200):
        """Return the newest stored audit rows, bounded by the caller's limit."""
        limit = _integer(limit, "audit limit", 1, 10000)
        rows = self.connection.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]
