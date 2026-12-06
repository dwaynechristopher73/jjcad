"""Phase 2.5 item E19 (decisions 250 and 298): an opened STEP model saves as a design with what is made on it, its
bodies kept as the design's base bodies (``base/<id>.brep`` and their record in the history, schema 13), and a design
made by opening a STEP, DXF or SVG file takes the file's own unit when the file states one JJ CAD offers, else the
default unit for new designs; the geometry keeps its true size either way.

The STEP files are read by the real worker, as File > Open reads them. ``tests/data/design_v12.jjcad`` was written by
the schema 12 code (``tests/data/make_design_v12.py``, before the bump). Every file is written inside the test's own
temporary folder (invariant 7)."""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

from jjcad.core import fileformat
from jjcad.core.commands import AddFeature
from jjcad.core.errors import error_of
from jjcad.core.session import Session
from jjcad.core.units import Unit
from jjcad.kernel import step
from jjcad.kernel.topo import volume
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.insert_svg_tools import open_svg
from jjcad.plugins.sketch.insert_tools import open_dxf
from tests.unit.sketch.conftest import plate_sketch
from tests.unit.sketch.test_sketch_on_an_import import top_face
from tests.unit.test_step import write_step

DATA = Path(__file__).resolve().parents[2] / "data"
INCH = 25.4


def faces(document) -> dict[str, list[tuple[str, tuple[float, ...]]]]:
    """Each body's face names with where each face is (its centre, rounded): a name that moved to another face shows."""
    from jjcad.kernel.topo import face_centroid

    return {
        body_id: [(name, tuple(round(c, 6) for c in face_centroid(body.names.shape_of(name)))) for name in body.names.ids("face")]
        for body_id, body in sorted(document.bodies.items())
    }


