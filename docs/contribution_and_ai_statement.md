# Contribution and AI-use statement

**Project:** LOOPLY — bottle collection and academic incentives  
**Team:** John Benedict A. Martinez, Ronnith S. Gornal, Dane Jesimiell B. Rocil  
**Repository:** https://github.com/execuu/looply  
**Prepared:** 12 December 2026

This statement records who built what and every AI tool used. Each member must be able to
explain the code in their own words in the recorded demonstration.

## 1. Contribution ownership

| Member | Owned work | Main files | Evidence |
|---|---|---|---|
| **John Benedict A. Martinez** (`execuu`) | Project scaffold, PostgreSQL business repository, trusted host, service client, view models, shell/theme, packaging, release integration, demo gateway, dispatcher refactor, Android build fix, README and manuscript integration | `src/data/repositories.py`, `src/host.py`, `src/services/*`, `src/viewmodels/workspace.py`, `src/views/shell.py`, `src/security/*`, `.github/workflows/packages.yml`, `README.md` | Commits on `main`, `chore/release-1.0.0`, PRs #7/#16/#17/#18 and the release PR |
| **Ronnith S. Gornal** (`ronndc`) | Path A offline data layer: SQLite schema, data-folder helper, offline repository, account/session/audit storage, local seed, tests and design note | `src/data/demo_schema.sql`, `src/data/demo_db.py`, `src/data/sqlite_repository.py`, `scripts/seed_demo.py` (`--local`), `tests/test_demo_*.py`, `docs/accounts_demo.md` | Commits on `feat/accounts-and-access`, PR #19 |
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
| **OpenCode (DeepSeek V4.1 Flash)** | Dane Jesimiell B. Rocil | A1/A2 acceptance fixes in `src/views/records.py`, regression tests and final evidence refresh | AI-assisted; Ruff, 156 pytest checks, 183 PostgreSQL checks and 3 new regression tests pass; Dane to confirm before submission |
| **OpenCode (DeepSeek V4.1 Flash)** | Dane Jesimiell B. Rocil | Disclosed simulated UAT walkthrough after the instructor approved simulated applicants; evidence and UAT protocol updates | AI-operated API-level role simulation; recorded honestly as “Simulated UAT — not representative-user acceptance”; no human outcomes claimed |

### CS 319 disclosure

The combined guide applies a strict rule to the IAS project: **no AI for the core security code,
the eight IAS documents, or the recordings**. The demo gateway, password/session handling,
role capabilities and audit chain in `src/security/` were AI-assisted. This is disclosed here and
in the README. If the team submits the project for CS 319, the members must review and be able to
explain that code, and should expect the instructor to apply the stricter IAS authorship rule.
The eight IAS documents have not been written and must be student-written, not generated.

## 4. Verification performed

| Check | Result |
|---|---|
| `ruff check .` | Pass |
| `pytest -q` on the integrated branch | 156 passed, 27 skipped |
| `bash tests/run_postgres.sh -q` | 183 passed; final run recorded in `docs/evidence/` |
| Offline SQLite cycle | Checker creates/verifies, student submits, instructor approves/applies, audit verifies |
| Instructor console | 16 headless tests; 360 px and 1280 px screenshots |
| Developer acceptance | Linux source client and Chromium at 360/1280 on the SQLite demo; A1/A2 fixed on the branch; A3 packaged-client connection open; see `docs/evidence/developer-acceptance.md` |
| Android package | `packages.yml` build + emulator launch passed; see `docs/evidence/android-package.txt` |
| UAT | **Simulated only** — the CS 3110 instructor approved simulated UAT; an AI-operated T1–T7 walkthrough is recorded in `docs/evidence/uat-simulation.txt`. No representative-user or human simulated-participant outcomes exist. |

## 5. Limitations and honest status

- UAT is not complete. The CS 3110 instructor approved simulated UAT and an AI-operated
  API-level walkthrough is recorded, but no human participants, consent, human comments or
  representative-user outcomes are claimed.
- The eight IAS documents are not written. `docs/policy_and_compliance.md` and
  `docs/test_and_pentest_report.md` remain student-authored and AI-free; the acceptance work does
  not substitute for them. `docs/evidence/ias_evidence_index.md` maps existing evidence but is not
  a draft of an IAS document. The RBAC gate check and recorded IAS demonstration are also incomplete.
- A1 (student request creation) and A2 (undo-dialog overflow) are fixed on the acceptance branch
  with regression tests, but the packaged release has not been retested. A3 (packaged Linux client
  connection) remains open for the release owner.
- The CS 106 and CS 3110 recordings are not yet recorded.
- The connected PostgreSQL profile still depends on the student-owned security gateway; the
  offline demo is the reproducible Path A profile.
- Only synthetic data is used. No real student names, grades or credentials belong in the
  repository, screenshots or videos.

## 6. Declaration

Each member confirms that they can explain the work listed under their name and that the AI-use
entries above are accurate. Any correction should be made in a normal commit before the final tag.
