"""Item F9 (decision 217 rule 1, S49): a step on an opened STEP model keeps the model. Every step regenerates the
document from its features, and the imported body is in none of them: before F9 the first step's regeneration left the
view empty and a sketch on one of the model's faces could not find its face. The model is the ground every
regeneration starts from now, as Fusion makes a sketch on a face of an inserted body; the file is read by the real
worker, as File > Open reads it."""

from __future__ import annotations

from pathlib import Path

import pytest

from jjcad.core.commands import AddFeature
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.profiles import face_plane
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.solid.features import BoxFeature
from tests.unit.sketch.conftest import plate_sketch

INCH_BOX = Path(__file__).resolve().parents[2] / "data" / "inch_box.step"  # 1 x 2 x 0.5 inch, a corner on the origin


def top_face(body) -> str:
    """The model's face looking up, found by its plane: an imported body's faces are numbered by their centres."""
    up = [f for f in body.names.ids("face") if face_plane(body.names.shape_of(f)).normal == pytest.approx((0, 0, 1))]
    assert len(up) == 1, up
    return up[0]


def test_a_sketch_on_the_models_face_and_on_a_plane_keep_the_model_through_undo(sketch_registry):
    session = Session(sketch_registry)
    document = session.open_step(INCH_BOX)
    model = document.bodies["Body1"]
    face = top_face(model)
    session.push(AddFeature(document, SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": face}).to_params())))
    assert list(document.bodies) == ["Body1"] and document.bodies["Body1"].shape.IsSame(model.shape)
    plane = document.sketches["Sketch1"].plane
    assert plane.normal == pytest.approx((0, 0, 1)) and plane.origin[2] == pytest.approx(12.7)
    session.push(AddFeature(document, SketchFeature("Sketch2", Sketch().to_params())))  # the XY origin plane
    assert list(document.bodies) == ["Body1"] and set(document.sketches) == {"Sketch1", "Sketch2"}
    session.do_undo()
    session.do_undo()
    assert list(document.bodies) == ["Body1"] and document.sketches == {} and document.features == []
    session.do_redo()
    assert list(document.bodies) == ["Body1"] and document.sketches["Sketch1"].plane.origin[2] == pytest.approx(12.7)
    assert list(document.base_bodies) == ["Body1"] and document.path is None  # a design with no file yet (item E19: it saves)


def test_a_body_a_step_makes_is_numbered_after_the_models(sketch_registry):
    """No tool draws a body yet: the Box an add-on's API adds stands in for Phase 4's Extrude."""
    session = Session(sketch_registry)
    document = session.open_step(INCH_BOX)
    session.push(AddFeature(document, BoxFeature("Box1", {"length": 10.0, "width": 10.0, "height": 10.0})))
    assert sorted(document.bodies) == ["Body1", "Body2"]
    assert document.bodies["Body1"].created_by == "import:inch_box.step" and document.bodies["Body2"].created_by == "Box1"
    session.do_undo()  # the Box's body goes with its step: the model's own bodies are never written to
    assert list(document.bodies) == ["Body1"] and list(document.base_bodies) == ["Body1"]
