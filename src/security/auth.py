"""Password hashing and opaque session tokens for the trusted LOOPLY service."""

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

PBKDF2_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12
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
    if len(password.encode("utf-8")) > 256:
        raise ValueError("Use a password shorter than 256 bytes.")
    if password.casefold() in _COMMON:
        raise ValueError("Choose a less common password.")
    if password.strip() != password:
        raise ValueError("Do not start or end the password with spaces.")
    return password


def hash_password(password: str) -> str:
    """Return a salted PBKDF2-HMAC-SHA256 value suitable for the demo database."""
    validate_password(password)
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return "$".join(
        (
            "pbkdf2_sha256",
            str(PBKDF2_ITERATIONS),
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def verify_password(password: str, encoded: str) -> bool:
    """Compare a submitted password with a stored PBKDF2 value without leaking timing."""
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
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
