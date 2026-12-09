"""Check the two source ZIPs against the local, annotated LOOPLY release tags."""

import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ARCHIVES = ("combined_team2_looply.zip", "CS3110_Team2_FP.zip")
REQUIRED = {
    ".env.example", "README.md", "LICENSE", "CHANGELOG.md", "requirements.txt", "pyproject.toml",
    ".github/workflows/ci.yml", "src/main.py", "src/app_info.py", "src/assets/icon.png",
    "supabase/schema.sql", "supabase/seed.sql", "scripts/seed_demo.py", "tests/test_authz_matrix.py",
    "security/bandit_report.txt", "security/pip_audit.txt", "docs/CS3110_Team2_Capstone_Manuscript.pdf",
    "docs/testing/requirements.csv", "docs/testing/test_cases.csv",
}
REQUIRED.update(f"docs/evidence/{name}.txt" for name in ("pytest", "coverage", "check_layers", "trace_check"))
REQUIRED.update(f"docs/{name}.md" for name in (
    "rbac_gate_check", "security_design", "threat_model_and_risks", "policy_and_compliance",
    "bia_and_recovery", "test_and_pentest_report", "dev_log", "contribution_and_ai_statement",
))
EXCLUDED_DIRS = {".git", ".venv", "venv", "env", ".cache", "__pycache__", ".pytest_cache",
                 ".ruff_cache", ".vscode", ".idea", "build", "dist", "node_modules"}
EXCLUDED_SUFFIXES = {".log", ".db", ".sqlite", ".sqlite3", ".dump", ".key", ".pem", ".jks",
                     ".keystore", ".apk", ".aab", ".exe", ".pyc", ".mp4", ".webm", ".zip"}


def git(*args):
    """Run Git in the current checkout and give a readable failure on a missing tag."""
    result = subprocess.run(["git", *args], capture_output=True, check=False)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip())
    return result.stdout.decode().strip()


def digest(stream):
    """Hash an open binary stream without loading a complete archive into memory."""
    return hashlib.file_digest(stream, "sha256").hexdigest()


def contents(archive):
    """Read and fingerprint every entry with its full member name and check its CRC."""
    entries = {}
    for entry in archive.infolist():
        name = entry.filename
        if name in entries:
            raise ValueError(f"Duplicate ZIP entry: {name}")
        with archive.open(entry) as stream:
            entries[name] = digest(stream)
    return entries


def check(directory):
    """Verify tag identity, packaged content, filenames and equality of the two uploads."""
    tags = ("refs/tags/v1.0.0", "refs/tags/ias-final")
    for tag in tags:
        if git("cat-file", "-t", tag) != "tag":
            raise ValueError(f"Use an annotated release tag: {tag}")
    commit = git("rev-parse", tags[0] + "^{commit}")
    if git("rev-parse", tags[1] + "^{commit}") != commit:
        raise ValueError("The two release tags point to different commits.")
    with tempfile.TemporaryDirectory() as temp:
        reference = Path(temp) / "reference.zip"
        git("archive", "--format=zip", f"--output={reference}", tags[0])
        with ZipFile(reference) as archive:
            expected = contents(archive)
            for name in sorted(REQUIRED):
                if name not in expected or archive.getinfo(name).file_size == 0:
                    raise ValueError(f"The tagged source is missing a required nonempty file: {name}")
            for name in expected:
                path = Path(name)
                if (EXCLUDED_DIRS.intersection(path.parts) or path.suffix.lower() in EXCLUDED_SUFFIXES
                        or (path.name.startswith(".env") and path.name != ".env.example")):
                    raise ValueError(f"Remove excluded entry from the graded source: {name}")
            if not archive.read("docs/CS3110_Team2_Capstone_Manuscript.pdf").startswith(b"%PDF-"):
                raise ValueError("The manuscript entry has no PDF header.")
        hashes = []
        for name in ARCHIVES:
            path = directory / name
            if path.stat().st_size > 50_000_000:
                raise ValueError(f"{name} exceeds the classroom 50 MB limit.")
            with path.open("rb") as stream, ZipFile(path) as archive:
                if archive.comment.decode("ascii") != commit or contents(archive) != expected:
                    raise ValueError(f"{name} differs from the tagged source.")
                hashes.append(digest(stream))
        if hashes[0] != hashes[1]:
            raise ValueError("The two classrooms' source archives must be identical copies.")
    return commit, hashes[0]


def main():
    """Print the exact commit and digest to retain with the submission receipts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="folder containing both course ZIPs")
    args = parser.parse_args()
    try:
        commit, sha = check(args.directory)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"Submission check failed: {error}\n")
    print(f"Both course archives match release commit {commit}.\nSHA-256 {sha}")


if __name__ == "__main__":
    main()
