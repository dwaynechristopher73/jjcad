"""Phase 2 chunk 4 item 12: Text on the real window (reference 5.11, U18;
departures 9, 10 and 32).

Real QTest input on the window (never the real pointer), judged on screen
grabs: the Text button, two clicks for the frame, the Text dialog in the
Command panel; ``s`` typed into the String field stays an s, opens no
search box and builds nothing on the canvas (letters come on OK); OK draws
the letters; the height is a model parameter that the Parameters table
changes; the frame's corners take a dimension; Edit Text and Explode Text
from a selected text's right-click list, the exploded letters green (fixed).
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.curve_types import text_pieces
from jjcad.plugins.sketch import text_tools
from jjcad.plugins.sketch.parameters_panel import EXPR
from jjcad.ui import theme
from tests.ui.sketch.conftest import CTRL, at, click, editor, grab_canvas, has_colour_near, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimension_tool import choose, listed
from tests.ui.sketch.test_sketch_chunk3_parameters import panel, replace_cell, toolbar_button
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, toolbar_pixels, type_text
from tests.ui.sketch.test_sketch_chunk4_arcs import blue_at
from tests.ui.sketch.test_sketch_chunk4_polygon_slot_ellipse import away
from tests.ui.sketch.test_sketch_chunk4_shapes import constraints_of, create_button
from tests.ui.sketch.test_sketch_chunk4_spline import right_click_list

FRAME = ((-45.0, -12.0), (35.0, 12.0))


def dialogs(window):
    return window.region("command_dialogs")


def text_dialog(window) -> text_tools.TextDialog:
    widget = dialogs(window).active_widget
    assert isinstance(widget, text_tools.TextDialog) and widget.isVisible(), widget
    return widget


def texts_of(session) -> list:
    return [e for e in editor(session).sketch.entities.values() if e.type == "text"]


def piece_points(text, per_piece: int = 3) -> list[tuple[float, float]]:
    out = []
    for piece in text_pieces(text):
        u0, u1 = piece.FirstParameter(), piece.LastParameter()
        out += [(piece.Value(u0 + (u1 - u0) * k / (per_piece + 1)).X(), piece.Value(u0 + (u1 - u0) * k / (per_piece + 1)).Y()) for k in range(1, per_piece + 1)]
    return out


def drawn(window, canvas, session, points, predicate=None) -> float:
    image, ratio = grab_canvas(window, canvas)
    if predicate is None:
        return sum(blue_at(image, ratio, canvas, session, *p) for p in points) / len(points)
    return sum(has_colour_near(image, ratio, at(canvas, session, *p), predicate, radius=2) for p in points) / len(points)


def widget_pixels(widget):
    return widget.grab().toImage()


def replace_field(qtbot, field, text: str) -> None:
    """Click into a dialog field, select all and type (real input)."""
    qtbot.mouseClick(field, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, field.height() // 2))
    assert QApplication.focusWidget() is field
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, text)


def start_text(window, canvas, session, qtbot, frame=FRAME):
    qtbot.mouseClick(create_button(window, "sketch.text"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "text"
    for p in frame:
        click(qtbot, canvas, at(canvas, session, *p))
    settle(qtbot, canvas)
    return text_dialog(window)


def place_text(window, canvas, session, qtbot, string: str = "JJ", height: str = "12", frame=FRAME):
    dialog = start_text(window, canvas, session, qtbot, frame)
    type_text(qtbot, string)  # the String field has the keyboard when the dialog opens
    replace_field(qtbot, dialog.height_field, height)
    qtbot.mouseClick(dialog.ok, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    (text,) = texts_of(session)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    return text


def test_two_clicks_open_the_dialog_s_stays_a_letter_and_ok_builds_the_letters(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = start_text(window, canvas, session, qtbot)
    assert dialogs(window).active_command == text_tools.NEW_DIALOG
    assert not texts_of(session)  # nothing built yet: the letters come on OK
    assert QApplication.focusWidget() is dialog.string
    canvas_before, _ratio = grab_canvas(window, canvas)
    toolbar_before = toolbar_pixels(window, canvas)
    field_before = widget_pixels(dialog.string)
    type_text(qtbot, "s")  # the text-entry guard: an s, no search box, no tool
    assert dialog.string.toPlainText() == "s"
    assert window.command_search is None and editor(session).tool_id == "text"
    assert widget_pixels(dialog.string) != field_before, "the s is drawn in the field"
    assert toolbar_pixels(window, canvas) == toolbar_before
    canvas_after, _ratio = grab_canvas(window, canvas)
    assert canvas_after == canvas_before, "the canvas changed while typing: no search box and no letters per keystroke"
    focused_key(qtbot, Qt.Key.Key_Backspace)
    type_text(qtbot, "JJ")
    replace_field(qtbot, dialog.height_field, "12")
    qtbot.mouseClick(dialog.ok, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert dialogs(window).active_widget is None and editor(session).tool is None
    (text,) = texts_of(session)
    assert text.string == "JJ" and text.settings["height"] == 12.0
    assert math.dist(text.corner, FRAME[0]) < 1.0 and math.dist(text.opposite, FRAME[1]) < 1.0
    (height,) = [d for d in editor(session).sketch.dimensions.values() if d.type == "text_height"]
    assert height.refs == [text.id] and height.value == 12.0
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    points = piece_points(text)
    assert drawn(window, canvas, session, points) >= 0.85  # the letters' outlines on screen
    frame_grey = lambda rgb: max(abs(c - t) for c, t in zip(rgb, theme.SKETCH_TEXT_FRAME)) <= 30  # noqa: E731
    image, ratio = grab_canvas(window, canvas)
    for corner in (text.corner, text.opposite):
        assert has_colour_near(image, ratio, at(canvas, session, *corner), frame_grey, radius=3), corner


def test_the_height_is_a_model_parameter_and_the_frame_takes_a_dimension(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    text = place_text(window, canvas, session, qtbot)
    (height,) = [d for d in editor(session).sketch.dimensions.values() if d.type == "text_height"]
    small = piece_points(text)
    # the Parameters table: the height's row, its expression changed to 20
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert panel(window).row("model", height.id) is not None
    replace_cell(qtbot, window, "model", height.id, EXPR, "20")
    settle(qtbot, canvas, 3)
    (text,) = texts_of(session)
    assert text.settings["height"] == 20.0
    qtbot.mouseClick(panel(window).ok_button, Qt.MouseButton.LeftButton)  # the dialog holds the window until it closes (F10)
    settle(qtbot, canvas)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    big = piece_points(text)
    xs, ys = [p[1] for p in small], [p[1] for p in big]
    assert max(ys) - min(ys) > 1.5 * (max(xs) - min(xs))  # the letters grew
    assert drawn(window, canvas, session, big) >= 0.85
    # the frame is sketch geometry: D on its two corners gives a horizontal dimension, 90 widens it
    canvas.setFocus()
    key(qtbot, window, Qt.Key.Key_D)
    assert editor(session).tool_id == "dimension"
    click(qtbot, canvas, at(canvas, session, *text.corner))
    click(qtbot, canvas, at(canvas, session, *text.opposite))
    click(qtbot, canvas, at(canvas, session, (text.corner[0] + text.opposite[0]) / 2, text.corner[1] - 10.0))
    settle(qtbot, canvas)
    type_text(qtbot, "90")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    (width,) = [d for d in editor(session).sketch.dimensions.values() if d.type in ("distance_x", "distance")]
    assert set(width.refs) == {f"{text.id}.corner", f"{text.id}.opposite"}
    (text,) = texts_of(session)
    assert abs(abs(text.opposite[0] - text.corner[0]) - 90.0) < 1e-6 if width.type == "distance_x" else abs(math.dist(text.corner, text.opposite) - 90.0) < 1e-6
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    frame_grey = lambda rgb: max(abs(c - t) for c, t in zip(rgb, theme.SKETCH_TEXT_FRAME)) <= 30  # noqa: E731
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *text.opposite), frame_grey, radius=3)


def test_edit_text_and_explode_text_from_the_right_click_list(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    text = place_text(window, canvas, session, qtbot)
    edge = ((FRAME[0][0] + FRAME[1][0]) / 2, FRAME[0][1])  # the middle of the frame's bottom side
    click(qtbot, canvas, at(canvas, session, *edge))
    assert editor(session).selection == [text.id]
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *edge))
    assert {text_tools.EDIT_DIALOG, "sketch.text.explode"} <= set(listed(menu))
    choose(qtbot, canvas, menu, text_tools.EDIT_DIALOG)
    dialog = text_dialog(window)
    assert dialog.mode == "edit" and dialog.string.toPlainText() == "JJ" and dialog.height_field.text() == "12"
    replace_field(qtbot, dialog.string, "J2")
    qtbot.mouseClick(dialog.ok, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    (text,) = texts_of(session)
    assert text.string == "J2" and session.undo.labels()[0][-1] == "Edit Text (Sketch1)"
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    points = piece_points(text)
    assert drawn(window, canvas, session, points) >= 0.85
    click(qtbot, canvas, at(canvas, session, *edge))
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *edge))
    choose(qtbot, canvas, menu, "sketch.text.explode")
    settle(qtbot, canvas)
    ed = editor(session)
    assert not texts_of(session) and not [d for d in ed.sketch.dimensions.values() if d.type == "text_height"]
    kinds = {e.type for e in ed.sketch.entities.values()}
    assert kinds == {"line", "bspline"}
    assert len(constraints_of(session, "fix")) == len(ed.sketch.entities)  # every piece fixed (departure 10)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    green = lambda rgb: max(abs(c - t) for c, t in zip(rgb, theme.SKETCH_FIXED)) <= 40  # noqa: E731
    assert drawn(window, canvas, session, points, green) >= 0.85  # the same outlines, now green: fixed


def test_exploded_letters_are_joined_with_no_free_end_rings_and_keep_their_fill(window, canvas, session, qtbot):
    """Session 4d Fix C (``p2c4`` step 12, backlog P18): Explode Text joins
    the pieces where their ends meet, so no piece end shows the hollow
    free-end ring (the sketch blue, on letters drawn green) and the letters'
    profiles fill as the text's did."""
    from tests.ui.sketch.conftest import is_sketch_blue, pixel

    start_sketch_on_xy(qtbot, canvas, session)
    text = place_text(window, canvas, session, qtbot, height="20")
    target, _room = inside_a_letter(editor(session), text)
    ends = [(p.X(), p.Y()) for piece in text_pieces(text) for p in (piece.Value(piece.FirstParameter()), piece.Value(piece.LastParameter()))]
    image, ratio = grab_canvas(window, canvas)
    fill_before = sum(pixel(image, ratio, at(canvas, session, *target))) / 3
    edge = ((FRAME[0][0] + FRAME[1][0]) / 2, FRAME[0][1])
    click(qtbot, canvas, at(canvas, session, *edge))
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *edge))
    choose(qtbot, canvas, menu, "sketch.text.explode")
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert not texts_of(session)
    image, ratio = grab_canvas(window, canvas)
    rings = sum(has_colour_near(image, ratio, at(canvas, session, *p), is_sketch_blue, radius=4) for p in ends) / len(ends)
    assert rings == 0, f"{rings:.2f} of the {len(ends)} piece ends show a free-end ring"
    fill_after = sum(pixel(image, ratio, at(canvas, session, *target))) / 3
    assert fill_before >= 50 and abs(fill_after - fill_before) <= 4, (fill_before, fill_after)  # filled as before (57 measured, the canvas 40)


