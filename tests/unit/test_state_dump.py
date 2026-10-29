"""The state dump (Phase 2 chunk 6 item T1, ``docs/specs/phase-2-chunk-6.md``): ``jjcad.core.state.state_dump``,
headless; and the hands-on scripts' reader of its file (``tools/handson/state_file.py``)."""

from __future__ import annotations

import importlib.util
import json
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
    dump = state.state_dump(box_session(session))
    assert dump["schema"] == "jjcad.state/1" and dump["mode"] == "model" and dump["sketch"] is None
    document = dump["document"]
    assert document["display_unit"] == "mm" and document["modified"] is True and document["file_schema"] >= 8
    assert document["parameters"] == [{"name": "L", "expression": "40", "value": 40.0, "unit": "mm", "comment": ""}]
    assert document["features"] == [{"name": "Box1", "type": "Box", "suppressed": False}]
    assert dump["undo"] == {"depth": 1, "redo_depth": 0, "labels": [session.undo.labels()[0][0]], "redo_labels": []}
    session.do_undo()
    after = state.state_dump(session)["undo"]
    assert (after["depth"], after["redo_depth"]) == (0, 1) and after["redo_labels"] == dump["undo"]["labels"]


def test_a_sketch_in_millimetres_with_its_refs_dimensions_and_solve(session):
    session, editor = sketch_session(session)
    sketch = state.state_dump(session)["sketch"]
    assert sketch["name"] == "Sketch1" and sketch["tool"] is None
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


def test_two_dumps_of_one_state_are_the_same_bytes(session):
    session, _editor = sketch_session(session)
    first = state.dumps(state.state_dump(session))
    assert first == state.dumps(state.state_dump(session))
    assert json.loads(first)["schema"] == "jjcad.state/1"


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
    session, editor = sketch_session(session)
    editor.selection = ["L1"]
    dump = state.state_dump(session)
    rows = _table(state.__doc__)
    assert set(dump) == {k for k in rows if "." not in k}, "a top-level key and the table disagree"
    assert set(dump["sketch"]) == _named(rows["sketch"]), "the sketch row and the sketch's keys disagree"
    assert {k.split(".", 1)[1] for k in rows if k.startswith("sketch.")} <= set(dump["sketch"]), "a sketch.* row names no key"
    for key, holds in rows.items():
        target = dump
        for part in key.split("."):
            target = target[part]
        names = _named(holds)
        if holds.startswith("by ID"):
            for value in target.values():
                assert names <= set(value), (key, names - set(value))
        elif isinstance(target, dict):
            assert names <= set(target), (key, names - set(target))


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
