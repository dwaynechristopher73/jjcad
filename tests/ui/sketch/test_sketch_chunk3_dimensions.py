"""Phase 2 chunk 3 item 6: dimensions on screen (reference 3, 10.2).

A dimension's text, dimension line and arrow heads are drawn in the canvas
overlay (light-grey pixels where the painter puts them, background before);
the text keeps its screen size after a zoom (plan 2.3); a driven dimension
reads in parentheses and an expression with ``fx:``; Show Dimensions off
hides them all; the text is hoverable, selectable (accent) and Del removes
the dimension; dragging the text moves it in one undo step. ``qtbot``/
``QTest`` input only, judged on pixels."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import (
    full_status,
    CTRL,
    at,
    click,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
    status_label,
    typed, typed_dimension,
)
from tests.ui.sketch.test_sketch_chunk2_badges import is_accent, is_hover


def is_dimension_grey(rgb) -> bool:
    """Text glyphs: the (216, 216, 216) label colour, antialiased over its backing."""
    r, g, b = rgb
    return min(r, g, b) >= 150 and max(r, g, b) - min(r, g, b) <= 25


def is_dimension_line(rgb) -> bool:
    """A 1.5 px (170, 170, 170) line or a filled arrow head, antialiased over the dark canvas."""
    r, g, b = rgb
    return min(r, g, b) >= 105 and max(r, g, b) - min(r, g, b) <= 25


def painter(window):
    return window.canvas_overlay.painter("sketch")


def text_centre(window, dimension_id: str) -> QPoint:
    box = painter(window).dimension_boxes.get(dimension_id)
    assert box is not None, (dimension_id, painter(window).dimension_boxes)
    return box.center().toPoint()


def text_pixels(image, ratio, box) -> int:
    """Light-grey pixels inside a text box (the glyphs)."""
    count = 0
    for x in range(int(box.left()), int(box.right())):
        for y in range(int(box.top()), int(box.bottom())):
            if is_dimension_grey(pixel(image, ratio, QPoint(x, y))):
                count += 1
    return count


def test_dimension_text_lines_and_arrows_are_drawn_and_the_text_keeps_its_size_after_a_zoom(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # 40 long, horizontal by inference
    ed = editor(session)
    before, ratio = grab_canvas(window, canvas)
    assert not painter(window).dimension_boxes
    # its value typed: the clicks landed on whole pixels, so the measured length is not quite 40
    assert typed_dimension(session, "distance", ["L1.start", "L1.end"], offset=(0.0, 8.0), value="40") == "d1"
    settle(qtbot, canvas)
    dimension = ed.sketch.dimensions["d1"]
    assert painter(window).text_for(dimension) == "40"
    centre = text_centre(window, "d1")
    box = painter(window).dimension_boxes["d1"]
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, box) >= 20, "no text glyphs in the box"
    assert text_pixels(before, ratio, box) == 0  # background there before
    # the dimension line runs through the text's height between the two ends, with arrow heads at the ends
    layout = painter(window).layouts["d1"]
    (e1, e2) = layout.lines[-1]
    quarter = QPoint(round(e1[0] + (e2[0] - e1[0]) * 0.25), round(e1[1]))
    assert has_colour_near(image, ratio, quarter, is_dimension_line, radius=2), pixel(image, ratio, quarter)
    assert not has_colour_near(before, ratio, quarter, is_dimension_line, radius=2)
    for tip, (dx, dy) in layout.arrows:
        inside = QPoint(round(tip[0] - dx * 3), round(tip[1] - dy * 3))
        assert has_colour_near(image, ratio, inside, is_dimension_line, radius=2), (inside, pixel(image, ratio, inside))
    # zoom out: the geometry shrinks, the text box keeps its size (plan 2.3)
    canvas.scene.zoom(0.5)
    settle(qtbot, canvas)
    zoomed = painter(window).dimension_boxes["d1"]
    assert abs(zoomed.width() - box.width()) <= 1 and abs(zoomed.height() - box.height()) <= 1, (zoomed, box)
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, zoomed) >= 20
    (z1, z2) = painter(window).layouts["d1"].lines[-1]
    assert abs(z2[0] - z1[0]) < abs(e2[0] - e1[0]) * 0.7  # the line itself followed the zoom
    canvas.scene.zoom(2.0)
    settle(qtbot, canvas)
    # driven: parentheses; an expression: the fx: prefix (the box grows)
    ed.sketch.dimensions["d1"].driven = True
    ed.notify("sketch")
    settle(qtbot, canvas)
    assert painter(window).text_for(ed.sketch.dimensions["d1"]) == "(40)"
    wider = painter(window).dimension_boxes["d1"]
    assert wider.width() > box.width()
    ed.sketch.dimensions["d1"].driven = False
    ed.sketch.dimensions["d1"].expr = "d1 * 1"
    assert painter(window).text_for(ed.sketch.dimensions["d1"]) == "fx: 40"
    ed.sketch.dimensions["d1"].expr = "40"  # as the typed step left it
    # Show Dimensions off hides text and lines
    typed(session, "sketch.option", {"option": "show_dimensions", "value": False})
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, box) == 0 and not painter(window).dimension_boxes
    assert not has_colour_near(image, ratio, quarter, is_dimension_line, radius=2)
    typed(session, "sketch.option", {"option": "show_dimensions", "value": True})
    settle(qtbot, canvas)
    assert "d1" in painter(window).dimension_boxes


def test_dimension_text_is_hoverable_selectable_deletable_and_its_drag_is_one_undo_step(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    typed_dimension(session, "distance", ["L1.start", "L1.end"], offset=(0.0, 8.0))
    ed = editor(session)
    settle(qtbot, canvas)
    dof = ed.report.dof
    centre = text_centre(window, "d1")
    # hover: the text takes the hover colour
    move_to(canvas, centre)
    settle(qtbot, canvas)
    assert ed.hover == "d1"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_hover, radius=6), pixel(image, ratio, centre)
    # click selects it (accent) and the status bar counts a dimension
    click(qtbot, canvas, centre)
    assert ed.selection == ["d1"]
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_accent, radius=6)
    assert ed.describe_selection() == "1 Sketch Dimension selected"
    click(qtbot, canvas, centre, modifiers=CTRL)
    assert ed.selection == [] and "d1" in ed.sketch.dimensions
    # drag the text: it follows the pointer and lands as one undo step
    history = session.undo.labels()[0]
    target = centre + QPoint(0, -40)
    old_offset = ed.sketch.dimensions["d1"].text_offset
    drag(qtbot, canvas, centre, target, steps=5)
    ed = editor(session)
    moved = text_centre(window, "d1")
    assert (moved - target).manhattanLength() <= 3, (moved, target)
    assert ed.sketch.dimensions["d1"].text_offset != old_offset
    assert session.undo.labels()[0] == [*history, "Move d1 text (Sketch1)"]
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes["d1"]) >= 20
    assert not has_colour_near(image, ratio, centre, is_dimension_grey, radius=3)  # no longer where it was
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].text_offset == pytest.approx(old_offset)
    assert (text_centre(window, "d1") - centre).manhattanLength() <= 2
    # select and Del removes the dimension: the text is gone and the dof is back up
    click(qtbot, canvas, centre)
    assert ed.selection == ["d1"] and ed.report.dof == dof
    key(qtbot, window, Qt.Key.Key_Delete)
    settle(qtbot, canvas)
    ed = editor(session)
    assert "d1" not in ed.sketch.dimensions and not painter(window).dimension_boxes, (full_status(window), session.undo.labels(), ed.selection)
    assert status_label(window) == f"Sketch1: {dof + 1} degrees of freedom"
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, centre, is_dimension_grey, radius=3)


def test_del_on_a_dimension_another_names_gives_that_one_its_value_and_says_so(window, canvas, session, qtbot):
    """Decision 176 (X16, the explore pass's finding 6; U78): d2's expression names d1; Del on d1 leaves d2 its value
    (its text loses the fx: prefix, the box narrows on screen), the status bar names it, and Ctrl+Z brings both back."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    draw_lines(qtbot, canvas, session, [(-50, 25), (-10, 25)], window=window)
    typed_dimension(session, "distance", ["L1.start", "L1.end"], offset=(0.0, 8.0), value="40")
    typed_dimension(session, "distance", ["L2.start", "L2.end"], offset=(0.0, 8.0), value="d1")
    ed = editor(session)
    settle(qtbot, canvas)
    assert painter(window).text_for(editor(session).sketch.dimensions["d2"]) == "fx: 40"
    named = painter(window).dimension_boxes["d2"].width()
    image, ratio = grab_canvas(window, canvas)
    glyphs = text_pixels(image, ratio, painter(window).dimension_boxes["d2"])  # "fx: 40" on screen
    click(qtbot, canvas, text_centre(window, "d1"))
    assert editor(session).selection == ["d1"]
    key(qtbot, window, Qt.Key.Key_Delete)
    settle(qtbot, canvas)
    ed = editor(session)
    assert "d1" not in ed.sketch.dimensions and ed.sketch.dimensions["d2"].expr == "40"
    assert full_status(window) == "d2 used d1 and now holds its value, 40 mm", full_status(window)
    assert painter(window).text_for(ed.sketch.dimensions["d2"]) == "40" and painter(window).dimension_boxes["d2"].width() < named
    image, ratio = grab_canvas(window, canvas)
    shown = text_pixels(image, ratio, painter(window).dimension_boxes["d2"])
    assert 10 <= shown < glyphs * 0.8, (shown, glyphs)  # d2 is still drawn, as "40" without its "fx: "
    assert ed.sketch.entities["L2"].length == pytest.approx(40.0)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    ed = editor(session)
    assert "d1" in ed.sketch.dimensions and ed.sketch.dimensions["d2"].expr == "d1"


def test_ctrl_o_on_a_file_naming_a_missing_dimension_says_what_it_did_in_the_status_bar(window, session, qtbot, tmp_path, monkeypatch):
    """Decision 176 (X16, U78; the review's major): a file whose d2 names a d1 it does not hold opens with d2 given
    its value, and File > Open (Ctrl+O; the native file dialog alone stubbed) says so in the status bar once the new
    document is up."""
    from PySide6.QtWidgets import QFileDialog

    from jjcad.core import fileformat
    from jjcad.core.document import Document
    from jjcad.core.sketch.model import Sketch
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = Sketch()
    sketch.add_line((0, 0), (50.8, 0))
    sketch.add_line((0, 20), (50.8, 20))
    sketch.add_dimension("distance", ["L2.start", "L2.end"], 50.8, expr="d1", dimension_id="d2")
    document = Document()
    document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    path = fileformat.save(document, tmp_path / "missing.jjcad")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a: (str(path), "")))
    key(qtbot, window, Qt.Key.Key_O, CTRL)
    assert session.document.path == str(path) and session.document.model_parameters()[0].expr == "50.8"
    assert full_status(window) == "d1 is not in this design: d2 used d1 and now holds its value, 50.8 mm"
    from jjcad.ui.app import open_path

    session.new_document()
    window.statusBar().showMessage("")
    open_path(session, str(path))  # the file named on the command line at launch (python -m jjcad <file>)
    assert session.document.path == str(path) and full_status(window) == "d1 is not in this design: d2 used d1 and now holds its value, 50.8 mm"
