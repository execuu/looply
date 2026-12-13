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
| **Ronnith S. Gornal** (`ronndc`) | Path A offline data layer and IAS security hardening: SQLite schema/repository, account/session/audit storage, local seed, bcrypt migration, login lockout, database-backed permissions, HMAC audit chain, security design, RBAC gate check and account evidence | `src/data/demo_schema.sql`, `src/data/demo_db.py`, `src/data/sqlite_repository.py`, `src/security/auth.py`, `src/security/rbac.py`, `src/security/audit.py`, `src/security/gateway.py`, `scripts/seed_demo.py` (`--local`), `tests/test_demo_*.py`, `tests/test_auth.py`, `tests/test_audit.py`, `docs/accounts_demo.md`, `docs/security_design.md`, `docs/rbac_gate_check.md` | Commits on `feat/accounts-and-access` (PR #19) and `docs/account-security-evidence` (PR #23) |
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
| **OpenCode/Codex** | Ronnith S. Gornal | bcrypt migration, login lockout, database-backed permissions, HMAC audit chain, account/security evidence, security design and RBAC gate check | Ronnith must review and explain; `tests/test_auth.py`, `tests/test_audit.py`, gateway tests, 174 headless and 201 PostgreSQL checks |

### CS 319 disclosure

The team records the instructor's written chat approval for AI assistance with the IAS security
code and other deliverables across the three subjects (13 December 2026; transcript in
`docs/approvals/ias-ai-approval-2026-12-13.md`). The approval is attached to the team records and
this statement. The demo gateway, bcrypt migration, login lockout, database-backed permissions,
HMAC audit chain, security design and RBAC gate check were prepared with that assistance.

The approval does not remove the requirement that each member review and be able to explain the
work. Ronnith must personally validate the account/RBAC/audit code and documents; Martinez must
validate the gateway and encryption/recovery work; Dane must validate the instructor console and
UAT records. The recordings remain the members' own presentations. No AI-generated output is
presented as unaided student work.

## 4. Verification performed

| Check | Result |
|---|---|
| `ruff check .` | Pass |
| `pytest -q` on the integrated branch | 174 passed, 27 skipped |
| `bash tests/run_postgres.sh -q` | 201 passed; final run recorded in `docs/evidence/` |
| Offline SQLite cycle | Checker creates/verifies, student submits, instructor approves/applies, HMAC audit verifies |
| Security hardening | bcrypt + legacy upgrade, login lockout, 5 roles / 26 DB permissions, HMAC chain, denial audit |
| Instructor console | 16 headless tests; 360 px and 1280 px screenshots |
| Android package | `packages.yml` build + emulator launch passed; see `docs/evidence/android-package.txt` |
| UAT | **Not executed** — no representative participants were available; `docs/testing/uat_results.md` records every task as not run |

## 5. Limitations and honest status

- Three-user/simulated UAT is not complete. The plan and result template are ready, but no
  participant outcomes are claimed.
- The security design and RBAC gate check are present; the policy/compliance, threat model,
  BIA/recovery, test/pentest and recorded IAS demonstration items remain open.
- Fernet field encryption and identity/audit/encrypted backup-restore are not implemented in
  this revision; they remain Martinez's M-2/M-3 items.
- The CS 106 and CS 3110 recordings are not yet recorded.
- The connected PostgreSQL profile still depends on the student-owned security gateway; the
  offline demo is the reproducible Path A profile.
- Only synthetic data is used. No real student names, grades or credentials belong in the
  repository, screenshots or videos.

## 6. Declaration

Each member confirms that they can explain the work listed under their name and that the AI-use
entries above are accurate. Any correction should be made in a normal commit before the final tag.
