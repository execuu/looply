"""Check platform paths and first-run logging without using the real user profile."""

import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

from viewmodels import device


@pytest.mark.parametrize(("platform", "variable", "suffix"), [
    ("linux", "FLET_APP_STORAGE_DATA", ""),
    ("linux", "XDG_DATA_HOME", "looply"),
    ("win32", "LOCALAPPDATA", "LOOPLY"),
    ("darwin", None, "Library/Application Support/LOOPLY"),
])
def test_native_log_location(tmp_path, monkeypatch, platform, variable, suffix):
    monkeypatch.delenv("FLET_APP_STORAGE_DATA", raising=False)
    monkeypatch.setattr(device.sys, "platform", platform)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    if variable:
        monkeypatch.setenv(variable, str(tmp_path))
    assert device.data_folder() == tmp_path / suffix


@pytest.mark.parametrize("writable", [True, False])
def test_start_logging_survives_first_launch_and_repeat(tmp_path, monkeypatch, writable):
    folder = tmp_path / "appdata"
    if not writable:
        folder.touch()
    instance = logging.getLogger(f"looply-test.{tmp_path.name}")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(folder))
    monkeypatch.setattr(device, "logging", SimpleNamespace(
        getLogger=lambda name: instance, NullHandler=logging.NullHandler,
        Formatter=logging.Formatter, INFO=logging.INFO,
    ))
    device.start_logging()
    device.start_logging()
    assert len(instance.handlers) == 1
    instance.info("Connection check complete.")
    if writable:
        assert "Connection check complete." in (folder / "looply.log").read_text()
    else:
        assert isinstance(instance.handlers[0], logging.NullHandler)
    handler = instance.handlers[0]
    instance.removeHandler(handler)
    handler.close()
