# Development log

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

**Verification.** `ruff check .` is clean. `pytest -q` reports 96 passed and 27 skipped, including
16 new instructor-console tests. `bash tests/run_postgres.sh -q` reports 123 passed. The console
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
