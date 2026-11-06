"""Item F6 (decision 207's reading of ``p2c4.step_07_value_box``, S39): a dimension placed, the tool waits for its next pick
and says so, where the status bar kept the prompt of the step just done. By real keys and clicks; the words are judged on the
screen against the picture of the same prompt drawn when the tool started.
"""

from __future__ import annotations

from PySide6.QtCore import Qt

from jjcad.plugins.sketch.dimension_tool import PROMPT_FIRST, PROMPT_SECOND
from tests.ui.sketch.conftest import at, click, draw_lines, editor, full_status, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, message_area

ON_LINE = (-20, 5)
PLACE = (-29, 17)


def started(window, canvas, session, qtbot):
    """A line and the Dimension tool: the picture of its first prompt."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (0, 20)], window=window)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_D)
    settle(qtbot, canvas, 3)
    assert full_status(window) == PROMPT_FIRST
    return message_area(window)


def placed(window, canvas, session, qtbot) -> None:
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    assert full_status(window) == PROMPT_SECOND
    target = at(canvas, session, *PLACE)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)


def test_a_placed_dimension_puts_the_first_prompt_back_with_its_value_box_open(window, canvas, session, qtbot):
    first = started(window, canvas, session, qtbot)
    placed(window, canvas, session, qtbot)
    assert open_box(window).isVisible() and editor(session).tool_id == "dimension"
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)
    assert full_status(window) == PROMPT_FIRST


def test_the_first_prompt_stands_through_the_value_box_and_the_next_pick_moves_on(window, canvas, session, qtbot):
    first = started(window, canvas, session, qtbot)
    placed(window, canvas, session, qtbot)
    open_box(window)
    type_text(qtbot, "45")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert editor(session).sketch.dimensions["d1"].value == 45.0
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)
    click(qtbot, canvas, at(canvas, session, *ON_LINE))  # the next pick
    assert full_status(window) == PROMPT_SECOND
    qtbot.waitUntil(lambda: message_area(window) != first, timeout=1000)


def test_a_dimension_made_driven_has_no_box_and_the_first_prompt_comes_back_too(window, canvas, session, qtbot):
    """The over-constraint dialog answered Create Driven: a second dimension on the same length."""
    first = started(window, canvas, session, qtbot)
    placed(window, canvas, session, qtbot)
    focused_key(qtbot, Qt.Key.Key_Escape)  # the box goes, the tool stays
    settle(qtbot, canvas, 3)
    assert editor(session).tool_id == "dimension"
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    target = at(canvas, session, *PLACE)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)
    settle(qtbot, canvas, 3)
    dimensions = editor(session).sketch.dimensions
    assert len(dimensions) == 2 and any(d.driven for d in dimensions.values())
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)
