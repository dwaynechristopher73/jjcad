"""The migration chain (rule 6). Version 1 had no predecessors, so the
first test exercises the machinery with a stand-in version 0; chunk 3's
bump to version 2 (expressions and parameters) opens the committed schema 1
samples ``tests/data/box_v1.jjcad`` and ``tests/data/unsolvable_sketch.jjcad``;
chunk 4's bump to version 4 (the new sketch types) opens
``tests/data/sketch_v3.jjcad``."""

import json
import zipfile
from pathlib import Path

import pytest

from jjcad.core import fileformat


def _write_file(path, manifest, history):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("history.json", json.dumps(history))
    return path


def test_current_schema_needs_no_migration():
    manifest, history = fileformat.migrate({"schema_version": fileformat.SCHEMA_VERSION}, {"x": 1})
    assert manifest["schema_version"] == fileformat.SCHEMA_VERSION
    assert history == {"x": 1}


def test_missing_migration_is_an_error():
    with pytest.raises(fileformat.FileFormatError, match="No migration"):
        fileformat.migrate({"schema_version": 0}, {})


def test_migration_chain_opens_older_sample(registry, tmp_path, monkeypatch):
    # Pretend version 0 stored the feature list under "steps" with bare dicts.
    def migrate_v0_to_v1(manifest, history):
        history = dict(history)
        history["features"] = history.pop("steps", [])
        history.setdefault("parameters", {})
        return manifest, history

    monkeypatch.setitem(fileformat.MIGRATIONS, 0, migrate_v0_to_v1)
    sample = _write_file(
        tmp_path / "v0.jjcad",
        {"schema_version": 0, "settings": {"display_unit": "in"}},
        {"steps": [{"type": "Box", "name": "Box1", "params": {"length": 1, "width": 2, "height": 3}}]},
    )
    doc = fileformat.load(sample)
    assert [f.name for f in doc.features] == ["Box1"]
    assert doc.display_unit.value == "in"
    assert "Body1" in doc.bodies


# -- schema 1 to 2 (Phase 2 chunk 3: expressions and parameters) ----------------------

DATA = Path(__file__).resolve().parents[1] / "data"


def test_schema_is_13_and_every_older_one_has_its_migration():
    assert fileformat.SCHEMA_VERSION == 13  # the base bodies (Phase 2.5 item E19); 12: the owner of each saved feature (item E12)
    assert set(fileformat.MIGRATIONS) == set(range(1, 13))


def test_v1_box_sample_opens_and_regenerates_the_same_box(registry):
    from jjcad.core.sample import sample_document
    from jjcad.kernel import topo

    doc = fileformat.load(DATA / "box_v1.jjcad")
    assert doc.parameters["L"] == {"expr": "40", "value": 40.0, "unit": "mm", "comment": ""}
    assert doc.parameters["R"] == {"expr": "2", "value": 2.0, "unit": "mm", "comment": ""}
    assert doc.dimension_counter == 0
    fresh = sample_document(registry)
    assert topo.volume(doc.bodies["Body1"].shape) == pytest.approx(topo.volume(fresh.bodies["Body1"].shape))
    assert "F:Fillet1:Box1:front+Box1:top" in doc.bodies["Body1"].names


