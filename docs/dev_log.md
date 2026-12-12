# Development log

Member sections are merged by the team leader. Each section records only work and tests the
named member can explain.

## Ronnith S. Gornal — 12 December 2026

**Built.** The Path A offline data layer for LOOPLY: `src/data/demo_schema.sql`,
`src/data/demo_db.py`, `src/data/sqlite_repository.py`, the `--local` mode of
`scripts/seed_demo.py`, and the headless suites `tests/test_demo_db.py` and
`tests/test_demo_repository.py`. The schema stores the business tables plus accounts, roles,
permissions, sessions and audit rows. The repository exposes the same business method contract
as `BusinessRepository` and adds account/session/audit storage for the host gateway. The seed
creates fictional students, a verified hand-in, two offers, two draft requests and six accounts
without storing a password.

**A bug and its fix.** My first version translated every SQLite `FOREIGN KEY constraint failed`
error into the friendly student message "Select an enrolled recycling student." That is right
for a submission or request, but wrong for account-role storage, where the foreign key is the
account. I moved the translation out of the generic transaction helper and into the
business-command `_write()` path, leaving storage methods to surface their own errors. The new
storage test caught the regression. A smaller bug was validating offer fields only after
opening the write transaction, so an invalid cost could touch the connection before it was
refused; validation now happens before `BEGIN IMMEDIATE`.

**What I learned.** SQLite's write concurrency is easier to reason about with explicit
`BEGIN IMMEDIATE` transactions and `connection.in_transaction` savepoints than with Python's
implicit transaction mode. I also learned to keep "storage" and "authorization" separate: the
repository persists a session, role link or audit row, but the gateway still owns every
security decision. The tests use only `tmp_path`; the offline suite passes without PostgreSQL,
and the disposable PostgreSQL suite still passes after the integration point was added.
