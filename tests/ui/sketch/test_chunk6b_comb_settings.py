"""Phase 2 chunk 6b item N17 (backlog P3; reference 5.8; Confirm row U99): Toggle Curvature Display turning a spline's
comb on opens Setup Curvature Display in the Command panel, its Density (the teeth along the spline, 2 to 100) and
Scale (times the longest tooth); each change shows on the comb at once, OK keeps it, Cancel and Esc take the command
back (the comb off, its settings as they were); a second Toggle Curvature Display hides the comb and opens nothing.

Real input on the window (the right-click list by QTest presses, the fields by key clicks; never the real pointer),
judged on screen grabs at the teeth the painter draws.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from jjcad.core.sketch import splines
from tests.ui.sketch.conftest import LEFT, at, click, count_matching, editor, grab_canvas, has_colour_near, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimension_tool import choose
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk4_polygon_slot_ellipse import away
from tests.ui.sketch.test_sketch_chunk4_spline import FIT, draw_spline, is_comb_violet, right_click_list, select, splines_of


def toggle(qtbot, canvas, window, session, spline) -> None:
    """Right-click the spline, Toggle Curvature Display from the list."""
    pos = select(qtbot, canvas, session, spline)
    menu = right_click_list(qtbot, canvas, window, pos)
    choose(qtbot, canvas, menu, "sketch.spline.comb")
    settle(qtbot, canvas)


def dialog_of(window):
    dialogs = window.region("command_dialogs")
    return dialogs.active_widget if dialogs.active_command == "sketch.spline.comb_setup" else None


def type_into(qtbot, field, text: str) -> None:
    """A click in the field, everything in it selected, the text typed by key clicks (each digit one change)."""
    edit = field.lineEdit()
    qtbot.mouseClick(edit, LEFT)
    QTest.keyClick(edit, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(edit, text)


def shown(window, canvas, session, spline_id) -> tuple[list, float, float]:
    """The comb as drawn now: its teeth (the painter's), the share whose middle is violet on screen, the share whose tip is."""
    image, ratio = grab_canvas(window, canvas)  # the caller moved the pointer away and let the canvas paint

    def pixels(p, tip) -> float:
        a, b = at(canvas, session, *p), at(canvas, session, *tip)
        return math.hypot(a.x() - b.x(), a.y() - b.y())

    teeth = [(p, tip) for p, tip in painter(window).comb_teeth(editor(session), spline_id) if pixels(p, tip) >= 8.0]  # clear of the curve's own line
    if not teeth:
        return [], 0.0, 0.0
    middles = sum(has_colour_near(image, ratio, at(canvas, session, (p[0] + t[0]) / 2, (p[1] + t[1]) / 2), is_comb_violet, radius=2) for p, t in teeth)
    tips = sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for _p, t in teeth)
    return teeth, middles / len(teeth), tips / len(teeth)


def longest(teeth) -> tuple[tuple[float, float], tuple[float, float]]:
    return max(teeth, key=lambda pt: math.dist(*pt))


