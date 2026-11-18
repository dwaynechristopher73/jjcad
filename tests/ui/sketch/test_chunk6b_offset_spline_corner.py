"""Chunk 6b item N29 on the real window (backlog P25, decision 213, Confirm row U107): Offset round the outside
of a convex corner between a line and a spline. QTest key presses, clicks and moves on the canvas, typing into
the dialog's focused field and a click on OK, never the real pointer; the verdicts from screen grabs: the
preview and then the copy are drawn to a sharp corner where the line's copy and the spline's end tangent meet,
and nothing is drawn past it (the preview's pale blue and the copy's blue both read as sketch blue; the grid does not). The geometry in detail is ``tests/unit/sketch/test_offset_spline_corner.py``'s."""

from __future__ import annotations

import math

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, has_colour_near, is_sketch_blue, key, move_to, settle, start_sketch_on_xy, typed
from tests.ui.sketch.test_sketch_chunk3_value_box import type_text
from tests.ui.sketch.test_sketch_chunk5_offset import dialogs, offset_dialog
from tests.unit.sketch.test_offset_spline_corner import cross_of_lines, end_tangent, right_of

DISTANCE = 8.0


def copy_drawn(rgb) -> bool:
    """A pixel of a committed spline copy: its blue stroke, or the grey dots of its fit points drawn over it (the grid is darker)."""
    return is_sketch_blue(rgb) or min(rgb) >= 120


def test_offset_round_the_outside_of_a_line_and_spline_corner_previews_and_draws_a_sharp_corner(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    # the spline first, then the line onto its start (a line drawn on into a spline would leave it along the line):
    # east along the line, then the spline leaves to the north; below and to the right is the outside
    spline = ed.sketch.entities[typed(session, "sketch.spline", {"points": [{"at": [x, y]} for x, y in [(10, -10), (15, 5), (5, 20), (-10, 25)]]})["added"][0]]
    typed(session, "sketch.line", {"points": [{"at": [-30.0, -10.0]}, {"at": [10.0, -10.0], "joins": f"{spline.id}.p0"}]})  # L1, its end joined, no badge
    settle(qtbot, canvas, 3)
    start, tangent = end_tangent(ed.sketch.entities[spline.id], True)
    own_end = right_of(start, tangent, DISTANCE)  # where the spline's equidistant curve begins
    corner = cross_of_lines(own_end, tangent, (0.0, -10.0 - DISTANCE), (1.0, 0.0))  # its end tangent carried back to the line's copy
    tail = math.dist(own_end, corner)
    middle = ((own_end[0] + corner[0]) / 2, (own_end[1] + corner[1]) / 2)
    past_line = (corner[0] + tail, corner[1])  # where the line's copy would run on past the corner
    past_tail = (corner[0] - tail * tangent[0], corner[1] - tail * tangent[1])  # where the tail would run on past it
    places = [at(canvas, session, *xy) for xy in (corner, middle, past_line, past_tail)]
    gaps = [math.hypot(p.x() - places[0].x(), p.y() - places[0].y()) for p in places[1:]]
    print(f"the tail is {tail:.2f} mm; the three places stand {gaps[0]:.1f}, {gaps[1]:.1f} and {gaps[2]:.1f} px from the corner")
    assert min(gaps) >= 6, "the places are too close to the corner to tell apart at this zoom"

    key(qtbot, window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    assert ed.tool_id == "offset"
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, -10, -10))  # the line: its chain is the line and the spline (6.5)
    assert set(ed.selection) == {"L1", spline.id} and dialog.curves.text() == "2 curves (an open chain)"
    move_to(canvas, at(canvas, session, -10, -30))  # the cursor below the line: the outside of the corner
    settle(qtbot, canvas, 3)
    assert ed.tool.side == 1
    type_text(qtbot, "8")
    settle(qtbot, canvas, 3)
    assert ed.tool.distance == DISTANCE and ed.tool.preview, "no preview: the corner is refused"
    assert dialog.message.text() == ""
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, places[0], is_sketch_blue, 1), "the preview is not drawn at the corner"
    assert has_colour_near(image, ratio, places[1], is_sketch_blue, 1), "the preview's straight tail is not drawn"
    assert not has_colour_near(image, ratio, places[2], is_sketch_blue, 2) and not has_colour_near(image, ratio, places[3], is_sketch_blue, 2), (
        "the preview runs on past the corner"
    )

    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None  # OK closes the dialog and the tool: the offset was made
    assert sorted(e.type for e in ed.sketch.entities.values()) == ["line", "line", "spline", "spline"]  # one copy per source
    move_to(canvas, at(canvas, session, -40, 30))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, places[0], is_sketch_blue, 1), "the copy's sharp corner is not drawn"
    assert has_colour_near(image, ratio, places[1], copy_drawn, 1), "the copy's straight tail is not drawn"
    assert not has_colour_near(image, ratio, places[2], copy_drawn, 2) and not has_colour_near(image, ratio, places[3], copy_drawn, 2), (
        "the copy runs on past the corner"
    )
    assert window.statusBar().currentMessage().startswith("Offset this line's chain of 2 curves by 8 mm")
