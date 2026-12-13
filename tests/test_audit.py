"""Keyed audit-chain checks for the trusted service."""

from security import audit

KEY = b"looply-test-audit-key"


def entry(identifier, *, previous="", actor="pine.admin", action="request.transition",
          object_name="1", outcome="allowed", at="2026-12-13T00:00:00+00:00", key=KEY):
    """Build one stored audit row with a valid chain hash."""
    return {
        "id": identifier,
        "actor_id": actor,
        "action": action,
        "object": object_name,
        "outcome": outcome,
        "at": at,
        "prev_hash": previous,
        "entry_hash": audit.chain_hash(
            previous, actor, action, object_name, outcome, at, key
        ),
    }


def test_hmac_chain_accepts_an_ordered_valid_history():
    """A linked pair verifies regardless of the order supplied by the store."""
    first = entry(1)
    second = entry(2, previous=first["entry_hash"], at="2026-12-13T00:00:01+00:00")
    assert audit.verify_rows([second, first], KEY) == (True, 2)


def test_hmac_chain_detects_tampered_fields_and_links():
    """Changing an actor, outcome, time or predecessor breaks verification."""
    first = entry(1)
    second = entry(2, previous=first["entry_hash"], at="2026-12-13T00:00:01+00:00")
    for field, value in (
        ("actor_id", "someone.else"),
        ("outcome", "denied"),
        ("at", "2026-12-13T00:00:02+00:00"),
        ("prev_hash", "not-the-previous-entry"),
    ):
        tampered = dict(second)
        tampered[field] = value
        assert audit.verify_rows([first, tampered], KEY)[0] is False


def test_legacy_unkeyed_history_still_verifies_without_a_key():
    """Rows written by the pre-HMAC release remain readable with the legacy verifier."""
    first = entry(1, key=None)
    second = entry(2, previous=first["entry_hash"], at="2026-12-13T00:00:01+00:00", key=None)
    assert audit.verify_rows([first, second], None) == (True, 2)


def test_missing_or_blank_entry_hash_is_invalid():
    """A row without a digest cannot silently disappear from the verification count."""
    row = entry(1)
    row["entry_hash"] = ""
    assert audit.verify_rows([row], KEY) == (False, 0)


def test_key_file_is_created_private_and_reused(tmp_path, monkeypatch):
    """Without an environment key, the protected file is created once with owner-only mode."""
    monkeypatch.delenv("LOOPLY_AUDIT_KEY", raising=False)
    key_file = tmp_path / "looply" / "audit.key"
    monkeypatch.setenv("LOOPLY_AUDIT_KEY_FILE", str(key_file))
    first = audit.load_key()
    second = audit.load_key()
    assert first == second
    assert len(first) == 64
    assert key_file.read_text(encoding="ascii").strip() == first.decode("ascii")
    assert key_file.stat().st_mode & 0o777 == 0o600
