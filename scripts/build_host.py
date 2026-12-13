"""Build a relocatable trusted Linux host with the Flet web assets and Python runtime."""
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Bundle the host; include the team gateway when its source exists."""
    args = [
        "--noconfirm", "--clean", "--onedir", "--name", "looply-host",
        "--paths", str(ROOT / "src"),
        "--collect-all", "flet_web", "--collect-all", "psycopg_binary",
        "--collect-all", "cryptography", "--collect-all", "bcrypt",
        "--collect-submodules", "uvicorn", "--hidden-import", "websockets",
        "--hidden-import", "wsproto", "--hidden-import", "data.repositories",
        "--hidden-import", "data.demo_db", "--hidden-import", "data.sqlite_repository",
        "--collect-submodules", "data", "--collect-submodules", "services",
        "--workpath", str(ROOT / "build" / "host"),
        "--specpath", str(ROOT / "build"),
        "--distpath", str(ROOT / "dist"),
    ]
    if (ROOT / "src" / "security" / "gateway.py").exists():
        args.extend(["--collect-submodules", "security"])
    PyInstaller.__main__.run([*args, str(ROOT / "src" / "host.py")])


if __name__ == "__main__":
    main()
