"""Item F5 (decision 205): a step that takes a selected face, body or sketch away takes it out of the selection, and the
status bar's label with it. A real click picks, a real Ctrl+Z undoes, the label is judged on the screen's pixels. No tool
makes a body yet, so the box comes through the API an add-on would use; the sketch is made by real input.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from tests.ui.conftest import add_box, logical_point
from tests.ui.sketch.conftest import LEFT, click, key, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_toolbar_row_height import finish_sketch

CTRL = Qt.KeyboardModifier.ControlModifier
TOP = (20, 10, 10)  # the top face's centre of a 40 x 20 x 10 box


@pytest.fixture(autouse=True)
def empty(canvas, session, qtbot):
    """This folder's session opens on the sample; every test here starts from nothing."""
    session.new_document()
    settle(qtbot, canvas)


def drawn(window) -> int:
    """The label's text on the screen, in light pixels; no width, no text."""
    label = window.findChild(QLabel, "status:selection")
    return lit(grab(window, label)) if label.isVisible() and label.width() > 0 else 0


def pick_top(qtbot, window, canvas, session) -> None:
    session.run("view.iso")
    settle(qtbot, canvas)
    click(qtbot, canvas, logical_point(canvas, *canvas.scene.project(*TOP)))
    qtbot.waitUntil(lambda: drawn(window) > 20, timeout=1000)


def click_row(qtbot, window, canvas, item) -> None:
    browser = window.region("browser")
    qtbot.mouseClick(browser.tree.viewport(), LEFT, pos=browser.tree.visualItemRect(item).center())
    settle(qtbot, canvas)


def test_an_undo_that_takes_the_selected_face_away_takes_its_label(window, canvas, session, qtbot):
    add_box(session)
    pick_top(qtbot, window, canvas, session)
    assert session.selection == ["F:Box1:top"]
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    assert not session.document.bodies
    qtbot.waitUntil(lambda: drawn(window) == 0, timeout=1000)
    assert session.selection == []


def test_an_undo_that_takes_the_selected_body_away_takes_its_label(window, canvas, session, qtbot):
    add_box(session)
    settle(qtbot, canvas)
    click_row(qtbot, window, canvas, window.region("browser").body_items()[0])
    qtbot.waitUntil(lambda: drawn(window) > 20, timeout=1000)
    assert session.selection == ["Body1"]
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    assert not session.document.bodies
    qtbot.waitUntil(lambda: drawn(window) == 0, timeout=1000)
    assert session.selection == []


def test_an_undo_that_takes_the_selected_sketch_away_takes_its_label(window, canvas, session, qtbot):
    """The one such step a user can make today: the row of a sketch just created, then Ctrl+Z."""
    start_sketch_on_xy(qtbot, canvas, session)
    finish_sketch(window, canvas, qtbot)
    browser = window.region("browser")
    click_row(qtbot, window, canvas, browser.sketch_item("Sketch1"))
    qtbot.waitUntil(lambda: drawn(window) > 20, timeout=1000)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    assert browser.sketch_item("Sketch1") is None
    qtbot.waitUntil(lambda: drawn(window) == 0, timeout=1000)
    assert session.selection == []


def test_an_undo_that_leaves_the_selected_face_keeps_it_and_its_label(window, canvas, session, qtbot):
    add_box(session)
    add_box(session, name="Box2", size=(10, 10, 5))  # inside the first: the top face is still the first's
    pick_top(qtbot, window, canvas, session)
    assert session.selection == ["F:Box1:top"]
    before = drawn(window)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert len(session.document.bodies) == 1
    assert session.selection == ["F:Box1:top"] and canvas.scene.selected_ids() == ["F:Box1:top"]
    assert drawn(window) == before
