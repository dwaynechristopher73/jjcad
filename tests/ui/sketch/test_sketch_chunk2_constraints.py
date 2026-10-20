"""Phase 2 chunk 2: the constraint tools on real input, judged on screen
(reference 9.1 to 9.3, 14.10, 14.11): the Constraints panel, Horizontal/
Vertical taking the nearer axis and staying active, Equal copying the
first pick, a conflicting constraint refused with the culprits named and
nothing drawn differently, a redundant one refused with the approved
wording, pre-select then right-click listing only the valid constraints,
Delete Coincident splitting a chain, Fix turning the geometry green and
UnFix reverting it. ``qtbot``/``QTest`` input only; the real pointer never
moves."""

from __future__ import annotations

import math
import re

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import (
    full_status,
    CTRL,
    RIGHT,
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    status_label,
)

ZIGZAG = [(-50, -10), (-30, 8), (-10, -12), (10, 6)]


def is_fix_green(rgb) -> bool:
    r, g, b = rgb
    return g > r + 60 and g > b + 40


def constraint_button(window, type_name: str):
    """The Constraints panel's button, scrolled into view first by real clicks on the row's scroll
    bar when the row overflows a small screen (run 152: on the runner the Sketch tab's row is wider
    than the window since item 10's three Create buttons, and the H/V button started out clipped)."""
    from PySide6.QtTest import QTest

    row = window.region("toolbar").panel_row("sketch")
    button = row.button(f"sketch.constraint.{type_name}")
    if button is None:
        return None
    bar = row.scroll.horizontalScrollBar()
    viewport = row.scroll.viewport()
    for _ in range(40):
        left = button.mapTo(viewport, QPoint(0, 0)).x()
        if 0 <= left and left + button.width() <= viewport.width():
            break
        step = QPoint(bar.width() - 3, bar.height() // 2) if left + button.width() > viewport.width() else QPoint(3, bar.height() // 2)
        QTest.mouseClick(bar, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, step)  # the arrow at that end
        QApplication.instance().processEvents()
    return button


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


def test_constraints_panel_horizontal_vertical_tool_stays_active_and_takes_the_nearer_axis(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-20, -4)], window=window)  # slanted, nearer horizontal
    draw_lines(qtbot, canvas, session, [(10, -20), (13, 10)], window=window)  # near vertical
    ed = editor(session)
    dof = ed.report.dof
    row = window.region("toolbar").panel_row("sketch")
    assert "sketch.constraints" in [p.panel_id for p in row.panels]
    button = constraint_button(window, "horizontal_vertical")
    assert button is not None and button.isVisible() and button.toolTip()
    ratio = canvas.devicePixelRatioF()
    shot = window.screen().grabWindow(window.winId()).toImage()
    origin = button.mapTo(window, QPoint(0, 0))
    drawn = sum(
        1 for x in range(0, button.width(), 2) for y in range(0, button.height(), 2)
        if not is_background(_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))
    )
    assert drawn > 20  # the button's glyph and label are drawn
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    button = constraint_button(window, "horizontal_vertical")  # the toolbar rebuilds its row on the mode change
    assert ed.tool_id == "constraint.horizontal_vertical" and button.isChecked()
    click(qtbot, canvas, at(canvas, session, -35, -7))
    ed = editor(session)
    line = ed.sketch.entities["L1"]
    assert line.start[1] == pytest.approx(line.end[1], abs=1e-6) and ed.report.dof == dof - 1
    assert ed.tool_id == "constraint.horizontal_vertical"  # the tool stayed active (U24)
    image, ratio = grab_canvas(window, canvas)
    a, b = at(canvas, session, *line.start), at(canvas, session, *line.end)
    assert a.y() == b.y() and coverage(image, ratio, a, b, is_sketch_blue) >= 0.8
    click(qtbot, canvas, at(canvas, session, 11.5, -5))
    ed = editor(session)
    line = ed.sketch.entities["L2"]
    assert line.start[0] == pytest.approx(line.end[0], abs=1e-6) and ed.report.dof == dof - 2
    # two points: the first line's start and the second line's end align horizontally
    click(qtbot, canvas, at(canvas, session, *ed.sketch.point("L1.start")))
    click(qtbot, canvas, at(canvas, session, *ed.sketch.point("L2.end")))
    ed = editor(session)
    assert ed.sketch.point("L1.start")[1] == pytest.approx(ed.sketch.point("L2.end")[1], abs=1e-6)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert editor(session).tool is None and session.mode == "sketch" and not constraint_button(window, "horizontal_vertical").isChecked()


