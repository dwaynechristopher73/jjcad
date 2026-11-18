"""The View menu (right end of the app bar, where Fusion keeps File > View):
show or hide the Browser, the Command panel and the command line, reset the
layout. The commands talk to the window through ``session.ui``."""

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


def toggle_command_line(session: Session) -> None:
    """The command line strip (chunk 4 item 13): shown or hidden, the choice
    kept in preferences.json (answer 6); turned on, it takes the keyboard."""
    from jjcad.plugins.shell.command_line import PREFERENCE, REGION_ID

    window = _window(session)
    shown = not window.dock_visible(REGION_ID)
    session.invoke("app.preferences.set", {PREFERENCE: shown})  # the preference by its typed command (item E5e)
    window.set_dock_visible(REGION_ID, shown, announce=True)
    if shown:
        window.region(REGION_ID).take_keyboard(later=True)  # after the View menu has closed


def command_line_visible(session: Session) -> bool:
    ui = session.ui
    return bool(ui is not None and hasattr(ui, "dock_visible") and ui.dock_visible("command_line"))


def reset_layout(session: Session) -> None:
    _window(session).reset_layout()
