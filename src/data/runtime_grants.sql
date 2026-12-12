-- Run once as the schema owner after schema.sql. A DBA provisions looply_app separately
-- as a dedicated LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOBYPASSRLS, no inherited
-- privileged memberships. Its credential stays on the app server. Never expose this schema via REST.
BEGIN;
GRANT USAGE ON SCHEMA looply TO looply_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON looply.submissions, looply.incentives,
    looply.requests TO looply_app;
GRANT SELECT, INSERT, UPDATE ON looply.undo_changes TO looply_app;
GRANT SELECT, INSERT ON looply.point_ledger TO looply_app;
-- SELECT preserves sequence positions in a logical backup; UPDATE/setval stays unavailable.
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA looply TO looply_app;
-- This is a single trusted backend database principal. Application-user scope is enforced
-- by the team-written service on each protected operation. No end-user DB login receives access.
CREATE POLICY backend ON looply.submissions TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.incentives TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.requests TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.undo_changes TO looply_app USING (true) WITH CHECK (true);
-- Repository deletes are soft so their inverse survives. Even a mistaken physical
-- DELETE from this backend cannot erase the source row of an undo operation.
CREATE POLICY retain_history ON looply.submissions AS RESTRICTIVE FOR DELETE TO looply_app USING (false);
CREATE POLICY retain_history ON looply.incentives AS RESTRICTIVE FOR DELETE TO looply_app USING (false);
CREATE POLICY retain_history ON looply.requests AS RESTRICTIVE FOR DELETE TO looply_app USING (false);
CREATE POLICY backend_read ON looply.point_ledger FOR SELECT TO looply_app USING (true);
CREATE POLICY backend_append ON looply.point_ledger FOR INSERT TO looply_app WITH CHECK (true);
GRANT SELECT, INSERT ON looply.create_receipts TO looply_app;
CREATE POLICY backend_read ON looply.create_receipts FOR SELECT TO looply_app USING (true);
CREATE POLICY backend_append ON looply.create_receipts FOR INSERT TO looply_app WITH CHECK (true);
GRANT SELECT, INSERT ON looply.student_profiles TO looply_app;
CREATE POLICY student_profile_read ON looply.student_profiles FOR SELECT TO looply_app USING (true);
CREATE POLICY student_profile_add ON looply.student_profiles FOR INSERT TO looply_app WITH CHECK (true);
-- Local PostgreSQL need not have PostgREST roles. For each Supabase role present,
-- revoke access on existing objects and on objects created by the provisioning owner.
DO $$
DECLARE api_role text;
BEGIN
    FOR api_role IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated', 'service_role')
    LOOP
        EXECUTE format('REVOKE ALL ON SCHEMA looply FROM %I', api_role);
        EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA looply FROM %I', api_role);
        EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA looply FROM %I', api_role);
        EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA looply REVOKE ALL ON TABLES FROM %I', api_role);
        EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA looply REVOKE ALL ON SEQUENCES FROM %I', api_role);
    END LOOP;
END;
$$;
COMMIT;
