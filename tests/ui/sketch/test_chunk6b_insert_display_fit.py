"""Chunk 6b item F22 on the real window (decision 283; PL24's and PL25's findings; Confirm row U108): Insert DXF's
and Insert SVG's display is fitted to the view when its file is chosen, and drawn as fine as the curves OK inserts.

The view is fitted when the drawing first shows, again when another file is chosen, and again when a setting makes
the shown drawing another size (Insert DXF's Units, Insert SVG's Scale: item F26, decision 292); a distance typed or
a layer's tick leaves the view alone; Cancel puts the view back where it was before the first fit. A shown circle's
edge is round at a close zoom, where its own 32-sided polyline stood well inside the true circle.

QTest clicks and keys on the toolbar's Insert panels, the dialog's controls and the canvas (the XY origin plane),
never the real pointer; the file selection answered by a stub, as the other Insert tests answer it. Verdicts from
screen grabs (the preview's blue where the drawing's curves lie) and from where the sketch's points project.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QFileDialog, QMessageBox

from jjcad.plugins.sketch.insert_tools import COMMAND as DXF_COMMAND

from tests.ui.sketch.conftest import LEFT, at, click, drag, editor, grab_canvas, has_colour_near, key, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_insert_dxf import BRACKET, INCH_PLATE, NO_UNITS, OUTLINE, answer_file_dialogs, retype, untick
from tests.ui.sketch.test_insert_dxf import open_dialog as open_dxf
from tests.ui.sketch.test_insert_dxf_preview import blue_share, click_xy, pick_units
from tests.ui.sketch.test_insert_svg import CENTRED, FLAG, DATA, is_preview_blue, share
from tests.ui.sketch.test_insert_svg import open_dialog as open_svg
from tests.ui.test_unsaved import _click_in_prompt

FAR = 0.3  # pixels a millimetre: a new design's launch view, where a 60 mm drawing is a speck (PL24's finding)
CLOSE = 1250.0  # pixels a millimetre: a 2.5 mm circle's 32-sided polyline stands 15 px inside the circle


def scale(canvas, session) -> float:
    a, b = canvas.project_to_screen(*editor(session).plane.to_3d(0.0, 0.0)), canvas.project_to_screen(*editor(session).plane.to_3d(100.0, 0.0))
    return math.hypot(b.x() - a.x(), b.y() - a.y()) / 100.0


def view_of(canvas) -> list[tuple[float, float]]:
    """Where three model points stand on the canvas: the view's scale, place and turn."""
    points = [canvas.project_to_screen(*p) for p in ((0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (0.0, 100.0, 0.0), (0.0, 0.0, 100.0))]
    return [(p.x(), p.y()) for p in points]


def same_view(a, b, within: float = 1.5) -> bool:
    return all(math.dist(p, q) <= within for p, q in zip(a, b))


def far_view(qtbot, canvas, session) -> None:
    canvas.scene.zoom(FAR / scale(canvas, session))
    settle(qtbot, canvas, 3)


def filled(canvas, session, box) -> tuple[float, bool]:
    """How much of the canvas's width or height the box takes (the larger share), and whether it lies wholly on it."""
    x0, y0, x1, y1 = box
    corners = [canvas.project_to_screen(*editor(session).plane.to_3d(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    xs, ys = [p.x() for p in corners], [p.y() for p in corners]
    on_canvas = min(xs) >= 0 and min(ys) >= 0 and max(xs) <= canvas.width() and max(ys) <= canvas.height()
    return max((max(xs) - min(xs)) / canvas.width(), (max(ys) - min(ys)) / canvas.height()), on_canvas


def test_choosing_a_dxf_file_fits_the_view_to_the_drawing_once_and_cancel_puts_the_view_back(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    far_view(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    box = editor(session).tool.display.box()  # the shown drawing's own box
    assert box is not None and box[2] - box[0] >= 60.0 and box[3] - box[1] >= 40.0, box  # the bracket: 60 x 40 mm at the least
    share_of, on_canvas = filled(canvas, session, box)
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)  # and is drawn there
    fitted = view_of(canvas)

    retype(qtbot, dialog.x, "10")  # a distance typed: the drawing moves, the view stays
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), fitted), "the view moved when X Distance was typed: it is fitted only when a file is chosen"

    answer_file_dialogs(monkeypatch, INCH_PLATE)  # another file: the view is fitted to that one
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    share_of, on_canvas = filled(canvas, session, editor(session).tool.display.box())
    assert on_canvas and share_of >= 0.6 and not same_view(view_of(canvas), fitted), f"the second file's drawing takes {share_of:.2f} of the canvas"

    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch" and same_view(view_of(canvas), before), "Cancel did not put the view back where it was"


def test_with_no_sketch_active_the_view_is_fitted_to_the_shown_dxf_and_cancel_puts_it_back(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "solid")
    click_xy(qtbot, canvas)
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch"
    box = editor(session).tool.display.box()  # the shown drawing's own box
    assert box is not None and box[2] - box[0] >= 60.0 and box[3] - box[1] >= 40.0, box  # the bracket: 60 x 40 mm at the least
    share_of, on_canvas = filled(canvas, session, box)
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and same_view(view_of(canvas), before), "Cancel did not put the view back where it was before the plane was picked"


def test_choosing_an_svg_file_fits_the_view_to_the_drawing_and_cancel_puts_the_view_back(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    far_view(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_svg(window, canvas, qtbot, "sketch")  # the file selection opens first
    settle(qtbot, canvas, 3)
    share_of, on_canvas = filled(canvas, session, (-20.0, -10.0, 20.0, 10.0))  # the flag, centred on the origin
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)
    fitted = view_of(canvas)
    retype(qtbot, dialog.fields["x"], "10")
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), fitted), "the view moved when X Distance was typed"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), before), "Cancel did not put the view back where it was"