def test_the_selection_label_clears_when_explode_text_takes_the_selected_text(window, canvas, session, qtbot):
    """Session 4d Fix C (``p2c4`` step 12): after Explode Text the status
    bar still read "1 text selected", though the text was gone and nothing
    was selected."""
    from PySide6.QtWidgets import QLabel

    start_sketch_on_xy(qtbot, canvas, session)
    place_text(window, canvas, session, qtbot)
    edge = ((FRAME[0][0] + FRAME[1][0]) / 2, FRAME[0][1])
    click(qtbot, canvas, at(canvas, session, *edge))
    label = window.findChild(QLabel, "status:selection")
    lit = lambda image: sum(1 for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).lightness() > 150)  # noqa: E731
    assert label.text() == "1 Sketch Text selected" and lit(grab_rect(window, label)) > 20  # drawn in the status bar
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *edge))
    choose(qtbot, canvas, menu, "sketch.text.explode")
    settle(qtbot, canvas)
    assert not texts_of(session) and editor(session).selection == []
    assert label.text() == "" and (not label.isVisible() or lit(grab_rect(window, label)) == 0), label.text()


# -- double-click opens Edit Text (departure 32(h) changed by Dwayne on 2026-10-21: follow Fusion) ------------


def grab_rect(window, widget):
    """A screen grab of ``widget``'s rectangle in the window (what is on screen there)."""
    screen = window.screen() or QGuiApplication.primaryScreen()
    top_left = widget.mapTo(window, QPoint(0, 0))
    return screen.grabWindow(window.winId(), top_left.x(), top_left.y(), widget.width(), widget.height()).toImage()


