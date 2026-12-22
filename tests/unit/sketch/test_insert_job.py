"""Insert SVG and Insert DXF of a large drawing in a worker (Phase 2.5 item E28; ``core.sketch.insert_job``,
``core.sketch.carry``, ``plugins.sketch.insert_worker``). With no window: the job's insert is the typed command's own
(the same features, the same build, one undo step), a cancel leaves the design as it was, a build carried from the
worker is the build made here, and a regeneration that finds a sketch's params as its last build left them builds
nothing again (``feature.REUSE_BUILD``)."""

from __future__ import annotations

import io
import pickle
from pathlib import Path

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.core.sketch import carry
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.passes import recording
from jjcad.core.sketch.profiles import build_result, origin_plane, vertex_point
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch import insert_worker
from tests.unit.sketch.test_import_work_counted import glyph_text

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def built(result) -> tuple:
    """What a build names and holds: every name and each named vertex's place, the profiles' keys, curves and edges'
    names, each face's area, the open wires and the region split's pieces."""
    from jjcad.kernel.topo import area

    places = [(i, tuple(round(c, 9) for c in vertex_point(result.names.shape_of(i)))) for i in result.names.ids("vertex")]
    pieces = [[(e.entity_id, e.kind, e.start, e.end, e.index, e.u0, e.u1) for e in cycle.edges] for cycle in result.cycles]
    return (
        result.names.ids(),
        result.names.aliases(),
        list(result.edges),
        result.profile_ids,
        result.profile_loops,
        result.profile_names.ids(),
        [round(area(face), 9) for face in result.profiles],
        len(result.open_wires),
        places,
        pieces,
        sorted(result.piece_shapes),
        sorted(result.faces),
    )


def text_file(tmp_path: Path, characters: int) -> Path:
    text, _pieces = glyph_text(characters)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_jobs_insert_is_the_typed_commands_own_and_one_undo_step(session, tmp_path):
    """A text of 150 characters (some 4,000 curves) inserted by the job and then the typed command, which takes what
    the job made, gives the design the command gives on its own: the same features and the same build; the regeneration
    makes no edge again; one undo step takes it all away. Fails first today: there is no such job."""
    path = text_file(tmp_path, 150)
    params = {"file": str(path), "plane": "XY", "x": 5.0, "angle": 30.0, "scale": 2.0}
    job = insert_worker.start(session, "sketch.insert_svg", params)
    assert job.wait(300) and job.state == "done", job.snapshot()
    insert_worker.keep(session, job.outcome)
    with recording() as passes:
        made = session.execute("sketch.insert_svg", params)
    assert made.ok, made.error
    assert not passes.get("edges"), f"the typed command built the sketch again: {passes.get('edges')}"
    worker_features = [f.serialize() for f in session.document.features]
    worker_build = built(session.document.sketches[made.value["sketches"][0]])
    assert session.execute("edit.undo", {}).ok and [f.name for f in session.document.features] == []
    assert session.execute("edit.redo", {}).ok
    assert [f.serialize() for f in session.document.features] == worker_features

    alone = Session(global_registry)
    again = alone.execute("sketch.insert_svg", params)
    assert again.ok and again.value == made.value
    assert [f.serialize() for f in alone.document.features] == worker_features
    assert built(alone.document.sketches[again.value["sketches"][0]]) == worker_build


def test_a_cancelled_insert_leaves_the_design_as_it_was(session, tmp_path):
    """Cancel while the worker builds: the job ends cancelled within its second, nothing is prepared, and the typed
    command run after it with the same values does the work itself."""
    path = text_file(tmp_path, 400)
    params = {"file": str(path), "plane": "XY"}
    before = ([f.serialize() for f in session.document.features], session.journal.lines())
    job = insert_worker.start(session, "sketch.insert_svg", params)
    job.cancel()
    assert job.wait(5) and job.state == "cancelled", job.snapshot()
    assert job.outcome is None and insert_worker.take(session, "sketch.insert_svg", params) is None
    assert ([f.serialize() for f in session.document.features], session.journal.lines()) == before


