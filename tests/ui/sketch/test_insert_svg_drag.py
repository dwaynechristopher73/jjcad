"""Phase 2.5 item E15 on the real window: Insert SVG's preview follows a manipulator drag at 14 frames a second or
better on a traced drawing of 2,000 Beziers (the SPEC's E15; S138 note 8: 6.8 ms to re-transform and 71.0 ms for the
painter's polylines a move, about 14 frames a second and under it with both).

QTest presses and moves on the canvas (the X arrow dragged), never the real pointer; the file selection answered by a
stub. The verdict on the drawing is from a screen grab: the preview in the sketch blue has moved with the arrow.
"""

from __future__ import annotations

import time

import pytest
from PySide6.QtCore import QPoint

from tests.ui.sketch.conftest import LEFT, NONE, at, editor, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs
from tests.ui.sketch.test_insert_svg import blue_pixels, open_dialog
from tests.ui.test_benchmark import is_software_renderer

FRAMES_A_SECOND = 14.0  # the SPEC's figure for a hardware renderer
SOFTWARE_TIMES = 4.0  # the software renderer's tier (Mesa on the hosted runner), as Insert DXF's preview test takes it
COLUMNS, ROWS = 50, 40
MOVES = 8


def traced(path) -> None:
    """A drawing of 2,000 cubic Beziers, each a small S some 4 mm long, as a traced outline has them."""
    curves = []
    for i in range(COLUMNS * ROWS):
        x, y = 5.0 * (i % COLUMNS), 5.0 * (i // COLUMNS)
        curves.append(f"M{x} {y} C{x + 1.5} {y + 3} {x + 2.5} {y - 3} {x + 4} {y}")
    width, height = 5 * COLUMNS, 5 * ROWS
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 -5 {width} {height}"><path d="{" ".join(curves)}"/></svg>',
        encoding="utf-8",
    )


@pytest.mark.timing
def test_the_preview_of_two_thousand_beziers_follows_a_drag_at_fourteen_frames_a_second(window, canvas, session, qtbot, monkeypatch, tmp_path):
    """What could stall: every move of a drag builds the preview again and draws it. The faster of two drags of the
    same moves (decision 168), each judged by its mean move, the slowest single move printed."""
    path = tmp_path / "traced.svg"
    traced(path)
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: blue_pixels(window, canvas) > 2000, timeout=10000)
    assert len(dialog.drawing.entities) == COLUMNS * ROWS
    canvas.scene.zoom(0.8)  # room for the drawing to move in
    settle(qtbot, canvas, 3)
    tool = editor(session).tool
    drags: list[list[float]] = []
    for _ in range(2):
        tip = at(canvas, session, *dict(tool.handles())["x"])
        before = float(dialog.fields["x"].text())
        move_to(canvas, tip)
        qtbot.mousePress(canvas, LEFT, NONE, tip)
        moves = []
        for i in range(1, MOVES + 1):
            t0 = time.perf_counter()
            move_to(canvas, tip + QPoint(5 * i, 0), LEFT)  # the move: the field written, the preview built again
            settle(qtbot, canvas, 1)  # and drawn
            moves.append(time.perf_counter() - t0)
        qtbot.mouseRelease(canvas, LEFT, NONE, tip + QPoint(5 * MOVES, 0))
        settle(qtbot, canvas)
        assert float(dialog.fields["x"].text()) > before  # the arrow wrote X Distance: the drag was a drag
        drags.append(moves)
    assert blue_pixels(window, canvas) > 2000  # and the preview is still drawn where it was dragged to
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    limit = (SOFTWARE_TIMES if software else 1.0) / FRAMES_A_SECOND  # the two renderer tiers
    mean = min(sum(moves) / len(moves) for moves in drags)
    slowest = max(max(moves) for moves in drags)
    print(
        f"\nInsert SVG preview, 2000 Beziers: a drag's move {mean * 1000:.1f} ms ({1 / mean:.1f} frames a second), the faster of two drags of {MOVES} moves "
        f"(slowest single move {slowest * 1000:.1f} ms); limit {limit * 1000:.1f} ms ({1 / limit:.1f} frames a second)"
    )
    assert mean <= limit, f"a drag's move with the preview of 2000 Beziers took {mean * 1000:.0f} ms, {1 / mean:.1f} frames a second: under {1 / limit:.1f}"
