"""Stable ids as handles (Phase 2.5 item E2): an id is never used twice in a design's life, an undo included; a
body's id stays with the feature that makes it; a deleted feature name does not come back after a reload; a profile is
named by its boundary; and a handle's lookup answers exact, suppressed, gone or invalid, each but the first with its
error object. The migration test opens ``tests/data/ids_v10.jjcad``, written by the schema 10 code."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from jjcad import api
from jjcad.core import fileformat
from jjcad.core.commands import AddFeature, RemoveFeature, SetSuppressed
from jjcad.core.handles import EXACT, GONE, INVALID, SEVERAL, STATUSES, SUPPRESSED, Handle, resolve
from jjcad.core.selection import still_there
from jjcad.core.session import Session
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.profiles import build_result, origin_plane
from jjcad.core.sketch.regions import profile_keys, regions
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch.feature import SketchFeature
from tests.unit.sketch.conftest import rectangle

DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture
def registry(sketch_registry):
    return sketch_registry


def bracket() -> Sketch:
    """A fully constrained rectangle, 40 x 20 from the origin: four lines, their joints, two dimensions."""
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    sketch.add_constraint("coincident", ["L1.start", "origin"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id="d1")
    sketch.add_dimension("distance", ["L2.start", "L2.end"], 20.0, dimension_id="d2")
    assert solve_sketch(sketch).fully_constrained
    return sketch


def ids(sketch: Sketch) -> tuple[list[str], list[str], list[str]]:
    return sorted(sketch.entities), sorted(sketch.constraints), sorted(sketch.dimensions)


def open_bracket() -> tuple[Session, SketchFeature, SketchEditor]:
    session = Session()
    feature = SketchFeature("Sketch1", bracket().to_params())
    session.push(AddFeature(session.document, feature))
    session.document.note_dimension_ids()
    editor = SketchEditor(session, feature)
    session.active_sketch = editor  # the open sketch: it re-reads its working copy after an undo or a redo
    return session, feature, editor


def next_line_and_constraint(sketch: Sketch) -> tuple[str, str]:
    """The ids the sketch gives next: the counters go on from where they stood, never back to a number in use."""
    line = sketch.add_line((50.0, 0.0), (60.0, 0.0))
    return line.id, sketch.add_constraint("horizontal", [line.id]).id


def test_the_brackets_ids_are_unchanged_after_save_and_reload_and_the_counters_go_on(registry, tmp_path):
    session, feature, _editor = open_bracket()
    before = ids(feature.sketch())
    path = fileformat.save(session.document, tmp_path / "bracket.jjcad")
    again = fileformat.load(path)
    reloaded = again.features[0].sketch()
    assert ids(reloaded) == before == (["L1", "L2", "L3", "L4"], sorted(reloaded.constraints), ["d1", "d2"])
    assert next_line_and_constraint(reloaded) == ("L5", f"K{len(before[1]) + 1}")


def test_the_brackets_ids_are_unchanged_after_a_dimension_change_and_regeneration(registry):
    session, feature, editor = open_bracket()
    before = ids(editor.sketch)
    assert editor.set_dimension_expression("d1", "55")
    session.document.regenerate()
    assert ids(feature.sketch()) == ids(editor.sketch) == before and editor.sketch.entities["L1"].length == pytest.approx(55.0)
    assert next_line_and_constraint(feature.sketch()) == ("L5", f"K{len(before[1]) + 1}")


def test_the_brackets_ids_are_unchanged_after_an_undo_and_redo(registry):
    session, feature, editor = open_bracket()
    before = ids(editor.sketch)
    assert editor.set_dimension_expression("d1", "55")
    session.do_undo()
    assert ids(feature.sketch()) == ids(editor.sketch) == before
    session.do_redo()
    assert ids(feature.sketch()) == ids(editor.sketch) == before and editor.sketch.entities["L1"].length == pytest.approx(55.0)
    assert next_line_and_constraint(editor.sketch) == ("L5", f"K{len(before[1]) + 1}")


def test_a_line_drawn_after_an_undo_takes_a_new_id_and_a_redo_gives_the_redone_line_its_old_one(registry, tmp_path):
    session = Session()
    feature = SketchFeature("Sketch1", Sketch().to_params())
    session.push(AddFeature(session.document, feature))
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    for end in ((30.0, 0.0), (30.0, 20.0)):
        editor.sketch.add_line((0.0, 0.0), end)
        editor.commit("Line")
    assert sorted(editor.sketch.entities) == ["L1", "L2"]
    session.do_undo()  # L2 is taken back
    assert sorted(editor.sketch.entities) == ["L1"]
    session.do_redo()
    assert sorted(editor.sketch.entities) == ["L1", "L2"], "a redo gives the redone line its old id"
    session.do_undo()
    drawn = editor.sketch.add_line((0.0, 0.0), (0.0, 25.0))
    editor.commit("Line")
    assert drawn.id == "L3" and sorted(editor.sketch.entities) == ["L1", "L3"], "the undone line's id is never used again"
    # the mark is the design's, kept outside the params the undo put back, and saved with it
    assert session.document.id_marks["Sketch1"]["L"] == 3
    again = fileformat.load(fileformat.save(session.document, tmp_path / "marks.jjcad"))
    assert again.id_marks["Sketch1"]["L"] == 3 and again.features[0].sketch().add_line((1.0, 1.0), (2.0, 2.0)).id == "L4"


def test_a_mark_above_the_sketchs_own_counters_is_saved_and_read_back(registry, tmp_path):
    """E2's review, major 3: draw L2, undo, save, reopen, draw. The reopened params say L1 was the last; only the
    design's saved mark says L2 was given once."""
    session = Session()
    feature = SketchFeature("Sketch1", Sketch().to_params())
    session.push(AddFeature(session.document, feature))
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    for end in ((30.0, 0.0), (30.0, 20.0)):
        editor.sketch.add_line((0.0, 0.0), end)
        editor.commit("Line")
    session.do_undo()
    assert feature.params["next_ids"]["L"] == 1 and session.document.id_marks["Sketch1"]["L"] == 2
    again = Session()
    again.set_document(fileformat.load(fileformat.save(session.document, tmp_path / "undone.jjcad")))
    reopened = SketchEditor(again, again.document.features[0])
    assert sorted(reopened.sketch.entities) == ["L1"] and reopened.sketch.add_line((0.0, 0.0), (0.0, 25.0)).id == "L3"


