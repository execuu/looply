# LOOPLY security policy and compliance mapping

**Scope:** the combined CCCS 106 + CS 319 classroom deployment of LOOPLY. The system stores only
fictional student, checker, instructor, administrator and auditor records.

**AI assistance:** this draft was prepared with AI assistance under the CS 319 instructor's
13 December approval (`docs/approvals/ias-ai-approval-2026-12-13.md`). The team must review it and
be able to explain the policy in the recorded demonstration.

## 1. Purpose and scope

This policy states how the team protects accounts, collection records, EcoPoint balances, course
offers, incentive requests, audit history and the local encryption/audit keys. It applies to the
trusted host, the desktop/Android/browser clients, the SQLite demo data folder, the release assets
and every member who operates or demonstrates the system.

## 2. Roles and access

| Role | Permitted activity | Restrictions |
|---|---|---|
| Student | Read own collection history and balance; create and manage own draft requests; submit/cancel own requests | No access to another student's rows; no instructor decision |
| Checker | Record and verify an eligible student's hand-in; read the collection queue | Cannot approve incentive requests |
| Instructor | Maintain own course offers; decide requests assigned to them; record manual application | Cannot act on another instructor's requests |
| Administrator | Activate/deactivate accounts, assign/revoke roles, reset passwords, inspect audit | Cannot remove the last active administrator or grant themselves a higher role |
| Auditor | Read scoped records and audit history; verify the chain | No write or transition operations |

Access is enforced in the trusted service, not by hiding controls. The service reads roles and
permissions from the database and denies by default. Direct service calls are tested, not only the
UI. Separation of duties keeps the requester and the approver distinct where the workflow requires
it.

## 3. Authentication and session rules

- Passwords are stored only as bcrypt hashes with a per-user salt. Legacy PBKDF2 demo hashes are
  verified and upgraded on successful login.
- Passwords must be at least 12 characters, must not be a common password, and must fit bcrypt's
  72-byte limit. Passwords are never logged or displayed.
- Login failures use one generic message. Five failed attempts trigger an in-process lockout for
  five minutes; the demo documents that a host restart clears it.
- Sessions use an opaque random token; only its SHA-256 digest is stored. They expire after eight
  hours, logout revokes the token, and a deactivated account loses access on its next request.
- Administrative actions that change roles or passwords require a fresh password confirmation.

## 4. Data classification and protection

| Data | Classification | Control |
|---|---|---|
| Public application text, screenshots | Public | Synthetic data review |
| Account IDs, roles, permissions | Confidential | Authenticated, scoped access; database permissions |
| Collection and ledger rows | Confidential | Account scoping and parameterized queries |
| Course offers/requests | Confidential | Role, ownership and workflow checks |
| Display names | Confidential | Fernet ciphertext at rest; masked display for non-authorized contexts |
| Password hashes, keys, audit chain | Restricted | bcrypt, files outside the database, HMAC chain, owner-only file permissions |
| Audit events | Restricted | Read-only auditor access; HMAC verification |

Only synthetic data is permitted in the repository, database, screenshots, videos and tests. Real
student names, grades, contact details or credentials must never be entered. Production use would
require a Data Privacy Act impact assessment and a real custodian.

## 5. Logging, monitoring and audit

The host records successful and denied logins, permission denials, role changes, account changes,
business commands and audit verification attempts. Each audit row has an actor, action, object,
outcome, timestamp, predecessor hash and keyed HMAC. Passwords, tokens and confidential values are
never written to the log. The auditor reads the history and verifies the chain; the auditor cannot
change it. Operational logs are bounded and kept in the user data folder.

## 6. Incident response

1. **Detect and contain.** Stop the affected host or revoke the account/session. Preserve the
   database, key files, logs and release hashes.
2. **Assess.** Identify the affected records, the time window and whether confidential data,
   credentials or audit integrity were exposed. Do not overwrite the evidence.
3. **Notify.** Inform the instructor and the team. For a real personal-data breach, the Philippine
   Data Privacy Act (RA 10173) requires notification to the National Privacy Commission and affected
   individuals within 72 hours when the breach involves sensitive personal information or could
   enable identity fraud. The team records the decision and the recipients.
4. **Recover.** Restore the latest verified backup and keys into a separate folder, verify the
   balance, accounts and audit chain, and return the host to service only after the check passes.
5. **Learn.** Add a self-review issue, fix the cause, retest and update this policy and the risk
   register. Retain the record for the course and any instructor review.

## 7. Data Privacy Act mapping (RA 10173)

| DPA principle | LOOPLY practice |
|---|---|
| Lawful basis and transparency | Course project uses fictional data; the README and this policy explain the purpose |
| Purpose limitation | Data is used only for the classroom recycling/incentive demonstration |
| Data minimization | Only the fields needed for the workflow are stored; no real identifiers |
| Retention | Synthetic demo data is retained for the course and deleted when no longer needed |
| Security measures | bcrypt, scoped access, parameterized SQL, Fernet field encryption, HMAC audit, backups |
| Access and correction | The administrator manages accounts; the auditor inspects the history |
| Breach notification | The 72-hour decision and notification route are stated in Section 6 |
| Accountability | Named roles, audit trail, release owner and instructor custodian |

The National Privacy Commission's implementing rules and guidance are the reference for a real
deployment: <https://privacy.gov.ph/implementing-rules-regulations-data-privacy-act-2012/>.

## 8. Acceptable use and review

Members use the system only for the course project, only with synthetic data, and never attempt to
access another team's system. The team reviews access, dependencies and logs before each release.
Security exceptions are recorded in the risk register with an owner and a retest date.

## 9. Remaining gaps

- The in-process login lockout is not durable across host restarts.
- The key loader must fail closed for an existing store with a missing or mismatched key.
- A real deployment would need a written data-processing agreement, a retention schedule and a
  named Data Protection Officer; this classroom demo does not claim those.
- The peer penetration-test exchange and the instructor's disposition are recorded separately.
