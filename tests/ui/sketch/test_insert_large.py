"""Phase 2.5 item E28 on the real window: Insert SVG of a large drawing runs in a worker with its progress and Cancel.

A text drawn glyph by glyph (``test_import_work_counted.glyph_text``; 600 characters, 16,779 curves, under the
readers' floor until E28's last step switches their rule on and the SPEC's 10,000 reads) through the Insert SVG dialog by QTest clicks: the file
chosen (the file selection answered by a stub, as the other Insert tests do), the XY plane clicked, OK. OK runs the
insert as a job: the status bar's progress line and its Cancel button; the whole text inserted as one step. The window's
event loop is timed throughout by a timer that ticks every 20 ms, the longest wait between two ticks printed for each
phase (E28's display part will hold them). Cancel in the status bar during the insert leaves the design as it was.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QToolButton

from jjcad.plugins.sketch import insert_tools
from tests.ui.sketch.conftest import LEFT, click, settle
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs
from tests.ui.sketch.test_insert_svg import open_dialog
from tests.unit.sketch.test_import_work_counted import glyph_text

CHARACTERS = int(os.environ.get("E28_CHARACTERS", "600"))


class Ticks:
    """The event loop's waits: a timer every 20 ms, the longest gap between two of its ticks per phase."""

    def __init__(self) -> None:
        self.last = time.perf_counter()
        self.worst: dict[str, float] = {}
        self.phase = "start"
        self.timer = QTimer()
        self.timer.setInterval(20)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def tick(self) -> None:
        now = time.perf_counter()
        self.worst[self.phase] = max(self.worst.get(self.phase, 0.0), now - self.last)
        self.last = now

    def enter(self, phase: str) -> None:
        self.tick()
        self.phase = phase


@pytest.fixture
def large_text(tmp_path, monkeypatch):
    text, pieces = glyph_text(CHARACTERS)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    return path, pieces


def test_a_large_text_inserts_whole_by_its_worker_the_window_answering(window, canvas, session, qtbot, monkeypatch, large_text):
    path, pieces = large_text
    answer_file_dialogs(monkeypatch, Path(path))
    ticks = Ticks()
    ticks.enter("the file chosen and read")
    dialog = open_dialog(window, canvas, qtbot, "solid")
    ticks.enter("the plane clicked and the preview shown")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    settle(qtbot, canvas, 3)
    ticks.enter("OK")
    t = time.perf_counter()
    qtbot.mouseClick(dialog.ok, LEFT)
    ticks.enter("the job")
    cancel = window.findChild(QToolButton, f"status_button:{insert_tools.CANCEL_BUTTON}")
    assert cancel is not None and cancel.isVisible(), "OK on a large drawing shows no Cancel in the status bar"
    qtbot.waitUntil(lambda: window.statusBar().currentMessage().startswith(f"Inserting {path.name}: "), timeout=60_000)
    job = insert_tools._running[id(session)][0]
    qtbot.waitUntil(lambda: job.done, timeout=900_000)
    ticks.enter("the insert taken in and shown")
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=900_000)
    ticks.enter("after it")
    settle(qtbot, canvas, 5)
    took = time.perf_counter() - t
    ticks.timer.stop()
    print(
        f"\n{CHARACTERS:,} characters, {pieces:,} curves: inserted in {took:.1f} s; the event loop's longest wait: "
        + "; ".join(f"{k} {v * 1000:.0f} ms" for k, v in ticks.worst.items())
    )
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert len(sketch.params["entities"]) == pieces
    assert session.undo.labels() == (["Insert SVG"], [])


def test_cancel_in_the_status_bar_during_a_large_insert_leaves_the_design_as_it_was(window, canvas, session, qtbot, monkeypatch, large_text):
    path, _pieces = large_text
    answer_file_dialogs(monkeypatch, Path(path))
    before = ([f.serialize() for f in session.document.features], session.undo.labels())
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    cancel = window.findChild(QToolButton, f"status_button:{insert_tools.CANCEL_BUTTON}")
    assert cancel is not None and cancel.isVisible()
    assert session.execute("sketch.create", {"plane": "XZ"}).error.code == "command.held", "the design took an edit while the insert ran"
    qtbot.mouseClick(cancel, LEFT)
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=10_000)
    settle(qtbot, canvas, 3)
    assert window.statusBar().currentMessage() == f"Insert of {path.name} cancelled: the design is as it was."
    assert ([f.serialize() for f in session.document.features], session.undo.labels()) == before
    assert window.findChild(QToolButton, f"status_button:{insert_tools.CANCEL_BUTTON}") is None
