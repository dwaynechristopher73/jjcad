"""Phase 2.5 item E28 (S354): with a window open, Python's cyclic collector runs on the window's thread alone.

The fault behind it: a drawing read on its own thread, or a job's runner, crossed the collector's count, and the
collection there destroyed the Qt objects an earlier window had left in a cycle; the window's next event crashed the
process (``Windows fatal exception: access violation`` in ``processEvents``).
"""

from __future__ import annotations

import gc
import threading
import weakref

from PySide6.QtCore import QTimer

from jjcad.core.sketch.svg import read_svg
from tests.unit.sketch.test_import_work_counted import glyph_text


class Left:
    """What a closed dialog leaves: a running Qt timer, held by an object only a cycle of its own holds."""

    def __init__(self) -> None:
        self.me = self
        self.timer = QTimer()
        self.timer.setInterval(5)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def tick(self) -> None:
        pass


def test_every_collection_with_a_window_open_is_on_its_thread(window, qtbot, tmp_path):
    text, pieces = glyph_text(100)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    threads: list[str] = []

    def note(phase: str, _info: dict) -> None:
        if phase == "start":
            threads.append(threading.current_thread().name)

    def work() -> None:  # an add-on's thread, making objects the collector counts
        kept = [[n] for n in range(50_000)]
        assert len(kept) == 50_000

    gc.callbacks.append(note)
    try:
        assert len(read_svg(str(path)).entities) == pieces
        worker = threading.Thread(target=work, name="an add-on's")
        worker.start()
        qtbot.waitUntil(lambda: not worker.is_alive(), timeout=10_000)
        assert set(threads) <= {threading.main_thread().name}, f"collections on {sorted(set(threads))}"
        left = weakref.ref(Left())
        assert left() is not None, "a cycle holds it until it is collected"
        kept = [[n] for n in range(5_000)]  # past the collector's count, so the next look collects the newest objects
        qtbot.waitUntil(lambda: left() is None, timeout=10_000)
        assert len(kept) == 5_000
    finally:
        gc.callbacks.remove(note)
    assert set(threads) == {threading.main_thread().name}
