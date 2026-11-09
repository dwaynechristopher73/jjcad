"""The state dump: what the app holds, as one versioned JSON document (Phase 2 chunk 6 item T1).

``state_dump(session)`` assembles what the core already keeps (the document, the undo stack, the selections, the
open sketch's model and solve report) keyed by today's stable IDs, with no Qt (architecture rule 1) and no new model
code. Tests call it; the hands-on scripts and the explore pass read it from the file ``JJCAD_STATE_DUMP`` names,
which ``jjcad/ui/state_writer.py`` keeps current. ``jjcad.api.state_dump`` is the same call with the API version
filled in (API 1.11). The spec is ``docs/specs/phase-2-chunk-6.md``, T1.

Lengths are millimetres always (the model's unit); ``document.display_unit`` says how the screen shows them. Floats
are rounded to nine decimals and ``dumps`` sorts the keys, so two dumps of the same state are byte for byte the same.

The schema, ``jjcad.state/1`` (``tests/unit/test_state_dump.py`` keeps this table and the dump in step):

| Key | Holds |
|---|---|
| ``schema`` | ``"jjcad.state/1"`` |
| ``app`` | ``version`` (the app's), ``api`` (the plugin API's; empty from the core call) |
| ``document`` | ``path``, ``modified``, ``display_unit``, ``file_schema``, ``view_only``, ``features``, ``parameters`` (the user parameters), ``model_parameters`` (the sketch dimensions ``d1``...) |
| ``document.features`` | each: ``name``, ``type``, ``suppressed`` |
| ``document.parameters`` | each: ``name``, ``expression``, ``value``, ``unit``, ``comment`` |
| ``document.model_parameters`` | each: ``id``, ``name``, ``expression``, ``value``, ``unit``, ``driven``, ``feature``, ``comment``; a driven one's ``value`` as the last regeneration measured it (``parameters.as_measured``, item F13) |
| ``mode`` | ``"model"`` or ``"sketch"`` |
| ``selection`` | the 3D selection by stable name (``F:Box1:top``) |
| ``undo`` | ``depth``, ``redo_depth``, ``labels`` and ``redo_labels`` (oldest first) |
| ``sketch`` | ``null`` outside a sketch; else ``name``, ``plane``, ``tool`` (the running tool's command, or ``null``), ``entities``, ``constraints``, ``dimensions``, ``solve``, ``selection``, ``message``, ``profiles`` |
| ``sketch.entities`` | by ID (``L1``, ``C2``): ``type``, ``linetype``, ``points`` (each role's point in mm), ``params`` (the entity's ``to_dict``) |
| ``sketch.constraints`` | by ID: ``type``, ``refs``, ``params`` |
| ``sketch.dimensions`` | by ID: ``type``, ``refs``, ``value``, ``expression``, ``driven``, ``name`` (empty unless renamed), ``unit``, ``parameter`` (what expressions call it) |
| ``sketch.solve`` | ``status``, ``dof``, ``fully_constrained``, ``conflicting``, ``redundant``, ``partially_redundant``, ``degenerate``, ``constrained`` (per entity), ``probe_complete``, ``label`` (the status bar's text) |
| ``sketch.selection`` | entity IDs, point references (``L1.end``) and constraint IDs |
| ``sketch.message`` | the sketch's last plain-English message |
| ``sketch.profiles`` | how many profiles (closed regions) the sketch has, shown or not (Show Profile off) |

``revision(session)`` is the cheap key the writer compares every 100 ms: values only (never ``id()`` of objects,
which Python may reuse once an object is freed), and it changes whenever the dump would between two reads, save three
cases: an undo followed by a command of the same label (a Drag after a Drag) leaves the label lists as they were; a
command pushed onto a full undo stack (200 commands) drops the oldest label, so the lists stay the same when all 200
labels and the new one are alike and nothing was undone (a push empties the redo list); and a file reopened at its own
path after it changed on disk keeps the path, the counts and the empty lists. So the writer adds its count of the session's ``history`` and ``document`` events to the key.
"""

from __future__ import annotations

import json
from typing import Any

import jjcad
from jjcad.core import fileformat
from jjcad.core.parameters import as_measured

STATE_SCHEMA = "jjcad.state/1"
DIGITS = 9


def _plain(value: Any) -> Any:
    """JSON-ready: tuples as lists, floats rounded to nine decimals (no negative zero), dict keys as strings."""
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        return round(value, DIGITS) + 0.0
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return str(value)


