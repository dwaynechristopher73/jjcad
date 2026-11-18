"""Chunk 6b item F21 on the real window (decision 282, S148's finding, Confirm row U54): the Offset badge of a
chain with two curves and only one line stands clear of its offset dimension's text, so both read. QTest key
presses, clicks and moves on the canvas, typing into the dialog's focused field and a click on OK, never the
real pointer; the verdicts from a screen grab (the text's glyphs in its box, the badge's strokes in its own box
beside it) and from a click on the badge where it is drawn. The placement in detail is
``tests/unit/sketch/test_badge_placement.py``'s."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, key, move_to, pixel, settle, start_sketch_on_xy, typed_arc, typed_line
from tests.ui.sketch.test_sketch_chunk2_palette import tick
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_value_box import type_text
from tests.ui.sketch.test_sketch_chunk5_offset import dialogs, offset_dialog


def grey_pixels(image, ratio, box: QRectF) -> int:
    """Light-grey pixels inside a rectangle: a badge's strokes or a text's glyphs."""
    return sum(
        1
        for x in range(math.ceil(box.left()), math.floor(box.right()))
        for y in range(math.ceil(box.top()), math.floor(box.bottom()))
        if is_dimension_grey(pixel(image, ratio, QPoint(x, y)))
    )


def test_the_offset_badge_of_a_line_and_an_arc_is_drawn_and_picked_clear_of_its_dimensions_text(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    line = ed.sketch.entities[typed_line(session, (-40, -10), (20, -10))]  # east along the line, then a quarter arc up: two curves, only one line
    arc = ed.sketch.entities[typed_arc(session, (20, 5), 15, -math.pi / 2, 0.0, first={"joins": f"{line.id}.end"})]  # its start joined, no badge
    settle(qtbot, canvas, 3)

    key(qtbot, window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    assert ed.tool_id == "offset"
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, -10, -10))  # the line: its chain is the line and the arc (6.5)
    assert set(ed.selection) == {line.id, arc.id} and dialog.curves.text() == "2 curves (an open chain)"
    move_to(canvas, at(canvas, session, -10, -30))  # the cursor below the line: the copy lies below and outside the arc
    settle(qtbot, canvas, 3)
    type_text(qtbot, "8")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None
    link = next(c for c in ed.sketch.constraints.values() if c.type == "offset")
    (dimension,) = ed.sketch.dimensions.values()
    assert dimension.refs == [link.id]

    move_to(canvas, at(canvas, session, -60, 40))  # the cursor away: nothing hovered
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    text = painter(window).dimension_boxes[dimension.id]
    (badge,) = painter(window).badge_boxes[link.id]
    shared = text.intersected(badge)
    assert shared.width() <= 1.0 or shared.height() <= 1.0, f"the offset badge at {badge} lies under its dimension's text at {text}"
    assert text_pixels(image, ratio, text) >= 8, "the offset dimension's text is not drawn"
    strokes = grey_pixels(image, ratio, badge.adjusted(1, 1, -1, -1))
    assert strokes >= 12, f"the offset badge is not drawn in its own box beside the text: {strokes} light pixels"
    a, b = at(canvas, session, -40, -14), at(canvas, session, 20, -14)  # the line's two ends, midway between the chains
    assert min(a.x(), b.x()) <= badge.left() and badge.right() <= max(a.x(), b.x()), f"the badge at {badge} left its line's length"
    assert abs(badge.center().x() - text.center().x()) <= text.width() / 2 + badge.width() / 2 + 5, (
        "the badge is not at the nearest clear place beside the text"
    )

    click(qtbot, canvas, badge.center().toPoint())  # a click on the badge where it is drawn picks the offset link
    assert ed.selection == [link.id], ed.selection

    key(qtbot, window, Qt.Key.Key_Escape)  # nothing selected
    tick(qtbot, window, canvas, "show_dimensions")  # Show Dimensions off in the Sketch Palette: no text is drawn, so the badge is back at its own place
    settle(qtbot, canvas, 3)
    assert not ed.sketch.options["show_dimensions"] and not painter(window).dimension_boxes
    (back,) = painter(window).badge_boxes[link.id]
    assert abs(back.center().x() - text.center().x()) <= 1.0, (
        f"with no text drawn the badge at {back} is not back on the dimension's line (x {text.center().x()})"
    )
    image, ratio = grab_canvas(window, canvas)
    assert grey_pixels(image, ratio, back.adjusted(1, 1, -1, -1)) >= 12, "the offset badge is not drawn at its own place with Show Dimensions off"
