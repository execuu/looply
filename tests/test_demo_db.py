"""Headless checks for the offline demo database path, schema and connection helper."""

import sqlite3
import sys
from pathlib import Path

import pytest

from data.demo_db import SCHEMA_PATH, SCHEMA_VERSION, connect_demo, demo_database_path

EXPECTED_TABLES = {
    "student_profiles",
    "submissions",
    "incentives",
    "requests",
    "point_ledger",
    "undo_changes",
    "create_receipts",
    "accounts",
    "confidential_fields",
    "roles",
    "permissions",
    "account_roles",
    "role_permissions",
    "sessions",
    "audit_log",
}


def test_schema_creates_tables_and_checks_on_an_empty_file(tmp_path):
    """The SQL file is executable alone and enforces foreign keys and CHECK rules."""
    connection = sqlite3.connect(tmp_path / "empty.db", isolation_level=None)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    names = {
        row[0]
        for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert EXPECTED_TABLES <= names
    assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO submissions(student_id, recorder_id, quantity) VALUES (?,?,?)",
            ("missing-student", "checker", 3),
        )
    connection.execute("INSERT INTO student_profiles(student_id) VALUES ('leaf.student')")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO submissions(student_id, recorder_id, quantity) VALUES (?,?,?)",
            ("leaf.student", "checker", 0),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO incentives(instructor_id, course, title, cost, quiz_points, stock) "
            "VALUES ('reed.instructor', 'CCCS 106', 'Quiz', 1, 1, -1)"
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO accounts(account_id, username, display_name, status) "
            "VALUES ('acct-1', 'leaf.student', 'Leaf Student', 'locked')"
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO point_ledger(student_id, source_version, amount, reason) "
            "VALUES ('leaf.student', 1, 1, 'No source')"
        )
    connection.close()


def test_path_prefers_flet_then_xdg_then_the_platform_folder(tmp_path, monkeypatch):
    """The documented data-folder order is used, including macOS and Windows branches."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "flet"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert demo_database_path() == tmp_path / "flet" / "looply" / "looply-demo.db"

    monkeypatch.delenv("FLET_APP_STORAGE_DATA")
    assert demo_database_path() == tmp_path / "xdg" / "looply" / "looply-demo.db"

    monkeypatch.delenv("XDG_DATA_HOME")
    monkeypatch.setattr(sys, "platform", "darwin")
    assert demo_database_path() == (
        Path.home() / "Library" / "Application Support" / "LOOPLY" / "looply-demo.db"
    )

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    assert demo_database_path() == tmp_path / "local" / "LOOPLY" / "looply-demo.db"

    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(sys, "platform", "linux")
    assert demo_database_path() == (
        Path.home() / ".local" / "share" / "looply" / "looply-demo.db"
    )


def test_connect_demo_initializes_once_and_enables_foreign_keys(tmp_path, monkeypatch):
    """Opening twice keeps one schema and every connection can reject an unknown student."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    first = connect_demo()
    assert first.row_factory is sqlite3.Row
    assert first.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        first.execute(
            "INSERT INTO submissions(student_id, recorder_id, quantity) VALUES (?,?,?)",
            ("nobody", "checker", 1),
        )
    first.close()

    second = connect_demo()
    assert second.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert second.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert second.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='student_profiles'"
    ).fetchone()[0] == 1
    second.close()
    assert (tmp_path / "looply" / "looply-demo.db").exists()
