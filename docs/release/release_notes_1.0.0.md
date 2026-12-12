# LOOPLY 1.0.0

LOOPLY connects a checker's bottle inspection, a student's EcoPoint balance and an instructor's
course incentive in one auditable record. This release adds the offline demo, the trusted demo
gateway, the instructor decision console and a working Android package.

## Packages

- `looply-linux-x64.tar.gz` — Linux desktop client (x86-64).
- `looply-android.apk` — Android package (arm64-v8a and x86_64).
- `looply-host-linux-x64.tar.gz` — bundled trusted host for Linux x86-64.
- `SHA256SUMS.txt` — SHA-256 checksums for every package.

## Install

1. Download the package for your device and `SHA256SUMS.txt`.
2. Verify the checksum:
   - Linux: `sha256sum -c --ignore-missing SHA256SUMS.txt`
   - macOS: `shasum -a 256 FILENAME`
   - Windows PowerShell: `Get-FileHash -Algorithm SHA256 .\looply-android.apk`
3. Linux desktop: extract `looply-linux-x64.tar.gz` and run `./looply`.
4. Android: transfer `looply-android.apk` to an Android 7.0 (API 24) or newer device and open it.
5. Browser/trusted host: extract `looply-host-linux-x64.tar.gz` and run `./looply-host/looply-host`.

## Offline demo

The host and desktop can run without PostgreSQL or a private server:

```sh
export LOOPLY_DEMO=1
export LOOPLY_DEMO_PASSWORD='choose-a-fictional-demo-password'
python src/host.py
```

Open `http://127.0.0.1:8765/`. The first run creates a SQLite database in the user data folder and
seeds the five fictional accounts: `leaf.student`, `fern.checker`, `reed.instructor`,
`pine.admin` and `mint.auditor`. Only synthetic records are used.

## Verification

- Ruff clean; 153 headless tests and 180 PostgreSQL-backed tests pass.
- Offline checker → student → instructor cycle and audit verification pass.
- Linux package, Android APK build and cold-emulator launch pass.
- Layer check reports 0 violations.
- Trace check reports 38 requirements, 38 cases, 9 passed and 0 structural errors.

## Known limitations

- Three-user instructor UAT is not executed; the honest result template is in
  `docs/testing/uat_results.md`.
- The eight IAS documents, RBAC gate evidence and recorded demonstrations remain outstanding.
- The CS 319 strict AI rule is disclosed in `docs/contribution_and_ai_statement.md`; the demo
  security gateway was AI-assisted and must be reviewed by the members if CS 319 is submitted.

## Report a bug

Open an issue at https://github.com/execuu/looply/issues with the version, platform and steps to
reproduce. Do not include real student data, credentials or private screenshots.
