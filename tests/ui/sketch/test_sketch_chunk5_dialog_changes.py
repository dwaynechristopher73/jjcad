"""Phase 2 chunk 5, Dwayne's finding F1 (session 7b, item C): the sketch changing under an open modify dialog.

F1: with the Rectangular Pattern dialog open (Objects "2 selected": a mirror copy and a line), Ctrl+Z undid the
mirror and every painted frame raised ``KeyError: 'C12'`` from the copy check boxes, which read the tool's first
object (``CopyCheckBoxes.anchors``); reproduced by real input in session 7b's item A. The six modify tools keep
the names of what they act on (Offset its chain, Mirror its objects and line, the patterns their objects, direction
lines and centre, Scale its entities and point, Move/Copy its objects and points), and Undo, Redo and Delete replace
the working copy under them. Each test here holds names in a tool by real clicks, then takes the held entity away
with Ctrl+Z (and with Del for two of them) pressed on the widget that holds the keyboard, as a user's key would go,
paints and moves over the canvas, redoes, and clicks OK: nothing raises, and the tool holds only names that exist.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import badge_rects
from jjcad.core.sketch.pattern import default_params
from tests.ui.sketch.conftest import LEFT, at, click, full_status, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

CTRL = Qt.KeyboardModifier.ControlModifier
CENTRE, RADIUS = (-25.0, -10.0), 4.0  # C1, the second commit: the one Ctrl+Z takes away
RIM = (CENTRE[0] + RADIUS, CENTRE[1])
LINE = ((0.0, -20.0), (0.0, 20.0))  # L1, the first commit
ON_LINE = (0.0, 7.5)  # a click on L1, clear of the grid lines (KB B6)
EMPTY = (40.0, 32.5)  # a click on nothing: the canvas takes the keyboard, the tool takes no pick

# tool: (how it starts, the clicks that follow on the canvas, the dialog's selector button clicked first, Del too)
CASES = {
    "offset": ("sketch.offset", [], None, False),  # C1 selected first: its chain
    "mirror": ("sketch.mirror", [ON_LINE], None, True),  # C1 the object, L1 the mirror line
    "pattern.rectangular": ("sketch.pattern.rectangular", [ON_LINE], None, True),  # Objects C1 and L1 (F1's own case)
    "pattern.circular": ("sketch.pattern.circular", [LINE[0]], "center", False),  # Objects C1, Center Point L1's start
    "scale": ("sketch.scale", [LINE[1]], None, False),  # Entities C1, Point L1's end
    "move": ("M", [], None, False),  # Move Object C1, by its key
}


def held(tool) -> list[str]:
    """Every entity name or point reference the tool keeps."""
    names = [*(getattr(tool, "objects", None) or []), *(getattr(tool, "entities", None) or [])]
    names += [v for v in (getattr(tool, a, None) for a in ("line_id", "chain_id", "point_ref", "pivot_ref", "from_ref", "to_ref")) if isinstance(v, str)]
    chain = getattr(tool, "chain", None)
    names += list(getattr(chain, "ids", None) or [])
    params = getattr(tool, "params", None) or {}
    names += [line for line in ((params.get(d) or {}).get("line") for d in ("direction1", "direction2")) if line]
    if params.get("center"):
        names.append(params["center"])
    return names


def all_exist(ed) -> bool:
    return all(n in ed.sketch.entities or ed.sketch.is_point_ref(n) for n in held(ed.tool))


def paint_and_move(qtbot, canvas, session) -> None:
    """Frames painted and the cursor moved over the geometry, as the dialog's previews and check boxes see them."""
    for point in ((-20.0, -2.5), (2.5, 2.5), (-30.0, -17.5)):
        move_to(canvas, at(canvas, session, *point))
        settle(qtbot, canvas, 2)