def test_an_opened_step_model_and_the_sketch_on_its_face_come_back_from_the_saved_design_with_the_step_file_gone(sketch_registry, tmp_path):
    """ROADMAP's test (decision 250)."""
    source = Path(shutil.copy(DATA / "inch_box.step", tmp_path / "bracket.step"))
    session = Session(sketch_registry)
    document = session.open_step(source)
    assert session.title == "bracket.step"  # a design, no longer "(view only)"
    face = top_face(document.bodies["Body1"])
    session.push(AddFeature(document, SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": face}).to_params())))
    assert session.title == "bracket.step*"
    saved = session.save(tmp_path / "bracket.jjcad")  # refused before E19: "open for viewing only"
    assert session.title == "bracket.jjcad" and not session.dirty
    names = faces(document)
    source.unlink()

    other = Session(sketch_registry)
    opened = other.open(saved)
    assert list(opened.bodies) == ["Body1"] and list(opened.base_bodies) == ["Body1"]
    assert volume(opened.bodies["Body1"].shape) == pytest.approx(1 * 2 * 0.5 * INCH**3, rel=1e-6)
    assert [f.name for f in opened.features] == ["Sketch1"] and opened.features[0].params["plane"] == {"kind": "face", "id": face}
    plane = opened.sketches["Sketch1"].plane
    assert plane.normal == pytest.approx((0, 0, 1)) and plane.origin[2] == pytest.approx(0.5 * INCH)
    assert opened.sketches["Sketch1"].report.status == "ok"
    assert faces(opened) == names and opened.bodies["Body1"].created_by == "import:bracket.step"
    assert opened.display_unit is Unit.INCH  # the STEP file's own unit, saved as the design's
    # the history's record of the base bodies: one group for the file, each body with its id and its label
    with zipfile.ZipFile(saved) as archive:
        history = json.loads(archive.read("history.json"))
        assert "base/Body1.brep" in archive.namelist()
    assert history["base"] == [{"source": "bracket.step", "bodies": [{"id": "Body1", "label": "bracket", "healed": False}]}]
    # a body a later step makes is numbered after the model's, in the reopened design too
    from jjcad.plugins.solid.features import BoxFeature

    other.push(AddFeature(opened, BoxFeature("Box1", {"length": 10.0, "width": 10.0, "height": 10.0})))
    assert sorted(opened.bodies) == ["Body1", "Body2"]
    again = other.save()
    assert sorted(fileformat.load(again).bodies) == ["Body1", "Body2"]


def test_a_step_file_with_several_bodies_is_one_base_group_and_each_face_keeps_its_name_through_save_and_reload(sketch_registry, tmp_path):
    """Confirm row U123: one base group holding every imported body. Each body's member is its own: a face's name is
    on the same face after the reload (seen failing with the members handed to the bodies in another order)."""
    session = Session(sketch_registry)
    document = session.open_step(DATA / "two_boxes.step")
    assert sorted(document.base_bodies) == ["Body1", "Body2"]
    before = faces(document)
    assert before["Body1"] != before["Body2"]
    saved = session.save(tmp_path / "pair.jjcad")
    history = json.loads(zipfile.ZipFile(saved).read("history.json"))
    assert [(group["source"], [body["id"] for body in group["bodies"]]) for group in history["base"]] == [("two_boxes.step", ["Body1", "Body2"])]
    opened = fileformat.load(saved)
    assert faces(opened) == before
    assert {body_id: round(volume(body.shape), 6) for body_id, body in opened.bodies.items()} == {
        body_id: round(volume(body.shape), 6) for body_id, body in document.bodies.items()
    }
    # saving the reopened design again writes the same bytes: nothing of the base bodies depends on the session
    assert fileformat.save(opened, tmp_path / "again.jjcad").read_bytes() == saved.read_bytes()


def test_a_recovery_copy_holds_the_base_bodies(sketch_registry, tmp_path):
    """The base bodies are the truth for bodies no feature makes, no cache: a recovery copy carries them (S181 (10))."""
    session = Session(sketch_registry)
    document = session.open_step(DATA / "inch_box.step")
    copy = fileformat.write_copy(document, tmp_path / "copy.jjcad", {"path": ""})
    with zipfile.ZipFile(copy) as archive:
        assert "base/Body1.brep" in archive.namelist() and not any(name.startswith("bodies/") for name in archive.namelist())
    opened = fileformat.load(copy)
    assert list(opened.bodies) == ["Body1"] and volume(opened.bodies["Body1"].shape) == pytest.approx(volume(document.bodies["Body1"].shape))


def test_a_design_whose_base_body_is_not_in_the_file_is_refused_in_plain_words(sketch_registry, tmp_path):
    session = Session(sketch_registry)
    session.open_step(DATA / "inch_box.step")
    saved = session.save(tmp_path / "whole.jjcad")
    cut = tmp_path / "cut.jjcad"
    with zipfile.ZipFile(saved) as whole, zipfile.ZipFile(cut, "w") as part:
        for name in whole.namelist():
            if not name.startswith("base/"):
                part.writestr(name, whole.read(name))
    with pytest.raises(fileformat.FileFormatError) as refused:
        fileformat.load(cut)
    assert (
        str(refused.value) == "cut.jjcad was not opened: it does not hold Body1, a body of the model from inch_box.step. The file is damaged or was cut short."
    )
    assert refused.value.code == "file.check"


def test_a_design_whose_record_gives_a_base_bodys_id_twice_or_to_a_feature_too_is_refused(sketch_registry, tmp_path):
    """The design's own check (item E25) reads the base bodies' record: an id is one body's."""
    from jjcad.plugins.solid.features import BoxFeature

    session = Session(sketch_registry)
    document = session.open_step(DATA / "two_boxes.step")
    session.push(AddFeature(document, BoxFeature("Box1", {"length": 10.0, "width": 10.0, "height": 10.0})))
    saved = session.save(tmp_path / "pair.jjcad")
    assert document.check() == [] and document.features[0].body_ids == ["Body3"]

    def rewritten(name: str, change) -> Path:
        out = tmp_path / name
        with zipfile.ZipFile(saved) as whole, zipfile.ZipFile(out, "w") as part:
            for member in whole.namelist():
                data = whole.read(member)
                if member == "history.json":
                    history = json.loads(data)
                    change(history)
                    data = json.dumps(history).encode("utf-8")
                part.writestr(member, data)
        return out

    def twice(history):
        history["base"][0]["bodies"][1]["id"] = "Body1"

    def a_features_too(history):
        history["features"][0]["bodies"] = ["Body2"]

    with pytest.raises(fileformat.FileFormatError) as refused:
        fileformat.load(rewritten("twice.jjcad", twice))
    assert refused.value.code == "file.check"
    assert error_of(refused.value).detail.splitlines()[0] == "Body1 is recorded twice among the bodies of the opened model."
    with pytest.raises(fileformat.FileFormatError) as refused:
        fileformat.load(rewritten("both.jjcad", a_features_too))
    assert "Body2 is both a body of the opened model and made by Box1." in error_of(refused.value).detail.splitlines()
    # a body held that the record does not name (no file gives this: the record makes both), said by the check all the same
    document.base_bodies["Body9"] = document.base_bodies["Body1"]
    assert document.check() == ["The record of the opened model's bodies does not name the bodies the design holds."]


def test_a_history_that_records_base_bodies_is_not_read_without_the_file_that_holds_them(sketch_registry):
    """``Document.deserialize`` alone cannot make a base body: its shape is the file's member."""
    from jjcad.core.document import BaseGroup, Body, Document

    session = Session(sketch_registry)
    history = session.open_step(DATA / "inch_box.step").serialize()
    with pytest.raises(ValueError) as refused:
        Document.deserialize(history)
    assert str(refused.value) == "This design holds the bodies of an opened model, which are read from its file." and refused.value.code == "file.format"
    # a body and a group as they are made with nothing said: no label, not healed, no bodies
    plain = Body("Body1", session.document.bodies["Body1"].shape)
    assert (plain.label, plain.healed) == ("", False) and BaseGroup("part.step").body_ids == []
    assert history["base"] == [{"source": "inch_box.step", "bodies": [{"id": "Body1", "label": "inch_box", "healed": False}]}]


def test_an_older_file_opens_through_the_migration(sketch_registry, tmp_path):
    with zipfile.ZipFile(DATA / "design_v12.jjcad") as archive:
        assert json.loads(archive.read("manifest.json"))["schema_version"] == 12
        assert "base" not in json.loads(archive.read("history.json"))
        manifest, history = fileformat.migrate(json.loads(archive.read("manifest.json")), json.loads(archive.read("history.json")))
    assert fileformat.SCHEMA_VERSION == 13 == manifest["schema_version"] and history["base"] == []
    document = fileformat.load(DATA / "design_v12.jjcad")
    assert [(f.name, f.body_ids) for f in document.features] == [("Box1", ["Body1"]), ("Fillet1", [])]
    assert list(document.bodies) == ["Body1"] and document.base_bodies == {}
    saved = fileformat.save(document, tmp_path / "now.jjcad")
    with zipfile.ZipFile(saved) as archive:
        assert json.loads(archive.read("manifest.json"))["schema_version"] == 13
        assert json.loads(archive.read("history.json"))["base"] == []


# -- the opened file's unit (decision 298, Confirm row U124) ----------------------------------------------------------


def test_the_step_reader_reports_the_files_own_unit(tmp_path):
    """The worker's answer names the unit the file states, where it named the unit the shapes were converted to."""
    box = BRepPrimAPI_MakeBox(1.0, 1.0, 1.0).Shape()
    assert step.read_step(DATA / "inch_box.step").unit == "inch"  # written by hand: CONVERSION_BASED_UNIT('INCH', ...)
    assert step.read_step(write_step(tmp_path / "mm.step", box)).unit == "millimetre"
    assert step.read_step(write_step(tmp_path / "ft.step", box, unit="FT")).unit == "foot"
    assert step.read_step(write_step(tmp_path / "mile.step", box, unit="MI")).unit == "mile"


@pytest.mark.parametrize(
    ("written", "default", "unit", "side_mm"),
    [("INCH", "mm", Unit.INCH, INCH), ("MM", "in", Unit.MM, 1.0), ("CM", "mm", Unit.CM, 10.0), ("MI", "cm", Unit.CM, 1609344.0)],
    ids=["an inch file", "a millimetre file", "a centimetre file", "a mile file: a unit JJ CAD does not offer"],
)
def test_a_step_file_opens_as_a_design_in_its_own_unit_at_true_size(sketch_registry, tmp_path, written, default, unit, side_mm):
    session = Session(sketch_registry)
    session.preferences.set("default_design_unit", default)
    document = session.open_step(write_step(tmp_path / "cube.step", BRepPrimAPI_MakeBox(1.0, 1.0, 1.0).Shape(), unit=written))
    assert volume(document.bodies["Body1"].shape) == pytest.approx(side_mm**3, rel=1e-6)  # a cube of one of the file's units
    assert document.display_unit is unit


def test_an_inch_dxf_opens_as_an_inch_design_and_one_with_no_unit_takes_the_default_unit(sketch_registry):
    session = Session(sketch_registry)
    open_dxf(session, str(DATA / "inch_plate.dxf"))
    (feature,) = session.document.features
    corners = {tuple(round(c, 9) for c in e["end"]) for e in feature.params["entities"] if e["type"] == "line"}
    assert corners == {(50.8, 0.0), (50.8, 25.4), (0.0, 25.4), (0.0, 0.0)}  # the 2 x 1 in plate at its true size
    assert session.document.display_unit is Unit.INCH
    # A file that names no unit is read in the design's unit, which is the default unit for new designs (S186 (5)): its
    # numbers are that many of the unit, so the drawing is 10 times the size under centimetres that it is under millimetres.
    widest = {}
    for default in ("mm", "cm", "in"):
        session.preferences.set("default_design_unit", default)
        open_dxf(session, str(DATA / "no_units.dxf"))
        assert session.document.display_unit is Unit(default)
        xs = [c for e in session.document.features[0].params["entities"] if e["type"] == "line" for c in (e["start"][0], e["end"][0])]
        widest[default] = max(xs) - min(xs)
    assert widest["mm"] > 0 and widest["cm"] == pytest.approx(10 * widest["mm"]) and widest["in"] == pytest.approx(25.4 * widest["mm"])
    open_dxf(session, str(DATA / "inch_plate.dxf"))  # a file that names its unit, under the same default: inches, at true size
    assert session.document.display_unit is Unit.INCH
    corners = {tuple(round(c, 9) for c in e["end"]) for e in session.document.features[0].params["entities"] if e["type"] == "line"}
    assert corners == {(50.8, 0.0), (50.8, 25.4), (0.0, 25.4), (0.0, 0.0)}
    session.preferences.set("default_design_unit", "mm")
    open_dxf(session, str(DATA / "r12_bracket.dxf"))  # an R12 file names no unit
    assert session.document.display_unit is Unit.MM


def test_an_svg_sized_in_a_unit_opens_as_a_design_in_it_and_one_in_pixels_takes_the_default_unit(sketch_registry, tmp_path):
    session = Session(sketch_registry)
    session.preferences.set("default_design_unit", "in")
    open_svg(session, str(DATA / "inkscape_mm.svg"))  # width="100mm" height="60mm"
    assert session.document.display_unit is Unit.MM and len(session.document.features) == 1
    open_svg(session, str(DATA / "pixels.svg"))  # width="96" height="48": user units, which name none
    assert session.document.display_unit is Unit.INCH
    session.preferences.set("default_design_unit", "mm")
    inch = tmp_path / "inch.svg"
    inch.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="2in" height="1in" viewBox="0 0 2 1"><rect x="0" y="0" width="2" height="1"/></svg>', encoding="utf-8"
    )
    open_svg(session, str(inch))
    assert session.document.display_unit is Unit.INCH
    xs = [c for e in session.document.features[0].params["entities"] if e["type"] == "line" for c in (e["start"][0], e["end"][0])]
    assert max(xs) - min(xs) == pytest.approx(2 * INCH)  # at its true size
    mixed = tmp_path / "mixed.svg"  # the width's unit is the file's, the height's only where the width names none
    mixed.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="50.8mm" height="1in" viewBox="0 0 2 1"><rect x="0" y="0" width="2" height="1"/></svg>', encoding="utf-8"
    )
    open_svg(session, str(mixed))
    assert session.document.display_unit is Unit.MM
    tall = tmp_path / "tall.svg"
    tall.write_text('<svg xmlns="http://www.w3.org/2000/svg" height="1in" viewBox="0 0 2 1"><rect x="0" y="0" width="2" height="1"/></svg>', encoding="utf-8")
    open_svg(session, str(tall))
    assert session.document.display_unit is Unit.INCH
    points = tmp_path / "points.svg"  # a unit JJ CAD does not offer for a design
    points.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="72pt" height="72pt" viewBox="0 0 72 72"><rect x="0" y="0" width="72" height="72"/></svg>',
        encoding="utf-8",
    )
    open_svg(session, str(points))
    assert session.document.display_unit is Unit.MM


