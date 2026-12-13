"""Password hashing, login throttling and opaque session tokens for the trusted LOOPLY service."""

import base64
import hashlib
import hmac
import secrets
import time
from datetime import UTC, datetime, timedelta

import bcrypt

BCRYPT_ROUNDS = 12
PBKDF2_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_BYTES = 72
SESSION_HOURS = 8

# A fixed, non-secret bcrypt value used to keep unknown-user checks comparable in cost.
DUMMY_PASSWORD_HASH = "$2b$12$/wguuJ2jeZswaNjpQS7dwO3b3ZPX2BNQTCn2ytsKjvkYI6kA3vsG6"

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
    """Return a salted bcrypt hash suitable for the trusted account store."""
    validate_password(password)
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    ).decode("ascii")


def _legacy_pbkdf2_match(password: str, encoded: str) -> bool:
    """Verify a hash written by the earlier PBKDF2 implementation for a compatible upgrade."""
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
    """Compare a submitted password with a stored bcrypt or legacy PBKDF2 value."""
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
    if encoded.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(password.encode("utf-8"), encoded.encode("ascii"))
        except ValueError:
            return False
    return _legacy_pbkdf2_match(password, encoded)


def needs_rehash(encoded: str) -> bool:
    """Report whether a verified hash uses the retired PBKDF2 representation."""
    return not (isinstance(encoded, str) and encoded.startswith(("$2a$", "$2b$", "$2y$")))


class LoginThrottle:
    """Temporarily lock one sign-in key after repeated failures inside a rolling window."""

    def __init__(self, *, limit=5, window=300.0, lockout=900.0, clock=time.monotonic):
        self.limit = max(int(limit), 1)
        self.window = float(window)
        self.lockout = float(lockout)
        self.clock = clock
        self._failures = {}
        self._locked_until = {}

    def _prune(self, key, now):
        cutoff = now - self.window
        events = [event for event in self._failures.get(key, []) if event >= cutoff]
        if events:
            self._failures[key] = events
        else:
            self._failures.pop(key, None)

    def locked(self, key) -> bool:
        """Return true while the key is serving its lockout interval."""
        now = self.clock()
        until = self._locked_until.get(key)
        if until is None:
            return False
        if until > now:
            return True
        self._locked_until.pop(key, None)
        return False

    def failure(self, key) -> None:
        """Record one failed attempt and start a lockout at the configured limit."""
        now = self.clock()
        self._prune(key, now)
        events = self._failures.setdefault(key, [])
        events.append(now)
        if len(events) >= self.limit:
            self._locked_until[key] = now + self.lockout
            self._failures.pop(key, None)

    def success(self, key) -> None:
        """Clear the failure window after a successful sign-in."""
        self._failures.pop(key, None)
        self._locked_until.pop(key, None)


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