def test_equal_resizes_the_second_pick_and_a_conflict_is_refused_naming_both(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # 40 long, horizontal by inference
    draw_lines(qtbot, canvas, session, [(10, 10), (30, 20)], window=window)  # shorter, slanted
    ed = editor(session)
    first = ed.sketch.entities["L1"].length
    qtbot.mouseClick(constraint_button(window, "equal"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, -30, -10))
    click(qtbot, canvas, at(canvas, session, 20, 15))
    ed = editor(session)
    second = ed.sketch.entities["L2"]
    assert second.length == pytest.approx(first, abs=1e-6) and second.start == pytest.approx((10, 10), abs=0.3)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *second.start), at(canvas, session, *second.end), is_sketch_blue) >= 0.8
    key(qtbot, window, Qt.Key.Key_Escape)
    # fix both ends of the first line, then Horizontal/Vertical between a fixed point and a point at another height conflicts
    for ref in ("L1.start", "L1.end"):
        qtbot.mouseClick(constraint_button(window, "fix"), Qt.MouseButton.LeftButton)
        click(qtbot, canvas, at(canvas, session, *editor(session).sketch.point(ref)))
        key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    fixes = [c.id for c in ed.sketch.constraints.values() if c.type == "fix"]
    assert len(fixes) == 2
    ed.sketch.add_constraint("fix", ["L2.end"])
    ed.commit("Fix")
    settle(qtbot, canvas)
    ed = editor(session)
    constraints_before = list(ed.sketch.constraints)
    geometry_before = {eid: e.to_dict() for eid, e in ed.sketch.entities.items()}
    qtbot.mouseClick(constraint_button(window, "horizontal_vertical"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, *ed.sketch.point("L1.start")))
    click(qtbot, canvas, at(canvas, session, *ed.sketch.point("L2.end")))
    ed = editor(session)
    message = full_status(window)
    assert message.startswith("Horizontal cannot be added: it conflicts with the ") and "the Fix constraints on the first line's two ends and the second line's end" in message, message
    assert re.search(r"K\d+", message) is None and "the first line" in message and "the second line" in message, message  # words, never IDs (chunk 3 item 5)
    assert list(ed.sketch.constraints) == constraints_before  # nothing added
    assert {eid: e.to_dict() for eid, e in ed.sketch.entities.items()} == geometry_before  # nothing moved
    image, ratio = grab_canvas(window, canvas)
    for eid in ("L1", "L2"):  # both lines still drawn where they were
        line = ed.sketch.entities[eid]
        assert coverage(image, ratio, at(canvas, session, *line.start), at(canvas, session, *line.end), lambda c: not is_background(c)) >= 0.8
    # the same tool on the already horizontal first line: already satisfied, nothing added
    click(qtbot, canvas, at(canvas, session, -30, -10))
    assert full_status(window) == "Already satisfied by the existing constraints, so nothing was added"
    assert list(editor(session).sketch.constraints) == constraints_before
    key(qtbot, window, Qt.Key.Key_Escape)


