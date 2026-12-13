# Offline demo data layer

This document describes the Path A SQLite persistence added for the packaged LOOPLY demo.
The goal is a working fictional-data demonstration without PostgreSQL, a private server or a
network connection. Login, session enforcement, password hashing, RBAC decisions and audit
HMACs remain the responsibility of the host gateway. This layer only stores rows.

## Components

| File | Purpose |
|---|---|
| `src/data/demo_schema.sql` | SQLite tables, checks, indexes and schema version |
| `src/data/demo_db.py` | User-data path resolution, connection setup and one-time initialization |
| `src/data/sqlite_repository.py` | `SQLiteBusinessRepository`: business commands plus account/audit storage |
| `scripts/seed_demo.py` | Existing PostgreSQL seed, now with an idempotent `--local` SQLite mode |
| `tests/test_demo_db.py` | Schema, path order, connection and foreign-key checks |
| `tests/test_demo_repository.py` | CRUD, transitions, undo, idempotency, concurrency and storage checks |

## Database path

`demo_database_path()` resolves the file in this order:

1. `FLET_APP_STORAGE_DATA/looply/looply-demo.db`
2. `XDG_DATA_HOME/looply/looply-demo.db`
3. `LOCALAPPDATA/LOOPLY/looply-demo.db` on Windows
4. `~/Library/Application Support/LOOPLY/looply-demo.db` on macOS
5. `~/.local/share/looply/looply-demo.db` elsewhere

`connect_demo()` creates the parent folder, opens the file with `row_factory = sqlite3.Row`,
enables `PRAGMA foreign_keys = ON` and applies the schema once. `initialize_demo()` uses
`PRAGMA user_version = 1`; it is idempotent and is also safe to call on a connection the caller
opened. Tests point `FLET_APP_STORAGE_DATA` at `tmp_path`.

## Schema

| Table | Stored data |
|---|---|
| `student_profiles` | Enrolled fictional students |
| `submissions` | Bottle hand-ins with recorder, checker, accepted count, status and version |
| `incentives` | Course offers with instructor, cost, quiz points, minimum bottles and stock |
| `requests` | Student requests with copied offer terms and workflow status |
| `point_ledger` | Append-only EcoPoint credits, reservations and releases |
| `undo_changes` | Persisted inverse action, expected version and prior JSON state |
| `create_receipts` | Idempotency key `(actor_id, operation, client_request_id)` and original receipt |
| `accounts` | Account ID, case-insensitive username, display name, hash, lifecycle status |
| `roles`, `permissions`, `account_roles`, `role_permissions` | RBAC labels and links |
| `sessions` | Token hash, account, expiry and revocation time |
| `audit_log` | Actor, action, object, outcome and optional previous/entry chain hashes |

SQLite rules used throughout the schema:

- IDs, hashes and timestamps are `TEXT`; timestamps are ISO-8601 UTC.
- Business numeric IDs use `INTEGER PRIMARY KEY AUTOINCREMENT`.
- `CHECK` constraints cover statuses, quantities, versions and non-negative stock.
- JSON columns are `TEXT` with `json_valid`; Python uses `json.dumps` / `json.loads`.
- Every connection enables foreign keys. Values always use `?` placeholders.
- `accounts.status` is `pending`, `active` or `disabled`.

## Transactions and concurrency

Every business write starts `BEGIN IMMEDIATE`, so SQLite serializes competing reservations
before stock or balance is read. When the caller already has a transaction open (for example a
gateway that wraps commands), the repository uses a named savepoint instead and leaves the
outer commit/rollback to the caller. Errors roll the whole unit back.

Business rules mirror the PostgreSQL repository:

- Verification credits one EcoPoint per accepted bottle and rejects zero.
- Only pending submissions and draft requests can be archived.
- Submission reserves points and stock; rejection/cancellation releases them.
- Approval spends the reservation once; applying changes status only.
- Undo restores the prior JSON state, checks the expected version and refuses repeats.
- No ledger posting may take a wallet below zero.
- A repeated create key returns the original receipt; different normalized fields are refused.

