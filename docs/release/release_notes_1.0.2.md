# LOOPLY 1.0.2

LOOPLY connects a checker's bottle inspection, a student's EcoPoint balance and an instructor's
course incentive in one auditable record. This is the final combined CCCS 106 + CS 319 submission
build for the classroom SQLite profile.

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
5. Trusted host: extract `looply-host-linux-x64.tar.gz` and run `./looply-host/looply-host`.

## Offline demo

```sh
export LOOPLY_DEMO=1
export LOOPLY_DEMO_PASSWORD='choose-a-fictional-demo-password'
python src/host.py
```

Open `http://127.0.0.1:8765/`. The first run creates a SQLite database in the user-data folder and
seeds five fictional accounts. The classroom HTTPS profile uses the trusted host, a public/course CA
and the desktop Settings origin/CA fields. Only synthetic records are used.

## Verification

- 196 PostgreSQL-backed tests and 169 headless tests pass; Ruff is clean.
- ViewModel/service branch coverage is 171/204 (83.8%).
- Layer check: 0 violations. Structural trace: 38 requirements, 38 cases, 0 errors.
- Restore drill: balance 21/21, five accounts, encrypted display recovered, HMAC audit valid.
- Bandit: 0 findings; pip-audit: no known vulnerabilities.
- The packaged Linux self-test verifies HTTPS, CA trust, sign-in and workspace without Python. The
  13 December package run passed end to end; evidence is in
  `docs/evidence/packaged-linux-self-test.txt`.

## Known limitations

- The automated packaged self-test passes; the human Settings-CA walkthrough on the final
  downloaded Linux binary remains the team's acceptance step before recording.
- The key loader still needs fail-closed hardening for an existing store with a missing key.
- The external peer exchange is awaiting the assigned team.
- The three course recordings are the members' own and are not generated here.
- The eight IAS documents and CS 3110 manuscript are included, but the team must review and explain
  them; the simulated UAT is not representative-user acceptance.

## Report a bug

Open an issue at https://github.com/execuu/looply/issues with the version, platform and steps to
reproduce. Do not include real student data, credentials or private screenshots.
