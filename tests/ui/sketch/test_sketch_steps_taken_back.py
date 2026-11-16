"""Item E5a's review, round 2 (major 3): Create, Edit and Finish Sketch are typed operations in the window too. A preview
of each leaves the window's sketch as it is, the same editor open and the canvas unchanged; a failed batch holding one
puts the open sketch back through the sketch controller, its grid drawn on the canvas again, on the view it had (the
review's round 3: a zoom made inside the sketch was lost). A previewed batch that leaves the sketch and acts outside
it answers ok and leaves the window as it was (round 3's blocker). Judged on the canvas's pixels and on which editor
the controller holds."""

from __future__ import annotations

from PySide6.QtGui import QImage

from jjcad.plugins.sketch import controller as ctl
from tests.ui.sketch.conftest import grab_canvas, settle, start_sketch_on_xy

FAIL = ("parameters.set", {"name": "1bad", "expression": "2"})  # a name that is no name: the batch fails here


def changed(a: QImage, b: QImage, step: int = 3) -> float:
    """The share of pixels, on a grid of every ``step``-th, that differ by more than 24 in a channel."""
    assert (a.width(), a.height()) == (b.width(), b.height())
    seen = differ = 0
    for y in range(0, a.height(), step):
        for x in range(0, a.width(), step):
            pa, pb = a.pixelColor(x, y), b.pixelColor(x, y)
            seen += 1
            differ += max(abs(pa.red() - pb.red()), abs(pa.green() - pb.green()), abs(pa.blue() - pb.blue())) > 24
    return differ / seen


def shot(qtbot, window, canvas) -> QImage:
    settle(qtbot, canvas, 3)
    return grab_canvas(window, canvas)[0]


def test_a_previewed_or_failed_sketch_step_leaves_the_windows_sketch_as_it_was(window, canvas, session, qtbot):
    c = ctl.controller(session)
    model = shot(qtbot, window, canvas)
    assert session.execute("sketch.create", {"plane": "XY"}, preview=True).ok
    assert session.mode == "" and c.editor is None and session.active_sketch is None
    assert changed(shot(qtbot, window, canvas), model) < 0.003, "a preview drew no sketch and no grid"
    # a failed batch that makes a sketch and finishes it: back on the view it started from (the review's round 4, blocker)
    assert not session.batch("Made, then failed", [("sketch.create", {"plane": "XZ"}), ("sketch.finish", {}), FAIL]).ok
    assert session.mode == "" and changed(shot(qtbot, window, canvas), model) < 0.003, "a failed batch left the view turned"
    start_sketch_on_xy(qtbot, canvas, session)  # by a real pick on the XY plane
    open_editor = session.active_sketch
    inside = shot(qtbot, window, canvas)
    assert changed(inside, model) > 0.01, "the measure sees the sketch's grid"
    for step in (("sketch.create", {"plane": "XZ"}), ("sketch.edit", {"sketch": open_editor.name}), ("sketch.finish", {})):
        assert session.execute(*step, preview=True).ok, step
        assert session.active_sketch is open_editor and c.editor is open_editor, f"a preview of {step[0]} kept the same editor"
        assert changed(shot(qtbot, window, canvas), inside) < 0.003, f"a preview of {step[0]} changed the canvas"
    assert [f.name for f in session.document.features][-1] == open_editor.name
    assert not session.batch("Fails", [("sketch.finish", {}), FAIL]).ok
    back = shot(qtbot, window, canvas)
    assert session.mode == "sketch" and session.active_sketch.feature is open_editor.feature and c.editor is session.active_sketch
    assert changed(back, model) > 0.01, "back in the sketch: its grid drawn again"
    assert changed(back, inside) < 0.003, "the same view came back, the camera with it (the review's round 3, a note)"
    assert not session.batch("Fails too", [("sketch.create", {"plane": "XZ"}), FAIL]).ok
    assert session.active_sketch.feature is open_editor.feature and c.editor is session.active_sketch
    assert [f.name for f in session.document.features][-1] == open_editor.name, "no second sketch"
    assert changed(shot(qtbot, window, canvas), inside) < 0.003, "a failed Create left the canvas on the sketch it was in"
    # a previewed batch that leaves the sketch and deletes it (round 3's blocker): ok, and the window untouched
    held = session.active_sketch
    assert session.batch("Preview", [("sketch.finish", {}), ("feature.delete", {"name": open_editor.name})], preview=True).ok
    assert session.active_sketch is held and c.editor is held and session.mode == "sketch"
    assert changed(shot(qtbot, window, canvas), inside) < 0.003, "a previewed batch changed the canvas"
    # from inside the sketch, a batch that makes another, finishes it and fails: Finish Sketch afterwards turns the view
    # back to the model's, the camera the sketch kept from before it was opened (round 4, major 2)
    assert not session.batch("Another, then failed", [("sketch.create", {"plane": "XZ"}), ("sketch.finish", {}), FAIL]).ok
    assert changed(shot(qtbot, window, canvas), inside) < 0.003, "the view inside the sketch came back"
    session.invoke("sketch.finish")
    assert session.mode == "" and changed(shot(qtbot, window, canvas), model) < 0.003, "Finish went back to the model's view"
