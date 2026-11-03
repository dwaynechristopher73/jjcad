"""Insert DXF's headless parts (Phase 2 chunk 6 item X4): the sketches it makes, the one undo step, the editor's
insert and its refusal, and the file type File > Open takes through ``register_file_opener`` (API 1.11)."""

from __future__ import annotations

from pathlib import Path

import pytest

from jjcad.core.commands import AddFeatures
from jjcad.core.document import Document
from jjcad.core.registry import FileOpenerSpec, Registry
from jjcad.core.session import Session
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.transform import Similarity
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.insert_tools import MISSING_UNITS, XY, open_dxf, sketch_features, summary, unique_name

DATA = Path(__file__).resolve().parents[2] / "data"


def test_one_sketch_per_layer_names_each_after_its_layer_and_one_undo_step_adds_and_removes_them_all(sketch_registry):
    session = Session(sketch_registry)
    document = Document()
    document.add_feature(SketchFeature("HOLES", Sketch().to_params()))  # a feature already named like a layer
    document.regenerate()
    session.set_document(document)
    drawing = read_dxf(DATA / "r12_bracket.dxf")
    features = sketch_features(document, drawing, Similarity(), drawing.layer_names(), dict(XY), per_layer=True)
    assert [(f.name, len(f.params["entities"])) for f in features] == [("OUTLINE", 7), ("HOLES (2)", 2), ("DETAIL", 2)]
    session.push(AddFeatures(document, features, "Insert DXF"))
    assert [f.name for f in document.features] == ["HOLES", "OUTLINE", "HOLES (2)", "DETAIL"]
    assert all(document.sketches[f.name].report.status == "ok" and document.sketches[f.name].report.dof == 0 for f in features)
    assert session.undo.undo_label() == "Insert DXF"
    session.do_undo()
    assert [f.name for f in document.features] == ["HOLES"]
    session.do_redo()
    assert len(document.features) == 4


def test_single_sketch_holds_the_ticked_layers_and_a_selection_with_nothing_on_it_is_refused(sketch_registry):
    document = Document()
    drawing = read_dxf(DATA / "r12_bracket.dxf")
    (feature,) = sketch_features(document, drawing, Similarity(25.4), ["OUTLINE", "DETAIL"], {"kind": "origin", "name": "XZ"}, per_layer=False)
    assert feature.name == "Sketch1" and len(feature.params["entities"]) == 9 and feature.params["plane"]["name"] == "XZ"
    assert feature.params["entities"][0]["end"] == pytest.approx([60 * 25.4, 0.0])  # the inch scale applied
    with pytest.raises(SketchError, match="has no geometry on the layers ticked"):
        sketch_features(document, drawing, Similarity(), ["NOTES"], dict(XY), per_layer=False)
    assert unique_name("Sketch1", {"Sketch1", "Sketch1 (2)"}) == "Sketch1 (3)"


def test_the_editor_inserts_as_one_undoable_edit_and_refuses_an_empty_selection_leaving_the_sketch_as_it_was(sketch_registry):
    session = Session(sketch_registry)
    document = Document()
    document.add_feature(SketchFeature("Sketch1", Sketch().to_params()))
    document.regenerate()
    session.set_document(document)
    editor = SketchEditor(session, document.features[0])
    session.set_mode("sketch", editor)
    drawing = read_dxf(DATA / "block.dxf")
    assert editor.insert_drawing(drawing, Similarity(1.0, 0.0, False, (5.0, 0.0)), ["NONE"], "Insert DXF") is None
    assert not editor.sketch.entities and "has no geometry on the layers ticked" in editor.message
    made = editor.insert_drawing(drawing, Similarity(1.0, 0.0, False, (5.0, 0.0)), None, "Insert DXF")
    assert made is not None and len(made) == 10 and editor.report.dof == 0
    assert editor.sketch.entities[made[0]].center == pytest.approx((15.0, 10.0))  # the first hole, moved 5 mm along X
    assert session.undo.undo_label() == "Insert DXF (Sketch1)"
    assert "Inserted 10 entities from block.dxf. Skipped 1 text in block.dxf" in summary(drawing, len(made))