def test_v1_unsolvable_sketch_opens_through_the_migration_with_the_same_label(registry):
    from jjcad.core.plugins import PluginManager

    PluginManager(registry).load("jjcad.plugins.sketch", "builtin")
    with zipfile.ZipFile(DATA / "unsolvable_sketch.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 1
    doc = fileformat.load(DATA / "unsolvable_sketch.jjcad")
    assert doc.sketches["Sketch1"].report.label("Sketch1") == "Sketch1: Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)"
    assert [(m.name, m.expr, m.value, m.unit, m.driven) for m in doc.model_parameters()] == [("d1", "40.0", 40.0, "mm", False), ("d2", "45.0", 45.0, "mm", False)]
    assert doc.dimension_counter == 2


def test_v1_to_v2_renumbers_dimension_ids_that_clash_across_sketches():
    history = {
        "parameters": {"L": 40.0},
        "features": [
            {"type": "Sketch", "name": "Sketch1", "params": {"dimensions": [{"id": "d1", "type": "distance", "refs": ["L1.start", "L1.end"], "value": 40.0, "expr": "40.0", "driven": False}], "next_ids": {"L": 1, "d": 1}}},
            {"type": "Sketch", "name": "Sketch2", "params": {"dimensions": [{"id": "d1", "type": "radius", "refs": ["C1"], "value": 5.0, "expr": "5.0", "driven": False}, {"id": "d2", "type": "angle", "refs": ["L1", "L2"], "value": 30.0, "expr": "30.0", "driven": True}], "next_ids": {"d": 2}}},
        ],
    }
    manifest, migrated = fileformat.migrate({"schema_version": 1}, history)
    assert manifest["schema_version"] == 13  # the chain runs on to schema 13 (the base bodies, item E19; the owner of each saved feature, item E12; the ids of Phase 2.5 item E2; before it: chunk 4's sketch types, the sketch origin, chunk 5's constraint params, the offset dimension's reference, the pattern type, a parameter's own unit and a design's unit in cm, m or ft)
    assert migrated["parameters"] == {"L": {"expr": "40", "value": 40.0, "unit": "mm", "comment": ""}} and migrated["parameter_order"] == ["L"]
    first, second = migrated["features"]
    assert [d["id"] for d in first["params"]["dimensions"]] == ["d1"]
    assert [(d["id"], d["comment"]) for d in second["params"]["dimensions"]] == [("d2", ""), ("d3", "")]
    assert second["params"]["next_ids"]["d"] == 3
    assert migrated["dimension_counter"] == 3


# -- schema 3: the parameters' creation order (Dwayne's chunk 3 finding 5) --------------------------


def test_v2_sample_opens_through_the_migration_with_the_order_it_has(registry):
    """A v2 file was written with sorted keys, so its parameters come back sorted: nothing better is in the file."""
    doc = fileformat.load(DATA / "params_v2.jjcad")
    assert list(doc.parameters) == ["H", "L", "R", "W", "width"]
    assert doc.parameters.value("width") == 50.8 and "Body1" in doc.bodies


def test_parameters_keep_their_creation_order_through_a_round_trip(registry, tmp_path):
    from jjcad.core.sample import sample_document

    doc = sample_document(registry)
    doc.parameters["width"] = 50.8
    doc.parameters["alpha"] = 1.0
    assert list(doc.parameters) == ["L", "W", "H", "R", "width", "alpha"]
    fileformat.save(doc, tmp_path / "params.jjcad")
    again = fileformat.load(tmp_path / "params.jjcad")
    assert list(again.parameters) == ["L", "W", "H", "R", "width", "alpha"]
    assert [m.name for m in again.model_parameters()] == [m.name for m in doc.model_parameters()]


# -- schema 4: the chunk 4 sketch types (Phase 2 chunk 4 item 3) --------------------------------------


def _sketch_registry(registry):
    from jjcad.core.plugins import PluginManager

    PluginManager(registry).load("jjcad.plugins.sketch", "builtin")


def test_v3_sketch_sample_opens_through_the_migration_and_regenerates_the_same_sketch(registry):
    """``tests/data/sketch_v3.jjcad`` was written by the schema 3 code at 70ad420
    (``make_sketch_v3.py`` run in a clean checkout); schema 4 changes nothing in it."""
    import sys

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "sketch_v3.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 3
    doc = fileformat.load(DATA / "sketch_v3.jjcad")
    assert list(doc.parameters) == ["L", "W", "H", "R", "width"] and doc.parameters.value("width") == 40.0
    result = doc.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: 6 degrees of freedom"
    sys.path.insert(0, str(DATA))
    try:
        from make_sketch_v3 import build_sketch
    finally:
        sys.path.remove(str(DATA))
    fresh = Document()
    fresh.parameters["width"] = 40.0
    fresh.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    fresh.note_dimension_ids()
    fresh.regenerate()
    loaded, made = doc.features[-1].params, fresh.features[-1].params
    assert loaded["entities"] == made["entities"] and loaded["constraints"] == made["constraints"]
    assert [(d["id"], d["type"], d["expr"], d["driven"]) for d in loaded["dimensions"]] == [("d1", "distance", "width", False), ("d2", "distance", "25.0", False), ("d3", "diameter", "8.0", False), ("d4", "angle", "90.0", True)]
    assert sorted(result.edges) == sorted(fresh.sketches["Sketch1"].edges) == ["A1", "C1", "L1", "L2", "L3", "L4", "P1"]


def test_schema_4_round_trips_every_chunk_4_kind_byte_for_byte(registry, tmp_path):
    import math

    from jjcad.core.document import Document
    from jjcad.core.sketch.curve_types import make_spline
    from jjcad.core.sketch.model import BSpline, Ellipse, Sketch, Text
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    sketch = Sketch()
    sketch._add(Ellipse(sketch.new_id("ellipse"), "normal", center=(0, 0), major=30, minor=15, angle=math.radians(30)))
    make_spline(sketch, [(0, 40), (20, 50), (40, 35), (60, 48)])
    sketch._add(BSpline(sketch.new_id("bspline"), "normal", poles=[(0, -40), (10, -30), (20, -40)], knots=[0.0, 1.0], mults=[3, 3], degree=2))
    sketch._add(Text(sketch.new_id("text"), "normal", corner=(70, 0), opposite=(110, 12), string="JJ"))
    sketch.add_arc((-60, 0), 10, 0.0, math.radians(60))
    sketch.add_point((-80, 0))
    for i in range(3):
        a0, a1 = 2 * math.pi * i / 3, 2 * math.pi * (i + 1) / 3
        sketch.add_line((-80 + 10 * math.cos(a0), 10 * math.sin(a0)), (-80 + 10 * math.cos(a1), 10 * math.sin(a1)))
    sketch.add_constraint("polygon", ["P1", "L1", "L2", "L3"])
    sketch.add_dimension("sweep", ["A1"], 60.0, dimension_id="d1")
    sketch.dimensions["d1"].name = "opening"
    doc = Document()
    doc.features.append(SketchFeature("Sketch1", sketch.to_params()))
    doc.note_dimension_ids()
    doc.regenerate()
    first, second = tmp_path / "a.jjcad", tmp_path / "b.jjcad"
    fileformat.save(doc, first)
    again = fileformat.load(first)
    fileformat.save(again, second)
    assert first.read_bytes() == second.read_bytes()
    params = again.features[0].params
    assert [e["type"] for e in params["entities"]] == ["ellipse", "spline", "bspline", "text", "arc", "point", "line", "line", "line"]
    assert params["dimensions"][0]["name"] == "opening" and params["constraints"][0]["type"] == "polygon"
    with zipfile.ZipFile(first) as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == fileformat.SCHEMA_VERSION


# -- schema 5: the sketch origin as a point reference (Phase 2 chunk 4 session 4g, fix 6) ----------


def test_v4_sketch_sample_opens_through_the_migration_with_nothing_joined_to_the_origin(registry):
    """``tests/data/sketch_v4.jjcad`` was written by the schema 4 code at b5776d3
    (``make_sketch_v4.py``, before fix 6 touched the code); its rectangle corner
    and its line start lie on the origin, and schema 5 joins neither to it."""
    import sys

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "sketch_v4.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 4
    doc = fileformat.load(DATA / "sketch_v4.jjcad")
    result = doc.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: 15 degrees of freedom"  # as written: the line's start still free
    sys.path.insert(0, str(DATA))
    try:
        from make_sketch_v4 import build_sketch
    finally:
        sys.path.remove(str(DATA))
    fresh = Document()
    fresh.parameters["width"] = 40.0
    fresh.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    fresh.note_dimension_ids()
    fresh.regenerate()
    loaded, made = doc.features[-1].params, fresh.features[-1].params
    assert loaded["entities"] == made["entities"] and loaded["constraints"] == made["constraints"]
    assert not any("origin" in c["refs"] for c in loaded["constraints"])
    assert sorted(result.edges) == ["A1", "C1", "E1", "L1", "L2", "L3", "L4", "L5", "P1"]


def test_schema_5_keeps_a_point_joined_to_the_origin_through_a_round_trip(registry, tmp_path):
    from jjcad.core.document import Document
    from jjcad.core.sketch.model import Sketch
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (30.0, 20.0))
    sketch.add_constraint("coincident", ["origin", "L1.start"], badge=False)
    doc = Document()
    doc.features.append(SketchFeature("Sketch1", sketch.to_params()))
    doc.regenerate()
    path = tmp_path / "origin.jjcad"
    fileformat.save(doc, path)
    again = fileformat.load(path)
    assert [c["refs"] for c in again.features[0].params["constraints"]] == [["origin", "L1.start"]]
    assert again.sketches["Sketch1"].report.label("Sketch1") == "Sketch1: 2 degrees of freedom"


