# CCCS 106 — full walkthrough script (verbatim)

**Target:** 13–14 minutes. **Format:** one continuous take, or clean cuts between the eight
sections (never inside a sign-in, form save, approval or undo). **Source:** the published `v1.0.2`
release. **Presenters:** Martinez narrates the open, connection, collections, packaging and close;
Rocil presents the incentive workflow; Gornal presents accounts and audit. All three appear at least
once.

**Screen rules**

- 1920×1080 or 1280×720; browser/terminal zoom at 110–125%; dark or light theme, but keep it
  consistent.
- Close notifications and personal tabs. Use only synthetic accounts.
- Move the cursor deliberately. Pause for two seconds after each screen change.
- Never show a real password on screen. The demo password is typed into a masked field.
- If a step fails, say what failed, correct it, and continue. Do not cut a failure into a success.

## Before recording (do not skip)

```bash
cd ~/Desktop/looply

# 1. Verify the published packages
sha256sum -c --ignore-missing SHA256SUMS.txt

# 2. Fresh demo data
rm -rf data
export FLET_APP_STORAGE_DATA="$PWD/data"

# 3. Start the trusted host (use the classroom cert/key, or the local cert created earlier)
LOOPLY_DEMO=1 LOOPLY_DEMO_PASSWORD='<12+ character demo password>' \
  ./looply-host/looply-host --port 18765 --certfile cert.pem --keyfile key.pem
```

In a second terminal:

```bash
cd ~/Desktop/looply
mkdir -p client
tar -xzf looply-linux-x64.tar.gz -C client
./client/looply
```

1. In the client: **Settings → HTTPS server address** `https://127.0.0.1:18765`, paste `cert.pem`
   into **Classroom CA certificate**, click **Save preferences**, then sign in as `leaf.student`
   once to prove the connection. Sign out.
2. This is the manual A3 check. If it fails, do not record; fix it first.
3. Keep the saved connection. During the recording, show the saved Settings and say it was verified
   before recording. If you want to show the paste live, clear the CA field and redo it on camera.
4. Confirm the host log says `Uvicorn running on https://127.0.0.1:18765`.
5. If the port is busy: `ss -ltnp 'sport = :18765'`, then stop the old host.

---

## 0:00–0:50 — Opening (Martinez, on camera)

**SHOW:** Camera only. Then the LOOPLY sign-in screen behind you.

**SAY:**

> "Good [morning/afternoon]. We are Team 2: [Ronnith Gornal], [John Benedict Martinez] and [Dane
> Rocil]. This is LOOPLY, the bottle-collection and academic-incentive record we built for a CCS
> pilot.
>
> In the next thirteen minutes we will show the released version, not a slide deck: a checker
> records a bottle hand-in, the student receives EcoPoints, the student requests an incentive, and
> the instructor approves and applies it. Then we will show the account controls and the audit trail.
>
> Everything you see uses synthetic demo accounts and fictional data."

**DO:** Pause. Let the sign-in screen settle.

## 0:50–2:00 — What LOOPLY does and what was released (Martinez)

**SHOW:** The GitHub release page
`https://github.com/execuu/looply/releases/tag/v1.0.2`, then the local `~/Desktop/looply` folder.

**SAY:**

> "LOOPLY replaces a paper-and-chat process. A checker records how many bottles a student submitted
> and how many passed inspection. Each accepted bottle becomes one EcoPoint. The student uses those
> points to request a course incentive. The instructor approves it, records when the benefit was
> actually applied, and can undo a decision without erasing the history.
>
> This is release 1.0.2. The page has the Linux client, the trusted host and the Android APK, plus a
> checksum file for all three. The source ZIP is generated from the same tag and attached to the
> release; the manuscript and evidence documents are inside it. We will use the packaged Linux client
> in this walkthrough."

**DO:** Point at the release assets; do not scroll past them too quickly. Then switch to the terminal
in `~/Desktop/looply`.

## 2:00–3:30 — Verify, start, connect, sign in (Martinez)

**SHOW:** Terminal with the three downloaded files.

**DO:**

```bash
sha256sum -c --ignore-missing SHA256SUMS.txt
```

**SAY:**

> "Before we run anything, we check the published SHA-256 hashes. All three packages report OK.
> These are the bytes we submitted."

**DO:** Switch to the already-running host terminal and point at:

`Uvicorn running on https://127.0.0.1:18765`

**SAY:**

> "The host is the trusted boundary. It serves the web interface and the API over HTTPS. The client
> never opens the SQLite database directly; every protected action goes through the service."

