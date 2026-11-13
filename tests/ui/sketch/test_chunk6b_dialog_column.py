"""Chunk 6b item F20 on the real window: after a command dialog closes, the Command panel and the Sketch Palette stand
at the heights they had before it opened (backlog P19, "given back on close").

S152's finding: Insert DXF (and Insert SVG) opened with no sketch active shows the Sketch Palette for its display sketch,
squeezed beside the dialog; the display sketch closes with the dialog, the palette hides at the squeezed height, and the
next sketch shows it from there: the idle Command panel stood 28 to 136 px taller than with no dialog between (p2c6).
The column is given back for a dock hidden when the dialog opened too: it is hidden again at the height it had.

QTest clicks on the toolbar, the canvas (the XY plane) and the dialog, never the real pointer. The verdict from screen
grabs of the right column: where the docks' title bars are drawn (their 1 px bottom lines in ``theme.BORDER``), the
same after the dialog as in the same steps with no dialog, and the docks' heights with them.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from jjcad.ui import theme
from tests.ui.sketch.conftest import LEFT, click, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import BRACKET, answer_file_dialogs, open_dialog

PALETTE_HEIGHT = 200  # the palette's height as the user last saw it, before each run below


def title_lines(window) -> list[int]:
    """The rows (window coordinates) where a 1 px line of the theme's border colour crosses the right column's middle,
    from the Command panel's top down: under each dock's title bar, among others."""
    command = window.docks["command_dialogs"]
    top_left = command.mapTo(window, QPoint(0, 0))
    x = top_left.x() + command.width() // 2
    screen = window.screen() or QApplication.primaryScreen()
    image = screen.grabWindow(window.winId(), x, top_left.y(), 1, window.height() - top_left.y()).toImage()
    border = QColor(theme.BORDER)
    return [top_left.y() + y for y in range(image.height()) if all(abs(a - b) <= 3 for a, b in zip(image.pixelColor(0, y).getRgb()[:3], border.getRgb()[:3]))]


def column(window) -> tuple[int, int]:
    return window.docks["command_dialogs"].height(), window.docks["sketch_palette"].height()


def sketch_with_the_palette_at(qtbot, canvas, session, window, height: int) -> None:
    """A sketch whose palette the user left at ``height``, then Finish Sketch: the palette hidden at that height."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas, 3)
    palette, command = window.docks["sketch_palette"], window.docks["command_dialogs"]
    total = palette.height() + command.height()
    window.resizeDocks([command, palette], [total - height, height], Qt.Orientation.Vertical)
    settle(qtbot, canvas, 3)
    assert palette.height() == height, f"the palette stands at {palette.height()} px, not the {height} set"
    session.invoke("sketch.finish")
    settle(qtbot, canvas, 3)
    assert palette.isHidden()


def next_sketch(qtbot, canvas, session, window):
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas, 3)
    seen = (title_lines(window), column(window))
    session.invoke("sketch.finish")
    settle(qtbot, canvas, 3)
    return seen


def test_after_insert_dxf_with_no_sketch_the_next_sketch_shows_the_column_as_it_would_with_no_dialog(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    sketch_with_the_palette_at(qtbot, canvas, session, window, PALETTE_HEIGHT)
    reference = next_sketch(qtbot, canvas, session, window)  # no dialog between

    sketch_with_the_palette_at(qtbot, canvas, session, window, PALETTE_HEIGHT)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert window.docks["sketch_palette"].isVisible(), "the display sketch shows the palette beside the dialog"
    gone: list[bool] = []
    dialog.destroyed.connect(lambda *_args: gone.append(True))
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    qtbot.waitUntil(lambda: bool(gone), timeout=2000)  # the dialog deleted by the event loop, as the app's own loop does
    settle(qtbot, canvas, 3)
    assert window.docks["sketch_palette"].isHidden()
    # Insert DXF again and Cancel with no plane picked (p2c6 step 10's "Insert DXF again, Esc"): a second dialog
    # opened while the palette is hidden must not take the squeezed height for the one it had (F20's review, S170)
    again = open_dialog(window, canvas, qtbot, "solid")
    gone.clear()
    again.destroyed.connect(lambda *_args: gone.append(True))
    qtbot.mouseClick(again.cancel_button, LEFT)
    qtbot.waitUntil(lambda: bool(gone), timeout=2000)
    settle(qtbot, canvas, 3)

    after = next_sketch(qtbot, canvas, session, window)
    assert after == reference, (
        f"after Insert DXF the next sketch's title bars stand at {after[0]} and the Command panel and the palette are "
        f"{after[1]} px tall, where with no dialog between they stand at {reference[0]}, {reference[1]} px"
    )


def insert_dxf_cancelled(qtbot, canvas, window, monkeypatch) -> None:
    """Insert DXF with no sketch: the XY plane, the file (its display sketch shows the palette), Cancel; the dialog
    deleted by the event loop, as the app's own loop does."""
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert window.docks["sketch_palette"].isVisible(), "the display sketch shows the palette beside the dialog"
    gone: list[bool] = []
    dialog.destroyed.connect(lambda *_args: gone.append(True))
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    qtbot.waitUntil(lambda: bool(gone), timeout=2000)
    settle(qtbot, canvas, 3)


def test_the_first_insert_dxf_after_a_reset_gives_the_palette_its_kept_height_back(window, canvas, session, qtbot, monkeypatch):
    """The palette hidden since the launch or a Reset layout has no height the window recorded: the one Qt keeps for it
    is read when the dialog's display sketch shows it, and given back (F20's review round two, S171). After a sketch
    first, so a reset that kept the last sketch's record would give that back instead."""
    settle(qtbot, canvas)
    next_sketch(qtbot, canvas, session, window)
    window.reset_layout()
    settle(qtbot, canvas, 3)
    assert window.docks["sketch_palette"].isHidden()
    reference = next_sketch(qtbot, canvas, session, window)  # from the reset, no dialog between

    window.reset_layout()
    settle(qtbot, canvas, 3)
    insert_dxf_cancelled(qtbot, canvas, window, monkeypatch)
    after = next_sketch(qtbot, canvas, session, window)
    assert after == reference, (
        f"after Insert DXF the next sketch's title bars stand at {after[0]} and the Command panel and the palette are "
        f"{after[1]} px tall, where with no dialog between they stand at {reference[0]}, {reference[1]} px"
    )
