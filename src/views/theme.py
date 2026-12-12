"""Shared typography, palette, and layout primitives for LOOPLY."""

import flet as ft


class Palette:
    """Provide readable surface and text colors for either device preference."""

    def __init__(self, dark: bool):
        self.canvas = "#14251D" if dark else "#F4F5EE"
        self.surface = "#20352A" if dark else "#FFFFFF"
        self.ink = "#F1F6EB" if dark else "#18392A"
        self.muted = "#C0D0BF" if dark else "#516358"
        self.line = "#405749" if dark else "#D7DFD3"
        self.pale = "#2B4736" if dark else "#E4EEDC"
        self.accent = "#B1E5AE" if dark else "#226449"


def text(value, size=15, color=None, *, bold=False):
    """Create a wrapping label with consistent typography."""
    return ft.Text(
        str(value),
        size=size,
        color=color,
        weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,
    )


def card(palette, *children):
    """Group related controls inside an outlined surface."""
    return ft.Container(
        content=ft.Column(list(children), spacing=12),
        padding=16,
        border_radius=16,
        bgcolor=palette.surface,
        border=ft.Border.all(1, palette.line),
    )


def title(palette, icon, name):
    """Build an icon and heading that wrap without truncating the title."""
    return ft.Row(
        [
            ft.Icon(icon, size=23, color=palette.accent),
            ft.Text(name, size=20, weight=ft.FontWeight.BOLD, color=palette.ink, expand=True),
        ]
    )


def picker(label, choices, value=None):
    """Create a labeled selection from a finite set of keys and labels."""
    options = [ft.DropdownOption(str(key), str(caption)) for key, caption in choices]
    return ft.Dropdown(
        label=label,
        value=str(value) if value is not None else None,
        options=options,
        border_radius=10,
        menu_height=250,
    )


def field(label, value="", *, numeric=False, secret=False):
    """Build a form control with the appropriate keyboard and optional password masking."""
    return ft.TextField(
        label=label,
        value=str(value),
        border_radius=10,
        password=secret,
        can_reveal_password=secret,
        keyboard_type=ft.KeyboardType.NUMBER if numeric else ft.KeyboardType.TEXT,
    )
