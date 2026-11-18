"""Fixtures and pixel helpers for the sketch UI tests (Phase 2).

Every test drives the real window with ``qtbot`` and ``QTest`` presses,
moves, releases and key clicks (never the real pointer) and reads the
result from a screen grab of the canvas (``grab_canvas``): sketch lines
are the sketch blue of ``theme.SKETCH_UNDER``, judged with a small
neighbourhood and a colour band so renderer differences (Mesa in CI,
NVIDIA on Dwayne's PC) do not matter.
"""

from __future__ import annotations

import math
import os

import pytest
import shiboken6
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QImage, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QStyle

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, discard_changes, require_scene, simulated_screen

LEFT = Qt.MouseButton.LeftButton
MIDDLE = Qt.MouseButton.MiddleButton
RIGHT = Qt.MouseButton.RightButton
CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
NONE = Qt.KeyboardModifier.NoModifier
TOOL_ZOOM = 0.5  # zoom out after entering a sketch so the test geometry fits the runner's small canvas


@pytest.fixture
def manager():
    global_registry.clear()
    manager = PluginManager(global_registry)
    # the design plugin since item E5a: the Parameters dialog's cells run its operations (parameters.set, .rename, .delete)
    for name in ("solid", "shell", "viewer", "sketch", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield manager
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def session(manager):
    session = Session(global_registry)
    session.set_document(sample_document(global_registry))
    session.undo.clear()
    return session


def simulated_test_screen():
    """``JJCAD_TEST_SCREEN=1024x728`` runs the sketch UI tests in a window
    fitted to that screen (clamped to the real one), to reproduce the
    Windows Actions runner's small canvas on a bigger display."""
    spec = os.environ.get("JJCAD_TEST_SCREEN", "")
    if not spec:
        return None
    width, height = (int(v) for v in spec.lower().split("x"))
    return simulated_screen(width, height)


@pytest.fixture
def dialog_answers(request):
    """The over-constraint dialog is answered "Create driven" without showing, and every
    such answer is recorded here, so a test that over-constrains by surprise (whole-pixel
    clicks on a small canvas) never blocks the suite on a modal box. A test that wants
    the real box is marked ``@pytest.mark.real_dialog``: the hook is cleared here, before
    the test body runs (chunk 4 item 6; `1134838` cleared it in the body after the
    over-constraining click, so the auto-answer took that dialog and run 118 failed)."""
    from jjcad.plugins.sketch import controller as ctl

    answers: list[bool] = []

    def answer() -> bool:
        answers.append(True)
        return True

    previous = ctl.DIALOG_ANSWER
    ctl.DIALOG_ANSWER = None if request.node.get_closest_marker("real_dialog") else answer
    yield answers
    ctl.DIALOG_ANSWER = previous


@pytest.fixture
def window(qtbot, qapp, session, dialog_answers):
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=simulated_test_screen())
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    return window


@pytest.fixture
def canvas(window, qtbot):
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    return canvas


# -- input --------------------------------------------------------------------------------


def settle(qtbot, canvas, frames: int = 2) -> None:
    """Let the canvas paint: events, then a wait for painted frames."""
    app = QApplication.instance()
    for _ in range(frames):
        target = canvas.frame_count + 1
        canvas.update()
        app.processEvents()
        qtbot.waitUntil(lambda: canvas.frame_count >= target or not canvas.isVisible(), timeout=3000)
    app.processEvents()


def move_to(canvas, pos: QPoint, buttons=Qt.MouseButton.NoButton, modifiers=NONE) -> None:
    event = QMouseEvent(QEvent.Type.MouseMove, QPointF(pos), QPointF(canvas.mapToGlobal(pos)), Qt.MouseButton.NoButton, buttons, modifiers)
    QApplication.sendEvent(canvas, event)
    QApplication.instance().processEvents()


def click(qtbot, canvas, pos: QPoint, modifiers=NONE) -> None:
    move_to(canvas, pos, modifiers=modifiers)
    qtbot.mouseClick(canvas, LEFT, modifiers, pos)
    settle(qtbot, canvas)


