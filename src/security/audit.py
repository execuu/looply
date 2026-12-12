"""Append-only audit hashing for the trusted LOOPLY service."""

import hashlib
from collections.abc import Iterable


def chain_hash(
    previous: str,
    actor_id: str,
    action: str,
    object_name: str,
    outcome: str,
    at: str,
) -> str:
    """Hash one audit entry with its predecessor so edits break the chain."""
    payload = "|".join(
        (
            str(previous or ""),
            str(actor_id or ""),
            str(action or ""),
            str(object_name or ""),
            str(outcome or ""),
            str(at or ""),
        )
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_rows(rows: Iterable[dict]) -> tuple[bool, int]:
    """Verify every available chain link and report how many entries were checked."""
    ordered = sorted(
        (row for row in rows if isinstance(row, dict)),
        key=lambda row: (str(row.get("at") or ""), int(row.get("id") or 0)),
    )
    previous = ""
    checked = 0
    for row in ordered:
        entry = row.get("entry_hash")
        if not entry:
            continue
        expected = chain_hash(
            previous,
            row.get("actor_id") or row.get("actor") or "",
            row.get("action") or "",
            row.get("object") or row.get("object_name") or "",
            row.get("outcome") or "",
            row.get("at") or row.get("timestamp") or "",
        )
        if str(entry) != expected:
            return False, checked
        previous = str(entry)
        checked += 1
    return True, checked
