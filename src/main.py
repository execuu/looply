"""Entry point for the LOOPLY desktop, Android, and browser interfaces."""

import asyncio
import json
import logging
import os
from pathlib import Path

import flet as ft

from services.client import ClientError, LooplyClient
from viewmodels.device import start_logging
from viewmodels.workspace import PREF_DEFAULTS, Workspace
from views.shell import Shell


def _self_test_output(payload: dict) -> None:
    """Write the self-test result to a file when Flet has redirected stdout."""
    encoded = json.dumps(payload, sort_keys=True)
    output = os.getenv("LOOPLY_SELF_TEST_OUTPUT", "").strip()
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, flush=True)


async def main(page: ft.Page) -> None:
    """Start the standalone Flet application, or run the packaged self-test."""
    if os.getenv("LOOPLY_SELF_TEST") == "1":
        try:
            await self_test()
        except Exception as exc:  # noqa: BLE001 -- CLI diagnostic must report the failure
            _self_test_output(
                {"ok": False, "error": type(exc).__name__, "detail": str(exc)[:300]}
            )
            os._exit(1)
        os._exit(0)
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


async def self_test() -> None:
    """Verify the packaged network stack and optional CA without opening a window."""
    start_logging()
    origin = os.getenv("LOOPLY_SERVER_URL", "").strip()
    ca_file = os.getenv("LOOPLY_CA_FILE", "").strip()
    client = LooplyClient(origin)
    if ca_file:
        client.configure(origin, Path(ca_file).read_text(encoding="utf-8"))
    health = await client.send("GET", "/api/health")
    result = {"ok": True, "health": health}
    username = os.getenv("LOOPLY_SELF_TEST_USERNAME", "").strip()
    password = os.getenv("LOOPLY_SELF_TEST_PASSWORD", "")
    if username:
        login = await client.send("POST", "/api/login", {"username": username, "password": password})
        token = login.get("token") or login.get("access_token")
        workspace = await client.send("GET", "/api/workspace", credential=str(token or ""))
        result.update(
            {
                "account_id": workspace.get("account_id"),
                "capabilities": workspace.get("capabilities"),
            }
        )
    _self_test_output(result)


if __name__ == "__main__":
    if os.getenv("LOOPLY_SELF_TEST") == "1":
        try:
            asyncio.run(self_test())
        except Exception as exc:
            _self_test_output(
                {"ok": False, "error": type(exc).__name__, "detail": str(exc)[:300]}
            )
            raise SystemExit(1) from exc
    else:
        ft.run(main)