def drag(qtbot, canvas, start: QPoint, end: QPoint, steps: int = 4, button=LEFT, modifiers=NONE, mid=None) -> None:
    """Press, moves and release; ``mid(point)`` is called after each move."""
    move_to(canvas, start)
    qtbot.mousePress(canvas, button, modifiers, start)
    for i in range(1, steps + 1):
        point = start + (end - start) * i / steps
        point = QPoint(round(point.x()), round(point.y()))
        move_to(canvas, point, button, modifiers)
        if mid is not None:
            mid(point)
    qtbot.mouseRelease(canvas, button, modifiers, end)
    settle(qtbot, canvas)


def key(qtbot, window, k, modifiers=NONE) -> None:
    """A key press on the window. An open pop-up (a combo box's list, a menu) takes the window's keys, so a shortcut
    sent then does nothing and the test fails later on something else: the pop-up is named here instead (S183)."""
    popup = QApplication.activePopupWidget()
    if popup is not None:
        owner = popup.parentWidget()
        whose = f" of {type(owner).__name__} {owner.objectName()!r}" if owner is not None else ""
        raise AssertionError(
            f"A pop-up is open ({type(popup).__name__}{whose}): it takes the window's keys, so the key {Qt.Key(k).name} would do nothing. "
            "Close it first; pick from a combo box's list with choose_in_list()."
        )
    QTest.keyClick(window, k, modifiers)
    QApplication.instance().processEvents()


def choose_in_list(qtbot, combo, text: str) -> None:
    """Pick ``text`` from a combo box's list as KB entry B17 proves it: a press opens the list, the list is waited for,
    the arrow keys and Enter go to the list, and the list is waited for again until it has closed.

    The first wait is what matters. Where Windows slides a list open ("Slide open combo boxes"; Qt's roll effect, 150
    ms) the list is not open until the slide ends: a key sent at once lands on the closed box and changes its text,
    and the list then opens behind the test and stays open, taking every window shortcut sent after it (S183)."""
    target = combo.findText(text)
    assert target >= 0, f"{text!r} is not in the list: {[combo.itemText(i) for i in range(combo.count())]}"
    view = combo.view()
    qtbot.mousePress(combo, LEFT)  # the press opens the list (a click's release would close it again)
    qtbot.waitUntil(lambda: view.isVisible() and QApplication.activePopupWidget() is not None, timeout=3000)
    for _ in range(abs(target - combo.currentIndex())):
        QTest.keyClick(view, Qt.Key.Key_Down if target > combo.currentIndex() else Qt.Key.Key_Up)
    QTest.keyClick(view, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: not view.isVisible() and QApplication.activePopupWidget() is None, timeout=3000)
    assert combo.currentText() == text


# -- sketch helpers ------------------------------------------------------------------------

# Decision 329: a drop-down entry's label is read from this many pixels right of its icon's column (measured, the icon
# fills the row's columns 1 to 15 and the label starts at column 33: the margin sits between them).
LABEL_MARGIN_PX = 8


def label_pixels(menu_widget, action) -> int:
    """The bright pixels of ``action``'s label in an open menu, read off the screen: only the row's columns right of
    its icon (the style's small icon, 16 px, drawn from the row's left edge) and the margin, so an icon or a highlight
    alone counts nothing (decision 329: the whole row was read until then, and the icon alone passed a blank label)."""
    screen = menu_widget.screen() or QGuiApplication.primaryScreen()
    image = screen.grabWindow(menu_widget.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)
    rect, ratio = menu_widget.actionGeometry(action), menu_widget.devicePixelRatioF()
    label_left = rect.left() + menu_widget.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize) + LABEL_MARGIN_PX
    return sum(
        1 for x in range(label_left, rect.right()) for y in range(rect.top(), rect.bottom())
        if min(image.pixelColor(round(x * ratio), round(y * ratio)).getRgb()[:3]) >= 150
    )


