"""The typed records of the design plugin's commands (Phase 2.5 items E3a and E5a; API 1.22): each one's parameters and
what it answers with, in the schema subset ``jjcad.core.schema`` checks."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record


def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


NAME = {
    "type": "string",
    "description": "The parameter's name: a user parameter's (letters, digits and _, not starting with a digit) or a dimension's (d1, or the name it was given).",
}
SET_PARAMS = _object(
    {
        "name": {**NAME, "description": NAME["description"] + " A user parameter is created when the design has none by the name."},
        "expression": {
            "type": "string",
            "description": 'A value or an expression over other parameters and dimensions: "40", "40 mm", "L/2 + 3 mm"; a Text parameter\'s is quoted text. Give this or value, or neither to set the comment alone.',
        },
        "value": {
            "type": "number",
            "description": "A number in millimetres for a length, degrees for an angle, as it is for No unit; the row keeps the same value written in its own unit (50.8 on an inch row reads 2 in). Give this or expression, not both.",
        },
        "unit": {
            "type": "string",
            "description": "A user parameter's own unit (mm, cm, m, in, ft, yd, mil, micron, deg, rad, grad, text, or empty for a plain number); the design's unit for a new one when left out. A dimension takes none.",
        },
        "comment": {"type": "string", "description": "The comment shown in Change Parameters; kept as it is when left out."},
    },
    ["name"],
)
SET_RESULT = _object(
    {
        "name": {"type": "string"},
        "expression": {"type": "string", "description": "The expression as the design holds it."},
        "value": {
            "type": "number",
            "description": "Its value in mm, degrees or as a plain number, by what the parameter measures; left out for a Text parameter.",
        },
        "text": {"type": "string", "description": "A Text parameter's text."},
        "unit": {"type": "string"},
    },
    ["name", "expression", "unit"],
)
RENAME_PARAMS = _object({"name": NAME, "new_name": {"type": "string", "description": "The new name (letters, digits and _, not starting with a digit)."}}, ["name", "new_name"])
DELETE_PARAMS = _object({"name": {"type": "string", "description": "The user parameter's name; one an expression or a feature reads cannot be deleted."}}, ["name"])
NAMED = _object({"name": {"type": "string"}}, ["name"])
FEATURE = {"type": "string", "description": "The feature's name, as the Browser and the timeline show it (Box1, Sketch2)."}
DELETE_FEATURE_PARAMS = _object({"name": FEATURE}, ["name"])
SUPPRESS_PARAMS = _object(
    {"name": FEATURE, "suppressed": {"type": "boolean", "default": True, "description": "True leaves it out of the build; false puts it back in."}},
    ["name"],
)
SUPPRESS_RESULT = _object({"name": {"type": "string"}, "suppressed": {"type": "boolean"}}, ["name", "suppressed"])

RECORDS: dict[str, dict[str, Any]] = {
    "parameters.set": record("operation", "edit", "design", params=SET_PARAMS, result=SET_RESULT),
    "parameters.rename": record("operation", "edit", "design", params=RENAME_PARAMS, result=SET_RESULT),
    "parameters.delete": record("operation", "edit", "design", params=DELETE_PARAMS, result=NAMED),
    "feature.delete": record("operation", "edit", "design", params=DELETE_FEATURE_PARAMS, result=NAMED),
    "feature.suppress": record("operation", "edit", "design", params=SUPPRESS_PARAMS, result=SUPPRESS_RESULT, idempotent=True),
}


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


BOX = [["solid.box", {}]]
L40 = [["parameters.set", {"name": "L", "expression": "40 mm"}]]
_with_examples(RECORDS, {
    "parameters.set": {"start": [], "params": {"name": "L", "expression": "40 mm"}},
    "parameters.rename": {"start": L40, "params": {"name": "L", "new_name": "W"}},
    "parameters.delete": {"start": L40, "params": {"name": "L"}},
    "feature.delete": {"start": BOX, "params": {"name": "Box1"}},
    "feature.suppress": {"start": BOX, "params": {"name": "Box1", "suppressed": True}},
})  # fmt: skip
