# IAS evidence index

**Purpose:** map the observed evidence to the eight CS 319 IAS documents. This is not one of the
eight documents and it is not a substitute for their prose.

**Approvals:** the CS 319 instructor's 13 December class-chat approval is recorded in
[`docs/approvals/ias-ai-approval-2026-12-13.md`](../approvals/ias-ai-approval-2026-12-13.md):
the team may use AI assistance for the IAS security code and other deliverables across the three
subjects, provided the assistance is disclosed, reviewed, and explainable in the recorded
demonstration. The separate CS 3110 approval in
[`docs/evidence/uat-simulation.txt`](uat-simulation.txt) covers simulated UAT applicants only.

**Status:** all eight documents exist. The last four were drafted under the 13 December AI-use
approval and must be reviewed and owned by a team member before submission.

| # | Document | Status | Evidence already in the repository | Remaining work |
|---|---|---|---|---|
| 1 | `docs/dev_log.md` | Exists | Dated member entries, observed bugs and fixes | Keep it current; each named member confirms their entries. |
| 2 | `docs/contribution_and_ai_statement.md` | Exists | Ownership, AI tools, approvals, verification, limitations | Confirm the final declaration and every member's review. |
| 3 | `docs/security_design.md` | Exists (PR #28) | `src/security/auth.py`, `audit.py`, `rbac.py`, `gateway.py`, `crypto.py`, `keys.py`; `docs/evidence/security-controls.txt`; `docs/evidence/sqlite-account-checks.txt`; security tests | Confirm the final code references and residual risks after #26/#28 merge. |
| 4 | `docs/rbac_gate_check.md` | Exists (PR #28) | Observed G1–G8 rows, negative cases, `tests/test_authz_matrix.py`, `tests/test_security_controls.py` | Re-run against the final SQLite service and attach the final output. |
| 5 | `docs/threat_model_and_risks.md` | Draft complete (AI-assisted; team review) | `docs/evidence/security-controls.txt`; A1–A3 in `docs/evidence/developer-acceptance.md`; `docs/evidence/packaged-linux-self-test.txt`; PR #26 review findings; `docs/testing/peer_deliverable_review.md` | Review the data-flow diagram, trust boundaries, STRIDE and the scored risks; confirm the code references. |
| 6 | `docs/policy_and_compliance.md` | Draft complete (AI-assisted; team review) | Privacy requirements in `docs/testing/requirements.csv`; AI statement; synthetic-data rule; `docs/LOOPLY_Revised_Blueprint.md` | Review the Data Privacy Act mapping, retention, breach response and access policy. |
| 7 | `docs/bia_and_recovery.md` | Draft complete (AI-assisted; team review) | `docs/evidence/database-recovery.txt`; `docs/evidence/sqlite-account-checks.txt`; `docs/evidence/ias-restore.txt`; `scripts/backup_demo.py`; backup tests | Review RTO/RPO, backup scope, key custody and the observed restore result. |
| 8 | `docs/test_and_pentest_report.md` | Draft complete (AI-assisted; team review) | `docs/evidence/security-controls.txt`; `docs/evidence/developer-acceptance.md`; `docs/evidence/sqlite-account-checks.txt`; `docs/evidence/packaged-linux-self-test.txt`; gateway/authz/security tests; `tests/test_penetration_cases.py`; PR #23/#26/#28/#30 | Confirm PT01–PT10, the peer-exchange field and the final retest evidence. |

## Candidate penetration-test findings to map to PT01–PT10

These are observed or reviewed findings, not a finished report. Each case needs an expected result,
actual result, evidence and retest.

| Candidate finding | Evidence | State |
|---|---|---|
| Account workspace returned full account rows including `password_hash` | PR #26 review; `docs/evidence/sqlite-account-checks.txt` | Fixed in PR #28; verify on the final SQLite service. |
| Unkeyed audit row can be appended after the keyed chain | PR #26 review; `src/security/audit.py` | Fixed in PR #28; downgrade/blank-digest tests added. |
| Fernet and audit key fallbacks to test/ephemeral material | PR #26 review; `src/security/keys.py`, `src/security/gateway.py` | Open; test first run, restart, missing/malformed key and restore. |
| Login lockout is in-process and can lock out a known username | PR #26 review; `src/security/gateway.py` | Document as a demo limitation or make it durable. |
| Denied logins and denied commands are audited | PR #26; `tests/test_security_controls.py` | Verify with a fresh final run before claiming G7. |
| Last-admin and self-escalation refusals | `tests/test_gateway.py`; `docs/evidence/sqlite-account-checks.txt` | Existing evidence; include the negative cases. |
| Session expiry, logout and deactivation | `tests/test_gateway.py`; `docs/evidence/sqlite-account-checks.txt` | Existing evidence; include the observed 401/403 results. |
| Confidential display is encrypted and masked | PR #26/#28; `tests/test_security_controls.py` | Verify the stored ciphertext and the masked display on the final build. |
| Identity, audit and encrypted-field backup/restore | PR #26; `scripts/backup_demo.py`; `docs/evidence/database-recovery.txt` | Run the restore into a separate directory and attach fingerprints. |

## Writing rule

The 13 December approval permits AI assistance, but it does not remove the team's responsibility.
Each document must be reviewed and owned by a team member, must match the final code and evidence,
and must be explainable in the IAS recording. Disclose the assistance in
`docs/contribution_and_ai_statement.md`. Do not submit this index as one of the eight documents.