def test_preselect_then_right_click_lists_only_the_valid_constraints_and_delete_coincident_splits_a_chain(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    empty = at(canvas, session, 60, 40)
    mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(ZIGZAG, ZIGZAG[1:])]
    click(qtbot, canvas, at(canvas, session, *mids[0]))
    click(qtbot, canvas, at(canvas, session, *mids[2]), modifiers=CTRL)
    assert ed.selection == ["L1", "L3"]
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, empty)
    menu = window.marking_menu
    listed = [i.spec.id for i in menu.list_items]
    assert set(listed) == {"edit.delete", "sketch.toggle_construction", "sketch.constraint.equal", "sketch.constraint.parallel", "sketch.constraint.perpendicular", "sketch.constraint.collinear"}  # Normal / Construction sits in the list too (reference 2.4)
    # the list is drawn: a row's label pixels are not background
    settle(qtbot, canvas)
    shot = window.screen().grabWindow(window.winId()).toImage()
    row = next(i for i in menu.list_items if i.spec.id == "sketch.constraint.parallel")
    centre = menu.mapTo(window, row.rect.center())
    ratio = canvas.devicePixelRatioF()
    strip = {_rgb(shot.pixelColor(round((centre.x() + dx) * ratio), round(centre.y() * ratio))) for dx in range(-40, 41, 2)}
    assert len(strip) >= 2  # label text over the row's background
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, row.rect.center())  # Parallel from the list
    settle(qtbot, canvas)
    ed = editor(session)
    assert any(c.type == "parallel" for c in ed.sketch.constraints.values())
    key(qtbot, window, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_Escape)
    # a chain joint: select it, right-click, Delete Coincident; the ends come apart
    joint = at(canvas, session, *ed.sketch.point("L1.end"))
    click(qtbot, canvas, joint)
    assert editor(session).selection in (["L1.end"], ["L2.start"])
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, joint)
    menu = window.marking_menu
    listed = [i.spec.id for i in menu.list_items]
    assert "sketch.delete_coincident" in listed and "sketch.constraint.fix" in listed and "sketch.constraint.parallel" not in listed
    row = next(i for i in menu.list_items if i.spec.id == "sketch.delete_coincident")
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, row.rect.center())
    settle(qtbot, canvas)
    ed = editor(session)
    assert not any(c.type == "coincident" and "L1.end" in c.refs for c in ed.sketch.constraints.values())
    assert "L1.end" in ed.sketch.free_endpoints() and "L2.start" in ed.sketch.free_endpoints()
    # drag one of the two ends away: they are apart on screen
    drag(qtbot, canvas, joint, joint + QPoint(0, -40), steps=4)
    ed = editor(session)
    image, ratio = grab_canvas(window, canvas)
    assert math.dist(ed.sketch.point("L1.end"), ed.sketch.point("L2.start")) > 5
    assert has_colour_near(image, ratio, at(canvas, session, *ed.sketch.point("L1.end")), is_sketch_blue, radius=3)
    assert has_colour_near(image, ratio, at(canvas, session, *ed.sketch.point("L2.start")), is_sketch_blue, radius=3)


def test_fix_turns_geometry_green_and_counts_as_constrained_and_unfix_reverts(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    ed = editor(session)
    a, b = at(canvas, session, *ed.sketch.point("L1.start")), at(canvas, session, *ed.sketch.point("L1.end"))
    qtbot.mouseClick(constraint_button(window, "fix"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, -25, -2.5))
    ed = editor(session)
    assert ed.report.dof == 0 and ed.report.constrained["L1"] is True and ed.fix_on("L1") is not None
    move_to(canvas, at(canvas, session, 60, 40))  # the cursor off the line: hover shows over the fix colour
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, a, b, is_fix_green) >= 0.7
    assert status_label(window) == "Sketch1: Fully constrained"
    click(qtbot, canvas, at(canvas, session, -25, -2.5))  # the same tool on green geometry: UnFix
    ed = editor(session)
    assert ed.fix_on("L1") is None and ed.report.dof == 4
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, a, b, is_sketch_blue) >= 0.7
    key(qtbot, window, Qt.Key.Key_Escape)