def test_a_profile_keeps_its_id_when_a_line_meets_its_edge_from_outside(registry):
    """E2's review, major 2: a line drawn outward from the middle of the rectangle's L1 cuts L1 in two pieces, both
    still round the same region, so the profile is the one it was and a selection of it is kept."""
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    session = Session()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.push(AddFeature(session.document, feature))
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    editor.set_selection([editor.profile_item(0)])
    assert editor.selection == ["profile:L1+L2+L3+L4"]
    editor.sketch.add_line((20.0, 0.0), (20.0, -15.0))  # from the middle of L1, outward
    editor.commit("Line")
    assert editor.region_ids == ["L1+L2+L3+L4"] and editor.selection == ["profile:L1+L2+L3+L4"]
    # a chord is another matter: each half holds its own part of the circle, and the two ids differ
    other = Sketch()
    other.add_circle((0.0, 0.0), 10.0)
    other.add_line((-10.0, 0.0), (10.0, 0.0))
    halves = profile_keys(regions(other))
    assert sorted(halves) == ["C1/1+L1", "C1/2+L1"], halves


def test_a_handle_reads_the_origin_the_axes_and_an_id_by_what_the_sketch_holds(registry):
    """E2's review, major 1: the sketch origin and the axes are legal references today, and an id's kind is what the
    sketch holds under it, never its first letter."""
    from jjcad.core.sketch.model import Line

    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    sketch._add(Line("d9", "normal", start=(50.0, 0.0), end=(60.0, 0.0)))  # an add-on entity type whose prefix is d
    sketch._add(Line("KX-1", "normal", start=(50.0, 5.0), end=(60.0, 5.0)))  # and one outside letters and digits
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id="d1")
    session = Session()
    session.push(AddFeature(session.document, SketchFeature("Sketch1", sketch.to_params())))
    document = session.document
    for text, kind in (
        ("origin", "origin"),
        ("axis:x", "axis"),
        ("axis:y", "axis"),
        ("d9", "entity"),
        ("KX-1", "entity"),
        ("d1", "dimension"),
        ("K1", "constraint"),
        ("L1", "entity"),
        ("d9.end", "point"),
    ):
        found = resolve(document, text, "Sketch1")
        assert (found.status, found.kind, found.error) == (EXACT, kind, None), (text, found)
    assert resolve(document, "axis:z", "Sketch1").status == INVALID and resolve(document, "origin").status == INVALID  # no such axis; no sketch named
    assert resolve(document, "Body1", "Sketch1").status == GONE and resolve(document, "Body1", "Sketch1").error.message == "Body1 is no longer in the design"
    assert resolve(document, Handle("entity", "L1")).status == INVALID  # something inside a sketch must name its sketch
    assert resolve(document, Handle("planet", "Mars")).error.message == "Mars is not a handle: planet is not a kind of thing a design holds"


