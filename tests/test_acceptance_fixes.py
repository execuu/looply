"""Regression checks for acceptance findings A1 and A2."""

from types import SimpleNamespace

import flet as ft

from services.client import LooplyClient
from viewmodels.workspace import Workspace
from views.shell import Shell


def walk(control):
    """Yield a control and its descendants in the rendered tree."""
    if isinstance(control, list):
        for item in control:
            yield from walk(item)
        return
    yield control
    content = getattr(control, "content", None)
    if content is not None and not isinstance(content, str):
        yield from walk(content)
    for attribute in ("controls", "rows"):
        values = getattr(control, attribute, None)
        if isinstance(values, list):
            for item in values:
                yield from walk(item)


def build(width=1280):
    """Build a signed-in shell with an isolated in-memory workspace."""
    page = SimpleNamespace(
        width=width,
        update=lambda: None,
        add=lambda _: None,
        run_task=lambda _: SimpleNamespace(cancel=lambda: None),
    )
    vm = Workspace(LooplyClient())
    shell = Shell(page, vm)
    shell.start()
    vm.credential = "synthetic"
    return vm, shell


def offer_snapshot(*capabilities):
    return {
        "offers": [
            {
                "id": 1,
                "title": "Quiz review",
                "course": "CS 106",
                "cost": 4,
                "stock": 2,
                "version": 1,
                "allowed_actions": [],
            }
        ],
        "requests": [],
        "capabilities": list(capabilities),
    }


def test_start_request_uses_the_workspace_capability_not_the_offer_row():
    """A1: the host lists only offer actions on the row, so request.create cannot be there."""
    vm, shell = build()
    vm.snapshot = offer_snapshot("request.create")
    view = shell.records.incentives()
    buttons = [
        control.content
        for control in walk(view)
        if isinstance(control, ft.OutlinedButton)
    ]
    assert "Start request" in buttons


def test_start_request_is_hidden_without_the_capability():
    vm, shell = build()
    vm.snapshot = offer_snapshot()
    view = shell.records.incentives()
    buttons = [
        control.content
        for control in walk(view)
        if isinstance(control, ft.OutlinedButton)
    ]
    assert "Start request" not in buttons


def test_undo_dialog_wraps_the_external_confirmation_instead_of_one_long_label():
    """A2: the checkbox label must fit the 320 px dialog; the explanation wraps."""
    vm, shell = build()
    vm.snapshot = {
        "requests": [],
        "capabilities": ["change.undo"],
        "undo_operations": [
            {
                "id": "undo-1",
                "kind": "request",
                "label": "Status change",
                "requires_external_reversal": True,
            }
        ],
    }
    captured = {}

    def dialog(heading, controls, work, label):
        captured.update(heading=heading, controls=controls, label=label)

    shell.dialog = dialog
    view = shell.records.undo()
    button = next(
        control
        for control in walk(view)
        if isinstance(control, ft.OutlinedButton) and control.content.startswith("Undo")
    )
    button.on_click(None)

    assert captured["heading"] == "Undo change?"
    checkbox = next(control for control in captured["controls"] if isinstance(control, ft.Checkbox))
    assert checkbox.label == "I corrected the external gradebook."
    assert any(
        isinstance(control, ft.Text)
        and "reversed in the external gradebook" in control.value
        for control in captured["controls"]
    )
