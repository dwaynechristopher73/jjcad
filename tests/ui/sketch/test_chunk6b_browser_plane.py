"""Chunk 6b item N27 (backlog P34, decision 177; Confirm row U105): Create Sketch's plane picked in the Browser.

Autodesk's words ("Edit a sketch": "Select the plane or face to create the sketch on. Valid selections are: Origin
planes, Work planes, Planar faces on geometry."; "Selection in Fusion": "You can click individual objects in the
canvas, the Browser, or the Timeline to select them."): while Create Sketch waits for a plane, a click on an origin
plane's row under the Browser's Origin makes the sketch on that plane, as a click on the plane in the canvas does.
Real clicks on the Browser's tree; verdicts from the document and from screen grabs: the planes leave the canvas, the
sketch's row is drawn in the Browser, Finish Sketch is drawn in the accent colour.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.plugins.sketch.controller import PLANE_PROMPT
from tests.ui.sketch.conftest import LEFT, NONE, editor, grab_canvas, key, settle
from tests.ui.sketch.test_document_units import screen_pixels
from tests.ui.sketch.test_insert_dxf import open_dialog
from tests.ui.sketch.test_insert_svg import CENTRED, FLAG, answer_file_dialogs, is_preview_blue, share
from tests.ui.sketch.test_insert_svg import open_dialog as open_svg_dialog


def click_plane_row(qtbot, canvas, browser, name: str) -> None:
    item = browser.origin_plane_item(name)
    assert item is not None and item.text(0) == f"{name} plane"
    qtbot.mouseClick(browser.tree.viewport(), LEFT, NONE, browser.tree.visualItemRect(item).center())
    settle(qtbot, canvas, 3)


def accent_pixels(window, widget) -> int:
    """Pixels near the theme's accent blue at the widget's place on a screen grab of the window."""
    return sum(1 for r, g, b in screen_pixels(window, widget) if b > 170 and b - r > 90 and g > 90)


def light_pixels(window, widget) -> int:
    """Light pixels (text) at the widget's place on a screen grab of the window."""
    return sum(1 for r, g, b in screen_pixels(window, widget) if min(r, g, b) >= 150)


def canvas_bytes(window, canvas) -> bytes:
    image, _ratio = grab_canvas(window, canvas)
    return bytes(image.constBits())


@pytest.mark.parametrize("name", ["XY", "XZ", "YZ"])
def test_a_click_on_an_origin_planes_browser_row_while_create_sketch_waits_makes_the_sketch_on_it(window, canvas, session, qtbot, name):
    session.new_document()
    session.undo.clear()
    settle(qtbot, canvas)
    browser = window.region("browser")
    session.invoke("sketch.create")
    settle(qtbot, canvas)
    assert canvas.scene.origin_planes_shown and window.statusBar().currentMessage() == PLANE_PROMPT
    waiting = canvas_bytes(window, canvas)

    click_plane_row(qtbot, canvas, browser, name)

    assert session.mode == "sketch", f"the click on the {name} plane's row made no sketch (the status bar reads '{window.statusBar().currentMessage()}')"
    assert editor(session).sketch.plane == {"kind": "origin", "name": name}
    assert [f.name for f in session.document.features] == ["Sketch1"] and session.undo.labels()[0] == ["Add Sketch1"]
    assert not canvas.scene.origin_planes_shown and window.statusBar().currentMessage() != PLANE_PROMPT
    qtbot.waitUntil(lambda: canvas_bytes(window, canvas) != waiting, timeout=2000)  # the three planes gone, the sketch's grid drawn
    finish = window.region("toolbar").finish_button
    qtbot.waitUntil(lambda: finish is not None and finish.isVisible() and accent_pixels(window, finish) > 200, timeout=2000)  # Finish Sketch on screen
    row = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
    image = window.screen().grabWindow(window.winId(), *_in_window(window, browser.tree.viewport(), row)).toImage()
    assert any(
        min(c.red(), c.green(), c.blue()) >= 150 for c in (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height()))
    )  # Sketch1's row drawn

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)  # one step, as a canvas pick's
    settle(qtbot, canvas)
    assert not session.document.features and session.mode == ""


