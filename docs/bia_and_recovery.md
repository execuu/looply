# Business impact analysis and recovery plan

**Scope:** the LOOPLY classroom deployment: trusted host, SQLite demo database, desktop/Android/browser
clients and the local key files. Only synthetic identities and records are used.

**AI assistance:** this draft was prepared with AI assistance under the CS 319 instructor's
13 December approval (`docs/approvals/ias-ai-approval-2026-12-13.md`). The team must review it and
be able to explain the recovery result in the recorded demonstration.

## 1. Critical functions

| Function | Impact if unavailable | Maximum tolerable downtime | Recovery time objective | Recovery point objective |
|---|---|---|---|---|
| Authentication and role-based access | No one can sign in or authorize a protected action | 30 minutes | 15 minutes | Last backup |
| Checker collection and EcoPoint ledger | A hand-in cannot be recorded or credited | 60 minutes | 30 minutes | Last backup |
| Student request and instructor decision | The incentive workflow stops | 60 minutes | 30 minutes | Last backup |
| Audit inspection and chain verification | Actions cannot be traced or integrity checked | 2 hours | 30 minutes | Last backup |
| Release/package download | Instructor cannot install the graded build | 2 hours | Re-upload the verified package | Exact tagged package |

The classroom demo has one host. A total loss of the host disk is recovered from the latest exported
backup. The system is not a multi-tenant production service and does not claim 24/7 availability.

## 2. Backup scope and schedule

The backup must contain **both** the SQLite database and the two key files; a database alone cannot
decrypt the confidential display names or verify the HMAC audit chain.

| Item | Location | Why |
|---|---|---|
| `looply-demo.db` | user data folder / `FLET_APP_STORAGE_DATA` | Accounts, roles, sessions, business rows, audit rows |
| `audit.key` | same user data folder | HMAC verification |
| `field.key` | same user data folder | Fernet decryption of confidential display names |

Run `python scripts/backup_demo.py <folder>` before each classroom session and before publishing a
release. The script uses SQLite's backup API and copies the two key files with owner-only permissions.
Keep the backup in an encrypted, access-controlled folder. The current host is a demo; the team must
not place real student data in it.

## 3. Restore procedure

1. Stop the packaged or source host.
2. Create the user-data folder that the host will use (or restore into a separate folder for a drill).
3. Copy `looply-demo.db`, `audit.key` and `field.key` from the backup into that folder.
4. Start the host against the restored folder.
5. Sign in with a known synthetic account.
6. Verify the account list, the student's balance, a submitted/approved request and the confidential
   display name.
7. Run `audit.verify` as the administrator or auditor and confirm `valid: true`.
8. Retain the observed balance, receipt, row counts and audit result with the incident record.

**Fail-closed rule:** if the database exists but a key is missing, malformed or does not match, the
protected service must stop with a readable error. Never generate replacement keys over existing
data. The current key loader still permits a test/ephemeral fallback after a load failure; that is a
review finding that must be closed before the final tag.

## 4. Observed restore result

A populated SQLite demo was backed up and restored into a separate empty data folder on
13 December 2026. The keys were copied with the database.

```text
source_balance: 21
restored_balance: 21
source_audit: {"valid": true, "checked": 9}
restored_audit: {"valid": true, "checked": 12}
restored_accounts: 5
restored_display_name: "Leaf Student"
restore_ok: true
```

The restore preserved the balance, the five demo accounts, the encrypted display name and a valid
HMAC audit chain. A fresh sign-in and workspace read succeeded on the restored copy. The full
command/output is retained in `docs/evidence/ias-restore.txt`.

## 5. Roles and responsibilities

| Role | Responsibility |
|---|---|
| Release owner (Martinez) | Run the backup, publish the final package, retain the backup and keys |
| Security reviewer (Ronnith) | Verify keys, restore behavior, audit chain and account rows |
| Acceptance owner (Dane) | Perform the restore drill, record the observed result and retest defects |
| Instructor/custodian | Hold the classroom deployment and any private backup outside the repository |

## 6. Communication and escalation

If the host or data is lost during a session, the release owner restores the latest backup, verifies
the observations above and informs the instructor. If the keys are lost, the protected service stays
down; do not create new keys over the existing records. The team records the incident, the recovery
time and the data loss window, and adds a self-review issue for the cause.

## 7. Remaining gaps

- The final key-loader hardening (fail closed on an existing store with a missing/malformed key).
- A restore drill on the final `v1.0.2` package, not only the source/security branch.
- A signed or encrypted backup location for a real classroom deployment.
- The peer exchange and the instructor's accepted disposition, if any.
