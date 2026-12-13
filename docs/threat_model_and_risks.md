# LOOPLY threat model and risk register

**Scope:** the combined CCCS 106 + CS 319 deployment: the trusted classroom host, the SQLite demo
database, the desktop/Android/browser clients, the local key files, and the release artifacts.
Only fictional identities and synthetic records are used.

**AI assistance:** this draft was prepared with AI assistance under the CS 319 instructor's
13 December approval (`docs/approvals/ias-ai-approval-2026-12-13.md`). The team must review it and
be able to explain every decision in the recorded demonstration.

## 1. Assets

| Asset | Why it matters | Classification |
|---|---|---|
| Accounts, roles and permissions | Decides who may act | Confidential |
| Password hashes | Credential material | Restricted |
| Sessions and account status | Access control state | Confidential |
| Submissions and EcoPoint ledger | Academic incentive value | Confidential |
| Course offers and requests | Instructor decisions and student requests | Confidential |
| Audit log and chain | Accountability and tamper evidence | Restricted |
| Confidential display names | Personal-style identifier in the demo | Confidential |
| `audit.key`, `field.key` | Integrity and confidentiality keys | Restricted |
| Release packages and checksums | Supply-chain integrity | Public but integrity-critical |

## 2. Data flow and trust boundaries

```
[Desktop / Android / browser client]  --HTTPS + bearer session-->  [Trusted host]
                                                                  |  security gateway
                                                                  |  service/rules
                                                                  v
                                                          [SQLite database]
                                                                  |
                                                          [audit.key, field.key]
                                                                  ^
[GitHub Actions / release assets / instructor download] ----------+
```

| Boundary | What crosses it | Risk |
|---|---|---|
| Client ↔ host | Credentials, commands, snapshots | Spoofing, tampering, disclosure, DoS |
| Host ↔ SQLite | Parameterized queries, transactions | Injection, tampering, data loss |
| Host ↔ key files | HMAC and Fernet keys | Key theft, loss, replacement |
| CI/release ↔ instructor | Source, packages, checksums, tags | Supply-chain tampering |
| Operator ↔ recordings/screenshots | Synthetic data only | Accidental personal-data disclosure |

## 3. STRIDE analysis

| Boundary | Threat | Control in the current build | Evidence |
|---|---|---|---|
| Client ↔ host | **Spoofing** another user | bcrypt password verification, opaque session tokens, expiry, generic login errors | `src/security/auth.py`, `tests/test_gateway.py` |
| Client ↔ host | **Tampering** with commands | Server-side validation and permission check; direct-call tests | `src/security/gateway.py`, `tests/test_authz_matrix.py` |
| Client ↔ host | **Repudiation** of an action | Audit entry for allowed and denied actions with actor and object | `src/security/audit.py`, `tests/test_security_controls.py` |
| Client ↔ host | **Information disclosure** | Scoped workspace, masked display, no password hashes in account rows | `tests/test_security_controls.py` |
| Client ↔ host | **Denial of service** | Request timeouts, per-process login lockout, local host only | `src/security/gateway.py` |
| Host ↔ SQLite | **Tampering / injection** | Parameterized queries; allowlisted table/column names; Bandit disposition | `src/data/sqlite_repository.py`, `security/bandit_report.txt` |
| Host ↔ SQLite | **Repudiation** | HMAC-chained audit rows with timestamp and predecessor link | `tests/test_security_controls.py` |
| Host ↔ key files | **Disclosure / loss** | Keys are created per data folder with restrictive permissions; keys are outside the database | `src/security/keys.py` |
| CI/release | **Tampering** | Pinned dependencies, CI checks, annotated tags, SHA-256 manifests | `.github/workflows/`, release assets |
| Recordings | **Privacy leak** | Synthetic accounts only; no real names, messages or credentials | `README.md`, recording scripts |

## 4. Scored risk register

Likelihood and impact use 1–5; score is likelihood × impact. The response names the control and the
evidence or the remaining gap.

| ID | Risk | L | I | Score | Response and evidence | Residual |
|---|---|---:|---:|---:|---|---|
| R-01 | Credential stuffing or password guessing | 4 | 4 | 16 | bcrypt hashes, common-password blocklist, generic failure, five-attempt in-process lockout (`tests/test_security_controls.py`) | Lockout resets on host restart; monitor during a session |
| R-02 | Session theft or replay | 3 | 4 | 12 | HTTPS, opaque token, expiry, logout, revocation, inactive-account refusal | No client certificate or MFA; keep the host on a trusted LAN |
| R-03 | Horizontal privilege escalation / IDOR | 3 | 5 | 15 | Account-scoped workspace; ownership checks; direct-call authorization tests | New resource types must repeat the scope check |
| R-04 | Vertical privilege escalation | 3 | 5 | 15 | One central deny-by-default check; DB-backed permission union; last-admin guard; self-escalation refusal | A permission-catalog mistake is high impact; review role grants |
| R-05 | SQL injection | 2 | 5 | 10 | Parameterized SQL; allowlisted table/column identifiers; Bandit findings reviewed and documented | Any future dynamic SQL must repeat the allowlist |
| R-06 | Audit-log tampering | 2 | 5 | 10 | HMAC-SHA256 chain, key outside the database, predecessor check, tamper test | The key file sits beside the database; protect the folder |
| R-07 | Key loss or silent replacement | 3 | 5 | 15 | Key files are created for a new store; the team must fail closed on missing/malformed keys and test restart/upgrade/restore | **Open:** the current loader can fall back to test/ephemeral material; Ronnith’s finding must be closed |
| R-08 | Local database theft | 3 | 4 | 12 | Fernet-protected display names, masked display, synthetic data, no real personal data | Other business rows are plaintext; use disk encryption and restrict the folder |
| R-09 | Supply-chain vulnerability | 3 | 4 | 12 | Pinned requirements, `pip-audit` clean, Bandit review, CI | Re-run scans on the final tag |
| R-10 | Release tampering or wrong package | 2 | 5 | 10 | Annotated tags, CI package builds, SHA-256 manifests, checksum verification | Verify the downloaded package on the target machine |
| R-11 | Denial of service against the host | 2 | 4 | 8 | Local/LAN deployment, request timeouts, lockout, bounded logs | A local attacker can still stop the process |
| R-12 | Privacy leak in screenshots or recording | 3 | 4 | 12 | Synthetic fixtures only; recording checklist; no real names or credentials | The team must inspect every frame before upload |

## 5. Residual risks and follow-up

1. The login lockout is in-process; a host restart clears it. The demo documents this limitation.
2. The key loader currently permits a test/ephemeral fallback after a load failure. This must become
   fail-closed for an existing store before the final tag.
3. The database and key files share a folder. Folder permissions and disk encryption are the
   remaining local controls.
4. The service is a classroom/demo host, not a multi-tenant internet service. It has no MFA, client
   certificate, WAF or rate limiting beyond the login lockout.
5. The peer penetration-test exchange is recorded separately in
   `docs/test_and_pentest_report.md`. An external report was not yet available at the time of this
   draft; the team must mark it as awaiting the assigned exchange unless the instructor supplies
   another disposition.

## 6. Review

The team reviews this model against the final code and evidence before submission. Any change to
the authentication, permission, audit or encryption path requires a new risk review.