def grab_outside_canvas(window, canvas):
    """The window on screen with the canvas blanked: what a double-click opens, if anything, shows here."""
    screen = window.screen() or QGuiApplication.primaryScreen()
    image = screen.grabWindow(window.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)
    top_left = canvas.mapTo(window, QPoint(0, 0))
    ratio = canvas.devicePixelRatioF()
    painter = QPainter(image)
    painter.fillRect(round(top_left.x() * ratio), round(top_left.y() * ratio), round(canvas.width() * ratio), round(canvas.height() * ratio), Qt.GlobalColor.black)
    painter.end()
    return image


def inside_a_letter(ed, text) -> tuple[tuple[float, float], float]:
    """The point deepest inside the text's largest letter profile (a region
    bounded by the text alone) and its clearance from the outline, mm."""
    letters = [r for r in ed.regions if r.entity_ids == [text.id]]
    assert letters, "the letters bound profiles (U18)"
    region = max(letters, key=lambda r: r.area)
    loops = [region.polygon, *region.hole_polygons]

    def clearance(p):
        best = math.inf
        for loop in loops:
            for a, b in zip(loop, loop[1:] + loop[:1]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
                best = min(best, math.dist(p, (a[0] + t * dx, a[1] + t * dy)))
        return best

    xs, ys = [p[0] for p in region.polygon], [p[1] for p in region.polygon]
    grid = [(min(xs) + (max(xs) - min(xs)) * i / 60, min(ys) + (max(ys) - min(ys)) * j / 60) for i in range(61) for j in range(61)]
    best = max((p for p in grid if region.contains(p)), key=clearance)
    return best, clearance(best)


def double_click(qtbot, canvas, pos: QPoint) -> None:
    move_to(canvas, pos)
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pos)
    settle(qtbot, canvas)


