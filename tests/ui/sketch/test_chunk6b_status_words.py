"""Chunk 6b item F7 (decision 208): the status bar and the S list in plain words, by real input on the real window.

A selection reads as Fusion's "<n> <type> selected" with Autodesk's type names (the Measure reference's "edge
selected", "sketch line selected"; the count's wording a Confirm row, U94), never a raw name such as
``sketch:Sketch1``; Look At says what it looks at in words, not ``F:Box1:top``; the S list's shortcut column stands
whole beside the list's scroll bar (the 2-Point Rectangle row's ``R`` was cut by it); a file's "Saved ..." goes when
a new document opens. What is seen is judged on the screen's pixels.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from jjcad.plugins.shell import file_commands
from jjcad.plugins.sketch.controller import PLANE_PROMPT
from jjcad.ui import theme
from jjcad.ui.app import open_path
from jjcad.ui.layout_store import FALLBACK_MESSAGE
from jjcad.ui.marking_menu import MarkingMenu
from tests.ui.conftest import logical_point
from tests.ui.sketch.conftest import LEFT, RIGHT, at, click, draw_lines, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_chunk6b_selection import click_row, drawn
from tests.ui.sketch.test_toolbar_row_height import finish_sketch

CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
TOP = (20, 10, 10)  # the sample box's top face (40 x 20 x 10)


def selection_label(window) -> str:
    label = window.findChild(QLabel, "status:selection")
    return label.text() if label is not None and label.isVisible() else ""


def test_a_browser_row_reads_as_its_type_never_its_own_name(canvas, session, window, qtbot):
    """S39's ``sketch:Sketch1 selected``: a Browser row of a sketch reads "1 Sketch selected", a body's "1 Body
    selected" (Fusion's "<n> <type>" with Autodesk's type names; the count's wording U94)."""
    start_sketch_on_xy(qtbot, canvas, session)
    finish_sketch(window, canvas, qtbot)
    browser = window.region("browser")
    click_row(qtbot, window, canvas, browser.sketch_item("Sketch1"))
    qtbot.waitUntil(lambda: drawn(window) > 20, timeout=1000)
    assert session.selection == ["sketch:Sketch1"]
    assert selection_label(window) == "1 Sketch selected", selection_label(window)
    click_row(qtbot, window, canvas, browser.body_items()[0])
    qtbot.waitUntil(lambda: selection_label(window) != "1 Sketch selected", timeout=1000)
    assert selection_label(window) == "1 Body selected" and drawn(window) > 20, selection_label(window)


def test_a_sketch_selection_reads_in_fusions_type_names(canvas, session, window, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(0, 0), (40, 0)], window=window)
    sketch = session.active_sketch
    click(qtbot, canvas, at(canvas, session, 20, 0))
    qtbot.waitUntil(lambda: drawn(window) > 20, timeout=1000)
    assert sketch.selection == ["L1"] and selection_label(window) == "1 Sketch Line selected", selection_label(window)
    click(qtbot, canvas, at(canvas, session, 40, 0), SHIFT)  # the line's end added: a point
    qtbot.waitUntil(lambda: len(sketch.selection) == 2, timeout=1000)
    assert selection_label(window) == "2 objects selected" and drawn(window) > 20, selection_label(window)


def test_look_at_says_what_it_looks_at_in_words(canvas, session, window, qtbot):
    session.run("view.iso")
    settle(qtbot, canvas)
    qtbot.mouseClick(canvas, RIGHT, pos=logical_point(canvas, *canvas.scene.project(*TOP)))  # press opens, a release in the dead zone keeps it
    menu = window.marking_menu
    assert isinstance(menu, MarkingMenu) and menu.isVisible() and session.selection == ["F:Box1:top"]
    qtbot.mouseClick(menu, LEFT, pos=menu.item_rect("se").center())  # Look At
    settle(qtbot, canvas)
    bar = window.statusBar()
    assert bar.currentMessage() == "Looking at the selected face", bar.currentMessage()
    ratio = bar.devicePixelRatioF()
    assert text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL), "the words are not drawn"


def grab(window, widget) -> QImage:
    """What the screen shows over ``widget``'s rectangle (device pixels), in its own window (the Parameters dialog's, F10)."""
    host = widget.window()
    screen = host.screen() or QGuiApplication.primaryScreen()
    top_left = widget.mapTo(host, QPoint(0, 0))
    image = screen.grabWindow(host.winId(), top_left.x(), top_left.y(), widget.width(), widget.height()).toImage()
    return image.convertToFormat(QImage.Format.Format_RGB888)


