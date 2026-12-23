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

Only when asked for (``state_dump(session, model=True)``, the command ``query.snapshot`` with ``model``; item E7) the
dump also holds ``model``: ``bodies`` by id, each with ``created_by``, ``volume``, ``area``, ``centre_of_mass``, ``box``
(``min``, ``max``) and its counts of ``faces``, ``edges`` and ``vertices``. The dump the writer keeps never has it.

``diff(before, after)`` names the places two dumps differ at (item E7).

``revision(session)`` is the cheap key the writer compares every 100 ms: values only (never ``id()`` of objects,
which Python may reuse once an object is freed), and it changes whenever the dump would between two reads, save three
cases: an undo followed by a command of the same label (a Drag after a Drag) leaves the label lists as they were; a
command pushed onto a full undo stack (200 commands) drops the oldest label, so the lists stay the same when all 200
labels and the new one are alike and nothing was undone (a push empties the redo list); and a file reopened at its own
path after it changed on disk keeps the path, the counts and the empty lists. So the writer adds its count of the session's ``history`` and ``document`` events to the key.
"""

from __future__ import annotations

import hashlib
import heapq
import json
import marshal
import weakref
from typing import Any, NamedTuple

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
        "view_only": False,  # no design is view only since item E19 (an opened STEP model is a design); the key stays until API 2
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
    return (document.path, document.source, session.dirty, document.display_unit, len(document.features),
            len(document.parameters), tuple(labels), tuple(redo_labels), session.mode, tuple(session.selection), sketch)


def _model(session: Any) -> dict[str, Any]:
    """The built bodies by id, each with the feature that made it, its measure and how many faces, edges and
    vertices it has (the ``model`` part, item E7)."""
    from jjcad.kernel import measure, topo

    bodies = {}
    for body in session.document.bodies.values():
        m = measure.measure(body.shape)
        bodies[body.id] = {
            "created_by": body.created_by, "volume": m.volume, "area": m.area, "centre_of_mass": m.centre, "box": {"min": m.box_min, "max": m.box_max},
            "faces": len(topo.sub_shapes(body.shape, "face")), "edges": len(topo.sub_shapes(body.shape, "edge")),
            "vertices": len(topo.sub_shapes(body.shape, "vertex")),
        }
    return {"bodies": bodies}


def state_dump(session: Any, api_version: str = "", model: bool = False) -> dict[str, Any]:
    """The session's state as the schema above describes it (``jjcad.api.state_dump`` passes the API version). With
    ``model`` the dump also holds the ``model`` part; without it the dump is, byte for byte, what it was before the
    part existed, so no saved state moves."""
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
    if model:
        state["model"] = _model(session)
    return _plain(state)


class Keys(dict[str, str]):
    """``entity_keys`` as a transaction holds them: what a large sketch's members hold stands apart, under the
    feature's name (``large``), the very reading of the last time where the sketch's lists are the ones it read (item
    E28), so two readings of it are told alike without a look inside."""

    def __init__(self) -> None:
        super().__init__()
        self.large: dict[str, _Reading] = {}


def entity_keys(document: Any) -> dict[str, str]:
    """``read_keys`` as one plain map, a large sketch's members among the others."""
    read = read_keys(document)
    keys = dict(read)
    for reading in read.large.values():
        keys.update(reading.found)
    return keys


def read_keys(document: Any) -> Keys:
    """Every id the design holds, each with a text that changes when what it names does (item E3a): a feature
    (``feature:Box1``) by its saved form, a user parameter (``parameter:L``) by its record, a body (``Body1``) by the
    feature that made it and its shape's fingerprint (its counts of faces, edges and vertices, its box and where its
    corners are: ``jjcad.kernel.measure.fingerprint``, which integrates nothing, since this runs twice for every edit
    command), and what a sketch holds by the sketch's name and its own id (``Sketch1/L1``, ``Sketch1/K2``,
    ``Sketch1/d3``) by its saved form. ``changed_ids`` compares two of these."""
    from jjcad.core.sketch.passes import walked
    from jjcad.kernel import measure

    keys = Keys()
    for feature in document.features:
        saved = feature.serialize()
        params = saved.get("params", {})
        tables = {t: params[t] for t in MEMBER_TABLES if isinstance(params, dict) and isinstance(params.get(t), list)}
        if MEMBER_KEYS and tables and _member_keys(feature, saved, params, tables, keys):
            continue
        keys[f"feature:{feature.name}"] = json.dumps(_plain(saved), sort_keys=True)
        made = 0
        for table in MEMBER_TABLES:
            for member in tables.get(table, []):
                made += 1
                if isinstance(member, dict) and isinstance(member.get("id"), str):
                    keys[f"{feature.name}/{member['id']}"] = json.dumps(_plain(member), sort_keys=True)
        walked("entity_keys", made)
        walked("entity_keys_read", made)  # the whole form reads every member it writes
    for name, record in document.parameters.items():
        keys[f"parameter:{name}"] = json.dumps(_plain(dict(record)), sort_keys=True)
    for body in document.bodies.values():
        keys[body.id] = json.dumps(_plain([body.created_by, measure.fingerprint(body.shape)]))
    return keys


