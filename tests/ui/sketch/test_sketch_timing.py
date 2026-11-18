"""Redisplay cost of the active sketch, limits set from the chunk 1 spike
(docs/status/phase-2-chunk-1.md): rebuilding and redisplaying a 400-edge sketch under 15 ms of
CPU on a hardware renderer (measured 3 ms on the RTX 3060 Ti) and under
60 ms on a software one (the display call runs on the shared runner's CPU
through llvmpipe: measured 19.6, 20.3 and 21.7 ms in three Actions runs
that a fixed 15 ms limit turned red), and a painted frame with it under
60 ms on a hardware renderer, 400 ms on a software one. Every limit here
has the benchmark's two tiers: a fixed wall-clock limit on a shared runner
is not a valid test. The figure is printed every run and appended to
``test-output/sketch_redisplay.txt``. The redisplay is timed in two passes and
the better kept (KB B7): run 411 failed the 400-edge build at 60.99 ms against
60 on a commit that changed no code (its frame 85 ms), a slow runner, while a
stall in the code path shows in both passes."""

from __future__ import annotations

import statistics
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from jjcad.plugins.sketch.controller import controller
from tests.ui.conftest import OUTPUT_DIR
from tests.ui.sketch.conftest import editor, settle, start_sketch_on_xy, typed, typed_dimension, typed_line
from tests.ui.test_benchmark import is_software_renderer

MAX_BUILD_HARDWARE_S = 0.015
MAX_BUILD_SOFTWARE_S = 0.060
MAX_FRAME_HARDWARE_S = 0.060
MAX_FRAME_SOFTWARE_S = 0.400
EDGES = (50, 400)
PASSES = 2  # each count timed twice, the better pass kept (KB B7, as the benchmark since run 185; run 411's runner ran slow)


def _zigzag(session, n: int, dimensioned: bool = False) -> None:
    """The sketch's geometry taken away and ``n`` lines of a zigzag drawn in its place, each a typed step (each line's
    length dimensioned at its measured value with ``dimensioned``); the time it takes is printed."""
    t0 = time.perf_counter()
    if editor(session).sketch.entities:
        typed(session, "edit.delete", {"items": sorted(editor(session).sketch.entities)})
    for i in range(n):
        line = typed_line(session, (-60 + i * 0.3, (i % 2) * 10.0 - 5), (-60 + (i + 1) * 0.3, ((i + 1) % 2) * 10.0 - 5))
        if dimensioned:
            typed_dimension(session, "distance", [f"{line}.start", f"{line}.end"])
    print(f"{n} zigzag lines{' and their dimensions' if dimensioned else ''} drawn by typed steps in {time.perf_counter() - t0:.1f} s")


def test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    ed = editor(session)
    ctl = controller(session)
    app = QApplication.instance()
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    lines = []
    for n in EDGES:
        _zigzag(session, n)
        ed = editor(session)
        assert len(ed.sketch.entities) == n
        passes = []
        for _ in range(PASSES):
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
            passes.append((statistics.median(builds), statistics.median(frames), max(frames)))
        build, frame = min(p[0] for p in passes), min(p[1] for p in passes)  # a slow code path is slow in both passes
        line = (
            f"{n} edges: build+redisplay {build * 1000:.2f} ms, frame {frame * 1000:.2f} ms (worst {max(p[2] for p in passes) * 1000:.1f} ms), "
            f"the better of {PASSES} passes (medians {', '.join(f'{p[0] * 1000:.2f}' for p in passes)} ms), renderer {canvas.renderer_info().get('renderer', '?')}"
        )
        print(line)
        lines.append(line)
        assert build <= (MAX_BUILD_SOFTWARE_S if software else MAX_BUILD_HARDWARE_S), line
        assert frame <= (MAX_FRAME_SOFTWARE_S if software else MAX_FRAME_HARDWARE_S), line
    OUTPUT_DIR.mkdir(exist_ok=True)
    with (Path(OUTPUT_DIR) / "sketch_redisplay.txt").open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    settle(qtbot, canvas)


# -- chunk 3: dimension paint (the spike in docs/status/phase-2-chunk-3.md: 1.1 ms of paint for 50 labels, 7.5 ms for 400 on the
# RTX 3060 Ti; whole frame 33.5 ms, the overlay's second composite per 3D frame). Limits with the two tiers:
# the overlay's dimension paint for 400 labels under 40 ms on a GPU, 160 ms on a software renderer; a frame with
# 50 dimensions on screen within the chunk 1 frame limits above (60 ms and 400 ms).
MAX_DIMENSION_PAINT_HARDWARE_S = 0.040
MAX_DIMENSION_PAINT_SOFTWARE_S = 0.160
DIMENSION_COUNTS = (50, 400)


def test_painting_dimensions_per_frame_stays_within_the_spike_limits(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    ed = editor(session)
    app = QApplication.instance()
    painter = window.canvas_overlay.painter("sketch")
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    lines = []
    for n in DIMENSION_COUNTS:
        _zigzag(session, n, dimensioned=True)
        ed = editor(session)
        assert len(ed.sketch.dimensions) == n
        passes = []
        for _ in range(PASSES):  # the same 15 frames twice, the better pass's medians judged (decision 168)
            paints, frames = [], []
            for _ in range(15):
                t0 = time.perf_counter()
                target = canvas.frame_count + 1
                canvas.update()
                app.processEvents()
                qtbot.waitUntil(lambda: canvas.frame_count >= target, timeout=5000)
                app.processEvents()  # the overlay repaints after the frame
                frames.append(time.perf_counter() - t0)
                paints.append(painter.last_dimension_paint_s)
            assert len(painter.dimension_boxes) == n  # every label was laid out and drawn
            passes.append((statistics.median(paints), statistics.median(frames), max(paints), max(frames)))
        paint, frame = min(p[0] for p in passes), min(p[1] for p in passes)
        line = (
            f"{n} dimensions: overlay paint {paint * 1000:.2f} ms (worst {max(p[2] for p in passes) * 1000:.1f} ms), frame {frame * 1000:.2f} ms "
            f"(worst {max(p[3] for p in passes) * 1000:.1f} ms), the better of {PASSES} passes, renderer {canvas.renderer_info().get('renderer', '?')}"
        )
        print(line)
        lines.append(line)
        if n == 400:
            assert paint <= (MAX_DIMENSION_PAINT_SOFTWARE_S if software else MAX_DIMENSION_PAINT_HARDWARE_S), line
        if n == 50:
            assert frame <= (MAX_FRAME_SOFTWARE_S if software else MAX_FRAME_HARDWARE_S), line
    OUTPUT_DIR.mkdir(exist_ok=True)
    with (Path(OUTPUT_DIR) / "sketch_dimension_paint.txt").open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    settle(qtbot, canvas)