@pytest.mark.parametrize("how", ["escape", "panel_close", "another_dialog", "line_tool", "finish_sketch"])
def test_every_other_way_the_dialog_closes_in_the_user_s_own_sketch_leaves_the_right_view(window, canvas, session, qtbot, monkeypatch, how):
    """F22's review: in the user's own sketch nothing but the dialog puts the fitted view back. Esc on the canvas, the
    panel's x, another dialog taking the panel and another sketch tool are Cancel: the view as it was before the file
    was chosen. Finish Sketch is not: it gives back the view the sketch was entered from, which stays."""
    settle(qtbot, canvas)
    outside = view_of(canvas)
    start_sketch_on_xy(qtbot, canvas, session)
    far_view(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert not same_view(view_of(canvas), before)  # fitted
    if how == "escape":
        key(qtbot, window, Qt.Key.Key_Escape)  # on the canvas: the tool's Esc ends the command
    elif how == "panel_close":
        qtbot.mouseClick(window.docks["command_dialogs"].titleBarWidget().close_button, LEFT)  # the dock title's x
    elif how == "line_tool":
        key(qtbot, window, Qt.Key.Key_L)  # another sketch tool ends the display
    elif how == "finish_sketch":
        qtbot.mouseClick(window.region("toolbar").finish_button, LEFT)
    else:
        monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: ("", "")))
        toolbar_run(qtbot, window, "sketch.insert_svg", "sketch")  # Insert SVG takes the panel
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != DXF_COMMAND, timeout=2000)
    settle(qtbot, canvas, 3)
    if how == "finish_sketch":
        assert session.mode == "" and same_view(view_of(canvas), outside), "Finish Sketch's own view was overwritten when the dialog closed"
    else:
        assert session.mode == "sketch" and same_view(view_of(canvas), before), f"{how} did not put the view back where it was"


