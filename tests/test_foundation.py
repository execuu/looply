"""Check that users see the release version recorded in build metadata."""
import tomllib
from pathlib import Path

from app_info import VERSION


def test_about_version_matches_package():
    project = Path(__file__).resolve().parents[1] / "pyproject.toml"
    assert VERSION == tomllib.loads(project.read_text())["project"]["version"]
