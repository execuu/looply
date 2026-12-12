# Instructor Acceptance — User Acceptance Test Results

**Feature:** Instructor decision console  
**Branch:** `feat/instructor-acceptance`  
**Session window:** 12 December 2026  
**Facilitator:** Dane Jesimiell B. Rocil  
**Overall status:** **Not executed — no representative participants were available.**

## 1. Summary

No three-user UAT session was held for this branch. The session window did not produce three
representative users who are independent of the project team. The team members are excluded by
the UAT plan, and no invented participants or outcomes are recorded here.

Every task below is therefore recorded as **not run**. The automated checks in section 4 were
executed, but they are developer verification and do not satisfy a three-user UAT requirement.

## 2. Participant record

| ID | Representative role | Session | Time | Impediment | Comment |
|---|---|---|---|---|---|
| P1 | Student | Not held | — | Participant unavailable during the session window | No result recorded |
| P2 | Instructor from another course | Not held | — | Participant unavailable during the session window | No result recorded |
| P3 | Department staff or peer reviewer | Not held | — | Participant unavailable during the session window | No result recorded |

No consent, recording or personal data was collected because no session took place.

## 3. Task results

| Task | P1 | P2 | P3 | Notes |
|---|---|---|---|---|
| T1 Find a pending request | Not run | Not run | Not run | Awaiting a representative participant |
| T2 Approve a request | Not run | Not run | Not run | Awaiting a representative participant |
| T3 Reject another request | Not run | Not run | Not run | Awaiting a representative participant |
| T4 Mark an approved request applied | Not run | Not run | Not run | Awaiting a representative participant |
| T5 Confirm an invalid action is refused | Not run | Not run | Not run | Awaiting a representative participant |
| T6 Undo a status change | Not run | Not run | Not run | Awaiting a representative participant |

## 4. Developer verification (not UAT)

These checks were run on the feature branch with synthetic request rows. They support the
implementation but are not user acceptance evidence.

| Check | Result | Evidence |
|---|---|---|
| `ruff check .` | Pass | Clean working tree at the test commit |
| `pytest -q` | 133 passed, 27 skipped | Headless suite after merging `main` at `d77e3ba`; 16 of the tests are instructor-console tests |
| `bash tests/run_postgres.sh -q` | 160 passed | Disposable PostgreSQL suite after the same merge |
| Console render at 1280 px | Pass (developer review) | `docs/screenshots/instructor-desktop.png` |
| Console render at 360 px | Pass (developer review) | `docs/screenshots/instructor-phone.png` |

The screenshots show the console with synthetic requests at statuses `submitted`, `approved`,
`applied` and `rejected`, two courses, metric cards, filters and the undo card. The desktop view
shows the two-column request layout; the phone view shows the stacked layout without clipped
labels or controls.

## 5. Defects

No user-facing defect was reported because no user session was held. The automated checks cover
the invalid-transition refusal, the decision payloads and the undo payload.

## 6. Follow-up before release

- Schedule P1, P2 and P3 and execute T1–T6 using `uat_plan.md`.
- Fill the participant and task tables with the actual outcomes, times, impediments and comments.
- Retest any defect and keep the failed entry next to the retested entry.
- Record the final branch commit and attach the 360 px and 1280 px screenshots from that build.
- Do not claim three-user UAT acceptance until the tables are complete.
