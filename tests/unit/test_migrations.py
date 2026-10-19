"""The migration chain (rule 6). Version 1 had no predecessors, so the
first test exercises the machinery with a stand-in version 0; chunk 3's
bump to version 2 (expressions and parameters) opens the committed schema 1
samples ``tests/data/box_v1.jjcad`` and ``tests/data/unsolvable_sketch.jjcad``."""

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


def test_schema_is_3():
    assert fileformat.SCHEMA_VERSION == 3
    assert 1 in fileformat.MIGRATIONS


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
    assert manifest["schema_version"] == 3  # the chain runs on to schema 3 (the parameter order)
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
