"""Box selection by left drag (chunk 5), with real press, move and release
events on the canvas.

A left-to-right drag selects every face, edge and vertex fully inside the
rectangle; OCCT tests the triangles of a face and the segments of an edge,
hidden ones included (Fusion's select-through), so in the top view a box
around the whole part takes all 26 elements of the box. A right-to-left
drag is a crossing selection: anything the rectangle touches, drawn with a
dashed frame. Ctrl adds to the selection; a rectangle with nothing in it
clears, as a click on empty space does; a move within the click slop is
still a click. The selection filter applies (bodies when only bodies are
pickable). The ViewCube is never caught in a box.

The spike that fixed these expectations (run on the box in the top and iso
views): inside mode selects an element only when all of it is inside; a
small rectangle on the middle of the top face selects nothing in inside
mode and the top and bottom faces in crossing mode; the fillet face of the
sample part, whose bounding box sticks out of the rectangle by 24 px in a
rolled front view, is still selected in inside mode when its triangles are.

The last test drags a full-window box over the one-million-triangle
benchmark scene and times it: the rectangle must not stall the app.
"""

from __future__ import annotations

import sys
import time

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from jjcad.core.selection import kind_of_id
from jjcad.ui import theme
from tests.ui.conftest import OUTPUT_DIR, add_box, logical_point, move_mouse
from tests.ui.test_benchmark import is_software_renderer

L, W, H = 40, 20, 10
TOP = (L / 2, W / 2, H)
LEFT = Qt.MouseButton.LeftButton
CTRL = Qt.KeyboardModifier.ControlModifier
# A full-window drag over the benchmark scene, 20 moves, press to release.
MAX_DRAG_S_HARDWARE = 1.0
MAX_DRAG_S_SOFTWARE = 4.0
# The rectangle selection call itself: 19 ms on the RTX 3060 Ti; 183 to 299 ms on the Actions
# runner (llvmpipe, the release's software-rendered frame included) with one run at exactly 500 ms,
# so the software renderer gets its own tier, as the drag has.
MAX_SELECT_S_HARDWARE = 0.5
MAX_SELECT_S_SOFTWARE = 2.0


@pytest.fixture
def box(canvas, session):
    add_box(session, size=(L, W, H))
    session.run("view.top")
    return canvas


def counts(ids) -> dict[str, int]:
    out: dict[str, int] = {}
    for element_id in ids:
        kind = kind_of_id(element_id)
        out[kind] = out.get(kind, 0) + 1
    return out


def bbox(canvas, points) -> QRect:
    """Logical rectangle around the projections of model points."""
    projected = [logical_point(canvas, *canvas.scene.project(*p)) for p in points]
    xs = [p.x() for p in projected]
    ys = [p.y() for p in projected]
    return QRect(QPoint(min(xs), min(ys)), QPoint(max(xs), max(ys)))


def box_corners():
    return [(x, y, z) for x in (0, L) for y in (0, W) for z in (0, H)]


def drag(canvas, qtbot, start: QPoint, end: QPoint, modifier=Qt.KeyboardModifier.NoModifier, steps: int = 3, check_band=None):
    """A left drag from ``start`` to ``end`` with press, moves and release."""
    qtbot.mousePress(canvas, LEFT, modifier, start)
    for i in range(1, steps + 1):
        point = start + (end - start) * i / steps
        move_mouse(canvas, QPoint(round(point.x()), round(point.y())), LEFT, modifier)
        if check_band is not None:
            check_band(canvas, start, QPoint(round(point.x()), round(point.y())))
    qtbot.mouseRelease(canvas, LEFT, modifier, end)