def toolbar_run(qtbot, window, command_id: str, tab: str | None = None, menu: bool = False) -> int:
    """Run a command from the toolbar by real input, the way the user reaches it (chunk 6b item N22): a click on its
    icon where the row shows one; otherwise, or with ``menu``, a click on its panel's name and then on its entry in
    the drop-down, or the arrow keys and Enter through its family's submenu when it has one (Create > Arc > Tangent
    Arc). Returns the bright pixels drawn in the label's part of the entry's row, right of its icon, read off the
    screen (0 for an icon), so a caller can assert that the entry's label is drawn (decision 329: the whole row was
    read until then, and the icon alone gave the count with every label drawn blank)."""
    row = window.region("toolbar").panel_row(tab)
    button = row.button(command_id)
    if button is not None and not menu and not button.isHidden():
        qtbot.mouseClick(button, LEFT)
        return 0
    panel = next((p for p in row.panels if p.action(command_id) is not None), None)
    assert panel is not None, f"{command_id} has neither an icon on the {row.tab_id} row nor an entry in a panel's drop-down"
    action, top = panel.action(command_id), panel.menu
    sub = next((a.menu() for a in top.actions() if a.menu() is not None and action in a.menu().actions()), None)
    drawn: list[int] = []
    failure: list[str] = []

    def bright(menu_widget) -> int:
        return label_pixels(menu_widget, action)

    def choose() -> None:
        # Item M-R8: the drop-down is looked for every 10 ms from the click on (a fixed 150 ms first, then every 50 ms,
        # until then); the 150 ms after it shows stay as they were, so the pixels are read where they were read before
        # (the dark theme's fade-in runs about 0.4 s and gives no signal to wait on; the entry is drawn well before it ends).
        if not top.isVisible():
            QTimer.singleShot(10, choose)
            return
        try:
            QTest.qWait(150)
            target = top
            if sub is not None:
                # A family's variant is picked with the arrow keys: Down to the family, Right opens its submenu at once,
                # Down to the variant, Enter. A QTest click on the family opens the submenu 20 ms later, on QMenu's
                # timer, and in one whole UI run of chunk 6b item N22 that submenu never showed for 21 picks, which
                # passed alone minutes later (the cause not found: the same events were logged with the real pointer on
                # the menu and off it); the keys open it with no timer. The hands-on scripts click it for real.
                for _ in range(len(top.actions()) + 2):
                    if top.activeAction() == sub.menuAction():
                        break
                    QTest.keyClick(top, Qt.Key.Key_Down)
                if top.activeAction() != sub.menuAction():
                    failure.append(f"the Down key did not reach {sub.menuAction().text()} in the drop-down")
                    return
                QTest.keyClick(top, Qt.Key.Key_Right)
                for _ in range(200):
                    if sub.isVisible():
                        break
                    QTest.qWait(10)
                if not sub.isVisible():
                    failure.append(f"the {sub.menuAction().text()} submenu did not open")
                    return
                QTest.qWait(150)
                for _ in range(len(sub.actions()) + 2):
                    if sub.activeAction() == action:
                        break
                    QTest.keyClick(sub, Qt.Key.Key_Down)
                if sub.activeAction() != action:
                    failure.append(f"the Down key did not reach {action.text()} in the {sub.menuAction().text()} submenu")
                    return
                QTest.qWait(100)
                drawn.append(bright(sub))
                QTest.keyClick(sub, Qt.Key.Key_Return)
                return
            drawn.append(bright(target))
            qtbot.mouseClick(target, LEFT, pos=target.actionGeometry(action).center())
        finally:
            if failure or not drawn:
                top.close()  # never leave the drop-down's event loop running under a failed pick

    QTimer.singleShot(0, choose)
    qtbot.mouseClick(panel.menu_button, LEFT)  # the press opens the drop-down and returns once it has closed
    # a command the entry starts can rebuild its panel and delete the drop-down: a deleted drop-down is a closed one
    qtbot.waitUntil(lambda: (bool(drawn) or bool(failure)) and (not shiboken6.isValid(top) or not top.isVisible()), timeout=8000)
    assert not failure, failure[0]
    print(f"toolbar_run: {command_id}'s label, {drawn[0]} bright pixel(s) right of its icon")  # the margin over a check's 20
    return drawn[0]


def family_entries(window, command_id: str, tab: str | None = None) -> list[str]:
    """The entries of a tool family's submenu in its panel's drop-down (Create > Arc), named by the family's own
    command (``sketch.arc``); empty when no panel of the tab has that family."""
    for panel in window.region("toolbar").panel_row(tab).panels:
        for action in panel.menu.actions() if panel.menu is not None else []:
            if action.objectName() == f"group:{command_id}":
                return [entry.text() for entry in action.menu().actions()]
    return []


