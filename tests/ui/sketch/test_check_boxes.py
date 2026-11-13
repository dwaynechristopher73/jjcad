"""Chunk 6b item F15 on the real window: every check box of the app reads on the dark theme (decision 272).

S137's finding: the theme held no check box rule, so an unticked box was the Windows style's near-black outline on the
dark panel (RGB 24 on 43), hard to see. A ticked box is drawn as Fusion's dark theme draws one in Autodesk's own
screenshot of its Preferences (S167): a white square with a dark tick; where no Autodesk page shows the box, it follows
the radio button beside it: unticked a ``TEXT_DIM`` border on the raised field colour, switched off a dimmer border, or a
dim square, and dim words. Both kinds of check box are measured: the ``QCheckBox`` (Export DXF's Visible Geometry rows:
Points, the disabled Projected Geometry, Construction Geometry) and a list's check box (Insert DXF's layers).

QTest clicks and keys on the app bar, the toolbar and the dialogs, never the real pointer. Verdicts from screen grabs of
each box's mark: the outline's pixels against the panel, the square's white pixels and the tick's dark ones in it.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionButton
from pytestqt.exceptions import TimeoutError as QtTimeout

from jjcad.plugins.sketch.export_tools import COMMAND as EXPORT_DXF
from jjcad.ui import theme
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy
from tests.ui.sketch.test_export_dxf import tick, two_sketches
from tests.ui.sketch.test_insert_dxf import BRACKET, answer_file_dialogs, open_dialog, untick

PANEL = QColor(theme.BG_PANEL)


def mark(window, widget, rect: QRect) -> dict:
    """The screen over ``rect`` (in ``widget``'s coordinates): how many pixels stand off the panel (40 or more levels
    lighter in their lightest channel), how many are drawn at all (15 or more), how many are near white, how many are
    dark inside the square (the box of the pixels 120 or lighter: the tick on a white or a dim square), and the
    lightest."""
    screen = window.screen() or QApplication.primaryScreen()
    top_left = widget.mapTo(window, rect.topLeft())
    image = screen.grabWindow(window.winId(), top_left.x(), top_left.y(), rect.width(), rect.height()).toImage()
    light = [(x, y) for x in range(image.width()) for y in range(image.height()) if max(image.pixelColor(x, y).getRgb()[:3]) >= 120]
    inside = []
    if light:
        x0, x1 = min(x for x, _y in light), max(x for x, _y in light)
        y0, y1 = min(y for _x, y in light), max(y for _x, y in light)
        inside = [image.pixelColor(x, y) for x in range(x0 + 1, x1) for y in range(y0 + 1, y1)]
    pixels = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
    panel = max(PANEL.red(), PANEL.green(), PANEL.blue())
    return {
        "off_panel": sum(1 for c in pixels if max(c.red(), c.green(), c.blue()) >= panel + 40),
        "drawn": sum(1 for c in pixels if max(c.red(), c.green(), c.blue()) >= panel + 15),
        "white": sum(1 for c in pixels if min(c.red(), c.green(), c.blue()) >= 220),
        "dark_inside": sum(1 for c in inside if max(c.red(), c.green(), c.blue()) <= 100),
        "lightest": max(max(c.red(), c.green(), c.blue()) for c in pixels),
    }


def box_mark(window, box) -> dict:
    """A ``QCheckBox``'s mark: the style's own rectangle for the indicator (its margin with it), 1 px wider each way."""
    option = QStyleOptionButton()
    box.initStyleOption(option)
    rect = box.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, box).adjusted(-1, -1, 1, 1)
    return mark(window, box, rect)


def label_mark(window, box) -> dict:
    """A ``QCheckBox``'s words: the style's rectangle for its text."""
    option = QStyleOptionButton()
    box.initStyleOption(option)
    return mark(window, box, box.style().subElementRect(QStyle.SubElement.SE_CheckBoxContents, option, box))


def row_mark(window, layers, row: int) -> dict:
    """A list row's check box: the style's rectangle for the row's check indicator, 1 px wider each way."""
    item = layers.item(row)
    rect = layers.visualItemRect(item)
    height = rect.height()
    return mark(window, layers.viewport(), QRect(rect.left(), rect.top(), min(20, height + 4), height))


def wait_for(qtbot, read, test, timeout: int = 1000) -> dict:
    """Poll a grab until ``test`` holds (a grab straight after a click can come before the frame); the last reading."""
    last = {}

    def check() -> bool:
        last.clear()
        last.update(read())
        return test(last)

    try:
        qtbot.waitUntil(check, timeout=timeout)
    except QtTimeout:
        pass  # the caller's assert names the last reading
    return dict(last)


def is_ticked(m: dict) -> bool:
    return m["white"] >= 60 and m["dark_inside"] >= 6


def test_a_check_box_reads_on_the_dark_panel_unticked_ticked_and_disabled(window, canvas, session, qtbot):
    two_sketches(session)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(window.region("app_bar").button(EXPORT_DXF), LEFT)
    settle(qtbot, canvas, 3)
    dialog = window.region("command_dialogs").active_widget
    points, projected, construction = dialog.points, dialog.projected, dialog.construction
    assert points.isChecked() and projected.isChecked() and not projected.isEnabled() and construction.isEnabled()

    ticked = wait_for(qtbot, lambda: box_mark(window, points), is_ticked)
    assert is_ticked(ticked), f"a ticked box is a white square with a dark tick: {ticked}"

    tick(qtbot, points)
    assert not points.isChecked()
    unticked = wait_for(qtbot, lambda: box_mark(window, points), lambda m: m["white"] == 0 and m["off_panel"] >= 30)
    assert unticked["white"] == 0 and unticked["off_panel"] >= 30, f"an unticked box's outline stands off its panel: {unticked}"

    live = box_mark(window, construction)
    disabled = box_mark(window, projected)
    assert is_ticked(live), f"the live ticked box: {live}"
    assert disabled["white"] == 0 and disabled["lightest"] <= 170, f"a disabled box is dimmer than a live one: {disabled} against {live}"
    assert disabled["drawn"] >= 60 and disabled["dark_inside"] >= 6, f"a disabled box is still drawn, its tick with it: {disabled}"
    live_label, disabled_label = label_mark(window, construction), label_mark(window, projected)
    assert live_label["lightest"] >= 200 and disabled_label["lightest"] <= 170, f"its words are dimmer too: {disabled_label} against {live_label}"
    qtbot.mouseClick(dialog.cancel_button, LEFT)


def test_a_lists_check_box_reads_on_the_dark_panel_ticked_and_unticked(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    layers = dialog.layers
    assert layers.count() == 3 and layers.item(1).checkState() == Qt.CheckState.Checked

    ticked = wait_for(qtbot, lambda: row_mark(window, layers, 0), is_ticked)
    assert is_ticked(ticked), f"a ticked layer's box is a white square with a dark tick: {ticked}"

    untick(qtbot, layers, layers.item(1).data(Qt.ItemDataRole.UserRole))
    # the unticked row is the current one, drawn in the accent: the first row is clicked by its words to take that away
    qtbot.mouseClick(layers.viewport(), LEFT, Qt.KeyboardModifier.NoModifier, layers.visualItemRect(layers.item(0)).center() + QPoint(40, 0))
    unticked = wait_for(qtbot, lambda: row_mark(window, layers, 1), lambda m: m["white"] == 0 and m["off_panel"] >= 30)
    assert unticked["white"] == 0 and unticked["off_panel"] >= 30, f"an unticked layer's box stands off its panel: {unticked}"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
