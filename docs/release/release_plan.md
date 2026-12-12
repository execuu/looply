# Release, rollback and submission

Martinez coordinates the tag and uploads. Rocil verifies the packages and ZIPs. Gornal verifies the signed-in setup and the student-owned Track A checks. The public `preview-0.1.0` release is the rollback reference for the visitor prototype. The live SE deadline is December 10 at 11:59 PM, with a December 11 cutoff. App Dev and IAS both close on December 12 at 11:59 PM, Philippine time. [Classroom links and team sequence](../planning/delivery.md)

## Prepare the candidate

1. Finish the authorized workflow on protected `main`. Coordinate student-written components and evidence with all three owners. Use `chore/release-1.0.0` for the release PR. Align `pyproject.toml`, `src/app_info.py`, CHANGELOG, screenshots, credits, known issues, install and bug-report instructions.
2. Run from a fresh Python 3.12 environment with pinned dependencies. Reproduce the disposable PostgreSQL tests, Ruff, coverage for both course scopes, layer/trace checks, Bandit and pip-audit. Capture the four required SE reports on the release code. Reconcile each finding. Verify the student matrix, documented gates, peer results and real UAT. Resolve all outstanding Must outcomes in the trace register.
3. Build the Linux client, Android APK and bundled host. Download the candidate artifacts, verify their SHA-256 manifests, extract Linux and start the host and desktop without Python on PATH. Install the APK on a physical phone. Use the actual classroom HTTPS origin and synthetic identities to prove a protected transaction from each supported client. PR #17 passed all three native jobs on 0766454, including the exact-APK emulator launch. Independent Chromium sessions at 360 and 1280 px calculated 12 EcoPoints and opened Collections on the candidate host. [Preview run](https://github.com/execuu/looply/actions/runs/48355502885) · [Candidate run](https://github.com/execuu/looply/actions/runs/48370423885)
4. Back up the populated grading dataset to private storage. Restore into a separate empty database. Verify the row counts, fingerprints and keys with the designated custodian, then verify a login, a receipt, a ledger balance and the student-owned integrity check. Keep only redacted counts and verified outcomes in the repository.
5. Open the rendered manuscript from its required path. Check page numbers, TOC and figures against the tagged implementation. Verify the eight team-authored IAS documents and four SE reports. Merge after a genuine approving review and green CI. Recheck the main-branch run.

## Tag and build both source ZIPs

Run these commands in Martinez’s checkout after the candidate is accepted on main. Both annotated tags belong on the same code and documentation commit. Keep previously published tags.

```bash
git switch main
git pull --ff-only origin main
git status --short --branch
git tag -a v1.0.0 -m "LOOPLY 1.0.0" HEAD
git tag -a ias-final -m "LOOPLY IAS final submission" HEAD
git push --atomic origin refs/tags/v1.0.0 refs/tags/ias-final
mkdir -p dist/submission
git archive --format=zip --output=dist/submission/combined_team2_looply.zip v1.0.0
cp dist/submission/combined_team2_looply.zip dist/submission/CS3110_Team2_FP.zip
python scripts/check_submission.py dist/submission
```

The check compares both files to `git archive` of the local tags, checks required files and the 50 MB classroom limit, reads the ZIP entries and outputs their SHA-256 digest. It verifies the same-tag submission chosen by this team. Each member still checks their own evidence for accuracy and private data. If the course’s documented SE-only amendment is needed after submission, consult its instructions for a new documents-only tag and explain that exception in the release notes.

Extract each ZIP into its own empty directory and open the manuscript. Repeat source setup in the extracted combined ZIP, using private settings supplied separately. Confirm that the instructor can access the public release, packages, README and checksum file. Publish the exact tag’s native artifacts and their hashes to the GitHub Release. Preserve the two original ZIPs and checksums.

## Recordings and delivery

| Subject | Recording | Classroom upload |
| --- | --- | --- |
| CCCS 106 | 10–15 minutes using the installed package, with the team presenting the required portions | `combined_team2_looply.zip`, repository and release URLs, both App Dev and IAS recording links |
| CS 319 | About 25 minutes for three members, on camera, from the extracted submitted archive, using the instructor’s Recording Prompt Sheet and required uncut segments | Identical combined ZIP and links. Each member also completes their confidential peer/teamwork evaluation |
| CS 3110 | A separate 10–15 minute engineering video with at least three minutes per member. Up to four minutes of the app footage may be reused with its requirement/use-case captions | `CS3110_Team2_FP.zip`, repository and release URLs, SE recording, and the separately named slides PDF if slides were used |

The students make the recordings under their course rules. Set the videos to Unlisted and verify signed-out playback. After tagging, use `docs/recording-links` for the README-only change with all three links, SE presenters and timestamps. Record only what the exact submitted release can demonstrate. Check that each task shows its own receipt, retain the actual upload files, and keep the host/database available through grading.

## If a release fails

Keep the failing run and hashes. Reproduce on fictional data, assign the defect, fix and retest in a reviewed branch. Reinstall the last verified package compatible with the database schema. For a data incident, the custodian restores a private backup into a different database, validates counts and integrity, then schedules a controlled host configuration switch. The populated **business-only** restore is available for rehearsal now. [Recovery evidence](../evidence/database-recovery.txt)