def boxes(registry, count: int) -> Session:
    session = Session(registry)
    box = registry.feature_type("Box")
    for _ in range(count):
        session.push(AddFeature(session.document, box(session.document.next_feature_name("Box"), {"length": 40.0, "width": 20.0, "height": 10.0})))
    return session


def test_removing_box1_leaves_box2s_body_body2_and_a_selection_of_it_is_kept(registry):
    session = boxes(registry, 2)
    document = session.document
    assert {body.id: body.created_by for body in document.bodies.values()} == {"Body1": "Box1", "Body2": "Box2"}
    session.selection = ["Body2", "F:Box2:top"]
    session.push(RemoveFeature(document, document.features[0]))
    assert {body.id: body.created_by for body in document.bodies.values()} == {"Body2": "Box2"}
    assert still_there(document, ["Body1", "Body2", "F:Box2:top", "F:Box1:top"]) == ["Body2", "F:Box2:top"]
    assert session.selection == ["Body2", "F:Box2:top"]
    session.do_undo()
    assert {body.id: body.created_by for body in document.bodies.values()} == {"Body1": "Box1", "Body2": "Box2"}
    # a new box never takes an id given before, an undone one included
    box = registry.feature_type("Box")
    session.push(AddFeature(document, box("Box3", {"length": 5.0, "width": 5.0, "height": 5.0})))
    session.do_undo()
    session.push(AddFeature(document, box("Box4", {"length": 5.0, "width": 5.0, "height": 5.0})))
    assert sorted(document.bodies) == ["Body1", "Body2", "Body4"]


def test_a_fillet_on_box2s_body_still_regenerates_with_box1_suppressed(registry):
    session = boxes(registry, 2)
    document = session.document
    fillet = registry.feature_type("Fillet")
    session.push(AddFeature(document, fillet("Fillet1", {"body": "Body2", "edges": ["E:Box2:front|Box2:top"], "radius": 2.0})))
    session.push(SetSuppressed(document, document.features[0], True))
    assert sorted(document.bodies) == ["Body2"] and document.bodies["Body2"].created_by == "Box2"
    assert "F:Fillet1:1" in document.bodies["Body2"].names or any(name.startswith("F:Fillet1") for name in document.bodies["Body2"].names.ids())
    session.push(SetSuppressed(document, document.features[0], False))
    assert sorted(document.bodies) == ["Body1", "Body2"] and document.bodies["Body1"].created_by == "Box1"