def test_a_dxf_insert_one_sketch_per_layer_goes_by_the_job_as_by_the_command(session):
    """One Sketch per Layer: the job makes each layer's sketch under the name the command gives it."""
    params = {"file": str(DATA / "r12_bracket.dxf"), "plane": "XZ", "mode": "per_layer", "units": "in", "x": 1.0}
    alone = Session(global_registry)
    own = alone.execute("sketch.insert_dxf", params)
    assert own.ok, own.error
    params["layers"] = own.value["sketches"]
    job = insert_worker.start(session, "sketch.insert_dxf", params)
    assert job.wait(300) and job.state == "done", job.snapshot()
    insert_worker.keep(session, job.outcome)
    made = session.execute("sketch.insert_dxf", params)
    assert made.ok and made.value["sketches"] == own.value["sketches"]
    for name in made.value["sketches"]:
        assert built(session.document.sketches[name]) == built(alone.document.sketches[name])


def test_a_prepared_insert_serves_its_own_params_only(session, tmp_path):
    """What a job made is taken only by the run of the very params it was made from: other values, and the command
    then does the work itself."""
    path = text_file(tmp_path, 20)
    job = insert_worker.start(session, "sketch.insert_svg", {"file": str(path), "plane": "XY"})
    assert job.wait(300) and job.state == "done"
    insert_worker.keep(session, job.outcome)
    assert insert_worker.take(session, "sketch.insert_svg", {"file": str(path), "plane": "XY", "x": 1.0}) is None


def test_a_file_changed_while_it_is_inserted_goes_in_as_it_was_read(session, tmp_path):
    """The file saved over, then deleted, after its job read it: the design gets the drawing the job read, with nothing
    read or built again by the command, which runs on the window's thread."""
    path = text_file(tmp_path, 20)
    pieces = glyph_text(20)[1]
    params = {"file": str(path), "plane": "XY"}
    for change in (lambda: path.write_text(glyph_text(5)[0], encoding="utf-8"), path.unlink):
        text_file(tmp_path, 20)
        job = insert_worker.start(session, "sketch.insert_svg", params)
        assert job.wait(300) and job.state == "done"
        change()
        insert_worker.keep(session, job.outcome)
        with recording() as passes:
            made = session.execute("sketch.insert_svg", params)
        assert made.ok and made.value["entities"] == pieces, made.error or made.value
        assert not passes.get("edges"), f"the window's thread built {passes.get('edges')} edges"


def test_a_prepared_insert_dropped_is_never_taken(session, tmp_path):
    """What the window kept for its one run of the command goes with that run, though the run was refused before it
    took it: a later insert of the same values reads its file itself."""
    path = text_file(tmp_path, 5)
    params = {"file": str(path), "plane": "XY"}
    job = insert_worker.start(session, "sketch.insert_svg", params)
    assert job.wait(300) and job.state == "done"
    insert_worker.keep(session, job.outcome)
    insert_worker.drop(session)
    assert insert_worker.take(session, "sketch.insert_svg", params) is None


def carried(tmp_path: Path, sketch: Sketch):
    params = sketch.to_params()
    solved = Sketch.from_params(params)
    result = build_result("Sketch1", solved, origin_plane("XY"), solve_sketch(solved, keep_sides=True))
    carry.write_result(result, params, tmp_path / "carried")
    back, back_params = carry.read_result(tmp_path / "carried")
    return result, back, back_params, params


def test_a_carried_build_is_the_build_made_here(tmp_path):
    """Lines, arcs, circles, a spline whose ends are joined (a second name for its end), an ellipse
    arc (a trimmed curve) and a text's letters, built here and carried through files: the same names, profiles, faces,
    pieces and curves, every face's edge named, and a build after it keeps the carried shapes."""
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer

    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_line((40, 0), (40, 30))
    sketch.add_line((40, 30), (0, 0))
    sketch.add_circle((60, 10), 5)
    sketch.add_arc((80, 0), 10, 0.0, 2.0)
    sketch.add_bspline([(0, 50), (10, 60), (20, 50), (0, 50)], [0.0, 1.0], [4, 4], 3)
    sketch.add_ellipse_arc((100, 50), 20.0, 8.0, 0.3, 0.5, 3.0)
    sketch.add_text((0, 80), (20, 92), "Ag")
    result, back, back_params, params = carried(tmp_path, sketch)
    assert back_params == params and back.sketch.to_params() == result.sketch.to_params()
    assert built(back) == built(result)
    assert back.report == result.report and back.plane == result.plane
    for face in back.profiles:
        explorer = TopExp_Explorer(face, TopAbs_EDGE)
        while explorer.More():
            assert back.profile_names.id_of(explorer.Current()) is not None
            explorer.Next()
    curves = [(e.curve.DynamicType().Name(), round(e.curve.Value((e.u0 + e.u1) / 2).X(), 12)) for c in result.cycles for e in c.edges if e.kind == "curve"]
    assert curves and curves == [
        (e.curve.DynamicType().Name(), round(e.curve.Value((e.u0 + e.u1) / 2).X(), 12)) for c in back.cycles for e in c.edges if e.kind == "curve"
    ]
    again = build_result("Sketch1", Sketch.from_params(back.sketch.to_params()), origin_plane("XY"), back.report, previous=back)
    assert again.profiles and all(a is b for a, b in zip(again.profiles, back.profiles))