**DO:** Switch to the client. Click **Settings**. Point at the saved server and the CA field.

**SAY:**

> "The client is pointed at the host with the classroom CA. We verified this connection before
> recording; this is the same manual check we used for the release. Saving the settings triggers a
> health check, and only then does the app ask for credentials."

**DO:** Click **Overview** (or the sign-in card). Sign in as `fern.checker` with the demo password.
Show the **Overview** page.

**SAY:**

> "We are signing in as Fern Checker, one of the five demo roles. The workspace is role-specific:
> Fern sees collection work, not account administration."

## 3:30–6:00 — Collections: record, verify, and reject an invalid count (Martinez)

**SHOW:** Click **Collections**. Point at **Bottle submissions**.

**SAY:**

> "A checker records the student's hand-in first. This is a pending record, not a credit yet."

**DO:** Click **Record a hand-in**. In the dialog:

1. **Student handing in bottles:** choose **Leaf Student**.
2. **Submitted bottles:** type `5`.
3. Click **Save**.

**SAY:**

> "The row now says five submitted, zero accepted, and the status is pending. The bottles are
> recorded but no EcoPoints exist yet."

**DO:** On the new **Hand-in #…** row, click **Verify**. In **Verify accepted bottles**, type `3`.
Click **Save**.

**SAY:**

> "The checker inspected three of the five. The row now shows five submitted and three accepted, and
> the status moves to verified. The credit is exactly three EcoPoints, one per accepted bottle. The
> verification and the credit commit together; a half-written hand-in would be a data defect."

**DO:** Click **Record a hand-in** again, choose **Leaf Student**, enter `2`, **Save**. On the new
pending row, click **Verify**, enter `3`, **Save**. Hold the error dialog on screen.

**SAY:**

> "Here is the negative case. The checker tries to accept three bottles from a hand-in of two. The
> form refuses: 'Accepted bottles cannot exceed the submitted count.' The service enforces the same
> bound, so this is not only a client-side check."

**DO:** Close the dialog. Delete the invalid pending row: click **Delete**, then **Delete** in the
confirmation. Point at the verified row.

**SAY:**

> "The invalid record is removed before it can affect a balance. Three EcoPoints are now in Leaf's
> ledger; we will see them from the student's side. The valid collection remains in the ledger."

## 6:00–8:30 — Incentive request, instructor decision and undo (Rocil)

**DO:** Click **Settings → Sign out**. Sign in as `leaf.student`. Pause on **Overview** for two
seconds, then click **Incentives**.

**SAY:**

> "Now we follow the student's side. The overview shows the balance with the three accepted bottles
> included. The student then opens Incentives to see the course offer and their own request history.
> A request is created as a draft first, so the student can review it before spending points."

**DO:** Point at the offer **Quiz 1 · CS 3110 · 4 EP**. Then point at the seeded **Quiz 1** request
with status **Draft**.

**SAY:**

> "Leaf already has a draft request for Quiz 1. Submitting it now reserves the quoted points once
> and moves it into the instructor's queue."

**DO:** On the draft request row, click **Submit**. In the dialog, click **Submit** again.

**SAY:**

> "The status is now Submitted. The points are reserved; the student cannot submit the same request
> twice and spend them twice."

**DO:** Click **Settings → Sign out**. Sign in as `reed.instructor`. Click **Incentives** and scroll
to **Instructor decisions**.

**SAY:**

> "The instructor console is scoped to the instructor's courses. It shows the pending count, the
> approved and applied counts, the reserved points, and only the decisions the host currently
> permits."

**DO:** Point at the request from **Leaf Student**, course **CS 3110**. Click **Approve**; in the
dialog click **Approve**.

**SAY:**

> "Approving records the decision and spends the quoted points once. Rejecting would release the
> hold. Both are audited."

**DO:** On the approved request, click **Mark applied**. In the confirmation, click **Mark applied**.

**SAY:**

> "The benefit was applied outside LOOPLY, so the instructor records that fact here. The request is
> now Applied."

**DO:** Scroll to **Undo a decision**. Click the most recent **Undo …** button. In the dialog, tick
**I corrected the external gradebook**, then click **Undo**.

**SAY:**

> "Undo does not delete the approval or the application. It writes a compensating change and keeps
> the original decision in the history. Because the benefit was applied outside LOOPLY, the
> instructor must confirm the external correction. The request returns to Approved with the full
> trail intact."