@pytest.mark.parametrize("tool_id", list(CASES))
def test_undo_redo_and_delete_under_an_open_modify_dialog_leave_the_tool_working(window, canvas, session, qtbot, tool_id):
    start, picks, selector, delete = CASES[tool_id]
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line(*LINE)  # L1
    ed.commit("Test line")
    ed.sketch.add_circle(CENTRE, RADIUS)  # C1
    ed.commit("Test circle")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *RIM))  # C1 selected before the tool starts
    assert ed.selection == ["C1"]
    if start == "M":
        focused_key(qtbot, Qt.Key.Key_M)  # the canvas holds the keyboard after the click
    else:
        qtbot.mouseClick(modify_button(window, start), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == tool_id
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None
    if selector:
        qtbot.mouseClick(getattr(dialog, selector), LEFT)
    for point in picks:
        click(qtbot, canvas, at(canvas, session, *point))
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # the canvas takes the keyboard; nothing is picked
    assert "C1" in held(ed.tool), f"the {tool_id} tool does not hold C1: {held(ed.tool)}"
    paint_and_move(qtbot, canvas, session)

    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # Ctrl+Z on the canvas: the circle's commit undone, C1 gone
    assert "C1" not in ed.sketch.entities
    paint_and_move(qtbot, canvas, session)
    assert ed.tool_id == tool_id and dialog is window.region("command_dialogs").active_widget, "the dialog closed on Ctrl+Z"
    assert all_exist(ed), f"after Ctrl+Z the {tool_id} tool still holds {held(ed.tool)}"

    focused_key(qtbot, Qt.Key.Key_Y, CTRL)  # Ctrl+Y: C1 back (not taken back into the dialog)
    assert "C1" in ed.sketch.entities
    paint_and_move(qtbot, canvas, session)
    assert ed.tool_id == tool_id and all_exist(ed)

    if delete:  # Del on the selection the tool shows (L1): the line goes, and with it the tool's hold on it
        assert "L1" in ed.selection
        focused_key(qtbot, Qt.Key.Key_Delete)
        assert "L1" not in ed.sketch.entities
        paint_and_move(qtbot, canvas, session)
        assert ed.tool_id == tool_id and all_exist(ed), f"after Del the {tool_id} tool still holds {held(ed.tool)}"

    qtbot.mouseClick(dialog.ok, LEFT)  # OK with what is left: made, or refused in plain English; never a crash
    paint_and_move(qtbot, canvas, session)
    assert ed.tool is None or ed.message, f"OK neither ended the {tool_id} tool nor said why"


def test_after_ctrl_z_takes_one_of_two_objects_the_rectangular_pattern_patterns_the_other(window, canvas, session, qtbot):
    """F1's own case end to end: Objects a circle and a line, Ctrl+Z takes the circle, OK patterns the line."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line(*LINE)
    ed.commit("Test line")
    ed.sketch.add_circle(CENTRE, RADIUS)
    ed.commit("Test circle")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *RIM))
    qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)
    dialog = window.region("command_dialogs").active_widget
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    assert ed.tool.objects == ["C1", "L1"] and dialog.objects.text() == "2 selected"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    paint_and_move(qtbot, canvas, session)
    assert ed.tool.objects == ["L1"] and dialog.objects.text() == "1 selected"
    qtbot.mouseClick(dialog.ok, LEFT)
    move_to(canvas, at(canvas, session, 30.0, 30.0))
    settle(qtbot, canvas, 3)
    assert ed.tool is None
    image, ratio = grab_canvas(window, canvas)
    for x in (5.0, 10.0):  # Extent 10 over 3: the line's copies 5 and 10 mm along X (U60)
        assert has_colour_near(image, ratio, at(canvas, session, x, 12.5), is_sketch_blue, 1), f"no copy of the line drawn at x = {x}"


def test_a_pattern_being_edited_that_ctrl_z_takes_away_closes_its_dialog_with_a_plain_message(window, canvas, session, qtbot):
    """The badge's double-click reopens a pattern's dialog to edit it (U38); Ctrl+Z then undoes the pattern itself."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(CENTRE, RADIUS)
    ed.commit("Test circle")
    params = default_params("rectangular")
    params["direction2"]["quantity"] = 1
    assert ed.pattern("rectangular", ["C1"], params)  # the last commit: the pattern
    settle(qtbot, canvas, 3)
    link = next(c for c in ed.sketch.constraints.values() if c.type == "pattern")
    rect = next(r for a, r in badge_rects(ed.sketch, painter(window)._project) if a.constraint_id == link.id)
    centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
    qtbot.mouseDClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)
    QApplication.instance().processEvents()
    assert ed.tool_id == "pattern.rectangular" and ed.tool.editing == link.id
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # the canvas takes the keyboard
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # the pattern undone under its open dialog
    paint_and_move(qtbot, canvas, session)
    assert link.id not in ed.sketch.constraints
    assert ed.tool is None and window.region("command_dialogs").active_widget is None, "the dialog stayed open on a pattern that is gone"
    assert "pattern this dialog was editing is gone" in full_status(window)


