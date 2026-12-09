-- Upgrade the six-table preview in one transaction under the schema owner's maintenance role.
-- Historical IDs are business references only. Importing them grants no account or role.
BEGIN;
LOCK TABLE looply.requests, looply.submissions, looply.point_ledger IN SHARE ROW EXCLUSIVE MODE;
CREATE TABLE looply.student_profiles (
    student_id text PRIMARY KEY CHECK (length(student_id) BETWEEN 1 AND 160)
);
INSERT INTO looply.student_profiles (student_id)
SELECT student_id FROM looply.submissions
UNION SELECT student_id FROM looply.requests
UNION SELECT student_id FROM looply.point_ledger;

ALTER TABLE looply.submissions ADD FOREIGN KEY (student_id) REFERENCES looply.student_profiles(student_id);
ALTER TABLE looply.requests ADD FOREIGN KEY (student_id) REFERENCES looply.student_profiles(student_id);
ALTER TABLE looply.point_ledger ADD FOREIGN KEY (student_id) REFERENCES looply.student_profiles(student_id);
ALTER TABLE looply.student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE looply.student_profiles FORCE ROW LEVEL SECURITY;
GRANT SELECT, INSERT ON looply.student_profiles TO looply_app;
CREATE POLICY student_profile_read ON looply.student_profiles FOR SELECT TO looply_app USING (true);
CREATE POLICY student_profile_add ON looply.student_profiles FOR INSERT TO looply_app WITH CHECK (true);
COMMIT;
