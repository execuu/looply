# CS 319 — IAS recording script (~25 minutes)

**Target:** 23–25 minutes, three members on camera. **Source:** the extracted submitted archive
`combined_team2_looply.zip`, not the development checkout. **Rule:** follow the instructor's
Recording Prompt Sheet. This script sequences the evidence; answer each prompt in your own words and
do not read this document on camera.

## Before recording

1. Verify the archive and record its commit:
   ```sh
   unzip -z combined_team2_looply.zip     # prints the commit: 6ddd8fe4b514295fc8d5c732d5f1b27bbdad52e2
   unzip -q combined_team2_looply.zip -d looply-319
   cd looply-319
   grep -n '^version' pyproject.toml      # 1.0.2
   ```
2. Set up the extracted source:
   ```sh
   python3.12 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   export FLET_APP_STORAGE_DATA=/tmp/looply-319
   export LOOPLY_DEMO=1
   export LOOPLY_DEMO_PASSWORD='<fictional-demo-password>'
   python src/host.py
   ```
3. Open `http://127.0.0.1:8765/` in a fresh browser profile. Confirm the About page shows `1.0.2`.
4. Have a second terminal at the repository root with the venv activated.
5. Run the manual packaged-release A3 Settings-CA check **before** recording. The IAS recording may
   use the extracted source host, but the final release must already be known to connect.
6. Use only synthetic accounts. Close notifications. Record the archive hash and commit on screen.

**Uncut rule:** every segment marked **UNCUT** is one take — type the command, show the result, no
cut between command and output. Do not edit a failing result into a passing one.

## 0:00–2:00 — Joint introduction (all three on camera)

- Names, roles and which IAS documents each owns/reviewed.
- State the system: LOOPLY records bottle hand-ins, EcoPoints, course incentives, approvals and an
  audit trail for a CCS pilot.
- State the archive provenance: combined ZIP, commit `6ddd8fe`, version `1.0.2`, source hashes
  `fd7ca82fe62444b3a17c4c3d95ffff1661ac26b03979e25fbcc33ba83f40b1cc`.
- Disclose AI assistance under the 13 December written approval. Say each member reviewed and can
  explain the work; the approval does not make AI output unaided work.
- State the boundary: simulated UAT is not representative-user acceptance.

## 2:00–8:00 — Ronnith: identity lifecycle, RBAC and audit (6 min)

**Documents:** `security_design.md`, `rbac_gate_check.md`, `dev_log.md`.
**Live source:** the extracted archive's host UI and `src/security/*`.

1. **Trust boundary (1 min).** Client sends commands; gateway decides; repository persists. Show
   `src/security/gateway.py` briefly; do not scroll through the whole file.
2. **Identity lifecycle (2 min).**
   - Register a student; show **pending**.
   - Attempt sign-in before activation; show the readable refusal.
   - Sign in as `pine.admin`, approve the account, then sign in as the new student.
   - Deactivate the student; show the next protected call refuses with `401`.
   - Reactivate and sign in again.
   - Say: "Deactivation is checked against the account on the next protected call, not just the
     token."
3. **RBAC and ownership (1.5 min).**
   - Show the five roles and 26 database grants in the Accounts area or the evidence file.
   - Sign in as `leaf.student`; show `request.create` exists and `submission.verify` does not.
   - Attempt the forbidden verification; show `403` and the denied audit row.
   - Revoke `request.create` from the student role, refresh, show the capability disappears without
     a restart; restore it.
   - Show a student cannot approve another student's request; an instructor decides only its own
     course request.
4. **Audit integrity (1.5 min).**
   - Sign in as `mint.auditor`; show allowed and denied audit rows.
   - Run **Verify chain**; show `valid: true` and the checked count.
   - Explain HMAC-SHA256, predecessor check and key custody (`audit.key` outside the database).
   - Say the auditor can read and verify but cannot write or transition records.

## 8:00–14:00 — Martinez: threat model, controls, recovery and release (6 min)

**Documents:** `threat_model_and_risks.md`, `test_and_pentest_report.md`,
`security_design.md`; evidence in `docs/evidence/`.

