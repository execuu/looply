# IAS evidence index for the student-written documents

**Purpose:** map the observed evidence to the eight CS 319 IAS documents so a student can write
them in their own words. This is not one of the eight documents, and it is not a draft of their
prose. The course rule and the submission plan keep the eight IAS documents student-written and
AI-free.

**Status:** 2 of 8 documents exist. The six missing documents below need a student author. The
approval quoted in `docs/evidence/uat-simulation.txt` covers simulated UAT applicants only; it
does not authorize AI authorship of these documents.

| # | Document | Status | Evidence already in the repository | Student must still write |
|---|---|---|---|---|
| 1 | `docs/dev_log.md` | Exists | Member sections, dated entries, observed bugs and fixes | Keep it current and remove anything the named member cannot explain. |
| 2 | `docs/contribution_and_ai_statement.md` | Exists | Ownership, AI tools, verification, limitations | Confirm the declaration and any change in permission before submission. |
| 3 | `docs/security_design.md` | Missing | `src/security/auth.py`, `audit.py`, `rbac.py`, `gateway.py`, `crypto.py`, `keys.py`; `docs/evidence/security-controls.txt`; `docs/evidence/sqlite-account-checks.txt`; `tests/test_gateway.py`; `tests/test_authz_matrix.py`; `tests/test_security_controls.py`; PR #26 | Authentication, RBAC and ownership model, separation of duties, session lifecycle, audit design, field protection, trust boundaries and residual risks. |
| 4 | `docs/rbac_gate_check.md` | Missing | `tests/test_authz_matrix.py`; `docs/evidence/sqlite-account-checks.txt`; the G1–G8 observations in PR #23/#26 | One row per gate G1–G8 with the command, observed result, negative case and remaining gap. |
| 5 | `docs/threat_model_and_risks.md` | Missing | `docs/evidence/security-controls.txt`; the A1–A3 findings in `docs/evidence/developer-acceptance.md`; the review findings on PR #26; `docs/testing/peer_deliverable_review.md` | Threat actors, assets, trust boundaries, at least ten scored risks, mitigations and accepted residual risks. |
| 6 | `docs/policy_and_compliance.md` | Missing | `docs/testing/requirements.csv` privacy requirements; the AI statement; the synthetic-data rule in `README.md`; `docs/LOOPLY_Revised_Blueprint.md` | Data Privacy Act mapping, lawful basis, retention, breach response, access review and user-facing policy. Student research is required. |
| 7 | `docs/bia_and_recovery.md` | Missing | `docs/evidence/database-recovery.txt`; `docs/evidence/sqlite-account-checks.txt`; `scripts/backup_demo.py`; PR #26's backup tests; `docs/release/release_plan.md` | Business impact analysis, RTO/RPO, backup scope (identity, audit, encrypted fields, keys), restore procedure and observed restore result. |
| 8 | `docs/test_and_pentest_report.md` | Missing | `docs/evidence/sqlite-account-checks.txt`; `docs/evidence/developer-acceptance.md`; `docs/evidence/security-controls.txt`; `tests/test_gateway.py`; `tests/test_authz_matrix.py`; `tests/test_security_controls.py`; PR #23 and PR #26 | Test strategy, PT01–PT10 attack cases, findings, fixes, retests and the peer exchange. The report is student-written. |

## Candidate penetration-test findings to map to PT01–PT10

These are observed or reviewed findings, not a finished report. The student should map each to the
instructor's actual PT01–PT10 list, reproduce it, record the fix and retest.

| Candidate finding | Evidence | State |
|---|---|---|
| Account workspace returned full account rows including `password_hash` | `docs/evidence/sqlite-account-checks.txt`; PR #26 review comment | Open in PR #26; verify after the fix. |
| Unkeyed audit row can be appended after the keyed chain | PR #26 review comment; `src/security/audit.py` | Open review finding; add a downgrade test. |
| Fernet and audit key fallbacks to test/ephemeral material | PR #26 review comment; `src/security/keys.py`, `src/security/gateway.py` | Open review finding; fail closed or document the demo override. |
| Login lockout is in-process and can lock out a known username | PR #26 review comment; `src/security/gateway.py` | Document as a demo limitation or make it durable. |
| Denied logins and denied commands are now audited | PR #26; `tests/test_security_controls.py` | Verify with a fresh run before claiming G7. |
| Last-admin and self-escalation refusals | `tests/test_gateway.py`; `docs/evidence/sqlite-account-checks.txt` | Existing evidence; include the negative cases. |
| Session expiry, logout and deactivation | `tests/test_gateway.py`; `docs/evidence/sqlite-account-checks.txt` | Existing evidence; include the observed 401/403 results. |
| Confidential display is encrypted and masked | PR #26; `tests/test_security_controls.py` | Verify the stored value and the masked display, not only the API field. |
| Identity, audit and encrypted-field backup/restore | PR #26; `scripts/backup_demo.py`; `docs/evidence/database-recovery.txt` | Run the restore into a separate database and attach fingerprints. |

## Writing rule

Each document must be written and reviewed by a team member in their own words. Do not submit this
index as a document, and do not copy AI prose into the IAS package. If the instructor grants
written permission that explicitly covers AI-authored IAS documents, attach that permission first;
the chat approval currently in the repository covers simulated UAT only.
