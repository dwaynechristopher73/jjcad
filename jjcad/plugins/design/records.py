"""The typed records of the design plugin's commands (Phase 2.5 item E3a; API 1.22): each one's parameters and what
it answers with, in the schema subset ``jjcad.core.schema`` checks."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record

SET_PARAMS = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "description": "The user parameter's name (letters, digits and _, not starting with a digit); created when the design has none by it.",
        },
        "expression": {
            "type": "string",
            "description": 'A value or an expression over other parameters and dimensions: "40", "40 mm", "L/2 + 3 mm"; a Text parameter\'s is quoted text.',
        },
        "unit": {
            "type": "string",
            "description": "The parameter's own unit (mm, cm, m, in, ft, yd, mil, micron, deg, rad, grad, text, or empty for a plain number); the design's unit for a new one when left out.",
        },
        "comment": {"type": "string", "description": "The comment shown in Change Parameters; kept as it is when left out."},
    },
    "required": ["name", "expression"],
    "additionalProperties": False,
}
SET_RESULT = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "expression": {"type": "string", "description": "The expression as the design holds it."},
        "value": {
            "type": "number",
            "description": "Its value in mm, degrees or as a plain number, by what the parameter measures; left out for a Text parameter.",
        },
        "text": {"type": "string", "description": "A Text parameter's text."},
        "unit": {"type": "string"},
    },
    "required": ["name", "expression", "unit"],
    "additionalProperties": False,
}

RECORDS: dict[str, dict[str, Any]] = {
    "parameters.set": record("operation", "edit", "design", params=SET_PARAMS, result=SET_RESULT),
}
