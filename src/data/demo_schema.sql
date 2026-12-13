-- Offline demo database for LOOPLY.
--
-- The application opens this file with PRAGMA foreign_keys = ON. IDs, hashes and
-- timestamps are TEXT so the same rows can be compared across platforms. JSON is
-- stored as TEXT and encoded by the repository with json.dumps/json.loads.
--
-- This file is safe to execute more than once; the connection helper only runs it
-- when the demo tables are missing.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS student_profiles (
    student_id TEXT PRIMARY KEY CHECK (length(student_id) BETWEEN 1 AND 160)
);

CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL
        REFERENCES student_profiles(student_id) CHECK (length(student_id) BETWEEN 1 AND 160),
    recorder_id TEXT NOT NULL CHECK (length(recorder_id) BETWEEN 1 AND 160),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 10000),
    accepted INTEGER NOT NULL DEFAULT 0 CHECK (accepted BETWEEN 0 AND quantity),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'verified', 'rejected')),
    verifier_id TEXT,
    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    CHECK ((status = 'verified') = (accepted > 0)),
    CHECK ((status = 'pending') = (verifier_id IS NULL))
);

CREATE TABLE IF NOT EXISTS incentives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    instructor_id TEXT NOT NULL CHECK (length(instructor_id) BETWEEN 1 AND 160),
    course TEXT NOT NULL CHECK (length(course) BETWEEN 1 AND 80),
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 140),
    cost INTEGER NOT NULL CHECK (cost BETWEEN 1 AND 1000000),
    quiz_points INTEGER NOT NULL CHECK (quiz_points BETWEEN 1 AND 1000),
    minimum_bottles INTEGER NOT NULL DEFAULT 0 CHECK (minimum_bottles BETWEEN 0 AND 1000000),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL
        REFERENCES student_profiles(student_id) CHECK (length(student_id) BETWEEN 1 AND 160),
    incentive_id INTEGER NOT NULL REFERENCES incentives(id),
    instructor_id TEXT NOT NULL CHECK (length(instructor_id) BETWEEN 1 AND 160),
    course TEXT NOT NULL CHECK (length(course) BETWEEN 1 AND 80),
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 140),
    cost INTEGER NOT NULL CHECK (cost > 0),
    quiz_points INTEGER NOT NULL CHECK (quiz_points > 0),
    minimum_bottles INTEGER NOT NULL CHECK (minimum_bottles >= 0),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'submitted', 'approved', 'applied', 'cancelled', 'rejected')),
    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS point_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES student_profiles(student_id),
    submission_id INTEGER REFERENCES submissions(id),
    request_id INTEGER REFERENCES requests(id),
    source_version INTEGER NOT NULL CHECK (source_version > 0),
    amount INTEGER NOT NULL CHECK (amount <> 0),
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    CHECK (((submission_id IS NOT NULL) + (request_id IS NOT NULL)) = 1),
    UNIQUE (submission_id, source_version),
    UNIQUE (request_id, source_version)
);

CREATE TABLE IF NOT EXISTS undo_changes (
    undo_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL CHECK (length(actor_id) BETWEEN 1 AND 160),
    kind TEXT NOT NULL CHECK (kind IN ('submission', 'incentive', 'request')),
    record_id INTEGER NOT NULL CHECK (record_id > 0),
    action TEXT NOT NULL CHECK (action IN ('delete', 'verify', 'transition')),
    expected_version INTEGER NOT NULL CHECK (expected_version > 0),
    prior TEXT NOT NULL CHECK (json_valid(prior)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    undone_at TEXT,
    undone_by TEXT
);

CREATE TABLE IF NOT EXISTS create_receipts (
    actor_id TEXT NOT NULL CHECK (length(actor_id) BETWEEN 1 AND 160),
    operation TEXT NOT NULL
        CHECK (operation IN ('submission.create', 'incentive.create', 'request.create')),
    client_request_id TEXT NOT NULL,
    normalized_fields TEXT NOT NULL CHECK (json_valid(normalized_fields)),
    record_id INTEGER NOT NULL CHECK (record_id > 0),
    record_version INTEGER NOT NULL CHECK (record_version > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (actor_id, operation, client_request_id)
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY CHECK (length(account_id) BETWEEN 1 AND 160),
    username TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(username) BETWEEN 1 AND 160),
    display_name TEXT NOT NULL CHECK (length(display_name) BETWEEN 1 AND 160),
    password_hash TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'active', 'disabled')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS confidential_fields (
    account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    field TEXT NOT NULL CHECK (length(field) BETWEEN 1 AND 80),
    ciphertext TEXT NOT NULL CHECK (length(ciphertext) BETWEEN 1 AND 4096),
    PRIMARY KEY (account_id, field)
);

CREATE TABLE IF NOT EXISTS roles (
    role TEXT PRIMARY KEY CHECK (length(role) BETWEEN 1 AND 80)
);

CREATE TABLE IF NOT EXISTS permissions (
    permission TEXT PRIMARY KEY CHECK (length(permission) BETWEEN 1 AND 120)
);

CREATE TABLE IF NOT EXISTS account_roles (
    account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    role TEXT NOT NULL REFERENCES roles(role),
    PRIMARY KEY (account_id, role)
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role TEXT NOT NULL REFERENCES roles(role) ON DELETE CASCADE,
    permission TEXT NOT NULL REFERENCES permissions(permission) ON DELETE CASCADE,
    PRIMARY KEY (role, permission)
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY CHECK (length(token_hash) BETWEEN 1 AND 256),
    account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id TEXT NOT NULL CHECK (length(actor_id) BETWEEN 1 AND 160),
    action TEXT NOT NULL CHECK (length(action) BETWEEN 1 AND 160),
    object TEXT NOT NULL CHECK (length(object) BETWEEN 1 AND 200),
    outcome TEXT NOT NULL CHECK (length(outcome) BETWEEN 1 AND 40),
    at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    prev_hash TEXT,
    entry_hash TEXT
);

CREATE INDEX IF NOT EXISTS submissions_student_id_idx ON submissions (student_id, id);
CREATE INDEX IF NOT EXISTS requests_student_id_idx ON requests (student_id, id);
CREATE INDEX IF NOT EXISTS requests_incentive_id_idx ON requests (incentive_id);
CREATE INDEX IF NOT EXISTS requests_instructor_course_idx ON requests (instructor_id, course);
CREATE INDEX IF NOT EXISTS incentives_instructor_course_idx ON incentives (instructor_id, course);
CREATE INDEX IF NOT EXISTS point_ledger_student_id_idx ON point_ledger (student_id, id);
CREATE INDEX IF NOT EXISTS sessions_account_id_idx ON sessions (account_id);
CREATE INDEX IF NOT EXISTS audit_log_actor_id_idx ON audit_log (actor_id, id);

PRAGMA user_version = 2;
