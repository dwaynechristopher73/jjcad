"""Session 4c Fix B (the `p2c4` steps 12, 14 and 15 FAILs): nothing a
panel shows makes the main window grow past the screen. Fusion's panels
never resize the main window; in session 4b the Text dialog grew it to
830 px tall on a 768 px screen. Session 4f fix 1 (backlog P19): the Text
dialog's OK and Cancel stay in view and the Command panel takes the room
the dialog needs from its column.

Real QTest input on the real window. After each step the window's frame
lies inside the screen's available area (the simulated one at
``JJCAD_TEST_SCREEN=1024x728``) and the status bar is on screen: inside
that area, and its pixels on the screen grab are the status bar's own.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QMouseEvent
from PySide6.QtWidgets import QApplication, QLabel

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


def shown_whole(window, widget) -> bool:
    """Not clipped by a scroll area or the window: every pixel of the widget is in view."""
    inside = window.rect().contains(QRect(widget.mapTo(window, QPoint(0, 0)), widget.size()))
    return widget.isVisible() and inside and widget.visibleRegion().boundingRect() == widget.rect()


def drag_separator_below(window, dock, dy: int) -> None:
    """Drag the separator under a side dock by ``dy`` pixels (press, moves, release on the main window, which owns it)."""
    rect = QRect(dock.mapTo(window, QPoint(0, 0)), dock.size())
    start = QPoint(rect.center().x(), rect.bottom() + 3)
    assert window.childAt(start) is None, "not on the separator"
    for i, kind in enumerate([QEvent.Type.MouseButtonPress] + [QEvent.Type.MouseMove] * 8 + [QEvent.Type.MouseButtonRelease]):
        pos = start + QPoint(0, dy * min(i, 8) // 8)
        buttons = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton
        QApplication.sendEvent(window, QMouseEvent(kind, QPointF(pos), QPointF(window.mapToGlobal(pos)), Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier))
        QApplication.processEvents()


def test_the_text_dialog_shows_ok_cancel_and_its_first_fields_in_the_command_panel_and_the_window_stays_on_screen(window, canvas, session, qtbot):
    """Session 4f fix 1 (backlog P19; Fusion shows a command dialog whole):
    OK and Cancel sit under the scrolling part of the Command panel, always
    in view, and the panel takes the room the dialog needs from its column
    when it opens (the Sketch Palette, shown, gives way), never growing the
    window, and dragged small it keeps its header, OK and Cancel; on
    Cancel the column comes back as it was. On the 1366 x 768
    screen (720 px available; the 1024x728 simulation is clamped to that
    height here) String, Font and Height show without scrolling too."""
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    assert not window.dock_minimized("sketch_palette")
    assert_on_screen(window, qtbot, "in a sketch")
    command, palette = window.docks["command_dialogs"], window.docks["sketch_palette"]
    before = (command.height(), palette.height())
    qtbot.mouseClick(create_button(window, "sketch.text"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    for p in FRAME:
        click(qtbot, canvas, at(canvas, session, *p))
    settle(qtbot, canvas, 3)
    dialogs = window.region("command_dialogs")
    dialog = dialogs.active_widget
    assert dialog is not None and dialog.isVisible()
    assert_on_screen(window, qtbot, "the Text dialog open")
    # OK and Cancel: outside the scrolling part, whole and drawn
    for button in (dialog.ok, dialog.cancel_button):
        assert not dialogs.scroll.isAncestorOf(button), f"{button.text()} scrolls with the dialog"
        assert shown_whole(window, button), f"{button.text()} is not wholly in view: {button.visibleRegion().boundingRect().getRect()} of {button.rect().getRect()}"
        assert lit(grab(window, button)) > 20, f"{button.text()} is not drawn"
    # the panel took the room: much taller than before, the palette still shown beside it
    assert command.height() >= before[0] + 150, (before, command.height())
    assert window.dock_visible("sketch_palette") and palette.isVisible() and palette.height() >= palette.titleBarWidget().height()
    if window.available_geometry().height() >= 720:
        labels = {label.text(): label for label in dialog.findChildren(QLabel)}
        for name, field in (("String", dialog.string), ("Font", dialog.font_box), ("Height", dialog.height_field)):
            assert shown_whole(window, field) and shown_whole(window, labels[name]), f"{name} needs scrolling: {field.visibleRegion().boundingRect().getRect()} of {field.rect().getRect()}"
            assert lit(grab(window, labels[name])) > 10, f"the {name} label is not drawn"
    # squeezed by its separator dragged far up, the panel keeps its header, OK and Cancel in view; a palette collapsed
    # to its title bar for the dialog (decision 43) cannot take the room, so the user expands it by its button first
    if window.dock_minimized("sketch_palette"):
        qtbot.mouseClick(palette.titleBarWidget().minimize_button, Qt.MouseButton.LeftButton)
        settle(qtbot, canvas)
        assert not window.dock_minimized("sketch_palette")
    drag_separator_below(window, command, -400)
    settle(qtbot, canvas)
    assert command.height() < before[0] + 150, command.height()
    for button in (dialog.ok, dialog.cancel_button):
        assert shown_whole(window, button) and lit(grab(window, button)) > 20, f"{button.text()} went out of view with the panel squeezed"
    qtbot.mouseClick(dialog.cancel_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert dialogs.active_widget is None
    qtbot.waitUntil(lambda: abs(command.height() - before[0]) <= 2 and abs(palette.height() - before[1]) <= 2, timeout=1000)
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
    assert window.dialog_visible("parameters") and parameters.isVisible()
    assert_on_screen(window, qtbot, "the command line on and Parameters open")
    assert window.geometry().contains(parameters.window().geometry()), "the Parameters dialog stands off the window"
    assert lit(grab(parameters.window(), parameters.add_button)) > 20  # the dialog is drawn on screen, its buttons in view
    qtbot.mouseClick(parameters.ok_button, Qt.MouseButton.LeftButton)