def test_a_new_design_under_an_open_dialog_keeps_the_view_it_is_given(window, canvas, session, qtbot, monkeypatch):
    """F22's review: File > New with the display's own sketch up closes the dialog a moment later; the old design's
    view must not be put back over the new design's."""
    session.new_document()  # the fixture opens on its own view: a new design's is the one Ctrl+N gives
    settle(qtbot, canvas, 3)
    fresh = view_of(canvas)  # an empty design's own view (the default home, N24)
    canvas.scene.zoom(2.0)  # the user's view of the old design: not an empty design's
    settle(qtbot, canvas, 3)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "solid")
    click_xy(qtbot, canvas)
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch"
    seen: list = []
    _click_in_prompt(qtbot, QMessageBox.StandardButton.Discard, seen)  # the display's sketch counts as a change: Don't Save
    key(qtbot, window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
    assert seen, "Ctrl+N did not ask about the unsaved changes"
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != DXF_COMMAND, timeout=2000)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and same_view(view_of(canvas), fresh), "the old design's view was put back over the new design"


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_shown_circle_is_round_at_a_close_zoom(window, canvas, session, qtbot, monkeypatch, kind):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, BRACKET if kind == "dxf" else DATA / "inkscape_mm.svg")
    dialog = open_dxf(window, canvas, qtbot, "sketch") if kind == "dxf" else open_svg(window, canvas, qtbot, "sketch")
    if kind == "dxf":
        qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    display = editor(session).tool.display
    circle, polyline = next((e, p) for e, p in display.shown if e.type == "circle")
    (ax, ay), (bx, by) = polyline[0], polyline[1]  # one side of the circle's own polyline: its middle stands furthest inside the circle
    turn = math.atan2((ay + by) / 2 - circle.center[1], (ax + bx) / 2 - circle.center[0])
    on_circle = (circle.center[0] + circle.radius * math.cos(turn), circle.center[1] + circle.radius * math.sin(turn))
    inside = circle.radius - math.dist(((ax + bx) / 2, (ay + by) / 2), circle.center)  # how far the side's middle is from the true circle
    place = at(canvas, session, *on_circle)
    ratio = canvas.devicePixelRatioF()
    close = max(CLOSE, 15.0 / inside)  # the side's middle at least 15 px off the circle
    canvas.scene.zoom_at(round(place.x() * ratio), round(place.y() * ratio), close / (math.dist(view_of(canvas)[0], view_of(canvas)[1]) / 100.0))
    settle(qtbot, canvas, 3)
    place = at(canvas, session, *on_circle)  # a zoom of over a hundred times carries the place off by the half pixel it was read to:
    canvas.scene.pan(round((canvas.width() / 2 - place.x()) * ratio), round((canvas.height() / 2 - place.y()) * ratio))  # back to the canvas's middle
    settle(qtbot, canvas, 3)
    place = at(canvas, session, *on_circle)
    assert abs(place.x() - canvas.width() / 2) <= 2 and abs(place.y() - canvas.height() / 2) <= 2, place
    gap = inside * math.dist(view_of(canvas)[0], view_of(canvas)[1]) / 100.0
    assert gap >= 12.0, f"the zoom is not close enough to tell a side from the circle ({gap:.1f} px)"
    image, image_ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, image_ratio, QPoint(place.x(), place.y()), is_preview_blue, 2), (
        f"the shown circle is not drawn on the true circle at a close zoom: its side stands {gap:.0f} px inside (a many-sided circle)"
    )