def test_a_deleted_feature_name_does_not_come_back_after_a_save_and_reopen(registry, tmp_path):
    session = boxes(registry, 3)
    document = session.document
    session.push(RemoveFeature(document, document.features[2]))  # Box3
    again = fileformat.load(fileformat.save(document, tmp_path / "names.jjcad"))
    assert [f.name for f in again.features] == ["Box1", "Box2"] and again.next_feature_name("Box") == "Box4"
    assert again.allocate_body_id() == "Body4"  # nor does Box3's body's id


def test_a_profiles_id_is_unchanged_when_an_unrelated_circle_changes_the_lists_order(registry):
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    before = profile_keys(regions(sketch))
    assert before == ["L1+L2+L3+L4"]
    circle = sketch.add_circle((100.0, 100.0), 2.0)  # smaller, elsewhere: it takes the list's first place
    found = regions(sketch)
    assert profile_keys(found) == [circle.id, "L1+L2+L3+L4"] and found[1].area == pytest.approx(800.0)
    # a line across the rectangle makes two profiles, each named by its own pieces of the lines it cut
    sketch.add_line((20.0, 0.0), (20.0, 20.0))
    keys = profile_keys(regions(sketch))
    assert len(keys) == len(set(keys)) == 3 and all(key == "+".join(sorted(key.split("+"))) for key in keys)
    # a piece is written L1/2: the sketch selection reads "#" as a spline's handle and "." as a point of an entity
    assert any("/" in key for key in keys) and not any("#" in key or "." in key for key in keys), keys
    # the regenerated sketch carries the ids beside its faces, and the editor selects by them
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert result.profile_ids == keys and len(result.profiles) == 3
    session = Session()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.push(AddFeature(session.document, feature))
    editor = SketchEditor(session, feature)
    editor.set_selection([editor.profile_item(2), "profile:0", "profile:no+such"])
    assert editor.selection == [f"profile:{keys[2]}"] and editor.selected_profiles() == [2]


def test_a_handles_lookup_answers_exact_suppressed_gone_or_invalid_each_with_its_error(registry):
    session = boxes(registry, 2)
    document = session.document
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    session.push(AddFeature(document, SketchFeature("Sketch1", sketch.to_params())))
    assert STATUSES == (EXACT, SEVERAL, SUPPRESSED, GONE, INVALID)

    def answer(text: str, inside: str = "") -> tuple[str, str | None]:
        found = resolve(document, text, inside)
        assert (found.error is None) == (found.status == EXACT) and (len(found.entities) == 1) == found.found
        return found.status, found.error.code if found.error else None

    # what is there: one thing each, and the handle's text is the id as the design writes it
    for text, inside in (
        ("Body2", ""),
        ("F:Box2:top", ""),
        ("E:Box1:front|Box1:top", ""),
        ("sketch:Sketch1", ""),
        ("E:Sketch1:L1", ""),
        ("L1", "Sketch1"),
        ("L1.end", "Sketch1"),
        ("K1", "Sketch1"),
        ("profile:L1+L2+L3+L4", "Sketch1"),
    ):
        assert answer(text, inside) == (EXACT, None), text
        assert str(Handle.parse(text, inside)) == text
    assert resolve(document, "Body2").entities[0] is document.bodies["Body2"]
    assert (Handle.parse("F:Box2:top").kind, Handle.parse("L1.end", "Sketch1").kind, Handle.parse("d1", "Sketch1").kind) == ("face", "point", "dimension")
    # a suppressed feature's body, face and sketch entity
    session.push(SetSuppressed(document, document.features[1], True))
    session.push(SetSuppressed(document, document.features[2], True))
    for text, inside in (("Body2", ""), ("F:Box2:top", ""), ("sketch:Sketch1", ""), ("L1", "Sketch1")):
        assert answer(text, inside) == (SUPPRESSED, "handle.suppressed"), text
    assert resolve(document, "Body2").error.message == "Body2 is not built: Box2 is suppressed" and resolve(document, "Body2").error.ids == ("Body2",)
    # a deleted feature's body and face; an entity the sketch never held; a sketch that is not there
    session.push(RemoveFeature(document, document.features[0]))
    for text, inside in (("Body1", ""), ("F:Box1:top", ""), ("Body9", ""), ("sketch:Sketch7", ""), ("L1", "Sketch7")):
        assert answer(text, inside) == (GONE, "handle.gone"), text
    session.push(SetSuppressed(document, document.features[-1], False))
    assert answer("L9", "Sketch1") == (GONE, "handle.gone") and answer("L1.middle", "Sketch1") == (GONE, "handle.gone")
    assert resolve(document, "L9", "Sketch1").error.message == "L9 is no longer in Sketch1"
    # what is not a handle
    for text in ("", " Body1", "Body", "F:", "nonsense", "sketch:", "L1"):
        assert answer(text) == (INVALID, "handle.invalid"), text
    assert resolve(document, Handle("planet", "Mars")).status == INVALID and resolve(document, 7).status == INVALID  # type: ignore[arg-type]
    assert api.resolve is resolve and api.Handle is Handle


