"""Item F6 (decision 207's reading of ``p2c4.step_07_value_box``, S39): a dimension placed, the tool waits for its next pick
and says so, where the status bar kept the prompt of the step just done. By real keys and clicks; the words are judged on the
screen against the picture of the same prompt drawn when the tool started.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from jjcad.plugins.sketch import controller as sketch_controller
from jjcad.plugins.sketch.controller import controller
from jjcad.plugins.sketch.dimension_tool import PROMPT_FIRST, PROMPT_SECOND
from jjcad.plugins.sketch.feature import SketchFeature
from tests.ui.sketch.conftest import at, click, draw_lines, editor, full_status, grab_canvas, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text, value_box
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, message_area, text_shown

ON_LINE = (-20, 5)
PLACE = (-29, 17)


def started(window, canvas, session, qtbot):
    """A line and the Dimension tool: the picture of its first prompt, and the lit pixels of the area with no words."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (0, 20)], window=window)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    settle(qtbot, canvas, 3)
    empty = lit(message_area(window))
    key(qtbot, window, Qt.Key.Key_D)
    settle(qtbot, canvas, 3)
    assert full_status(window) == PROMPT_FIRST
    return message_area(window), empty


def placed(window, canvas, session, qtbot) -> None:
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    assert full_status(window) == PROMPT_SECOND
    target = at(canvas, session, *PLACE)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)


def test_a_placed_dimension_puts_the_first_prompt_back_with_its_value_box_open(window, canvas, session, qtbot):
    first, _empty = started(window, canvas, session, qtbot)
    placed(window, canvas, session, qtbot)
    assert open_box(window).isVisible() and editor(session).tool_id == "dimension"
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)
    assert full_status(window) == PROMPT_FIRST


def test_the_first_prompt_stands_through_the_value_box_and_the_next_pick_moves_on(window, canvas, session, qtbot):
    first, _empty = started(window, canvas, session, qtbot)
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


def test_the_first_prompt_stands_through_esc_on_the_box_and_goes_with_the_tool(window, canvas, session, qtbot):
    """F6's review, major 2: the prompt is the tool's own (P38, U88), so it goes when the tool ends, by whichever road."""
    first, empty = started(window, canvas, session, qtbot)
    placed(window, canvas, session, qtbot)
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_Escape)  # the box goes, the tool stays
    settle(qtbot, canvas, 3)
    assert not value_box(window).is_open and editor(session).tool_id == "dimension"
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)
    focused_key(qtbot, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    assert editor(session).tool is None
    assert text_shown(window, qtbot, empty, False), f"the prompt stayed after the tool ended: {full_status(window)!r}"


def second_on_the_same_length(window, canvas, session, qtbot) -> None:
    placed(window, canvas, session, qtbot)
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_Escape)  # the box goes, the tool stays
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    target = at(canvas, session, *PLACE)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)
    settle(qtbot, canvas, 3)


def test_a_dimension_made_driven_has_no_box_and_the_first_prompt_comes_back_too(window, canvas, session, qtbot):
    """The over-constraint dialog answered Create Driven: a second dimension on the same length."""
    first, _empty = started(window, canvas, session, qtbot)
    second_on_the_same_length(window, canvas, session, qtbot)
    dimensions = editor(session).sketch.dimensions
    assert len(dimensions) == 2 and any(d.driven for d in dimensions.values())
    assert not value_box(window).is_open
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)


def test_cancel_on_the_over_constraint_dialog_puts_the_first_prompt_back(window, canvas, session, qtbot, monkeypatch):
    """F6's review, major 3: nothing made and no pick held, so the tool is back at its first prompt."""
    first, _empty = started(window, canvas, session, qtbot)
    monkeypatch.setattr(sketch_controller, "DIALOG_ANSWER", lambda: False)
    second_on_the_same_length(window, canvas, session, qtbot)
    assert list(editor(session).sketch.dimensions) == ["d1"] and editor(session).tool.picks == []
    qtbot.waitUntil(lambda: message_area(window) == first, timeout=1000)


def test_a_commit_refused_by_the_safety_net_keeps_its_words_and_opens_no_box(window, canvas, session, qtbot, monkeypatch):
    """F6's review, major 1: the regeneration raising on the new dimension; the refusal is said (decision 52), and neither a
    prompt nor a value box for a dimension that was never made stands over it."""
    first, empty = started(window, canvas, session, qtbot)
    real = SketchFeature.execute

    def execute(self, ctx):
        if self.params.get("dimensions"):
            raise RuntimeError("no result")
        return real(self, ctx)

    monkeypatch.setattr(SketchFeature, "execute", execute)
    placed(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    assert full_status(window) == "Add d1 was not done, so nothing changed: the model could not be rebuilt with the result."
    assert not value_box(window).is_open and not editor(session).sketch.dimensions
    qtbot.waitUntil(lambda: message_area(window) != first, timeout=1000)
    assert text_shown(window, qtbot, empty, True)
    assert editor(session).tool_id == "dimension"


def test_a_dimension_is_drawn_below_a_pixel_a_millimetre(window, canvas, session, qtbot):
    """Found reading p2c6b's step 12: the box took the value and closed, and nothing was drawn. By real input at 0.45 px a
    millimetre, the dimension's text judged on the canvas's pixels."""
    session.new_document()
    settle(qtbot, canvas)
    start_sketch_on_xy(qtbot, canvas, session, zoom=0.05)
    settle(qtbot, canvas, 3)
    width, height = canvas.width(), canvas.height()
    a, b = QPoint(width // 4, height // 3), QPoint(width // 2, height // 3)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, a)
    click(qtbot, canvas, b)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_D)
    middle = QPoint((a.x() + b.x()) // 2, a.y())
    click(qtbot, canvas, middle)
    target = QPoint(middle.x(), middle.y() + 70)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    painter = controller(session)._painter()
    assert list(painter.dimension_boxes) == ["d1"], "the dimension was not drawn"
    rect = painter.dimension_boxes["d1"]
    image, ratio = grab_canvas(window, canvas)
    light = sum(
        1
        for x in range(int(rect.left()), int(rect.right()))
        for y in range(int(rect.top()), int(rect.bottom()))
        if image.pixelColor(round(x * ratio), round(y * ratio)).lightness() > 120
    )
    assert light > 20, f"the dimension's text is not on the canvas ({light} light pixels over {rect})"
