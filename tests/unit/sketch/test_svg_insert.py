"""Insert SVG's placement, headless (Phase 2 chunk 6 item X7; [A6] [A7]; Confirm rows DX15, DX19 and DX21).

``centred_map`` puts the drawing's bounding-box centre on the sketch origin and then flips, scales, turns and moves it
as the dialog says, with Autodesk's signs: X Distance positive to the right, Y Distance positive below the origin, Z
Angle positive clockwise. ``drawing_box`` is exact for every curve the SVG reader makes; ``composed`` chains two maps;
``UndoStack.withdraw`` takes back the sketch a cancelled insert made on a picked plane, with no redo.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from jjcad.core.commands import Command, UndoStack
from jjcad.core.sketch.imported import ImportedDrawing, centred_map, drawing_box, entity_points, place
from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Line, Sketch, SketchError
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.transform import Similarity, composed

DATA = Path(__file__).resolve().parents[2] / "data"
FLAG = DATA / "insert_flag.svg"  # a 40 x 20 mm rectangle, a 10 mm diagonal from its top left corner, a text


def flag_lines(sim: Similarity) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """The flag inserted by ``sim``: each line's ends, rounded, in the file's order (the rectangle's four sides, the
    diagonal)."""
    drawing = read_svg(FLAG)
    sketch = Sketch()
    made = place(sketch, drawing, sim)
    out = []
    for eid in made:
        e = sketch.entities[eid]
        out.append((tuple(round(c, 9) + 0.0 for c in e.start), tuple(round(c, 9) + 0.0 for c in e.end)))
    return out


def flag_map(**values) -> Similarity:
    box = drawing_box(read_svg(FLAG))
    assert box is not None
    return centred_map(box, **values)


def test_the_flag_is_centred_on_the_sketch_origin():
    drawing = read_svg(FLAG)
    assert drawing_box(drawing) == pytest.approx((0.0, -20.0, 40.0, 0.0))  # the file's Y runs down: the sketch's is flipped
    assert drawing.skipped["text"] == 1
    lines = flag_lines(flag_map())
    assert lines[0] == ((-20.0, 10.0), (20.0, 10.0))  # the top side, centred ([A6]: "centered on the sketch origin")
    assert lines[-1] == ((-20.0, 10.0), (-10.0, 0.0))  # the diagonal from the top left corner


def test_x_distance_moves_right_and_y_distance_moves_below_the_origin():
    lines = flag_lines(flag_map(dx=10.0, dy=5.0))
    assert lines[-1] == ((-10.0, 5.0), (0.0, -5.0))  # 10 right; 5 down ("Positive values move geometry below the origin")


def test_z_angle_turns_clockwise_about_the_geometry_s_centre():
    lines = flag_lines(flag_map(z_angle=math.radians(90.0)))
    assert lines[-1] == ((10.0, 20.0), (0.0, 10.0))  # (x, y) to (y, -x): a quarter turn clockwise
    moved = flag_lines(flag_map(dx=10.0, dy=5.0, z_angle=math.radians(90.0)))
    assert moved[-1] == ((20.0, 15.0), (10.0, 5.0))  # turned about the centre, then moved: the centre lands at (10, -5)


def test_the_flips_mirror_about_the_bounding_box_centre():
    assert flag_lines(flag_map(h_flip=True))[-1] == ((20.0, 10.0), (10.0, 0.0))  # left to right: the mark at the top right
    assert flag_lines(flag_map(v_flip=True))[-1] == ((-20.0, -10.0), (-10.0, 0.0))  # top to bottom: the bottom left
    assert flag_lines(flag_map(h_flip=True, v_flip=True))[-1] == ((20.0, -10.0), (10.0, 0.0))
    # an off-centre drawing flips about its own box, not the file's origin
    drawing = ImportedDrawing("off.svg")
    drawing.add(Line("L1", start=(100.0, 50.0), end=(110.0, 50.0)), "0")
    drawing.add(Line("L2", start=(100.0, 50.0), end=(100.0, 54.0)), "0")
    sketch = Sketch()
    made = place(sketch, drawing, centred_map(drawing_box(drawing), h_flip=True))
    assert sketch.entities[made[0]].start == pytest.approx((5.0, -2.0)) and sketch.entities[made[0]].end == pytest.approx((-5.0, -2.0))


def test_scale_applies_once_about_the_centre_and_must_be_more_than_zero():
    lines = flag_lines(flag_map(scale=2.0, dx=3.0))
    assert lines[0] == ((-37.0, 20.0), (43.0, 20.0))  # 80 mm wide, centred on (3, 0)
    with pytest.raises(SketchError, match="more than zero"):
        flag_map(scale=0.0)


def test_drawing_box_is_exact_for_every_curve_the_svg_reader_makes():
    rng = random.Random(7)
    curves = [
        Arc("A1", center=(3.0, -2.0), radius=5.0, start_angle=0.3, end_angle=2.9),
        Arc("A2", center=(0.0, 0.0), radius=2.0, start_angle=2.5, end_angle=2.5 + 4.0),  # across the half turn
        Arc("A3", center=(3.0, -2.0), radius=5.0, start_angle=2.9, end_angle=0.3),  # drawn clockwise: a negative sweep (note 6)
        Circle("C1", center=(1.0, 1.0), radius=4.0),
        Ellipse("E1", center=(0.0, 0.0), major=6.0, minor=2.0, angle=0.7),
        EllipseArc("EA1", center=(2.0, 1.0), major=6.0, minor=2.0, angle=-0.4, start_param=0.2, end_param=2.6),
        BSpline("B1", poles=[(0.0, 0.0), (4.0, 9.0), (8.0, -6.0), (12.0, 0.0)], knots=[0.0, 1.0], mults=[4, 4], degree=3),
        BSpline("B2", poles=[(0.0, 0.0), (5.0, 8.0), (10.0, 0.0)], knots=[0.0, 1.0], mults=[3, 3], degree=2),
    ]
    for k in range(20):
        poles = [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(4)]
        curves.append(BSpline(f"R{k}", poles=poles, knots=[0.0, 1.0], mults=[4, 4], degree=3))
    for curve in curves:
        points = entity_points(curve)
        box = (min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points))
        dense = _dense(curve)
        assert all(box[0] - 1e-9 <= x <= box[2] + 1e-9 and box[1] - 1e-9 <= y <= box[3] + 1e-9 for x, y in dense), curve.id  # nothing outside
        reach = (min(p[0] for p in dense), min(p[1] for p in dense), max(p[0] for p in dense), max(p[1] for p in dense))
        assert box == pytest.approx(reach, abs=1e-5), curve.id  # and the box no larger than the curve


def _dense(curve) -> list[tuple[float, float]]:
    """4,001 points along the curve, from its own formula."""
    out = []
    for k in range(4001):
        u = k / 4000
        if isinstance(curve, (Arc, EllipseArc)):
            t0, t1 = (curve.start_angle, curve.end_angle) if isinstance(curve, Arc) else (curve.start_param, curve.end_param)
            t = t0 + u * (t1 - t0)
        else:
            t = u * 2 * math.pi
        if isinstance(curve, (Arc, Circle)):
            out.append((curve.center[0] + curve.radius * math.cos(t), curve.center[1] + curve.radius * math.sin(t)))
        elif isinstance(curve, (Ellipse, EllipseArc)):
            c, s = math.cos(curve.angle), math.sin(curve.angle)
            a, b = curve.major * math.cos(t), curve.minor * math.sin(t)
            out.append((curve.center[0] + a * c - b * s, curve.center[1] + a * s + b * c))
        else:
            pts = list(curve.poles)
            for _k in range(len(pts) - 1):
                pts = [((1 - u) * p[0] + u * q[0], (1 - u) * p[1] + u * q[1]) for p, q in zip(pts, pts[1:])]
            out.append(pts[0])
    return out


def test_composed_applies_the_inner_map_then_the_outer():
    rng = random.Random(11)
    for _ in range(50):
        a = Similarity(rng.uniform(0.2, 3), rng.uniform(-4, 4), rng.random() < 0.5, (rng.uniform(-9, 9), rng.uniform(-9, 9)))
        b = Similarity(rng.uniform(0.2, 3), rng.uniform(-4, 4), rng.random() < 0.5, (rng.uniform(-9, 9), rng.uniform(-9, 9)))
        p = (rng.uniform(-9, 9), rng.uniform(-9, 9))
        assert composed(a, b).point(p) == pytest.approx(a.point(b.point(p)), abs=1e-9)


class _Step(Command):
    def __init__(self, log: list[str], name: str) -> None:
        self.log, self.label = log, name

    def do(self) -> None:
        self.log.append(f"do {self.label}")

    def undo(self) -> None:
        self.log.append(f"undo {self.label}")


def test_withdraw_takes_back_the_last_step_with_no_redo_and_nothing_else():
    log: list[str] = []
    stack = UndoStack()
    first, second = _Step(log, "Add Sketch1"), _Step(log, "Edit")
    stack.push(first)
    assert stack.withdraw(first) and log == ["do Add Sketch1", "undo Add Sketch1"]
    assert stack.labels() == ([], [])  # gone: no undo, no redo
    stack.push(first)
    stack.push(second)
    assert not stack.withdraw(first)  # not the last step: nothing happens
    assert stack.labels() == (["Add Sketch1", "Edit"], [])
