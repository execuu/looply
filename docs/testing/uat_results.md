# Simulated UAT — not representative-user acceptance

**Status on 13 December 2026:** The CS 3110 instructor's chat approval for simulated UAT applicants was received. An AI-operated API-level simulation of T1–T7 was run on 13 December and recorded in [`docs/evidence/uat-simulation.txt`](../evidence/uat-simulation.txt). No representative-user session was held. T1–T7 have simulated observations, not human participant outcomes.

## Simulated session — 13 December 2026

**Protocol:** disclosed simulation approved in the CS 3110 class chat (Friday 9:12 PM: “Good eve pips, you can simulate the UAT-applicants @everyone”). The original screenshot is retained by Dane; the transcription and full observation log are in [`uat-simulation.txt`](../evidence/uat-simulation.txt).

**Method and limitation:** one AI operator executed four role scenarios (student, instructor, checker, auditor) against the disposable SQLite demo and the real `DemoGateway`. These are role simulations, not human participants and not representative users. The elapsed values are service-call durations, not human task times. No consent, human comments or representative-user acceptance is claimed.

| Task | Simulated role | Observed outcome | Result |
|---|---|---|---|
| T1 Find a pending request | Instructor | Requests #1 and #2 were both `submitted` in the scoped queue. | Pass (simulated) |
| T2 Approve a request | Instructor | Request #1 became `approved` at version 3. | Pass (simulated) |
| T3 Reject another request | Instructor | Request #2 became `rejected` at version 3. | Pass (simulated) |
| T4 Mark an approved request applied | Instructor | Request #1 became `applied` at version 4. | Pass (simulated) |
| T5 Invalid action refused | Student + instructor | Approval by the student and applied-by-instructor on a submitted request both returned HTTP 403, “This status change is unavailable.” | Pass (refused) |
| T6 Undo a status change | Instructor | The applied transition was undone with external confirmation; request #1 returned to `approved` at version 5. | Pass (simulated) |
| T7 Checker-to-student handoff | Checker + student | 3 bottles verified; a 2-point offer was created; the student submitted a request. Final summary: balance 17, 23 bottles, request `submitted`. | Pass (simulated) |
| Audit check | Auditor | `audit.verify` returned `{"valid": true, "checked": 16}`. | Pass (observed) |

The earlier representative-user record is retained below. It has no human participant outcomes and must not be replaced by the simulation.

## Earlier instructor-acceptance record

**Feature:** Instructor decision console  
**Branch:** `feat/instructor-acceptance`  
**Session window:** 12 December 2026  
**Assigned facilitator:** Dane Jesimiell B. Rocil

**Overall status:** **Not executed — no representative participants were available.**

### 1. Summary

No three-user UAT session was held for this branch. The session window did not produce three
representative users who are independent of the project team. The team members are excluded by
the UAT plan, and no invented participants or outcomes are recorded here.

Every task below is therefore recorded as **not run**. The automated checks in section 4 were
executed, but they are developer verification and do not satisfy a three-user UAT requirement.

### 2. Participant record

| ID | Representative role | Session | Time | Impediment | Comment |
|---|---|---|---|---|---|
| P1 | Student | Not held | — | Participant unavailable during the session window | No result recorded |
| P2 | Instructor from another course | Not held | — | Participant unavailable during the session window | No result recorded |
| P3 | Department staff or peer reviewer | Not held | — | Participant unavailable during the session window | No result recorded |

No consent, recording or personal data was collected because no session took place.

### 3. Task results

| Task | P1 | P2 | P3 | Notes |
|---|---|---|---|---|
| T1 Find a pending request | Not run | Not run | Not run | Awaiting a representative participant |
| T2 Approve a request | Not run | Not run | Not run | Awaiting a representative participant |
| T3 Reject another request | Not run | Not run | Not run | Awaiting a representative participant |
| T4 Mark an approved request applied | Not run | Not run | Not run | Awaiting a representative participant |
| T5 Confirm an invalid action is refused | Not run | Not run | Not run | Awaiting a representative participant |
| T6 Undo a status change | Not run | Not run | Not run | Awaiting a representative participant |

### 4. Developer verification (not UAT)

These checks were run on the feature branch with synthetic request rows. They support the
implementation but are not user acceptance evidence.

| Check | Result | Evidence |
|---|---|---|
| `ruff check .` | Pass | Clean working tree at the test commit |
| `pytest -q` | 156 passed, 27 skipped | Headless suite after the A1/A2 acceptance fixes; includes 16 instructor-console tests and 3 acceptance regressions |
| `bash tests/run_postgres.sh -q` | 183 passed | Disposable PostgreSQL suite after the same fixes |
| Console render at 1280 px | Pass (developer review) | `docs/screenshots/instructor-desktop.png` |
| Console render at 360 px | Pass (developer review) | `docs/screenshots/instructor-phone.png` |

The screenshots show the console with synthetic requests at statuses `submitted`, `approved`,
`applied` and `rejected`, two courses, metric cards, filters and the undo card. The desktop view
shows the two-column request layout; the phone view shows the stacked layout without clipped
labels or controls.

### 5. Defects

No user-facing defect was reported because no user session was held. The automated checks cover
the invalid-transition refusal, the decision payloads and the undo payload.

## Session record for the next run

### Facilitator preflight for a human session

- [x] Attach the CS 3110 instructor's written approval for a disclosed simulated UAT. The chat transcription and source note are in `docs/evidence/uat-simulation.txt`; the original screenshot is retained by Dane.
- [ ] Recruit three real people; do not use the three project members and do not invent participants.
- [x] Prepare the disposable fixture and record the exact served commit for the simulated run; repeat for any human session.
- [ ] Obtain consent; use anonymous participant IDs and synthetic accounts only.
- [ ] Run T1–T7 with human participants and record their outcome, elapsed time, impediment, comment, device and viewport. The 13 December simulation is an AI-operated walkthrough, not a human session.
- [ ] Retest any defect and keep the original observation next to the retest.
- [x] Label the simulation record “Simulated UAT — not representative-user acceptance”.

Use one row per participant and task, including T7. Leave the table empty until a person performs a task. Record protocol (approved simulation or representative users), approval reference where applicable, session date, commit, device/OS, viewport and consent before entering observations. Use anonymous IDs and synthetic account data.

| Participant ID and role | Task | Outcome | Elapsed time | Help or impediment | Participant comment | Defect, severity and retest reference |
|---|---|---|---|---|---|---|

Retain the original observation when adding a retest. The [developer acceptance evidence](../evidence/developer-acceptance.md) records separate checks on the release.