# -- schema 6: a constraint's params (Phase 2 chunk 5 item 2) ----------------------------------------


def test_v5_sketch_sample_opens_through_the_migration_with_every_constraint_params_empty(registry):
    """``tests/data/sketch_v5.jjcad`` was written by the schema 5 code at e2aadbb
    (``make_sketch_v5.py`` run before the bump, ``jjcad`` unchanged in the tree);
    schema 6 reads every constraint in it with empty ``params`` and writes none."""
    import sys

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "sketch_v5.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 5
    doc = fileformat.load(DATA / "sketch_v5.jjcad")
    result = doc.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: 30 degrees of freedom"  # as written by the schema 5 code
    sys.path.insert(0, str(DATA))
    try:
        from make_sketch_v5 import build_sketch
    finally:
        sys.path.remove(str(DATA))
    fresh = Document()
    fresh.parameters["width"] = 40.0
    fresh.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    fresh.note_dimension_ids()
    fresh.regenerate()
    loaded, made = doc.features[-1].params, fresh.features[-1].params
    assert loaded["entities"] == made["entities"] and loaded["constraints"] == made["constraints"]
    assert [c["type"] for c in loaded["constraints"]].count("symmetric") == 1
    assert not any("params" in c for c in loaded["constraints"])
    assert all(c.params == {} for c in result.sketch.constraints.values())