MEMBER_TABLES = ("entities", "constraints", "dimensions")
# Item E14c (decision 533): a sketch's members keep the text of their saved form while that form stands, so the two
# readings every edit command makes write only the members it touched (twice 0.33 s beside an 8,000-segment import,
# S230 (5) (a)). False writes every member's text at every reading, the form this one is proved equal to
# (tests/unit/sketch/test_edits_beside_an_import.py).
MEMBER_KEYS = True
# feature -> {(table, id): (the member's saved form as marshal wrote it, its text)}; a feature that goes takes its own
_member_texts: weakref.WeakKeyDictionary[Any, dict[tuple[str, str], tuple[bytes, str]]] = weakref.WeakKeyDictionary()
# Item E28: a sketch of this many members or more is not read again while its lists are the very ones last read. A
# feature's params are never changed in place (an undo step shares them: ``SketchFeature``), so a changed member means a
# new list. Every command anywhere in a design read all the members of each of its sketches twice: at 55,929 curves the
# insert's own command stood 0.84 s in it.
LARGE_TABLES = 5_000


Changes = tuple[list[str], list[str], list[str]]  # the ids added, removed and modified, each sorted


class _Reading(NamedTuple):
    """One reading of a large sketch's members (``read_keys``)."""

    name: str  # the feature's, which its members' keys begin with
    tables: dict[str, list]  # the lists read, kept, so none of them can be another list in the same place
    found: dict[str, str]  # each member's key and text
    ids: list[str]  # the keys sorted
    digest: str
    apart: list[tuple[_Reading, Changes]]  # the one reading this was last told apart from, and how (``_told_apart``)


# feature -> its last two readings, so a large edit undone and done again is read once (the insert into an open sketch)
_readings: weakref.WeakKeyDictionary[Any, list[_Reading]] = weakref.WeakKeyDictionary()


def _sorted_ids(ids: list[str]) -> list[str]:
    """``ids`` sorted in short steps, so a job's thread that sorts some hundred thousand holds Python's lock for none
    of them long."""
    runs = [sorted(ids[start : start + 10_000]) for start in range(0, len(ids), 10_000)]
    return runs[0] if len(runs) == 1 else list(heapq.merge(*runs))


def _read_beforehand(feature: Any) -> _Reading | None:
    keys = Keys()
    saved = feature.serialize()
    params = saved.get("params", {})
    _member_keys(feature, saved, params, {t: params[t] for t in MEMBER_TABLES if isinstance(params.get(t), list)}, keys)
    return keys.large.get(feature.name)


def prepare(feature: Any, replacing: Any = None) -> None:
    """A new feature's members read beforehand, on any thread (a large insert's, item E28), so the command that adds it
    reads nothing of them on the window's. ``replacing``: the feature of the same name that is to hold them (an insert into
    the open sketch), itself read where no command has read it yet, and what the edit changes told beforehand too."""
    now = _read_beforehand(feature)
    was = _read_beforehand(replacing) if replacing is not None else None
    if was is not None and now is not None:
        _told_apart(was, now)


