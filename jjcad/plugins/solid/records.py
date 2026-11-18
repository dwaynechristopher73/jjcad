"""The typed records of the solid plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class,
its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The
classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout
changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back;
destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces
them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a
running tool. Item E3a gave both commands their ``execute`` and the parameter schemas below. A length is a number in
mm or an expression string (``jjcad.core.values``); the name of a user parameter keeps the feature linked to it.

Box's sizes have defaults (the Phase 0 box, 40 x 20 x 10 mm) so that the command runs from a button, a key or the
command search, which give it no values; Phase 4 gives Box its dialog and manipulators, as Fusion's Box has."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record


def _length(what: str, default: float | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"type": "number", "format": "length", "description": f"{what}, in mm or an expression (40, \"40 mm\", \"L/2\"); more than 0."}
    if default is not None:
        out["default"] = default
    return out


def _made(description: str) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "feature": {"type": "string", "description": "The name of the feature added to the history."},
            "bodies": {"type": "array", "items": {"type": "string"}, "description": description},
        },
        "required": ["feature", "bodies"],
        "additionalProperties": False,
    }


BOX_PARAMS = {
    "type": "object",
    "properties": {
        "length": _length("The size along X", 40.0),
        "width": _length("The size along Y", 20.0),
        "height": _length("The size along Z", 10.0),
    },
    "additionalProperties": False,
}
FILLET_PARAMS = {
    "type": "object",
    "properties": {
        "body": {"type": "string", "format": "handle", "kinds": ["body"], "description": "The body whose edges are rounded, by id (Body1)."},
        "edges": {
            "type": "array",
            "items": {"type": "string", "format": "handle", "kinds": ["edge"]},
            "description": "The edges to round, by id (E:Box1:front|Box1:top); at least one.",
        },
        "radius": _length("The fillet's radius"),
    },
    "required": ["body", "edges", "radius"],
    "additionalProperties": False,
}

RECORDS: dict[str, dict[str, Any]] = {
    "solid.box": record("operation", "edit", "design", params=BOX_PARAMS, result=_made("The ids of the bodies the feature made.")),
    "solid.fillet": record("operation", "edit", "design", params=FILLET_PARAMS, result=_made("The ids of the bodies the feature changed.")),
}


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


BOX = [["solid.box", {}]]
_with_examples(RECORDS, {
    "solid.box": {"start": [], "params": {"length": 30, "width": 20, "height": 10}},
    "solid.fillet": {"start": BOX, "params": {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 1}},
})  # fmt: skip
