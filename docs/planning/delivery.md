# LOOPLY delivery roadmap

Team 2 • Updated December 10, 2026 • All times are Philippine time (UTC+8).

## Start here

1. **Martinez (`execuu`)** — ask the CS 3110 instructor today how to handle the missing historical SRS/LT5–7 and the earlier classroom deadline. Request the IAS peer assignment and instructor-led recording time through your class channel or arrange a consultation through HabiCode Appointments. Check the combined Track A declaration in both classrooms. Keep the instructor’s response with your own course records. [HabiCode appointments](https://www.myhabicode.space/student/appointments)
2. **Rocil (`Dane-15`)** — open the requested review on PR #7. In `../looply-rocil`, activate `.venv`, confirm `git rev-parse --short HEAD` is `2396bf3`, run `ruff check .` and `bash tests/run_postgres.sh -q`, then launch `python src/host.py` and open its local URL. Check the public screens and the message that protects unavailable account functions. Record your own findings in GitHub. [Review #7](https://github.com/execuu/looply/pull/7)
3. **Martinez** — once Dane approves and the required `check` passes, merge #7 using **Create a merge commit**. Keep its branch until #16 is retargeted to `main`. Verify each older PR tip is in `main` with `git merge-base --is-ancestor <tip> origin/main` before closing any superseded PR. Review and merge #16, then retarget and review #17, then the manuscript PR. Preserve the preview tag. [Preferences #16](https://github.com/execuu/looply/pull/16) · [Database #17](https://github.com/execuu/looply/pull/17)
4. **Gornal (`ronndc`)** — begin issue #8 in `../looply-gornal`. **Rocil** — begin #12 and #13 in your existing branch. Each member checkout already has Python 3.12, pinned packages and passing baseline tests. Coordinate with Martinez on the stable account ID used by collections and preferences. [Shared-device commands](../Shared_Device_Git.md)

| Classroom | Due | Upload closes | Deliverable |
| --- | --- | --- | --- |
| [CS 3110](https://www.myhabicode.space/student/assignments/43) | **Thu Dec 10, 11:59 PM** | Fri Dec 11, 11:59 PM | SE source ZIP containing the manuscript and four evidence files, repo/release and SE video links, slides if used |
| [CCCS 106](https://www.myhabicode.space/student/assignments/41) | Sat Dec 12, 11:59 PM | Same time | Combined ZIP, repo/release and both combined-course video links |
| [CS 319](https://www.myhabicode.space/student/assignments/13) | Sat Dec 12, 11:59 PM | Same time | Same combined ZIP and links, plus each member’s confidential evaluation |

The signed-in classrooms showed these dates on December 10. The CS 3110 cutoff is later than its due date. Allow time for the SE recording, upload and playback before today’s deadline. Ask the SE instructor directly if a different arrangement was announced. The team has yet to supply the prior SRS or LT5–7 originals, actual effort logs or participant results.

## Delivery status

Estimates use the same twelve equally weighted checkpoints as the initial roadmap. Complete earns 1, partial 0.5 and outstanding 0. The figures describe delivery readiness. Grading uses each subject’s own rubric.

| Checkpoint | Credit | Evidence or remaining work |
| --- | ---: | --- |
| Client and trusted host | 1 | Linux, Android and browser entry points, navigation, estimator and settings |
| Business rules | 1 | Atomic collection, balance, offer, request transitions and persisted undo in PostgreSQL |
| Preview packaging and CI | 1 | Published, checksummed packages launched on Linux and an Android emulator |
| Connected workflow | 0.5 | UI and host contracts exist. First real signed-in transaction pending |
| Provisioning and recovery | 0.5 | Seven hosted business tables, upgrade and populated restore proven. Identity, audit and encrypted records still need the same check |
| Accounts and access | 0 | Student-authored gateway, seed and service permission matrix pending |
| Audit and confidential fields | 0 | Student implementation and tests pending |
| SE manuscript | 0.5 | Official-template working paper and measured evidence. UAT, member work and release references pending |
| Team workflow | 0.5 | Three prepared checkouts and seven assigned issues. First teammate-authored PR and review pending |
| Formal acceptance | 0.5 | Six of 38 criteria now have passing results. Physical clients, real roles and UAT pending |
| IAS evidence | 0 | Eight student-authored documents, peer exchange and instructor evidence pending |
| Final release, recordings and uploads | 0 | Protected main, final tags, videos and classroom receipts pending |

**Application 4/7 (57%). All three courses 5.5/12 (46%).** Each checkpoint keeps its weight even when it is on the critical path. The missing sign-in service blocks the first classroom transaction. [Published preview](https://github.com/execuu/looply/releases/tag/preview-0.1.0) · [Test results](../evidence/pytest.txt) · [Acceptance records](../testing/test_cases.csv)

## Phase 1 • Integrate the baseline

Martinez owns this phase and Dane reviews. The reusable foundation and existing milestone PRs are already on GitHub. The member branches are local starting points. Check the selected clone and identity before staging anything. Use the four steps above. Exit when `main` contains the integrated preview and its own CI passes. The real review, merge and verification on `main` are still pending. [Delivery board](https://github.com/users/execuu/projects/1)

## Phase 2 • Deliver three feature slices

| Owner, branch and reviewer | Configure and implement | Test and commit |
| --- | --- | --- |
| Gornal · `feat/accounts-and-access` → Martinez · #8 | Write the course-owned gateway and the demo provisioning hook expected by the host. Supply the server configuration, first administrator, five roles, at least 12 database-backed permissions, pending registration, activation and session lifecycle. Provide a stable opaque account ID and authorized workspace. | Exercise bootstrap once, inactive/active accounts, expiry, logout, revocation, last administrator and allowed/denied service operations. Stage your source, matching schema/dependency pins and named tests. Push the branch from Gornal’s clone and open the PR for Martinez. |
| Martinez · `feat/collections-acceptance` → Dane · #11, #14 | Account-scoped theme/filter/order are in #16. The valid student reference, host-only data helper and populated recovery are in #17. After the team gateway is available, connect the real checker and administrator to the existing business service. Author your portion of the audit work yourself. | Record five bottles, accept three, replay confirmation, correct the record and verify its wallet. Try invalid counts and an unknown student. Relaunch with two classroom accounts. Commit the integration and resulting evidence in a follow-up feature PR if #16 has merged. |
| Rocil · `feat/instructor-acceptance` → Gornal · #12, #13 | Connect the catalog, draft, quote, reservation, assigned-instructor decision and manual application to the authorized host. Write your assigned confidential-field protection and masked presentation. | Start with ten points and a four-point offer. Submit, approve and apply. Verify six available, a separate rejection restores four once, wrong instructors are denied, and a changed offer requires review. Commit your changes and tests from Rocil’s clone. |

End the phase with an observed sequence under five fictional roles. An administrator activates the student, the checker credits a hand-in, the student requests an incentive, the assigned instructor records application and the auditor finds the events. Retest a denial and a restart. Record actual results against the corresponding case IDs. [Gateway contract](../../src/services/contracts.py) · [Business dispatcher](../../src/services/business.py)

## Phase 3 • Verify the combined application

- **Martinez** uses `chore/grading-database-setup` (#17). Fresh setup, the additive upgrade, software icon and populated business-only restore are complete. After the student security schema lands, run backup and restore on a separate database containing fictional linked account, audit and encrypted records. Compare fingerprints and run a transaction after restore. Retain the redacted evidence and document the recovery in your own words.
- **Gornal** uses `test/track-a-authorization`. The students provide the required service matrix in `tests/test_authz_matrix.py` and record actual G1–G8 and S1–S9 results. The team completes the course-specified PT01–PT10 checks and the assigned exchange under its classroom rules. Attach findings, fixes and retests to the student-authored evidence. Keep real classroom and peer data private.
- **Rocil** uses `test/release-acceptance` for #9. Run the packaged app on Linux and a physical Android phone, and open the phone/desktop browsers at the actual classroom HTTPS origin. Verify the same signed-in record at 360 px and 1280 px, keyboard and contrast, loss/reconnect, restart, durable undo, the three subscribed views and settings isolated across users. Run 20 trials for each performance case. Conduct UAT with three representative users and retain anonymized task, outcome, comment and retest records.
- **Each owner** commits their case results, defect fixes and rechecks, then asks the listed teammate for review. Set a case to Pass only when its written fit criterion was observed. The normal trace checker validates links. Its `--release` mode checks final status and outcomes. [Case definitions](../testing/test_cases.csv) · [Evidence commands](../../README.md#software-engineering-cs-3110)

## Phase 4 • Finish course evidence

| Owner and branch | Files and completion check |
| --- | --- |
| Gornal · `docs/ias-access-evidence` | Author `docs/security_design.md` and `docs/rbac_gate_check.md` with your tested matrix and G1–G8 evidence. |
| Martinez · `docs/ias-risk-recovery` | Author `docs/threat_model_and_risks.md` and `docs/bia_and_recovery.md`, including the assessed risks, recovery objectives and actual restore. |
| Rocil · `docs/ias-policy-testing` | Author `docs/policy_and_compliance.md` and `docs/test_and_pentest_report.md` using the team’s policy, observed tests and peer results. |
| All three · each member’s branch | Contribute at least eight genuine dated entries across members to `docs/dev_log.md` as the work occurs. Complete `docs/contribution_and_ai_statement.md` with actual authorship, assistance, validation and commit references. |
| Martinez coordinates · `docs/final-capstone` | Reconcile the official manuscript with actual UAT, member estimates versus actual time, individual reflections, any instructor ruling on missing originals, closed M2 reviews, the trace matrix and final tag. Refresh all four SE reports and the rendered PDF. Each person checks their own material before review. |

## Phase 5 • Release and submit

Martinez opens `chore/release-1.0.0`. Dane reviews the candidate, both extracted source archives and the packaged apps. All three students record and verify their own parts. Martinez coordinates uploads subject to each live classroom window. Save the three submission receipts and keep the project accessible to the instructor. The release checklist gives commands, output names, durations, acceptance checks and rollback. [Release checklist](../release/release_plan.md)
