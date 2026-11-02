"""The Phase 2 acceptance test (chunk 6 item X9; ROADMAP's Phase 2 hands-on check and pass criterion; PHASE2-PLAN's
chunk 6 "Automated tests" and hands-on step 1).

The bracket profile is drawn and fully dimensioned in the real window with QTest input, as a user would: an L outline
of six lines from the sketch origin (Line, L), two holes (Center Diameter Circle, C) and a slot (Center to Center
Slot), then every length set with the Sketch Dimension tool (D), its value typed into the box that opens on placement.
The pointer rests on the origin after the first click, as a hand does: the dwell adds the origin to the Line tool's
inference set, so the corner above it is tied upright to it and the outline keeps four degrees of freedom (the hands-on
script, ``tools/handson/p2c6.py``, draws and dimensions the same bracket by real input). No call writes the sketch and no test moves the real pointer (invariant 4). Verdicts: the status bar's label reads
"Sketch1: Fully constrained", the Browser row's icon changed to the padlock and the curves went from the sketch blue to
the neutral colour of determined geometry (screen grabs); and the solve time: the finished sketch solves (with its
diagnosis) in under 50 ms on a PC (ROADMAP's pass criterion), 250 ms on the shared runner (the solver cases' tiers),
the faster of two timings of the same solve kept (decision 168), the figures printed and appended to
``test-output/sketch_solve.txt``.

Sizes in millimetres, the origin at the outline's lower left corner: the outline 80 x 60 with a 20 mm foot and a 20 mm
upright; the holes 8 mm across at (45, 10) and (65, 10); the slot upright in the upright, its centres at (10, 32) and
(10, 48), 6 mm wide. The dimension texts go clear of the constraint badges (a badge is picked before a curve) and of
the navigation bar and the ViewCube on the hands-on script's 1366 x 768 screen.
"""

from __future__ import annotations

import copy
import math
import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.core.sketch.solve import solve_sketch
from tests.ui.conftest import OUTPUT_DIR
from tests.ui.sketch.conftest import (
    MIDDLE,
    at,
    click,
    coverage,
    drag,
    editor,
    grab_canvas,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    status_label,
)
from tests.ui.sketch.test_sketch_chunk2_feedback import icon_pixels, is_neutral
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text
from tests.ui.sketch.test_sketch_chunk4_shapes import create_button
from jjcad.plugins.sketch.tools import DWELL_MS

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_SOLVE_S = 0.250 if RUNNER else 0.050  # ROADMAP: a fully constrained sketch solves in under 50 ms (the solver cases' tiers)

OUTLINE = [(0, 0), (80, 0), (80, 20), (20, 20), (20, 60), (0, 60)]
HOLES = [(45, 10), (65, 10)]
HOLE_R = 4.0
SLOT = ((10, 32), (10, 48))
SLOT_R = 3.0
CENTRE = (40, 30)  # the middle of the outline, panned to the middle of the canvas
SPAN_MM = 110  # the canvas height shows this much, the outline and its dimensions with room around them
# D, then each length: (what, the clicks that pick, where the text goes, the value typed); p2c6.py has the same plan
PLAN = [
    ("L1", [(40, 0)], (25, -10), "80"),
    ("L2", [(80, 10)], (92, 5), "20"),
    ("L3", [(60, 20)], (65, 30), "60"),
    ("L4", [(20, 45)], (30, 50), "40"),
    ("hole 1", [(HOLES[0][0] - HOLE_R, HOLES[0][1])], (40, 32), "8"),
    ("hole 1 above the bottom", [HOLES[0], (25, 0)], (52, 4), "10"),
    ("hole 1 from the upright", [HOLES[0], (20, 30)], (32, 14), "25"),
    ("hole 2", [(HOLES[1][0] + HOLE_R, HOLES[1][1])], (88, 32), "8"),
    ("hole 2 above the bottom", [HOLES[1], (72, 0)], (74, 4), "10"),
    ("hole 2 from the right", [HOLES[1], (80, 15)], (74, 16), "15"),
    ("slot width", [(SLOT[1][0], SLOT[1][1] + SLOT_R)], (-8, 52), "3"),
    ("slot length", [(10, 40)], (-8, 40), "16"),
    ("slot from the upright", [SLOT[0], (20, 25)], (15, 25), "10"),
    ("slot above the foot", [SLOT[0], (35, 20)], (30, 26), "12"),
]


