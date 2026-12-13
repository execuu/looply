# CS 3110 — engineering video script

**Target:** 13–15 minutes. **Rule:** every member speaks for at least three minutes. Up to four
minutes of app footage may be reused from the CCCS 106 walkthrough, but it must carry requirement
and use-case captions. **Source:** tagged `v1.0.2` at `6ddd8fe`; the release page and source archive
are the evidence.

## Before recording

- Open the extracted source ZIP and the GitHub release page in separate windows.
- Have the terminal ready at the repository root with the venv activated.
- Reuse only footage that matches the tagged build; do not show an older UI.
- Put the requirements/test-case IDs on screen when showing a feature (for example
  `REQ-SUB-001`, `TC-012`). Use `docs/testing/requirements.csv` and `docs/testing/test_cases.csv`.
- Disclose AI assistance in the intro; the written approval is in
  `docs/approvals/ias-ai-approval-2026-12-13.md`.

## 0:00–1:00 — Team intro

- Names and areas: Martinez — architecture, persistence, packaging, release; Gornal — offline data
  layer, security verification, RBAC/audit; Rocil — instructor console, UAT and acceptance.
- One sentence: "This video explains how we engineered LOOPLY, what we tested, and what remains
  open."

## 1:00–4:30 — Martinez: requirements → architecture → transactions (3.5 min)

**On screen:** `docs/LOOPLY_Revised_Blueprint.md`, the requirements CSV, and the repository tree.

- Problem and scope: bottle hand-ins, EcoPoint balance, course incentives, approvals and audit.
- Requirements approach: 38 requirements linked to 38 acceptance cases; 16 recorded passes, 47
  release-trace diagnostics retained honestly.
- Architecture: Flet client; HTTPS trusted host; service boundary; SQLite demo repository and
  PostgreSQL business repository behind the same contract.
- Data model: accounts/roles/sessions, submissions, incentives, requests, point ledger, undo
  changes and audit. Explain why the ledger and audit are append-only.
- Transactions:
  - hand-in verification and EcoPoint credit commit together;
  - duplicate create requests return the original receipt;
  - competing reservations fail cleanly instead of overspending;
  - request transitions use version checks for stale-write refusal;
  - undo writes a compensating transaction, never a delete.
- Trade-off: SQLite keeps the classroom demo reproducible; PostgreSQL proves the shared deployment.

## 4:30–8:00 — Gornal: security, RBAC, audit and recovery (3.5 min)

**On screen:** `src/security/*`, `tests/test_security_controls.py`, `docs/security_design.md`,
`docs/evidence/sqlite-account-checks.txt`.

- Trust boundary: the client sends commands, the gateway decides, repositories persist.
- Identity: bcrypt hashes, five-attempt lockout, inactive-account refusal, denial audit.
- RBAC: five roles and 26 database grants; permissions reload at decision time; the catalog fails
  closed when a role has zero grants.
- Ownership and IDOR: the workspace is account-scoped; a student cannot read or decide another
  student's record.
- Audit: HMAC-SHA256 chain, predecessor check, strict keyed verification, legacy unkeyed downgrade
  rejected.
- Field protection: Fernet ciphertext for the confidential display name; masked display in account
  rows; keys stored outside the database with owner-only permissions.
- Recovery: `scripts/backup_demo.py` copies the SQLite database with the backup API plus
  `audit.key` and `field.key`; the separate-folder restore preserved balance 21, five accounts,
  the encrypted display and a valid audit chain. Read the observed result from
  `docs/evidence/ias-restore.txt`; do not overstate it as a full production runbook.
- Release engineering: CI runs Ruff and tests, packages Linux and APK, and the tagged run executes
  the packaged Linux self-test and APK install/launch. Explain the A3 fix: bundle the gateway and
  schema, explicit CA trust, file-based self-test output.

## 8:00–11:30 — Rocil: instructor console, state machine and testing (3.5 min)

**On screen:** `src/viewmodels/instructor.py`, `src/views/instructor.py`,
`tests/test_instructor_console.py`, `docs/testing/uat_results.md`.

- Instructor decision console: pending queue, course/status/search filters, metrics, approve/reject,
  apply benefit, persistent undo.
- State machine: `draft → submitted → approved → applied`; `submitted` can also go to
  `rejected`/`cancelled`; invalid transitions are refused with a readable message.
- Undo design: the original decision stays; a compensation restores the prior state and remains
  auditable. Show the stale-version refusal path.
- UI engineering: 360 px and 1280 px layouts; the request-entry and undo-dialog defects (A1/A2) and
  their regression tests.
- Testing strategy: headless tests for view models/views, PostgreSQL tests for transactions,
  security/penetration tests for negative paths, and the packaged acceptance checks.
- UAT honesty: the recorded T1–T7 walkthrough is an AI-operated simulation approved by the
  instructor; it is not representative-user acceptance. Say this plainly.
- Evidence: 196 PostgreSQL-backed tests, 169 headless tests, Ruff clean, 171/204 service/ViewModel
  branches (83.8%), layer check 0 violations, structural trace 0 errors, release trace 47 diagnosed
  gaps.

## 11:30–13:30 — Reused app footage with captions (max 4 min)

Use short clips only, each captioned with its requirement/use case:

1. Checker verifies 3 of 5 bottles → EcoPoints (REQ/TC from the CSV).
2. Student creates a request → instructor approves → applies → undo.
3. Administrator creates/approves an account; auditor verifies the audit chain.
4. Settings origin/CA → connected workspace.

Do not narrate a step the clip does not show. Keep the clips from the same tagged build.

## 13:30–14:30 — Joint close

- What we learned: transaction boundaries, idempotency, fail-closed authorization, and keeping
  evidence honest are more important than adding screens.
- Remaining gaps: human Settings-CA acceptance on the downloaded binary, PT09 key-loader hardening,
  external peer exchange and the course recordings.
- AI disclosure: the team used Codex/OpenCode under the 13 December approval; each member reviewed
  and can explain their area.
- End with repository, tag `v1.0.2`, release URL and the source archive name.

## Do not claim

- Do not call the simulated UAT human or representative-user testing.
- Do not claim a production RTO/RPO or a completed peer penetration test.
- Do not present the compiled package as proof of a manual Settings flow unless you show it.
- Do not claim AI output as unaided work.