def editor(session):
    assert session.mode == "sketch" and session.active_sketch is not None, "not in a sketch"
    return session.active_sketch


def at(canvas, session, x: float, y: float) -> QPoint:
    """Sketch coordinates to the logical canvas pixel the place lies in: the floor of its place (``project_to_screen``,
    not rounded). OCCT draws a one-pixel line (the grid) on that pixel and a two-pixel stroke (a curve) on it and its
    neighbour, so a read there meets either; a click there is the pixel's corner, under a pixel from the place."""
    p = canvas.project_to_screen(*editor(session).plane.to_3d(x, y))
    return QPoint(math.floor(p.x()), math.floor(p.y()))


def start_sketch_on_xy(qtbot, canvas, session, zoom: float = TOOL_ZOOM):
    """Create Sketch, click the XY origin plane with a real click, zoom out a little."""
    session.invoke("sketch.create")
    settle(qtbot, canvas)
    assert canvas.scene.origin_planes_shown
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch"
    if zoom != 1.0:
        canvas.scene.zoom(zoom)
        # three frames: the adaptive grid takes its new spacing a frame after a zoom made on the scene itself, and the
        # screen shows a frame a little after it is painted; with two, a grab taken at once could still hold the old
        # grid, twice as dense (the notch test's blank grab at 1024 x 728, 3 runs of 6, chunk 6b item N22)
        settle(qtbot, canvas, 3)
    return editor(session)


def typed(session, command: str, params: dict) -> dict:
    """A test's own setup as one typed step (Phase 2.5 item E5d): through the command's ``execute``, so the
    replay-parity check replays it with no window, where geometry built on the editor and committed is a step made
    outside ``execute`` and leaves the test not compared. Returns the operation's result."""
    result = session.execute(command, params)
    assert result.ok, result.error
    return result.value


def typed_line(session, a, b, linetype: str = "normal") -> str:
    """A line from ``a`` to ``b`` (sketch millimetres), as ``sketch.add_line`` makes it: its id."""
    return typed(session, "sketch.line", {"points": [{"at": [float(a[0]), float(a[1])]}, {"at": [float(b[0]), float(b[1])]}], "linetype": linetype})["added"][0]


def typed_circle(session, centre, radius: float) -> str:
    """A circle at ``centre`` of ``radius``, as ``sketch.add_circle`` makes it: its id."""
    x, y = float(centre[0]), float(centre[1])
    return typed(session, "sketch.circle", {"points": [{"at": [x, y]}, {"at": [x + float(radius), y]}]})["added"][0]


def typed_arc(session, centre, radius: float, start: float, end: float, first: dict | None = None) -> str:
    """The arc ``Sketch.add_arc(centre, radius, start, end)`` makes (angles in radians, counter-clockwise), by the
    Center Point Arc's typed step: its id. ``first`` adds to its first end's place (a ``joins``)."""
    cx, cy = float(centre[0]), float(centre[1])
    begin = {"at": [cx + radius * math.cos(start), cy + radius * math.sin(start)], **(first or {})}
    return typed(session, "sketch.arc.center", {"points": [{"at": [cx, cy]}, begin], "sweep": math.degrees(end - start)})["added"][0]


def typed_point(session, at_) -> str:
    """A sketch point at ``at_``, as ``Sketch.add_point`` makes it (a construction point, as the Point tool's): its id."""
    return typed(session, "sketch.point", {"points": [{"at": [float(at_[0]), float(at_[1])]}]})["added"][0]


def typed_dimension(session, kind: str, refs, offset=None, value=None, driven: bool = False, quadrant: int = 0) -> str:
    """A dimension as ``SketchEditor.add_dimension`` makes it (its text ``offset`` from its anchor, as the editor's
    ``text_offset``), then ``value`` set as its expression, as one typed ``sketch.dimension``: its id."""
    from jjcad.core.sketch.dimension_display import anchor_for
    from jjcad.core.sketch.dimensions import order_refs_for_extent
    from jjcad.core.sketch.model import Dimension

    params: dict = {"type": kind, "refs": [str(r) for r in refs], "driven": driven, "quadrant": quadrant}
    if offset is not None:
        sketch, ordered = editor(session).sketch, params["refs"]
        if kind in ("distance_x", "distance_y"):
            ordered = order_refs_for_extent(sketch, kind, ordered if len(ordered) == 2 else [f"{ordered[0]}.start", f"{ordered[0]}.end"])
        anchor = anchor_for(kind)(sketch, Dimension("new", kind, ordered, 0.0, quadrant=quadrant))
        params["text"] = [anchor[0] + float(offset[0]), anchor[1] + float(offset[1])]
    if value is not None:
        params["value"] = str(value)
    return typed(session, "sketch.dimension", params)["dimension"]