def frame_the_bracket(qtbot, canvas, session) -> None:
    """Zoom so ``SPAN_MM`` fills the canvas height and pan the outline's middle to the canvas middle with a
    middle-button drag."""
    px_per_mm = (at(canvas, session, 0, 100) - at(canvas, session, 0, 0)).manhattanLength() / 100
    canvas.scene.zoom((canvas.height() / SPAN_MM) / px_per_mm)
    settle(qtbot, canvas)
    middle = QPoint(canvas.width() // 2, canvas.height() // 2)
    drag(qtbot, canvas, at(canvas, session, *CENTRE), middle, steps=6, button=MIDDLE)
    assert (at(canvas, session, *CENTRE) - middle).manhattanLength() <= 4


def dimension(qtbot, window, canvas, session, picks, place, value: str) -> str:
    """With the Dimension tool running: click each pick, then the text's place; type the value into the box that opens
    there and press Enter. Returns the new dimension's ID."""
    before = set(editor(session).sketch.dimensions)
    for p in picks:
        click(qtbot, canvas, at(canvas, session, *p))
    target = at(canvas, session, *place)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)
    open_box(window)
    type_text(qtbot, value)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    (made,) = set(editor(session).sketch.dimensions) - before
    return made


def drawn_curves(session):
    """Each curve's drawn path as sketch-coordinate segments (lines whole, circles and arcs as chords)."""
    sketch = editor(session).sketch
    out = []
    for entity in sketch.entities.values():
        if entity.linetype == "construction":
            continue
        if entity.type == "line":
            out.append((entity.id, [(entity.start, entity.end)]))
        elif entity.type in ("circle", "arc"):
            a0, a1 = (0.0, 2 * math.pi) if entity.type == "circle" else (entity.start_angle, entity.end_angle)
            pts = [
                (entity.center[0] + entity.radius * math.cos(a0 + (a1 - a0) * i / 8), entity.center[1] + entity.radius * math.sin(a0 + (a1 - a0) * i / 8))
                for i in range(9)
            ]
            out.append((entity.id, list(zip(pts, pts[1:]))))
    return out


def colour_share(window, canvas, session, predicate) -> dict[str, float]:
    image, ratio = grab_canvas(window, canvas)
    shares = {}
    for eid, segments in drawn_curves(session):
        values = [coverage(image, ratio, at(canvas, session, *a), at(canvas, session, *b), predicate, samples=4) for a, b in segments]
        shares[eid] = sum(values) / len(values)
    return shares


