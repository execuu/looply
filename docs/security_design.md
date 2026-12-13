# LOOPLY security design

**Project:** LOOPLY — plastic bottle collection and academic incentives  
**Scope:** CS 319 IAS Track A, combined with CCCS 106 and CS 3110  
**Revision:** 13 December 2026, `main` after v1.0.0  
**Authorship:** student-owned design prepared with the AI assistance disclosed in
`docs/contribution_and_ai_statement.md` and approved in
`docs/approvals/ias-ai-approval-2026-12-13.md`

## 1. Purpose and trust boundary

LOOPLY has two execution profiles. The classroom profile sends protected commands to the
trusted host, which uses PostgreSQL. The packaged demo profile uses the same gateway with a
local SQLite file. In both profiles the client never decides authorization: it renders the
actions returned by the trusted service, and every protected command passes through the
central gateway in `src/security/gateway.py`.

The security boundary is therefore:

```text
Flet view -> Workspace view model -> HTTPS host -> DemoGateway -> service/repository
                                              |
                                              +-> account, role, session and audit storage
```

Views and view models are presentation code. The gateway owns authentication, session
validation, permission decisions, ownership checks, transition checks, audit writes and the
last-administrator safeguard. The SQLite and PostgreSQL repositories persist rows; they do not
grant access.

## 2. Actors and RBAC data

The demo stores five roles and 26 named permissions:

| Role | Intended work |
|---|---|
| `student` | Read own history, create/edit/cancel own requests, undo own changes |
| `checker` | Record and verify bottle hand-ins, read eligible students |
| `instructor` | Manage own course offers, approve/reject/apply requests for own courses |
| `administrator` | Manage accounts, roles, all business records and audit verification |
| `auditor` | Read business/account data and verify the audit chain; no writes |

RBAC data lives in `roles`, `permissions`, `role_permissions` and `account_roles`. The gateway
loads the grants for the account's roles on each workspace and command. A database grant or
revoke changes the next decision without restarting the process. The static
`ROLE_CAPABILITIES` table is only a compatibility default for a store with no permission rows;
the seeded demo has the full catalog. `rbac.can()` denies an unknown permission by default.

## 3. Authentication

- New passwords use **bcrypt** with cost 12 and a fresh salt. The verifier accepts the retired
  `pbkdf2_sha256$...` representation so an existing demo database can sign in; a successful
  legacy login is immediately upgraded to bcrypt.
- The password policy requires at least 12 characters, at most 72 bytes (the bcrypt input
  limit), no leading/trailing spaces and not one of a small common-password list. It never
  stores or logs the plaintext.
- Unknown usernames and wrong passwords return the same generic message. Both paths perform a
  bcrypt comparison (a fixed dummy hash for an unknown user) and write a denied audit event.
- A login throttle locks one normalized username after five failures in five minutes for fifteen
  minutes and returns `429 Too many sign-in attempts` while locked. A successful login clears
  the failure window.
- Pending, disabled and inactive accounts cannot sign in. A correct password for such an
  account produces the activation/availability failure and a denied audit event, not a session.

## 4. Sessions

`login` returns a 32-byte opaque token. Only its SHA-256 digest is stored in `sessions`; the
plaintext token exists only in the client response. A session stores the account, an eight-hour
expiry and an optional revocation time. `_session()` rejects a missing, unknown, revoked or
expired token with `401`, then reloads the account and rejects a deactivated account
immediately. `logout` marks the token revoked and records the event. Session rows are removed
with the account by the database foreign key.

## 5. Authorization

Every protected command enters `DemoGateway.command()`:

1. resolve the session and account;
2. load the current database permissions for its roles;
3. reject an unknown command or malformed form;
4. check the required capability, denying by default;
5. apply row ownership and workflow checks;
6. call the service dispatcher and repository;
7. append an allowed audit event, or a denied/error event on failure.

Ownership rules are explicit: a student may change only its own pending hand-ins and own draft
requests; an instructor may change only its own offers and requests; a checker may verify only
through the checker/administrator capability; an auditor has no write or transition
capability. The request state machine is
`draft -> submitted/cancelled`, `submitted -> approved/rejected/cancelled`, and
`approved -> applied`; an unavailable target is refused at the gateway and again by the
repository. An applied request needs an explicit external-gradebook confirmation before undo.

