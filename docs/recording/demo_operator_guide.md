# LOOPLY demo operator guide

Everything needed to run the `v1.0.2` demo and activate a newly registered account. Use synthetic
data only.

## 1. Start or reset the demo

Fast browser demo (no certificate):

```bash
cd ~/Desktop/looply
rm -rf data
export FLET_APP_STORAGE_DATA="$PWD/data"
LOOPLY_DEMO=1 LOOPLY_DEMO_PASSWORD='looply-demo-only' \
  ./looply-host/looply-host --port 8765
```

Open `http://127.0.0.1:8765/`.

Packaged desktop client (HTTPS, for the release walkthrough):

```bash
cd ~/Desktop/looply
export FLET_APP_STORAGE_DATA="$PWD/data"
LOOPLY_DEMO=1 LOOPLY_DEMO_PASSWORD='looply-demo-only' \
  ./looply-host/looply-host --port 18765 --certfile cert.pem --keyfile key.pem
```

In the client: **Settings → HTTPS server address** `https://127.0.0.1:18765`, paste `cert.pem`
into **Classroom CA certificate**, **Save preferences**, then sign in.

`rm -rf data` is the reset. It deletes the SQLite demo database and keys; the next host start
re-seeds five accounts, one verified hand-in, one course offer and one draft request.

## 2. Demo accounts

The host seeds these on a fresh data folder. They all use the `LOOPLY_DEMO_PASSWORD` value:

| Username | Role | Can demonstrate |
|---|---|---|
| `leaf.student` | student | requests, draft/submit/cancel, own history |
| `fern.checker` | checker | record/edit/verify/delete bottle hand-ins |
| `reed.instructor` | instructor | offers, decision console, approve/reject/apply/undo |
| `pine.admin` | administrator | everything plus Accounts and Audit |
| `mint.auditor` | auditor | read-only records, audit verification |

The password must be at least 12 characters and not a common password. Changing
`LOOPLY_DEMO_PASSWORD` after the database exists does **not** change existing passwords. Reset the
data folder to re-seed with the new value.

## 3. Activate a new account (the pending-account step)

Registration always creates a **pending** student account. It cannot sign in until an administrator
approves it.

### Register

1. On the sign-in card click **Register**.
2. Enter **Display name**, **Username**, **Password** (12+ characters).
3. Click **Register**. The account exists with status **pending**.
   - Username: 3–40 lowercase letters, digits, dot, dash or underscore.
   - Signing in now returns **"This account is not active yet."** — that is expected.

### Approve

1. Sign in as `pine.admin` with the demo password.
2. Open **Accounts**.
3. Find the pending account card (role **student**, status **pending**).
4. Click **Approve**.
5. Enter **Your administrator password** — this is `pine.admin`'s own password, normally the demo
   password.
6. Click **Approve**. The status becomes **active**.
7. **Settings → Sign out**, then sign in with the new account's own password.

If the administrator created the account through **Create account**, it is also created **pending**;
approve it the same way. A role assignment does not activate an account — approval does.

### Deactivate / reactivate

As `pine.admin`: **Accounts → Deactivate** on an active account, confirm the administrator password.
The account's next protected call is refused. **Reactivate** restores it. The last active
administrator cannot be removed.

## 4. What each role can do

| Area | Student | Checker | Instructor | Administrator | Auditor |
|---|---|---|---|---|---|
| View records | own | scoped | own courses | all | read-only |
| Record/verify bottles | — | yes | — | yes | — |
| Create/manage offers | — | — | yes | yes | — |
| Request incentive | yes | — | — | yes | — |
| Approve/reject/apply | — | — | own courses | yes | — |
| Manage accounts | — | — | — | yes | — |
| Verify audit chain | — | — | — | yes | yes |

Buttons appear only when the database-backed capability allows them. If a button is missing, the
role does not have that permission — that is the demo, not a bug.

## 5. Five demo flows

### A. Checker records and verifies a hand-in

1. Sign in as `fern.checker` → **Collections**.
2. **Record a hand-in** → student **Leaf Student** → **Submitted bottles** `5` → **Save**.
3. On the pending row click **Verify** → **Accepted bottles** `3` → **Save**.
4. Result: `5 submitted · 3 accepted`, status verified, three EcoPoints credited.
5. Negative case: record 2, try to verify 3. The form refuses with
   **"Accepted bottles cannot exceed the submitted count."** Close and delete the invalid pending
   row.

### B. Student requests an incentive

1. Sign in as `leaf.student` → **Incentives**.
2. The seeded **Quiz 1** request is a **Draft**. Click **Submit**, then **Submit** in the dialog.
3. Result: status **Submitted**; the quoted points are reserved once.
4. To start a new request instead, click **Start request** on an offer, then **Create draft**, then
   **Submit**.

### C. Instructor approves, applies and undoes

1. Sign in as `reed.instructor` → **Incentives** → scroll to **Instructor decisions**.
2. Find Leaf's CS 3110 request → **Approve** → **Approve**.
3. Click **Mark applied** → **Mark applied**. The benefit was applied outside LOOPLY.
4. Scroll to **Undo a decision** → click the most recent **Undo …**.
5. Tick **I corrected the external gradebook** when shown → **Undo**.
6. Result: the request returns to **Approved**; the original decision and the compensation remain in
   the audit history.

### D. Administrator activates an account and verifies audit

1. Register a student; sign in as `pine.admin` → **Accounts** → **Approve** the pending account
   (administrator password required).
2. **Accounts → Deactivate** a demo student, then **Reactivate** it. Show the status change.
3. **Audit** → **Verify audit chain**. Result: **"Chain verified · N events checked"**.
4. The auditor role can verify too but cannot write business records.

### E. Packaged client connection (A3)

1. Start the host with `--certfile cert.pem --keyfile key.pem`.
2. Launch the extracted client.
3. Settings: origin `https://127.0.0.1:18765`, paste `cert.pem`, **Save preferences**.
4. Sign in as `leaf.student`. If this fails, do not record; fix the origin/CA first.

## 6. Troubleshooting

| Message or symptom | Cause | Fix |
|---|---|---|
| `This account is not active yet.` | pending or deactivated | approve/reactivate as `pine.admin` |
| `The username or password was not accepted.` | wrong password, or DB seeded with an older password | use the original demo password or reset `data` |
| `Too many failed attempts. Try again later.` | five failed logins | wait, or restart the host (the lockout is in-process) |
| `Confirm your administrator password.` | admin action re-authentication | enter `pine.admin`'s password |
| `Demo seed failed (ValueError).` | demo password under 12 chars or too common | use a 12+ character password and reset `data` |
| `Account service unavailable` | wrong origin/CA or host down | check host log, `curl --cacert cert.pem https://127.0.0.1:18765/api/health` |
| `address already in use` | old host still running | `ss -ltnp 'sport = :18765'`, stop it or change the port |
| Changing Settings signs you out | by design | re-paste the CA and sign in again |
| Missing buttons | role lacks the capability | sign in as the correct role |

## 7. Recording-safe rules

- Reset to a fresh `data` folder before a clean demo.
- Never show real names, passwords, grades or personal contacts.
- Do not claim the simulated UAT is representative-user acceptance.
- Do not claim a production RTO/RPO or a finished external penetration test.
- The manual Settings-CA check must pass before the release recording.
- Use only the published `v1.0.2` build for the graded walkthrough.
