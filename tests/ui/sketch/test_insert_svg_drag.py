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

from tests.ui.sketch.conftest import LEFT, NONE, at, editor, grab_canvas, has_colour_near, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs, retype
from tests.ui.sketch.test_insert_svg import blue_pixels, is_preview_blue, open_dialog, tick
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
    assert blue_pixels(window, canvas) > 2000  # and the preview is still drawn
    ends = [polyline[0] for _entity, polyline in tool.display.shown[:COLUMNS]]  # the first row's curves, where the drags left them
    image, ratio = grab_canvas(window, canvas)
    drawn = sum(has_colour_near(image, ratio, at(canvas, session, x, y), is_preview_blue, radius=2) for x, y in ends)
    assert drawn >= 0.9 * len(ends), f"{drawn} of {len(ends)} curves of the first row are drawn where the drags put them"
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    limit = (SOFTWARE_TIMES if software else 1.0) / FRAMES_A_SECOND  # the two renderer tiers
    mean = min(sum(moves) / len(moves) for moves in drags)
    slowest = max(max(moves) for moves in drags)
    print(
        f"\nInsert SVG preview, 2000 Beziers: a drag's move {mean * 1000:.1f} ms ({1 / mean:.1f} frames a second), the faster of two drags of {MOVES} moves "
        f"(slowest single move {slowest * 1000:.1f} ms); limit {limit * 1000:.1f} ms ({1 / limit:.1f} frames a second)"
    )
    assert mean <= limit, f"a drag's move with the preview of 2000 Beziers took {mean * 1000:.0f} ms, {1 / mean:.1f} frames a second: under {1 / limit:.1f}"


def on_the_curves(window, canvas, session, places) -> float:
    """The share of ``places`` (sketch millimetres) that have the preview's blue within two pixels on the canvas."""
    image, ratio = grab_canvas(window, canvas)
    return sum(has_colour_near(image, ratio, at(canvas, session, x, y), is_preview_blue, radius=2) for x, y in places) / len(places)


def test_a_curve_s_preview_is_drawn_where_its_values_put_it_turned_flipped_and_scaled(window, canvas, session, qtbot, monkeypatch, tmp_path):
    """Item-check's finding: a placed drawing's curves are drawn through one transform made in the painter, and the
    flag the other Insert SVG tests place holds only lines, which do not go through it. A drawing of curves with no
    symmetry (a cubic, an arc, a small circle off to one side), judged on the canvas at the places the dialog's values
    put them, worked out in the test's own process from the map and not by the painter."""
    path = tmp_path / "curves.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="40mm" viewBox="0 0 80 40">'
        '<path d="M0 0 C10 30 30 -10 40 20"/><path d="M50 0 A20 20 0 0 1 70 20"/><circle cx="72" cy="6" r="4"/></svg>',
        encoding="utf-8",
    )
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.waitUntil(lambda: editor(session).tool is not None and len(editor(session).tool.display.shown) == 3, timeout=5000)
    canvas.scene.zoom(0.4)  # room for the drawing turned and half as large again
    settle(qtbot, canvas, 3)
    tool = editor(session).tool

    def places() -> list:
        return [p for _entity, polyline in tool.display.shown for p in polyline[::3]]

    assert len(tool.display.shown) == 3 and on_the_curves(window, canvas, session, places()) >= 0.95
    before = places()
    retype(qtbot, dialog.fields["angle"], "40")
    tick(qtbot, dialog.h_flip)
    retype(qtbot, dialog.fields["scale"], "1.5")
    retype(qtbot, dialog.fields["x"], "12")
    retype(qtbot, dialog.fields["y"], "-7")
    settle(qtbot, canvas, 3)
    canvas.scene.zoom(0.5)  # the typed Scale fitted the view to the drawing again (F26): clear of the canvas's edges, the ViewCube and the bar
    settle(qtbot, canvas, 3)
    after = places()
    assert max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(before, after)) > 20.0  # the values moved the places
    qtbot.waitUntil(lambda: on_the_curves(window, canvas, session, after) >= 0.95, timeout=3000)
    hub = tool.hub()
    wrong_hand = [(2 * hub[0] - x, y) for x, y in after]  # where a drawing mirrored the other way would lie
    assert on_the_curves(window, canvas, session, wrong_hand) <= 0.3
    assert on_the_curves(window, canvas, session, before) <= 0.3  # and nothing is left where it was
