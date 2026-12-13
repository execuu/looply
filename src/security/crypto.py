"""Field-level encryption and masking for confidential demo values."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from security.keys import load_or_create_key

TEST_KEY = hashlib.sha256(b"looply-test-field-key").digest()


class FieldCipher:
    """Encrypt one confidential field at rest with Fernet and mask it for display."""

    def __init__(self, key: bytes | None = None):
        key = key or load_or_create_key("LOOPLY_FIELD_KEY", "field.key")
        self._fernet = Fernet(base64.urlsafe_b64encode(key))

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(str(value).encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(str(token).encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, TypeError):
            return ""

    @staticmethod
    def mask(value: str) -> str:
        value = str(value or "")
        return f"{value[:1]}***" if value else ""
