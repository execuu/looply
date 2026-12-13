# RBAC gate check — G1 to G8

**Feature:** LOOPLY trusted account and access boundary  
**Revision:** 13 December 2026, security branch `feat/ias-security-controls` (PR #26) plus the
Ronnith review fixes  
**Method:** code inspection, headless gateway tests, SQLite checks and the disposable PostgreSQL suite  
**AI disclosure:** prepared with the AI assistance approved in
`docs/approvals/ias-ai-approval-2026-12-13.md`; the named student must review and explain it.

## Summary

| Gate | Result | Observed evidence |
|---|---|---|
| G1 Password storage | **Pass** | New hashes are bcrypt `$2b$12$`; legacy PBKDF2 verifies and upgrades on login; plaintext is never stored. |
| G2 Login handling | **Pass** | Unknown user and wrong password return the same 401; repeated failures lock the key; failures are audited. |
| G3 Session/token | **Pass** | Only token digests are stored; expiry, logout and deactivation deny the next protected call. |
| G4 Roles/permissions as data | **Pass** | SQLite stores 5 roles, 26 permissions and role-permission links; the gateway reloads grants. |
| G5 Server-side enforcement | **Pass** | Central capability check; direct student verification is denied; ownership and transition checks run in the gateway. |
| G6 Administration safeguards | **Pass** | Reauthentication, last-administrator guard and no self-escalation. |
| G7 Audit trail | **Pass** | HMAC-SHA256 chain with a key outside the database; tampering is detected; denials and role changes are recorded; auditor is read-only. |
| G8 Authorization tests | **Pass** | Five-role matrix, direct denials, row ownership and a live DB permission revoke test. |

## G1 — Password storage

- `src/security/auth.py` hashes new passwords with bcrypt, cost 12, fresh salt.
- The retired `pbkdf2_sha256$...` format still verifies for compatibility; a successful legacy
  login replaces it with bcrypt.
- The policy rejects short, common, padded and over-72-byte values. No plaintext password is
  written to the database, audit log or application log.
- Negative observation: a non-bcrypt/PBKDF2 string is rejected without authentication.

Commands:

```bash
pytest -q tests/test_security_controls.py -k "password or bcrypt"
```

Evidence: `tests/test_security_controls.py::test_new_password_hashes_are_bcrypt` and
`test_legacy_hash_verifies_and_is_upgraded_on_login`.

## G2 — Login handling

- Unknown username, wrong password and an empty password use the same 401 message.
- The throttle locks one normalized username after five failures in five minutes for fifteen
  minutes; the locked path returns 429 even if the password is later correct.
- Failed and locked attempts append `session.login` with `outcome=denied` or `locked`.
- Pending/inactive accounts cannot sign in; the activation refusal is recorded as denied.

Commands:

```bash
pytest -q tests/test_security_controls.py -k "login or lock"
pytest -q tests/test_gateway.py -k "login"
```

## G3 — Sessions and account lifecycle

- The client receives a random opaque token; `sessions.token_hash` stores SHA-256 only.
- Sessions have an eight-hour expiry and a revocation time. `_session()` rejects missing,
  unknown, revoked, expired and deactivated accounts on the next call.
- `logout` revokes the token; activation is required before login; deactivation takes effect
  immediately.
- Negative observation: a token after logout, expiry or deactivation receives 401.

Commands:

```bash
pytest -q tests/test_gateway.py -k "session or bootstrap or pending"
```

## G4 — Roles and permissions as data

- Tables: `roles`, `permissions`, `role_permissions`, `account_roles`.
- The SQLite seed installs five roles and 26 permissions. The gateway loads
  `list_permissions(role)` for each normalized role on every workspace and command.
- A permission revoke changes the next workspace's capabilities and a missing capability
  produces 403; a grant restores access. Once the permission catalog exists, a role with zero
  grants is denied rather than restored from the static matrix. The static matrix is only the
  fallback for a store with no catalog at all.

Commands:

```bash
pytest -q tests/test_security_controls.py -k "permissions"
pytest -q tests/test_demo_cycle.py -k permission
```

## G5 — Server-side enforcement

- `DemoGateway.command()` resolves the session, loads permissions, validates the command and
  calls the service dispatcher. The view cannot grant itself an action.
- The student ownership checks cover only the caller's own pending hand-ins and draft requests;
  instructors are scoped to their own offers and requests.
- Request transitions are checked against the state machine at the gateway and again in the
  SQLite/PostgreSQL repository.
- Negative observation: a student calling `submission.verify` receives 403 and an audit denial;
  an invalid transition receives 403 before the repository changes.

Commands:

```bash
pytest -q tests/test_gateway.py -k "student_cannot or denied"
pytest -q tests/test_authz_matrix.py
```

## G6 — Administration safeguards

- Every account command requires the administrator's password again (`reauth_password`).
- The last active administrator cannot be deactivated or lose the administrator role.
- A student cannot assign itself a role because the capability is checked before the role
  mutation; an administrator cannot bypass the last-admin guard.
- Negative observations: wrong reauthentication receives 403; the last-admin action receives
  409; a student role assignment receives 403.

Commands:

```bash
pytest -q tests/test_gateway.py -k "last_admin or reauth"
```

## G7 — Audit trail

- HMAC-SHA256 covers the previous hash, actor, action, object, outcome and timestamp.
- The key is outside the database: `LOOPLY_AUDIT_KEY`, `LOOPLY_AUDIT_KEY_FILE`, or a private
  `0600` file in the user data folder.
- `verify_rows` detects a changed actor, action, object, outcome, timestamp, predecessor link,
  missing digest and a legacy unkeyed downgrade when a key is configured.
- Successful and denied commands, login failures and role changes are stored. The auditor can
  read and verify but cannot write or transition.
- Negative observation: a tampered row returns `valid=False`; a denied command adds a denied
  audit event; a blank digest fails closed.

Commands:

```bash
pytest -q tests/test_security_controls.py -k "hmac or audit"
pytest -q tests/test_gateway.py -k "audit or denied"
```

## G8 — Authorization tests

- `tests/test_authz_matrix.py` checks five roles against 26 operations and the row-level
  transition rules.
- `tests/test_gateway.py` checks direct student denial, session expiry/logout/deactivation,
  administrator reauthentication and the last-admin guard.
- `tests/test_demo_cycle.py` checks that a SQLite permission revoke changes the next workspace
  capabilities without restarting the gateway.

Commands:

```bash
pytest -q tests/test_authz_matrix.py
pytest -q tests/test_gateway.py tests/test_demo_cycle.py
```

## Open items not claimed by this gate check

- **S7 / REQ-SEC-003:** the display-name field is Fernet-encrypted in `confidential_fields`
  and the workspace returns a masked display. Password hashes are removed from workspace rows.
- **S8 / M-3:** the backup script and its identity/audit/confidential-field restore test pass;
  the BIA, RTO/RPO and a written restore runbook are still outstanding.
- **S9:** PT01–PT10 and the peer exchange are Dane's pending work.
- **UAT:** no representative or simulated session has been held in this branch; every task in
  `docs/testing/uat_results.md` is recorded as not run (PR #27 covers a separate simulated
  session and must be reviewed on its own).

## Reproduction

```bash
ruff check .
pytest -q
bash tests/run_postgres.sh -q
python tools/check_layers.py src
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv
```

Observed: 166 headless tests passed and 27 skipped; 193 PostgreSQL tests passed; Ruff clean;
layer check 0 violations; structural trace 38 requirements, 38 cases, 16 recorded passes,
0 errors. The release trace still reports the open UAT, BIA/recovery, penetration-test and
classroom items.
