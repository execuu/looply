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

**Built.** I reviewed the security hardening branch (PR #26) and wrote the IAS security design,
RBAC gate check, written-approval record and recording outline. My review fixes are in the
stacked branch: remove `password_hash` from workspace account rows, make the permission catalog
fail closed when a role has zero grants, reject a legacy unkeyed audit downgrade and a blank
digest, and audit an inactive-account login refusal. I added regression tests for those cases.

**Bugs and fixes.** The review found four concrete problems in the first hardening revision:
the workspace returned each account's bcrypt hash; `_capabilities()` fell back to the static
matrix when a role's grants were all revoked; `verify_rows()` accepted a legacy unkeyed digest
when a key was supplied; and it skipped a blank `entry_hash` instead of failing. Each is now
covered by a focused test. The lesson is that a "deny-by-default" claim has to survive an empty
catalog, not only a missing catalog.

**Still open.** A3 remains a release/packaging defect for Martinez. The disclosed simulated UAT
is recorded in `docs/testing/uat_results.md`; it is an AI-operated role simulation, not three human
participants, and no consent, comments, human times or representative-user outcomes are claimed.
The security design and RBAC gate check exist; the four remaining IAS documents are AI-assisted
drafts under the 13 December approval and need team review. The three recordings remain the
members' own. Dane still has to perform and attribute the personal gateway review required by
CS 319.

**Verification.** `ruff check .` clean; 166 headless tests passed and 27 skipped; 193
disposable-PostgreSQL tests passed; layer check 0 violations; structural trace 38 requirements,
38 cases, 16 recorded passes, 0 errors; the strict release trace reports 47 open diagnostics for
the remaining unexecuted classroom and IAS items.

**Simulated UAT.** The CS 3110 instructor's class chat approved simulated UAT applicants. I ran a
disclosed API-level simulation against the disposable SQLite demo and recorded T1–T7 in
`docs/evidence/uat-simulation.txt`: two requests were approved/rejected/applied, both invalid
actions returned 403, the applied transition was undone, the checker verified 3 bottles, the
student submitted a 2-point request and the final balance was 17. The record states plainly that
this was an AI-operated role simulation, not three human participants; the representative-user
requirement remains open. The separate 13 December CS 319 approval permits AI assistance for the
IAS security code and other deliverables with disclosure and team review; the remaining IAS
documents are drafted under that approval and are not presented as unaided work.

**What I learned.** Row-level `allowed_actions` describes what can be done to that row; creating a
request is a workspace-level capability, so reusing the row whitelist for the offer button hid a
core path. For the dialog, a long checkbox label does not wrap in the fixed-width shell; moving the
explanation to a separate text control keeps the control inside the 320 px dialog. A permission
system is only DB-backed if the service reloads it at decision time and fails closed when the
loaded set is empty. Key management matters as much as the hash: the audit key must live outside
the database and be backed up with the records, or the chain cannot be verified after a restore.
A verifier that silently accepts the old format is a downgrade path, even if the new format is
stronger. The larger lesson is to keep release findings separate from branch fixes and to label
simulated or developer acceptance honestly.

**Verification.** `ruff check .` clean; 166 headless tests passed and 27 skipped; 193
disposable-PostgreSQL tests passed; layer check 0 violations; structural trace 38 requirements,
38 cases, 16 recorded passes, 0 errors. Remaining honest gaps: the BIA/RTO and full restore
runbook, PT01–PT10, representative/simulated UAT and the recordings.

## Team 2 — 13 December 2026

**Built.** Completed the remaining IAS document set for the combined submission:
`docs/threat_model_and_risks.md`, `docs/bia_and_recovery.md`,
`docs/policy_and_compliance.md` and `docs/test_and_pentest_report.md`, plus the recorded restore
evidence in `docs/evidence/ias-restore.txt`. The documents use the observed security controls,
the PT01–PT10 checks, the backup/restore result and the 13 December AI-use approval.

**Verification.** The restore test preserved a balance of 21, five demo accounts, the encrypted
display name and a valid HMAC chain. The penetration tests cover SQL injection, IDOR, privilege
escalation, token tampering, lockout, audit tampering, immediate deactivation and key-file
separation. The key-loader fallback and A3 packaged-client CA handling remain open and are recorded
in the risk/BIA/test documents.

**AI assistance.** These drafts were prepared with AI assistance under the instructor's 13 December
approval. The named owners must review them, confirm the code references, and be able to explain
the content in the IAS recording.

## Team 2 — 13 December 2026 · release packaging

**Built.** Closed A3's packaging causes on `fix/packaged-client-a3` (PR #30). The trusted host now
bundles the student security gateway, the SQLite demo schema and the data/services modules, so the
packaged host reports accounts available. The packaged desktop self-test writes its JSON result
through `LOOPLY_SELF_TEST_OUTPUT` because Flet redirects stdout in the frozen runtime, and the Linux
job runs it under Xvfb before the workspace smoke test. The workflow also starts the host with the
fictional demo profile so the self-test can sign in.

**Verification.** The 13 December package run
([49102752150](https://github.com/execuu/looply/actions/runs/49102752150)) passed both targets:
health showed `accounts_available: true`; the packaged client returned `ok: true` with an account
ID and student capabilities through the HTTPS/CA/sign-in/workspace path; the desktop screenshot
showed the LOOPLY workspace; the APK built, installed and launched. Evidence is in
`docs/evidence/packaged-linux-self-test.txt`. `ruff check .` is clean; 196 PostgreSQL-backed tests
and 169 headless tests pass; coverage is 171/204 (83.8%) for services/viewmodels; layer check 0
violations; structural trace 0 errors; release trace 47 diagnostics.

**Still open.** The team must perform the human Settings-CA walkthrough on the final downloaded
binary, record the three course videos and upload them. PT09 key-loader fail-closed hardening and
the external peer exchange remain open. The A3 packaging work was AI-assisted under the 13 December
approval; the team reviewed the run and must be able to explain the fix.
