"""A combo box's list in the UI tests: picked from once it is open, closed behind the pick, and named when it is not.

The full gate's open fault of 2026-11-13 (chunk 6b, S183): on a PC where Windows slides a list open ("Slide open
combo boxes"; Qt's roll effect, 150 ms) a QTest click on a combo box does not open its list at once. The old helpers
sent Down straight after the click: it landed on the closed box and changed its text, so no Enter followed, and the
list then opened behind the test and stayed open. An open pop-up takes the window's keys, so the test's Ctrl+Z 20 ms
later undid nothing. ``choose_in_list`` waits for the list both ways, ``key`` names an open pop-up instead of sending
a key that would do nothing, and the trace plugin (``tools/spikes/canvas_grab/trace_diag.py``, loaded by every
``gate.py full``) writes who held the keyboard when a test fails.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import CTRL, LEFT, key, settle
from tests.ui.sketch.test_insert_dxf import open_dialog, pick_mode

REPO = Path(__file__).resolve().parents[3]


def events_for(ms: int) -> None:
    """Events only, no nested event loop: as ``settle`` runs them between a test's steps."""
    end = time.perf_counter() + ms / 1000
    while time.perf_counter() < end:
        QApplication.processEvents()
        time.sleep(0.002)


def test_a_mode_picked_from_insert_dxfs_list_leaves_the_list_closed_behind_it(window, canvas, session, qtbot):
    settle(qtbot, canvas)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    pick_mode(qtbot, dialog, "One Sketch per Layer")
    events_for(400)  # a list the pick's press had only started to slide open (150 ms) would be open by now
    popup = QApplication.activePopupWidget()
    assert popup is None, f"a pop-up was left open behind the pick: {type(popup).__name__}"
    assert not dialog.mode.view().isVisible() and dialog.mode.currentText() == "One Sketch per Layer"


def test_a_key_sent_while_a_list_is_open_fails_at_once_naming_the_list(window, canvas, session, qtbot):
    settle(qtbot, canvas)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    view = dialog.mode.view()
    qtbot.mousePress(dialog.mode, LEFT)
    qtbot.waitUntil(lambda: view.isVisible() and QApplication.activePopupWidget() is not None, timeout=3000)
    with pytest.raises(AssertionError, match=r"A pop-up is open \(QFrame of QComboBox 'insert_dxf_mode'\).*the key Key_Z would do nothing"):
        key(qtbot, window, Qt.Key.Key_Z, CTRL)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: QApplication.activePopupWidget() is None, timeout=3000)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)  # the list closed: the key goes through


def test_a_failed_tests_trace_says_which_pop_up_was_open_and_whose_window_was_in_front(tmp_path):
    """A child pytest run under the trace plugin whose two tests fail: one with a combo box's list open (its block names
    the pop-up and its box, the focus, and Windows' foreground window), one whose canvas loses its hover (decision 373:
    its block has the moves over the canvas, the element hovered before each, and the pointer leaving)."""
    (tmp_path / "test_list_left_open.py").write_text(
        textwrap.dedent(
            """
            import pytest
            from PySide6.QtCore import QEvent, QPointF, Qt, Signal
            from PySide6.QtGui import QMouseEvent
            from PySide6.QtWidgets import QApplication, QComboBox, QWidget

            def test_fails_with_a_list_open(qtbot):
                box = QComboBox()
                box.setObjectName("the_box")
                box.addItems(["one", "two"])
                qtbot.addWidget(box)
                box.show()
                qtbot.waitExposed(box)
                box.activateWindow()
                box.showPopup()
                qtbot.waitUntil(lambda: box.view().isVisible(), timeout=3000)
                assert box.count() == 3, "failed on purpose"


            class Canvas(QWidget):
                frame_painted = Signal()

                def __init__(self):
                    super().__init__()
                    self.frame_count, self.hovered, self.scene = 0, None, None


            @pytest.fixture
            def canvas(qtbot):
                made = Canvas()
                made.resize(100, 100)
                made.setMouseTracking(True)
                qtbot.addWidget(made)
                return made


            def test_fails_when_the_hover_is_lost(canvas, qtbot):
                where = QPointF(12, 34)
                move = QMouseEvent(QEvent.Type.MouseMove, where, where, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
                QApplication.sendEvent(canvas, move)
                canvas.hovered = "F:Box1:top"
                QApplication.sendEvent(canvas, QEvent(QEvent.Type.Leave))
                assert False, "failed on purpose"
            """
        ),
        encoding="utf-8",
    )
    log = tmp_path / "trace.log"
    env = dict(os.environ, PYTHONPATH=str(REPO / "tools" / "spikes" / "canvas_grab"), TRACE_DIAG_LOG=str(log))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "-p",
            "trace_diag",
            f"--basetemp={tmp_path / 'bt'}",
            str(tmp_path / "test_list_left_open.py"),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1 and "failed on purpose" in output, output
    trace = log.read_text(encoding="utf-8")
    print(f"\n{trace}")
    assert "at the failure: pop-up QFrame '' of QComboBox 'the_box'; focus QListView" in trace, trace
    assert "MouseMove at (12, 34) (hovered None)" in trace and "Leave (hovered 'F:Box1:top')" in trace, trace
    if sys.platform == "win32":
        assert "Windows' foreground window" in trace, trace
