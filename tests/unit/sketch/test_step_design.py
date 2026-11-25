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
    with pytest.raises(fileformat.FileFormatError, match=r"cut\.jjcad was not opened: it does not hold Body1, a body of the model from inch_box\.step"):
        fileformat.load(cut)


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

    with pytest.raises(fileformat.FileFormatError, match="Body1 is recorded twice among the bodies of the opened model") as refused:
        fileformat.load(rewritten("twice.jjcad", twice))
    assert refused.value.code == "file.check"
    with pytest.raises(fileformat.FileFormatError, match="Body2 is both a body of the opened model and made by Box1"):
        fileformat.load(rewritten("both.jjcad", a_features_too))


def test_an_older_file_opens_through_the_migration(sketch_registry, tmp_path):
    with zipfile.ZipFile(DATA / "design_v12.jjcad") as archive:
        assert json.loads(archive.read("manifest.json"))["schema_version"] == 12
        assert "base" not in json.loads(archive.read("history.json"))
    assert fileformat.SCHEMA_VERSION == 13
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
    for default in ("mm", "cm"):
        session.preferences.set("default_design_unit", default)
        open_dxf(session, str(DATA / "no_units.dxf"))
        assert session.document.display_unit is Unit(default)
    session.preferences.set("default_design_unit", "in")
    open_dxf(session, str(DATA / "inch_plate.dxf"))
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
    points = tmp_path / "points.svg"  # a unit JJ CAD does not offer for a design
    points.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="72pt" height="72pt" viewBox="0 0 72 72"><rect x="0" y="0" width="72" height="72"/></svg>',
        encoding="utf-8",
    )
    open_svg(session, str(points))
    assert session.document.display_unit is Unit.MM
