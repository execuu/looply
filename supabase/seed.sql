-- Synthetic catalog fixture. The trusted source seed script supplies a provisioned instructor ID.
-- Run within the seed transaction as looply_app. No passwords or security records are seeded here.
DO $seed$
DECLARE
    instructor text := nullif(current_setting('looply.demo_instructor', true), '');
BEGIN
    IF instructor IS NULL THEN
        RAISE EXCEPTION 'Provide the fictional instructor ID using the source seed script.';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtext('looply-demo-v1'));
    IF NOT EXISTS (SELECT FROM looply.incentives
                   WHERE instructor_id = instructor AND course = 'Demo Computing'
                     AND title = 'Quiz participation credit') THEN
        INSERT INTO looply.incentives(instructor_id, title, course, cost, quiz_points, stock)
        VALUES (instructor, 'Quiz participation credit', 'Demo Computing', 10, 1, 5);
    END IF;
END
$seed$;