def _told_apart(was: _Reading, now: _Reading) -> Changes:
    """What changed from one reading of a large sketch to another, worked out once for the two whichever comes first (an
    edit, its undo, its redo): kept with the later made, which holds the earlier, and that one lets go what it held."""
    from jjcad.core.sketch.passes import walked

    if now.apart and now.apart[0][0] is was:
        return now.apart[0][1]
    if was.apart and was.apart[0][0] is now:
        added, removed, modified = was.apart[0][1]
        return removed, added, modified
    walked("members_compared", len(was.ids) + len(now.ids))
    told = (
        [key for key in now.ids if key not in was.found],
        [key for key in was.ids if key not in now.found],
        [key for key in now.ids if key in was.found and was.found[key] != now.found[key]],
    )
    was.apart.clear()
    now.apart[:] = [(was, told)]
    return told


def hand_over(made: Any, feature: Any) -> None:
    """What ``prepare`` read of ``made`` taken as a reading of ``feature``, of the same name, which is about to hold the
    same lists (``SketchEditor.take_built``), beside the one of the lists it holds now, which the edit's undo puts back (not
    the last made: after an undo that is the undone edit's)."""
    own = _readings.get(feature, [])
    now = [whole for whole in own if all(feature.params.get(table) is held for table, held in whole.tables.items())]
    _readings[feature] = [*_readings.get(made, [])[:1], *(now or own)[:1]]


def _member_keys(feature: Any, saved: dict[str, Any], params: dict[str, Any], tables: dict[str, list], keys: Keys) -> bool:
    """``entity_keys`` for one feature whose params hold member tables, each member's text kept while its saved form
    is the one the text was written from: the same bytes under ``marshal``, which tells 1 from 1.0 and from True as the
    text does (``==`` does not). The feature's own key is its saved form without the tables, then a digest of the
    members' texts in their order, so it changes when any member, or their order, does. False (nothing written) where a
    member cannot be read this way; the caller writes the whole form."""
    from jjcad.core.sketch.passes import walked

    try:
        kept = _member_texts.get(feature, {})
    except TypeError:  # a feature that cannot be weakly referenced
        return False
    rest = {**saved, "params": {key: value for key, value in params.items() if key not in tables}}
    for whole in _readings.get(feature, ()):
        if whole.name == feature.name and whole.tables.keys() == tables.keys() and all(whole.tables[t] is tables[t] for t in tables):
            keys[f"feature:{feature.name}"] = json.dumps(_plain(rest), sort_keys=True) + "+" + whole.digest
            keys.large[feature.name] = whole
            return True
    now: dict[tuple[str, str], tuple[bytes, str]] = {}
    found: dict[str, str] = {}
    digest = hashlib.blake2b(digest_size=20)
    made = 0
    for table, members in tables.items():
        digest.update(f"\x00{table}\x00".encode())
        for member in members:
            named = isinstance(member, dict) and isinstance(member.get("id"), str)
            text, form = None, b""
            if named:
                try:
                    form = marshal.dumps(member, 2)  # version 2 writes no object references, which follow reference counts
                except ValueError:  # a value marshal does not write: this feature is read whole
                    return False
                hit = kept.get((table, member["id"]))
                if hit is not None and hit[0] == form:
                    text = hit[1]
            if text is None:
                text = json.dumps(_plain(member), sort_keys=True)
                made += 1
            if named:
                now[(table, member["id"])] = (form, text)
                found[f"{feature.name}/{member['id']}"] = text
            digest.update(text.encode("utf-8"))
            digest.update(b"\x00")
    keys[f"feature:{feature.name}"] = json.dumps(_plain(rest), sort_keys=True) + "+" + digest.hexdigest()
    _member_texts[feature] = now
    if len(found) >= LARGE_TABLES:
        keys.large[feature.name] = reading = _Reading(feature.name, dict(tables), found, _sorted_ids(list(found)), digest.hexdigest(), [])
        _readings[feature] = [reading, *_readings.get(feature, [])[:1]]
    else:
        keys.update(found)
    walked("entity_keys", made)
    # every member is still read: its saved form written by marshal and compared with the one its text was made from
    walked("entity_keys_read", sum(len(members) for members in tables.values()))
    return True