@pytest.mark.parametrize("name", ["no_units.dxf", "nested.svg"])
def test_an_inserted_drawing_holding_an_elliptical_arc_reads_fully_constrained(sketch_registry, name):
    """X16 (the explore pass's finding 5, DX2): every inserted curve arrives fixed, so the sketch reads Fully
    constrained; a fixed elliptical arc held as constants left its hidden carrier ellipse's minor radius free."""
    from jjcad.core.sketch.svg import read_svg

    session = Session(sketch_registry)
    document = Document()
    document.add_feature(SketchFeature("Sketch2", Sketch().to_params()))
    document.regenerate()
    session.set_document(document)
    editor = SketchEditor(session, document.features[0])
    session.set_mode("sketch", editor)
    drawing = (read_svg if name.endswith(".svg") else read_dxf)(DATA / name)
    made = editor.insert_drawing(drawing, Similarity(1.0, 0.0, False, (5.0, -5.0)), None, "Insert")
    assert made is not None and any(editor.sketch.entities[e].type == "ellipse_arc" for e in made)
    assert editor.report.label("Sketch2") == "Sketch2: Fully constrained"


def test_open_reads_an_inch_dxf_in_inches_and_a_unit_chosen_for_a_file_with_none_is_named_in_the_message(sketch_registry):
    session = Session(sketch_registry)
    open_dxf(session, str(DATA / "inch_plate.dxf"))
    (feature,) = session.document.features
    corners = {tuple(round(c, 9) for c in e["end"]) for e in feature.params["entities"] if e["type"] == "line"}
    assert corners == {(50.8, 0.0), (50.8, 25.4), (0.0, 25.4), (0.0, 0.0)}  # the 2 x 1 in plate in millimetres
    drawing = read_dxf(DATA / "no_units.dxf")
    assert MISSING_UNITS in summary(drawing, 6)  # read in the design's unit: Fusion's sentence
    chosen = summary(drawing, 6, read_in="cm")
    assert MISSING_UNITS not in chosen and chosen.endswith("no_units.dxf names no units; it was read in centimetres.")


def test_the_construction_layer_comes_back_as_construction_geometry_through_insert_and_open_and_other_layers_stay_normal(sketch_registry, tmp_path):
    """Decision 167: JJ CAD's own export writes construction geometry on the layer "Construction" (X5), and Insert DXF
    and Open of a ``.dxf`` read that layer back as construction, so the round trip keeps it; a DXF layer name is the
    same whatever its case (AutoCAD's), so "CONSTRUCTION" written by another program is read the same way."""
    import ezdxf

    from jjcad.core.sketch.dxf_export import write_dxf

    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_line((40, 0), (40, 20))
    sketch.add_circle((20, 10), 5, "construction")
    sketch.add_line((0, 0), (40, 20), "construction")
    write_dxf(sketch, tmp_path / "own.dxf")
    drawing = read_dxf(tmp_path / "own.dxf")
    assert sorted((e.type, layer, e.linetype) for e, layer in zip(drawing.entities, drawing.layers)) == [
        ("circle", "Construction", "construction"), ("line", "0", "normal"), ("line", "0", "normal"), ("line", "Construction", "construction")]
    document = Document()
    (feature,) = sketch_features(document, drawing, Similarity(), drawing.layer_names(), dict(XY), per_layer=False)  # Insert DXF's Single Sketch
    assert sorted((e["type"], e["linetype"]) for e in feature.params["entities"]) == [("circle", "construction"), ("line", "construction"), ("line", "normal"), ("line", "normal")]
    other = ezdxf.new("R2010")
    other.layers.add("CONSTRUCTION")
    other.layers.add("CUT")
    other.modelspace().add_line((0, 0), (30, 0), dxfattribs={"layer": "CONSTRUCTION"})
    other.modelspace().add_circle((10, 10), 4, dxfattribs={"layer": "CUT"})
    other.saveas(tmp_path / "other.dxf")
    session = Session(sketch_registry)
    open_dxf(session, str(tmp_path / "other.dxf"))  # File > Open of a .dxf
    (opened,) = session.document.features
    assert sorted((e["type"], e["linetype"]) for e in opened.params["entities"]) == [("circle", "normal"), ("line", "construction")]


def test_a_file_opener_matches_its_patterns_whatever_the_case_and_goes_with_its_owner():
    registry = Registry()
    opened: list[str] = []
    registry.register_file_opener(FileOpenerSpec("dxf", "DXF", ("*.dxf",), lambda _session, path: opened.append(path), owner="sketch"))
    assert registry.file_opener_for(r"C:\parts\BRACKET.DXF").id == "dxf"
    assert registry.file_opener_for("bracket.dxf.jjcad") is None and registry.file_opener_for("plate.step") is None
    with pytest.raises(ValueError, match="names no file pattern"):
        registry.register_file_opener(FileOpenerSpec("none", "None", (), lambda *_a: None, owner="sketch"))
    registry.unregister_owner("sketch")
    assert registry.file_openers() == [] and registry.file_opener_for("bracket.dxf") is None