`lock=True` is accepted where the PostgreSQL repository locks a row, but SQLite has no
`FOR UPDATE`; `BEGIN IMMEDIATE` is the concurrency control.

## Method contract

Business methods match `data.repositories.BusinessRepository`, including receipt dictionaries
`{"id", "version", "undo_id"}` and `BusinessError` messages:

`enroll_student`, `list_submissions`, `list_incentives`, `list_requests`, `list_ledger`,
`summary`, `create_once`, `create_submission`, `update_submission`, `verify_submission`,
`delete_submission`, `create_incentive`, `update_incentive`, `delete_incentive`,
`create_request`, `update_request`, `delete_request`, `transition_request`, `get_change`,
`list_changes`, `undo`. `get_record(kind, id, lock=False)` is also available for parity with
the PostgreSQL repository and for tests.

Storage methods for the host gateway:

`list_accounts`, `get_account_by_username`, `get_account_by_id`, `create_account`,
`set_account_status`, `set_password_hash`, `assign_role`, `revoke_role`, `list_roles`,
`list_permissions`, `grant_permission`, `revoke_permission`, `create_session`, `find_session`,
`revoke_session`, `append_audit`, `list_audit`.

`append_audit` accepts optional keyword arguments `at=`, `prev_hash=` and `entry_hash=` so the
gateway can persist the timestamp and chain values it hashed. They default to the database time
and `NULL`.

## Demo seed

```bash
# from the repository root, with the pinned environment active
.venv/bin/python scripts/seed_demo.py --local

# optional: persist a hash computed outside this script; never pass a plaintext password
.venv/bin/python scripts/seed_demo.py --local --password-hash '<precomputed-hash>'
```

The seed is idempotent and creates:

- students `leaf.student` and `fern.student`;
- `leaf.student` with a verified 20-bottle hand-in (20 EcoPoints) and `fern.student` with a
  pending 5-bottle hand-in;
- offers `Practice quiz` (CCCS 106) and `Project bonus` (CS 319);
- one draft request for each student;
- accounts `leaf.student`, `fern.student`, `fern.checker`, `reed.instructor`, `pine.admin`,
  `mint.auditor`, linked to the five fictional roles;
- the five role labels and 26 permission grants used by the gateway. No password hash is
  written unless `--password-hash` is supplied.

Delete `looply-demo.db` to reset the local demo.

## Known limitations

- Schema upgrades are not implemented beyond `user_version = 1`; the demo database is
  disposable.
- There is no row-level security, TLS or multi-process server. This is a local single-user
  demo file; file-system permissions protect it.
- The gateway must still compute password and token hashes, decide permissions, enforce
  expiry/revocation and compute audit HMACs. The storage layer makes no authorization decision.
- `assign_role` creates the role label when the catalog is empty; `grant_permission` creates
  the role and permission labels. The gateways seed the default 26-grant matrix, and a
  database change is read on the next workspace or command.
- Audit chain hashes are nullable until the gateway supplies them; the seeded gateway writes
  HMAC-SHA256 values and the matching timestamp.
- `archived` rows are represented as `0`/`1` in SQLite rather than Python booleans.
- Role and account-role errors use `BusinessError` only for validation; duplicate account
  usernames still surface as SQLite `IntegrityError`.

## Verification

Run from the repository root with the pinned environment:

```bash
ruff check .
pytest -q
pytest -q tests/test_demo_repository.py tests/test_demo_db.py
bash tests/run_postgres.sh -q
```

The offline tests use only `tmp_path`; they never open PostgreSQL or the network.

## Handoff to Martinez

- Path function: `data.demo_db.demo_database_path()`; open with `data.demo_db.connect_demo()`.
- All Section 3 business and storage methods are implemented in
  `data.sqlite_repository.SQLiteBusinessRepository`.
- Seed: `.venv/bin/python scripts/seed_demo.py --local`; sample account IDs are the six
  `DEMO_LOCAL_ACCOUNTS` above, with `leaf.student` and `fern.student` as the student profiles.
- Test evidence: `37 passed` for the two new files; `117 passed, 27 skipped` for the default
  headless suite; `144 passed` with the disposable PostgreSQL suite.
