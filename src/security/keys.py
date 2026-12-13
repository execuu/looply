"""Load or create local secret keys without storing them in the database."""

import os
import secrets

from data.demo_db import data_directory


def load_or_create_key(env_name: str, filename: str) -> bytes:
    """Read a hexadecimal key from the environment, or create a private key file."""
    value = os.environ.get(env_name, "").strip()
    if value:
        try:
            return bytes.fromhex(value)
        except ValueError:
            return value.encode("utf-8")
    path = data_directory() / filename
    if path.exists():
        return bytes.fromhex(path.read_text(encoding="ascii").strip())
    key = secrets.token_hex(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(key, encoding="ascii")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return bytes.fromhex(key)
