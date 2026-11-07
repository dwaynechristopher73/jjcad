"""The Sketch tab's row is wider than a 1024 px screen (Create plus eleven
Constraints buttons plus Finish Sketch): found by the Windows Actions
runner, whose display is smaller than Dwayne's. The panels scroll inside
the row and Finish Sketch stays outside the scroll area, so the window
never grows past the screen edge and Finish Sketch is always on screen
(standing rule: tests must not assume a screen larger than the real
display). Real clicks on the scroll bar; verdicts from the screen."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QGuiApplication

from jjcad.ui import theme
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, discard_changes, require_scene, simulated_screen
from tests.ui.sketch.conftest import editor, is_background, key, settle, start_sketch_on_xy


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


def is_accent(rgb) -> bool:
    r, g, b = rgb
    return r < 90 and b > 170 and b > r + 100


def test_sketch_tab_row_scrolls_on_a_1024_screen_and_finish_stays_on_screen(qtbot, qapp, session):
    screen = simulated_screen(1024, 768 - 40)
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=screen)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    frame = window.frameGeometry()
    assert screen.contains(frame), f"the window grew past the simulated screen: {frame} outside {screen}"
    toolbar = window.region("toolbar")
    row = toolbar.panel_row("sketch")
    finish = toolbar.finish_button
    assert finish is not None and finish.isVisible()
    centre = finish.mapTo(window, finish.rect().center())
    assert 0 <= centre.x() < window.width() and 0 <= centre.y() < window.height()
    ratio = window.devicePixelRatioF()
    shot = window.screen().grabWindow(window.winId()).toImage()
    assert is_accent(_rgb(shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio)))), "Finish Sketch is drawn in the accent colour"
    # the row overflows: its scroll bar shows and the last constraint button is reachable by a real click on the bar
    bar = row.scroll.horizontalScrollBar()
    assert bar.isVisible() and bar.maximum() > 0, "the panels overflow the row, so the bar shows"
    last = row.button("sketch.constraint.symmetric")
    assert last is not None
    right_edge = last.mapTo(window, QPoint(last.width(), 0)).x()
    assert right_edge > row.scroll.viewport().mapTo(window, QPoint(row.scroll.viewport().width(), 0)).x(), "the last button starts out clipped"
    for _ in range(40):
        qtbot.mouseClick(bar, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(bar.width() - 3, bar.height() // 2))  # the right arrow / page right
        if bar.value() >= bar.maximum():
            break
    qapp.processEvents()
    settle(qtbot, canvas)
    assert bar.value() == bar.maximum()
    origin = last.mapTo(window, QPoint(0, 0))
    assert 0 <= origin.x() and origin.x() + last.width() <= window.width(), "after scrolling the last button lies inside the window"
    shot = window.screen().grabWindow(window.winId()).toImage()
    drawn = sum(
        1 for x in range(0, last.width(), 2) for y in range(0, last.height(), 2)
        if not is_background(_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))
    )
    assert drawn > 20, "the Symmetry button's icon and label are drawn on screen"
    centre = finish.mapTo(window, finish.rect().center())
    assert is_accent(_rgb(shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio)))), "Finish Sketch stayed put"
    _ = (QGuiApplication, theme)


def test_a_split_button_whose_menu_picked_an_entry_is_not_left_drawn_hovered(window, canvas, session, qtbot):
    """Chunk 6b item N14's whole run (S67): a split button's dropdown, opened by its arrow and an entry picked, left the
    button drawn in the hover grey with the pointer elsewhere, since the menu took the pointer and the button never had
    its leave event; the row rebuilt on every tool start had hidden it. Real clicks; the verdict from the window's
    pixels."""
    from tests.ui.sketch.test_sketch_chunk4_shapes import pick_from_dropdown

    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    row = window.region("toolbar").panel_row("sketch")
    button = row.button("sketch.rectangle")
    hover = QColor(theme.BG_HOVER)

    def hovered_share() -> float:
        origin = button.mapTo(window, QPoint(0, 0))
        ratio = window.devicePixelRatioF()
        shot = window.screen().grabWindow(window.winId()).toImage()
        samples = [(x, y) for x in range(0, button.width(), 2) for y in range(0, button.height(), 2)]
        near = sum(1 for x, y in samples if max(abs(a - b) for a, b in zip(_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))), _rgb(hover))) <= 6)
        return near / len(samples)

    assert hovered_share() < 0.1, "the button starts unhovered"
    menu = button.menu()

    def as_real_input_leaves_it() -> None:
        # Real input leaves the button under the mouse when its menu closes (the hands-on run's p2c4 views); QTest's
        # synthetic events do not, so the state is set here, at the menu's close, as real input leaves it.
        button.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, True)
        button.update()

    menu.aboutToHide.connect(as_real_input_leaves_it)
    try:
        pick_from_dropdown(qtbot, button, "sketch.rectangle.center")
    finally:
        menu.aboutToHide.disconnect(as_real_input_leaves_it)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "rectangle.center"
    share = hovered_share()
    assert share < 0.1, f"the button is not left drawn hovered once its menu closed ({share:.2f} of it in the hover grey)"


def lit_share(window, row, button) -> float | None:
    """The share of ``button``'s part inside the row's visible viewport drawn in the accent colour (a running tool's
    button is drawn checked, in the accent), from a grab of the window; None when none of it is in view, and None too
    when its part in view shows nothing drawn (only the row's background), so "out of view" is never read as "unlit"."""
    viewport = row.scroll.viewport()
    seen = viewport.rect().intersected(button.geometry().translated(button.parentWidget().mapTo(viewport, QPoint(0, 0))))
    if seen.isEmpty():
        return None
    origin = viewport.mapTo(window, seen.topLeft())
    ratio = window.devicePixelRatioF()
    shot = window.screen().grabWindow(window.winId()).toImage()
    colours = [_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))) for x in range(0, seen.width(), 2) for y in range(0, seen.height(), 2)]
    if sum(1 for c in colours if not is_background(c)) <= 20:  # no icon, no label: not the button drawn there
        return None
    return sum(1 for c in colours if is_accent(c)) / len(colours)