def changed_ids(before: dict[str, str], after: dict[str, str]) -> Changes:
    """The ids added, removed and modified between two ``entity_keys`` (or ``read_keys``), each sorted. A large sketch that
    came or went is told by its sorted ids with no look at a member, one large on both sides by ``_told_apart``, and one that
    grew from a small sketch or was cut down to one by the small one's few members."""
    from jjcad.core.sketch.passes import walked

    old, new = getattr(before, "large", {}), getattr(after, "large", {})
    added: list[str] = []
    removed: list[str] = []
    modified: list[str] = []
    told: set[str] = set()  # the small sketches' members told with the large one each became or was
    for name in {**old, **new}:
        was, now = old.get(name), new.get(name)
        if was is now:
            continue  # not read again: no change
        if was is not None and now is not None:
            for ids, more in zip((added, removed, modified), _told_apart(was, now), strict=True):
                ids.extend(more)
            continue
        whole, small, other = (now, before, after) if now is not None else (was, after, before)
        assert whole is not None
        few = {key: text for key, text in small.items() if key.startswith(f"{name}/") and key not in other}
        if few:
            walked("members_compared", len(whole.ids))
        come, gone = (added, removed) if now is not None else (removed, added)
        come.extend([key for key in whole.ids if key not in few] if few else whole.ids)
        gone.extend(key for key in few if key not in whole.found)
        modified.extend(key for key, text in few.items() if key in whole.found and whole.found[key] != text)
        told.update(few)
    return (
        sorted([*added, *(key for key in after if key not in before and key not in told)]),
        sorted([*removed, *(key for key in before if key not in after and key not in told)]),
        sorted([*modified, *(key for key in after if key in before and after[key] != before[key])]),
    )


def _pointer(path: tuple[str, ...]) -> str:
    """A place in a dump as one string: its keys joined by ``/``, a ``~`` or ``/`` inside a key written ``~0`` or
    ``~1`` (RFC 6901), since an id may hold either."""
    return "/".join(key.replace("~", "~0").replace("/", "~1") for key in path)


def _by_id(items: Any) -> dict[str, Any] | None:
    """A list of records as a map by each record's ``id``, or its ``name`` where it has no id; None when ``items``
    is not such a list (a list of plain values, or two records under one key)."""
    if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
        return None
    for key in ("id", "name"):
        if all(isinstance(item.get(key), str) for item in items):
            keyed = {item[key]: item for item in items}
            return keyed if len(keyed) == len(items) else None
    return None


def _same(before: Any, after: Any) -> bool:
    """Equal as JSON holds them: true is not 1 (Python's ``True == 1``), while 1 and 1.0 are one number."""
    if isinstance(before, bool) != isinstance(after, bool):
        return False
    if isinstance(before, dict) and isinstance(after, dict):
        return before.keys() == after.keys() and all(_same(value, after[key]) for key, value in before.items())
    if isinstance(before, list) and isinstance(after, list):
        return len(before) == len(after) and all(_same(a, b) for a, b in zip(before, after))
    return before == after


def _walk(before: Any, after: Any, path: tuple[str, ...], out: dict[str, list[str]]) -> None:
    if _same(before, after):
        return
    old, new = _by_id(before), _by_id(after)
    if (old is not None or before == []) and (new is not None or after == []) and (old or new):
        old, new = old or {}, new or {}
        if [key for key in old if key in new] != [key for key in new if key in old]:
            out["changed"].append(_pointer(path))  # the same records in another order: the list itself changed
    elif isinstance(before, dict) and isinstance(after, dict):
        old, new = before, after
    else:
        out["changed"].append(_pointer(path))
        return
    out["removed"] += [_pointer((*path, str(key))) for key in old if key not in new]
    out["added"] += [_pointer((*path, str(key))) for key in new if key not in old]
    for key in old:
        if key in new:
            _walk(old[key], new[key], (*path, str(key)), out)


def diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, list[str]]:
    """What changed between two state dumps, and nothing else: the places ``added``, ``removed`` and ``changed``,
    each sorted. A place is the keys down to it joined by ``/`` (``sketch/entities/L1/points/end``,
    ``document/features/Box1/suppressed``): a list of records (the features, the parameters) is read by each
    record's ``id`` or ``name``, so a place is named by stable id and never by an index. What was added or removed
    is named once, at its top; what changed is named at the value that differs. A pure function (item E7)."""
    out: dict[str, list[str]] = {"added": [], "removed": [], "changed": []}
    _walk(before, after, (), out)
    return {key: sorted(places) for key, places in out.items()}


def dumps(state: dict[str, Any]) -> str:
    """The dump as text: keys sorted, so the same state gives the same bytes; compact, because indenting took two
    thirds of the time on spike J's 10 x 10 pattern (5.1 of 7.6 ms; compact, about 1 ms)."""
    return json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
