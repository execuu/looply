"""Password storage, legacy compatibility and login-throttle checks."""

import base64
import hashlib

import pytest

from security import auth

PASSWORD = "correct-horse-battery"


def legacy_hash(password, *, iterations=auth.PBKDF2_ITERATIONS):
    """Build the retired PBKDF2 representation for the compatibility path."""
    salt = b"0123456789abcdef"
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "$".join(
        (
            "pbkdf2_sha256",
            str(iterations),
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def test_new_hashes_use_bcrypt_and_verify():
    """New passwords are stored as salted bcrypt values, not plaintext or PBKDF2."""
    encoded = auth.hash_password(PASSWORD)
    assert encoded.startswith(("$2a$", "$2b$", "$2y$"))
    assert auth.verify_password(PASSWORD, encoded)
    assert not auth.verify_password("wrong-password", encoded)
    assert not auth.verify_password(PASSWORD, "not-a-hash")
    assert auth.needs_rehash(encoded) is False


def test_legacy_pbkdf2_hashes_still_verify_and_are_flagged():
    """Existing demo databases can sign in once and then be upgraded to bcrypt."""
    encoded = legacy_hash(PASSWORD)
    assert auth.verify_password(PASSWORD, encoded)
    assert not auth.verify_password("wrong-password", encoded)
    assert auth.needs_rehash(encoded) is True


@pytest.mark.parametrize(
    "password",
    [
        "short",
        "password",
        "password123",
        " leading-space-password",
        "trailing-space-password ",
        "x" * 73,
    ],
)
def test_password_policy_rejects_weak_or_unrepresentable_values(password):
    """The policy rejects short, common, padded and over-72-byte passwords."""
    with pytest.raises(ValueError):
        auth.hash_password(password)


def test_login_throttle_locks_then_expires():
    """A key locks after the failure limit and becomes usable after the interval."""
    now = [0.0]
    throttle = auth.LoginThrottle(
        limit=3, window=60, lockout=120, clock=lambda: now[0]
    )
    for _ in range(2):
        throttle.failure("leaf.student")
    assert throttle.locked("leaf.student") is False
    throttle.failure("leaf.student")
    assert throttle.locked("leaf.student") is True
    now[0] = 119
    assert throttle.locked("leaf.student") is True
    now[0] = 121
    assert throttle.locked("leaf.student") is False
    throttle.success("leaf.student")
    assert throttle.locked("leaf.student") is False


def test_login_throttle_ignores_old_failures_outside_the_window():
    """A failure older than the rolling window cannot contribute to a lockout."""
    now = [0.0]
    throttle = auth.LoginThrottle(
        limit=2, window=30, lockout=60, clock=lambda: now[0]
    )
    throttle.failure("leaf.student")
    now[0] = 31
    throttle.failure("leaf.student")
    assert throttle.locked("leaf.student") is False
    success = auth.LoginThrottle(limit=2, clock=lambda: now[0])
    success.failure("leaf.student")
    success.success("leaf.student")
    success.failure("leaf.student")
    assert success.locked("leaf.student") is False
