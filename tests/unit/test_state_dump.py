"""The state dump (Phase 2 chunk 6 item T1, ``docs/specs/phase-2-chunk-6.md``): ``jjcad.core.state.state_dump``,
headless; and the hands-on scripts' reader of its file (``tools/handson/state_file.py``)."""

from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
import threading
import time
from pathlib import Path

import pytest

from jjcad.api import AddFeature, Unit
from jjcad.api.sketch import Sketch
from jjcad.core import state
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.core.sketch.editor import SketchEditor

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def box_session(session):
    session.document.parameters["L"] = 40
    session.push(AddFeature(session.document, global_registry.feature_type("Box")("Box1", {"length": "L", "width": 20, "height": 10})))
    return session


def sketch_session(session):
    """L = 40; Sketch1: a line L1, a circle C1, L1's end coincident with C1's centre, d1 = L/2 on L1; editing it."""
    session.document.parameters["L"] = 40
    sketch = Sketch({"kind": "origin", "name": "XY"})
    line = sketch.add_line((0.0, 0.0), (20.0, 0.0))
    circle = sketch.add_circle((20.0, 0.0), 5.0)
    sketch.add_constraint("coincident", [f"{line.id}.end", f"{circle.id}.center"])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 20.0, expr="L/2", dimension_id=session.document.allocate_dimension_id())
    session.push(AddFeature(session.document, global_registry.feature_type("Sketch")("Sketch1", sketch.to_params())))
    editor = SketchEditor(session, session.document.features[-1])
    session.set_mode("sketch", editor)
    return session, editor


def test_a_box_document_with_parameters_and_its_undo(session):
    box_session(session).set_selection(["F:Box1:top"])
    dump = state.state_dump(session)
    assert dump["schema"] == "jjcad.state/1" and dump["mode"] == "model" and dump["sketch"] is None
    assert dump["selection"] == ["F:Box1:top"]
    document = dump["document"]
    assert document["display_unit"] == "mm" and document["modified"] is True and document["file_schema"] >= 8
    assert document["parameters"] == [{"name": "L", "expression": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}]
    assert document["features"] == [{"name": "Box1", "type": "Box", "suppressed": False}]
    assert dump["undo"] == {"depth": 1, "redo_depth": 0, "labels": [session.undo.labels()[0][0]], "redo_labels": []}
    session.do_undo()
    after = state.state_dump(session)["undo"]
    assert (after["depth"], after["redo_depth"]) == (0, 1) and after["redo_labels"] == dump["undo"]["labels"]


def test_a_sketch_in_millimetres_with_its_refs_dimensions_and_solve(session):
    session, editor = sketch_session(session)
    dump = state.state_dump(session)
    sketch = dump["sketch"]
    assert dump["mode"] == "sketch" and sketch["name"] == "Sketch1" and sketch["tool"] is None and sketch["profiles"] == 1  # the circle
    assert dump["document"]["model_parameters"] == [{"id": "d1", "name": "d1", "expression": "L/2", "value": 20.0, "unit": "mm", "driven": False,
                                                     "feature": "Sketch1", "comment": ""}]
    assert sketch["entities"]["L1"]["type"] == "line" and sketch["entities"]["L1"]["points"] == {"start": [0.0, 0.0], "end": [20.0, 0.0]}
    assert sketch["entities"]["C1"]["points"]["center"] == [20.0, 0.0] and sketch["entities"]["C1"]["params"]["radius"] == 5.0
    (coincident,) = sketch["constraints"].values()
    assert coincident == {"type": "coincident", "refs": ["L1.end", "C1.center"], "params": {}}
    assert sketch["dimensions"]["d1"] == {"type": "distance", "refs": ["L1.start", "L1.end"], "value": 20.0, "expression": "L/2", "driven": False,
                                          "name": "", "unit": "mm", "parameter": "d1"}
    solve = sketch["solve"]
    assert solve["dof"] == editor.report.dof and solve["dof"] > 0 and solve["fully_constrained"] is False
    assert solve["status"] == "ok" and solve["label"] == f"Sketch1: {editor.report.dof} degrees of freedom"
    editor.sketch.add_constraint("fix", ["L1.start"])
    editor.sketch.add_constraint("horizontal", ["L1"])
    editor.sketch.add_dimension("radius", ["C1"], 5.0, dimension_id=session.document.allocate_dimension_id())
    editor.commit("Constrain the sketch")
    solve = state.state_dump(session)["sketch"]["solve"]
    assert (solve["dof"], solve["fully_constrained"], solve["label"]) == (0, True, "Sketch1: Fully constrained")
    assert solve["constrained"] == {"L1": True, "C1": True}


def test_inches_on_screen_leave_the_dump_in_millimetres(session):
    session, _editor = sketch_session(session)
    session.document.display_unit = Unit.INCH
    dump = state.state_dump(session)
    assert dump["document"]["display_unit"] == "in"
    assert dump["sketch"]["entities"]["L1"]["points"]["end"] == [20.0, 0.0] and dump["sketch"]["dimensions"]["d1"]["value"] == 20.0


def test_the_sketch_selection(session):
    session, editor = sketch_session(session)
    editor.selection = ["L1", "C1.center", "c1"]
    assert state.state_dump(session)["sketch"]["selection"] == ["L1", "C1.center", "c1"]


def test_the_running_tool_and_a_refusal_s_message(session):
    session, editor = sketch_session(session)
    editor.set_tool(object(), "sketch.line")
    assert state.state_dump(session)["sketch"]["tool"] == "sketch.line"
    editor.set_tool(None)
    assert not editor.scale(["C1"], "C1.center", 0.0) and editor.message
    assert state.state_dump(session)["sketch"]["message"] == editor.message