def expect_band(canvas, start: QPoint, current: QPoint) -> None:
    band = canvas._band
    assert band is not None and band.isVisible(), "the rubber band is not shown during the drag"
    assert band.crossing == (current.x() < start.x())
    shown = QRect(canvas.mapFrom(band.parentWidget(), band.pos()), band.size())  # the band is a sibling over the canvas
    expected = QRect(start, current).normalized()
    assert abs(shown.left() - expected.left()) <= 1 and abs(shown.top() - expected.top()) <= 1, (shown, expected)
    assert abs(shown.width() - expected.width()) <= 2 and abs(shown.height() - expected.height()) <= 2, (shown, expected)
    assert canvas.box_in_progress()


def test_left_to_right_box_around_the_whole_part_selects_everything_inside(box, session, window, qtbot):
    canvas = box
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    drag(canvas, qtbot, rect.topLeft(), rect.bottomRight(), check_band=expect_band)
    assert counts(session.selection) == {"face": 6, "edge": 12, "vertex": 8}
    assert canvas._band is not None and not canvas._band.isVisible() and not canvas.box_in_progress()
    assert sorted(canvas.scene.selected_ids()) == sorted(session.selection)
    label = window.findChild(QLabel, "status:selection")
    assert label.text() == "26 objects selected"  # 6 faces, 12 edges and 8 vertices: more than one type (chunk 6b item F7, U94)


def test_a_new_document_leaves_no_selection_label_on_the_status_bar(box, session, window, qtbot):
    """Decision 150's family (b): "1 face selected" stayed on the status bar of the empty document Ctrl+N made: a new
    document empties the selection with no "selection" event."""
    canvas = box
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    drag(canvas, qtbot, rect.topLeft(), rect.bottomRight())
    label = window.findChild(QLabel, "status:selection")

    def drawn() -> int:
        top_left = label.mapTo(window, QPoint(0, 0))
        image = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), label.width(), label.height()).toImage()
        return sum(1 for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).lightness() > 140)

    qtbot.waitUntil(lambda: drawn() > 20, timeout=1000)
    session.dirty = False  # no unsaved-changes prompt
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)
    assert session.selection == []
    qtbot.waitUntil(lambda: drawn() == 0, timeout=1000)


def test_inside_mode_needs_the_whole_element_inside(box, session, qtbot):
    canvas = box
    centre = logical_point(canvas, *canvas.scene.project(*TOP))
    drag(canvas, qtbot, centre - QPoint(8, 5), centre + QPoint(8, 5))  # the middle of the top face: no element fits
    assert session.selection == []
    # a rectangle around the whole left half of the part in the top view
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    mid_x = rect.center().x()
    drag(canvas, qtbot, rect.topLeft(), QPoint(mid_x, rect.bottom()))
    assert counts(session.selection) == {"face": 1, "edge": 4, "vertex": 4}
    assert "F:Box1:back" in session.selection  # the -X face is the only face fully inside


def test_right_to_left_drag_is_a_crossing_selection_with_a_dashed_frame(box, session, qtbot):
    canvas = box
    centre = logical_point(canvas, *canvas.scene.project(*TOP))
    drag(canvas, qtbot, centre + QPoint(8, 5), centre - QPoint(8, 5), check_band=expect_band)  # right to left
    assert sorted(session.selection) == ["F:Box1:bottom", "F:Box1:top"]  # touched, through the top face
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    mid_x = rect.center().x()
    drag(canvas, qtbot, QPoint(mid_x, rect.bottom()), rect.topLeft(), check_band=expect_band)  # left half, right to left
    assert counts(session.selection) == {"face": 5, "edge": 8, "vertex": 4}
    assert "F:Box1:front" not in session.selection  # the +X face is the only one the rectangle misses


