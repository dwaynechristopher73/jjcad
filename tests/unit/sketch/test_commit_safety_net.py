"""The commit safety net (decision 52 of 2026-10-26; architecture rules 5 and 8; session 7c, item 2).

Session 7's random-order test found two ways a sketch edit could reach the document broken: the regeneration raised
inside the commit's push (fault 3: ``RegenError ... GC_MakeArcOfCircle::Value() - no result`` from the region split),
leaving the new params in the document with no undo step and the crash dialog on screen; and an edit whose own solve
passed committed params that do not solve again on their own (fault 4, a Mirror), so the next undo, redo or reload
showed a sketch that cannot be solved. Decision 52: when a sketch commit's regeneration raises, or the sketch it would
commit does not solve when read back from the committed params, the document and the undo stack stay exactly as they
were and the user gets a plain-English message, never the crash dialog. It does not replace the root-cause fixes of
faults 3 and 4 (decisions 50 and 51), so each fault is injected here: a regeneration that raises the way fault 3's
did, and params that carry what the working copy does not.
"""

from __future__ import annotations

import copy

import pytest

from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.editor import SketchEditor
from tests.unit.sketch.conftest import rectangle


def open_sketch(sketch: Sketch):
    """A rectangle's sketch on a real session, regenerated, with one undo step (a line) already on the stack."""
    from jjcad.plugins.sketch.feature import SketchFeature

    session = Session()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    editor.sketch.add_line((50.0, 0.0), (60.0, 0.0))  # L5
    editor.sketch.add_dimension("distance", ["L5.start", "L5.end"], 10.0)  # d1
    assert editor.commit("Line").status == "ok"
    return session, feature, editor


def state(session, feature) -> tuple:
    """What a refused commit must leave as it was: the params, the undo stack, the dirty flag and the regenerated
    sketch's entities and regions."""
    result = session.document.sketches["Sketch1"]
    return copy.deepcopy(feature.params), session.undo.labels(), session.dirty, sorted(result.sketch.entities), len(result.regions)


@pytest.mark.usefixtures("sketch_registry")
def test_a_commit_whose_regeneration_raises_leaves_the_document_and_the_undo_stack_as_they_were_and_says_why(monkeypatch):
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = Sketch()
    rectangle(sketch, 0.0, 0.0, 40.0, 20.0)
    session, feature, editor = open_sketch(sketch)
    before = state(session, feature)
    real = SketchFeature.execute

    def execute(self, ctx):  # the region split raising on the edit under test, as fault 3's did
        if any(e["id"] == "C1" for e in self.params["entities"]):
            raise RuntimeError("GC_MakeArcOfCircle::Value() - no result")
        return real(self, ctx)

    monkeypatch.setattr(SketchFeature, "execute", execute)
    heard: list[str] = []
    editor.subscribe(heard.append)
    editor.sketch.add_circle((20.0, 10.0), 5.0)  # C1
    report = editor.commit("Circle")  # raised out of the push before the safety net
    assert report.status == "failed"
    assert state(session, feature) == before, "the document or the undo stack changed"
    assert "C1" not in editor.sketch.entities and editor.report.status == "ok"  # the working copy is the committed sketch again
    assert editor.message == "Circle was not done, so nothing changed: the model could not be rebuilt with the result."
    assert "message" in heard  # said in the status bar, whoever made the commit


@pytest.mark.usefixtures("sketch_registry")
def test_a_commit_whose_params_would_not_solve_again_leaves_the_document_and_the_undo_stack_as_they_were_and_says_why(monkeypatch):
    sketch = Sketch()
    rectangle(sketch, 0.0, 0.0, 40.0, 20.0)
    session, feature, editor = open_sketch(sketch)
    before = state(session, feature)
    real = Sketch.to_params

    def lossy(self):  # params that carry what the working copy does not (fault 4's working copy solved, its params did not)
        params = real(self)
        if any(e["id"] == "C1" for e in params["entities"]):
            params["dimensions"].append({"id": "d99", "type": "distance", "refs": ["L5.start", "L5.end"], "value": 20.0, "expr": "20.0", "driven": False, "text_offset": [0.0, 0.0], "comment": ""})
        return params

    monkeypatch.setattr(Sketch, "to_params", lossy)
    heard: list[str] = []
    editor.subscribe(heard.append)
    editor.sketch.add_circle((20.0, 10.0), 5.0)  # C1
    report = editor.commit("Circle")
    assert report.status == "failed"
    assert state(session, feature) == before, "the document or the undo stack changed"
    assert "C1" not in editor.sketch.entities and editor.report.status == "ok"
    assert editor.message.startswith("Circle was not done, so nothing changed: the result would not solve again after an undo, a redo or a reload. "), editor.message
    assert "d99 (20 mm) conflicts with d1 (10 mm)" in editor.message, editor.message  # worded from the params read back
    assert "message" in heard
