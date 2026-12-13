"""Prepare fictional demo records from source after the team supplies identity provisioning."""

import argparse
import importlib
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data.db import connect_database
from data.demo_db import connect_demo, demo_database_path
from data.repositories import BusinessRepository
from data.sqlite_repository import SQLiteBusinessRepository
from security import rbac

DEMO_PROFILES = (
    ("leaf.student", "Leaf Student", "Student"),
    ("fern.checker", "Fern Checker", "Checker"),
    ("reed.instructor", "Reed Instructor", "Instructor"),
    ("pine.admin", "Pine Administrator", "Administrator"),
    ("mint.auditor", "Mint Auditor", "Auditor"),
)

DEMO_LOCAL_ACCOUNTS = (
    ("leaf.student", "Leaf Student", ("Student",)),
    ("fern.student", "Fern Student", ("Student",)),
    ("fern.checker", "Fern Checker", ("Checker",)),
    ("reed.instructor", "Reed Instructor", ("Instructor",)),
    ("pine.admin", "Pine Administrator", ("Administrator",)),
    ("mint.auditor", "Mint Auditor", ("Auditor",)),
)


def populate_business_rows(connection, identities):
    """Create one verified hand-in and one offering for provisioned fictional identities."""
    student = identities["leaf.student"]
    checker = BusinessRepository(connection, identities["fern.checker"])
    administrator = BusinessRepository(connection, identities["pine.admin"])
    # Serialize repeated runs of this source-only fixture installer.
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('looply-demo-v1'))")
    administrator.enroll_student(student)
    if not checker.list_submissions(student_id=student):
        submission = checker.create_submission(student, 20)
        checker.verify_submission(submission["id"], submission["version"], 20)
    connection.execute("SELECT set_config('looply.demo_instructor', %s, true)",
                       (str(identities["reed.instructor"]),))
    seed = Path(__file__).resolve().parents[1] / "supabase" / "seed.sql"
    connection.execute(seed.read_text(encoding="utf-8"))



def seed_local(connection, *, password_hash=None):
    """Populate the offline SQLite demo with fictional records; safe to run twice.

    The gateway owns password hashing. Pass a precomputed hash with --password-hash, or
    leave it empty and let the gateway set one later.
    """
    admin = SQLiteBusinessRepository(connection, "pine.admin")
    checker = SQLiteBusinessRepository(connection, "fern.checker")
    instructor = SQLiteBusinessRepository(connection, "reed.instructor")
    student = SQLiteBusinessRepository(connection, "leaf.student")
    for account_id, display_name, roles in DEMO_LOCAL_ACCOUNTS:
        if admin.get_account_by_id(account_id) is None:
            admin.create_account(
                account_id, account_id, display_name, password_hash, status="active"
            )
        elif password_hash is not None:
            admin.set_password_hash(account_id, password_hash)
        for role in roles:
            admin.assign_role(account_id, role)
    for role, permissions in rbac.ROLE_CAPABILITIES.items():
        for permission in permissions:
            admin.grant_permission(role, permission)
    for student_id in ("leaf.student", "fern.student"):
        admin.enroll_student(student_id)
    if not student.list_submissions("leaf.student"):
        hand_in = checker.create_submission("leaf.student", 20)
        checker.verify_submission(hand_in["id"], hand_in["version"], 20)
    if not student.list_submissions("fern.student"):
        checker.create_submission("fern.student", 5)
    quiz = instructor.list_incentives("Practice quiz", instructor_id="reed.instructor")
    quiz_offer = quiz[0] if quiz else instructor.create_incentive(
        "Practice quiz", "CCCS 106", 4, 1, 5, minimum_bottles=2
    )
    project = instructor.list_incentives("Project bonus", instructor_id="reed.instructor")
    project_offer = project[0] if project else instructor.create_incentive(
        "Project bonus", "CS 319", 6, 2, 3
    )
    if not student.list_requests("leaf.student"):
        student.create_request("leaf.student", quiz_offer["id"])
    if not student.list_requests("fern.student"):
        student.create_request("fern.student", project_offer["id"])
    return {
        "database": str(demo_database_path()),
        "accounts": [account[0] for account in DEMO_LOCAL_ACCOUNTS],
        "students": ["leaf.student", "fern.student"],
        "incentives": [quiz_offer["id"], project_offer["id"]],
    }


def main() -> int:
    """List fictional names, seed SQLite locally, or provision the PostgreSQL demo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show fictional account names only")
    parser.add_argument(
        "--local", action="store_true", help="seed the offline SQLite demo database"
    )
    parser.add_argument(
        "--password-hash",
        help="precomputed hash for --local accounts; never pass a plaintext password",
    )
    args = parser.parse_args()
    if args.local:
        connection = connect_demo()
        try:
            seeded = seed_local(connection, password_hash=args.password_hash)
        finally:
            connection.close()
        print("Offline demo seeded at " + seeded["database"] + ".")
        print("Fictional accounts: " + ", ".join(seeded["accounts"]))
        return 0
    if args.password_hash:
        print("--password-hash is only valid with --local.")
        return 2
    if args.list:
        for username, _, role in DEMO_PROFILES:
            print(f"{username} ({role})")
        return 0
    try:
        demo = importlib.import_module("security.demo")
    except ModuleNotFoundError as exc:
        if exc.name not in {"security", "security.demo"}:
            raise
        print("Demo account setup is pending the team's security.demo module. No data was changed.")
        return 1
    try:
        with connect_database() as connection:
            identities = demo.ensure_demo_accounts(connection, DEMO_PROFILES)
            populate_business_rows(connection, identities)
    except (psycopg.Error, ValueError):
        print("Demo setup failed. Check the host database settings and schema. No changes were committed.")
        return 1
    print("Fictional demo setup complete. Use --list to see the usernames.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
