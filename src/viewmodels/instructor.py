"""Derived instructor decision state for the academic incentives screen."""

from datetime import UTC, datetime

from viewmodels.workspace import NEXT_STATES, ClientError

NO_AGE = "—"


def _duration(delta):
    """Render an elapsed span in the largest whole unit a person can use."""
    seconds = max(int(delta.total_seconds()), 0)
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} hour{'s' if hours != 1 else ''}"
    days = hours // 24
    return f"{days} day{'s' if days != 1 else ''}"


def _points(row):
    """Read a request's quoted cost defensively; a malformed value reserves nothing."""
    try:
        return max(int(row.get("cost") or 0), 0)
    except (TypeError, ValueError):
        return 0


def _moment(value):
    """Read one host timestamp, treating a timezone-less value as UTC."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


class InstructorConsole:
    """Filter and decide the request rows the host has scoped to this instructor."""

    def __init__(self, workspace):
        self.workspace = workspace

    @property
    def requests(self):
        """Read the instructor-scoped requests without the student display filter."""
        return list(self.workspace.snapshot.get("requests", []))

    def rows(self, *, status="All", course="All", search=""):
        """Return requests matching the console's own status, course and text filters."""
        rows = self.requests
        if status and str(status).casefold() != "all":
            wanted = str(status).casefold()
            rows = [row for row in rows if str(row.get("status", "")).casefold() == wanted]
        if course and str(course).casefold() != "all":
            wanted = str(course).casefold()
            rows = [row for row in rows if str(row.get("course", "")).casefold() == wanted]
        term = str(search).casefold().strip()
        if term:
            rows = [
                row
                for row in rows
                if any(term in str(value).casefold() for value in row.values())
            ]
        return sorted(rows, key=self._order)

    def courses(self):
        """List the distinct courses present in the instructor-scoped queue."""
        names = {
            str(row.get("course", "")).strip()
            for row in self.requests
            if str(row.get("course", "")).strip()
        }
        return sorted(names, key=str.casefold)

    def metrics(self):
        """Summarize the scoped queue and the points still held by submissions."""
        rows = self.requests
        pending = [row for row in rows if str(row.get("status", "")).casefold() == "submitted"]
        statuses = [str(row.get("status", "")).casefold() for row in rows]
        moments = [moment for row in pending if (moment := _moment(row.get("created_at")))]
        return {
            "pending": len(pending),
            "approved": statuses.count("approved"),
            "applied": statuses.count("applied"),
            "rejected": statuses.count("rejected"),
            "reserved_points": sum(_points(row) for row in pending),
            "oldest_pending": (
                _duration(datetime.now(UTC) - min(moments)) if moments else NO_AGE
            ),
        }

    def age(self, row):
        """Describe how long a request has been waiting for its next decision."""
        moment = _moment(row.get("created_at"))
        return "" if moment is None else _duration(datetime.now(UTC) - moment)

    def can_decide(self, row, target):
        """Offer only transitions this account and the request row permit right now."""
        if not self.workspace.signed_in or "request.transition" not in self.workspace.capabilities:
            return False
        if not isinstance(row, dict) or target not in NEXT_STATES.get(row.get("status"), ()):
            return False
        actions = row.get("allowed_actions")
        if actions is not None and "request.transition" not in actions:
            return False
        targets = row.get("allowed_targets")
        return targets is None or target in targets

    async def decide(self, row, target):
        """Send one versioned status decision through the authorized command boundary."""
        if not self.can_decide(row, target):
            raise ClientError("This status change is unavailable for the current request.")
        return await self.workspace.execute(
            "request.transition",
            {
                "id": row["id"],
                "version": row.get("version"),
                "current_status": row.get("status"),
                "target": target,
            },
        )

    async def undo(self, change, *, confirmed=False):
        """Reverse one recorded decision, confirming any external gradebook correction."""
        if not self.workspace.signed_in or "change.undo" not in self.workspace.capabilities:
            raise ClientError("Undo is unavailable for this account.")
        identifier = change.get("id") or change.get("undo_id")
        if identifier is None:
            raise ClientError("Select a recorded decision to undo.")
        if change.get("requires_external_reversal") and not confirmed:
            raise ClientError("Confirm the external gradebook correction first.")
        return await self.workspace.execute(
            "change.undo",
            {"undo_id": identifier, "external_reversal_confirmed": bool(confirmed)},
        )

    @staticmethod
    def _order(row):
        """Order the queue oldest first so the longest wait is decided first."""
        moment = _moment(row.get("created_at"))
        return (moment or datetime.max.replace(tzinfo=UTC), int(row.get("id") or 0))