def typed_rectangle(session, x: float, y: float, w: float, h: float) -> list[str]:
    """The 2-Point Rectangle from (x, y) to (x + w, y + h): what ``tests.unit.sketch.conftest.rectangle`` builds on the
    editor (L1 bottom, L2 right, L3 top, L4 left, badge-less corner joints, H and V), the same ids, as one typed step."""
    return typed(session, "sketch.rectangle", {"points": [{"at": [float(x), float(y)]}, {"at": [float(x + w), float(y + h)]}]})["added"]


def draw_lines(qtbot, canvas, session, points: list[tuple[float, float]], end_with_escape: bool = True, window=None) -> None:
    key(qtbot, window or canvas.window(), Qt.Key.Key_L)
    for x, y in points:
        click(qtbot, canvas, at(canvas, session, x, y))
    if end_with_escape:
        key(qtbot, window or canvas.window(), Qt.Key.Key_Escape)
    settle(qtbot, canvas)


def status_label(window) -> str:
    label = window.findChild(QLabel, "status:sketch")
    return label.text() if label is not None and label.isVisible() else ""


# -- pixels --------------------------------------------------------------------------------


def grab_canvas(window, canvas) -> tuple[QImage, float]:
    """A screen grab of the canvas area (device pixels) and the device ratio."""
    screen = window.screen() or QGuiApplication.primaryScreen()
    top_left = canvas.mapTo(window, QPoint(0, 0))
    ratio = canvas.devicePixelRatioF()
    pixmap = screen.grabWindow(window.winId(), top_left.x(), top_left.y(), canvas.width(), canvas.height())
    return pixmap.toImage().convertToFormat(QImage.Format.Format_RGB888), ratio


def pixel(image: QImage, ratio: float, pos: QPoint) -> tuple[int, int, int]:
    x, y = round(pos.x() * ratio), round(pos.y() * ratio)
    if not (0 <= x < image.width() and 0 <= y < image.height()):
        return (0, 0, 0)
    c = image.pixelColor(x, y)
    return (c.red(), c.green(), c.blue())


def is_sketch_blue(rgb) -> bool:
    r, g, b = rgb
    return b >= 120 and b > r + 40 and g > r


def is_background(rgb, tol: int = 14) -> bool:
    return all(abs(c - 40) <= tol for c in rgb)


def has_colour_near(image: QImage, ratio: float, pos: QPoint, predicate, radius: int = 2) -> bool:
    for dx in range(-radius, radius + 1):
        for dy in range(-radius, radius + 1):
            if predicate(pixel(image, ratio, pos + QPoint(dx, dy))):
                return True
    return False


def coverage(image: QImage, ratio: float, a: QPoint, b: QPoint, predicate=is_sketch_blue, samples: int = 12, radius: int = 2) -> float:
    """Fraction of sample points along the segment a-b (ends excluded) with a matching pixel within ``radius``."""
    hits = 0
    for i in range(1, samples + 1):
        t = i / (samples + 1)
        p = QPoint(round(a.x() + (b.x() - a.x()) * t), round(a.y() + (b.y() - a.y()) * t))
        if has_colour_near(image, ratio, p, predicate, radius):
            hits += 1
    return hits / samples


def arc_point(canvas, session, center, radius: float, angle: float) -> QPoint:
    return at(canvas, session, center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))


def count_matching(image: QImage, predicate) -> int:
    n = 0
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            c = image.pixelColor(x, y)
            if predicate((c.red(), c.green(), c.blue())):
                n += 1
    return n


def full_status(window) -> str:
    """The status message in full: the bar shortens one that does not fit and keeps the whole text as its tooltip (chunk 3, finding 4)."""
    bar = window.statusBar()
    return bar.toolTip() or bar.currentMessage()