def test_a_small_shown_circle_has_no_flat_sides(window, canvas, session, qtbot, monkeypatch):
    """Found reading p2c6's views: a shown circle 50 px across looked sixteen-sided, its points rounded to whole
    pixels (its stroke 0.65 px off the true circle at places). The stroke's middle lies within 0.55 px of the true circle all round now (0.37 px at 1366 x 768, 0.42 at 1024 x 728)."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    circle = next(e for e, _p in editor(session).tool.display.shown if e.type == "circle")
    plane = editor(session).plane
    centre = canvas.project_to_screen(*plane.to_3d(*circle.center))
    edge = canvas.project_to_screen(*plane.to_3d(circle.center[0] + circle.radius, circle.center[1]))
    radius = math.hypot(edge.x() - centre.x(), edge.y() - centre.y())
    assert 15.0 <= radius <= 60.0, f"the circle is {radius:.1f} px in radius: not the small circle this test is about"
    image, ratio = grab_canvas(window, canvas)
    worst = 0.0
    for k in range(180):  # along each of 180 spokes: where the stroke's blue is, weighed by how blue it is
        a = 2 * math.pi * k / 180
        weights, total = 0.0, 0.0
        for step in range(-12, 13):  # a quarter pixel apart, three pixels either side of the true circle
            r = radius + step / 4
            x, y = centre.x() + r * math.cos(a), centre.y() + r * math.sin(a)
            rgb = image.pixelColor(int(x * ratio), int(y * ratio))
            blue = max(0, rgb.blue() - max(rgb.red(), 90))
            weights += blue
            total += blue * step / 4
        assert weights > 0, f"no stroke at {math.degrees(a):.0f} degrees"
        worst = max(worst, abs(total / weights))
    print(f"the shown circle of {radius:.1f} px radius: its stroke stands at most {worst:.2f} px off the true circle")
    assert worst <= 0.55, f"the shown circle's stroke stands {worst:.2f} px off the true circle somewhere: a flat side"


# -- F26 (decision 292): the view fitted again when a setting makes the shown drawing another size --------------------


def above_the_bar(canvas, session, box) -> bool:
    """Whether the box lies above the strip the navigation bar takes along the canvas's bottom edge."""
    x0, y0, x1, y1 = box
    lowest = max(canvas.project_to_screen(*editor(session).plane.to_3d(x, y)).y() for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    return lowest <= canvas.height() - canvas.reserved_bottom + 1


def test_choosing_units_fits_the_view_to_the_dxf_again_and_a_typed_distance_or_a_layers_tick_fits_nothing(window, canvas, session, qtbot, monkeypatch):
    """PL28's finding (p2c6 step 19): ``no_units.dxf`` read in inches is 25.4 times as large and ran off the canvas, a
    stretch of one curve left in sight, which hid what OK would insert."""
    start_sketch_on_xy(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, NO_UNITS)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert dialog.units.currentText() == "mm"  # no unit in the file: the design's
    small = editor(session).tool.display.box()
    fitted = view_of(canvas)

    pick_units(qtbot, dialog, "in")
    settle(qtbot, canvas, 3)
    large = editor(session).tool.display.box()
    assert large[2] - large[0] == pytest.approx(25.4 * (small[2] - small[0]))  # the same numbers read in inches
    share_of, on_canvas = filled(canvas, session, large)
    assert on_canvas and above_the_bar(canvas, session, large), (
        "Units set to in: the drawing runs off the canvas or under the navigation bar: the view was not fitted to it again"
    )
    assert share_of >= 0.6 and not same_view(view_of(canvas), fitted), f"the drawing takes {share_of:.2f} of the canvas"
    lines = [(e.start, e.end) for e, _polyline in editor(session).tool.display.shown if e.type == "line"]
    assert len(lines) >= 2, lines  # the line along the top and the U's upright, at their size in inches
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, lines) >= 0.7, timeout=2000)  # drawn on the screen where they lie, the far one too
    refitted = view_of(canvas)

    retype(qtbot, dialog.x, "10")  # a distance typed: the drawing moves, the view stays (decision 283, S174's call 5)
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), refitted), "the view moved when X Distance was typed"
    untick(qtbot, dialog.layers, "CURVES")  # a layer left out: the view stays
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), refitted), "the view moved when a layer was unticked"

    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), before), "Cancel did not put the view back where it was before the first fit"


