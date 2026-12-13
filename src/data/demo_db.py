"""Locate and open the offline LOOPLY demo database in the user's data folder."""

import os
import sqlite3
import sys
from pathlib import Path

SCHEMA_VERSION = 2
SCHEMA_PATH = Path(__file__).with_name("demo_schema.sql")
DATABASE_NAME = "looply-demo.db"


def _data_directory() -> Path:
    """Resolve the per-user data directory in the documented preference order."""
    flet = os.environ.get("FLET_APP_STORAGE_DATA", "").strip()
    if flet:
        return Path(flet).expanduser() / "looply"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    if xdg:
        return Path(xdg).expanduser() / "looply"
    if sys.platform.startswith("win"):
        local = os.environ.get("LOCALAPPDATA", "").strip()
        if local:
            return Path(local).expanduser() / "LOOPLY"
        return Path.home() / "AppData" / "Local" / "LOOPLY"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "LOOPLY"
    return Path.home() / ".local" / "share" / "looply"


def data_directory() -> Path:
    """Return the per-user folder that holds the demo database and key files."""
    return _data_directory()


def demo_database_path() -> Path:
    """Return the database file used when LOOPLY runs without PostgreSQL."""
    return _data_directory() / DATABASE_NAME


def connect_demo() -> sqlite3.Connection:
    """Open the demo database, enabling foreign keys and creating the schema once."""
    path = demo_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    initialize_demo(connection)
    return connection


def initialize_demo(connection: sqlite3.Connection) -> None:
    """Apply the demo schema to an empty or uninitialized SQLite database."""
    connection.execute("PRAGMA foreign_keys = ON")
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version >= SCHEMA_VERSION:
        return
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
