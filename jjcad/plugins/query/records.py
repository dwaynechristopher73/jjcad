"""The typed records of the query plugin's commands (Phase 2.5 items E7 and E3b; API 1.21 and 1.23): each one's
parameters and what it answers with, in the schema subset ``jjcad.core.schema`` checks. All six are of class
``read``: none changes the design, a file or the window. Lengths are millimetres, areas square millimetres, volumes
cubic millimetres."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record


def _object(properties: dict[str, Any], required: tuple[str, ...] = (), description: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}
    if description:
        out["description"] = description
    return out


def _list(items: dict[str, Any], description: str) -> dict[str, Any]:
    return {"type": "array", "items": items, "description": description}


_TEXT, _FLAG, _COUNT, _NUMBER = {"type": "string"}, {"type": "boolean"}, {"type": "integer", "minimum": 0}, {"type": "number"}
_XYZ = {"type": "array", "items": _NUMBER, "description": "x, y and z in mm."}
_PLACES = {"type": "array", "items": _TEXT}

SUMMARY_RESULT = _object(
    {
        "unit": {**_TEXT, "description": "The unit the design shows lengths in (mm, in, cm, m or ft); every answer of a query is in mm."},
        "path": {**_TEXT, "description": "The design's file, empty when it has not been saved."},
        "modified": {**_FLAG, "description": "The design has changes its file does not hold."},
        "view_only": {**_FLAG, "description": "Always false since API 1.39 (an opened STEP file is a design that saves); removed at API 2."},
        "features": _list(
            _object({"name": _TEXT, "type": _TEXT, "suppressed": _FLAG}, ("name", "type", "suppressed")),
            "The history, oldest first.",
        ),
        "bodies": _list(_object({"id": _TEXT, "created_by": _TEXT}, ("id", "created_by")), "The built bodies, each with the feature that made it."),
        "sketches": _list(
            _object(
                {
                    "name": _TEXT,
                    "status": {
                        **_TEXT,
                        "description": "The solve's status: ok, failed, degenerate or empty; suppressed or not built when the sketch has no result.",
                    },
                    "dof": {**_COUNT, "description": "Degrees of freedom left."},
                    "fully_constrained": _FLAG,
                    "entities": _COUNT,
                    "constraints": _COUNT,
                    "dimensions": _COUNT,
                    "profiles": _COUNT,
                },
                ("name", "status"),
            ),
            "The sketches in history order.",
        ),
        "parameters": _object(
            {"user": _COUNT, "model": _COUNT}, ("user", "model"), "How many user parameters and model parameters (sketch dimensions) the design holds."
        ),
    },
    ("unit", "path", "modified", "view_only", "features", "bodies", "sketches", "parameters"),
)

MEASURE_PARAMS = _object(
    {
        "handles": _list(
            {"type": "string", "format": "handle", "kinds": ["body", "face"]},
            "The bodies and faces to measure, by id (Body1, F:Box1:top); every body of the design when left out.",
        )
    }
)
MEASURE_RESULT = _object(
    {
        "items": _list(
            _object(
                {
                    "handle": _TEXT,
                    "kind": {"type": "string", "enum": ["body", "face"]},
                    "volume": {**_NUMBER, "description": "Cubic mm; a solid body's only (a face, a shell or loose faces enclose nothing)."},
                    "area": {**_NUMBER, "description": "Square mm."},
                    "box": _object({"min": _XYZ, "max": _XYZ}, ("min", "max"), "The bounding box along the design's axes, from the surfaces themselves."),
                    "centre_of_mass": {**_XYZ, "description": "The centre of the volume, or of the surface for a face; x, y and z in mm."},
                    "accuracy": _object(
                        {"volume": _NUMBER, "area": _NUMBER},
                        ("area",),
                        "The relative error the kernel estimates it reached for this one; volume only where a volume is given.",
                    ),
                },
                ("handle", "kind", "area", "box", "centre_of_mass", "accuracy"),
            ),
            "One measure for each handle, in the order given.",
        ),
        "accuracy": _object(
            {
                "relative": {**_NUMBER, "description": "The relative accuracy asked of every volume and area."},
                "box": {
                    **_NUMBER,
                    "description": "The box's tolerance in mm: exact for planes, cylinders, cones and spheres, within this for a free-form surface.",
                },
            },
            ("relative", "box"),
            "What the measures were computed to.",
        ),
    },
    ("items", "accuracy"),
)

_SNAPSHOT = {"type": "object", "format": "data", "description": "A state dump, jjcad.state/1 (its table is jjcad/core/state.py's docstring)."}
SNAPSHOT_PARAMS = _object({"model": {**_FLAG, "default": False, "description": "Also give the model part: the built bodies by id with their measures."}})
DIFF_PARAMS = _object(
    {
        "before": {**_SNAPSHOT, "description": "The earlier snapshot (jjcad.state/1)."},
        "after": {**_SNAPSHOT, "description": "The later snapshot (jjcad.state/1)."},
    },
    ("before", "after"),
)
DIFF_RESULT = _object(
    {
        "added": {**_PLACES, "description": "The places only the later snapshot holds, each named once at its top (sketch/entities/L5)."},
        "removed": {**_PLACES, "description": "The places only the earlier snapshot holds."},
        "changed": {**_PLACES, "description": "The values that differ, each by its keys joined with / (sketch/entities/L1/points/end)."},
    },
    ("added", "removed", "changed"),
)

_IDS = {"type": "array", "items": _TEXT}
_POINTS = {
    "after": {"type": "integer", "minimum": 0, "default": 0, "description": "The point to start after: a step's seq, or 0 for the design's start."},
    "upto": {"type": "integer", "minimum": 0, "description": "The point to stop at: a step's seq; the last step when left out."},
}
_POINTS_BACK = {
    "after": {"type": "integer", "minimum": 0, "description": "The point the answer starts after."},
    "upto": {"type": "integer", "minimum": 0, "description": "The point the answer stops at."},
}
HISTORY_LIST_RESULT = _object(
    {
        "steps": _list(
            {"type": "object", "format": "data", "description": "One line of the record (jjcad.journal/1; its table is jjcad/core/journal.py's docstring)."},
            "The steps between the two points, oldest first: each with its seq, when, who asked, the command, its version and values, whether it was done, the ids it changed, the undo depth after it and the error's code.",
        ),
        **_POINTS_BACK,
        "last": {"type": "integer", "minimum": 0, "description": "The seq of the design's last step; 0 when it has none."},
        "file": {**_TEXT, "description": "The record's file in JJ CAD's own folder; empty until the design has a step."},
    },
    ("steps", "after", "upto", "last", "file"),
)
HISTORY_DIFF_RESULT = _object(
    {
        "added": {**_IDS, "description": "The ids the design holds at the later point and not at the earlier one (feature:Box1, Body1, parameter:L, Sketch1/L1)."},
        "removed": {**_IDS, "description": "The ids it held at the earlier point and no longer holds."},
        "modified": {**_IDS, "description": "The ids it holds at both whose content changed."},
        "untyped": {
            "type": "array",
            "items": {"type": "integer", "minimum": 1},
            "description": "The steps in between, by seq, whose changes the record does not know (made outside execute); the answer is whole only when this is empty.",
        },
        **_POINTS_BACK,
    },
    ("added", "removed", "modified", "untyped", "after", "upto"),
)

RECORDS: dict[str, dict[str, Any]] = {
    "query.summary": record("operation", "read", "design", result=SUMMARY_RESULT),
    "query.measure": record("operation", "read", "design", params=MEASURE_PARAMS, result=MEASURE_RESULT),
    "query.snapshot": record("operation", "read", "design", params=SNAPSHOT_PARAMS, result=_SNAPSHOT),
    "query.diff": record("operation", "read", params=DIFF_PARAMS, result=DIFF_RESULT),
    "history.list": record("operation", "read", "design", params=_object(_POINTS), result=HISTORY_LIST_RESULT),
    "history.diff": record("operation", "read", "design", params=_object(_POINTS), result=HISTORY_DIFF_RESULT),
}


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


BOX = [["solid.box", {}]]
_with_examples(RECORDS, {
    "query.summary": {"start": BOX, "params": {}},
    "query.snapshot": {"start": BOX, "params": {}},
    "query.measure": {"start": BOX, "params": {"handles": ["Body1"]}},
    "query.diff": {"start": [], "params": {"before": {"schema": "jjcad.state/1"}, "after": {"schema": "jjcad.state/1"}}},
    "history.list": {"start": BOX, "params": {}},
    "history.diff": {"start": BOX, "params": {}},
})  # fmt: skip