**DO:** Point at the request status **Approved** and the undo history entry.

## 8:30–10:30 — Accounts, roles and audit (Gornal)

**DO:** Click **Settings → Sign out**. Sign in as `pine.admin`. Click **Accounts**.

**SAY:**

> "Account administration is a separate role. The host shows five demo roles: student, checker,
> instructor, administrator and auditor. The stored confidential display name is encrypted at rest.
> This authorized administrator view can see the account label; contexts that do not need it receive
> a masked form instead."

**DO:** Point at the accounts and their role/status labels. On **Leaf Student**, click **Deactivate**.
Enter the administrator password in **Your administrator password**, click **Deactivate**. Show the
status change.

**SAY:**

> "Deactivation is checked against the account, not only against the old session. The next protected
> call from that account is refused. We reactivate it immediately for the rest of the demo."

**DO:** Click **Reactivate**, re-enter the administrator password, click **Reactivate**. Show
**Active**.

**SAY:**

> "Reactivating restores access on the next sign-in. The host also refuses to remove the last
> remaining administrator, so the demo cannot lock itself out."

**DO:** Click **Audit**. Show the event list. Click **Verify audit chain**. Hold the result.

**SAY:**

> "Every allowed and denied action is written to an append-only audit chain. The verifier checks the
> HMAC chain and the predecessor links. It reports 'Chain verified' with the number of events
> checked. The auditor role can read and verify this chain but cannot write business records."

## 10:30–12:00 — Packaging and test evidence (Martinez)

**SHOW:** Back to the release page, then the terminal.

**SAY:**

> "This is the same tagged build we verified for release. The Linux and Android packages come from
> the tag workflow. That run passed the packaged Linux self-test — HTTPS, CA trust, sign-in and
> workspace — and installed and launched the APK on an emulator.
>
> On the test side, the final evidence records 196 PostgreSQL-backed tests and 169 headless tests,
> Ruff clean, and 83.8% branch coverage for the service and ViewModel layers. The release trace
> keeps 47 diagnosed gaps visible instead of hiding them."

**DO:** Show the release assets one more time; do not open every document.

## 12:00–13:30 — Honest limits and close (all three on camera)

**SAY (Gornal):**

> "Two limits are important. Our recorded UAT is a disclosed AI-operated simulation, not
> representative-user acceptance. The external peer penetration-test exchange is still awaiting the
> assigned team."

**SAY (Rocil):**

> "The key loader still needs fail-closed hardening for an existing store with a missing key. We
> keep that in the risk register instead of claiming it is finished. The three course recordings are
> our own work and use only synthetic data."

**SAY (Martinez):**

> "AI assistance is disclosed under the instructor's 13 December written approval. Each of us
> reviewed the area he presents and can explain the code and evidence.
>
> LOOPLY records the bottle, the points, the decision and the correction in one auditable history.
> The repository is github.com/execuu/looply, the release is v1.0.2, and the source archive and
> evidence are linked with the submission. Thank you."

**DO:** Stop recording. Do not add a music bed or a fake success screen.

---

## One-page click path

1. Terminal: `sha256sum -c --ignore-missing SHA256SUMS.txt`
2. Client: **Settings** → server + CA → **Save preferences** → sign in `fern.checker`
3. **Collections** → **Record a hand-in** → Leaf Student, 5 → **Save** → **Verify** → 3 → **Save**
4. Invalid: **Record a hand-in** → 2 → **Verify** → 3 → show error → close → **Delete**
5. **Settings → Sign out** → `leaf.student` → **Incentives** → draft **Quiz 1** → **Submit**
6. **Settings → Sign out** → `reed.instructor` → **Incentives** → **Instructor decisions** →
   **Approve** → **Mark applied** → **Undo** (tick external correction)
7. **Settings → Sign out** → `pine.admin` → **Accounts** → deactivate/reactivate Leaf Student →
   **Audit** → **Verify audit chain**
8. Release page → tag run evidence → limitations → close.

## If something goes wrong

- **"Account service unavailable":** the server address/CA is wrong or the host is down. Stop,
  check the host log, `curl --cacert cert.pem https://127.0.0.1:18765/api/health`, and fix it.
- **"Port already in use":** `ss -ltnp 'sport = :18765'`; stop the old host or use a different port
  and update Settings.
- **A form rejects a value:** read the message on screen, correct the value, and continue. Do not
  edit the failure out.
- **The seeded draft is missing:** create a new request with **Start request**, submit it, and
  continue; do not pretend the seeded one existed.