# -- the review's findings (round 1) ----------------------------------------------------------------------------------


def test_the_names_e19_retired_still_answer_until_api_2(sketch_registry):
    """Architecture rule 7: what an add-on could read at API 1.38 is deprecated for a major version before it goes.
    ``Session.can_save``, ``Document.view_only`` and the code ``file.view_only`` answer as they would for a design
    that saves."""
    from jjcad import api
    from jjcad.core.errors import coded

    assert api.API_MAJOR == 1, "API 2 is where the deprecated names go: remove can_save, view_only and file.view_only, and this test"
    session = Session(sketch_registry)
    assert session.can_save is True and session.document.view_only is False
    document = session.open_step(DATA / "inch_box.step")
    assert session.can_save is True and document.view_only is False
    assert "view_only" not in vars(document)  # read only: nothing sets it, and the save has nothing to hold
    with pytest.raises(AttributeError):
        document.view_only = True
    assert "Deprecated" in api.ERROR_CODES["file.view_only"] and "API 2" in api.ERROR_CODES["file.view_only"]
    assert coded(ValueError("an add-on's own use of the code"), "file.view_only").code == "file.view_only"


def test_a_save_and_a_recovery_copy_write_the_base_bodies_bytes_as_read_and_ask_the_kernel_for_none(sketch_registry, tmp_path, monkeypatch):
    """The base bodies never change, so their BREP is kept as it was read (the worker's at an import, the member's at an
    open) and written again as it is: a save or a recovery copy, which run on the window's thread, serialize no base
    body, and an untouched base body is not written a second time into the bodies' cache."""
    session = Session(sketch_registry)
    document = session.open_step(DATA / "two_boxes.step")
    asked: list[str] = []
    real = fileformat.shape_to_brep
    monkeypatch.setattr(fileformat, "shape_to_brep", lambda shape: asked.append("brep") or real(shape))
    copy = fileformat.write_copy(document, tmp_path / "copy.jjcad", {"path": ""})
    saved = session.save(tmp_path / "pair.jjcad")
    assert asked == [], "no body was serialized again"
    with zipfile.ZipFile(saved) as archive:
        names = archive.namelist()
        members = {name: archive.read(name) for name in names if name.startswith("base/")}
        assert json.loads(archive.read("manifest.json"))["bodies"] == []
    assert sorted(members) == ["base/Body1.brep", "base/Body2.brep"] and not any(name.startswith("bodies/") for name in names)
    assert {f"base/{body.id}.brep": body.brep for body in document.base_bodies.values()} == members
    with zipfile.ZipFile(copy) as archive:
        assert {name: archive.read(name) for name in archive.namelist() if name.startswith("base/")} == members
    # the reopened design keeps the bytes too, and a body a feature has changed is in the cache as before
    opened = Session(sketch_registry)
    again = opened.open(saved)
    assert {f"base/{body.id}.brep": body.brep for body in again.base_bodies.values()} == members
    edge = sorted(again.bodies["Body1"].names.ids("edge"))[0]
    from jjcad.plugins.solid.features import FilletFeature

    opened.push(AddFeature(again, FilletFeature("Fillet1", {"body": "Body1", "edges": [edge], "radius": 1.0})))
    rounded = opened.save()
    assert asked == ["brep"], "only the body the fillet changed was serialized, for the cache"
    with zipfile.ZipFile(rounded) as archive:
        assert sorted(name for name in archive.namelist() if name.endswith(".brep")) == ["base/Body1.brep", "base/Body2.brep", "bodies/Body1.brep"]
    # without a regeneration the open shows the cache's bodies over the base bodies
    cached = fileformat.load(rounded, regenerate=False)
    assert sorted(cached.bodies) == ["Body1", "Body2"] and cached.bodies["Body2"] is cached.base_bodies["Body2"]
    assert volume(cached.bodies["Body1"].shape) < volume(cached.base_bodies["Body1"].shape)
    # and an edge of a base body keeps its name through the save: the fillet finds its edge again at the reopen
    back = fileformat.load(rounded)
    assert volume(back.bodies["Body1"].shape) == pytest.approx(volume(cached.bodies["Body1"].shape)) and back.features[0].params["edges"] == [edge]