@pytest.mark.parametrize("where", ["letters", "frame"])
def test_a_double_click_on_a_texts_letters_or_frame_opens_edit_text_and_ok_is_one_undo_step(window, canvas, session, qtbot, where):
    start_sketch_on_xy(qtbot, canvas, session)
    text = place_text(window, canvas, session, qtbot, height="20")
    ed = editor(session)
    if where == "letters":
        target, room = inside_a_letter(ed, text)
        px_per_mm = math.dist(at(canvas, session, 0.0, 0.0).toPointF().toTuple(), at(canvas, session, 10.0, 0.0).toPointF().toTuple()) / 10.0
        assert room * px_per_mm >= 2.0, f"the double-click lands {room * px_per_mm:.1f} px inside the letter's outline"
    else:
        target = ((FRAME[0][0] + FRAME[1][0]) / 2, FRAME[0][1])  # the middle of the frame's bottom side
    old_points = piece_points(text)
    steps = len(session.undo.labels()[0])
    assert dialogs(window).active_widget is None
    double_click(qtbot, canvas, at(canvas, session, *target))
    dialog = text_dialog(window)
    assert dialog.mode == "edit" and dialogs(window).active_command == text_tools.EDIT_DIALOG
    assert editor(session).selection == [text.id]
    # what it says: the text's own String, Font and Height
    assert dialog.string.toPlainText() == "JJ" and dialog.font_box.currentText() == "Arial" and dialog.height_field.text() == "20"
    shown = grab_rect(window, dialog)
    assert sum(1 for x in range(0, shown.width(), 4) for y in range(0, shown.height(), 4) if shown.pixelColor(x, y).lightness() > 150) > 20, "the dialog's labels on screen"
    with_string = grab_rect(window, dialog.string)
    qtbot.mouseClick(dialog.string, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, 10))
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    focused_key(qtbot, Qt.Key.Key_Delete)
    assert grab_rect(window, dialog.string) != with_string, "the String field showed the text's letters"
    type_text(qtbot, "J2")
    qtbot.mouseClick(dialog.ok, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert dialogs(window).active_widget is None
    (text,) = texts_of(session)
    labels = session.undo.labels()[0]
    assert text.string == "J2" and len(labels) == steps + 1 and labels[-1] == "Edit Text (Sketch1)"  # one undo step
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    new_points = piece_points(text)
    assert drawn(window, canvas, session, new_points) >= 0.85  # the new letters on screen
    click(qtbot, canvas, away(canvas, session))  # the canvas takes the keyboard back
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    (text,) = texts_of(session)
    assert text.string == "JJ"
    assert drawn(window, canvas, session, old_points) >= 0.85  # one Ctrl+Z gives the old letters back


def test_a_double_click_on_exploded_text_opens_nothing(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    text = place_text(window, canvas, session, qtbot, height="20")
    target, _room = inside_a_letter(editor(session), text)
    edge = ((FRAME[0][0] + FRAME[1][0]) / 2, FRAME[0][1])
    click(qtbot, canvas, at(canvas, session, *edge))
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *edge))
    choose(qtbot, canvas, menu, "sketch.text.explode")
    settle(qtbot, canvas)
    assert not texts_of(session)
    for where in (target, edge):  # inside an exploded letter, then where the frame was
        move_to(canvas, away(canvas, session))
        settle(qtbot, canvas, 3)
        before = grab_outside_canvas(window, canvas)
        double_click(qtbot, canvas, at(canvas, session, *where))
        settle(qtbot, canvas, 3)
        assert grab_outside_canvas(window, canvas) == before, f"something opened on a double-click at {where}"
        assert dialogs(window).active_widget is None