def test_a_tool_started_by_its_key_shows_its_lit_button_in_the_scrolled_row_and_its_end_keeps_the_row(window, canvas, session, qtbot):
    """Chunk 6b item N14 (decision 145): the Sketch row is wider than a 1366 px window, and starting a tool rebuilt the
    row with its scroll at the left end, so a tool right of the first screenful (Trim, Fillet, the constraints) ran with
    its lit button out of view. Trim started by its key now shows its lit button in the row; Esc ends it and the row
    stays where it was. Real key presses; the verdict from the window's pixels."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    row = window.region("toolbar").panel_row("sketch")
    bar = row.scroll.horizontalScrollBar()
    trim = row.button("sketch.trim")
    assert bar.maximum() > 0 and bar.value() == 0, "the Sketch row overflows the window and starts at its left end"
    assert lit_share(window, row, trim) is None, "Trim's button starts out of view"
    key(qtbot, window, Qt.Key.Key_T)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "trim"
    row = window.region("toolbar").panel_row("sketch")
    trim = row.button("sketch.trim")
    share = lit_share(window, row, trim)
    assert share is not None and share > 0.3, f"Trim's lit button shows in the row ({share} of its visible part in the accent colour)"
    value = row.scroll.horizontalScrollBar().value()
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    row = window.region("toolbar").panel_row("sketch")
    assert editor(session).tool_id in ("", None) and row.scroll.horizontalScrollBar().value() == value, "Esc ended Trim and the row stayed where it was"
    share = lit_share(window, row, row.button("sketch.trim"))
    assert share is not None and share < 0.1, f"Trim's button is still drawn in view and no longer lit ({share})"
