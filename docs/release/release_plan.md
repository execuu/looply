# Release, rollback and submission

Martinez coordinates the tag and uploads. Rocil verifies the packages and ZIPs. Gornal verifies the signed-in setup and the student-owned Track A checks. The public `preview-0.1.0` release is the rollback reference for the visitor prototype. The December 12 submission plan reports an extended deadline for all three courses of December 13, 2026 at 11:59 PM Philippine time. The team reports verbal approval. Written evidence has yet to be attached.

## Prepare the candidate

1. Finish the authorized workflow on protected `main`. Coordinate student-written components and evidence with all three owners. Use a new reviewed branch for the follow-up release. Align `pyproject.toml`, `src/app_info.py`, CHANGELOG, screenshots, credits, known issues, install and bug-report instructions.
2. Run from a fresh Python 3.12 environment with pinned dependencies. Reproduce the disposable PostgreSQL tests, Ruff, coverage for both course scopes, layer/trace checks, Bandit and pip-audit. Capture the four required SE reports on the release code. Reconcile each finding. Verify the student matrix, documented gates, peer results and real UAT. Resolve all outstanding Must outcomes in the trace register.
3. Build the Linux client, Android APK and bundled host. Download the candidate artifacts, verify their SHA-256 manifests, extract Linux and start the host and desktop without Python on PATH. Install the APK on a physical phone. Use the actual classroom HTTPS origin and synthetic identities to prove a protected transaction from each supported client. PR #17 passed all three native jobs on 0766454, including the exact-APK emulator launch. Independent Chromium sessions at 360 and 1280 px calculated 12 EcoPoints and opened Collections on the candidate host. [Preview run](https://github.com/execuu/looply/actions/runs/48355502885) · [Candidate run](https://github.com/execuu/looply/actions/runs/48370423885)
4. Back up the populated grading dataset to private storage. Restore into a separate empty database. Verify the row counts, fingerprints and keys with the designated custodian, then verify a login, a receipt, a ledger balance and the student-owned integrity check. Keep only redacted counts and verified outcomes in the repository.
5. Open the rendered manuscript from its required path. Check page numbers, TOC and figures against the tagged implementation. Verify the eight team-authored IAS documents and four SE reports. Merge after a genuine approving review and green CI. Recheck the main-branch run.

## Tag and build both source ZIPs

The published annotated v1.0.0 and ias-final tags both resolve to b0091e5. Keep v1.0.0 at its published commit as the comparison baseline. The final code-changing release is v1.0.2; place ias-final on the same final commit and use that commit for the combined ZIP submitted to CCCS 106 and CS 319 and for the CS 3110 ZIP. The team records the instructor's 13 December AI-use approval in `docs/approvals/ias-ai-approval-2026-12-13.md`; the tag disposition is documented with the release evidence.

The archive checker now validates `v1.0.2` and `ias-final` and requires identical archives. Build `combined_team2_looply.zip` and `CS3110_Team2_FP.zip` from that commit, check the required contents and size, and retain each archive’s SHA-256. Until the final release evidence is complete, b0091e5 remains the published comparison baseline and v1.0.2 is the candidate.

A December 12 preflight built both temporary archives from the published v1.0.0 tag and stopped at the first missing required document, `docs/bia_and_recovery.md`. The final package now includes all eight IAS documents and the four SE evidence files; run the checker again on the v1.0.2 archives.

Extract each ZIP into its own empty directory and open the manuscript. Repeat source setup in the extracted combined ZIP, using private settings supplied separately. Confirm that the instructor can access the public release, packages, README and checksum file. Publish the exact tag’s native artifacts and their hashes to the GitHub Release. Preserve the two original ZIPs and checksums.

## Recordings and delivery

| Subject | Recording | Classroom upload |
| --- | --- | --- |
| CCCS 106 | 10–15 minutes using the installed package, with the team presenting the required portions | `combined_team2_looply.zip`, repository and release URLs, both App Dev and IAS recording links |
| CS 319 | About 25 minutes for three members, on camera, from the extracted submitted archive, using the instructor’s Recording Prompt Sheet and required uncut segments | Identical combined ZIP and links. Each member also completes their confidential peer/teamwork evaluation |
| CS 3110 | A separate 10–15 minute engineering video with at least three minutes per member. Up to four minutes of the app footage may be reused with its requirement/use-case captions | `CS3110_Team2_FP.zip`, repository and release URLs, SE recording, and the separately named slides PDF if slides were used |

The students make the recordings under their course rules. Set the videos to Unlisted and verify signed-out playback. After tagging, use `docs/recording-links` for the README-only change with all three links, SE presenters and timestamps. Record only what the exact submitted release can demonstrate. Check that each task shows its own receipt, retain the actual upload files, and keep the host/database available through grading.

## If a release fails

Keep the failing run and hashes. Reproduce on fictional data, assign the defect, fix and retest in a reviewed branch. Reinstall the last verified package compatible with the database schema. For a data incident, the custodian restores a private backup into a different database, validates counts and integrity, then schedules a controlled host configuration switch. A populated PostgreSQL business restore and an offline SQLite identity, audit and receipt restore are recorded. Encrypted-field and keyed-audit recovery still require a student implementation and retest. [Recovery evidence](../evidence/database-recovery.txt)
