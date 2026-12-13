"""Append-only audit hashing for the trusted LOOPLY service."""

import hashlib
import hmac
from collections.abc import Iterable


def chain_hash(
    previous: str,
    actor_id: str,
    action: str,
    object_name: str,
    outcome: str,
    at: str,
    key: bytes | None = None,
) -> str:
    """Hash one audit entry with its predecessor so edits break the chain.

    A keyed HMAC includes the timestamp; the legacy unkeyed format omits it so
    existing demo rows remain verifiable until they are rotated.
    """
    parts = [
        str(previous or ""),
        str(actor_id or ""),
        str(action or ""),
        str(object_name or ""),
        str(outcome or ""),
    ]
    if key:
        parts.append(str(at or ""))
        payload = "|".join(parts)
        digest = hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return "hmac-sha256:" + digest
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def verify_rows(rows: Iterable[dict], key: bytes | None = None) -> tuple[bool, int]:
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
        entry_text = str(entry)
        if entry_text.startswith("hmac-sha256:"):
            expected = chain_hash(
                previous,
                row.get("actor_id") or row.get("actor") or "",
                row.get("action") or "",
                row.get("object") or row.get("object_name") or "",
                row.get("outcome") or "",
                row.get("at") or row.get("timestamp") or "",
                key,
            )
        else:
            expected = chain_hash(
                previous,
                row.get("actor_id") or row.get("actor") or "",
                row.get("action") or "",
                row.get("object") or row.get("object_name") or "",
                row.get("outcome") or "",
                row.get("at") or row.get("timestamp") or "",
                None,
            )
        if entry_text != expected:
            return False, checked
        previous = entry_text
        checked += 1
    return True, checked
