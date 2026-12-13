"""Password hashing and opaque session tokens for the trusted LOOPLY service."""

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt

PBKDF2_ITERATIONS = 600_000
BCRYPT_ROUNDS = 12
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_BYTES = 72
SESSION_HOURS = 8

_COMMON = {
    "password",
    "password123",
    "123456789012",
    "qwertyuiop12",
    "letmein12345",
    "admin1234567",
}


def validate_password(password: str) -> str:
    """Apply the shared password policy before a hash is stored."""
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Use a password of at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Use a password shorter than {MAX_PASSWORD_BYTES} bytes.")
    if password.casefold() in _COMMON:
        raise ValueError("Choose a less common password.")
    if password.strip() != password:
        raise ValueError("Do not start or end the password with spaces.")
    return password


def hash_password(password: str) -> str:
    """Return a salted bcrypt value suitable for the demo database."""
    validate_password(password)
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode(
        "ascii"
    )


def needs_rehash(encoded: str) -> bool:
    """Return true for legacy PBKDF2 hashes that should be upgraded on login."""
    return not str(encoded or "").startswith(("$2a$", "$2b$", "$2y$"))


def _verify_pbkdf2(password: str, encoded: str) -> bool:
    """Verify the legacy PBKDF2 format retained for existing demo databases."""
    try:
        algorithm, iterations, salt_text, digest_text = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def verify_password(password: str, encoded: str) -> bool:
    """Compare a submitted password with a bcrypt or legacy PBKDF2 value."""
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
    if encoded.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(password.encode("utf-8"), encoded.encode("ascii"))
        except (ValueError, TypeError):
            return False
    return _verify_pbkdf2(password, encoded)


def new_token() -> str:
    """Create an opaque bearer credential shown once to the client."""
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """Store only a one-way digest of the bearer credential."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def session_expiry(hours: int = SESSION_HOURS) -> str:
    """Return an ISO-8601 UTC expiry for a new session."""
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def expired(value: str | None) -> bool:
    """Treat a missing or malformed expiry as expired."""
    if not value:
        return True
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return True
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed <= datetime.now(UTC)