def test_ctrl_drag_adds_and_an_empty_box_clears(box, session, qtbot):
    canvas = box
    qtbot.mouseClick(canvas, LEFT, pos=logical_point(canvas, *canvas.scene.project(*TOP)))
    assert session.selection == ["F:Box1:top"]
    edge = bbox(canvas, [(L, 0, H), (L, W, H)]).adjusted(-3, -3, 3, 3)  # tight around E:front|top
    drag(canvas, qtbot, edge.topLeft(), edge.bottomRight(), CTRL)
    assert "F:Box1:top" in session.selection and "E:Box1:front|Box1:top" in session.selection
    assert counts(session.selection) == {"face": 2, "edge": 4, "vertex": 4}  # top plus the +X face and its edges
    drag(canvas, qtbot, QPoint(3, 3), QPoint(40, 30))  # nothing in the box: clears
    assert session.selection == [] and canvas.scene.selected_ids() == []
    qtbot.mouseClick(canvas, LEFT, pos=logical_point(canvas, *canvas.scene.project(*TOP)))
    drag(canvas, qtbot, QPoint(3, 3), QPoint(40, 30), CTRL)  # Ctrl and nothing in the box: keeps
    assert session.selection == ["F:Box1:top"]


def test_two_overlapping_ctrl_boxes_select_the_union(box, session, qtbot):
    """Found by the automated hands-on check: OCCT's Add scheme toggles
    owners that are already selected, so the second Ctrl box deselected
    the faces both boxes touched. The result must be the union."""
    canvas = box
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    x0, y0, x1, y1 = rect.left(), rect.top(), rect.right(), rect.bottom()
    mid_x = (x0 + x1) // 2
    quarter_x = (x0 + 3 * x1) // 4
    drag(canvas, qtbot, QPoint(mid_x, y1), QPoint(x0, y0))  # crossing: the left half
    first = list(session.selection)
    drag(canvas, qtbot, QPoint(x1, y1), QPoint(quarter_x, y0))  # crossing: the right quarter, on its own
    second = list(session.selection)
    assert set(first) & set(second), "the two boxes must overlap for this test to mean anything"
    drag(canvas, qtbot, QPoint(mid_x, y1), QPoint(x0, y0))
    assert session.selection == first
    drag(canvas, qtbot, QPoint(x1, y1), QPoint(quarter_x, y0), CTRL)
    assert set(session.selection) == set(first) | set(second)
    assert session.selection[: len(first)] == first  # what was selected stays, in order
    assert sorted(canvas.scene.selected_ids()) == sorted(session.selection)


def test_a_wobble_within_the_slop_is_still_a_click(box, session, qtbot):
    canvas = box
    start = logical_point(canvas, *canvas.scene.project(*TOP))
    qtbot.mousePress(canvas, LEFT, pos=start)
    move_mouse(canvas, start + QPoint(1, 1), LEFT)
    assert canvas._band is None or not canvas._band.isVisible()
    qtbot.mouseRelease(canvas, LEFT, pos=start + QPoint(1, 1))
    assert session.selection == ["F:Box1:top"]


def test_box_selection_respects_the_selection_filter(box, session, qtbot):
    canvas = box
    canvas.set_selection_filter(["body"])
    rect = bbox(canvas, box_corners()).adjusted(-6, -6, 6, 6)
    drag(canvas, qtbot, rect.topLeft(), rect.bottomRight())
    assert session.selection == ["Body1"]
    canvas.set_selection_filter(["edge"])
    drag(canvas, qtbot, rect.topLeft(), rect.bottomRight())
    assert counts(session.selection) == {"edge": 12}


def test_the_viewcube_is_never_caught_in_a_box(box, session, qtbot):
    canvas = box
    cube = canvas.scene.decoration("viewcube")
    cube.set_duration(0.0)
    canvas.scene.zoom(0.3)  # the part small in the middle, the corner free
    corner = QPoint(canvas.width() - 4, 4)
    drag(canvas, qtbot, corner - QPoint(180, 0), corner + QPoint(0, 180))  # the top-right corner, where the cube sits
    assert session.selection == []
    assert not canvas.scene.context.IsSelected(cube.ais)
    assert not cube.animating()