1. **Threat model (1.5 min).** Walk the data-flow diagram: browser/desktop → HTTPS host → gateway →
   SQLite/PostgreSQL. Name the trust boundaries and the top STRIDE risks: credential theft,
   horizontal privilege escalation/IDOR, audit tampering, lost encryption keys.
2. **Controls demonstrated live (2.5 min).**
   - Password storage: bcrypt hashes, never plaintext; show the masked account row, not the hash.
   - Login lockout after five failures and the audit event.
   - TLS/CA: show the packaged release self-test evidence (`ok: true`, version `1.0.2`) and the A3
     fix summary; state that the manual Settings-CA check was done before recording.
   - Injection/IDOR/token tampering: cite `tests/test_penetration_cases.py`; run one focused test
     **UNCUT**:
     ```sh
     pytest -q tests/test_penetration_cases.py
     ```
   - Field encryption: show `confidential_fields` ciphertext and the masked display from the evidence
     file; explain Fernet plus separate `field.key`.
3. **Recovery (1 min).** Show `docs/evidence/ias-restore.txt`: balance 21/21, five accounts,
   encrypted display recovered, HMAC chain valid. Say this is a demonstrated offline restore, not a
   production RTO/RPO.
4. **Release (1 min).** Show the tag run evidence: Linux self-test, APK install/launch. Explain the
   packaging fix: bundle the gateway/schema, explicit CA context, file-based self-test result.

## 14:00–19:30 — Rocil: policy, BIA, test/pentest and the console (5.5 min)

**Documents:** `policy_and_compliance.md`, `bia_and_recovery.md`,
`test_and_pentest_report.md`, `contribution_and_ai_statement.md`.

1. **Policy/compliance (1.5 min).** Data Privacy Act mapping, synthetic-data rule, retention,
   access and breach response. Say the documents are AI-assisted drafts reviewed by the team, not
   legal advice.
2. **BIA/recovery (1.5 min).** Critical service: authentication and authorization; RTO 30 minutes /
   RPO 15 minutes as the design target; backup scope includes database, audit key and field key;
   named release and acceptance owners; test the restore, not just the backup.
3. **Test/pentest report (1.5 min).** PT01–PT10 internal checks; SQL injection, IDOR, privilege
   escalation, token tampering, lockout, audit tampering, deactivation, key separation. State the
   external peer exchange is still awaiting the assigned team.
4. **Instructor console and UAT boundary (1 min).** Show the decision console and persistent undo.
   State plainly: the recorded T1–T7 walkthrough is a disclosed AI-operated simulation approved by
   the instructor; no human participant outcomes are claimed.

## 19:30–23:00 — Joint evidence inspection (UNCUT terminal segment)

Run from the extracted archive:

```sh
pytest -q tests/test_security_controls.py tests/test_penetration_cases.py
python tools/check_layers.py src
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv
```

Then open the recorded full evidence:

- `docs/evidence/pytest.txt` — 196 passed.
- `docs/evidence/coverage.txt` — 171/204 (83.8%) service/ViewModel branches.
- `docs/evidence/trace_release.txt` — 47 diagnosed gaps retained honestly.
- `docs/evidence/packaged-linux-self-test.txt` — packaged HTTPS/CA/sign-in/workspace passed.
- `docs/evidence/ias-restore.txt` — restore result.

Explain that the release trace reports gaps because acceptance is 16/38 and some requirements remain
open; the team did not hide them.

## 23:00–25:00 — Honest close

- Remaining gaps: representative-user UAT, the human Settings-CA walkthrough record, PT09
  key-loader fail-closed hardening, the external peer exchange, and the three course videos.
- What each member personally reviewed and can defend.
- AI disclosure repeated in one sentence; approval file named.
- End with repository, tag `v1.0.2`, release URL, and the archive hash.

## Do not claim

- Do not call the simulated UAT representative-user acceptance.
- Do not claim a completed external penetration test or a production RTO/RPO.
- Do not call the auditor a write role.
- Do not claim the key loader is fail-closed when the documented PT09 gap remains.
- Do not show real student names, passwords, grades or private screenshots.
- Do not read the IAS documents word-for-word; explain them in your own words.
