"""The typed records of the shell plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class,
its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The
classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout
changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back;
destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces
them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a
running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to
E5f)."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record

RECORDS: dict[str, dict[str, Any]] = {
    "app.preferences": record("ui", "edit", "window"),  # the Preferences dialog: what it saves is JJ CAD's own
    "app.profile_menu": record("ui", "read", "window", idempotent=False),
    "document.units": record("operation", "edit", "design"),
    "edit.delete": record("operation", "edit", "design"),
    "edit.undo": record("operation", "edit", "design"),
    "edit.redo": record("operation", "edit", "design"),
    "edit.repeat": record("ui", "edit", "window"),  # runs the last command again: no work of its own
    "file.new": record("operation", "destructive"),  # replaces the open design; its unsaved changes are asked about
    "file.open": record("operation", "destructive"),
    "file.save": record("operation", "external", "design", idempotent=True),
    "file.save_as": record("operation", "external", "design"),
    "help.search": record("ui", "read", "window", idempotent=False),
    "help.shortcuts": record("ui", "read", "window"),
    "view.command_line": record("ui", "read", "window", idempotent=False),  # a switch: twice is not once
    "view.layout_menu": record("ui", "read", "window", idempotent=False),
    "view.reset_layout": record("ui", "read", "window"),
    "view.show_browser": record("ui", "read", "window", idempotent=False),
    "view.show_command_panel": record("ui", "read", "window", idempotent=False),
}