def test_a_direction_line_ctrl_z_takes_away_goes_back_to_the_sketch_axis_and_ok_patterns_along_it(window, canvas, session, qtbot):
    """Direction 1 picked as a line; Ctrl+Z takes the line away: the selector reads X axis and OK patterns along X,
    as it reads (not refused over a line that is gone)."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(CENTRE, RADIUS)  # C1
    ed.commit("Test circle")
    ed.sketch.add_line(*LINE)  # L1, the last commit
    ed.commit("Test line")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *RIM))
    qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)
    dialog = window.region("command_dialogs").active_widget
    qtbot.mouseClick(dialog.direction[1], LEFT)
    click(qtbot, canvas, at(canvas, session, *ON_LINE))
    assert ed.tool.params["direction1"]["line"] == "L1"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    paint_and_move(qtbot, canvas, session)
    assert "L1" not in ed.sketch.entities and dialog.direction[1].text() == "X axis"
    qtbot.mouseClick(dialog.ok, LEFT)
    move_to(canvas, at(canvas, session, 30.0, 30.0))
    settle(qtbot, canvas, 3)
    assert ed.tool is None, f"OK was refused: {ed.message}"
    image, ratio = grab_canvas(window, canvas)
    for dx in (5.0, 10.0):  # Extent 10 over 3 along X: copies 5 and 10 mm right of the seed, drawn (45 degrees round each rim)
        assert has_colour_near(image, ratio, at(canvas, session, CENTRE[0] + dx + 2.83, CENTRE[1] + 2.83), is_sketch_blue, 1), f"no copy drawn {dx} mm along X"


def test_offset_reads_its_chain_again_when_ctrl_z_takes_one_curve_of_it(window, canvas, session, qtbot):
    """The picked line stays; the line joined to its end, the last commit, goes: the chain is that one line now."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line(*LINE)  # L1
    ed.commit("Test line")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    focused_key(qtbot, Qt.Key.Key_L)  # L2 drawn from L1's end by real clicks: joined to it, one commit
    click(qtbot, canvas, at(canvas, session, *LINE[1]))
    click(qtbot, canvas, at(canvas, session, 22.5, 27.5))
    focused_key(qtbot, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 2)
    assert set(ed.sketch.entities) == {"L1", "L2"}
    click(qtbot, canvas, at(canvas, session, *ON_LINE))  # L1 selected
    qtbot.mouseClick(modify_button(window, "sketch.offset"), LEFT)
    assert ed.tool_id == "offset" and list(ed.tool.chain.ids) and set(ed.tool.chain.ids) == {"L1", "L2"}
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # L2's commit undone
    paint_and_move(qtbot, canvas, session)
    assert set(ed.sketch.entities) == {"L1"}
    assert ed.tool_id == "offset" and ed.tool.chain_id == "L1" and list(ed.tool.chain.ids) == ["L1"], f"the chain still reads {list(ed.tool.chain.ids)}"