def test_the_bracket_drawn_and_fully_dimensioned_in_the_window_reads_fully_constrained_with_the_padlock_in_under_50_ms(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    frame_the_bracket(qtbot, canvas, session)
    browser = window.region("browser")
    # the outline: L, the six corners clicked from the origin round and back to it, the pointer resting on the origin
    key(qtbot, window, Qt.Key.Key_L)
    for n, corner in enumerate([*OUTLINE, OUTLINE[0]]):
        click(qtbot, canvas, at(canvas, session, *corner))
        if n == 0:
            qtbot.wait(DWELL_MS + 300)  # the origin joins the inference set
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    ed = editor(session)
    # six lines joined, the first corner on the origin, five of them horizontal or vertical, and the corner above the
    # origin tied upright to it by the tracking line from the origin (the closing click takes the coincident only)
    assert ed.report.dof == 4 and ("vertical", ["origin", "L5.end"]) in [(c.type, c.refs) for c in ed.sketch.constraints.values()]
    # the holes: C, a centre and a point on the rim, twice
    key(qtbot, window, Qt.Key.Key_C)
    for x, y in HOLES:
        click(qtbot, canvas, at(canvas, session, x, y))
        click(qtbot, canvas, at(canvas, session, x + HOLE_R, y))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    # the slot: its two centres, then its width
    qtbot.mouseClick(create_button(window, "sketch.slot"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "slot.center_to_center"
    click(qtbot, canvas, at(canvas, session, *SLOT[0]))
    click(qtbot, canvas, at(canvas, session, *SLOT[1]))
    click(qtbot, canvas, at(canvas, session, SLOT[1][0] + SLOT_R, SLOT[1][1]))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, -30, -20))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    assert ed.report.dof == 14 and status_label(window) == "Sketch1: 14 degrees of freedom"  # 4 + 3 + 3 + 4 (the slot upright)
    free_icon = icon_pixels(window, browser, browser.sketch_item("Sketch1"))
    blue = colour_share(window, canvas, session, is_sketch_blue)
    assert min(blue.values()) >= 0.7, blue  # every curve is free, drawn in the sketch blue
    centreline = next(e.id for e in ed.sketch.entities.values() if e.type == "line" and e.linetype == "construction")
    key(qtbot, window, Qt.Key.Key_D)
    for n, (what, picks, place, value) in enumerate(PLAN, start=1):
        did = dimension(qtbot, window, canvas, session, picks, place, value)
        ed = editor(session)
        d = ed.sketch.dimensions[did]
        assert ed.report.dof == 14 - n and d.value == pytest.approx(float(value)), (
            f"{what}: {d.type} on {d.refs} = {d.value} left {ed.report.dof} degrees of freedom"
        )
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, -30, -20))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    # "Fully constrained", the padlock on the Browser row, every curve gone from the sketch blue to the neutral colour
    assert ed.report.fully_constrained and status_label(window) == "Sketch1: Fully constrained"
    locked_icon = icon_pixels(window, browser, browser.sketch_item("Sketch1"))
    assert locked_icon and locked_icon != free_icon  # the padlock replaced the quarter circle
    neutral, blue = colour_share(window, canvas, session, is_neutral), colour_share(window, canvas, session, is_sketch_blue)
    assert min(neutral.values()) >= 0.7 and max(blue.values()) <= 0.2, (neutral, blue)
    # the bracket the dimensions say, to a millionth of a millimetre
    sketch = ed.sketch
    corners = [sketch.entities[f"L{i}"].start for i in range(1, 7)]
    assert all(math.dist(c, want) <= 1e-6 for c, want in zip(corners, OUTLINE)), corners
    holes = sorted((e.center, e.radius) for e in sketch.entities.values() if e.type == "circle")
    assert all(math.dist(c, want) <= 1e-6 and r == pytest.approx(HOLE_R, abs=1e-6) for (c, r), want in zip(holes, HOLES)), holes
    line = sketch.entities[centreline]
    assert (
        min(math.dist(line.start, SLOT[0]), math.dist(line.end, SLOT[0])) <= 1e-6 and min(math.dist(line.start, SLOT[1]), math.dist(line.end, SLOT[1])) <= 1e-6
    )
    assert all(e.radius == pytest.approx(SLOT_R, abs=1e-6) for e in sketch.entities.values() if e.type == "arc")
    # the solve time: the finished sketch solved again with its diagnosis, twice, the faster kept (decision 168)
    reports = []
    for _ in range(2):
        work = copy.deepcopy(sketch)
        started = time.perf_counter()
        report = solve_sketch(work)
        reports.append((report, time.perf_counter() - started))
    assert all(r.status == "ok" and r.fully_constrained for r, _wall in reports)
    solve = min(r.seconds for r, _wall in reports)
    figure = (
        f"Phase 2 acceptance bracket ({len(sketch.entities)} entities, {len(sketch.constraints)} constraints, {len(sketch.dimensions)} dimensions): "
        f"solve {solve * 1000:.2f} ms, the faster of {', '.join(f'{r.seconds * 1000:.2f}' for r, _w in reports)} ms (probe {min(r.probe_seconds for r, _w in reports) * 1000:.2f} ms, "
        f"whole call {min(w for _r, w in reports) * 1000:.2f} ms); the window's last solve {ed.report.seconds * 1000:.2f} ms; "
        f"limit {MAX_SOLVE_S * 1000:.0f} ms ({'runner' if RUNNER else 'PC'} tier)"
    )
    print(figure)
    Path(OUTPUT_DIR).mkdir(exist_ok=True)
    with (Path(OUTPUT_DIR) / "sketch_solve.txt").open("a", encoding="utf-8") as handle:
        handle.write(figure + "\n")
    assert solve < MAX_SOLVE_S, figure
