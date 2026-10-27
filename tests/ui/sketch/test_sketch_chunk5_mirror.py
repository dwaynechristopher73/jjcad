"""Phase 2 chunk 5 item 6 on the real window: Mirror (reference 7, 9.2, 14.2, 14.13; departures 40 and 42). QTest
clicks on the Create panel's button, the canvas and the dialog's selectors and OK, never the real pointer; the
verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_mirror.py``'s."""

from __future__ import annotations

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import badge_rects
from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

LINES = (((-25.0, -15.0), (-10.0, -15.0)), ((-25.0, -5.0), (-12.5, 5.0)), ((-20.0, 10.0), (-7.5, 15.0)))  # L1 to L3


def middle(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def test_three_lines_mirrored_about_a_vertical_construction_line_by_real_input_show_the_copies_and_their_symmetry_badges(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in LINES:
        ed.sketch.add_line(a, b)
    ed.sketch.add_line((0.0, -22.5), (0.0, 22.5), linetype="construction")  # L4, the mirror line
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    mirrored = [middle((-a[0], a[1]), (-b[0], b[1])) for a, b in LINES]
    image, ratio = grab_canvas(window, canvas)
    assert not any(has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1) for m in mirrored)  # nothing there yet
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)  # the Create panel's Mirror (it has no key, reference 11)
    QApplication.instance().processEvents()
    assert ed.tool_id == "mirror"
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "mirror_dialog"
    assert dialog.objects.isChecked() and dialog.objects.text() == "Select"  # the Objects selector first (nothing was selected)
    for a, b in LINES:
        click(qtbot, canvas, at(canvas, session, *middle(a, b)))
    assert ed.tool.objects == ["L1", "L2", "L3"] and dialog.objects.text() == "3 selected"
    qtbot.mouseClick(dialog.line, LEFT)  # the Mirror Line selector
    assert dialog.line.isChecked() and not dialog.objects.isChecked()
    click(qtbot, canvas, at(canvas, session, 0.0, -20.0))
    assert ed.tool.line_id == "L4" and dialog.line.text() == "1 selected" and len(ed.tool.preview) == 3
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    symmetries = [c for c in ed.sketch.constraints.values() if c.type == "symmetric"]
    assert sorted(c.refs[0] for c in symmetries) == ["L1", "L2", "L3"] and all(c.refs[2] == "L4" for c in symmetries)
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for m in mirrored:
        assert has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1), f"no mirrored line drawn at {m}"
    for a, b in LINES:
        assert has_colour_near(image, ratio, at(canvas, session, *middle(a, b)), is_sketch_blue, 1), "an original line is gone"
    rects = badge_rects(ed.sketch, painter(window)._project)
    for constraint in symmetries:
        copy = constraint.refs[1]
        anchor, rect = next((a, r) for a, r in rects if a.constraint_id == constraint.id and a.badge == "symmetric" and abs(a.at[0] - mirrored[int(constraint.refs[0][1:]) - 1][0]) < 1e-6)
        centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
        assert has_colour_near(image, ratio, centre, is_dimension_grey, 6), f"no Symmetry badge beside {copy}"


def is_theme_accent(rgb) -> bool:
    """The theme's accent (#2f8fd8: 47, 143, 216), the background a checked toolbar button takes."""
    r, g, b = rgb
    return abs(r - 47) <= 24 and abs(g - 143) <= 24 and abs(b - 216) <= 24


def accent_share(window, widget) -> float:
    """The share of the pixels on screen over ``widget`` that are the accent (a screen grab of the window there)."""
    top_left = widget.mapTo(window, QPoint(0, 0))
    image = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), widget.width(), widget.height()).toImage()
    hits = total = 0
    for y in range(image.height()):
        for x in range(image.width()):
            c = image.pixelColor(x, y)
            total += 1
            hits += is_theme_accent((c.red(), c.green(), c.blue()))
    return hits / max(1, total)


def test_the_active_selector_is_drawn_pressed_with_the_accent_and_the_other_is_not(window, canvas, session, qtbot):
    """Decision 72 (Dwayne, 2026-10-27; session 8c's (kkkkkk); Confirm row U75): the modify dialogs' active selector
    is drawn pressed with the theme's accent, as a checked toolbar button is, and an inactive one is not. Mirror's
    Objects selector is active when the dialog opens; a click on Mirror Line makes that one active. The verdicts are
    screen grabs over each selector, polled (KB B8). Before the fix a checked selector drew as an unchecked one."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((-25.0, -15.0), (-10.0, -15.0))
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)
    QApplication.instance().processEvents()
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "mirror_dialog"
    assert dialog.objects.isChecked() and not dialog.line.isChecked()
    settle(qtbot, canvas, 2)
    shares = {}

    def drawn(active, inactive) -> bool:
        shares["active"], shares["inactive"] = accent_share(window, active), accent_share(window, inactive)
        return shares["active"] > 0.5 and shares["inactive"] < 0.05

    try:
        qtbot.waitUntil(lambda: drawn(dialog.objects, dialog.line), timeout=1000)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: the shares say what was drawn
        pass
    assert shares["active"] > 0.5, f"the active Objects selector is not drawn with the accent ({shares['active']:.0%} of its pixels)"
    assert shares["inactive"] < 0.05, f"the inactive Mirror Line selector is drawn with the accent ({shares['inactive']:.0%})"
    qtbot.mouseClick(dialog.line, LEFT)  # Mirror Line becomes the active selector
    assert dialog.line.isChecked() and not dialog.objects.isChecked()
    try:
        qtbot.waitUntil(lambda: drawn(dialog.line, dialog.objects), timeout=1000)
    except Exception:  # noqa: BLE001
        pass
    assert shares["active"] > 0.5, f"the active Mirror Line selector is not drawn with the accent ({shares['active']:.0%})"
    assert shares["inactive"] < 0.05, f"the inactive Objects selector is still drawn with the accent ({shares['inactive']:.0%})"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
