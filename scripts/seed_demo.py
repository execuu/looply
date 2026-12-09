"""Prepare fictional demo records from source after the team supplies identity provisioning."""

import argparse
import importlib
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data.repositories import BusinessRepository

DEMO_PROFILES = (
    ("leaf.student", "Leaf Student", "Student"),
    ("fern.checker", "Fern Checker", "Checker"),
    ("reed.instructor", "Reed Instructor", "Instructor"),
    ("pine.admin", "Pine Administrator", "Administrator"),
    ("mint.auditor", "Mint Auditor", "Auditor"),
)


def populate_business_rows(connection, identities):
    """Create one verified hand-in and one offering for provisioned fictional identities."""
    student = identities["leaf.student"]
    checker = BusinessRepository(connection, identities["fern.checker"])
    instructor = BusinessRepository(connection, identities["reed.instructor"])
    # Serialize repeated runs of this source-only fixture installer.
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('looply-demo-v1'))")
    if not checker.list_submissions(student_id=student):
        submission = checker.create_submission(student, 20)
        checker.verify_submission(submission["id"], submission["version"], 20)
    if not instructor.list_incentives(instructor_id=identities["reed.instructor"]):
        instructor.create_incentive("Quiz participation credit", "Demo Computing", 10, 1, 5)


def main() -> int:
    """List fictional names or ask the team's identity module to provision demo accounts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show fictional account names only")
    args = parser.parse_args()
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
    database_url = os.getenv("LOOPLY_DATABASE_URL")
    if not database_url:
        print("Set LOOPLY_DATABASE_URL in the host environment.")
        return 1
    with psycopg.connect(database_url) as connection:
        identities = demo.ensure_demo_accounts(connection, DEMO_PROFILES)
        populate_business_rows(connection, identities)
    print("Fictional demo setup complete. Use --list to see the usernames.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
