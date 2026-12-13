# Changelog

## 1.0.2 · 13 December 2026

- Hardened the trusted demo gateway with bcrypt password hashes, five-attempt login lockout, generic failures, database-backed role/permission enforcement, an HMAC-SHA256 audit chain, denial audit events, Fernet display-name encryption and masked display.
- Added the offline backup/restore drill for the database plus audit and field keys; restored a populated demo with the balance, accounts, encrypted display name and audit chain intact.
- Fixed the student request-entry control and the undo-dialog overflow; added the packaged Linux self-test for the HTTPS/CA/sign-in/workspace path. The packaged host now bundles the security gateway and SQLite demo schema, and the desktop self-test records its result through a file so the packaged runtime cannot lose it. The 13 December package run passed health, CA trust, sign-in, workspace and the APK install/launch check.
- Completed the IAS evidence package: security design, RBAC gate check, threat model/risk register, BIA/recovery plan, policy/compliance mapping and test/pentest report.
- Added the disclosed simulated UAT record and the 13 December AI-use approval; no representative-user outcomes are claimed.
- Refreshed the CS 3110 manuscript, architecture/planning/testing working files, four evidence reports and release documentation.
- Remaining limitations: the manual Settings-CA walkthrough on the downloaded release binary, key-loader fail-closed hardening, the external peer exchange and the three recordings.

## 1.0.0 · 12 December 2026

- Added the offline Path A demo: SQLite schema, data-folder helper, repository, seeded fictional accounts, session storage and an append-only audit chain.
- Added the trusted demo gateway with role capabilities for student, checker, instructor, administrator and auditor.
- Added the instructor decision console inside Incentives: pending queue, status/course/search filters, metrics, approve/reject/apply actions, invalid-transition refusal and persistent undo.
- Persisted theme, sort and filter separately for each workspace account and host. Guest preferences survive sign-out.
- Added enrolled student references, a portable Supabase schema and seed, and a tested upgrade from the published preview. Verified backup/restore with all seven business tables populated.
- Fixed the Android package build by retrying the distribution download and packaging the arm64-v8a and x86_64 ABIs. The packaged APK now builds and launches on a cold emulator.
- Added the application icon, a source-archive verifier, course delivery, release and maintenance records, and the contribution/AI-use statement.
- Three-user UAT, the eight IAS documents, the RBAC gate evidence and the recorded demonstrations remain outstanding.

## 0.1.0 preview · 10 December 2026

- Added the Flet overview, bottle estimator, collections, course incentives, settings and access-dependent workspace screens on Linux, Android and browsers.
- Added PostgreSQL transactions for verification, EcoPoint credits, reservations, instructor decisions and compensating undo. Duplicate create requests and competing reservations have regression coverage.
- Added a trusted classroom host, private database provisioning and recovery scripts, native package builds and acceptance checks.
- Added the revised blueprint, template-based CS 3110 manuscript draft, trace matrix and measured engineering evidence.
- Account-enabled acceptance awaited the student-authored Track A gateway. The final course release and its two tags were pending.
