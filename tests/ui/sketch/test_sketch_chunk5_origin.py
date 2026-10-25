"""Phase 2 chunk 5, backlog P20 on the real window (decision 22 of 2026-10-25; reference 2.3: the sketch origin is a
point of every sketch, drawn only when selected): hovered with Select the origin shows a small cross in the hover
colour, clicked it is selected and the cross turns the selection colour, and the Dimension tool measures from it to
a point. QTest input on the real window, never the real pointer; the verdicts from screen grabs. The rules in
detail are ``tests/unit/sketch/test_origin.py``'s."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.ui import theme
from tests.ui.sketch.conftest import MIDDLE, at, click, drag, editor, grab_canvas, has_colour_near, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimension_tool import text_pixels
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter


def near(colour, tol: int = 40):
    def predicate(rgb) -> bool:
        return all(abs(int(a) - int(b)) <= tol for a, b in zip(rgb, colour))

    return predicate


def cross_drawn(image, ratio, origin: QPoint, colour) -> bool:
    """The cross's four arms, 4 px out from the origin, each in ``colour``."""
    return all(has_colour_near(image, ratio, origin + offset, near(colour), 1) for offset in (QPoint(4, 0), QPoint(-4, 0), QPoint(0, 4), QPoint(0, -4)))


def test_the_origin_shows_a_cross_when_hovered_or_selected_and_a_dimension_is_placed_from_it(window, canvas, session, qtbot, caplog):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_point((20.0, 12.0))  # P1
    ed.commit("Test geometry")
    origin = at(canvas, session, 0.0, 0.0)
    away = at(canvas, session, -30.0, 25.0)
    move_to(canvas, away)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert not cross_drawn(image, ratio, origin, theme.SKETCH_HOVER) and not cross_drawn(image, ratio, origin, theme.SKETCH_SELECTED)  # drawn only when hovered or selected
    move_to(canvas, origin + QPoint(2, 1))  # Select's hover
    settle(qtbot, canvas, 3)
    assert ed.hover == "origin"
    image, ratio = grab_canvas(window, canvas)
    assert cross_drawn(image, ratio, origin, theme.SKETCH_HOVER), "no hover cross at the origin"
    click(qtbot, canvas, origin + QPoint(2, 1))
    move_to(canvas, away)
    settle(qtbot, canvas, 3)
    assert ed.selection == ["origin"]
    image, ratio = grab_canvas(window, canvas)
    assert cross_drawn(image, ratio, origin, theme.SKETCH_SELECTED), "no selection cross at the origin"
    drag(qtbot, canvas, away, away + QPoint(60, -30), steps=3, button=MIDDLE)  # a pan: the cross follows the origin on screen
    settle(qtbot, canvas, 3)
    moved = at(canvas, session, 0.0, 0.0)
    assert (moved - origin).manhattanLength() > 40
    image, ratio = grab_canvas(window, canvas)
    assert cross_drawn(image, ratio, moved, theme.SKETCH_SELECTED) and not cross_drawn(image, ratio, origin, theme.SKETCH_SELECTED), "the cross did not follow the pan"
    origin = moved
    drag(qtbot, canvas, origin + QPoint(2, 1), origin + QPoint(40, -30))  # the origin is never dragged: nothing moves, no error
    assert ed.sketch.point("P1") == (20.0, 12.0) and len(ed.sketch.entities) == 1
    assert not [r.getMessage() for r in caplog.records if r.levelname == "ERROR"], "the drag on the origin raised in the canvas"
    key(qtbot, window, Qt.Key.Key_Escape)  # clears the selection
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert not cross_drawn(image, ratio, origin, theme.SKETCH_SELECTED)
    # the Dimension tool: the origin, then the point, then the text's place
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, origin + QPoint(1, -2))
    assert ed.tool.picks == ["origin"]
    click(qtbot, canvas, at(canvas, session, 20.0, 12.0))
    place = at(canvas, session, 4.0, 18.0)
    move_to(canvas, place)
    settle(qtbot, canvas)
    click(qtbot, canvas, place)
    ed = editor(session)
    (dimension,) = ed.sketch.dimensions.values()
    assert dimension.refs[0] == "origin" and dimension.refs[1] == "P1" and not dimension.driven
    assert dimension.value == pytest.approx({"distance": (20.0**2 + 12.0**2) ** 0.5, "distance_x": 20.0, "distance_y": 12.0}[dimension.type], abs=1e-6)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes[dimension.id]) >= 20, "no dimension text on screen"
