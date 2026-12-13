# Instructor Acceptance — User Acceptance Test Plan

**Feature:** Instructor decision console inside the Incentives section  
**Build:** Record the exact commit served for each session.

**Prepared:** 12 December 2026  
**Assigned facilitator:** Dane Jesimiell B. Rocil

**Status:** The CS 3110 instructor approved simulated UAT in the class chat (visible timestamp Friday 9:12 PM; screenshot supplied 13 December; transcription in `docs/evidence/uat-simulation.txt`). An AI-operated simulation is recorded in `uat_results.md`; representative-user sessions remain pending.

## 1. Purpose

Confirm that a representative instructor can use the new console to find a pending request,
approve it, reject another request, record an applied benefit, see an invalid action refused,
and undo a recorded status decision without losing the audit record.

T7 additionally checks the checker-to-student handoff and the resulting activity summary.

The console must use the authorized request rows supplied by the host. It must not invent
cross-course rows, and it must not bypass the gateway's transition rules.

## 2. Participants

The instructor’s written approval for simulated UAT applicants is recorded in `docs/evidence/uat-simulation.txt`. A simulation still uses real people acting as simulated participants; the 13 December AI-operated walkthrough is labelled separately and is not human-participant evidence. Recruit three real people, assign fictional roles and label their results “Simulated UAT — not representative-user acceptance.” If the simulation protocol is not used, recruit three independent representative users under the original protocol below. Identify which protocol was used in each session record.

For representative-user acceptance, three users who are **not** members of the project team are required. Record
only an anonymous participant ID, role and relevant experience. Do not record a student number,
grade, contact detail or other personal identifier.

| ID | Representative role | Recruitment criterion | Session |
|---|---|---|---|
| P1 | Student | Has submitted or plans to submit a course incentive request | Not held |
| P2 | Instructor from another course | Decides incentive requests but did not build the feature | Not held |
| P3 | Department staff or peer reviewer | Reviews academic workflows but is not a project member | Not held |

A participant may stop at any time. A failed or abandoned task is a valid result and must be
recorded as such.

## 3. Environment and fixture

- Linux desktop client or browser at **1280 px** width.
- Phone-width browser or Android client at **360 px** width.
- A signed-in instructor account with at least five synthetic requests:
  - two `submitted`, one `approved`, one `applied`, one `rejected`;
  - at least two different courses;
  - at least one request that cannot be decided because its status has no allowed target.
- Only synthetic students, courses and incentives from the demonstration fixture.
- The participant may use a mouse, keyboard and the visible filters. Do not coach the task
  beyond reading the task text.

## 4. Tasks

| ID | Task | Pass criterion | Expected time |
|---|---|---|---|
| T1 | Find a request that is waiting for a decision. | The pending queue, status filter or search finds a `submitted` request without opening another screen. | ≤ 60 s |
| T2 | Approve the pending request found in T1. | A confirmation dialog appears; confirming sends the decision and the request shows `approved`. | ≤ 90 s |
| T3 | Reject a different submitted request. | The rejection is confirmed and the request shows `rejected`. | ≤ 60 s |
| T4 | Mark an already approved request as applied. | The confirmation mentions the external gradebook; after confirming, the request shows `applied`. | ≤ 60 s |
| T5 | Attempt an invalid action, such as marking a submitted request applied or acting on a request outside the instructor's courses. | The console does not offer the invalid target; if a direct attempt is made, the host refuses it with a readable message. | ≤ 45 s |
| T6 | Undo one of the status changes made in T2–T4. | The undo card lists the change; after confirmation the prior status returns and the original decision remains in the audit history. | ≤ 90 s |
| T7 | Follow one collection through redemption. As checker, record and verify a fictional hand-in. As the same fictional student who received the credit, start and submit an incentive request. Open Overview. | Record the initial and final balance, accepted-bottle total and request status. The change in balance equals verified bottles less the submitted offer cost, and the request is visible to the assigned instructor. | Record elapsed time |

For T7, start with an eligible offer that has stock. Run T1–T6 with the instructor account and use the appropriate fictional accounts for the T7 handoffs. Restore the disposable fixture before the next participant.

## 5. Measures

For each participant and task record:

- **Outcome:** pass, fail, abandoned or not run.
- **Time:** elapsed time from reading the task to the final visible state.
- **Impediment:** clipping, unclear label, missing control, unexpected error, none.
- **Comment:** the participant's own words, shortened without changing the meaning.
- **Severity:** blocker, major, minor or observation.
- **Viewport:** 360 px or 1280 px.

Also record whether the participant needed help and whether the confirmation dialog was
understood. A task that succeeds only after coaching is reported as assisted, not as a clean pass.

## 6. Procedure

1. Read the purpose and anonymity statement; obtain verbal consent.
2. Open the Incentives section and confirm the console is visible at the assigned width.
3. Read each task aloud and start the timer. Do not point at controls unless the participant
   asks for help; record any help given.
4. Observe the result and repeat at the other width when the participant is willing.
5. Ask the participant to comment on clarity, confidence and anything they expected to find.
6. Record the result immediately in `uat_results.md`.
7. Re-test any defect after a fix and keep both the failed and retested entries.

## 7. Evidence to retain

- Completed result rows for three participants.
- Screenshots at 360 px and 1280 px showing the console with synthetic data.
- The exact branch and commit tested.
- A short note of any defect and its retest.

## 8. Acceptance rule

The instructor acceptance feature may be described as UAT-accepted only when all three
participant slots have recorded outcomes, T1–T6 have at least one clean pass from a
representative instructor, and no blocker remains. Automated tests and developer smoke checks
are necessary but do not replace this rule.

Report simulated outcomes as session observations under the approved protocol. Reserve the representative-user acceptance decision above for sessions with representative users.