@pytest.mark.timing
def test_copying_and_saving_a_model_of_many_bodies_is_quick_and_the_open_is_measured(sketch_registry, tmp_path):
    """What could stall the window (architecture rule 12): a recovery copy is written while the person works, a save
    at Ctrl+S, both on the window's thread. With the bodies' bytes kept neither grows with the model beyond writing
    them out. The faster of two timings is judged (decision 168), the tier keyed on the hosted runner; the open's
    figure is printed (its naming of every face, edge and vertex is still the window's: for the planner chat)."""
    import os
    import time

    from OCP.BRep import BRep_Builder
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS_Compound

    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    for i in range(200):
        builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(i * 30.0, 0, 0), 10.0, 10.0, 10.0).Shape())
    session = Session(sketch_registry)
    document = session.open_step(write_step(tmp_path / "many.step", compound))
    assert len(document.base_bodies) == 200

    def timed(work) -> tuple[float, float]:
        took = []
        for _ in range(2):
            start = time.perf_counter()
            work()
            took.append(time.perf_counter() - start)
        return min(took), max(took)

    copy, copy_slow = timed(lambda: fileformat.write_copy(document, tmp_path / "copy.jjcad", {"path": ""}))
    save, save_slow = timed(lambda: fileformat.save(document, tmp_path / "many.jjcad"))
    opened, opened_slow = timed(lambda: fileformat.load(tmp_path / "many.jjcad"))
    limit = 1.5 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else 0.5
    print(
        f"\n200 base bodies: a recovery copy {copy * 1000:.0f} ms, a save {save * 1000:.0f} ms (the slower {copy_slow * 1000:.0f} and {save_slow * 1000:.0f} ms; the limit {limit:g} s each); the open {opened * 1000:.0f} ms (the slower {opened_slow * 1000:.0f} ms, not judged)"
    )
    assert copy < limit and save < limit