def text_columns(image: QImage, top: int, bottom: int, left: int, right: int, ratio: float, background: str) -> list[int]:
    """The device-pixel columns from ``left`` to ``right`` (logical) where the band ``top``..``bottom`` holds a pixel
    clearly off ``background``: the glyphs drawn there."""
    ref = QColor(background)
    found = []
    for x in range(round(left * ratio), min(image.width(), round(right * ratio))):
        for y in range(max(0, round(top * ratio)), min(image.height(), round(bottom * ratio))):
            c = image.pixelColor(x, y)
            if abs(c.red() - ref.red()) + abs(c.green() - ref.green()) + abs(c.blue() - ref.blue()) > 90:
                found.append(x)
                break
    return found


def test_the_s_lists_shortcut_stands_whole_beside_the_scroll_bar(canvas, session, window, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_S)
    search = window.command_search
    assert search is not None and search.isVisible(), "the S box did not open"
    qtbot.waitUntil(lambda: search.field.hasFocus(), timeout=3000)
    ids = [cid for cid, _enabled in search.rows()]
    assert "sketch.rectangle" in ids and len(ids) > 8, "the S list does not scroll inside a sketch"
    for _ in range(ids.index("sketch.rectangle") + 1):  # the highlight one row past 2-Point Rectangle: its row in view, unhighlighted
        QTest.keyClick(search.field, Qt.Key.Key_Down)
    QApplication.instance().processEvents()
    tree = search.tree
    assert tree.verticalScrollBar().isVisible(), "the list shows no scroll bar"
    rect = search.row_rect("sketch.rectangle")
    viewport = tree.viewport()
    assert rect is not None and viewport.rect().contains(rect.center()), "the 2-Point Rectangle row is not in view"
    shortcut = window.shortcuts.key_for("sketch.rectangle")
    assert shortcut == "R"
    ratio = viewport.devicePixelRatioF()
    edge = round(viewport.width() * ratio)
    glyphs: list[int] = []
    for _ in range(20):  # a grab compared for a change is polled (chunk 3's padlock lesson)
        image = grab(window, viewport)
        glyphs = text_columns(image, rect.top() + 1, rect.bottom(), rect.left() + rect.width() // 2, viewport.width(), ratio, theme.BG_PANEL)
        if glyphs:
            break
        qtbot.wait(50)
    whole = round(tree.fontMetrics().boundingRect(shortcut).width() * ratio)
    print(f"F7: the shortcut's columns {glyphs[:1]} to {glyphs[-1:]} in a list {edge} px wide; the whole letter {whole} px")
    assert glyphs, "the 2-Point Rectangle row shows no shortcut"
    assert glyphs[-1] < edge - 1, f"the shortcut runs to x {glyphs[-1]}, at the list's edge {edge}: cut by the scroll bar"
    assert glyphs[-1] - glyphs[0] + 1 >= whole - 2, f"the shortcut is {glyphs[-1] - glyphs[0] + 1} px wide on screen, the letter {whole} px: cut"
    search.close_search()


def test_a_files_saved_message_goes_when_a_new_document_opens(canvas, session, window, qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(file_commands, "SAVED_MESSAGE_MS", 60_000)  # its own 4 s timer cannot be what empties the bar here (the review's note)
    session.save(tmp_path / "f7.jjcad")  # the document has its file, so Ctrl+S saves without the Save As dialog
    bar = window.statusBar()
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    qtbot.waitUntil(lambda: bar.currentMessage() == "Saved f7.jjcad", timeout=3000)
    ratio = bar.devicePixelRatioF()
    room = bar.message_room()
    before = text_columns(grab(window, bar), 2, bar.height() - 2, 0, room, ratio, theme.BG_PANEL)
    assert before, "the save's message is not drawn"
    key(qtbot, window, Qt.Key.Key_N, CTRL)  # File > New
    settle(qtbot, canvas)
    assert session.document.path is None and not session.document.features, "Ctrl+N did not open a new document"
    words: list[int] = []
    for _ in range(20):
        words = text_columns(grab(window, bar), 2, bar.height() - 2, 0, room, ratio, theme.BG_PANEL)
        if not words:
            break
        qtbot.wait(50)
    assert not words and bar.currentMessage() == "", f"the new document's status bar still reads '{bar.currentMessage()}'"


def test_hovering_a_face_writes_no_raw_name_and_keeps_a_tools_prompt(canvas, session, window, qtbot):
    """F7's review, its blocker: a hover wrote the element's own name (F:Box1:top) into the status bar, over Create Sketch's
    prompt too. The highlight is the hover's feedback, as in Fusion; the bar is left as it was."""
    session.run("view.iso")
    settle(qtbot, canvas)
    bar = window.statusBar()
    ratio = bar.devicePixelRatioF()
    top = logical_point(canvas, *canvas.scene.project(*TOP))
    said, drawn_before = bar.currentMessage(), text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL)
    move_to(canvas, top)
    qtbot.waitUntil(lambda: canvas.hovered == "F:Box1:top", timeout=1000)
    settle(qtbot, canvas)
    assert bar.currentMessage() == said and "F:" not in bar.currentMessage(), f"a hover wrote '{bar.currentMessage()}' on the status bar"
    assert text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL) == drawn_before, "the hover changed the bar"
    move_to(canvas, QPoint(4, 4))
    session.invoke("sketch.create")  # Create Sketch: its prompt on the bar while a plane or a face is picked
    settle(qtbot, canvas)
    assert bar.currentMessage() == PLANE_PROMPT
    before = text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL)
    qtbot.wait(600)  # the camera turns to show the origin planes (P28's note in tools/handson/p2c6.py): read the face's point after it
    settle(qtbot, canvas)
    move_to(canvas, logical_point(canvas, *canvas.scene.project(40, 10, 5)))  # the box's +X side: the origin planes cover its top
    qtbot.waitUntil(lambda: (canvas.hovered or "").startswith("F:"), timeout=1000)
    settle(qtbot, canvas)
    assert bar.currentMessage() == PLANE_PROMPT, f"the hover replaced the prompt with '{bar.currentMessage()}'"
    assert text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL) == before
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_pointer_leaving_the_canvas_keeps_a_tools_prompt(canvas, session, window, qtbot):
    """F7's review, round 2, its major: the canvas's Leave still wrote "" on the bar when something was hovered, the pair
    of the hover's old write, so leaving the canvas for the Browser wiped Create Sketch's prompt while it waited."""
    session.run("view.iso")
    settle(qtbot, canvas)
    session.invoke("sketch.create")
    qtbot.wait(600)  # the camera turns to show the origin planes
    settle(qtbot, canvas)
    bar = window.statusBar()
    assert bar.currentMessage() == PLANE_PROMPT
    ratio = bar.devicePixelRatioF()
    before = text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL)
    side = logical_point(canvas, *canvas.scene.project(40, 10, 5))
    move_to(canvas, side)  # an event sent to the canvas: QTest.mouseMove would move the real pointer (invariant 4)
    qtbot.waitUntil(lambda: (canvas.hovered or "").startswith("F:"), timeout=1000)
    QApplication.sendEvent(canvas, QEvent(QEvent.Type.Leave))  # the pointer off the canvas, sent as move_to sends its moves
    qtbot.waitUntil(lambda: canvas.hovered is None, timeout=1000)
    settle(qtbot, canvas)
    assert bar.currentMessage() == PLANE_PROMPT, f"leaving the canvas left '{bar.currentMessage()}' on the bar"
    assert text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL) == before
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_layout_note_at_launch_stays_when_a_file_opens_at_launch(canvas, session, window, qtbot, tmp_path):
    """F7's review, its major: at launch the window shows a bad saved layout's note, then opens the file it was given
    (``app.build``); the document's change emptied the bar. The note is about the window, so it stays."""
    part = tmp_path / "part.jjcad"
    session.save(part)
    bad = tmp_path / "layout.json"
    bad.write_text("{not json", encoding="utf-8")
    assert window.enable_layout_persistence(bad) == [FALLBACK_MESSAGE]  # as app.build does, then
    open_path(session, str(part))
    settle(qtbot, canvas)
    bar = window.statusBar()
    assert session.document.path == str(part)
    assert bar.currentMessage() == FALLBACK_MESSAGE, f"the bar reads '{bar.currentMessage()}' after the launch's open"
    ratio = bar.devicePixelRatioF()
    assert text_columns(grab(window, bar), 2, bar.height() - 2, 0, bar.message_room(), ratio, theme.BG_PANEL), "the note is not drawn"
