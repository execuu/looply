# Ronnith — CS 319 IAS recording segment

**Target:** 5–6 minutes inside the uncut IAS recording, on camera, from the released `v1.0.2`
archive.
**Scope:** identity lifecycle, RBAC enforcement and audit integrity.
**Rule:** show the real application and real command output; do not narrate a result the demo did
not produce. Re-record from the final tag; the security work is merged in `v1.0.2`.

## Before recording

```bash
export FLET_APP_STORAGE_DATA=/tmp/looply-ias-demo
export LOOPLY_DEMO_PASSWORD='fictional-demo-only'
rm -rf "$FLET_APP_STORAGE_DATA"
```

Start the host, open the sign-in screen and have a second terminal ready for the pytest output.
Do not show a real student name, password, grade or personal contact.

## 0:00–0:30 — Introduce the segment

- State your name and that you own the account, RBAC and audit area.
- State the trust boundary: the client sends commands; the gateway decides access; the
  repository only persists rows.
- Mention the instructor's written AI approval and that you reviewed the code yourself.

## 0:30–1:45 — Identity lifecycle

1. Register a new student; show the account is **pending**.
2. Try to sign in before activation; show the readable refusal.
3. Sign in as `pine.admin`, approve the account, then sign in as the new student.
4. Deactivate the student from the administrator account; show the next workspace call is
   refused with `401`.
5. Reactivate, sign in again and show the workspace opens.

Say explicitly: "The old session lost access on the next protected call; deactivation is
checked against the account, not just the token."

## 1:45–3:15 — RBAC and ownership

1. Open the SQLite database or the account evidence and show the five roles and 26 grants.
2. Sign in as `leaf.student`; show the student has `request.create` but not
   `submission.verify`.
3. Attempt the forbidden verification; show the `403` and that a denied audit row appears.
4. Revoke `request.create` from the `student` role in the database; refresh the workspace and
   show the capability disappeared without a restart. Restore the grant and show it returns.
5. Show that a student cannot approve another student's request; the instructor can decide only
   its own course request.

Use `docs/rbac_gate_check.md` for the gate names; do not read the document on camera.

## 3:15–4:15 — Audit integrity

1. Sign in as `mint.auditor`; show the audit list with allowed and denied rows.
2. Run `audit.verify` and show `valid: true` with the checked count.
3. Run `pytest -q tests/test_security_controls.py -k hmac -q`; show the tamper and downgrade
   tests fail verification.
4. Explain the key: `LOOPLY_AUDIT_KEY` or the private `audit.key` file outside the database.
5. Explain that the auditor can read and verify but cannot write or transition.

## 4:15–5:00 — Field protection and backup

1. Show that the account workspace returns a masked display (`L***`), not the stored value.
2. Show `confidential_fields` contains Fernet ciphertext and `accounts.display_name` is the
   non-sensitive label.
3. Run `pytest -q tests/test_security_controls.py -k "confidential or backup" -q`; show the
   encrypted-field and backup/restore checks pass.
4. Explain that the database and key files must be backed up together.

Do not edit a live audit row on camera unless the recording is explicitly a controlled test
copy; the tamper test is the reproducible evidence.

## 5:00–5:40 — Honest close

- Name the remaining gaps honestly: the human Settings-CA walkthrough record, PT09 key-loader
  fail-closed hardening, the external peer exchange, representative-user UAT and the three course
  recordings.
- State what you personally reviewed and what you changed in the security follow-up.
- End with the file and test names so an assessor can find them:
  `src/security/auth.py`, `src/security/rbac.py`, `src/security/audit.py`,
  `src/security/crypto.py`, `src/security/gateway.py`, `tests/test_security_controls.py`,
  `docs/security_design.md`, `docs/rbac_gate_check.md`.

## Do not claim

- Do not call the auditor a write role.
- Do not claim a production RTO/RPO or a completed external penetration test; only the demonstrated
  offline restore and internal checks are shown.
- Do not present the developer checks as user acceptance testing.
- Do not claim AI output as unaided personal work; the approval and disclosure are on record.
