"""Session 4 (2026-10-21), a defect found while writing step 0(a)'s test: in a
new document (no body yet) every sketch commit re-fitted the view, so the
first line drawn zoomed the camera out (7.7 to 0.5 px/mm here) and moved the
origin. Fusion never moves the camera while you draw; the viewer's fit is
for a new document and for the first body only (Phase 1).

Real QTest input (Ctrl+N, the XY plane clicked, L and clicks), verdicts on
screen grabs: each line lies on screen between the two clicks that placed
it, and the camera's scale and the origin's place are as before.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import at, click, coverage, editor, grab_canvas, key, move_to, settle, start_sketch_on_xy


def projection(canvas, session) -> tuple[float, float, float]:
    """The origin's canvas position and pixels per millimetre along the sketch X axis."""
    plane = editor(session).plane
    a, b = canvas.plane_to_screen(plane, 0.0, 0.0), canvas.plane_to_screen(plane, 10.0, 0.0)
    return (round(a.x(), 3), round(a.y(), 3), round((b.x() - a.x()) / 10.0, 4))


def test_drawing_in_a_new_document_leaves_the_view_where_it_was(window, canvas, session, qtbot):
    QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)  # a new document: no body
    QApplication.instance().processEvents()
    assert session.document.features == [] and QApplication.activeModalWidget() is None
    start_sketch_on_xy(qtbot, canvas, session, zoom=20.0)  # a new design opens far out on the default home view (N24): in close to draw
    view = projection(canvas, session)
    assert view[2] > 1.0, view
    points = [(-20.0, -5.0), (10.0, -5.0), (10.0, 12.0)]
    clicks = [at(canvas, session, *p) for p in points]  # where the user clicks, on the view as it is
    key(qtbot, window, Qt.Key.Key_L)
    for pos in clicks:
        click(qtbot, canvas, pos)
        assert projection(canvas, session) == view, "the view moved while drawing"
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas, 3)
    assert projection(canvas, session) == view
    assert len([e for e in editor(session).sketch.entities.values() if e.type == "line"]) == 2
    image, ratio = grab_canvas(window, canvas)
    for a, b in zip(clicks, clicks[1:]):  # each line is drawn between the clicks that placed it
        assert coverage(image, ratio, a, b) >= 0.9, (a, b, coverage(image, ratio, a, b))


def test_the_first_body_of_an_empty_document_is_still_framed(window, canvas, session, qtbot):
    """The fit the fix keeps: a document's first body frames the view (Phase 1)."""
    from jjcad.api import AddFeature

    QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
    QApplication.instance().processEvents()
    settle(qtbot, canvas)
    assert canvas.scene.body_count() == 0
    canvas.scene.zoom(0.05)  # far out: a 400 mm box would be a few pixels across
    settle(qtbot, canvas)
    before = canvas.scene.view.Scale()
    box = session.registry.feature_type("Box")("Box1", {"length": 400.0, "width": 200.0, "height": 100.0})
    session.push(AddFeature(session.document, box))  # the first body (no Extrude yet: the document command a feature makes)
    settle(qtbot, canvas, 3)
    assert canvas.scene.body_count() == 1
    framed = canvas.scene.view.Scale()
    image, ratio = grab_canvas(window, canvas)
    canvas.fit()  # the Fit command: the view must already be what it gives
    settle(qtbot, canvas, 3)
    refit, _ratio = grab_canvas(window, canvas)
    assert framed > 1.5 * before and abs(canvas.scene.view.Scale() - framed) <= 1e-6 * framed, (before, framed, canvas.scene.view.Scale())
    differ = sum(1 for y in range(0, image.height(), 2) for x in range(0, image.width(), 2) if image.pixelColor(x, y) != refit.pixelColor(x, y))
    assert differ <= (image.width() // 2) * (image.height() // 2) // 200, differ  # on screen: the picture a fresh fit gives
