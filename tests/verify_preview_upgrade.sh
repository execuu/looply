#!/usr/bin/env bash
set -euo pipefail
# Compare a populated preview database with the schema installed by the current checkout.
# Requires Git history including preview-0.1.0, the project environment and PostgreSQL server tools.
cd "$(dirname "$0")/.."
export PATH="$PATH:$(pg_config --bindir)"
project_python=$(command -v python)
tmp=$(mktemp -d)
export PGHOST="$tmp" PGPORT=5432 PGUSER=postgres
trap 'pg_ctl -D "$tmp/data" -m immediate stop >/dev/null 2>&1 || true; rm -rf -- "$tmp"' EXIT
initdb -D "$tmp/data" --no-locale -E UTF8 -U postgres --auth-local=trust --auth-host=reject >/dev/null
pg_ctl -D "$tmp/data" -o "-k '$tmp' -c listen_addresses=''" -l "$tmp/pg.log" -w start >/dev/null
createdb preview
createdb fresh
psql -X -qd preview -v ON_ERROR_STOP=1 -c 'CREATE ROLE looply_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS'
mkdir "$tmp/baseline"
git archive preview-0.1.0 | tar -x -C "$tmp/baseline"
psql -X -qd preview -v ON_ERROR_STOP=1 -f "$tmp/baseline/src/data/schema.sql" -f "$tmp/baseline/src/data/runtime_grants.sql"
psql -X -qd fresh -v ON_ERROR_STOP=1 -f supabase/schema.sql
(cd "$tmp/baseline" && "$project_python" - <<'PY'
import psycopg
from scripts.seed_demo import DEMO_PROFILES, populate_business_rows
from data.repositories import BusinessRepository
ids={name:name for name,_,_ in DEMO_PROFILES}
with psycopg.connect("dbname=preview user=looply_app") as c:
    populate_business_rows(c,ids)
    repo=BusinessRepository(c,ids["leaf.student"])
    item,=repo.list_incentives()
    draft=repo.create_request(ids["leaf.student"],item["id"])
    repo.transition_request(draft["id"],draft["version"],"submitted")
    assert repo.summary(ids["leaf.student"])["balance"]==10
PY
)
export LOOPLY_DATABASE_URL='dbname=preview user=looply_app'
python scripts/database_recovery.py fingerprint > "$tmp/before.json"
psql -X -qd preview -v ON_ERROR_STOP=1 -f supabase/migrations/20261209175955_register_recycling_students.sql
python - "$tmp/before.json" <<'PY'
import json,sys
from scripts.database_recovery import fingerprint
import psycopg
def schema(database):
    with psycopg.connect(dbname=database,user="postgres") as c:
        return tuple(c.execute(q).fetchall() for q in [
            """SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns
                WHERE table_schema='looply' ORDER BY 1,2""",
            """SELECT conname,pg_get_constraintdef(oid) FROM pg_constraint
                WHERE connamespace='looply'::regnamespace ORDER BY 1,2""",
            """SELECT relname,relrowsecurity,relforcerowsecurity,relacl::text FROM pg_class
                WHERE relnamespace='looply'::regnamespace AND relkind IN ('r','S') ORDER BY 1""",
            """SELECT tablename,policyname,roles,cmd,qual,with_check FROM pg_policies
                WHERE schemaname='looply' ORDER BY 1,2"""])
before=json.load(open(sys.argv[1]))
after=fingerprint('dbname=preview user=looply_app',['looply'])
assert after.pop('looply.student_profiles')['rows']==1
assert before==after,(before,after)
for pgold, pgnew in zip(schema('preview'), schema('fresh'), strict=True):
    assert pgold == pgnew, ([row for row in pgold if row not in pgnew], [row for row in pgnew if row not in pgold])
print("Populated preview-0.1.0 upgrade: all original six tables retained their row counts and SHA-256 digests.")
print("One pre-existing student ID backfilled. Column definitions, constraints, table/sequence grants, RLS and policies match a fresh installation.")
PY