def test_schema_6_keeps_a_constraints_params_through_a_round_trip(registry, tmp_path):
    from jjcad.core.document import Document
    from jjcad.core.sketch.model import Sketch
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (30.0, 20.0))
    sketch.add_constraint("horizontal", ["L1"], params={"note": "kept", "counts": [3, 2]})
    doc = Document()
    doc.features.append(SketchFeature("Sketch1", sketch.to_params()))
    doc.regenerate()
    path = tmp_path / "params.jjcad"
    fileformat.save(doc, path)
    again = fileformat.load(path)
    assert again.features[0].params["constraints"][0]["params"] == {"note": "kept", "counts": [3, 2]}
    assert again.sketches["Sketch1"].sketch.constraints["K1"].params == {"note": "kept", "counts": [3, 2]}


def test_v6_sketch_sample_opens_through_the_migration_with_its_elliptical_arcs(registry):
    """``tests/data/sketch_v6.jjcad`` was written by the schema 6 code at f6923d7
    (``make_sketch_v6.py`` run before the bump, ``jjcad`` imported from the repository);
    schema 7 (chunk 5 item 5: a dimension may refer to an offset link) reads it through
    ``migrate_v6_to_v7`` unchanged: the same entities, the two elliptical arcs among them,
    the same constraints, nothing referring to a constraint."""
    import sys

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "sketch_v6.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 6
    doc = fileformat.load(DATA / "sketch_v6.jjcad")
    result = doc.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: 40 degrees of freedom"  # as written by the schema 6 code
    sys.path.insert(0, str(DATA))
    try:
        from make_sketch_v6 import build_sketch
    finally:
        sys.path.remove(str(DATA))
    fresh = Document()
    fresh.parameters["width"] = 40.0
    fresh.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    fresh.note_dimension_ids()
    fresh.regenerate()
    loaded, made = doc.features[-1].params, fresh.features[-1].params
    assert loaded["entities"] == made["entities"] and loaded["constraints"] == made["constraints"]
    assert [e["type"] for e in loaded["entities"]].count("ellipse_arc") == 2
    assert all(ref in result.sketch.entities or "." in ref or ref == "origin" for d in result.sketch.dimensions.values() for ref in d.refs)


