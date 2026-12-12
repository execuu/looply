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
        except sqlite3.IntegrityError as exc:
            self._finish(nested, rollback=True)
            if "FOREIGN KEY constraint failed" in str(exc):
                raise BusinessError("Select an enrolled recycling student.") from exc
            raise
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
        with self._transaction() as cursor:
            yield cursor

    def get_record(self, kind, id, *, lock=False):
        """Read a target row for service scope checks and tests."""
        _integer(id, "record ID", 1, 2**63 - 1)
        table = TABLES.get(kind)
        if table is None:
            raise BusinessError("Unknown record type.")
        row = self.connection.execute(
            "SELECT * FROM " + table + " WHERE id = ?", (id,)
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
        row = cursor.execute(
            "UPDATE " + table + " SET " + assignments + ", version = version + 1 "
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
        rows = self.connection.execute(
            "SELECT * FROM " + table + " WHERE " + " AND ".join(conditions)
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
