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
from jjcad.core.preferences import RECOVERY_RANGE_MIN, TOOLTIP_DELAY_RANGE_S
from jjcad.core.sketch import grid

_TEXT = {"type": "string"}
_FLAG = {"type": "boolean"}
UNIT_NAMES = ["cm", "mm", "m", "in", "ft"]  # Change Active Units' Unit Type list (Fusion's, chunk 6b item N26)


def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


PATH = {"type": "string", "format": "path"}
OPEN_PARAMS = _object({"path": {**PATH, "description": "The file to open: a .jjcad design, or a .step or .stp file, which opens as a new design holding the file's bodies."}}, ["path"])
OPEN_RESULT = _object(
    {
        "path": _TEXT,
        "view_only": {**_FLAG, "description": "Always false since API 1.39 (an opened STEP file is a design that saves); removed at API 2."},
        "unit": {**_TEXT, "description": "The design's unit."},
        "message": {**_TEXT, "description": "What opening changed, in words (an expression naming a missing dimension), or empty."},
    },
    ["path", "view_only", "unit", "message"],
)
SAVE_AS_PARAMS = _object(
    {"path": {**PATH, "description": "Where to write the design; .jjcad is put in place of any other suffix. A file already there that is not this design's own is asked about first."}},
    ["path"],
)
SAVED = _object(
    {
        "path": {**_TEXT, "description": "The file written."},
        "problem": {**_TEXT, "description": "Why the file's previous version could not be kept in JJ CAD's own folder (the design was saved), or empty."},
    },
    ["path", "problem"],
)
UNITS_PARAMS = _object(
    {
        "unit": {"type": "string", "enum": UNIT_NAMES, "description": "The unit every length in the design is shown in and a plain number is read in: cm, mm, m, in or ft."},
        "set_default": {**_FLAG, "default": False, "description": "Also start every new design in this unit (Set as Default)."},
    },
    ["unit"],
)
UNITS_RESULT = _object(
    {
        "unit": _TEXT,
        "default": {**_TEXT, "description": "The unit new designs start in."},
        "problem": {**_TEXT, "description": "Why the new default was not written to preferences.json (it holds for this run), or empty."},
    },
    ["unit", "default", "problem"],
)
MOVED = _object({"label": {**_TEXT, "description": "The step taken back or done again."}}, ["label"])
DELETE_PARAMS = _object(
    {
        "items": {
            "type": "array",
            "items": {"type": "string", "format": "handle", "kinds": ["entity", "constraint", "dimension"]},
            "description": "What to delete in the sketch being edited, by id: entities (with their constraints and dimensions), constraint badges and dimensions; an end or centre (L1.end), a profile or the sketch origin cannot go on its own and is refused.",
        }
    },
    ["items"],
)
DELETE_RESULT = _object(
    {
        "sketch": _TEXT,
        "removed": {"type": "array", "items": _TEXT, "description": "Every entity, constraint and dimension taken away, by id."},
        "message": {**_TEXT, "description": "What the sketch says after the edit: the dependents of what went, by name."},
    },
    ["sketch", "removed", "message"],
)
PREFERENCES_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "auto_look_at_sketch": {"type": "boolean", "description": "Face the plane on entering a sketch and put the camera back on Finish Sketch (the Sketch Palette's Auto look at sketch)."},
        "edit_dimension_when_created": {"type": "boolean", "description": "Open the value box as soon as a dimension is placed (the Sketch Palette's Edit dimension when created)."},
        "show_command_line": {"type": "boolean", "description": "Show the command line strip at the next start (View > Command line)."},
        "grid_mode": {"type": "string", "enum": [grid.ADAPTIVE, grid.FIXED], "description": "Grid Settings: adaptive (the spacing follows the zoom) or fixed."},
        "grid_major_mm": {"type": "number", "minimum": grid.MAJOR_RANGE_MM[0], "maximum": grid.MAJOR_RANGE_MM[1], "description": "Grid Settings: a fixed grid's major spacing, in millimetres."},
        "grid_subdivisions": {"type": "integer", "minimum": grid.SUBDIVISIONS_RANGE[0], "maximum": grid.SUBDIVISIONS_RANGE[1], "description": "Grid Settings: a fixed grid's subdivisions between major lines."},
        "default_design_unit": {"type": "string", "enum": UNIT_NAMES, "description": "The unit a new design starts in (Preferences > Default Units > Design)."},
        "show_tooltips": {"type": "boolean", "description": "Show tooltips: a command's card when the pointer rests on its control (Preferences > General > Show Tooltips)."},
        "tooltip_delay_s": {"type": "number", "minimum": TOOLTIP_DELAY_RANGE_S[0], "maximum": TOOLTIP_DELAY_RANGE_S[1], "description": f"Seconds the pointer rests before the card's first stage shows, {TOOLTIP_DELAY_RANGE_S[0]:g} to {TOOLTIP_DELAY_RANGE_S[1]:g}."},
        "show_second_level_tooltips": {"type": "boolean", "description": "Show the card's second stage: when to use the command and its Learn more link (Preferences > General > Show second-level Tooltips)."},
        "second_level_tooltip_delay_s": {"type": "number", "minimum": TOOLTIP_DELAY_RANGE_S[0], "maximum": TOOLTIP_DELAY_RANGE_S[1], "description": f"Seconds after the first stage before the second shows, {TOOLTIP_DELAY_RANGE_S[0]:g} to {TOOLTIP_DELAY_RANGE_S[1]:g}."},
        "recovery_minutes": {"type": "integer", "minimum": RECOVERY_RANGE_MIN[0], "maximum": RECOVERY_RANGE_MIN[1], "description": f"Minutes between recovery copies of unsaved work, {RECOVERY_RANGE_MIN[0]} to {RECOVERY_RANGE_MIN[1]} (Preferences > General > Automatic recovery backup interval)."},
    },
    "required": [],
    "additionalProperties": False,
}  # fmt: skip
PREFERENCES_RESULT = _object(
    {
        "values": {"type": "object", "format": "data", "description": "Each preference given, as it now stands."},
        "problem": {**_TEXT, "description": "Why preferences.json was not written (the values hold for this run), or empty."},
    },
    ["values", "problem"],
)

