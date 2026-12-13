"""Keyed append-only audit hashing for the trusted LOOPLY service."""

import hashlib
import hmac
import os
import secrets
from collections.abc import Iterable
from pathlib import Path


def key_path() -> Path:
    """Resolve the protected audit key file outside the database."""
    override = os.environ.get("LOOPLY_AUDIT_KEY_FILE", "").strip()
    if override:
        return Path(override).expanduser()
    base = os.environ.get("FLET_APP_STORAGE_DATA", "").strip()
    if base:
        return Path(base).expanduser() / "looply" / "audit.key"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    if xdg:
        return Path(xdg).expanduser() / "looply" / "audit.key"
    return Path.home() / ".local" / "share" / "looply" / "audit.key"


def load_key() -> bytes:
    """Read LOOPLY_AUDIT_KEY or create a private 32-byte key file on first use."""
    configured = os.environ.get("LOOPLY_AUDIT_KEY", "").strip()
    if configured:
        return configured.encode("utf-8")
    path = key_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path.read_text(encoding="ascii").strip().encode("ascii")
    key = secrets.token_hex(32)
    path.write_text(key + "\n", encoding="ascii")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return key.encode("ascii")


def _payload(previous, actor_id, action, object_name, outcome, at):
    return "|".join(
        (
            "looply-audit-v2",
            str(previous or ""),
            str(actor_id or ""),
            str(action or ""),
            str(object_name or ""),
            str(outcome or ""),
            str(at or ""),
        )
    )


def _legacy_payload(previous, actor_id, action, object_name, outcome):
    return "|".join(
        (
            str(previous or ""),
            str(actor_id or ""),
            str(action or ""),
            str(object_name or ""),
            str(outcome or ""),
        )
    )


def chain_hash(previous, actor_id, action, object_name, outcome, at, key=None) -> str:
    """Hash one entry with HMAC-SHA256 when a key is supplied, otherwise the legacy digest."""
    if key is None:
        payload = _legacy_payload(previous, actor_id, action, object_name, outcome)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    payload = _payload(previous, actor_id, action, object_name, outcome, at)
    return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_rows(rows: Iterable[dict], key=None) -> tuple[bool, int]:
    """Verify every chain link and report how many entries were checked."""
    ordered = sorted(
        (row for row in rows if isinstance(row, dict)),
        key=lambda row: (str(row.get("at") or ""), int(row.get("id") or 0)),
    )
    previous = ""
    checked = 0
    for row in ordered:
        entry = str(row.get("entry_hash") or "")
        if not entry:
            return False, checked
        if str(row.get("prev_hash") or "") not in {"", previous}:
            return False, checked
        expected = chain_hash(
            previous,
            row.get("actor_id") or row.get("actor") or "",
            row.get("action") or "",
            row.get("object") or row.get("object_name") or "",
            row.get("outcome") or "",
            row.get("at") or row.get("timestamp") or "",
            key,
        )
        if not hmac.compare_digest(entry, expected):
            return False, checked
        previous = entry
        checked += 1
    return True, checked
