-- Run once as the schema owner after schema.sql. A DBA provisions looply_app separately
-- as a dedicated LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOBYPASSRLS, no inherited
-- privileged memberships. Its credential stays on the app server. Never expose this schema via REST.
BEGIN;
GRANT USAGE ON SCHEMA looply TO looply_app;
GRANT SELECT, INSERT, UPDATE ON looply.submissions, looply.incentives,
    looply.requests, looply.undo_changes TO looply_app;
GRANT SELECT, INSERT ON looply.point_ledger TO looply_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA looply TO looply_app;
-- This is a single trusted backend database principal. Application-user scope is enforced
-- by the team-written service on each protected operation. No end-user DB login receives access.
CREATE POLICY backend ON looply.submissions TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.incentives TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.requests TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend ON looply.undo_changes TO looply_app USING (true) WITH CHECK (true);
CREATE POLICY backend_read ON looply.point_ledger FOR SELECT TO looply_app USING (true);
CREATE POLICY backend_append ON looply.point_ledger FOR INSERT TO looply_app WITH CHECK (true);
COMMIT;
