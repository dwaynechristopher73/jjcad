"""The typed records of the solid plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class,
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
    "solid.box": record("operation", "edit", "design"),
    "solid.fillet": record("operation", "edit", "design"),
}
