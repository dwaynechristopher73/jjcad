"""Chunk 6b item N28 (backlog P24; Confirm row U106) on the real window: Extend that joins a collinear line makes one
line of the two, and an arc that comes round to a curve at its own start becomes a circle (the Fusion API's
``SketchCurve.extend``: "If the extend joins a curve to another, the two original curves are deleted and a new curve is
returned"; "If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned").
QTest moves and clicks on the canvas, never the real pointer; the verdicts from screen grabs: the hover's red preview
runs to where the curve will end, and after the click the curve is drawn there in the sketch's blue. The outcomes in
detail are ``tests/unit/sketch/test_extend_merge.py``'s."""

from __future__ import annotations

import math

from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import at, click, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_document_units import screen_pixels
from tests.ui.sketch.test_sketch_chunk5_trim import add_lines, blue_or_red, is_trim_red


def start_extend(qtbot, window, ed) -> None:
    toolbar_run(qtbot, window, "sketch.extend")
    QApplication.instance().processEvents()
    assert ed.tool_id == "extend"


def test_extend_previews_through_a_collinear_line_to_its_far_end_and_a_click_makes_one_line_of_the_two(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    add_lines(ed, [((-40, 2.5), (-15, 2.5)), ((-5, 2.5), (15, 2.5)), ((30, -17.5), (30, 22.5))])  # L1, L2 ahead of it on its line, L3 beyond
    settle(qtbot, canvas, 3)
    start_extend(qtbot, window, ed)
    move_to(canvas, at(canvas, session, -19, 2.5))  # near L1's right-hand end
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (-10, 5, 12):  # the preview: across the gap and along the line it joins, to that line's far end
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5), is_trim_red, 1), x
    assert not has_colour_near(image, ratio, at(canvas, session, 22, 2.5), blue_or_red, 1)  # and no further: not on to L3
    quiet = sum(1 for r, g, b in screen_pixels(window, window.statusBar()) if min(r, g, b) >= 150)
    click(qtbot, canvas, at(canvas, session, -19, 2.5))
    move_to(canvas, at(canvas, session, -30, 30))  # off every curve: no preview
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (-30, -10, 5, 12):  # one line, drawn across what was the gap
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5), is_sketch_blue, 2), x
    assert not has_colour_near(image, ratio, at(canvas, session, 22, 2.5), blue_or_red, 1)
    lines = {eid: e for eid, e in ed.sketch.entities.items() if e.type == "line"}
    assert sorted(lines) == ["L1", "L3"] and math.dist(lines["L1"].end, (15, 2.5)) < 1e-6 and math.dist(lines["L1"].start, (-40, 2.5)) < 1e-6
    assert window.statusBar().currentMessage() == "Extended this line to join the second line: one line now"
    qtbot.waitUntil(
        lambda: sum(1 for r, g, b in screen_pixels(window, window.statusBar()) if min(r, g, b) >= 150) > quiet + 40, timeout=2000
    )  # said on the status bar
    assert ed.tool_id == "extend"  # the tool stays, as before


def test_extend_previews_an_arc_round_to_the_curve_at_its_own_start_and_a_click_makes_it_a_circle(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_arc((0.0, 2.5), 15.0, 0.0, math.pi / 2)  # A1: from (15, 2.5) round to (0, 17.5)
    ed.sketch.add_circle((22.5, 2.5), 7.5)  # C1, touching A1's circle at A1's start and nowhere else
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    start_extend(qtbot, window, ed)
    near_end = (15 * math.cos(1.4), 2.5 + 15 * math.sin(1.4))  # on the arc, near its end
    left, bottom = (-15.0, 2.5), (0.0, -12.5)  # on the rest of the circle
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *left), blue_or_red, 1)  # nothing there yet
    move_to(canvas, at(canvas, session, *near_end))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for place in (left, bottom):  # the preview: all the way round
        assert has_colour_near(image, ratio, at(canvas, session, *place), is_trim_red, 1), place
    click(qtbot, canvas, at(canvas, session, *near_end))
    move_to(canvas, at(canvas, session, -35, 30))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for place in (left, bottom, (15 * math.cos(0.8), 2.5 + 15 * math.sin(0.8))):  # a whole circle in the sketch's blue
        assert has_colour_near(image, ratio, at(canvas, session, *place), is_sketch_blue, 2), place
    kinds = sorted(e.type for e in ed.sketch.entities.values())
    assert kinds == ["circle", "circle"] and any(math.dist(e.center, (0, 2.5)) < 1e-6 and abs(e.radius - 15) < 1e-6 for e in ed.sketch.entities.values())
    assert window.statusBar().currentMessage() == "Extended this arc all the way round: a circle now"
