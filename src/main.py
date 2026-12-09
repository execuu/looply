"""Entry point for the LOOPLY desktop, Android, and browser interfaces."""

import logging
import os

import flet as ft

from services.client import ClientError, LooplyClient
from viewmodels.device import start_logging
from viewmodels.workspace import PREF_DEFAULTS, Workspace
from views.shell import Shell


async def main(page: ft.Page) -> None:
    """Restore device preferences and start the responsive recycling workspace."""
    start_logging()
    preferences = ft.SharedPreferences()
    configured = os.getenv("LOOPLY_SERVER_URL", "").strip()
    try:
        client = LooplyClient(configured)
    except ClientError:
        client = LooplyClient()
        logging.getLogger("looply.ui").warning("Invalid configured server address.")
    vm = Workspace(client, fixed_origin=bool(page.web))
    ui = Shell(page, vm, preferences)
    ui.start()
    try:
        restored = {}
        for key, default in PREF_DEFAULTS.items():
            if key == "server" and vm.fixed_origin:
                restored[key] = client.base_url
                continue
            value = await preferences.get("looply." + key)
            restored[key] = (
                value if isinstance(value, str) else configured if key == "server" else default
            )
        vm.set_preferences(
            restored["theme"], restored["order"], restored["filter"], restored["server"]
        )
    except (ClientError, RuntimeError, ValueError, TimeoutError, OSError):
        logging.getLogger("looply.ui").info("Stored device settings could not be loaded.")
        try:
            vm.set_preferences("Light", "Newest first", "All", configured)
        except ClientError:
            vm.set_preferences("Light", "Newest first", "All", "")
        ui.notice("Review your device preferences in Settings.", True)

    await vm.check_host()


if __name__ == "__main__":
    ft.run(main)
