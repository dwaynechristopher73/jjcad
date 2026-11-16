"""The right-click marking menu (chunk 5), driven by real input on the canvas.

A right click opens the menu centred on the pointer with the eight items
Dwayne chose (Repeat Last N, Fit NE, Redo E, Look At SE, Delete S, Isolate
SW, Undo W, Home NW); items that do not apply are grey and show a reason in
the status bar when clicked. Clicking an item runs it and closes the menu;
the gesture (right-press, drag past the dead zone, release) runs the item
in that direction without a second click; Esc or a click outside closes
without running anything. A right click on an unselected element selects
it first, as in Fusion 360. Look At turns the camera square on to the
selected flat face; Isolate hides the other bodies and Unisolate brings
them back. The menu is an ordinary child widget, never a native window, and
stays inside the canvas when opened near an edge.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from jjcad.plugins.shell.file_commands import DELETE_LATER
from jjcad.plugins.viewer import LOOK_AT_NEEDS
from jjcad.ui.marking_menu import DEAD_ZONE, MarkingMenu
from jjcad.ui.viewer.scene import BACKGROUND
from tests.ui.conftest import add_box, logical_point, move_mouse, png_to_image

DATA = Path(__file__).resolve().parents[1] / "data"
L, W, H = 40, 20, 10
TOP = (L / 2, W / 2, H)
FRONT = (L, W / 2, H / 2)
EXPECTED_RING = {
    "n": "edit.repeat", "ne": "view.fit", "e": "edit.redo", "se": "view.look_at",
    "s": "edit.delete", "sw": "view.isolate", "w": "edit.undo", "nw": "view.home",
}
RIGHT = Qt.MouseButton.RightButton
LEFT = Qt.MouseButton.LeftButton


@pytest.fixture
def box(canvas, session):
    add_box(session, size=(L, W, H))
    session.run("view.iso")
    canvas.scene.zoom(0.5)  # the part in the middle with empty canvas around it
    return canvas


EDGE_MARGIN = 150  # more than half the menu's width, so it opens unclamped


def empty_point(canvas) -> QPoint:
    """A canvas point with nothing under it, far enough from the edges for
    the menu to open unclamped: scanned at mid height from both sides
    inwards, zooming out when the part fills the row (the GitHub runner's
    canvas is less than half the width of Dwayne's)."""
    y = canvas.height() // 2
    half = canvas.width() // 2
    candidates = list(range(canvas.width() - EDGE_MARGIN, half, -10)) + list(range(EDGE_MARGIN, half, 10))
    for _attempt in range(8):
        for x in candidates:
            if canvas.scene.pick(*canvas.to_device(QPoint(x, y))) is None:
                return QPoint(x, y)
        canvas.scene.zoom(0.6)
    raise AssertionError(f"no empty canvas point found on a {canvas.width()} px wide canvas")


def push_out_of_view(canvas) -> None:
    """Pan so part of the box leaves the canvas (Fit has something to do)."""
    canvas.scene.pan(canvas.scene.size()[0] // 2 + 40, 0)
    assert not box_in_view(canvas)


def model_point(canvas, model) -> QPoint:
    return logical_point(canvas, *canvas.scene.project(*model))


def right_click(canvas, qtbot, pos: QPoint) -> MarkingMenu:
    qtbot.mouseClick(canvas, RIGHT, pos=pos)  # press opens; release in the dead zone keeps it open
    menu = canvas.window().marking_menu
    assert menu is not None and menu.isVisible(), "the marking menu did not open"
    return menu


def click_item(qtbot, menu: MarkingMenu, direction: str) -> None:
    qtbot.mouseClick(menu, LEFT, pos=menu.item_rect(direction).center())


def box_in_view(canvas) -> bool:
    w, h = canvas.scene.size()
    reserve = canvas._reserve_px()
    corners = [canvas.scene.project(x, y, z) for x in (0, L) for y in (0, W) for z in (0, H)]
    return all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners)


def test_right_click_opens_the_menu_at_the_pointer_with_the_eight_items(box, session, window, qtbot):
    canvas = box
    pos = empty_point(canvas)
    menu = right_click(canvas, qtbot, pos)
    assert {d: item.spec.id for d, item in menu.items.items()} == EXPECTED_RING
    assert not menu.isWindow() and not menu.testAttribute(Qt.WidgetAttribute.WA_NativeWindow)
    host = window.canvas_host()
    assert menu.parentWidget() is host
    centre_in_host = menu.mapTo(host, menu.centre())
    assert (centre_in_host - canvas.mapTo(host, pos)).manhattanLength() <= 1
    assert host.rect().contains(menu.geometry())
    # what applies with nothing selected, nothing run yet and one feature to undo
    enabled = {d: item.enabled for d, item in menu.items.items()}
    assert enabled == {"n": False, "ne": True, "e": False, "se": False, "s": False, "sw": False, "w": True, "nw": True}
    assert menu.items["se"].reason == LOOK_AT_NEEDS
    assert menu.items["s"].reason == DELETE_LATER
    assert menu.items["n"].reason == "Nothing to repeat yet"
    assert menu.items["e"].reason == "Nothing to redo"
    session.do_undo()
    menu.close_menu()
    menu = right_click(canvas, qtbot, pos)
    assert not menu.items["w"].enabled and menu.items["w"].reason == "Nothing to undo"
    session.do_redo()
    assert menu.items["sw"].reason == "Isolate needs more than one body in the document"
    assert menu.items["n"].label == "Repeat Last" and menu.items["sw"].label == "Isolate"
    assert menu.hovered is None
    menu.close_menu()
    assert window.marking_menu is None


def test_clicking_an_item_runs_it_closes_the_menu_and_feeds_repeat_last(box, session, window, qtbot):
    canvas = box
    push_out_of_view(canvas)
    menu = right_click(canvas, qtbot, empty_point(canvas))
    move_mouse(menu, menu.item_rect("ne").center())
    assert menu.hovered == "ne"
    click_item(qtbot, menu, "ne")  # Fit
    assert window.marking_menu is None and not menu.is_open
    assert box_in_view(canvas)
    assert session.last_command == "view.fit"
    push_out_of_view(canvas)
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["n"].enabled and menu.items["n"].label == "Repeat Fit"
    click_item(qtbot, menu, "n")
    assert box_in_view(canvas)
    assert window.marking_menu is None


def test_gesture_right_press_drag_release_runs_the_item_in_that_direction(box, session, window, qtbot):
    canvas = box
    session.run("view.top")
    before = canvas.scene.camera_direction()
    push_out_of_view(canvas)
    start = empty_point(canvas)
    qtbot.mousePress(canvas, RIGHT, pos=start)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    # drag up and to the right, past the dead zone, towards Fit (NE)
    for step in (QPoint(8, -6), QPoint(30, -22), QPoint(60, -40)):
        move_mouse(canvas, start + step, RIGHT)
    assert menu.hovered == "ne"
    qtbot.mouseRelease(canvas, RIGHT, pos=start + QPoint(60, -40))
    assert not menu.is_open and window.marking_menu is None
    assert box_in_view(canvas) and canvas.scene.camera_direction() == pytest.approx(before)
    # a short drag that stays in the dead zone leaves the menu open for a click
    qtbot.mousePress(canvas, RIGHT, pos=start)
    move_mouse(canvas, start + QPoint(DEAD_ZONE // 3, 0), RIGHT)
    qtbot.mouseRelease(canvas, RIGHT, pos=start + QPoint(DEAD_ZONE // 3, 0))
    menu = window.marking_menu
    assert menu is not None and menu.is_open and menu.isVisible()
    # a drag released outside the menu closes it without running anything
    scale = canvas.scene.camera_scale()
    menu.close_menu()
    qtbot.mousePress(canvas, RIGHT, pos=start)
    far = QPoint(start.x(), 6)
    move_mouse(canvas, far, RIGHT)
    qtbot.mouseRelease(canvas, RIGHT, pos=far)
    assert window.marking_menu is None and canvas.scene.camera_scale() == scale


def test_escape_and_a_click_outside_close_the_menu_without_running_or_deselecting(box, session, window, qtbot):
    canvas = box
    qtbot.mouseClick(canvas, LEFT, pos=model_point(canvas, TOP))
    assert session.selection == ["F:Box1:top"]
    pos = empty_point(canvas)  # may zoom out on a small canvas, so the scale is read after it
    scale = canvas.scene.camera_scale()
    right_click(canvas, qtbot, pos)
    QTest.keyClick(canvas, Qt.Key.Key_Escape)  # closes the menu; the Esc command does not run
    assert window.marking_menu is None
    assert session.selection == ["F:Box1:top"]
    menu = right_click(canvas, qtbot, pos)
    outside = QPoint(4, canvas.height() - 4)
    assert not menu.geometry().contains(canvas.mapTo(menu.parentWidget(), outside))
    qtbot.mouseClick(canvas, LEFT, pos=outside)  # closes; the click itself does nothing
    assert window.marking_menu is None
    assert session.selection == ["F:Box1:top"] and canvas.scene.camera_scale() == scale
    QTest.keyClick(canvas, Qt.Key.Key_Escape)  # with no menu, Esc is the clear-selection command again
    assert session.selection == []


def test_right_click_selects_an_unselected_element_first_and_keeps_an_existing_selection(box, session, window, qtbot):
    canvas = box
    menu = right_click(canvas, qtbot, model_point(canvas, TOP))
    assert session.selection == ["F:Box1:top"]
    assert menu.items["se"].enabled  # Look At applies to one flat face
    menu.close_menu()
    qtbot.mouseClick(canvas, LEFT, Qt.KeyboardModifier.ControlModifier, model_point(canvas, FRONT))
    assert sorted(session.selection) == ["F:Box1:front", "F:Box1:top"]
    menu = right_click(canvas, qtbot, model_point(canvas, TOP))  # already selected: kept
    assert sorted(session.selection) == ["F:Box1:front", "F:Box1:top"]
    assert not menu.items["se"].enabled and menu.items["se"].reason == LOOK_AT_NEEDS
    menu.close_menu()
    right_click(canvas, qtbot, empty_point(canvas))  # empty space: kept too
    assert sorted(session.selection) == ["F:Box1:front", "F:Box1:top"]


def test_look_at_faces_the_selected_flat_face_square_on_without_changing_the_zoom(box, session, window, qtbot):
    canvas = box
    scale = canvas.scene.camera_scale()
    menu = right_click(canvas, qtbot, model_point(canvas, TOP))
    click_item(qtbot, menu, "se")
    assert window.marking_menu is None
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)
    assert canvas.scene.camera_up() == pytest.approx((0, 1, 0), abs=1e-6)
    assert canvas.scene.camera_scale() == pytest.approx(scale)
    w, h = canvas.scene.size()
    px, py = canvas.scene.project(*TOP)
    assert abs(px - w / 2) <= 2 and abs(py - h / 2) <= 2  # the face is centred
    assert window.statusBar().currentMessage() == "Looking at the selected face"
    # a vertical face: world Z stays up on screen
    session.set_selection(["F:Box1:front"])
    session.run("view.look_at")
    assert canvas.scene.camera_direction() == pytest.approx((-1, 0, 0), abs=1e-6)
    assert canvas.scene.camera_up() == pytest.approx((0, 0, 1), abs=1e-6)
    # the fillet face of the sample part is curved: Look At does not apply
    from jjcad.core.sample import SAMPLE_EDGE, sample_document

    session.set_document(sample_document(session.registry))
    session.set_selection([f"F:Fillet1:{SAMPLE_EDGE.split(':', 1)[1].replace('|', '+')}"])
    assert session.registry.command("view.look_at").availability(session) == (False, LOOK_AT_NEEDS)


def test_a_grey_item_shows_its_reason_in_the_status_bar_and_keeps_the_menu_open(box, session, window, qtbot):
    canvas = box
    menu = right_click(canvas, qtbot, empty_point(canvas))
    click_item(qtbot, menu, "se")
    assert menu.is_open and window.marking_menu is menu
    assert window.statusBar().currentMessage() == LOOK_AT_NEEDS
    click_item(qtbot, menu, "s")
    assert menu.is_open and window.statusBar().currentMessage() == DELETE_LATER
    menu.close_menu()
    QTest.keyClick(window, Qt.Key.Key_Delete)  # the Del key says the same instead of failing
    assert window.statusBar().currentMessage() == DELETE_LATER


def test_undo_and_redo_wedges(box, session, window, qtbot):
    canvas = box
    assert len(session.document.features) == 1
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["w"].enabled and not menu.items["e"].enabled
    click_item(qtbot, menu, "w")
    assert session.document.features == []
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["e"].enabled and not menu.items["w"].enabled
    click_item(qtbot, menu, "e")
    assert len(session.document.features) == 1
    # Undo is not repeatable: Repeat Last still has nothing
    assert session.last_command is None


def _pixel(canvas, model):
    w, h = canvas.scene.size()
    image = png_to_image(canvas.scene.dump(w, h))
    px, py = canvas.scene.project(*model)
    c = image.pixelColor(px, py)
    return (c.red(), c.green(), c.blue())


def _is_background(rgb) -> bool:
    return all(abs(c - round(b * 255)) <= 6 for c, b in zip(rgb, BACKGROUND))


def test_isolate_hides_the_other_bodies_and_unisolate_shows_them(canvas, session, window, qtbot):
    session.open_step(DATA / "two_boxes.step")
    assert sorted(session.document.bodies) == ["Body1", "Body2"]
    session.run("view.top")
    canvas.scene.zoom(0.5)
    box_centre = (20, 10, 10)  # top of the 40 x 20 x 10 box
    cube_centre = (67.5, 7.5, 15)  # top of the 15 mm cube at x = 60
    assert not _is_background(_pixel(canvas, box_centre)) and not _is_background(_pixel(canvas, cube_centre))
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert not menu.items["sw"].enabled
    assert menu.items["sw"].reason == "Isolate needs a body, or a face, edge or vertex of one, selected"
    menu.close_menu()
    # select the cube in the browser, then Isolate from the menu
    browser = window.region("browser")
    item = browser.body_items()[1]
    assert item.text(0) == "Body2"
    qtbot.mouseClick(browser.tree.viewport(), LEFT, pos=browser.tree.visualItemRect(item).center())
    assert session.selection == ["Body2"]
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["sw"].enabled and menu.items["sw"].label == "Isolate"
    click_item(qtbot, menu, "sw")
    assert canvas.isolated and canvas.scene.hidden_bodies == {"Body1"}
    assert _is_background(_pixel(canvas, box_centre)) and not _is_background(_pixel(canvas, cube_centre))
    assert window.statusBar().currentMessage() == "Body2 isolated, 1 other body hidden. Right-click, Unisolate shows them again"
    assert canvas.scene.pick(*canvas.to_device(logical_point(canvas, *canvas.scene.project(*box_centre)))) is None  # hidden: not pickable
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["sw"].enabled and menu.items["sw"].label == "Unisolate"
    click_item(qtbot, menu, "sw")
    assert not canvas.isolated and canvas.scene.hidden_bodies == set()
    assert not _is_background(_pixel(canvas, box_centre))
    assert window.statusBar().currentMessage() == "All bodies shown"
    # a face of a body counts as that body; isolation is dropped with the document
    session.set_selection([canvas.scene.pick(*canvas.to_device(logical_point(canvas, *canvas.scene.project(*box_centre))))])
    session.run("view.isolate")
    assert canvas.scene.hidden_bodies == {"Body2"}
    session.new_document()
    assert canvas.scene.hidden_bodies == set() and not canvas.isolated


def test_menu_stays_inside_the_canvas_when_opened_near_an_edge(box, window, qtbot):
    canvas = box
    host = window.canvas_host()
    for pos in (QPoint(4, 4), QPoint(canvas.width() - 4, 4), QPoint(4, canvas.height() - 4), QPoint(canvas.width() - 4, canvas.height() - 4)):
        menu = right_click(canvas, qtbot, pos)
        assert host.rect().contains(menu.geometry()), (pos, menu.geometry(), host.rect())
        # the pointer is inside the dead zone or an item sector either way: a click on Home still works
        home = menu.item_rect("nw").center()
        assert QRect(QPoint(0, 0), menu.size()).contains(home)
        menu.close_menu()


def test_marking_menu_items_come_from_the_registry(box, session, manager, window, qtbot):
    """A plugin's wedge appears while the plugin is loaded and goes with it."""
    import types

    from jjcad.api import Plugin

    canvas = box
    module = types.ModuleType("ring_plugin")
    calls: list = []

    class RingPlugin(Plugin):
        name = "ring_plugin"

        def activate(self, ctx):
            ctx.register_command("ring.hello", "Hello", lambda s: calls.append("hello"), "Test", icon="bolt", kind="ui", permission="read")
            ctx.register_marking_menu_item("s", "ring.hello")  # takes Delete's wedge

    module.PLUGIN = RingPlugin()
    manager.load_module(module)
    qtbot.waitUntil(lambda: "ring.hello" in {s.id for s in session.registry.commands()}, timeout=3000)
    canvas = window.region("canvas")  # the window rebuilt its regions
    qtbot.waitUntil(lambda: canvas.scene is not None and canvas.scene.is_attached and canvas.scene.size() != (0, 0), timeout=5000)
    canvas.scene.zoom(0.5)
    menu = right_click(canvas, qtbot, empty_point(canvas))
    assert menu.items["s"].spec.id == "ring.hello" and menu.items["s"].enabled
    click_item(qtbot, menu, "s")
    assert calls == ["hello"]
    manager.unload("ring_plugin")
    qtbot.waitUntil(lambda: not session.registry.has_command("ring.hello"), timeout=3000)
    assert [i.command_id for i in session.registry.marking_menu_items() if i.direction == "s"] == []
