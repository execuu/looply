# Contribution and AI-use statement

**Project:** LOOPLY — bottle collection and academic incentives  
**Team:** John Benedict A. Martinez, Ronnith S. Gornal, Dane Jesimiell B. Rocil  
**Repository:** https://github.com/execuu/looply  
**Prepared:** 12 December 2026 · **Updated:** 13 December 2026

This statement records who built what and every AI tool used. Each member must be able to
explain the code in their own words in the recorded demonstration. The instructor's 13 December
2026 written chat approval for AI assistance is recorded in
`docs/approvals/ias-ai-approval-2026-12-13.md`.

## 1. Contribution ownership

| Member | Owned work | Main files | Evidence |
|---|---|---|---|
| **John Benedict A. Martinez** (`execuu`) | Project scaffold, PostgreSQL business repository, trusted host, service client, view models, shell/theme, packaging, release integration, demo gateway, dispatcher refactor, Android build fix, README and manuscript integration | `src/data/repositories.py`, `src/host.py`, `src/services/*`, `src/viewmodels/workspace.py`, `src/views/shell.py`, `src/security/*`, `.github/workflows/packages.yml`, `README.md` | Commits on `main`, `chore/release-1.0.0`, PRs #7/#16/#17/#18 and the release PR |
| **Ronnith S. Gornal** (`ronndc`) | Path A offline data layer plus IAS security verification and review fixes: SQLite schema/repository, account/session/audit storage, local seed, security design, RBAC gate check, fault-injection findings, masked account rows, fail-closed permission loading, strict audit verification and the recording outline | `src/data/demo_schema.sql`, `src/data/demo_db.py`, `src/data/sqlite_repository.py`, `scripts/seed_demo.py` (`--local`), `tests/test_demo_*.py`, `tests/test_security_controls.py` (review additions), `docs/accounts_demo.md`, `docs/security_design.md`, `docs/rbac_gate_check.md`, `docs/recording/ronnith_ias_segment.md` | Commits on `feat/accounts-and-access` (PR #19), `docs/account-security-evidence` (PR #23), and the reviewed security follow-up (PR #26) |
| **Dane Jesimiell B. Rocil** (`Dane-15`) | Instructor decision console: view model, view, Incentives integration, headless tests, UAT plan/results, test-case updates, screenshots and development notes | `src/viewmodels/instructor.py`, `src/views/instructor.py`, `src/views/records.py` (two lines), `tests/test_instructor_console.py`, `docs/testing/uat_*.md`, `docs/screenshots/instructor-*.png` | Commits on `feat/instructor-acceptance`, PR #20 |

The shared `docs/dev_log.md` contains each member's own section. The team leader merged the
sections without rewriting them.

## 2. Shared-device history

The original repository was developed on one shared laptop. The early scaffold, integration and
documentation commits were made under Martinez's Git identity because that clone was active. The
later feature work was committed under each member's own configured identity and pushed from
their own clone:

- `feat/accounts-and-access` — Ronnith S. Gornal
- `feat/instructor-acceptance` — Dane Jesimiell B. Rocil

No commit author metadata was rewritten. The preserved history shows the actual sequence,
including the shared-device period. Each member can explain the feature they own.

## 3. AI tools used

| Tool | Used by | What it helped with | Verification |
|---|---|---|---|
| **OpenAI Codex** | Martinez | General app draft, PostgreSQL business database and tests, packaging, revised blueprint, manuscript draft, README | Reviewed by Martinez; Ruff and pytest/PostgreSQL suites; CI |
| **OpenCode (DeepSeek V4.1 Flash)** | Martinez | Demo gateway (`src/security/*`), dispatcher refactor, Android build workflow, gateway tests, README/evidence integration | Reviewed and tested locally; `ruff`, 133 pytest checks, offline SQLite cycle, GitHub Actions |
| **OpenCode (DeepSeek V4.1 Flash)** | Ronnith S. Gornal | SQLite schema, offline repository, account/session/audit storage, seed mode, tests and design note | Ronnith reviewed the code; 37 SQLite tests; integration cycle; Ruff |
| **OpenCode (DeepSeek V4.1 Flash)** | Dane Jesimiell B. Rocil | Instructor console view model/view, Incentives integration, headless tests, UAT plan and screenshots | Dane reviewed the code; 16 instructor-console tests; Ruff; 360/1280 px screenshots |
| **OpenAI Codex** | Dane Jesimiell B. Rocil | Developer acceptance on the v1.0.0 release, D-3/D-7 evidence, requirements/test-case updates and acceptance review notes | Evidence and screenshots retained in `docs/evidence/developer-acceptance.md`; tests and trace check rerun |
| **OpenCode (DeepSeek V4.1 Flash)** | Dane Jesimiell B. Rocil | A1/A2 acceptance fixes in `src/views/records.py`, regression tests and final evidence refresh | AI-assisted; Ruff, 166 pytest checks, 193 PostgreSQL checks and 3 new regression tests pass; Dane to confirm before submission |
| **OpenCode (DeepSeek V4.1 Flash)** | Dane Jesimiell B. Rocil | Disclosed simulated UAT walkthrough after the instructor approved simulated applicants; evidence and UAT protocol updates | AI-operated API-level role simulation; recorded honestly as “Simulated UAT — not representative-user acceptance”; no human outcomes claimed |
| **OpenCode/Codex** | Ronnith S. Gornal | Security review, fail-closed permission loading, account-row masking, strict HMAC verification, security design, RBAC gate check and recording outline | Ronnith must review and explain; `tests/test_security_controls.py`, full headless and PostgreSQL suites |

### CS 319 disclosure

The team records the instructor's written chat approval for AI assistance with the IAS security
code and other deliverables across the three subjects (13 December 2026; transcript in
`docs/approvals/ias-ai-approval-2026-12-13.md`). The approval is attached to the team records and
this statement. The demo gateway, bcrypt migration, login lockout, database-backed permissions,
HMAC audit chain, Fernet field encryption, backup script, security design and RBAC gate check
were prepared with that assistance. The main hardening is PR #26 (Martinez); Ronnith reviewed it,
requested the fail-closed/masking/verification fixes and prepared the IAS security documents and
evidence.

The approval does not remove the requirement that each member review and be able to explain the
work. Ronnith must personally validate the account/RBAC/audit code and documents; Martinez must
validate the gateway and encryption/recovery work; Dane must validate the instructor console and
UAT records. The recordings remain the members' own presentations. No AI-generated output is
presented as unaided student work.

## 4. Verification performed

| Check | Result |
|---|---|
| `ruff check .` | Pass |
| `pytest -q` on the integrated branch | 169 passed, 27 skipped |
| `bash tests/run_postgres.sh -q` | 196 passed; final run recorded in `docs/evidence/` |
| Offline SQLite cycle | Checker creates/verifies, student submits, instructor approves/applies, HMAC audit verifies |
| Security hardening | bcrypt + legacy upgrade, lockout, 5 roles / 26 DB permissions, HMAC chain, denial audit, Fernet display-name masking, backup/restore, fail-closed review fixes |
| Instructor console | 16 headless tests; 360 px and 1280 px screenshots |
| Android package | `packages.yml` build + emulator launch passed; see `docs/evidence/android-package.txt` |
| UAT | **Simulated only** — the CS 3110 instructor approved simulated UAT; an AI-operated T1–T7 walkthrough is recorded in `docs/evidence/uat-simulation.txt`. No representative-user or human simulated-participant outcomes exist. |

## 5. Limitations and honest status

- UAT is simulated only. The CS 3110 instructor approved simulated UAT and an AI-operated
  API-level walkthrough is recorded, but no human participants, consent, human comments or
  representative-user outcomes are claimed.
- The security design and RBAC gate check are present. The threat model, policy/compliance,
  BIA/recovery and test/pentest documents were drafted under the 13 December approval and need
  team review; the recorded IAS demonstration remains the members' own.
  `docs/evidence/ias_evidence_index.md` maps the evidence and is not a substitute for the eight
  documents.
- A1 (student request creation), A2 (undo-dialog overflow) and A3 (packaged Linux client
  connection) are fixed on `main` with regression tests and a packaged Linux self-test. The
  13 December package run passed health, CA trust, sign-in, workspace and the APK install/launch
  check; the human Settings-CA walkthrough on the final downloaded binary remains for the team.
- Fernet display-name encryption, account-row masking, the database/key backup script and a
  separate-folder restore drill are implemented. The key loader still needs the fail-closed
  hardening for an existing store.
- The CS 106, CS 3110 and CS 319 recordings are not yet recorded.
- The connected PostgreSQL profile still depends on the student-owned security gateway; the
  offline demo is the reproducible Path A profile.
- Only synthetic data is used. No real student names, grades or credentials belong in the
  repository, screenshots or videos.

## 6. Declaration

Each member confirms that they can explain the work listed under their name and that the AI-use
entries above are accurate. Any correction should be made in a normal commit before the final tag.
