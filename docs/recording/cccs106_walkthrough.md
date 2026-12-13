# CCCS 106 — packaged-release walkthrough script

> **Teleprompter version:** for the detailed shot-by-shot script with verbatim narration, use
> [`cccs106_walkthrough_full_script.md`](cccs106_walkthrough_full_script.md). This file is the
> one-page outline.

**Target:** 12–15 minutes, one continuous take (cuts between sections are fine, not inside a
transaction). **Source:** the published `v1.0.2` release, not the development checkout.
**Presenters:** Martinez narrates; Gornal and Rocil take at least one section each so every member
appears. **Audience:** App Dev instructor and classmates.

## Before recording

1. Download from https://github.com/execuu/looply/releases/tag/v1.0.2:
   `looply-linux-x64.tar.gz`, `looply-host-linux-x64.tar.gz`, `SHA256SUMS.txt`.
2. Verify: `sha256sum -c --ignore-missing SHA256SUMS.txt`.
3. Extract both archives into a clean folder. Use a fresh data folder:
   `export FLET_APP_STORAGE_DATA=/tmp/looply-106`.
4. Start the host with the classroom certificate and the fictional demo profile (the team's actual
   certificate/key paths go here):
   `LOOPLY_DEMO=1 LOOPLY_DEMO_PASSWORD='<fictional-demo-password>' ./looply-host/looply-host --port 18765 --certfile cert.pem --keyfile key.pem`
5. In the desktop client's **Settings**, enter `https://<host>:18765`, paste the classroom CA, click
   **Check connection**, save, and sign in. Do this **before** recording; this is the manual A3
   check. If it fails, stop and fix it before recording.
6. Close notifications, use 1280×720 or better, and show only synthetic records.

## 0:00–0:50 — Open

- "We are Team 2. This is LOOPLY, a bottle-collection and academic-incentive record for a CCS pilot."
- State the problem: paper/chat records make bottle counts, EcoPoints and instructor approvals hard
  to audit.
- State the demo boundary: synthetic accounts, SQLite demo profile, local trusted host.

## 0:50–2:00 — What the audience will see

- Three roles: checker records and verifies bottles; student requests an incentive; instructor
  decides and applies it; administrator and auditor support the same record.
- One sentence on the architecture: Flet client → HTTPS trusted host → SQLite demo database, with
  the service boundary enforcing roles and writing an audit chain.
- Show **About**: version `1.0.2`, team names, license.

## 2:00–3:30 — Install and sign in from the package

- Show the extracted release folder and `SHA256SUMS.txt` (already verified).
- Launch `./looply/looply` from the extracted archive, not from Python.
- Show **Settings**: HTTPS origin, CA field, **Check connection** result.
- Sign in as `fern.checker`. Point out the workspace is role-specific.

## 3:30–6:00 — Collections: bottle count → verified EcoPoints

- As `fern.checker`, choose an eligible student and record a hand-in: 5 submitted, then verify 3
  accepted bottles.
- Show the pending/verified state and the resulting EcoPoint credit.
- Show the invalid case: accepting more bottles than submitted is refused with a readable message.
- Explain the transaction: verification and credit commit together; a duplicate replay returns the
  original receipt instead of double-crediting.

## 6:00–8:30 — Incentives: student request → instructor decision → apply

- Sign out; sign in as `leaf.student`.
- Open **Incentives**, show the available course offer, and create a request. Point out the
  EcoPoint balance and the request status.
- Show that the student cannot approve their own request.
- Sign in as `reed.instructor`; open the decision console, filter to the course, approve the request,
  then mark it applied.
- Open the undo/reversal control and explain that a reversal keeps the original record and writes a
  compensating entry; it does not erase history.
- If time allows, undo the applied transition and show the restored state.

## 8:30–10:30 — Accounts, permissions and audit

- Sign in as `pine.admin`. Show the five demo roles and the account list with masked display names.
- Create a student account; show it is pending, then approve it. Sign in as that account once to prove
  activation, then sign out.
- Deactivate it and show the next protected call is refused.
- Sign in as `mint.auditor`; open **Audit**, show allowed and denied rows, and run **Verify chain**.
  Show `valid: true` and the checked count.
- State the boundary: the auditor can read and verify but cannot decide or write business records.

## 10:30–12:00 — Packaging, Android and testing evidence

- Show the GitHub release page and the three binary assets plus `SHA256SUMS.txt`.
- State that the tag run passed the packaged Linux self-test (HTTPS, CA, sign-in, workspace) and the
  APK install/launch check; point to the run link in the release notes.
- Name the test evidence: 196 PostgreSQL-backed tests, 169 headless tests, Ruff clean, 83.8%
  service/ViewModel branch coverage.
- Explain the honest limits: representative-user UAT was not held (the UAT record is a disclosed
  simulation); the human Settings-CA walkthrough was done before this recording; PT09 key-loader
  hardening and the external peer exchange remain open.

## 12:00–13:30 — Close

- "The record shows who did what, when, and why; corrections are auditable."
- Name the repository, release tag `v1.0.2` and the source archive.
- Thank the instructor; stop recording.

## Do not claim

- Do not call the simulated UAT representative-user acceptance.
- Do not show real student data, passwords, grades or personal contacts.
- Do not claim features the packaged release did not just demonstrate.
- Do not hide the AI-assistance disclosure.

## If a demo step fails

Stop, say what failed, and either repeat the step honestly or move to the recorded evidence. Do not
cut a failure into an apparent success.