def test_a_base_record_that_does_not_read_or_a_member_that_is_damaged_is_refused_in_plain_words(sketch_registry, tmp_path):
    session = Session(sketch_registry)
    session.open_step(DATA / "inch_box.step")
    saved = session.save(tmp_path / "whole.jjcad")

    def rewritten(name: str, history_change=None, member: bytes | None = None) -> Path:
        out = tmp_path / name
        with zipfile.ZipFile(saved) as whole, zipfile.ZipFile(out, "w") as part:
            for item in whole.namelist():
                data = whole.read(item)
                if item == "history.json" and history_change is not None:
                    history = json.loads(data)
                    history_change(history)
                    data = json.dumps(history).encode("utf-8")
                if item == "base/Body1.brep" and member is not None:
                    data = member
                part.writestr(item, data)
        return out

    def no_id(history):
        del history["base"][0]["bodies"][0]["id"]

    def not_a_list(history):
        history["base"] = {"source": "inch_box.step"}

    for name, change in (("no_id.jjcad", no_id), ("not_a_list.jjcad", not_a_list)):
        with pytest.raises(fileformat.FileFormatError) as refused:
            fileformat.load(rewritten(name, change))
        assert str(refused.value) == f"{name} was not opened: its record of the opened model's bodies does not read. The file is damaged."
        assert refused.value.code == "file.check"
    with pytest.raises(fileformat.FileFormatError) as refused:
        fileformat.load(rewritten("garbage.jjcad", member=b"not a shape at all"))
    assert str(refused.value) == "garbage.jjcad was not opened: Body1, a body of the model from inch_box.step, does not read. The file is damaged."
    assert refused.value.code == "file.check"
    # a member whose bytes are not the ones the archive's own checksum was made from (a disk fault, a cut transfer)
    marker = b"JJCAD-E19-MEMBER-" * 8
    flipped = tmp_path / "flipped.jjcad"
    with zipfile.ZipFile(saved) as whole, zipfile.ZipFile(flipped, "w", zipfile.ZIP_STORED) as part:
        for item in whole.namelist():
            part.writestr(item, marker if item == "base/Body1.brep" else whole.read(item))
    data = flipped.read_bytes()
    assert data.count(marker) == 1
    flipped.write_bytes(data.replace(marker, b"X" + marker[1:]))
    with pytest.raises(fileformat.FileFormatError) as refused:
        fileformat.load(flipped)
    assert str(refused.value) == "flipped.jjcad was not opened: Body1, a body of the model from inch_box.step, does not read. The file is damaged."
    assert refused.value.code == "file.check" and "CRC" in error_of(refused.value).detail
    # the history's own reader says the same of a record that does not read, in its own words (the file's reader names the file)
    from jjcad.core.document import Document

    history = session.document.serialize()
    history["base"][0]["bodies"] = "Body1"
    with pytest.raises(ValueError) as unread:
        Document.deserialize(history, None, lambda *record: None)
    assert str(unread.value) == "The record of the opened model's bodies does not read." and unread.value.code == "file.check"


def test_the_recovery_copy_of_an_opened_step_model_is_named_after_its_file(sketch_registry):
    """Recover Documents lists a copy by its design's name: an unsaved design made from bracket.step is not Untitled."""
    session = Session(sketch_registry)
    document = session.open_step(DATA / "inch_box.step")
    face = top_face(document.bodies["Body1"])
    session.push(AddFeature(document, SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": face}).to_params())))
    written = session.recovery.write()
    assert written is not None and fileformat.read_copy(written)["name"] == "inch_box.step"
    session.recovery.saved()  # the test's own copy goes