JOB = _object(
    {
        "id": {**_TEXT, "description": "The job's id (job1, job2, ...), for jobs.cancel."},
        "kind": {**_TEXT, "description": "What the job does: import.step is a STEP file's read."},
        "state": {"type": "string", "enum": ["running", "done", "failed", "cancelled"]},
        "progress": {"type": "number", "minimum": 0, "maximum": 1, "description": "How far through its present stage, 0 to 1; left out where the stage gives no figure."},
        "message": {**_TEXT, "description": "The stage the worker is at, in words; empty until it has said one."},
        "seconds": {"type": "number", "minimum": 0, "description": "How long the job has run, or ran."},
        "error": {"type": "object", "format": "data", "description": "The error object of a job that failed or was cancelled."},
    },
    ["id", "kind", "state", "message", "seconds"],
)
JOBS_LIST_RESULT = _object({"jobs": {"type": "array", "items": JOB, "description": "The session's jobs, oldest first: the running ones and the last fifty that ended."}}, ["jobs"])
JOBS_CANCEL_PARAMS = _object({"job": {**_TEXT, "description": "The id of the job to stop (jobs.list names them); every running job when left out."}}, [])
JOBS_CANCEL_RESULT = _object({"cancelled": {"type": "array", "items": _TEXT, "description": "The ids of the jobs told to stop; each ends as cancelled within a second (one whose work had just finished ends as done)."}}, ["cancelled"])

RECOVERY_COPY = _object(
    {
        "copy": {**_TEXT, "description": "The copy's id, for recovery.open and recovery.delete."},
        "name": {**_TEXT, "description": "The design's name."},
        "path": {**_TEXT, "description": "The design's own file; empty when it was never saved to one."},
        "at": {**_TEXT, "description": "When the copy was written: local time with its offset."},
        "problem": {**_TEXT, "description": "Why the copy does not read, or empty."},
    },
    ["copy", "name", "path", "at", "problem"],
)
RECOVERY_LIST_RESULT = _object({"copies": {"type": "array", "items": RECOVERY_COPY, "description": "The recovery copies no running JJ CAD holds, the newest first."}}, ["copies"])
RECOVERY_PARAMS = _object({"copy": {**_TEXT, "description": "The copy's id (recovery.list names them)."}}, ["copy"])
RECOVERY_OPEN_RESULT = _object(
    {
        "path": {**_TEXT, "description": "The file a Save writes: the design's own; empty when it never had one."},
        "unit": {**_TEXT, "description": "The design's unit."},
        "message": {**_TEXT, "description": "What opening changed, in words, or empty."},
    },
    ["path", "unit", "message"],
)
RECOVERY_DELETE_RESULT = _object({"copy": {**_TEXT, "description": "The copy taken away."}, "name": {**_TEXT, "description": "The design it was a copy of."}}, ["copy", "name"])

