"""Item N18 (decision 211, backlog P4 dropped as not Fusion): Fusion's 2-Tangent and 3-Tangent Circle take lines only
(SKT-CREATE-CIRCLES: "select 2 lines", "select 3 lines"; the API's ``SketchCircles.addByTwoTangents`` takes two
SketchLine). An arc or a circle clicked with either tool is refused in plain words naming it, in Fusion's object names,
and nothing is picked; a line clicked after it is taken. By real clicks; the words are judged on the status bar's pixels
as well as its text.
"""

from __future__ import annotations

import math

import pytest

from tests.ui.sketch.conftest import at, click, editor, full_status, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.ui.sketch.test_sketch_chunk4_shapes import create_button, pick_from_dropdown
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, message_area, text_shown

LINE = ((-45.0, -20.0), (-5.0, -20.0))
ARC = ((25.0, -5.0), 12.0, 0.3, 2.8)  # centre, radius, start and end angle
CIRCLE = ((-20.0, 20.0), 8.0)


def tangent_sketch(window, canvas, session, qtbot):
    """A line, an arc and a circle apart from each other; the lit pixels of the message area with no words."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    line = ed.sketch.add_line(*LINE)
    arc = ed.sketch.add_arc(*ARC)
    circle = ed.sketch.add_circle(*CIRCLE)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    settle(qtbot, canvas, 3)
    return line.id, arc.id, circle.id, lit(message_area(window))


@pytest.mark.parametrize(("command_id", "label"), [("sketch.circle.2tangent", "2-Tangent Circle"), ("sketch.circle.3tangent", "3-Tangent Circle")])
def test_a_tangent_circle_refuses_an_arc_and_a_circle_in_plain_words_and_takes_a_line_after(window, canvas, session, qtbot, command_id, label):
    line, arc, circle, empty = tangent_sketch(window, canvas, session, qtbot)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), command_id)
    settle(qtbot, canvas, 3)
    tool = editor(session).tool
    assert tool is not None and tool.label == label

    (cx, cy), radius, a0, a1 = ARC
    middle = (a0 + a1) / 2.0
    click(qtbot, canvas, at(canvas, session, cx + radius * math.cos(middle), cy + radius * math.sin(middle)))
    settle(qtbot, canvas, 3)
    assert full_status(window) == f"{label} takes lines only, not a Sketch Arc: pick a line", full_status(window)
    assert text_shown(window, qtbot, empty, True), "no words on the status bar after the arc's click"
    assert not tool.lines and editor(session).selection == [], (tool.lines, editor(session).selection)
    refused_arc = message_area(window)

    (ox, oy), r = CIRCLE
    click(qtbot, canvas, at(canvas, session, ox + r, oy))
    settle(qtbot, canvas, 3)
    assert full_status(window) == f"{label} takes lines only, not a Sketch Circle: pick a line", full_status(window)
    qtbot.waitUntil(lambda: message_area(window) != refused_arc, timeout=1000)  # the circle's own words drawn
    assert text_shown(window, qtbot, empty, True)
    assert not tool.lines and editor(session).selection == [], (tool.lines, editor(session).selection)

    (x0, y0), (x1, y1) = LINE
    click(qtbot, canvas, at(canvas, session, (x0 + x1) / 2.0, y0))
    settle(qtbot, canvas, 3)
    assert tool.lines == [line] and editor(session).selection == [line], (tool.lines, editor(session).selection)
    circles = [e.id for e in editor(session).sketch.entities.values() if e.type == "circle"]
    assert circles == [circle] and arc in editor(session).sketch.entities  # nothing made from the refused picks