def test_the_rubber_band_is_drawn_over_the_canvas(box, session, qtbot, qapp):
    """The band is on screen while the drag lasts: its pixels are the theme
    accent over the canvas, solid frame left to right, and it is gone after."""
    canvas = box
    start = QPoint(canvas.width() // 2 - 60, 40)
    end = start + QPoint(120, 70)
    qtbot.mousePress(canvas, LEFT, pos=start)
    move_mouse(canvas, end, LEFT)
    band = canvas._band
    assert band is not None and band.isVisible()
    qapp.processEvents()
    image = band.grab().toImage()
    OUTPUT_DIR.mkdir(exist_ok=True)
    image.save(str(OUTPUT_DIR / "rubber_band.png"))
    accent = QColor(theme.ACCENT)
    edge = image.pixelColor(0, image.height() // 2)
    assert edge.blue() > edge.red() + 60, edge.getRgb()  # the frame is the accent blue
    assert abs(edge.red() - accent.red()) <= 40 and abs(edge.blue() - accent.blue()) <= 40
    assert not band.testAttribute(Qt.WidgetAttribute.WA_NativeWindow) and not band.isWindow()
    qtbot.mouseRelease(canvas, LEFT, pos=end)
    assert not band.isVisible()


@pytest.mark.timing
def test_full_window_box_over_the_benchmark_scene_does_not_stall(box, session, qtbot, qapp, request):
    """Addition A: box selection on the one-million-triangle scene stays
    quick. The mesh has no selectable entities, so the rectangle only costs
    the box's 26 elements; the drag itself must not force a 3D redraw per
    move either."""
    canvas = box
    session.run("view.benchmark")
    qapp.processEvents()
    qapp.processEvents()
    assert canvas.scene.triangle_count() > 1_000_000
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    start, end = QPoint(2, 2), QPoint(canvas.width() - 3, canvas.height() - canvas.reserved_bottom - 3)
    passes = []
    for attempt in range(2):  # the same box drag made twice (the selection cleared between), the faster judged (decision 168)
        if attempt:
            session.set_selection([])
            qapp.processEvents()
        frames_before = canvas.frame_count
        t0 = time.perf_counter()
        qtbot.mousePress(canvas, LEFT, pos=start)
        qapp.processEvents()
        for i in range(1, 21):
            point = start + (end - start) * i / 20
            move_mouse(canvas, QPoint(round(point.x()), round(point.y())), LEFT)
            qapp.processEvents()
        t_release = time.perf_counter()
        qtbot.mouseRelease(canvas, LEFT, pos=end)
        qapp.processEvents()
        t1 = time.perf_counter()
        passes.append((t1 - t0, t1 - t_release, canvas.frame_count - frames_before))
        assert counts(session.selection) == {"face": 6, "edge": 12, "vertex": 8}
    drag_s, select_s = min(p[0] for p in passes), min(p[1] for p in passes)
    frames = max(p[2] for p in passes)
    figure = (f"box drag over {canvas.scene.triangle_count():,} triangles: {drag_s * 1000:.0f} ms for the drag, {select_s * 1000:.0f} ms for the selection, "
              f"each the faster of 2 (the slower {max(p[0] for p in passes) * 1000:.0f} ms and {max(p[1] for p in passes) * 1000:.0f} ms), "
              f"{frames} 3D frames at most, renderer {canvas.renderer_info().get('renderer')}")
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None:
        reporter.write_line("\n" + figure)  # visible in the CI log, as the benchmark figure is
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "box_selection_benchmark.txt", "a", encoding="utf-8") as out:
        out.write(figure + "\n")
    assert counts(session.selection) == {"face": 6, "edge": 12, "vertex": 8}
    assert select_s <= (MAX_SELECT_S_SOFTWARE if software else MAX_SELECT_S_HARDWARE), figure
    assert drag_s <= (MAX_DRAG_S_SOFTWARE if software else MAX_DRAG_S_HARDWARE), figure
    assert frames <= 4, figure  # the band is a widget: moving it does not re-render the scene
    canvas.clear_benchmark()
    if sys.platform == "win32":
        assert "GDI" not in canvas.renderer_info().get("renderer", "")