def _document(session: Any) -> dict[str, Any]:
    document = session.document
    return {
        "path": document.path,
        "modified": bool(session.dirty),
        "display_unit": document.display_unit.value,
        "file_schema": fileformat.SCHEMA_VERSION,
        "view_only": bool(document.view_only),
        "features": [{"name": f.name, "type": type(f).type_name, "suppressed": bool(f.suppressed)} for f in document.features],
        "parameters": [{"name": name, "expression": r["expr"], "value": r["value"], "unit": r["unit"], "comment": r["comment"]}
                       for name, r in document.parameters.items()],
        "model_parameters": [{"id": m.id or m.name, "name": m.name, "expression": m.expr, "value": m.value, "unit": m.unit, "driven": m.driven,
                              "feature": m.feature, "comment": m.comment} for m in as_measured(document.model_parameters(), document.sketches)],
    }


def _undo(session: Any) -> dict[str, Any]:
    labels, redo_labels = session.undo.labels()
    return {"depth": len(labels), "redo_depth": len(redo_labels), "labels": labels, "redo_labels": redo_labels}


def _sketch(editor: Any) -> dict[str, Any]:
    sketch, report = editor.sketch, editor.report
    entities = {e.id: {"type": e.type, "linetype": e.linetype, "points": {role: list(p) for role, p in e.points().items()}, "params": e.to_dict()}
                for e in sketch.entities.values()}
    constraints = {c.id: {"type": c.type, "refs": list(c.refs), "params": dict(c.params)} for c in sketch.constraints.values()}
    dimensions = {d.id: {"type": d.type, "refs": list(d.refs), "value": d.value, "expression": d.expr or repr(_plain(float(d.value))), "driven": d.driven,
                         "name": d.name, "unit": d.unit, "parameter": d.parameter_name} for d in sketch.dimensions.values()}
    solve = {
        "status": report.status, "dof": report.dof, "fully_constrained": report.fully_constrained,
        "conflicting": list(report.conflicting), "redundant": list(report.redundant), "partially_redundant": list(report.partially_redundant),
        "degenerate": list(report.degenerate), "constrained": dict(report.constrained), "probe_complete": report.probe_complete, "label": editor.label(),
    }
    return {
        "name": editor.name, "plane": dict(sketch.plane), "tool": (editor.tool_id or None) if editor.tool is not None else None,
        "entities": entities, "constraints": constraints, "dimensions": dimensions, "solve": solve, "selection": list(editor.selection),
        "message": editor.message, "profiles": len(_regions(editor)),
    }


def _regions(editor: Any) -> list:
    """The sketch's profiles from its regenerated result, which the editor's own list is not while Show Profile is off."""
    result = editor.session.document.sketches.get(editor.name)
    return list(result.regions) if result is not None else list(editor.regions)


def _report_key(report: Any) -> tuple:
    return (report.status, report.dof, tuple(report.conflicting), tuple(report.redundant), tuple(report.partially_redundant),
            tuple(report.degenerate), tuple(sorted(report.constrained.items())), report.probe_complete)


def revision(session: Any) -> tuple:
    """What changes whenever the dump would: cheap to read, compared by the writer every interval."""
    document = session.document
    editor = session.active_sketch if session.mode == "sketch" else None
    sketch = None
    if editor is not None:
        model = editor.sketch
        sketch = (editor.name, _report_key(editor.report), len(model.entities), len(model.constraints), len(model.dimensions), editor.message,
                  editor.tool_id if editor.tool is not None else None, tuple(editor.selection), len(_regions(editor)))
    labels, redo_labels = session.undo.labels()
    return (document.path, document.view_only, session.dirty, document.display_unit, len(document.features),
            len(document.parameters), tuple(labels), tuple(redo_labels), session.mode, tuple(session.selection), sketch)


def state_dump(session: Any, api_version: str = "") -> dict[str, Any]:
    """The session's state as the schema above describes it (``jjcad.api.state_dump`` passes the API version)."""
    editor = session.active_sketch if session.mode == "sketch" else None
    state = {
        "schema": STATE_SCHEMA,
        "app": {"version": jjcad.__version__, "api": api_version},
        "document": _document(session),
        "mode": session.mode or "model",
        "selection": list(session.selection),
        "undo": _undo(session),
        "sketch": _sketch(editor) if editor is not None else None,
    }
    return _plain(state)


def dumps(state: dict[str, Any]) -> str:
    """The dump as text: keys sorted, so the same state gives the same bytes; compact, because indenting took two
    thirds of the time on spike J's 10 x 10 pattern (5.1 of 7.6 ms; compact, about 1 ms)."""
    return json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