def test_toggle_curvature_display_opens_setup_curvature_display_whose_density_and_scale_show_at_once_and_ok_keeps(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)
    toggle(qtbot, canvas, window, session, spline)
    dialog = dialog_of(window)
    assert dialog is not None, "Toggle Curvature Display opened no Setup Curvature Display"
    default = splines.comb_teeth_count(len(spline.knots))
    assert dialog.density.value() == default and dialog.scale.value() == 1.0, (dialog.density.value(), dialog.scale.value())
    settle(qtbot, canvas, 3)
    before, middles, _tips = shown(window, canvas, session, spline.id)
    assert len(before) >= 6 and middles >= 0.6, f"the comb is not drawn: {len(before)} teeth, {middles:.2f} drawn"

    type_into(qtbot, dialog.density, "10")  # teeth between the default ones: a comb that ignored Density would miss them
    settle(qtbot, canvas, 3)
    teeth, middles, _tips = shown(window, canvas, session, spline.id)
    assert len(painter(window).comb_teeth(editor(session), spline.id)) == 10 and middles >= 0.6, f"Density 10: {len(teeth)} teeth, {middles:.2f} drawn"
    (p, tip) = longest(teeth)
    far = (p[0] + 2 * (tip[0] - p[0]), p[1] + 2 * (tip[1] - p[1]))  # where the longest tooth ends at Scale 2
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *far), is_comb_violet, radius=2), "violet already beyond the longest tooth"

    type_into(qtbot, dialog.scale, "2")
    settle(qtbot, canvas, 3)
    teeth, _middles, tips = shown(window, canvas, session, spline.id)
    image, ratio = grab_canvas(window, canvas)
    assert tips >= 0.6 and has_colour_near(image, ratio, at(canvas, session, *far), is_comb_violet, radius=2), (
        "Scale 2 does not draw the longest tooth twice as long"
    )

    previewed = count_matching(image, is_comb_violet)  # the comb as the dialog showed it, whatever overlays cover
    _teeth, middles_set, _tips = shown(window, canvas, session, spline.id)  # Density 10 at Scale 2, the same overlays as after OK
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert dialog_of(window) is None, "OK left the dialog open"
    assert editor(session).comb_settings[spline.id] == (10, 2.0) and spline.id in editor(session).combs
    image, ratio = grab_canvas(window, canvas)
    kept = count_matching(image, is_comb_violet)
    assert previewed > 50 and kept >= 0.85 * previewed, f"OK did not keep the comb as previewed: {kept} violet pixels after, {previewed} before"
    assert has_colour_near(image, ratio, at(canvas, session, *far), is_comb_violet, radius=2), "after OK the longest tooth is no longer twice as long"
    _teeth, middles, _tips = shown(window, canvas, session, spline.id)  # N17's review, major 3: the comb as set, on pixels
    assert len(painter(window).comb_teeth(editor(session), spline.id)) == 10 and middles >= middles_set - 0.1, (
        f"after OK the comb has not its ten teeth ({middles:.2f} drawn, {middles_set:.2f} before OK)"
    )
    teeth = [(p, t) for p, t in painter(window).comb_teeth(editor(session), spline.id)]

    toggle(qtbot, canvas, window, session, spline)  # a second Toggle Curvature Display: the comb goes, no dialog
    assert dialog_of(window) is None and spline.id not in editor(session).combs
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for _p, t in teeth) == 0, "the comb is still drawn"

    toggle(qtbot, canvas, window, session, spline)  # on again: the dialog shows the spline's own settings
    dialog = dialog_of(window)
    assert dialog is not None and dialog.density.value() == 10 and abs(dialog.scale.value() - 2.0) < 1e-9
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)