def test_the_schema_10_sample_opens_with_every_id_as_it_was_and_nothing_deleted_comes_back(registry, tmp_path):
    """``tests/data/ids_v10.jjcad`` was written by the schema 10 code at 11c6e6c (``make_ids_v10.py`` run before the
    bump): Box1 suppressed, Box2 and Box4, Fillet1 on Box2's body, which that code called Body1, and Sketch1 with L1, L3
    and d1. Schema 11 gives the first regeneration's body ids to the features for good and reads the counters from the
    names and ids in use."""
    with zipfile.ZipFile(DATA / "ids_v10.jjcad") as zf:
        manifest, history = json.loads(zf.read("manifest.json")), json.loads(zf.read("history.json"))
    assert manifest["schema_version"] == 10 and "id_marks" not in history and not any("bodies" in f for f in history["features"])
    document = fileformat.load(DATA / "ids_v10.jjcad")
    assert [(f.name, f.suppressed, f.body_ids) for f in document.features] == [
        ("Box1", True, []),
        ("Box2", False, ["Body1"]),
        ("Box4", False, ["Body2"]),
        ("Fillet1", False, []),
        ("Sketch1", False, []),
    ]  # numbered as the schema 10 code numbered them at every regeneration
    assert {body.id: body.created_by for body in document.bodies.values()} == {"Body1": "Box2", "Body2": "Box4"}
    assert document.features[3].params["body"] == "Body1" and any(name.startswith("F:Fillet1") for name in document.bodies["Body1"].names.ids())
    assert document.next_feature_name("Box") == "Box5" and document.id_marks == {"Sketch1": {"L": 3, "d": 1}}
    assert document.features[4].sketch().add_line((0.0, 0.0), (1.0, 1.0)).id == "L4"  # never L2 again
    # Box1 comes back with a new id of its own; the fillet stays on Box2's body
    document.features[0].suppressed = False
    document.regenerate()
    assert {body.id: body.created_by for body in document.bodies.values()} == {"Body3": "Box1", "Body1": "Box2", "Body2": "Box4"}
    # saved at schema 11, the ids and the counters are in the file
    path = fileformat.save(document, tmp_path / "ids_v11.jjcad")
    with zipfile.ZipFile(path) as zf:
        saved_manifest, saved = json.loads(zf.read("manifest.json")), json.loads(zf.read("history.json"))
    assert saved_manifest["schema_version"] == 13 == fileformat.SCHEMA_VERSION
    assert [f.get("bodies") for f in saved["features"]] == [["Body3"], ["Body1"], ["Body2"], None, None]
    assert (saved["body_counter"], saved["feature_counter"], saved["id_marks"]) == (3, {"Box": 5, "Fillet": 1, "Sketch": 1}, {"Sketch1": {"L": 3, "d": 1}})
    assert fileformat.load(path).allocate_body_id() == "Body4"