Administration adds three safeguards: a password reconfirmation (`reauth_password`) for every
account command, a refusal to deactivate or revoke the last active administrator, and no
self-escalation path because the capability check is applied to every account command. Role
labels are normalized and unknown roles are ignored when capabilities are computed.

## 6. Audit integrity

`src/security/audit.py` uses **HMAC-SHA256**. The hash covers the previous entry hash, actor,
action, object, outcome and timestamp. The key is read from `LOOPLY_AUDIT_KEY` or created as a
private `0600` file (`LOOPLY_AUDIT_KEY_FILE` or the user data folder) and is never stored in
the database. `verify_rows()` sorts by timestamp and identifier, rejects a missing digest, a
broken predecessor link, a changed field or a changed timestamp, and reports the number of
verified rows.

Logins, failed logins, denied commands, role changes, account changes and business changes are
written through the same append path. The auditor has `audit.read` and `audit.verify` but no
write capability. A legacy unkeyed row set can still be read with the explicit legacy verifier,
but the gateway uses HMAC for new rows; an old demo database should be recreated or its audit
rows re-chained before claiming HMAC integrity.

## 7. Confidentiality and data protection

- Password hashes are bcrypt values and are not returned in workspace account rows. The
  repository still needs the hash for verification.
- Session tokens are stored only as SHA-256 digests.
- Demo data is synthetic; no real student identifiers, grades or credentials belong in the
  repository, screenshots or recordings.
- **Outstanding:** field-level encryption of a confidential contact/identifier with Fernet is
  not implemented in this revision. `REQ-SEC-003` remains `Unmet`; the design calls for a
  Fernet key outside the database, ciphertext at rest and a masked display. This is Martinez's
  M-2 item and must not be claimed as complete in the submission.

## 8. Recovery and availability

The business-table recovery evidence in `docs/evidence/database-recovery.txt` restores the
business tables into a separate database and compares ordered-row SHA-256 fingerprints. It does
not yet cover identity, sessions, audit rows or an encrypted field. The RTO/RPO and the
identity/audit/encrypted restore test are the M-3 item and remain open. The SQLite demo is a
single-user local file; resetting it is safe because it contains only synthetic data.

## 9. Gate and requirement status

| Gate | Control | Status | Evidence |
|---|---|---|---|
| G1 | Password storage | Pass | bcrypt hashes; legacy upgrade tests; `tests/test_auth.py` |
| G2 | Login handling | Pass | generic failure, audit and lockout tests |
| G3 | Session/token | Pass | expiry, logout and deactivation tests |
| G4 | Roles/permissions as data | Pass | 5 roles, 26 permissions, DB reload test |
| G5 | Server-side enforcement | Pass | central capability check and direct denial tests |
| G6 | Administration safeguards | Pass | last-admin, reauth and self-escalation tests |
| G7 | Audit trail | Pass | HMAC chain, tamper tests, denial events, auditor read-only |
| G8 | Authorization tests | Pass | role matrix plus DB permission revocation |
| S7 | Confidential field encryption | **Partial** | bcrypt/no hash exposure; Fernet/masking missing |
| S8 | Backup/restore | **Partial** | business tables only; identity/audit/encryption pending |
| S9 | Penetration tests | **Partial** | PT01–PT10 and peer exchange are Dane's pending work |

## 10. Verification

Run from the repository root with the pinned environment:

```bash
ruff check .
pytest -q
bash tests/run_postgres.sh -q
python tools/check_layers.py src
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv
```

Observed on revision `c2516a1`: Ruff clean; 174 headless tests passed and 27 skipped; 201
disposable-PostgreSQL tests passed; layer check 0 violations; structural trace 38 requirements,
38 cases, 15 recorded passes and 0 errors. The release trace still reports the open UAT,
encryption, recovery and classroom items, which are not claimed as passing.

## 11. Residual risks

- No field encryption or masked contact display yet (S7); no identity/audit/encrypted backup
  restore yet (S8); no PT01–PT10 or peer exchange yet (S9).
- The throttle is per-process; a restart clears the in-memory failure window. A production
  deployment should persist it in a shared store or add a reverse-proxy limit.
- The audit key file must be backed up separately from the database; losing it makes existing
  HMAC entries unverifiable.
- The demo is a local single-user profile; the classroom PostgreSQL profile retains its own
  deployment and credential controls.
- All security code and documents must be reviewed and explained by the named student; AI
  assistance is disclosed rather than presented as the student's unaided work.
