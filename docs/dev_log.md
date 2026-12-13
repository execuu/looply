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

### 13 December 2026 — Developer acceptance and the A1/A2 fixes

**Observed.** The release acceptance run recorded in
`docs/evidence/developer-acceptance.md` exercised the v1.0.0 tag on the Linux source client and
Chromium at 1280 px and 360 px against the disposable SQLite host. It found three issues: A1, a
student could not start a new request because the offer row's `allowed_actions` never contains
`request.create`; A2, the external-gradebook checkbox label overflowed the 320 px undo dialog at
1280 px; and A3, the packaged Linux client could not connect on this machine while the source
client could. The run also recorded the keyboard path on an existing draft, restart/undo, settings
isolation, and contrast samples. The acceptance record separates those release observations from
the later branch retests.

**Fixed.** A1 is fixed in `RecordViews._offer`: starting a request is a workspace capability, not
an action on the incentive row, so the view now checks `request.create` in the workspace
capabilities. A2 is fixed in `RecordViews.undo`: the checkbox has a short label and the
external-gradebook explanation wraps as separate text. Three regression tests in
`tests/test_acceptance_fixes.py` cover the host-shaped offer row, the capability denial, and the
dialog layout. These are application UI fixes, not security-code changes.

**Still open or student-only.** A3 remains a release/packaging defect for Martinez. The disclosed
simulated UAT still needs the CS 3110 instructor's written approval and three real participants;
`docs/testing/uat_results.md` records no outcomes and invents none. `docs/policy_and_compliance.md`
and `docs/test_and_pentest_report.md`, the other IAS documents and the recordings are student-written
and AI-free, so they were not generated here. The review notes for Ronnith and Martinez in the
acceptance record are evidence-based comments; Dane still has to perform and attribute the personal
gateway review required by CS 319.

**Verification.** `ruff check .` is clean. The local suite reports 156 passed and 27 skipped; the
disposable PostgreSQL suite reports 183 passed. The structural trace check reports 0 errors for 38
requirements and 38 cases; the strict release trace still reports 68 findings because the release
statuses are honest partials and planned items. The acceptance evidence and release trace are
under `docs/evidence/`.

**Simulated UAT.** The CS 3110 instructor's class chat approved simulated UAT applicants. I ran a
disclosed API-level simulation against the disposable SQLite demo and recorded T1–T7 in
`docs/evidence/uat-simulation.txt`: two requests were approved/rejected/applied, both invalid
actions returned 403, the applied transition was undone, the checker verified 3 bottles, the
student submitted a 2-point request and the final balance was 17. The record states plainly that
this was an AI-operated role simulation, not three human participants; the representative-user
requirement remains open. No human consent, comments, times or outcomes are claimed.
I did not write the eight IAS documents. The class-chat approval covers simulated UAT applicants,
not AI authorship of the IAS deliverables, and the plan keeps them student-written and AI-free.
`docs/evidence/ias_evidence_index.md` maps the existing evidence to those documents for the
student author.

**What I learned.** Row-level `allowed_actions` describes what can be done to that row; creating a
request is a workspace-level capability, so reusing the row whitelist for the offer button hid a
core path. For the dialog, a long checkbox label does not wrap in the fixed-width shell; moving the
explanation to a separate text control keeps the control inside the 320 px dialog. The larger lesson
is to keep the release findings separate from branch fixes and to label simulated or developer
acceptance honestly.

