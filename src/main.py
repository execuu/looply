"""Entry point for the LOOPLY Flet application."""
import flet as ft

from app_info import NAME, TEAM, VERSION


def main(page: ft.Page) -> None:
    """Show product and team information for the foundation build."""
    page.title = NAME
    page.theme = ft.Theme(color_scheme_seed="#25704B")
    page.padding = 24
    page.add(ft.Text(NAME, size=32, weight=ft.FontWeight.BOLD),
             ft.Text("Return. Reuse. Reward."),
             ft.Text(f"About · Version {VERSION}"), ft.Text("\n".join(TEAM)))


if __name__ == "__main__":
    ft.run(main)