def test_v7_sketch_sample_opens_through_the_migration_with_its_offset_dimension(registry):
    """``tests/data/sketch_v7.jjcad`` was written by the schema 7 code at 43af0fc
    (``make_sketch_v7.py`` run before the bump, ``jjcad`` imported from the repository);
    schema 8 (chunk 5 item 7, decision 30 of 2026-10-25: the ``pattern`` constraint type)
    reads it through ``migrate_v7_to_v8`` unchanged: the same entities, the same
    constraints with the offset link among them, the offset dimension still referring to
    that link by its ID, and no pattern constraint."""
    import sys

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "sketch_v7.jjcad") as zf:
        assert json.loads(zf.read("manifest.json"))["schema_version"] == 7
    doc = fileformat.load(DATA / "sketch_v7.jjcad")
    result = doc.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: 48 degrees of freedom"  # as written by the schema 7 code
    sys.path.insert(0, str(DATA))
    try:
        from make_sketch_v7 import build_sketch
    finally:
        sys.path.remove(str(DATA))
    fresh = Document()
    fresh.parameters["width"] = 40.0
    fresh.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    fresh.note_dimension_ids()
    fresh.regenerate()
    loaded, made = doc.features[-1].params, fresh.features[-1].params

    def read(dimensions: list[dict]) -> list[dict]:
        """The file keeps the expression it was saved with (25.0) and F1's writer gives 25: the same number."""
        return [{**d, "expr": float(d["expr"]) if d["expr"].replace(".", "", 1).isdigit() else d["expr"]} for d in dimensions]

    assert loaded["entities"] == made["entities"] and loaded["constraints"] == made["constraints"] and read(loaded["dimensions"]) == read(made["dimensions"])
    links = [c["id"] for c in loaded["constraints"] if c["type"] == "offset"]
    assert len(links) == 1 and [d["refs"] for d in loaded["dimensions"] if d["refs"] == links] == [links]
    assert not [c for c in loaded["constraints"] if c["type"] == "pattern"]


def test_v8_params_sample_opens_through_the_migration_each_length_in_the_documents_unit(registry):
    """``tests/data/params_v8.jjcad`` was written by the schema 8 code at 91ced70 (``make_params_v8.py`` run before the
    bump, ``jjcad`` imported from the repository): a design in inches whose lengths read Unit mm. Schema 9 (chunk 6b item
    N7) gives a parameter its own unit, so each length takes the document's, as a new one does; every expression and
    value stays, the sketch's dimension with them; an angle and a plain number keep theirs."""
    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "params_v8.jjcad") as zf:
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["schema_version"] == 8 and manifest["settings"]["display_unit"] == "in"
        written = json.loads(zf.read("history.json"))["parameters"]
    assert {r["unit"] for r in written.values()} == {"mm", "deg", ""}
    doc = fileformat.load(DATA / "params_v8.jjcad")
    assert {name: r["unit"] for name, r in doc.parameters.items()} == {"width": "in", "gap": "in", "half": "in", "turn": "deg", "count": ""}
    assert {name: (r["expr"], r["comment"]) for name, r in doc.parameters.items()} == {name: (r["expr"], r["comment"]) for name, r in written.items()}
    assert {name: r["value"] for name, r in doc.parameters.items()} == pytest.approx({name: r["value"] for name, r in written.items()})
    assert not doc.parameter_errors and doc.model_parameters()[0].value == pytest.approx(635.0)
    assert list(doc.parameters) == ["width", "gap", "half", "turn", "count"]


