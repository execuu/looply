"""Create a consistent offline demo backup, including the local key files."""

import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data.demo_db import connect_demo, data_directory

KEY_FILES = ("audit.key", "field.key")


def backup(target: Path) -> Path:
    """Copy the SQLite database with its backup API and retain the key files."""
    target = Path(target).expanduser()
    target.mkdir(parents=True, exist_ok=True)
    source = connect_demo()
    destination = sqlite3.connect(target / "looply-demo.db")
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    for name in KEY_FILES:
        key = data_directory() / name
        if key.exists():
            copied = target / name
            shutil.copy2(key, copied)
            copied.chmod(0o600)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="folder that receives the backup")
    args = parser.parse_args()
    target = backup(args.target)
    print(f"Offline demo backup written to {target}")


if __name__ == "__main__":
    main()