def test_a_carried_part_loads_no_class_but_the_splits_and_the_reports(tmp_path):
    """A part of a carried sketch is loaded by a pickle that makes the region split's, the solve report's and the
    plane's classes and no other: one naming any other is refused."""
    buffer = io.BytesIO()
    pickle.dump(("set", "name", io.BytesIO()), buffer)
    buffer.seek(0)
    with pytest.raises(pickle.UnpicklingError, match="holds no"):
        carry._Reader(buffer, [], []).load()


def test_a_regeneration_keeps_a_build_whose_params_stand_and_it_is_the_build_from_nothing(session, tmp_path, monkeypatch):
    """A regeneration that finds a sketch's params the very ones its last build was made from keeps that build and
    makes no edge (a large insert's design was solved and built again at every command, 8.9 s at 279,649 curves);
    what it keeps is what a build from nothing gives (``REUSE_BUILD`` off)."""
    from jjcad.core.sketch import profiles as profiles_module
    from jjcad.plugins.sketch import feature as feature_module

    path = text_file(tmp_path, 30)
    assert session.execute("sketch.insert_svg", {"file": str(path), "plane": "XY"}).ok
    kept = session.document.sketches["Sketch1"]
    with recording() as passes:
        session.document.regenerate()
    assert session.document.sketches["Sketch1"] is kept and not passes.get("edges")
    for module, switch in ((feature_module, "REUSE_BUILD"), (profiles_module, "KEEP_BUILD"), (profiles_module, "KEEP_SPLIT")):
        monkeypatch.setattr(module, switch, False)  # the build from nothing: every cure that keeps a build switched off
    with recording() as passes:
        session.document.regenerate()
    again = session.document.sketches["Sketch1"]
    assert again is not kept and passes.get("edges"), "REUSE_BUILD off built nothing: the test proves nothing"
    assert built(again) == built(kept)


def test_a_drawing_pickled_and_loaded_given_a_new_string_returns_that_strings_own_name():
    """Decision 629 (d): a drawing's ``Spellings`` find a string by its ``id``, which names nothing once the drawing
    has been pickled and loaded (in another process, or once the string has gone), so a new string could be given an
    old name. The drawing travels without them and begins them again from its own layers: every id they hold is a
    string the loaded drawing holds, and a new string returns its own name."""
    from jjcad.core.sketch.imported import ImportedDrawing

    drawing = ImportedDrawing("plan.dxf")
    for name in ("Walls", "Doors", "Walls"):
        drawing.add(Sketch().add_line((0.0, 0.0), (1.0, 0.0)), "".join(["Layer ", name]))  # each a string of its own
    assert "_spelled" not in drawing.__getstate__() and drawing._spelled is not None, "the spellings travel, or the drawing lost its own"
    back = pickle.loads(pickle.dumps(drawing))
    assert back.layers == ["Layer Walls", "Layer Doors", "Layer Walls"] and back.layers[0] is back.layers[2]
    assert all(key == id(kept) for key, (kept, _one) in back._spelled._given.items()), "the loaded drawing finds strings by ids from before its pickle"
    fresh = "".join(["Layer ", "Windows"])
    back.add(Sketch().add_line((0.0, 0.0), (2.0, 0.0)), fresh)
    assert back.layers[-1] == "Layer Windows" and back.layer_names() == ["Layer Walls", "Layer Doors", "Layer Windows"]
