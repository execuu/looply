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

## Dane Jesimiell B. Rocil

### 12 December 2026 — Instructor acceptance console

**Built.** I added `InstructorConsole` as a Flet-free view model and an
`instructor_console(ui)` view inside the Incentives section. The console filters the
instructor-scoped request rows by status, course and search; shows pending, approved, applied,
rejected and reserved-point metrics plus the age of the oldest pending request; offers only the
approve, reject and mark-applied targets that the host permits; and records reversals through the
existing `change.undo` command. The records view change is one import and one render call. Tests
are headless and use a fake workspace with synthetic requests.

**One bug and the fix.** The undo dialog first decided whether to send the external-gradebook
confirmation by checking whether the checkbox object had been added to the dialog list. That was
fragile and could send the wrong flag if the dialog changed. I replaced it with an explicit
`requires = bool(change.get("requires_external_reversal"))` value and pass
`confirmed=external.value` only when that value is true. The view model still refuses the undo
without confirmation, so the friendly error is preserved even if a caller forgets the flag.

**Verification.** `ruff check .` is clean. `pytest -q` reports 133 passed and 27 skipped after
merging `main` at `d77e3ba` (96 and 27 before the merge), including 16 new instructor-console
tests. `bash tests/run_postgres.sh -q` reports 160 passed (123 before the merge). The console
was rendered at 360 px and 1280 px with a synthetic instructor workspace and captured in
`docs/screenshots/instructor-phone.png` and `docs/screenshots/instructor-desktop.png`.

**UAT.** I prepared the three-participant plan and the results template, but no representative
participants were available in the session window. I did not invent outcomes: `uat_results.md`
records every task as not run and explains the follow-up needed before release. The automated and
developer checks are recorded separately and are not presented as UAT.

**What I learned.** The console must derive everything from the snapshot the gateway already
scoped to the instructor; re-filtering the global display list would show the wrong queue. Filter
state also has to live outside the controls because every workspace publish rebuilds the screen.
Keeping the transition rules in the gateway and importing `NEXT_STATES` instead of duplicating
them made the allowed-target check short and consistent with the existing request view.

## Ronnith S. Gornal — 13 December 2026

**Built.** The IAS security hardening for my identity/RBAC/audit area: bcrypt password hashes
with a PBKDF2 compatibility upgrade, a login throttle with generic failures and denied-login
audit events, database-backed permissions (five roles and 26 grants, loaded for every workspace
and command), a keyed HMAC-SHA256 audit chain with a protected key file, denied-command audit
events, and the removal of password hashes from workspace responses. I also wrote
`docs/security_design.md` and `docs/rbac_gate_check.md` and updated the account evidence,
requirements, test cases and trace file. The instructor's 13 December chat approval for AI
assistance is recorded in `docs/approvals/ias-ai-approval-2026-12-13.md`; I still have to review
and explain every change in my own words.

**Bugs and fixes.** The first DB-permission version passed the permission dictionary into
`allowed_targets`, which expects the computed capability set, so a student's valid submit was
refused with "This status change is unavailable." I now compute capabilities from the grants
before the transition check. The HMAC chain also failed after a relogin because the gateway
hashed one timestamp while SQLite stored its own default timestamp; the append path now stores
the exact `at` value that was hashed. Both failures were caught by the new gateway and audit
tests before the documentation evidence was written.

**What I learned.** A permission system is only DB-backed if the service reloads it at decision
time; a cached matrix would not have shown the revoke in the SQLite cycle test. Key management
matters as much as the hash: the audit key must live outside the database and be backed up with
the records, or the chain cannot be verified after a restore. I also learned to fail closed on a
permission-store error and to keep denial events on the same append path as successful actions.

**Verification.** `ruff check .` clean; 174 headless tests passed and 27 skipped; 201
disposable-PostgreSQL tests passed; layer check 0 violations; structural trace 38 requirements,
38 cases, 15 recorded passes, 0 errors. Remaining honest gaps: Fernet field encryption,
identity/audit/encrypted backup-restore, PT01–PT10 and the recordings.
