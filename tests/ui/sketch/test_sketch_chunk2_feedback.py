"""Phase 2 chunk 2: feedback on screen (reference section 3, plan departure
1.2 and U8): a saved unsolvable sketch loads with red geometry and the
"Over-constrained" label; a curve goes to the neutral colour once it is
determined without being fixed itself; a fully constrained sketch shows the
padlock on its Browser row. ``qtbot``/``QTest`` input only; verdicts from
screen grabs."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.core.fileformat import load
from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    at,
    click,
    coverage,
    draw_lines,
    editor,
    grab_canvas,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    status_label,
)

UNSOLVABLE = Path(__file__).resolve().parents[2] / "data" / "unsolvable_sketch.jjcad"


def is_conflict_red(rgb) -> bool:
    r, g, b = rgb
    return r > 170 and r > g + 80 and r > b + 80


def is_neutral(rgb) -> bool:
    r, g, b = rgb
    return min(r, g, b) >= 180 and max(r, g, b) - min(r, g, b) <= 20


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


def icon_pixels(window, browser, item) -> set[tuple[int, int, int]]:
    """The distinct colours of a Browser row's icon area, from a screen grab."""
    rect = browser.tree.visualItemRect(item)
    origin = browser.tree.viewport().mapTo(window, rect.topLeft())
    ratio = window.devicePixelRatioF()
    shot = window.screen().grabWindow(window.winId()).toImage()
    colours = set()
    for x in range(origin.x(), origin.x() + 20):
        for y in range(origin.y(), origin.y() + rect.height()):
            c = _rgb(shot.pixelColor(round(x * ratio), round(y * ratio)))
            if not is_background(c, tol=30):
                colours.add(c)
    return colours


def test_unsolvable_sketch_loads_red_with_the_over_constrained_label(window, canvas, session, qtbot):
    assert UNSOLVABLE.is_file(), "run tests/data/make_unsolvable_sketch.py"
    session.set_document(load(UNSOLVABLE))
    settle(qtbot, canvas)
    browser = window.region("browser")
    item = browser.sketch_item("Sketch1")
    assert item is not None
    rect = browser.tree.visualItemRect(item)
    qtbot.mouseClick(browser.tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect.center())
    qtbot.mouseDClick(browser.tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect.center())
    settle(qtbot, canvas)
    assert session.mode == "sketch"
    ed = editor(session)
    assert ed.report.status == "failed" and status_label(window) == "Sketch1: Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)"  # d-names with values (chunk 3 item 5)
    canvas.scene.zoom(0.5)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    a, b = at(canvas, session, *ed.sketch.point("L1.start")), at(canvas, session, *ed.sketch.point("L1.end"))
    assert coverage(image, ratio, a, b, is_conflict_red) >= 0.7  # the geometry the conflicting constraints hold is red
    # the message names the culprits in plain English when the sketch is edited
    assert "d2 (45 mm) conflicts with d1 (40 mm)" in ed.report.message and "Delete or change one of them" in ed.report.message


def test_determined_curve_goes_neutral_and_the_browser_shows_the_padlock(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    browser = window.region("browser")
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    ed = editor(session)
    free_icon = icon_pixels(window, browser, browser.sketch_item("Sketch1"))
    assert free_icon  # the quarter-circle glyph is drawn
    # join the line's ends to two fixed points: the line is determined without being fixed itself
    # on the model: the Point command refuses a point where one is already (the line's ends), item E5f
    p1 = ed.sketch.add_point((-40, -10))
    p2 = ed.sketch.add_point((-10, 5))
    ed.sketch.add_constraint("fix", [p1.id])
    ed.sketch.add_constraint("fix", [p2.id])
    ed.sketch.add_constraint("coincident", ["L1.start", p1.id], badge=False)
    ed.sketch.add_constraint("coincident", ["L1.end", p2.id], badge=False)
    ed.commit("Determine")
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.report.fully_constrained and ed.report.constrained["L1"] is True and ed.fix_on("L1") is None
    assert status_label(window) == "Sketch1: Fully constrained"
    image, ratio = grab_canvas(window, canvas)
    a, b = at(canvas, session, -40, -10), at(canvas, session, -10, 5)
    assert coverage(image, ratio, a, b, is_neutral) >= 0.7  # neutral, not green and not blue
    assert coverage(image, ratio, a, b, is_sketch_blue) < 0.2
    locked_icon = icon_pixels(window, browser, browser.sketch_item("Sketch1"))
    assert locked_icon and locked_icon != free_icon  # the padlock replaced the quarter circle
    # a free line added now is blue while the determined one stays neutral: colours go per curve
    draw_lines(qtbot, canvas, session, [(10, -20), (30, -5)], window=window)
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.report.dof == 4 and status_label(window) == "Sketch1: 4 degrees of freedom"
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, a, b, is_neutral) >= 0.7
    assert coverage(image, ratio, at(canvas, session, 10, -20), at(canvas, session, 30, -5), is_sketch_blue) >= 0.7
    assert icon_pixels(window, browser, browser.sketch_item("Sketch1")) == free_icon
