"""Entry point for the LOOPLY desktop, Android, and browser interfaces."""

import logging
import os

import flet as ft

from services.client import ClientError, LooplyClient
from viewmodels.device import start_logging
from viewmodels.workspace import PREF_DEFAULTS, Workspace
from views.shell import Shell


async def main(page: ft.Page) -> None:
    """Start the standalone Flet application."""
    await start_workspace(page)


async def start_workspace(page: ft.Page, hosted_client: LooplyClient | None = None) -> None:
    """Start the shared UI with a native HTTPS client or the trusted host's transport."""
    start_logging()
    preferences = ft.SharedPreferences()
    configured = os.getenv("LOOPLY_SERVER_URL", "").strip()
    try:
        client = hosted_client if hosted_client is not None else LooplyClient(configured)
    except ClientError:
        client = LooplyClient()
        logging.getLogger("looply.ui").warning("Invalid configured server address.")
    vm = Workspace(
        client,
        fixed_origin=bool(page.web) or hosted_client is not None,
        hosted=hosted_client is not None,
        preference_store=preferences,
    )
    ui = Shell(page, vm)
    ui.start()
    try:
        restored = {}
        for key, default in PREF_DEFAULTS.items():
            if key in {"server", "trust"} and vm.fixed_origin:
                restored[key] = client.base_url if key == "server" else ""
                continue
            value = await preferences.get("looply." + key)
            restored[key] = (
                value if isinstance(value, str) else configured if key == "server" else default
            )
        await vm.load_guest_settings(restored)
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
