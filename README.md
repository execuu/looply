Combined project: CCCS 106 + CS 319 (IAS Track A)

# LOOPLY

**Recordings.** CCCS 106 walkthrough, CS 319 demonstration and CS 3110 engineering video are pending the reviewed final tag. The team will add the unlisted links, and the SE timestamps and presenters, in the post-tag README commit.

LOOPLY is a bottle collection and academic incentive app for the College of Computer Studies at Camarines Sur Polytechnic Colleges. It connects the checker’s physical inspection, the student’s EcoPoint balance and the instructor’s decision in one record. The pilot awards one fictional EcoPoint per accepted bottle. An instructor applies an approved benefit in class and records completion. The project supports SDG 12 through recycling and SDG 4 through course participation.

**IAS One-Sentence Test (acceptance target).** LOOPLY lets checkers verify students’ bottles, students redeem their own EcoPoints and assigned instructors apply course incentives while preventing unauthorized decisions and tracing each important action to a person.

[Release page](https://github.com/execuu/looply/releases) · [Team implementation roadmap](docs/planning/delivery.md) · [Revised blueprint](docs/LOOPLY_Revised_Blueprint.pdf) · [Changes](CHANGELOG.md)

## Try the offline demo

The packaged app can run without PostgreSQL or a private server. The Path A demo uses a local SQLite database in the user data folder:

```sh
export LOOPLY_DEMO=1
export LOOPLY_DEMO_PASSWORD='choose-a-fictional-demo-password'
python src/host.py
```

Open `http://127.0.0.1:8765/`. The first run creates `looply-demo.db`, seeds the five fictional accounts and a small set of sample records. The password is read from `LOOPLY_DEMO_PASSWORD`; it is never committed. The demo accounts are `leaf.student`, `fern.checker`, `reed.instructor`, `pine.admin` and `mint.auditor`.

Open **Overview**, enter 12 accepted bottles in the estimator and check that the estimate is 12 EcoPoints. The estimate never credits an account. Open **Collections** and **Incentives**, then change the theme and sort order in **Settings** and reopen the app. On the native clients, Settings also stores the classroom host address and its optional public CA certificate. Guest display choices stay on the device. After sign-in, theme, order and filter use the stable opaque `account_id` returned by the workspace and are stored separately for each account and host. The client stores no session credential in preferences.

The database layer supports saving, inspecting and correcting bottle hand-ins, crediting balances, managing course offers, submitting and deciding requests, manual application and persistent undo. A submission reserves the cost and stock, rejection releases them, and approval spends the reserved points once. Anonymous visitors can use the estimator. The offline gateway enforces the role permissions in the table below; the connected PostgreSQL profile still requires the team's student-owned security module. The source tests exercise the business cycle against a real disposable database and the complete offline checker → student → instructor cycle against SQLite.

| Phone, 360 px | Desktop, 1280 px |
| --- | --- |
| ![Overview at phone width](docs/screenshots/phone.png) | ![Overview at desktop width](docs/screenshots/desktop.png) |

## Roles and demo accounts

These are the access rules the offline demo gateway enforces. Only fictional records belong in the demo.

| Role | Username | Permitted activity |
| --- | --- | --- |
| Student | `leaf.student` | See personal collections and balance, browse eligible course offers and manage own requests. |
| Checker | `fern.checker` | Record and verify a physical hand-in for an eligible student. |
| Instructor | `reed.instructor` | Maintain own course offers, decide assigned requests and record manual application or correction. |
| Administrator | `pine.admin` | Activate accounts and manage assignments and access. |
| Auditor | `mint.auditor` | Inspect the permitted security history and integrity results. |

`python scripts/seed_demo.py --list` lists the fictional identities. The offline demo reads the shared fictional password from `LOOPLY_DEMO_PASSWORD`. `python scripts/seed_demo.py --local` seeds the same SQLite profile with sample business records; it is safe to run twice. The connected PostgreSQL profile still requires the team's private database connection and the student-owned security module.

## Download and install

Download the file for your device and `SHA256SUMS.txt` from the [v1.0.2 release](https://github.com/execuu/looply/releases/tag/v1.0.2). On Linux, run `sha256sum -c --ignore-missing SHA256SUMS.txt` from the download folder. On macOS, run `shasum -a 256 FILENAME` and compare the complete digest with the matching line. On Windows PowerShell use `Get-FileHash -Algorithm SHA256 .\looply-android.apk`. The [native package run](https://github.com/execuu/looply/actions/runs/49102752150) provides the build and device logs. The final course release is on the [Releases page](https://github.com/execuu/looply/releases).

- **Linux x86-64 desktop.** The native workflow targets Ubuntu 24.04 with a graphical session, GTK 3, libsecret and system graphics libraries. Extract `looply-linux-x64.tar.gz` into its own folder and run `./looply` there. Keep its accompanying directories together.
- **Android.** Transfer the verified `looply-android.apk` to an Android 7.0 (API 24) or newer device, open it and follow the Android installer for that file. The package includes `arm64-v8a` and `x86_64`; 32-bit-only devices are not supported. Enter the classroom HTTPS origin in Settings to use connected functions.
- **Browser and trusted host.** On Linux x86-64 extract `looply-host-linux-x64.tar.gz` and run `./looply-host/looply-host`. Open `http://127.0.0.1:8765/` on the same computer. A phone or second computer needs the classroom HTTPS configuration below. The host and both native clients bundle their Python runtime.

## Run from source

Clone `main` or check out the final release tag after it is published.

```sh
git clone https://github.com/execuu/looply.git
cd looply
```

**Linux or macOS** (Python 3.12)

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python scripts/seed_demo.py --list
python src/host.py
```

**Windows PowerShell** (Python 3.12)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python scripts/seed_demo.py --list
python src/host.py
```

For the offline demo, start the host with the local SQLite profile instead of the PostgreSQL settings:

```sh
export LOOPLY_DEMO=1
export LOOPLY_DEMO_PASSWORD='choose-a-fictional-demo-password'
python scripts/seed_demo.py --local   # optional; the gateway also seeds on first run
python src/host.py
```

On Windows PowerShell:

```powershell
$env:LOOPLY_DEMO = "1"
$env:LOOPLY_DEMO_PASSWORD = "choose-a-fictional-demo-password"
python scripts/seed_demo.py --local
python src/host.py
```

Visit `http://127.0.0.1:8765/`. To launch the desktop client from a second activated shell, run `flet run src/main.py`. The copied file is a reference for environment variable names. The host reads its process environment. Leave the sample settings unused for an offline client or browser preview. The packaged release targets are Linux and Android; Windows and macOS instructions cover source setup.

### Classroom Wi-Fi

On the laptop, replace the example IP below with the laptop’s current Wi-Fi IPv4 address. Keep the laptop awake and both devices on a network that permits peer connections.

```sh
lan_ip=192.168.1.42
tls_dir="$HOME/.local/share/looply-host/tls"
python scripts/classroom_tls.py "$lan_ip"
openssl x509 -in "$tls_dir/classroom-ca.crt" -noout -fingerprint -sha256
python src/host.py --host "$lan_ip" --port 8765 \
  --certfile "$tls_dir/host-$lan_ip.crt" --keyfile "$tls_dir/host-$lan_ip.key"
```

The packaged host accepts the same arguments. Give participants only the public `classroom-ca.crt` and confirm its fingerprint with the laptop operator. On Android or Linux native, use **Settings → HTTPS server address** (in this example, `https://192.168.1.42:8765`) and paste the full public PEM certificate. For phone or desktop browsers, trust the classroom CA through the device’s certificate settings, then open that origin. A publicly trusted HTTPS host needs no additional classroom CA. Browser sessions use the host they opened.

## Architecture, shared state and storage

```mermaid
flowchart LR
    V["Flet views · desktop / Android / browser"] --> VM["Observable Workspace ViewModel"]
    VM --> C["Service client"]
    C --> H["FastAPI routes on trusted laptop"]
    H --> G["Trusted gateway"]
    G --> B["Business command dispatcher"]
    B --> R["Repository adapter"]
    R --> DB[("PostgreSQL looply schema")]
    R --> SQ[("SQLite demo database")]
```

**State integration option.** `src/views/` renders the workspace. The Flet-free `src/viewmodels/` publishes changes to subscribed views, validates transitions, derives counters and manages client preferences. `src/services/client.py` translates transport errors and sends retriable submissions. Browser sessions use an in-process transport to the same FastAPI routes. `src/data/` owns the parameterized queries, compensating entries and consistency checks. Persisted versions prevent stale edits. The host refreshes connected views through client polling.

**Offline demo profile.** `security.gateway.create_gateway()` selects the SQLite repository when `LOOPLY_DEMO=1` or when no `LOOPLY_DATABASE_URL` is configured. It seeds fictional accounts on first run, hashes passwords with bcrypt and upgrades legacy PBKDF2 hashes on login, stores only session-token digests, locks repeated failed sign-ins, and loads role permissions from the database with a fail-closed empty-catalog path. Audit entries use an HMAC-SHA256 chain with a key outside the database; the display name is stored as Fernet ciphertext and returned masked. `scripts/backup_demo.py` copies the SQLite file and key files. `src/host.py` still loads the gateway through the fixed [interface](src/services/contracts.py), and [the business dispatcher](src/services/business.py) calls the repository by method name so the SQLite and PostgreSQL adapters share the same command validation. The connected PostgreSQL profile remains available for the classroom host.

**Data and privacy.** The private project uses Supabase PostgreSQL in Seoul (`ap-northeast-2`). Its `looply` schema stores fictional submissions, offers, requests, ledger entries, undo history and create receipts. The table of enrolled recycling students links collections, requests and ledger entries to a valid student. All seven tables have forced RLS. The dedicated server-side `looply_app` role receives table-specific grants. The Supabase API roles lack schema usage. Final account, audit and encrypted-field storage are part of the student work. The desktop and APK only need the public host origin and optional public CA. Secrets and real student grades do not belong in the client, repository or screenshots.

The offline demo stores only fictional records in `$XDG_DATA_HOME/looply/looply-demo.db` (or the OS user-data folder, such as `%LOCALAPPDATA%\LOOPLY` on Windows or `~/Library/Application Support/LOOPLY` on macOS). Delete that file to reset the demo. It contains no real student data.

The operator keeps `LOOPLY_DATABASE_URL` in a private host environment file outside the checkout. A fake example is in [.env.example](.env.example). On this Linux host, the file is `~/.local/share/looply-host/database.env`, mode 0600. Load it in the host shell before starting the service:

```sh
set -a
. "$HOME/.local/share/looply-host/database.env"
set +a
```

On a **new empty database**, the administrator creates a dedicated `looply_app` login with no superuser, role creation, database creation or RLS-bypass privilege, then installs [the combined schema and grants](supabase/schema.sql) as schema owner. The grading database has the registered [preview upgrade](supabase/migrations/20261209175955_register_recycling_students.sql). Run the combined schema once on an empty database. Apply the upgrade once to an installation of the six-table preview. The demo catalog fixture in [seed.sql](supabase/seed.sql) is invoked by the source seed command using a provisioned instructor ID. After the team activates a student, its trusted service calls `BusinessRepository.enroll_student` with that student’s opaque ID before accepting recycling records. The host logs to `$XDG_DATA_HOME/looply/host.log` (default `~/.local/share/looply/`). Native diagnostic logs are `looply.log` in the Flet application-data folder or OS user-data directory. Configuration and diagnostic messages exclude credentials and record contents. [Database recovery evidence](docs/evidence/database-recovery.txt)

## Verification and package builds

Activate the development environment. On Linux or macOS, install the PostgreSQL server tools (`initdb`, `pg_ctl`, `psql`, `createdb`) and run the suite as an ordinary user. The helper creates a private temporary cluster and removes it after testing. CI provisions PostgreSQL 17 separately. Bare pytest without a test database skips database integration tests.

```sh
ruff check .
bash tests/run_postgres.sh -q
bash tests/run_postgres.sh --check-recovery
# Run in a clone that has the preview-0.1.0 tag.
bash tests/verify_preview_upgrade.sh
bandit -r src -f txt -o security/bandit_report.txt
pip-audit -r requirements.txt
```

For reproducible native builds on an Ubuntu 24.04 x86-64 runner, the [workflow](.github/workflows/packages.yml) lists the exact system dependencies, Flutter 3.44.8 and Android toolchain setup. From the project root run:

```sh
flet build linux --yes --no-rich-output
flet build apk --yes --no-rich-output
python scripts/build_host.py
```

## Software Engineering (CS 3110)

[Official-template manuscript (working candidate)](docs/CS3110_Team2_Capstone_Manuscript.pdf) · [Editable Word file](docs/CS3110_Team2_Capstone_Manuscript.docx) · [Requirements](docs/testing/requirements.csv) · [Acceptance cases](docs/testing/test_cases.csv) · [Security design](docs/security_design.md) · [RBAC gate check](docs/rbac_gate_check.md) · [Open review issues](https://github.com/execuu/looply/issues?q=is%3Aissue+label%3Aself-review)

The December 13 manuscript uses the updated template and reports the integrated security candidate (PR #26/#28). The reviewed security branch adds bcrypt, lockout, database permissions, HMAC audit, Fernet display-name encryption and backup; 196 automated tests passed. ViewModel/service branch coverage is 171/204 (83.8%), or 78% combined coverage across the security modules. Sixteen of 38 acceptance cases have recorded passes. The structural trace is clean; the strict trace lists 47 open diagnostics for the remaining classroom and IAS items. Dane’s UAT is a disclosed AI-operated simulation; no representative-user or human participant outcomes are claimed. The last four IAS documents were drafted under the 13 December approval and need team review. Individual reflections, actual effort and final review remain open. The instructor's written 13 December chat approval is recorded in [docs/approvals/ias-ai-approval-2026-12-13.md](docs/approvals/ias-ai-approval-2026-12-13.md). The existing gateway, this documentation and the four IAS drafts are AI-assisted and disclosed.

[Architecture working files](docs/architecture/style_decision.md) · [Estimate and risk results](docs/planning/estimates_and_risks.md) · [Test summary](docs/testing/summary_report.md) · [Release decision](docs/release/release_plan.md)

Generate the four required SE evidence files from an activated shell on Linux. Use a disposable PostgreSQL test database for both pytest commands. The plain-text reports in [docs/evidence](docs/evidence/) describe the candidate. [Change control](docs/maintenance/change_control.md) · [Release and rollback plan](docs/release/release_plan.md)

```sh
bash tests/run_postgres.sh -q > docs/evidence/pytest.txt
bash tests/run_postgres.sh -q --cov=src --cov-branch --cov-report=
python -m coverage report --include='src/viewmodels/*,src/services/*' -m > docs/evidence/coverage.txt
python -m coverage json --include='src/viewmodels/*,src/services/*' -o - | python -c 'import json,sys; t=json.load(sys.stdin)["totals"]; print("Branches: {covered_branches}/{num_branches} ({percent_branches_covered:.1f}%)".format(**t))' >> docs/evidence/coverage.txt
python tools/check_layers.py src > docs/evidence/check_layers.txt
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv > docs/evidence/trace_check.txt
```

## Recordings and demonstrations

| Course | Recording | Status |
| --- | --- | --- |
| CCCS 106 | [App Dev walkthrough](https://www.youtube.com/watch?v=pbUV-thE-6g) | Link provided |
| CS 3110 | [Engineering video](https://www.youtube.com/watch?v=5ZGiBn6Eos0) | Link provided |
| CS 319 | [IAS recording](https://www.youtube.com/watch?v=4RHrLVEq_mw) | Link provided |

All three recording links are provided. The classroom submission fields use these links; verify signed-out playback and Unlisted visibility before the final upload.

## Team, Git workflow and next milestones

| Owner | Feature branch | Work | Reviewer |
| --- | --- | --- | --- |
| Ronnith S. Gornal | `feat/accounts-and-access` | Offline SQLite data layer, account/session/audit storage and tests | Dane |
| John Benedict A. Martinez | `chore/release-1.0.0` | Demo gateway, dispatcher, host integration, Android build, release | Ronnith + Dane |
| Dane Jesimiell B. Rocil | `feat/instructor-acceptance` | Instructor decision console, tests, UAT plan/results and screenshots | Ronnith |

[Shared-device Git setup and commands](docs/Shared_Device_Git.md). [Team delivery board](https://github.com/users/execuu/projects/1). The original development commits were made under `execuu-tech`. The grading repository and migration are under `execuu`. The preserved author fields show who made the original commits. On a shared device, use one clone and one SSH identity per actual contributor. In each member’s clone set `git config --local user.name` and `git config --local user.email` to their name and GitHub-verified email. Point its origin at the corresponding SSH host alias. Confirm the account with `ssh -T git@THE_ALIAS` and inspect `git var GIT_AUTHOR_IDENT` before a commit. Use a separate signed-in browser profile for each member's real review. Switching a GitHub CLI login alone does not switch Git authorship.

1. The recorded UAT is a disclosed AI-operated simulation approved for CS 3110; representative-user sessions remain outstanding. Do not claim representative-user acceptance before real sessions are held.
2. The eight IAS documents and RBAC gate evidence are in the tagged source; each member must review and be able to explain the AI-assisted documents.
3. All three videos are linked in [Recordings and demonstrations](#recordings-and-demonstrations). Verify signed-out playback, then upload the exact source ZIPs and links to the classrooms.
4. Tags `v1.0.2` and `ias-final`, the release packages and the source ZIPs are published; upload the exact ZIPs and links to the classrooms and save the receipts. [Classroom links and assignments](docs/planning/delivery.md)

**Definition of done.** A feature meets its fit criterion, handles invalid and stale input, passes headless tests and Ruff in CI, works at phone and desktop sizes, and has genuine review from a teammate. Use Conventional Commits and feature PRs. Record each tested change and its evidence. Final tags `v1.0.2` and `ias-final` must identify the same accepted commit. GitHub branch protection on `main` requires one approving review and the green `check` CI job under the normal merge workflow.

## Credits, disclosure and limitations

[Project license](LICENSE) · [Dependency and asset credits](docs/THIRD_PARTY.md) · [Contribution and AI-use statement](docs/contribution_and_ai_statement.md) · [Instructor AI approval](docs/approvals/ias-ai-approval-2026-12-13.md). OpenAI Codex and OpenCode helped draft parts of the app, business database, tests, packaging, demo gateway, instructor console, security hardening, blueprint, manuscript draft and this README. The statement lists each tool, the member who used it and how the result was verified. Each student remains responsible for explaining their actual work.

The offline demo supports signed-in checker, student, instructor, administrator and auditor transactions. The connected PostgreSQL profile still depends on the student-owned security module. The security design, RBAC gate check, eight IAS documents, restore drill, PT01–PT10 internal checks, the disclosed simulated UAT and all three recording links are present; representative-user UAT remains outstanding. The external peer exchange and the PT09 key-loader hardening remain open. The project does not update an LMS or a real student's grades.
