"""Verify a populated business-schema restore on the disposable runner's two local databases."""

import os
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.conninfo import make_conninfo

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from data.repositories import BusinessRepository
from scripts.database_recovery import backup, fingerprint, restore
from scripts.seed_demo import DEMO_PROFILES, populate_business_rows
from services.business import apply_business_command


def main():
    """Populate all tables, restore, compare every row, and verify restored writes and history."""
    directory = Path(os.environ["PGHOST"])
    if not directory.is_dir() or not (directory / ".s.PGSQL.5432").is_socket():
        raise SystemExit("Run bash tests/run_postgres.sh --check-recovery on its private socket.")
    local = {"host": str(directory), "port": 5432}
    source = make_conninfo(**local, dbname="looply_test", user="looply_app")
    target = make_conninfo(**local, dbname="looply_restore_test", user="postgres")
    runtime_target = make_conninfo(**local, dbname="looply_restore_test", user="looply_app")
    ids = {name: "fixture-" + name for name, _, _ in DEMO_PROFILES}
    student = ids["leaf.student"]
    with psycopg.connect(source) as conn:
        populate_business_rows(conn, ids)
        populate_business_rows(conn, ids)
        repo = BusinessRepository(conn, student)
        item, = repo.list_incentives(instructor_id=ids["reed.instructor"])
        form = {"incentive_id": item["id"], "client_request_id": str(uuid4())}
        request = apply_business_command(repo, "request.create", form, student_id=student)
        submitted = repo.transition_request(request["id"], request["version"], "submitted")
        expected = repo.summary(student)
        assert expected["balance"] == 10
    before = fingerprint(source, ["looply"])
    assert all(row["rows"] > 0 for row in before.values())
    archive = directory / "looply-test.dump"
    backup(archive, source, ["looply"])
    restore(archive, target, ["looply"])
    after = fingerprint(runtime_target, ["looply"])
    assert before == after
    for table, row in before.items():
        print(f"{table}  {row['rows']} rows  SHA-256 {row['sha256']}  MATCH")
    with psycopg.connect(runtime_target) as conn:
        restored = BusinessRepository(conn, student)
        assert restored.summary(student) == expected
        assert apply_business_command(restored, "request.create", form, student_id=student) == request
        cancelled = restored.transition_request(request["id"], submitted["version"], "cancelled")
        assert restored.summary(student)["balance"] == 20
        restored.undo(cancelled["undo_id"])
        assert restored.summary(student) == expected
        new = restored.create_request(student, item["id"])
        assert new["id"] > request["id"]
    print("Verified original receipt, wallet, new identity sequence, cancellation and undo on the restored copy.")


if __name__ == "__main__":
    main()