def test_v8_to_v9_leaves_a_design_in_millimetres_as_it_was():
    history = {"parameters": {"a": {"expr": "25", "value": 25.0, "unit": "mm", "comment": ""}, "b": {"expr": "3", "value": 3.0, "unit": "", "comment": ""}}}
    manifest = {"schema_version": 8, "settings": {"display_unit": "mm"}}
    assert fileformat.migrate_v8_to_v9(manifest, history)[1] == history


# -- schema 9 to 10 (chunk 6b item N26: a design's unit may be cm, m or ft) -------------


def test_v9_units_sample_opens_through_the_migration_unchanged(registry):
    """``tests/data/units_v9.jjcad`` was written by the schema 9 code at 46e682d (``make_units_v9.py`` run before the
    bump, ``jjcad`` imported from the repository): a design in inches. Schema 10 (chunk 6b item N26) only lets a design's
    unit be cm, m or ft as well, so a version 9 file reads as it was written: its unit, its parameters, its dimension."""
    _sketch_registry(registry)
    with zipfile.ZipFile(DATA / "units_v9.jjcad") as zf:
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["schema_version"] == 9 and manifest["settings"]["display_unit"] == "in"
        written = json.loads(zf.read("history.json"))["parameters"]
    doc = fileformat.load(DATA / "units_v9.jjcad")
    assert doc.display_unit.value == "in"
    assert {name: (r["expr"], r["unit"], r["comment"]) for name, r in doc.parameters.items()} == {name: (r["expr"], r["unit"], r["comment"]) for name, r in written.items()}
    assert {name: r["value"] for name, r in doc.parameters.items()} == pytest.approx({"width": 50.8, "gap": 10.0})
    assert not doc.parameter_errors and doc.model_parameters()[0].value == pytest.approx(50.8)


@pytest.mark.parametrize("unit", ["cm", "m", "ft"])
def test_a_design_in_one_of_the_new_units_saves_past_schema_9_and_reopens_in_it(registry, tmp_path, unit):
    """A schema 9 reader knows ``mm`` and ``in`` alone and would fail on the unit's name, not on the schema number, so
    a file that may hold ``cm``, ``m`` or ``ft`` says schema 10 (rule 6), which that reader refuses in plain words."""
    from jjcad.core.document import Document
    from jjcad.core.units import Unit

    document = Document()
    document.display_unit = Unit(unit)
    path = fileformat.save(document, tmp_path / f"{unit}.jjcad")
    with zipfile.ZipFile(path) as zf:
        manifest = json.loads(zf.read("manifest.json"))
    assert manifest["settings"]["display_unit"] == unit and manifest["schema_version"] >= 10
    assert fileformat.load(path).display_unit is Unit(unit)
    with pytest.raises(fileformat.FileFormatError, match="newer than this build supports"):  # what the schema 9 reader says of it
        _as_schema_9_reader(manifest)


def _as_schema_9_reader(manifest):
    """The check an older build makes, with its own schema number: ``migrate`` with ``SCHEMA_VERSION`` at 9."""
    import unittest.mock

    with unittest.mock.patch.object(fileformat, "SCHEMA_VERSION", 9):
        fileformat.migrate(dict(manifest), {})


def test_v9_to_v10_changes_nothing():
    history = {"parameters": {"a": {"expr": "25", "value": 25.0, "unit": "in", "comment": ""}}, "features": []}
    manifest = {"schema_version": 9, "settings": {"display_unit": "in"}}
    assert fileformat.migrate_v9_to_v10(manifest, history) == (manifest, history)
