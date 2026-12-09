"""Resolve LOOPLY's platform-specific user-data directory for diagnostic logs."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


def data_folder() -> Path:
    """Find the Flet-provided storage location or the OS user-data directory."""
    flet_data = os.getenv("FLET_APP_STORAGE_DATA")
    if flet_data:
        return Path(flet_data)
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "LOOPLY"
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "LOOPLY"
    return Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "looply"


def start_logging() -> None:
    """Write diagnostic event types only, with bounded file size."""
    logger = logging.getLogger("looply.ui")
    if logger.handlers:
        return
    try:
        folder = data_folder()
        folder.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(folder / "looply.log", maxBytes=512000, backupCount=1)
    except OSError:
        handler = logging.NullHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