def test_the_profile_count_holds_with_show_profile_off(session):
    session, editor = sketch_session(session)
    editor.set_option("show_profile", False)
    assert editor.regions == [] and state.state_dump(session)["sketch"]["profiles"] == 1


def test_two_dumps_of_one_state_are_the_same_bytes(session):
    session, _editor = sketch_session(session)
    first = state.dumps(state.state_dump(session))
    assert first == state.dumps(state.state_dump(session))
    assert json.loads(first)["schema"] == "jjcad.state/1"


def test_floats_are_rounded_to_nine_decimals_with_no_negative_zero_and_the_keys_sorted(session):
    plain = state._plain({"a": 0.1 + 0.2, "b": -0.0, "c": (1.0000000001, 2)})
    assert plain == {"a": 0.3, "b": 0.0, "c": [1.0, 2]} and math.copysign(1.0, plain["b"]) == 1.0
    assert state.dumps({"b": 1, "a": 2}) == '{"a":2,"b":1}'
    session, editor = sketch_session(session)
    # the value is rounded; the expression is the model's own text (Sketch.add_dimension stores repr(value) when none
    # is given), reported as the model holds it
    added = editor.sketch.add_dimension("radius", ["C1"], 5.0000000000004, dimension_id=session.document.allocate_dimension_id())
    radius = state.state_dump(session)["sketch"]["dimensions"][added.id]
    assert (radius["value"], radius["expression"]) == (5.0, added.expr) and added.expr == "5.0000000000004"


def test_the_writer_s_key_changes_whenever_the_dump_does(session):
    """``state.revision`` against the dump across the changes a script makes: whenever the dump's text changes, the
    key does too (else the writer would leave the file stale)."""
    session.new_document()
    steps = [
        ("a STEP opened for viewing", lambda: session.show_imported("two_boxes.step", [])),
        ("a new document", session.new_document),
        ("a user parameter", lambda: box_session(session)),
        ("a face selected", lambda: session.set_selection(["F:Box1:top"])),
        ("inches on screen", lambda: setattr(session.document, "display_unit", Unit.INCH)),
        ("undo", session.do_undo),
        ("redo", session.do_redo),
        ("a sketch entered", lambda: sketch_session(session)),
        ("a tool started", lambda: session.active_sketch.set_tool(object(), "sketch.line")),
        ("the tool ended", lambda: session.active_sketch.set_tool(None)),
        ("a sketch selection", lambda: setattr(session.active_sketch, "selection", ["L1"])),
        ("a refusal", lambda: session.active_sketch.scale(["C1"], "C1.center", 0.0)),
        ("Show Profile off", lambda: session.active_sketch.set_option("show_profile", False)),
        ("a constraint committed", lambda: (session.active_sketch.sketch.add_constraint("horizontal", ["L1"]), session.active_sketch.commit("H"))),
        ("the sketch left", lambda: session.set_mode("")),
    ]
    for name, step in steps:
        text, key = state.dumps(state.state_dump(session)), state.revision(session)
        step()
        if state.dumps(state.state_dump(session)) != text:
            assert state.revision(session) != key, f"the dump changed but the writer's key did not: {name}"


def _table(doc: str) -> dict[str, str]:
    rows = {}
    for line in doc.splitlines():
        m = re.match(r"^\| ``([a-z_.]+)`` \| (.*) \|$", line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def _named(holds: str) -> set[str]:
    """The key names a row's text lists, its brackets taken out."""
    plain = re.sub(r"\([^()]*\)", "", holds)
    return {name for name in re.findall(r"``([^`]+)``", plain) if re.fullmatch(r"[a-z_]+", name)} - {"null"}


def test_the_docstring_s_table_is_the_dump_s_schema(session):
    """Every row's keys are exactly the dump's: a dict row, each record of an ``each:`` row and each value of a
    ``by ID`` row; a row whose key is not in the dump fails too."""
    session, editor = sketch_session(session)
    editor.selection = ["L1"]
    dump = state.state_dump(session)
    rows = _table(state.__doc__)
    assert set(dump) == {k for k in rows if "." not in k}, "a top-level key and the table disagree"
    for key, holds in rows.items():
        target = dump
        for part in key.split("."):
            assert isinstance(target, dict) and part in target, f"the table's {key} is not in the dump"
            target = target[part]
        names = _named(holds)
        if holds.startswith(("by ID", "each:")):
            records = list(target.values()) if holds.startswith("by ID") else target
            assert records, f"{key}: the test's state has no record to check"
            for record in records:
                assert set(record) == names, (key, set(record) ^ names)
        elif isinstance(target, dict):
            assert set(target) == names, (key, set(target) ^ names)


# -- the hands-on scripts' reader -------------------------------------------------------------
def _reader():
    spec = importlib.util.spec_from_file_location("state_file", ROOT / "tools" / "handson" / "state_file.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["state_file"] = module
    spec.loader.exec_module(module)
    return module


def test_the_scripts_wait_for_a_state_the_app_writes_later(tmp_path):
    reader = _reader()
    path = tmp_path / "state.json"

    def write_later():
        time.sleep(0.3)
        path.write_text(json.dumps({"mode": "model"}), encoding="utf-8")
        time.sleep(0.3)
        path.write_text(json.dumps({"mode": "sketch"}), encoding="utf-8")

    threading.Thread(target=write_later, daemon=True).start()
    assert reader.wait(path, lambda s: s.get("mode") == "sketch", timeout=5.0) == {"mode": "sketch"}
    with pytest.raises(TimeoutError, match="the state did not reach the condition within 0.2 s; last mode: sketch"):
        reader.wait(path, lambda s: s.get("mode") == "model", timeout=0.2)
