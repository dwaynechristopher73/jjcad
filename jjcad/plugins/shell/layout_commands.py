"""The View menu (right end of the app bar, where Fusion keeps File > View):
show or hide the Browser and the Command panel, reset the layout. The
commands talk to the window through ``session.ui``."""

from __future__ import annotations

from jjcad.api import Session


def _window(session: Session):
    ui = session.ui
    if ui is None or not hasattr(ui, "set_dock_visible"):
        raise RuntimeError("No window to change the layout of")
    return ui


def view_menu(session: Session) -> None:
    """The View button only opens its menu; this command lends it a label and icon."""


def toggle_browser(session: Session) -> None:
    _window(session).toggle_dock("browser")


def browser_visible(session: Session) -> bool:
    ui = session.ui
    return bool(ui is not None and hasattr(ui, "dock_visible") and ui.dock_visible("browser"))


def toggle_command_panel(session: Session) -> None:
    _window(session).toggle_dock("command_dialogs")


def command_panel_visible(session: Session) -> bool:
    ui = session.ui
    return bool(ui is not None and hasattr(ui, "dock_visible") and ui.dock_visible("command_dialogs"))


def reset_layout(session: Session) -> None:
    _window(session).reset_layout()
