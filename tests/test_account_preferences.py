"""Exercise disk-backed display preferences across clients using fictional workspace snapshots."""

import asyncio
import json

import httpx
import pytest

from services.client import ClientError, LooplyClient
from viewmodels.preferences import DISPLAY_DEFAULTS, profile_key
from viewmodels.workspace import PREF_DEFAULTS, Workspace


class FileSettings:
    """Use a fresh directory to model the platform's persisted preferences."""

    def __init__(self, folder):
        self.folder = folder

    async def get(self, key):
        """Read the saved platform value if present."""
        path = self.folder / key
        return path.read_text() if path.exists() else None

    async def set(self, key, value):
        """Persist one platform value and report success."""
        (self.folder / key).write_text(value)
        return True


def workspace(store, origin="https://one.example", *, hosted=False):
    """Serve deterministic transport fixtures so the test measures client behavior only."""

    def response(request):
        if request.url.path == "/api/login":
            return httpx.Response(200, json={"token": json.loads(request.content)["username"]})
        if request.url.path == "/api/workspace":
            account = request.headers["Authorization"].removeprefix("Bearer ")
            return httpx.Response(200, json={"account_id": account})
        assert request.url.path == "/api/logout"
        return httpx.Response(200, json={})

    return Workspace(
        LooplyClient(origin, httpx.MockTransport(response)),
        fixed_origin=hosted,
        preference_store=store,
    )


@pytest.mark.parametrize("hosted", [False, True])
def test_two_accounts_restore_separate_preferences_after_restart(tmp_path, hosted):
    """TC-024 uses two identities, guest legacy settings, and a second application instance."""

    async def scenario():
        store = FileSettings(tmp_path)
        vm = workspace(store, hosted=hosted)
        guest = {**PREF_DEFAULTS, "theme": "Dark", "server": vm.client.base_url}
        await vm.load_guest_settings(guest)
        await vm.login("leaf", "fixture")
        assert vm.prefs["theme"] == "Light"
        await vm.save_settings("Dark", "Oldest first", "Submitted", vm.client.base_url)
        await vm.logout()
        assert (vm.prefs["theme"], vm.prefs["filter"]) == ("Dark", "All")
        await vm.login("fern", "fixture")
        assert {k: vm.prefs[k] for k in DISPLAY_DEFAULTS} == DISPLAY_DEFAULTS
        await vm.save_settings("Light", "Newest first", "Rejected", vm.client.base_url)
        for account, expected in [
            ("leaf", ("Dark", "Oldest first", "Submitted")),
            ("fern", ("Light", "Newest first", "Rejected")),
        ]:
            restarted = workspace(FileSettings(tmp_path), hosted=hosted)
            await restarted.load_guest_settings(guest)
            await restarted.login(account, "fixture")
            assert tuple(restarted.prefs[k] for k in DISPLAY_DEFAULTS) == expected
        other = workspace(store, "https://two.example", hosted=hosted)
        await other.login("leaf", "fixture")
        assert other.prefs["filter"] == "All"

    asyncio.run(scenario())


def test_connection_change_does_not_publish_an_account_profile_as_guest(tmp_path):
    """Switching native hosts saves edits to the original profile and restores guest choices."""

    async def scenario():
        vm = workspace(FileSettings(tmp_path))
        await vm.login("leaf", "fixture")
        await vm.save_settings("Dark", "Oldest first", "Applied", "https://two.example")
        assert not vm.signed_in
        assert vm.prefs["theme"] == "Light"
        assert vm.prefs["server"] == "https://two.example"
        assert not (tmp_path / "looply.display.guest").exists()
        assert (
            json.loads((tmp_path / profile_key("https://one.example", "leaf")).read_text())[
                "filter"
            ]
            == "Applied"
        )

    asyncio.run(scenario())


def test_unknown_account_never_saves_into_guest_profile(tmp_path):
    """An older workspace response without an account ID cannot overwrite another profile."""
    vm = workspace(FileSettings(tmp_path))
    vm.credential = "fixture"
    with pytest.raises(ClientError, match="Reopen"):
        asyncio.run(vm.save_settings("Dark", "Oldest first", "Applied", vm.client.base_url))
    assert not list(tmp_path.iterdir())
