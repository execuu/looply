#!/usr/bin/env bash
# Run the repository suite against a fresh database accessible only on a private socket.
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v pg_config >/dev/null; then
    export PATH="$PATH:$(pg_config --bindir)"
fi
for tool in initdb pg_ctl createdb psql; do
    command -v "$tool" >/dev/null || { echo "Install PostgreSQL server tools ($tool is missing)." >&2; exit 1; }
done
scratch=$(mktemp -d)
scratch=$(cd "$scratch" && pwd)
trap 'pg_ctl -D "$scratch/data" -m immediate stop >/dev/null 2>&1 || true; rm -rf -- "$scratch"' EXIT
initdb -D "$scratch/data" -U postgres --auth-local=trust --auth-host=reject --no-locale -E UTF8 >/dev/null
export PGHOST="$scratch" PGPORT=5432 PGUSER=postgres PGDATABASE=looply_test
pg_ctl -D "$scratch/data" -l "$scratch/server.log" -o "-k '$scratch' -c listen_addresses=''" -w start >/dev/null
createdb "$PGDATABASE"
psql -X -v ON_ERROR_STOP=1 -c 'CREATE ROLE looply_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS' >/dev/null
python scripts/sync_schema.py --check
psql -X -v ON_ERROR_STOP=1 -f supabase/schema.sql >/dev/null
if [[ ${1:-} == --check-recovery ]]; then
    createdb looply_restore_test
    python tests/verify_business_recovery.py
    exit
fi
export PGUSER=looply_app
export LOOPLY_TEST_DSN
LOOPLY_TEST_DSN=$(python -c 'import os; from psycopg.conninfo import make_conninfo; print(make_conninfo(host=os.environ["PGHOST"], port=os.environ["PGPORT"], dbname="looply_test", user="looply_app"))')
python -m pytest "$@"
