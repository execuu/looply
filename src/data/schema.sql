-- Apply as the schema owner. The runtime login must not own this schema or bypass RLS.
BEGIN;
CREATE SCHEMA looply;
REVOKE ALL ON SCHEMA looply FROM PUBLIC;

CREATE TABLE looply.student_profiles (
    student_id text PRIMARY KEY CHECK (length(student_id) BETWEEN 1 AND 160)
);

CREATE TABLE looply.submissions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id text NOT NULL REFERENCES looply.student_profiles(student_id) CHECK (length(student_id) BETWEEN 1 AND 160),
    recorder_id text NOT NULL CHECK (length(recorder_id) BETWEEN 1 AND 160),
    quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 10000),
    accepted integer NOT NULL DEFAULT 0 CHECK (accepted BETWEEN 0 AND quantity),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'rejected')),
    verifier_id text,
    archived boolean NOT NULL DEFAULT false,
    version bigint NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((status = 'verified') = (accepted > 0)),
    CHECK ((status = 'pending') = (verifier_id IS NULL))
);

CREATE TABLE looply.incentives (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    instructor_id text NOT NULL CHECK (length(instructor_id) BETWEEN 1 AND 160),
    course text NOT NULL CHECK (length(course) BETWEEN 1 AND 80),
    title text NOT NULL CHECK (length(title) BETWEEN 1 AND 140),
    cost integer NOT NULL CHECK (cost BETWEEN 1 AND 1000000),
    quiz_points integer NOT NULL CHECK (quiz_points BETWEEN 1 AND 1000),
    minimum_bottles integer NOT NULL DEFAULT 0 CHECK (minimum_bottles BETWEEN 0 AND 1000000),
    stock integer NOT NULL CHECK (stock >= 0),
    archived boolean NOT NULL DEFAULT false,
    version bigint NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE looply.requests (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id text NOT NULL REFERENCES looply.student_profiles(student_id) CHECK (length(student_id) BETWEEN 1 AND 160),
    incentive_id bigint NOT NULL REFERENCES looply.incentives(id),
    instructor_id text NOT NULL,
    course text NOT NULL,
    title text NOT NULL,
    cost integer NOT NULL CHECK (cost > 0),
    quiz_points integer NOT NULL CHECK (quiz_points > 0),
    minimum_bottles integer NOT NULL CHECK (minimum_bottles >= 0),
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft','submitted','approved','applied','cancelled','rejected')),
    archived boolean NOT NULL DEFAULT false,
    version bigint NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE looply.point_ledger (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id text NOT NULL REFERENCES looply.student_profiles(student_id),
    submission_id bigint REFERENCES looply.submissions(id),
    request_id bigint REFERENCES looply.requests(id),
    source_version bigint NOT NULL,
    amount integer NOT NULL CHECK (amount <> 0),
    reason text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(submission_id, request_id) = 1),
    UNIQUE (submission_id, source_version),
    UNIQUE (request_id, source_version)
);

CREATE TABLE looply.undo_changes (
    undo_id uuid PRIMARY KEY,
    actor_id text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('submission', 'incentive', 'request')),
    record_id bigint NOT NULL,
    action text NOT NULL CHECK (action IN ('delete', 'verify', 'transition')),
    expected_version bigint NOT NULL,
    prior jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    undone_at timestamptz,
    undone_by text
);

CREATE TABLE looply.create_receipts (
    actor_id text NOT NULL CHECK (length(actor_id) BETWEEN 1 AND 160),
    operation text NOT NULL CHECK (operation IN ('submission.create','incentive.create','request.create')),
    client_request_id uuid NOT NULL,
    normalized_fields jsonb NOT NULL CHECK (jsonb_typeof(normalized_fields) = 'object'),
    record_id bigint NOT NULL CHECK (record_id > 0),
    record_version bigint NOT NULL CHECK (record_version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (actor_id, operation, client_request_id)
);

CREATE INDEX ON looply.submissions (student_id, id);
CREATE INDEX ON looply.requests (student_id, id);
CREATE INDEX ON looply.requests (incentive_id);
CREATE INDEX ON looply.requests (instructor_id, course);
CREATE INDEX ON looply.incentives (instructor_id, course);
CREATE INDEX ON looply.point_ledger (student_id, id);

ALTER TABLE looply.submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.incentives ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.point_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.undo_changes ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.submissions FORCE ROW LEVEL SECURITY;
ALTER TABLE looply.incentives FORCE ROW LEVEL SECURITY;
ALTER TABLE looply.requests FORCE ROW LEVEL SECURITY;
ALTER TABLE looply.point_ledger FORCE ROW LEVEL SECURITY;
ALTER TABLE looply.undo_changes FORCE ROW LEVEL SECURITY;
ALTER TABLE looply.create_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.create_receipts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA looply FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA looply FROM PUBLIC;
ALTER TABLE looply.student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.student_profiles FORCE ROW LEVEL SECURITY;
COMMIT;