def test_a_typed_scale_fits_the_view_to_the_svg_again_and_a_dragged_corner_grip_fits_it_when_let_go(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_svg(window, canvas, qtbot, "sketch")  # the file selection opens first
    settle(qtbot, canvas, 3)
    fitted = view_of(canvas)

    retype(qtbot, dialog.fields["scale"], "5")  # the 40 x 20 mm flag is 200 x 100 mm
    settle(qtbot, canvas, 3)
    large = editor(session).tool.display.box()
    assert large[2] - large[0] == pytest.approx(200.0)
    share_of, on_canvas = filled(canvas, session, large)
    assert on_canvas and above_the_bar(canvas, session, large), (
        "Scale typed: the drawing runs off the canvas or under the navigation bar: the view was not fitted to it again"
    )
    assert share_of >= 0.6 and not same_view(view_of(canvas), fitted), f"the drawing takes {share_of:.2f} of the canvas"

    def drawn() -> float:
        """The flag's top side and its mark in the preview blue on the screen, where the placement in force puts them."""
        sim = editor(session).tool.sim
        return share(window, canvas, session, [(sim.point(a), sim.point(b)) for a, b in (((0.0, 0.0), (40.0, 0.0)), ((0.0, 0.0), (10.0, -10.0)))], is_preview_blue)

    qtbot.waitUntil(lambda: drawn() >= 0.7, timeout=2000)  # and is drawn there at five times the size
    refitted = view_of(canvas)
    retype(qtbot, dialog.fields["x"], "10")  # a distance typed: the view stays
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), refitted), "the view moved when X Distance was typed"
    tip = at(canvas, session, *dict(editor(session).tool.handles())["x"])
    drag(qtbot, canvas, tip, tip + QPoint(40, 0), steps=4)  # a distance dragged: the view stays when the arrow is let go
    settle(qtbot, canvas, 3)
    assert float(dialog.fields["x"].text()) > 10 and same_view(view_of(canvas), refitted), "the view moved when the X arrow was dragged and let go"
    click(qtbot, canvas, at(canvas, session, *dict(editor(session).tool.handles())["scale"]))  # a press and a release on the corner grip, no drag
    settle(qtbot, canvas, 3)
    assert dialog.fields["scale"].text() == "5" and same_view(view_of(canvas), refitted), "the view moved at a click on the corner grip"

    tool = editor(session).tool
    grips, hub = dict(tool.handles()), tool.hub()
    corner = grips["scale"]
    half = (hub[0] + 0.5 * (corner[0] - hub[0]), hub[1] + 0.5 * (corner[1] - hub[1]))
    held: list[bool] = []
    drag(qtbot, canvas, at(canvas, session, *corner), at(canvas, session, *half), steps=6, mid=lambda _point: held.append(same_view(view_of(canvas), refitted)))
    assert held and all(held), "the view moved under the pointer while the corner grip was held"
    assert 2.3 < float(dialog.fields["scale"].text()) < 2.7  # half of 5
    settle(qtbot, canvas, 3)
    small = editor(session).tool.display.box()
    share_of, on_canvas = filled(canvas, session, small)
    assert on_canvas and above_the_bar(canvas, session, small) and share_of >= 0.6 and not same_view(view_of(canvas), refitted), (
        f"the corner grip let go: the drawing takes {share_of:.2f} of the canvas: the view was not fitted to its new size"
    )
    qtbot.waitUntil(lambda: drawn() >= 0.7, timeout=2000)  # and is drawn there at its new size

    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), before), "Cancel did not put the view back where it was before the first fit"


def test_a_scale_in_force_only_once_an_arrows_drag_mends_another_field_is_fitted_when_the_arrow_is_let_go(window, canvas, session, qtbot, monkeypatch):
    """F26's review: Scale 4 typed while X Distance does not read is not in force yet. The X arrow's drag writes X
    Distance, the scale comes into force with it, and the view is fitted to the drawing when the arrow is let go."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_svg(window, canvas, qtbot, "sketch")
    settle(qtbot, canvas, 3)
    fitted = view_of(canvas)
    retype(qtbot, dialog.fields["x"], "5 +")  # half typed: it does not read
    retype(qtbot, dialog.fields["scale"], "4")
    settle(qtbot, canvas, 3)
    assert dialog.message.text() != "" and same_view(view_of(canvas), fitted)  # nothing new in force, nothing fitted
    tip = at(canvas, session, *dict(editor(session).tool.handles())["x"])
    drag(qtbot, canvas, tip, tip + QPoint(30, 0), steps=4)
    settle(qtbot, canvas, 3)
    large = editor(session).tool.display.box()
    assert dialog.message.text() == "" and large[2] - large[0] == pytest.approx(160.0)  # the flag at four times its 40 mm
    share_of, on_canvas = filled(canvas, session, large)
    assert on_canvas and above_the_bar(canvas, session, large) and share_of >= 0.6 and not same_view(view_of(canvas), fitted), (
        f"the arrow let go with Scale 4 in force: the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    )
