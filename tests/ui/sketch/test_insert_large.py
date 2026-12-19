"""Phase 2.5 item E28 on the real window: Insert SVG of a large drawing runs in a worker with its progress and Cancel.

A text drawn glyph by glyph (``test_import_work_counted.glyph_text``) through the Insert SVG dialog by QTest clicks: the
file chosen (the file selection answered by a stub, as the other Insert tests do), the XY plane clicked, the file read by
its worker and shown, OK. OK runs the insert as a job: the status bar's progress line and its Cancel button; the whole
text inserted as one step. The window's event loop is timed throughout by a timer that ticks every 20 ms: the longest
wait between two ticks in each phase is printed and held to ``WAIT_S``. Cancel in the status bar during the insert leaves
the design as it was.

The SPEC's text of 10,000 characters (279,649 curves, some three minutes and 6.5 GB of this process's memory, 5.8 GB of its
worker's) runs where the PC has the memory: the hosted runner's is half this PC's, so there the text is 2,000 characters
(``E28_CHARACTERS`` sets another)."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QToolButton

from jjcad.core.sketch import shown
from jjcad.plugins.sketch import insert_tools
from tests.ui.sketch.conftest import LEFT, click, settle
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs
from tests.ui.sketch.test_insert_svg import open_dialog
from tests.ui.test_benchmark import is_software_renderer
from tests.unit.sketch.test_import_work_counted import glyph_text

FEW = 600  # 16,779 curves: some ten seconds
WHOLE = int(os.environ.get("E28_CHARACTERS", "2000" if os.environ.get("GITHUB_ACTIONS") else "10000"))
# The longest the window may stand at any moment of it, of the few characters and of the many. Measured here: 0.12 s at 600
# characters (0.55 s with the inserted text shown by its shapes, 0.8 s with the preview on the window's thread) and 0.42 s
# at 10,000, the first frame that draws the inserted text (the whole insert, two minutes, on the window's thread).
WAIT_S = {FEW: 0.35, WHOLE: 0.75}
SOFTWARE_TIMES = 4.0  # a renderer with no card draws the frames on the processor the job's thread runs on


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


def large_text(tmp_path, characters: int) -> tuple[Path, int]:
    text, pieces = glyph_text(characters)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    return path, pieces


def previewed(window, canvas, qtbot, path, ticks: Ticks | None = None):
    """The dialog with the large text read by its worker and shown on XY."""
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    if ticks is not None:
        ticks.enter("the plane clicked")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    if ticks is not None:
        ticks.enter("the file read")
    qtbot.waitUntil(lambda: dialog.message.text().startswith(f"Reading {path.name}: ") or dialog.tool is not None, timeout=60_000)
    qtbot.waitUntil(lambda: dialog.tool is not None, timeout=300_000)
    if ticks is not None:
        ticks.enter("the preview shown")
    settle(qtbot, canvas, 3)
    return dialog


@pytest.mark.timing
@pytest.mark.parametrize("characters", [FEW, WHOLE])
def test_a_large_text_inserts_whole_by_its_worker_the_window_answering(window, canvas, session, qtbot, monkeypatch, tmp_path, characters):
    path, pieces = large_text(tmp_path, characters)
    answer_file_dialogs(monkeypatch, path)
    ticks = Ticks()
    ticks.enter("the file chosen")
    began = time.perf_counter()
    dialog = previewed(window, canvas, qtbot, path, ticks)
    read = time.perf_counter() - began
    ticks.enter("OK")
    began = time.perf_counter()
    qtbot.mouseClick(dialog.ok, LEFT)
    ticks.enter("the job")
    cancel = window.findChild(QToolButton, f"status_button:{insert_tools.CANCEL_BUTTON}")
    assert cancel is not None and cancel.isVisible(), "OK on a large drawing shows no Cancel in the status bar"
    qtbot.waitUntil(lambda: window.statusBar().currentMessage().startswith(f"Inserting {path.name}: "), timeout=60_000)
    job = insert_tools._running[id(session)][0]
    qtbot.waitUntil(lambda: job.done, timeout=1_500_000)
    ticks.enter("the insert taken in and shown")
    qtbot.waitUntil(lambda: not insert_tools.insert_running(session), timeout=60_000)
    settle(qtbot, canvas, 5)
    took = time.perf_counter() - began
    ticks.enter("after it")
    ticks.timer.stop()
    print(
        f"\n{characters:,} characters, {pieces:,} curves: read and shown in {read:.1f} s, inserted in {took:.1f} s; the event loop's longest wait: "
        + "; ".join(f"{k} {v * 1000:.0f} ms" for k, v in ticks.worst.items())
    )
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert len(sketch.params["entities"]) == pieces
    assert session.undo.labels() == (["Insert SVG"], [])
    assert canvas.scene.sketch_styles("Sketch1") == ["fixed"] and canvas.scene.sketch_fills("Sketch1") == ["plain"]
    assert session.document.sketches["Sketch1"].shown is not None and pieces >= shown.LARGE_SKETCH
    limit = WAIT_S[characters] * (SOFTWARE_TIMES if is_software_renderer(canvas.renderer_info().get("renderer", "")) else 1.0)
    slow = {phase: round(wait, 2) for phase, wait in ticks.worst.items() if wait > limit}
    assert not slow, f"the window stood more than {limit:g} s: {slow}"
    session.invoke("file.new", {}, asked=True)  # the replay of this test's record then begins at the new design: it would insert the text again, at once


def test_cancel_in_the_status_bar_during_a_large_insert_leaves_the_design_as_it_was(window, canvas, session, qtbot, monkeypatch, tmp_path):
    path, _pieces = large_text(tmp_path, FEW)
    answer_file_dialogs(monkeypatch, path)
    before = ([f.serialize() for f in session.document.features], session.undo.labels())
    dialog = previewed(window, canvas, qtbot, path)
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
