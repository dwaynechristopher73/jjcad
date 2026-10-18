"""Redisplay cost of the active sketch, limits set from the chunk 1 spike
(STATUS.md): rebuilding and redisplaying a 400-edge sketch under 15 ms of
CPU on a hardware renderer (measured 3 ms on the RTX 3060 Ti) and under
60 ms on a software one (the display call runs on the shared runner's CPU
through llvmpipe: measured 19.6, 20.3 and 21.7 ms in three Actions runs
that a fixed 15 ms limit turned red), and a painted frame with it under
60 ms on a hardware renderer, 400 ms on a software one. Every limit here
has the benchmark's two tiers: a fixed wall-clock limit on a shared runner
is not a valid test. The figure is printed every run and appended to
``test-output/sketch_redisplay.txt``."""

from __future__ import annotations

import statistics
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from jjcad.plugins.sketch.controller import controller
from tests.ui.conftest import OUTPUT_DIR
from tests.ui.sketch.conftest import editor, settle, start_sketch_on_xy
from tests.ui.test_benchmark import is_software_renderer

MAX_BUILD_HARDWARE_S = 0.015
MAX_BUILD_SOFTWARE_S = 0.060
MAX_FRAME_HARDWARE_S = 0.060
MAX_FRAME_SOFTWARE_S = 0.400
EDGES = (50, 400)


def _zigzag(sketch, n: int) -> None:
    for i in range(n):
        sketch.add_line((-60 + i * 0.3, (i % 2) * 10.0 - 5), (-60 + (i + 1) * 0.3, ((i + 1) % 2) * 10.0 - 5))


def test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    ed = editor(session)
    ctl = controller(session)
    app = QApplication.instance()
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    lines = []
    for n in EDGES:
        ed.sketch = ed.sketch.copy()
        for eid in list(ed.sketch.entities):
            ed.sketch.remove_entity(eid)
        _zigzag(ed.sketch, n)
        ed.commit("Zigzag")
        assert len(ed.sketch.entities) == n
        builds, frames = [], []
        for _ in range(15):
            t0 = time.perf_counter()
            ctl.show_active_sketch()
            t1 = time.perf_counter()
            target = canvas.frame_count + 1
            canvas.update()
            app.processEvents()
            qtbot.waitUntil(lambda: canvas.frame_count >= target, timeout=5000)
            t2 = time.perf_counter()
            builds.append(t1 - t0)
            frames.append(t2 - t0)
        build, frame = statistics.median(builds), statistics.median(frames)
        line = f"{n} edges: build+redisplay {build * 1000:.2f} ms, frame {frame * 1000:.2f} ms (worst {max(frames) * 1000:.1f} ms), renderer {canvas.renderer_info().get('renderer', '?')}"
        print(line)
        lines.append(line)
        assert build <= (MAX_BUILD_SOFTWARE_S if software else MAX_BUILD_HARDWARE_S), line
        assert frame <= (MAX_FRAME_SOFTWARE_S if software else MAX_FRAME_HARDWARE_S), line
    OUTPUT_DIR.mkdir(exist_ok=True)
    with (Path(OUTPUT_DIR) / "sketch_redisplay.txt").open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    settle(qtbot, canvas)
