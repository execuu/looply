-- Add to an existing LOOPLY business schema as its owner. A fresh install already includes it.
BEGIN;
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
ALTER TABLE looply.create_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.create_receipts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON looply.create_receipts FROM PUBLIC;
GRANT SELECT, INSERT ON looply.create_receipts TO looply_app;
CREATE POLICY backend_read ON looply.create_receipts FOR SELECT TO looply_app USING (true);
CREATE POLICY backend_append ON looply.create_receipts FOR INSERT TO looply_app WITH CHECK (true);
DO $$
DECLARE api_role text;
BEGIN
    FOR api_role IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated', 'service_role')
    LOOP
        EXECUTE format('REVOKE ALL ON looply.create_receipts FROM %I', api_role);
    END LOOP;
END;
$$;
COMMIT;