RECORDS: dict[str, dict[str, Any]] = {
    "app.preferences": record("ui", "edit", "window"),  # the Preferences dialog: what it saves is JJ CAD's own
    # item E5e: what the palette, Grid Settings and the Preferences dialog set; JJ CAD's own, no design needed
    "app.preferences.set": record("operation", "edit", params=PREFERENCES_PARAMS, result=PREFERENCES_RESULT),
    "app.profile_menu": record("ui", "read", "window", idempotent=False),
    "document.units": record("operation", "edit", "design", params=UNITS_PARAMS, result=UNITS_RESULT),
    # item E5d: the sketch's selection is its collector; outside a sketch it waits for bodies (Phase 4)
    "edit.delete": record("operation", "edit", "design", params=DELETE_PARAMS, result=DELETE_RESULT, collects="selection"),
    "edit.undo": record("operation", "edit", "design", result=MOVED),
    "edit.redo": record("operation", "edit", "design", result=MOVED),
    "edit.repeat": record("ui", "edit", "window"),  # runs the last command again: no work of its own
    # replaces the open design; its unsaved changes are asked about
    "file.new": record("operation", "destructive", result=_object({"unit": {**_TEXT, "description": "The new design's unit."}}, ["unit"])),
    "file.open": record("operation", "destructive", params=OPEN_PARAMS, result=OPEN_RESULT, collects="window"),
    "file.save": record("operation", "external", "design", idempotent=True, result=SAVED, collects="window"),
    "file.save_as": record("operation", "external", "design", params=SAVE_AS_PARAMS, result=SAVED, collects="window"),
    "file.recover": record("ui", "read", "window"),  # item E13: the list; what it opens and deletes is the three below
    # with no window nobody is there to choose what to recover or lose: a copy is a design file, so File > Open reads it
    "recovery.list": record("operation", "read", result=RECOVERY_LIST_RESULT),
    "recovery.open": record("operation", "destructive", "window", params=RECOVERY_PARAMS, result=RECOVERY_OPEN_RESULT),
    "recovery.delete": record("operation", "destructive", "window", params=RECOVERY_PARAMS, result=RECOVERY_DELETE_RESULT),
    # item E11: a job's work is not the design's until it has ended, so stopping one changes nothing the design,
    # a file or the window holds: both are of class read
    "jobs.cancel": record("operation", "read", idempotent=True, params=JOBS_CANCEL_PARAMS, result=JOBS_CANCEL_RESULT),
    "jobs.list": record("operation", "read", result=JOBS_LIST_RESULT),
    "help.search": record("ui", "read", "window", idempotent=False),
    "help.shortcuts": record("ui", "read", "window"),
    "view.command_line": record("ui", "read", "window", idempotent=False),  # a switch: twice is not once
    "view.layout_menu": record("ui", "read", "window", idempotent=False),
    "view.reset_layout": record("ui", "read", "window"),
    "view.show_browser": record("ui", "read", "window", idempotent=False),
    "view.show_command_panel": record("ui", "read", "window", idempotent=False),
}


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


BOX = [["solid.box", {}]]
SAVED = [*BOX, ["file.save_as", {"path": "{tmp}/example.jjcad"}]]
_with_examples(RECORDS, {
    **{command_id: {"start": [], "params": {}} for command_id, row in RECORDS.items() if row.get("kind") == "ui"},
    "app.preferences.set": {"start": [], "params": {"grid_mode": "adaptive"}},
    "document.units": {"start": [], "params": {"unit": "in"}},
    "edit.delete": {"start": [["sketch.create", {"plane": "XY"}], ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}]], "params": {"items": ["L1"]}},
    "edit.undo": {"start": BOX, "params": {}},
    "edit.redo": {"start": [*BOX, ["edit.undo", {}]], "params": {}},
    "file.new": {"start": [], "params": {}},
    "jobs.cancel": {"start": [], "params": {}},
    "jobs.list": {"start": [], "params": {}},
    "file.open": {"start": SAVED, "params": {"path": "{tmp}/example.jjcad"}},
    "file.save": {"start": SAVED, "params": {}},
    "file.save_as": {"start": BOX, "params": {"path": "{tmp}/example.jjcad"}},
    "recovery.list": {"start": [], "params": {}},
    "recovery.open": {"start": [], "params": {"copy": "20261124-120400-1234-1-1"}},
    "recovery.delete": {"start": [], "params": {"copy": "20261124-120400-1234-1-1"}},
})  # fmt: skip
