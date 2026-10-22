"""Session 4c Fix B (the `p2c4` steps 12, 14 and 15 FAILs): nothing a
panel shows makes the main window grow past the screen. Fusion's panels
never resize the main window; in session 4b the Text dialog grew it to
830 px tall on a 768 px screen.

Real QTest input on the real window. After each step the window's frame
lies inside the screen's available area (the simulated one at
``JJCAD_TEST_SCREEN=1024x728``) and the status bar is on screen: inside
that area, and its pixels on the screen grab are the status bar's own.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from jjcad.plugins.shell.command_line import FIELD_MIN_WIDTH
from jjcad.ui import theme
from tests.ui.sketch.conftest import at, click, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_command_line import enter_line, grab, lit, turn_on
from tests.ui.sketch.test_sketch_chunk4_shapes import create_button
from tests.ui.sketch.test_sketch_chunk4_text import FRAME


def status_bar_pixels(window) -> float:
    """The share of the status bar's screen pixels in its own panel grey, read off a grab of the whole screen."""
    bar = window.statusBar()
    screen = window.screen()
    rect = QRect(bar.mapToGlobal(QPoint(0, 0)), bar.size())
    shot = screen.grabWindow(0).toImage()
    ratio = shot.width() / screen.geometry().width()
    panel = QColor(theme.BG_PANEL)
    origin = screen.geometry().topLeft()
    xs = range(rect.left() + 4, rect.right() - 4, 7)
    y = rect.top() + rect.height() - 4  # under any message text, above the window's edge
    hits = 0
    for x in xs:
        px, py = round((x - origin.x()) * ratio), round((y - origin.y()) * ratio)
        inside = 0 <= px < shot.width() and 0 <= py < shot.height()
        c = shot.pixelColor(px, py) if inside else QColor(0, 0, 0)
        hits += inside and max(abs(c.red() - panel.red()), abs(c.green() - panel.green()), abs(c.blue() - panel.blue())) <= 12
    return hits / len(xs)


def assert_on_screen(window, qtbot, what: str) -> None:
    QApplication.processEvents()
    qtbot.wait(100)  # a window that grows does so on the next layout pass
    area = window.available_geometry()
    frame = window.frameGeometry()
    bar = QRect(window.statusBar().mapToGlobal(QPoint(0, 0)), window.statusBar().size())
    assert area.contains(frame), f"{what}: the window frame {frame.getRect()} is not inside the available area {area.getRect()}"
    assert window.statusBar().isVisible() and area.contains(bar), f"{what}: the status bar {bar.getRect()} is not inside {area.getRect()}"
    share = status_bar_pixels(window)
    assert share >= 0.8, f"{what}: only {share:.2f} of the status bar's pixels on screen are its own grey"


def test_the_text_dialog_scrolls_inside_the_command_panel_and_the_window_stays_on_screen(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    assert_on_screen(window, qtbot, "in a sketch")
    qtbot.mouseClick(create_button(window, "sketch.text"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    for p in FRAME:
        click(qtbot, canvas, at(canvas, session, *p))
    settle(qtbot, canvas, 3)
    dialogs = window.region("command_dialogs")
    dialog = dialogs.active_widget
    assert dialog is not None and dialog.isVisible()
    assert_on_screen(window, qtbot, "the Text dialog open")
    # taller than the panel gives it: it scrolls there, and the scroll bar reaches OK
    scroll = dialogs.scroll
    bar = scroll.verticalScrollBar()
    assert scroll.viewport().height() < dialog.sizeHint().height() and bar.isVisible() and bar.maximum() > 0
    for _ in range(12):  # clicks in the groove under the handle page down
        if bar.value() == bar.maximum():
            break
        qtbot.mouseClick(bar, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(bar.width() // 2, bar.height() - 3))
        qtbot.wait(50)
    assert bar.value() == bar.maximum()
    ok = dialog.ok.mapTo(scroll.viewport(), QPoint(0, 0))
    assert 0 <= ok.y() and ok.y() + dialog.ok.height() <= scroll.viewport().height()
    qtbot.mouseClick(dialog.cancel_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert dialogs.active_widget is None
    assert_on_screen(window, qtbot, "the Text dialog closed")


def test_a_long_command_line_message_is_shortened_with_its_whole_text_in_the_tooltip(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    bar = window.region("command_line")
    qtbot.waitUntil(lambda: QApplication.focusWidget() is bar.field, timeout=1000)
    assert_on_screen(window, qtbot, "the command line on")
    alias = "QWERTYQWERTYQWERTYQWERTYQWERTY"
    enter_line(qtbot, alias)
    settle(qtbot, canvas)
    message = bar.prompt.text()
    assert message.startswith(f"There is no command '{alias}'.") and len(message) > 200
    assert_on_screen(window, qtbot, "an unknown alias's message")
    # shortened to the strip: drawn inside the prompt's own width, the field still beside it at its width,
    # the whole message in the tooltip
    shown = bar.prompt.shown_text()
    assert shown != message and bar.prompt.fontMetrics().horizontalAdvance(shown) <= bar.prompt.contentsRect().width()
    assert bar.prompt.toolTip() == message
    field = bar.field.geometry()
    assert field.width() >= FIELD_MIN_WIDTH and field.right() < bar.width() and field.left() > bar.prompt.geometry().right()
    assert lit(grab(window, bar.prompt)) > 20  # the shortened message is drawn
    # a prompt that fits is drawn whole, with no tooltip
    enter_line(qtbot, "L")
    settle(qtbot, canvas)
    assert bar.prompt.text().startswith("Line:") and (bar.prompt.shown_text() == bar.prompt.text()) == (bar.prompt.toolTip() == "")
    assert_on_screen(window, qtbot, "the Line prompt")


def test_the_side_docks_never_add_up_past_the_screen_with_the_command_line_and_parameters_shown(window, canvas, session, qtbot):
    """``p2c4`` step 15 (session 4b): with the command line on, Change
    Parameters grew the window to 737 px tall; the right column's minimums
    (Command, Sketch Palette, Parameters) were added up past the screen."""
    from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button

    start_sketch_on_xy(qtbot, canvas, session)
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    assert_on_screen(window, qtbot, "the command line on")
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    parameters = window.region("parameters")
    assert window.dock_visible("parameters") and parameters.isVisible()
    assert_on_screen(window, qtbot, "the command line on and Parameters open")
    assert lit(grab(window, parameters.add_button)) > 20  # the panel is drawn on screen, its buttons in view
