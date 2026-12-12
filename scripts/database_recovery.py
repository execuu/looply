"""Back up LOOPLY schemas and verify restoration into a separate empty test database."""

import argparse
import hashlib
import json
import os
import re
import shutil

# PostgreSQL recovery requires the vendor CLI; invocations use fixed executables and no shell.
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path

import psycopg
from psycopg import pq, sql
from psycopg.conninfo import conninfo_to_dict

SOURCE = "LOOPLY_DATABASE_URL"
TARGET = "LOOPLY_RESTORE_DATABASE_URL"


def connection_setting(name):
    """Load an explicit operator-supplied database setting without printing credentials."""
    value = os.environ.get(name)
    if not value:
        raise ValueError(f"Set {name} before running this command.")
    return value


def tool_environment(uri):
    """Map libpq settings to a subprocess environment so credentials stay out of command arguments."""
    keys = {
        opt.keyword.decode(): opt.envvar.decode()
        for opt in pq.Conninfo.get_defaults()
        if opt.envvar
    }
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in set(keys.values()) | {SOURCE, TARGET}
    }
    settings = conninfo_to_dict(uri)
    for key, value in settings.items():
        if key not in keys:
            raise ValueError(f"PostgreSQL tool environment cannot use the connection option {key}.")
        env[keys[key]] = value
    if not env.get("PGDATABASE"):
        raise ValueError("Provide an explicit database name.")
    return env


def run_pg(executable, arguments, uri, *, output=subprocess.DEVNULL):
    """Run PostgreSQL client utilities without shell expansion or error output containing record values."""
    path = shutil.which(executable)
    if not path:
        raise ValueError(f"Install the PostgreSQL client tool {executable}.")
    result = subprocess.run(  # nosec B603
        [path, *arguments],
        env=tool_environment(uri),
        stdout=output,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise ValueError(
            f"{executable} failed. Verify the PostgreSQL client version, role grants, and database settings."
        )
    return result.stdout


def backup(archive, uri, schemas):
    """Write a compressed pg_dump snapshot to a new private file, retaining grants and sequence values."""
    if archive.exists():
        raise ValueError("A backup file already exists at this path.")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=archive.parent) as tmp:
        args = ["--no-password", "--format=custom", "--enable-row-security"]
        for schema in schemas:
            args.extend(["--schema", schema])
        run_pg("pg_dump", args, uri, output=tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, archive)


def restore(archive, target, schemas):
    """Restore a team-generated archive in one transaction into unused schema names in a separate database."""
    if not archive.is_file():
        raise ValueError("Select a team-generated PostgreSQL archive.")
    listing = run_pg("pg_restore", ["--list", str(archive)], target, output=subprocess.PIPE)
    archive_schemas = set(
        re.findall(r"^\d+; \d+ \d+ SCHEMA - ([a-z][a-z0-9_]*) ", listing.decode(), re.MULTILINE)
    )
    if archive_schemas != set(schemas):
        raise ValueError("The archive schema list must match the requested restore schemas.")
    with psycopg.connect(target, autocommit=True) as conn:
        for schema in schemas:
            if conn.execute("SELECT to_regnamespace(%s)", (schema,)).fetchone()[0] is not None:
                raise ValueError(
                    f"Restore requires an empty target. Schema {schema} already exists."
                )
        if conn.execute("SELECT to_regrole('looply_app')").fetchone()[0] is None:
            raise ValueError(
                "Provision the restricted looply_app role on the restore cluster first."
            )
    dbname = conninfo_to_dict(target)["dbname"]
    args = [
        "--no-password",
        "--single-transaction",
        "--exit-on-error",
        "--no-owner",
        "--dbname",
        dbname,
    ]
    run_pg("pg_restore", [*args, str(archive)], target)


def fingerprint(uri, schemas):
    """Produce deterministic row counts and hashes from a single read-only database snapshot."""
    result = {}
    with psycopg.connect(uri) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL TIME ZONE 'UTC'")
        for schema in sorted(schemas):
            tables = conn.execute(
                """SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                   WHERE n.nspname=%s AND c.relkind='r' ORDER BY c.relname""",
                (schema,),
            ).fetchall()
            if not tables:
                raise ValueError(f"Schema {schema} contains no visible tables.")
            for (table,) in tables:
                # A subquery makes the collation apply to the derived column explicitly.
                query = sql.SQL(
                    """SELECT encoded FROM (SELECT to_jsonb(t)::text AS encoded FROM {} AS t) records
                       ORDER BY encoded COLLATE "C" """
                ).format(sql.Identifier(schema, table))
                digest = hashlib.sha256()
                count = 0
                with conn.cursor(name="looply_recovery_read") as cursor:
                    cursor.execute(query)
                    for (encoded,) in cursor:
                        digest.update(encoded.encode("utf-8") + b"\n")
                        count += 1
                result[f"{schema}.{table}"] = {"rows": count, "sha256": digest.hexdigest()}
    return result


def main():
    """Run backup, restore, or evidence comparison from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--schema",
        action="append",
        dest="schemas",
        help="Application schema to include. Repeat for multiple schemas. Default is looply.",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("backup", help=f"Read {SOURCE} and create a new archive.").add_argument(
        "archive", type=Path
    )
    commands.add_parser(
        "restore", help=f"Restore only into a separate test database in {TARGET}."
    ).add_argument("archive", type=Path)
    compare = commands.add_parser(
        "fingerprint", help="Print per-table row counts and content hashes."
    )
    compare.add_argument(
        "--restored", action="store_true", help=f"Read {TARGET} in place of {SOURCE}."
    )
    args = parser.parse_args()
    schemas = args.schemas or ["looply"]
    if any(not re.fullmatch(r"[a-z][a-z0-9_]*", name) for name in schemas):
        parser.error("Provide literal lowercase PostgreSQL schema names.")
    try:
        if args.operation == "backup":
            backup(args.archive, connection_setting(SOURCE), schemas)
        elif args.operation == "restore":
            restore(args.archive, connection_setting(TARGET), schemas)
        else:
            uri = connection_setting(TARGET if args.restored else SOURCE)
            print(json.dumps(fingerprint(uri, schemas), indent=2, sort_keys=True))
    except (ValueError, OSError, psycopg.Error) as exc:
        if isinstance(exc, ValueError):
            print(str(exc), file=sys.stderr)
        else:
            print(
                f"Recovery command failed ({type(exc).__name__}). Check database access and file permissions.",
                file=sys.stderr,
            )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
