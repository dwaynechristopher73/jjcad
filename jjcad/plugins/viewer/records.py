"""The typed records of the viewer plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class,
its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The
classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout
changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back;
destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces
them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a
running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to
E5f). Item E5f gave every ``operation`` here its ``execute``: none takes values (Look At and Isolate read the
selection, as the window's do); Benchmark answers the triangle count under ``value``."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record

_VIEWS = ("back", "bottom", "front", "home", "iso", "left", "right", "top", "fit")

RECORDS: dict[str, dict[str, Any]] = {
    "select.clear": record("operation", "read"),
    "select.select": record("ui", "read", "view"),  # the pick mode of the canvas
    "select.window": record("ui", "read", "view"),
    **{f"view.{name}": record("operation", "read", "view") for name in _VIEWS},
    "view.look_at": record("operation", "read", "view"),
    "view.isolate": record("operation", "read", "view", idempotent=False),  # Isolate, then Unisolate
    "view.benchmark": record("operation", "read", "view", idempotent=False),
    "view.fps": record("ui", "read", "view", idempotent=False),
    "view.grid_settings": record("ui", "edit", "window"),  # its OK saves three preferences that Snap to grid reads
    "view.orbit": record("ui", "read", "view"),  # a drag mode of the canvas
    "view.pan": record("ui", "read", "view"),
    "view.zoom": record("ui", "read", "view"),
}


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


# every view command needs the 3D view: with none each is refused in words (needs.view); Clear selection needs nothing
_with_examples(RECORDS, {command_id: {"start": [], "params": {}} for command_id in RECORDS})
