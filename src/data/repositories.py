"""Business persistence for a trusted service that has already authorized an operation."""

from contextlib import contextmanager
from uuid import UUID, uuid4

from psycopg import errors, sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class BusinessError(ValueError):
    """A business rule prevented the requested change."""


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


def _table(kind):
    """Resolve a closed list of business resource names to qualified SQL identifiers."""
    if kind not in TABLES:
        raise BusinessError("Unknown record type.")
    return sql.Identifier("looply", TABLES[kind])


def _check_version(row, expected):
    """Reject stale commands and double clicks before applying their effects."""
    if type(expected) is not int or row["version"] != expected:
        raise BusinessError("This record changed. Refresh and try again.")


def _receipt(row, undo_id=None):
    """Return the resource identity and its optimistic version."""
    return {"id": row["id"], "version": row["version"], "undo_id": undo_id}


class BusinessRepository:
    """Operate inside the calling service's transaction using its validated actor ID."""

    def __init__(self, connection, actor_id=None):
        """Bind the service-owned connection and its current actor to this repository."""
        self.connection = connection
        self.actor_id = None if actor_id is None else _identity(actor_id)

    @contextmanager
    def _write(self):
        """Group each business command atomically, including when nested under an audit transaction."""
        if self.actor_id is None:
            raise BusinessError("A service actor is required.")
        with self.connection.transaction(), self.connection.cursor(row_factory=dict_row) as cursor:
            try:
                yield cursor
            except errors.ForeignKeyViolation as exc:
                if exc.diag.constraint_name in {
                    "submissions_student_id_fkey", "requests_student_id_fkey", "point_ledger_student_id_fkey",
                }:
                    raise BusinessError("Select an enrolled recycling student.") from exc
                raise

    def enroll_student(self, student_id):
        """Link an already-provisioned student to their recycling history, including on retry."""
        with self._write() as cursor:
            cursor.execute(
                "INSERT INTO looply.student_profiles(student_id) VALUES (%s) ON CONFLICT DO NOTHING",
                (_identity(student_id),),
            )

    def get_record(self, kind, id, *, lock=False):
        """Read a target for the service's scope checks, including an archived undo target.

        For a locked read, the calling service must enclose its checks and mutation in one transaction.
        """
        _integer(id, "record ID", 1, 2**63 - 1)
        query = sql.SQL("SELECT * FROM {} WHERE id = %s").format(_table(kind))
        if lock:
            query += sql.SQL(" FOR UPDATE")
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (id,))
            row = cursor.fetchone()
        if row is None:
            raise BusinessError("Record unavailable.")
        return row

    def _active(self, kind, id, version=None):
        """Lock a live row and optionally validate its version."""
        row = self.get_record(kind, id, lock=True)
        if row["archived"]:
            raise BusinessError("Record unavailable.")
        if version is not None:
            _check_version(row, version)
        return row

    def _modify(self, cursor, kind, id, **fields):
        """Write caller-selected internal fields and advance the resource version."""
        assignments = [sql.SQL("{} = %s").format(sql.Identifier(name)) for name in fields]
        cursor.execute(
            sql.SQL("UPDATE {} SET {}, version = version + 1 WHERE id = %s RETURNING *").format(
                _table(kind), sql.SQL(", ").join(assignments)
            ),
            (*fields.values(), id),
        )
        return cursor.fetchone()

    def _undoable(self, cursor, kind, row, action, prior):
        """Persist the inverse data alongside the successful command."""
        undo_id = uuid4()
        cursor.execute(
            """INSERT INTO looply.undo_changes
                (undo_id, actor_id, kind, record_id, action, expected_version, prior)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (undo_id, self.actor_id, kind, row["id"], action, row["version"], Jsonb(prior)),
        )
        return _receipt(row, str(undo_id))

    def _list(self, kind, search, *, student_id=None, instructor_id=None, courses=None):
        """Read only the scope supplied by the authorized service."""
        if not isinstance(search, str) or len(search) > 160 or "\x00" in search:
            raise BusinessError("Use a search term of up to 160 characters.")
        conditions = [sql.SQL("NOT archived")]
        params = []
        for column, value in (("student_id", student_id), ("instructor_id", instructor_id)):
            if value is not None:
                conditions.append(sql.SQL("{} = %s").format(sql.Identifier(column)))
                params.append(str(value))
        if courses is not None:
            if isinstance(courses, str):
                raise BusinessError("Course scope must be a collection.")
            conditions.append(sql.SQL("course = ANY(%s::text[])"))
            params.append(list(courses))
        if search.strip():
            cols = {
                "submission": ("id", "student_id", "status"),
                "incentive": ("id", "title", "course", "instructor_id"),
                "request": ("id", "title", "course", "student_id", "status"),
            }[kind]
            fields = sql.SQL(", ").join(map(sql.Identifier, cols))
            conditions.append(
                sql.SQL("strpos(lower(concat_ws(' ', {})), lower(%s)) > 0").format(fields)
            )
            params.append(search.strip())
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                sql.SQL("SELECT * FROM {} WHERE {} ORDER BY id DESC").format(
                    _table(kind), sql.SQL(" AND ").join(conditions)
                ),
                params,
            )
            return cursor.fetchall()

    def list_submissions(self, student_id=None, search=""):
        """Search active bottle records, optionally restricted to one student."""
        return self._list("submission", search, student_id=student_id)

    def list_incentives(self, search="", *, instructor_id=None, courses=None):
        """Search course offerings in the caller's authorized course/instructor scope."""
        return self._list("incentive", search, instructor_id=instructor_id, courses=courses)

    def list_requests(self, student_id=None, search="", *, instructor_id=None, courses=None):
        """Search requests in the intersection of the supplied scopes."""
        return self._list(
            "request", search, student_id=student_id, instructor_id=instructor_id, courses=courses
        )

    def list_ledger(self, student_id=None):
        """Read the immutable EcoPoint entries within the caller's verified student scope."""
        with self.connection.cursor(row_factory=dict_row) as cursor:
            if student_id is None:
                cursor.execute("SELECT * FROM looply.point_ledger ORDER BY id DESC")
            else:
                cursor.execute(
                    "SELECT * FROM looply.point_ledger WHERE student_id = %s ORDER BY id DESC",
                    (str(student_id),),
                )
            return cursor.fetchall()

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

    def create_once(self, operation, client_request_id, fields, *, student_id=None):
        """Return the original create receipt on replay, scoped to this actor and operation.

        The normal service transaction uses PostgreSQL READ COMMITTED. The transaction lock
        serializes simultaneous uses of one form ID before either a receipt or resource exists.
        A failed creation or outer audit rollback removes both effects together.
        """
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
            create = self.create_submission
        elif operation == "request.create":
            normalized = {
                "student_id": _identity(student_id),
                "incentive_id": _integer(fields["incentive_id"], "incentive ID", 1, 2**63 - 1),
            }
            create = self.create_request
        elif operation == "incentive.create":
            normalized = self._offer_values(
                fields["title"],
                fields["course"],
                fields["cost"],
                fields["quiz_points"],
                fields["stock"],
                fields.get("minimum_bottles", 0),
            )
            create = self.create_incentive
        else:
            raise BusinessError("Unknown creation command.")
        with self._write() as cursor:
            scope = (self.actor_id, operation, key)
            cursor.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 1))",
                (f"{operation}:{key}:{self.actor_id}",),
            )
            cursor.execute(
                """SELECT normalized_fields, record_id AS id, record_version AS version
                   FROM looply.create_receipts WHERE actor_id=%s AND operation=%s AND client_request_id=%s""",
                scope,
            )
            prior = cursor.fetchone()
            if prior is not None:
                if prior["normalized_fields"] != normalized:
                    raise BusinessError(
                        "This create request ID was already used for different details."
                    )
                return _receipt(prior)
            result = create(**normalized)
            cursor.execute(
                """INSERT INTO looply.create_receipts
                   (actor_id,operation,client_request_id,normalized_fields,record_id,record_version)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (*scope, Jsonb(normalized), result["id"], result["version"]),
            )
            return result

    def create_submission(self, student_id, quantity):
        """Record a pending bottle collection for the service-selected student."""
        with self._write() as cursor:
            cursor.execute(
                "INSERT INTO looply.submissions(student_id,recorder_id,quantity) VALUES (%s,%s,%s) RETURNING *",
                (_identity(student_id), self.actor_id, _integer(quantity, "quantity", 1, 10000)),
            )
            return _receipt(cursor.fetchone())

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
        """Serialize postings for a student and reject a negative wallet balance."""
        if amount == 0:
            return
        cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (student_id,))
        if amount < 0:
            cursor.execute(
                "SELECT coalesce(sum(amount),0) AS balance FROM looply.point_ledger WHERE student_id=%s",
                (student_id,),
            )
            if cursor.fetchone()["balance"] + amount < 0:
                raise BusinessError("Insufficient EcoPoints for this change.")
        cursor.execute(
            """INSERT INTO looply.point_ledger
                (student_id, submission_id, request_id, source_version, amount, reason)
               VALUES (%s,%s,%s,%s,%s,%s)""",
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

    def create_incentive(
        self, title, course, cost, quiz_points, stock, *, minimum_bottles=0, instructor_id=None
    ):
        """Create an offering with a service-supplied instructor association."""
        fields = self._offer_values(title, course, cost, quiz_points, stock, minimum_bottles)
        with self._write() as cursor:
            owner = self.actor_id if instructor_id is None else _identity(instructor_id)
            cursor.execute(
                """INSERT INTO looply.incentives (instructor_id,title,course,cost,quiz_points,stock,minimum_bottles)
                   VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                (owner, *fields.values()),
            )
            return _receipt(cursor.fetchone())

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

    def create_request(self, student_id, incentive_id):
        """Save a draft; EcoPoints and an available place are reserved upon submission."""
        with self._write() as cursor:
            offer = self._active("incentive", incentive_id)
            cursor.execute(
                """INSERT INTO looply.requests
                   (student_id,incentive_id,instructor_id,course,title,cost,quiz_points,minimum_bottles)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                (_identity(student_id), incentive_id, *self._snapshot(offer).values()),
            )
            return _receipt(cursor.fetchone())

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
            offer = self.get_record("incentive", row["incentive_id"], lock=True)
            if difference > 0:
                if offer["archived"] or offer["stock"] < 1:
                    raise BusinessError("There are no available places for this incentive.")
                if self._snapshot(offer) != self._snapshot(row):
                    raise BusinessError("The offering changed. Review its current terms.")
                if row["minimum_bottles"]:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                        (row["student_id"],),
                    )
                    cursor.execute(
                        """SELECT coalesce(sum(amount), 0) AS bottles FROM looply.point_ledger
                           WHERE student_id=%s AND submission_id IS NOT NULL""",
                        (row["student_id"],),
                    )
                    if cursor.fetchone()["bottles"] < row["minimum_bottles"]:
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

    def get_change(self, undo_id, *, lock=False):
        """Read persisted actor, action, target and inverse state for the service's authorization."""
        try:
            key = UUID(str(undo_id))
        except ValueError as exc:
            raise BusinessError("Unknown undo action.") from exc
        query = "SELECT * FROM looply.undo_changes WHERE undo_id = %s"
        if lock:
            query += " FOR UPDATE"
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (key,))
            row = cursor.fetchone()
        if row is None:
            raise BusinessError("Unknown undo action.")
        return row

    def list_changes(self, actor_id):
        """Return the actor's outstanding inverse operations whose target version is still current."""
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """SELECT u.undo_id, u.kind, u.record_id, u.action, u.prior, u.created_at
                   FROM looply.undo_changes u
                   LEFT JOIN looply.submissions s ON u.kind='submission' AND s.id=u.record_id
                   LEFT JOIN looply.incentives i ON u.kind='incentive' AND i.id=u.record_id
                   LEFT JOIN looply.requests r ON u.kind='request' AND r.id=u.record_id
                   WHERE u.actor_id=%s AND u.undone_at IS NULL
                     AND u.expected_version=coalesce(s.version,i.version,r.version)
                   ORDER BY u.created_at DESC, u.undo_id""",
                (_identity(actor_id),),
            )
            return cursor.fetchall()

    def undo(self, undo_id, *, external_reversal_confirmed=False):
        """Compensate one authorized command and reject stale or repeated inversions."""
        with self._write() as cursor:
            change = self.get_change(undo_id, lock=True)
            if change["undone_at"] is not None:
                raise BusinessError("This action was already undone.")
            kind = change["kind"]
            id = change["record_id"]
            row = self.get_record(kind, id, lock=True)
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
                "UPDATE looply.undo_changes SET undone_at=now(), undone_by=%s WHERE undo_id=%s",
                (self.actor_id, change["undo_id"]),
            )
            return _receipt(updated)
