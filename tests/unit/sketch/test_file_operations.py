"""Insert DXF, Insert SVG, Export DXF and Export SVG as typed operations, and the held preview the Insert dialogs keep
open (Phase 2.5 item E5f; ``jjcad.plugins.sketch.file_ops``, ``Session.hold``). With no window: the same values give
the same design or file, each refusal carries a code, and a held command's line in the record of commands is written
only once a later step keeps it."""

from __future__ import annotations

from pathlib import Path

import pytest

from jjcad.api import state_dump
from jjcad.core import journal as journal_module
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session

DATA = Path(__file__).resolve().parents[2] / "data"
BRACKET = DATA / "r12_bracket.dxf"
FLAG = DATA / "insert_flag.svg"


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def run(session: Session, command: str, params: dict) -> dict:
    result = session.execute(command, params)
    assert result.ok, result.error
    return result.value


def refused(session: Session, command: str, params: dict) -> str:
    result = session.execute(command, params)
    assert not result.ok
    return result.error.code


def steps(session: Session) -> list[dict]:
    return [line for line in session.journal.lines() if "journal" not in line]


def sketches(session: Session) -> list[str]:
    return [f.name for f in session.document.features if f.type_name == "Sketch"]


def test_insert_dxf_and_svg_run_with_no_window_on_a_new_sketch_per_layer_or_into_the_open_one(session):
    one = run(session, "sketch.insert_dxf", {"file": str(BRACKET), "plane": "XY"})
    assert one["sketches"] == ["Sketch1"] and one["entities"] > 0 and one["message"].startswith(f"Inserted {one['entities']} ")
    assert session.undo.labels() == (["Insert DXF"], [])
    layers = run(session, "sketch.insert_dxf", {"file": str(BRACKET), "plane": "XZ", "mode": "per_layer"})["sketches"]
    assert len(layers) >= 2 and "Sketch2" not in layers and session.undo.labels()[0] == ["Insert DXF", "Insert DXF"], (
        "one sketch per layer, named after it, one step"
    )
    run(session, "sketch.create", {"plane": "YZ"})
    into = run(session, "sketch.insert_svg", {"file": str(FLAG), "scale": 2})
    assert into["sketches"] == [session.active_sketch.name] and into["entities"] == 5, "no plane: into the sketch being edited (the rectangle and the diagonal)"
    on_plane = run(session, "sketch.insert_dxf", {"file": str(BRACKET), "layers": [layers[0]]})
    assert on_plane["sketches"] == [session.active_sketch.name], "Single Sketch with no plane: into the open sketch"
    run(session, "sketch.finish", {})
    assert run(session, "sketch.insert_svg", {"file": str(FLAG), "plane": "XY", "angle": 90, "h_flip": True})["entities"] == 5
    # each refusal with a code, the design as it was
    before = state_dump(session)
    assert refused(session, "sketch.insert_dxf", {"file": str(DATA / "nowhere.dxf"), "plane": "XY"}) == "import.file.invalid"
    assert refused(session, "sketch.insert_dxf", {"file": str(DATA / "malformed.dxf"), "plane": "XY"}) == "import.file.invalid"
    assert refused(session, "sketch.insert_dxf", {"file": str(BRACKET), "plane": "XY", "layers": ["no such layer"]}) == "command.params.invalid"
    assert refused(session, "sketch.insert_dxf", {"file": str(BRACKET)}) == "needs.sketch", "no plane and no sketch being edited"
    assert refused(session, "sketch.insert_svg", {"file": str(FLAG), "plane": "XY", "scale": 0}) == "command.params.invalid"
    assert refused(session, "sketch.insert_svg", {"file": str(FLAG), "plane": "F:Box9:top"}) == "sketch.refused", "a face that is not there"
    run(session, "sketch.edit", {"sketch": "Sketch1"})
    assert refused(session, "sketch.insert_svg", {"file": str(FLAG), "plane": "XY"}) == "command.unavailable", "a plane while a sketch is being edited"
    run(session, "sketch.finish", {})
    assert state_dump(session)["document"] == before["document"]


def test_export_dxf_and_svg_write_the_file_with_no_window_and_refuse_with_a_code(session, tmp_path):
    run(session, "sketch.create", {"plane": "XY"})
    run(session, "sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]})
    dxf = run(session, "sketch.export_dxf", {"sketch": "Sketch1", "path": str(tmp_path / "a.dxf"), "version": "R12"})
    assert (tmp_path / "a.dxf").is_file() and dxf["entities"] >= 1 and dxf["message"].startswith("Exported Sketch1 to a.dxf:")
    svg = run(session, "sketch.export_svg", {"sketch": "Sketch1", "path": str(tmp_path / "a.svg")})
    assert (tmp_path / "a.svg").read_text(encoding="utf-8").lstrip().startswith("<") and svg["entities"] == 1
    back = run(session, "sketch.insert_dxf", {"file": str(tmp_path / "a.dxf"), "units": "mm"})  # into the open sketch
    assert back["entities"] == 1
    assert refused(session, "sketch.export_dxf", {"sketch": "Sketch9", "path": str(tmp_path / "b.dxf")}) == "handle.gone"
    assert refused(session, "sketch.export_svg", {"sketch": "Sketch1", "path": str(tmp_path / "no folder" / "b.svg")}) == "file.write"
    with session.transaction("Both") as step:  # a written file cannot be taken back: never inside a transaction
        session.execute("sketch.export_svg", {"sketch": "Sketch1", "path": str(tmp_path / "c.svg")})
    assert not step.ok and step.error.code == "transaction.not_allowed" and not (tmp_path / "c.svg").exists()


def test_a_held_command_s_line_is_written_only_once_a_later_step_keeps_it(session):
    run(session, "solid.box", {})
    seq = session.journal.seq
    held = session.hold("sketch.create", {"plane": "XY"})
    assert held.step is not None and held.step.provisional and session.mode == "sketch" and not held.written
    assert session.journal.seq == seq, "the held command's line is kept back"
    with held.quietly():
        run(session, "sketch.finish", {})  # leaving its sketch goes with it
    assert held.withdraw() and sketches(session) == [] and session.journal.seq == seq, "withdrawn: nothing in the record"
    assert session.undo.labels() == (["Add Box1"], [])
    again = session.hold("sketch.create", {"plane": "XY"})
    assert sketches(session) == ["Sketch1"], "the name the withdrawn sketch had is given again"
    run(session, "parameters.set", {"name": "grow", "expression": "2 mm"})  # a later step keeps it
    assert again.written and not again.withdraw()
    commands = [line.get("command") for line in steps(session)[-2:]]
    assert commands == ["sketch.create", "parameters.set"], "the held line is written first, then the step that kept it"
    replica = Session(global_registry)
    journal_module.replay(replica, steps(session))
    assert [f.name for f in replica.document.features] == [f.name for f in session.document.features]
    assert replica.undo.labels() == session.undo.labels()
    refusal = session.hold("sketch.create", {"plane": "F:Box9:top"})
    assert refusal.step is None and refusal.result.error.code == "sketch.refused" and not refusal.withdraw()


def test_an_undo_of_a_held_step_before_it_is_kept_writes_no_line(session):
    seq = session.journal.seq
    held = session.hold("sketch.create", {"plane": "XZ"})
    with held.quietly():
        run(session, "sketch.finish", {})
    assert session.execute("edit.undo").ok and sketches(session) == []
    assert held.withdraw(), "an undone held step is dropped from the redo list"
    assert session.journal.seq == seq and session.undo.labels() == ([], [])