def test_esc_from_the_canvas_another_dialog_and_finish_sketch_close_it_as_cancel(window, canvas, session, qtbot):
    """N17's review, blocker and major 1: Esc with the keyboard on the canvas goes through the panel's x (decision 62),
    another command's dialog takes the panel, Finish Sketch ends the sketch: each closes Setup Curvature Display as Cancel,
    the comb off and its settings as they were, never as OK."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)

    def opened_at_30():
        toggle(qtbot, canvas, window, session, spline)
        dialog = dialog_of(window)
        assert dialog is not None
        type_into(qtbot, dialog.density, "30")
        settle(qtbot, canvas, 3)
        return [t for _p, t in painter(window).comb_teeth(editor(session), spline.id)]

    def taken_back(how: str, tips) -> None:
        settle(qtbot, canvas, 3)
        assert dialog_of(window) is None, f"{how}: Setup Curvature Display still open"
        ed = session.active_sketch
        if ed is not None:
            assert spline.id not in ed.combs and spline.id not in ed.comb_settings and ed.comb_setup is None, f"{how} kept the comb as previewed"
            move_to(canvas, away(canvas, session))
            settle(qtbot, canvas, 3)
            image, ratio = grab_canvas(window, canvas)
            assert sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for t in tips) == 0, f"{how}: the comb is still drawn"

    tips = opened_at_30()
    click(qtbot, canvas, away(canvas, session))  # the keyboard on the canvas, not in the dialog's boxes
    key(qtbot, window, Qt.Key.Key_Escape)
    taken_back("Esc from the canvas", tips)

    tips = opened_at_30()
    select(qtbot, canvas, session, spline)
    key(qtbot, window, Qt.Key.Key_M)  # Move/Copy's dialog takes the Command panel
    settle(qtbot, canvas)
    assert window.region("command_dialogs").active_command != "sketch.spline.comb_setup"
    taken_back("Move/Copy's dialog", tips)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)

    opened_at_30()
    qtbot.mouseClick(window.region("toolbar").finish_button, LEFT)
    settle(qtbot, canvas, 4)
    assert session.mode != "sketch"
    taken_back("Finish Sketch", [])
    assert window.region("command_dialogs").active_widget is None, "a dialog left in the Command panel after Finish Sketch"


def test_a_second_spline_s_dialog_works_and_a_deleted_spline_takes_the_command_back(window, canvas, session, qtbot):
    """N17's review, round 2: with spline A's Setup Curvature Display open, Toggle Curvature Display on spline B takes A's
    back and opens a working dialog for B (its own Density moves B's comb, its Cancel takes B's comb off: the blocker);
    a spline deleted with its dialog open closes the dialog as Cancel, and an undo brings the spline back with no comb."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    draw_spline(window, canvas, session, qtbot, points=[(x * 0.5, y * 0.5 + 20.0) for x, y in FIT])  # half size above A, inside the canvas
    first, second = sorted(splines_of(session), key=lambda s: s.fit[0][1])
    toggle(qtbot, canvas, window, session, first)
    type_into(qtbot, dialog_of(window).density, "30")
    settle(qtbot, canvas, 3)
    tips_a = [t for _p, t in painter(window).comb_teeth(editor(session), first.id)]

    toggle(qtbot, canvas, window, session, second)  # A's dialog replaced by B's
    dialog = dialog_of(window)
    assert dialog is not None and dialog.spline_id == second.id, "Toggle Curvature Display on B opened no working dialog for B"
    assert first.id not in editor(session).combs and first.id not in editor(session).comb_settings, "A's preview kept when B's dialog took the panel"
    type_into(qtbot, dialog.density, "12")
    settle(qtbot, canvas, 3)
    assert len(painter(window).comb_teeth(editor(session), second.id)) == 12, "B's Density does not move B's comb"
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    _teeth, middles, _tips = shown(window, canvas, session, second.id)
    assert middles >= 0.6, f"B's comb at Density 12 is not drawn ({middles:.2f})"
    image, ratio = grab_canvas(window, canvas)
    assert sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for t in tips_a) == 0, "A's comb is still drawn"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert second.id not in editor(session).combs and second.id not in editor(session).comb_settings, "B's Cancel left B's comb on"

    toggle(qtbot, canvas, window, session, second)  # B's comb on, its dialog open; then B deleted
    tips_b = [t for _p, t in painter(window).comb_teeth(editor(session), second.id)]
    select(qtbot, canvas, session, second)
    key(qtbot, window, Qt.Key.Key_Delete)
    settle(qtbot, canvas, 3)
    assert second.id not in editor(session).sketch.entities, "the spline was not deleted"
    assert dialog_of(window) is None, "Setup Curvature Display stayed open on a deleted spline"
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert second.id in editor(session).sketch.entities and second.id not in editor(session).combs, "the undo brought the spline back with its comb"
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for t in tips_b) == 0, "the undone spline's comb is drawn"


def test_cancel_and_esc_take_the_command_back_the_comb_off_and_its_settings_as_they_were(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)
    default = splines.comb_teeth_count(len(spline.knots))
    for close in ("cancel", "esc"):
        toggle(qtbot, canvas, window, session, spline)
        dialog = dialog_of(window)
        assert dialog is not None
        type_into(qtbot, dialog.density, "30")
        settle(qtbot, canvas, 3)
        teeth, middles, _tips = shown(window, canvas, session, spline.id)
        assert len(painter(window).comb_teeth(editor(session), spline.id)) == 30 and middles >= 0.6
        if close == "cancel":
            qtbot.mouseClick(dialog.cancel_button, LEFT)
        else:
            QTest.keyClick(dialog.density.lineEdit(), Qt.Key.Key_Escape)
        settle(qtbot, canvas, 3)
        assert dialog_of(window) is None, f"{close} left the dialog open"
        assert spline.id not in editor(session).combs and spline.id not in editor(session).comb_settings, f"{close} kept the comb or its settings"
        move_to(canvas, away(canvas, session))
        settle(qtbot, canvas, 3)
        image, ratio = grab_canvas(window, canvas)
        assert sum(has_colour_near(image, ratio, at(canvas, session, *t), is_comb_violet, radius=2) for _p, t in teeth) == 0, (
            f"{close}: the comb is still drawn"
        )
    toggle(qtbot, canvas, window, session, spline)
    dialog = dialog_of(window)
    assert dialog is not None and dialog.density.value() == default, "Cancel and Esc did not put the Density back"
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
