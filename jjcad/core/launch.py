"""The start both launches share (Phase 2.5 item E8d): the window's (``jjcad.ui.app.build``) and the MCP server's
(``jjcad.plugins.mcp.server.start``), so an AI's session and the person's are made the same way.

Before it, the server loaded the plug-ins into a registry of its own while a design file is read against the process's
one (``document.reading_registry``): every feature of an opened design became a placeholder, and a save wrote its
parameters' expressions as plain numbers (decision 631).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from jjcad.core import logging_setup
from jjcad.core.plugins import plugin_manager
from jjcad.core.preferences import Preferences
from jjcad.core.session import Session


def start_session(*, on_crash: Callable[[Path, BaseException], None] | None = None, allow_destructive: bool = False, preferences_held: str = "") -> Session:
    """The crash reports, the process's registry with every built-in plug-in and the person's own, and a session on it
    with the person's preferences, its first design in the unit he starts new designs in. ``on_crash`` shows a crash
    report's place; ``allow_destructive`` is the start option of a path with no window (item E4); ``preferences_held``
    says why this run never writes ``preferences.json`` ("" where it does)."""
    logging_setup.install_crash_reports(on_crash)
    plugin_manager.load_all(logging_setup.user_plugins_dir())
    session = Session(plugin_manager.registry, allow_destructive=allow_destructive)
    session.preferences = Preferences.load(held=preferences_held)  # preferences.json beside layout.json; defaults when absent
    session.new_document()  # the first design, made as every new one is: in his unit (N26), its record of commands begun in it
    return session
