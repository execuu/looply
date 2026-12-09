"""Local presentation settings, scoped to one guest or one account on one host."""

import hashlib
import json

from services.client import ClientError

DISPLAY_OPTIONS = {
    "theme": ("Light", "Dark"),
    "order": ("Newest first", "Oldest first"),
    "filter": ("All", "Draft", "Submitted", "Approved", "Applied", "Rejected", "Cancelled"),
}
DISPLAY_DEFAULTS = {key: choices[0] for key, choices in DISPLAY_OPTIONS.items()}
GUEST_KEY = "looply.display.guest"


def profile_key(origin: str, account_id) -> str | None:
    """Build a local settings key from the server's stable, non-secret account ID."""
    if type(account_id) not in (str, int) or not str(account_id).strip():
        return None
    identity = json.dumps([origin, str(account_id)], ensure_ascii=True).encode()
    return "looply.display." + hashlib.sha256(identity).hexdigest()


async def load_display(store, key, defaults=DISPLAY_DEFAULTS):
    """Load a single saved profile, falling back safely for older or invalid values."""
    if store is None or key is None:
        return dict(defaults)
    raw = await store.get(key)
    try:
        data = json.loads(raw) if isinstance(raw, str) else {}
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {
        name: data[name] if data.get(name) in choices else defaults[name]
        for name, choices in DISPLAY_OPTIONS.items()
    }


async def write_setting(store, key, value):
    """Surface a platform preference write failure to the settings form."""
    if await store.set(key, value) is False:
        raise ClientError("Preferences could not be saved on this device.")