def _in_window(window, widget, rect) -> tuple[int, int, int, int]:
    top_left = widget.mapTo(window, rect.topLeft())
    return top_left.x(), top_left.y(), rect.width(), rect.height()


def test_a_click_on_a_plane_row_with_no_command_waiting_makes_nothing(window, canvas, session, qtbot):
    session.new_document()
    session.undo.clear()
    settle(qtbot, canvas)
    click_plane_row(qtbot, canvas, window.region("browser"), "XY")
    assert session.mode == "" and not session.document.features and session.undo.labels() == ([], [])
    assert not canvas.scene.origin_planes_shown


def test_a_tool_key_outside_a_sketch_takes_its_plane_from_the_browser_and_starts_the_tool(window, canvas, session, qtbot):
    """Reference section 1: a sketch tool's key with no sketch open asks for a plane, then opens that tool."""
    session.new_document()
    session.undo.clear()
    settle(qtbot, canvas)
    qtbot.mouseClick(canvas, LEFT, NONE, QPoint(30, 30))  # the canvas takes the keyboard
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert canvas.scene.origin_planes_shown
    asking = light_pixels(window, window.statusBar())  # "Select a plane for the sketch..." on the status bar
    click_plane_row(qtbot, canvas, window.region("browser"), "XZ")
    assert session.mode == "sketch" and editor(session).sketch.plane == {"kind": "origin", "name": "XZ"}
    assert editor(session).tool is not None and editor(session).tool.tool_id == "line"
    bar = window.statusBar()
    assert bar.currentMessage() != PLANE_PROMPT
    qtbot.waitUntil(lambda: light_pixels(window, bar) < asking, timeout=2000)  # the plane prompt's words gone from the status bar


def test_insert_dxfs_plane_selector_takes_a_plane_row_and_makes_no_sketch_before_ok(window, canvas, session, qtbot):
    """Insert DXF's Plane/Sketch selector waits for a plane as Create Sketch does (chunk 6 item X4): a Browser row
    answers it too, and nothing is made until OK."""
    session.new_document()
    session.undo.clear()
    settle(qtbot, canvas)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    assert canvas.scene.origin_planes_shown and dialog.target.text() == "Select"
    select = screen_pixels(window, dialog.target)
    click_plane_row(qtbot, canvas, window.region("browser"), "YZ")
    assert dialog.target.text() == "YZ plane"
    qtbot.waitUntil(lambda: screen_pixels(window, dialog.target) != select, timeout=2000)  # the selector redrawn with the plane's name
    assert session.mode == "" and not session.document.features
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)


def test_insert_svgs_plane_selector_takes_a_plane_row_and_previews_on_that_plane(window, canvas, session, qtbot, monkeypatch):
    """Insert SVG makes its sketch as soon as the plane is picked (chunk 6 item X7), which rebuilds the Browser's tree:
    the row's click is handed over once it has ended. The drawing is then previewed on the picked plane, and OK keeps it.
    On the sample, as test_insert_svg.py's canvas pick is, so the preview is drawn at the same scale."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_svg_dialog(window, canvas, qtbot, "solid")
    assert canvas.scene.origin_planes_shown and dialog.target.text() == "Select"
    click_plane_row(qtbot, canvas, window.region("browser"), "XZ")
    assert session.mode == "sketch" and dialog.target.text() == "XZ plane" and not dialog.target.isEnabled()
    assert editor(session).sketch.plane == {"kind": "origin", "name": "XZ"}
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)  # the preview drawn on the canvas
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert sketch.params["plane"] == {"kind": "origin", "name": "XZ"} and len(sketch.params["entities"]) == 5
    assert session.undo.labels()[0][-1] == "Insert SVG"
