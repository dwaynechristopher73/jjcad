"""Chunk 4 item 8: the Create panel's other rectangles and circles, and
Point (reference 5.2, 5.3, 5.10, 2.1 Feature Options; U12, U13, U16;
departures 13, 14, 15).

Each is a sketch tool registered through API 1.6 and placed in its group
through API 1.9 ``register_tool_subtype`` (the Create panel's Rectangle and
Circle dropdowns, and the palette's Feature Options while one runs). They
snap through the item 5 finders like Line (``SketchTool.find_snap``) and
write what the snap stands for; Ctrl gives no snap.

- **3-Point Rectangle:** a corner, the second corner (the width and the
  turn), a point that sets the height. Four lines, badge-less corner
  coincidents, Perpendicular on the first two sides and Parallel on the
  opposite pairs (spike C: dof 5, clean; U13 "perpendicular / parallel
  only"). Boxes: Distance 1 for the first side, then Distance 2.
- **Center Rectangle:** the centre, a corner. Four lines (Horizontal,
  Parallel, Perpendicular, Parallel: spike C's set, Strater's), two dashed
  construction diagonals on the corners and a construction centre point on
  both, its two point-on-line coincidents with their badges (9.2) (dof 4,
  clean; no symmetric constraint, U13). Boxes: Width, Height.
- **2-Point Circle:** two ends of a diameter; box Diameter.
- **3-Point Circle:** three points on it; no box.
- **2-Tangent Circle:** pick two lines, then a point (or type the Radius):
  the circle touches both, on the side of each the cursor is on; two
  Tangent constraints (U12).
- **3-Tangent Circle:** pick three lines: of the circles touching all three
  (the incircle and the excircles of a triangle) the one whose touching
  points lie nearest the picks is made, and the solve starts there
  (departure 14; spike C: the solve lands on the circle nearest its start).
- Both take lines only, as Fusion's do (SKT-CREATE-CIRCLES: "select 2
  lines", "select 3 lines"; decision 211): an arc, a circle or another
  curve clicked is refused in plain words naming it (``not_a_line``, chunk
  6b item N18), and nothing is picked.
- **Point:** each click places a construction point; Esc exits (U16).

A circle passes through an existing point it was clicked on (a
point-on-circle coincident); a click elsewhere only places. A switch in
Feature Options starts the other tool, so the picks so far are dropped
(departure 15).
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.selection import SKETCH_TYPE_NAMES, sketch_type_name
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import Line, SketchError
from jjcad.core.sketch.snaps import Snap
from jjcad.core.sketch.value_boxes import ValueField
from jjcad.plugins.sketch.tools import ANCHOR, DIMENSION_GAP_PIXELS, LINE_LIMIT, SketchTool, need_places, place_param
from jjcad.solver.backend import DEGENERATE_LENGTH

Point2 = tuple[float, float]


def _unit(dx: float, dy: float) -> Point2:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-12 else (1.0, 0.0)


def circumcircle(a: Point2, b: Point2, c: Point2) -> tuple[Point2, float] | None:
    """The circle through three points, or None when they are in a line."""
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return (ux, uy), math.dist((ux, uy), a)


def _line_frame(line) -> tuple[Point2, Point2, float]:
    """A line's unit left normal n and offset c (points p on it have n.p = c), and its start."""
    (x0, y0), (x1, y1) = line.start, line.end
    ux, uy = _unit(x1 - x0, y1 - y0)
    n = (-uy, ux)
    return n, line.start, n[0] * x0 + n[1] * y0


def two_tangent_circle(first, second, cursor: Point2, radius: float | None = None) -> tuple[Point2, float] | None:
    """The circle touching two lines (as infinite lines) on the cursor's side
    of each: its centre on the bisector of that quarter, at the cursor's
    projection onto it or, with a typed ``radius``, where the radius fits.
    Parallel lines: the circle between them, its centre level with the cursor."""
    n1, _p1, c1 = _line_frame(first)
    n2, _p2, c2 = _line_frame(second)
    s1 = 1.0 if n1[0] * cursor[0] + n1[1] * cursor[1] - c1 >= 0 else -1.0
    s2 = 1.0 if n2[0] * cursor[0] + n2[1] * cursor[1] - c2 >= 0 else -1.0
    det = n1[0] * n2[1] - n1[1] * n2[0]
    if abs(det) < 1e-9:  # parallel: half the gap, centre on the midline under the cursor
        gap = abs(c2 * (1.0 if n1[0] * n2[0] + n1[1] * n2[1] > 0 else -1.0) - c1)
        r = gap / 2.0
        if r < DEGENERATE_LENGTH:  # the model's own limit (decision 338)
            return None
        along = (-n1[1], n1[0])
        mid_offset = c1 + s1 * r
        t = along[0] * cursor[0] + along[1] * cursor[1]
        return (n1[0] * mid_offset + along[0] * t, n1[1] * mid_offset + along[1] * t), r
    # the corner X (n1.X = c1, n2.X = c2) and the direction w with n1.w = s1, n2.w = s2
    x = ((c1 * n2[1] - c2 * n1[1]) / det, (n1[0] * c2 - n2[0] * c1) / det)
    w = ((s1 * n2[1] - s2 * n1[1]) / det, (n1[0] * s2 - n2[0] * s1) / det)
    if radius is None:
        r = ((cursor[0] - x[0]) * w[0] + (cursor[1] - x[1]) * w[1]) / (w[0] * w[0] + w[1] * w[1])
    else:
        r = radius
    if r < DEGENERATE_LENGTH:  # the model's own limit (decision 338)
        return None
    return (x[0] + r * w[0], x[1] + r * w[1]), r


def three_tangent_circles(lines) -> list[tuple[Point2, float, tuple[int, int, int]]]:
    """Every circle touching three lines (as infinite lines): (centre, radius, the side of each line)."""
    frames = [_line_frame(line) for line in lines]
    out = []
    for s in ((1, 1, 1), (1, 1, -1), (1, -1, 1), (-1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1)):
        # n_i . O - s_i r = c_i  (O on side s_i of line i at distance r)
        rows = [(f[0][0], f[0][1], -float(si), f[2]) for f, si in zip(frames, s)]
        m = [row[:3] for row in rows]
        det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
               + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        if abs(det) < 1e-9:
            continue
        solved = []
        for k in range(3):
            mk = [list(r) for r in m]
            for i in range(3):
                mk[i][k] = rows[i][3]
            dk = (mk[0][0] * (mk[1][1] * mk[2][2] - mk[1][2] * mk[2][1]) - mk[0][1] * (mk[1][0] * mk[2][2] - mk[1][2] * mk[2][0])
                  + mk[0][2] * (mk[1][0] * mk[2][1] - mk[1][1] * mk[2][0]))
            solved.append(dk / det)
        ox, oy, r = solved
        if r >= DEGENERATE_LENGTH and not any(math.dist((ox, oy), c) < 1e-6 and abs(r - rr) < 1e-6 for c, rr, _s in out):
            out.append(((ox, oy), r, s))
    return out


def nearest_three_tangent_circle(lines, picks: list[Point2]) -> tuple[Point2, float] | None:
    """Of the circles touching three lines, the one whose touching points lie nearest the pick positions (departure 14)."""
    frames = [_line_frame(line) for line in lines]
    best = None
    for centre, r, sides in three_tangent_circles(lines):
        cost = 0.0
        for (n, _p, _c), side, pick in zip(frames, sides, picks):
            touch = (centre[0] - side * r * n[0], centre[1] - side * r * n[1])
            cost += math.dist(touch, pick)
        if best is None or cost < best[0]:
            best = (cost, centre, r)
    return (best[1], best[2]) if best else None


# ---------------------------------------------------------------------------- rectangles


class ThreePointRectangleTool(SketchTool):
    tool_id = "rectangle.3point"
    label = "3-Point Rectangle"
    FIELDS = (ValueField("distance1", "Distance 1", "mm", "distance"),)
    SECOND_FIELDS = (ValueField("distance2", "Distance 2", "mm", "distance"),)

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.first_boxes = self.boxes
        self.second_boxes = self.make_boxes(self.SECOND_FIELDS)
        self.p0: Point2 | None = None
        self.p0_ref: str | None = None
        self.p0_snap: Snap | None = None
        self.p1: Point2 | None = None
        self.p1_snap: Snap | None = None
        self.first_dimension: tuple[float, str] | None = None  # Distance 1 as typed: (value, text)

    def _reset(self) -> None:
        self.p0 = self.p0_ref = self.p0_snap = self.p1 = self.p1_snap = None
        self.first_dimension = None
        self.snap_hit = None

    def _second_corner(self, raw: Point2 | None) -> Point2 | None:
        length = self.constrained("distance1") if self.boxes is self.first_boxes else None
        if length is None or self.p0 is None:
            return None
        ux, uy = _unit(raw[0] - self.p0[0], raw[1] - self.p0[1]) if raw is not None else (1.0, 0.0)
        return (self.p0[0] + ux * length, self.p0[1] + uy * length)

    def _height(self, raw: Point2 | None) -> float:
        """The signed height from the first side to the cursor (or the typed Distance 2, on the cursor's side)."""
        if self.p0 is None or self.p1 is None or raw is None:
            return 0.0
        ux, uy = _unit(self.p1[0] - self.p0[0], self.p1[1] - self.p0[1])
        h = (raw[0] - self.p0[0]) * -uy + (raw[1] - self.p0[1]) * ux
        typed = self.constrained("distance2") if self.boxes is self.second_boxes else None
        if typed is not None:
            h = typed if h >= 0 else -typed
        return h

    def corners(self, h: float) -> list[Point2]:
        ux, uy = _unit(self.p1[0] - self.p0[0], self.p1[1] - self.p0[1])
        n = (-uy, ux)
        q2 = (self.p1[0] + n[0] * h, self.p1[1] + n[1] * h)
        q3 = (self.p0[0] + n[0] * h, self.p0[1] + n[1] * h)
        return [self.p0, self.p1, q2, q3]

    def _update_live(self) -> None:
        if self.boxes is None or not self.boxes.shown or self.cursor is None or self.p0 is None:
            return
        if self.boxes is self.first_boxes:
            self.boxes.set_live("distance1", math.dist(self.p0, self.cursor))
        elif self.p1 is not None:
            self.boxes.set_live("distance2", abs(self._height(self.cursor)))

    def refresh(self) -> None:
        if self.p0 is not None and self.p1 is None:
            corner = self._second_corner(self.cursor_raw)
            if corner is not None:
                self.cursor, self.snap_hit = corner, None
        elif self.p1 is not None:
            self.cursor = self.cursor_raw
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.p0 is None:
            self.p0, snap = self.find_snap(event)
            self.p0_ref = self.point_ref_of(snap)
            self.p0_snap = snap if self.p0_ref is None else None
            self.snap_hit = None
            self.cursor = self.p0
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        if self.p0 is None:
            self.cursor, self.snap_hit = self.find_snap(event)
        elif self.p1 is None:
            corner = self._second_corner(event.plane_point)
            if corner is not None:
                self.cursor, self.snap_hit = corner, None
            else:
                self.cursor, self.snap_hit = self.find_snap(event, anchor=self.p0, anchor_ref=self.p0_ref)
        else:
            self.cursor, self.snap_hit = event.plane_point, None  # the height point only sets the height
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.p0 is None or not click:
            return True
        if self.p1 is None:
            if self.cursor is None or self.too_small(self.p0, self.cursor, typed=self.typed_size("distance1")):
                if self.boxes is not None and not self.boxes.shown:
                    self.show_boxes(self.first_boxes)  # the first corner is in: Distance 1 beside the cursor (5.2)
                return True
            if not self.check_boxes():
                return True
            self._place_second(self.cursor, self.snap_hit)
            return True
        if not self.check_boxes():
            return True
        self._add(event.plane_point)
        return True

    def _place_second(self, corner: Point2, snap: Snap | None) -> None:
        typed = [(k, t) for k, t in self.boxes.dimensioned()] if self.boxes is self.first_boxes and self.boxes.shown else []
        self.first_dimension = (self.boxes.typed_value("distance1"), typed[0][1].strip()) if typed else None
        self.p1, self.p1_snap = corner, snap
        self.snap_hit = None
        self.first_boxes.hide()
        self.show_boxes(self.second_boxes)  # then Distance 2 (5.2)
        self.changed()

    def place_now(self) -> None:
        if self.p0 is None:
            return
        if self.p1 is None:
            corner = self._second_corner(self.cursor_raw)
            if corner is not None and not self.too_small(self.p0, corner, typed=self.typed_size("distance1")):
                self._place_second(corner, None)
            return
        h = self._height(self.cursor_raw)
        if abs(h) > 1e-9:
            self._add(self.cursor_raw)

    def _add(self, raw: Point2 | None) -> None:
        """The rectangle whose height the place ``raw`` gives (or the typed Distance 2, on its side) by its operation
        (item E5b; ``build_given``); the tool then waits for the next one."""
        h = self._height(raw)
        if self.p0 is None or self.p1 is None or raw is None or abs(h) < 1e-9 or self.too_small(self.p1, self.corners(h)[2], typed=self.typed_size("distance2")):
            return
        places = [place_param(self.p0, self.p0_snap, self.p0_ref), place_param(self.p1, self.p1_snap), place_param(raw)]
        values = {**({"distance1": self.first_dimension[1]} if self.first_dimension is not None else {}), **self.typed_texts(self.second_boxes)}
        self._reset()
        self.hide_boxes()
        self.boxes = self.first_boxes
        self.operate(places, values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The 3-Point Rectangle operation (item E5b): the first side from the first place to the second, the height
        to the third place's side of it (or the typed Distance 2 on that side); badge-less joints, Perpendicular and
        Parallel, the first two places' snaps, the typed Distance 1 and Distance 2."""
        need_places(self.label, places, 3, "a corner, the next corner and a place giving the height")
        (p0, snap0), (p1, snap1), (raw, _snap) = places
        self.p0, self.p0_ref = p0, self.point_ref_of(snap0)
        self.p0_snap = snap0 if self.p0_ref is None else None
        self.p1, self.p1_snap = p1, snap1
        self.load_given_boxes(self.first_boxes)
        first = self.constrained("distance1")
        self.first_dimension = (first, str(self.given["values"]["distance1"]).strip()) if first is not None and self.given is not None else None
        self.load_given_boxes(self.second_boxes)
        h = self._height(raw)
        sides = (p0, p1), (self.corners(h)[1], self.corners(h)[2])  # its sides are lines: the Line's least length (decision 342)
        if self.too_small(*sides[0], typed=self.first_dimension is not None, limit=LINE_LIMIT) or abs(h) < LINE_LIMIT or self.too_small(*sides[1], typed=self.typed_size("distance2"), limit=LINE_LIMIT):
            self.say(f"{self.label}: give two corners apart and a height off the first side")
            return False
        q = self.corners(h)
        sketch = self.editor.sketch
        linetype = self.new_linetype
        a, b, c, d = (sketch.add_line(q[i], q[(i + 1) % 4], linetype) for i in range(4))
        for p, r in ((a, b), (b, c), (c, d), (d, a)):
            sketch.add_constraint("coincident", [f"{p.id}.end", f"{r.id}.start"], badge=False)
        sketch.add_constraint("perpendicular", [a.id, b.id])
        sketch.add_constraint("parallel", [a.id, c.id])
        sketch.add_constraint("parallel", [b.id, d.id])
        if self.p0_ref is not None:
            sketch.add_constraint("coincident", [self.p0_ref, f"{a.id}.start"], badge=False)
        elif self.p0_snap is not None:
            self.apply_snap(self.p0_snap, f"{a.id}.start")
        self.apply_snap(self.p1_snap, f"{a.id}.end", a.id, self.p0_ref or ANCHOR)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        ux, uy = _unit(q[1][0] - q[0][0], q[1][1] - q[0][1])
        side = -1.0 if h > 0 else 1.0  # outside the rectangle
        if self.first_dimension is not None:
            value, text = self.first_dimension
            dimension = sketch.add_dimension("distance", [f"{a.id}.start", f"{a.id}.end"], value, expr=text, dimension_id=self.session.document.allocate_dimension_id())
            dimension.text_offset = (-uy * gap * side, ux * gap * side)
        self.add_box_dimensions({"distance2": ("distance", [f"{b.id}.start", f"{b.id}.end"], 0, (ux * gap, uy * gap))})
        return "Rectangle"

    def cancel(self) -> None:
        self._reset()
        self.second_boxes.hide()
        self.boxes = self.first_boxes
        super().cancel()

    def stop(self) -> None:
        self.second_boxes.hide()
        super().stop()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.p0 is not None and self.cursor is not None:
            if self.p1 is None:
                if self.cursor != self.p0:
                    items.append(("line", self.p0, self.cursor))
            else:
                h = self._height(self.cursor)
                if abs(h) > 1e-9:
                    q = self.corners(h)
                    items += [("line", q[i], q[(i + 1) % 4]) for i in range(4)]
                else:
                    items.append(("line", self.p0, self.p1))
        return items + self.snap_items()


class CenterRectangleTool(SketchTool):
    tool_id = "rectangle.center"
    label = "Center Rectangle"
    FIELDS = (ValueField("width", "Width", "mm", "distance"), ValueField("height", "Height", "mm", "distance"))

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.center: Point2 | None = None
        self.center_ref: str | None = None
        self.center_snap: Snap | None = None

    def _corner(self, raw: Point2 | None) -> Point2 | None:
        """The corner the typed width and height give (each the full size), None when neither is typed."""
        if self.center is None:
            return None
        width, height = self.constrained("width"), self.constrained("height")
        if width is None and height is None:
            return None
        cx, cy = self.center
        rx, ry = (raw[0] - cx, raw[1] - cy) if raw is not None else (1.0, 1.0)
        dx = (width / 2.0 if width is not None else abs(rx)) * (1.0 if rx >= 0 else -1.0)
        dy = (height / 2.0 if height is not None else abs(ry)) * (1.0 if ry >= 0 else -1.0)
        return (cx + dx, cy + dy)

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.center is not None and self.cursor is not None:
            self.boxes.set_live("width", 2.0 * abs(self.cursor[0] - self.center[0]))
            self.boxes.set_live("height", 2.0 * abs(self.cursor[1] - self.center[1]))

    def refresh(self) -> None:
        corner = self._corner(self.cursor_raw)
        if corner is not None:
            self.cursor, self.snap_hit = corner, None
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.center is None:
            self.center, snap = self.find_snap(event)
            self.center_ref = self.point_ref_of(snap)
            self.center_snap = snap if self.center_ref is None else None
            self.snap_hit = None
            self.cursor = self.center
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        corner = self._corner(event.plane_point)
        if corner is not None:
            self.cursor, self.snap_hit = corner, None
        else:
            self.cursor, self.snap_hit = self.find_snap(event)
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.center is None:
            return True
        if click and self.cursor is not None and self.too_small(self.center, self.cursor) and not self.typed_size("width", "height"):
            if self.boxes is not None and not self.boxes.shown:
                self.show_boxes()  # the centre is in: Width and Height beside the cursor (5.2)
            return True
        if not self.check_boxes():
            return True
        corner = self._corner(event.plane_point)
        point, snap = (corner, None) if corner is not None else self.find_snap(event)
        self._add(point, snap)
        return True

    def place_now(self) -> None:
        corner = self._corner(self.cursor_raw)
        if corner is not None:
            self._add(corner, None)

    def _add(self, corner: Point2, snap: Snap | None) -> None:
        """The rectangle by its operation (item E5b; ``build_given``); the tool then waits for the next one."""
        if self.center is None:
            return
        dx, dy = corner[0] - self.center[0], corner[1] - self.center[1]
        if abs(dx) < 1e-9 or abs(dy) < 1e-9 or self.too_small(self.center, corner, typed=self.typed_size("width", "height")):
            return
        places, values = [place_param(self.center, self.center_snap, self.center_ref), place_param(corner, snap)], self.typed_texts()
        self.center = self.center_ref = self.center_snap = None
        self.snap_hit = None
        self.hide_boxes()
        self.operate(places, values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Center Rectangle operation (item E5b): four lines about the first place with a corner on the second,
        construction diagonals and a construction centre point on both; the centre's and the corner's snaps, the
        typed Width and Height."""
        need_places(self.label, places, 2, "the centre and a corner")
        (center, center_snap), (corner, snap) = places
        self.center_ref = self.point_ref_of(center_snap)
        self.center_snap = center_snap if self.center_ref is None else None
        self.load_given_boxes(self.boxes)
        cx, cy = center
        dx, dy = corner[0] - cx, corner[1] - cy
        if 2 * abs(dx) < LINE_LIMIT or 2 * abs(dy) < LINE_LIMIT or self.too_small(center, corner, typed=self.typed_size("width", "height")):  # its sides (decisions 337, 338, 342)
            self.say(f"{self.label}: the corner must lie away from the centre in both directions")
            return False
        (x0, y0), (x1, y1) = (cx - dx, cy - dy), (cx + dx, cy + dy)
        sketch = self.editor.sketch
        linetype = self.new_linetype
        a = sketch.add_line((x0, y0), (x1, y0), linetype)
        b = sketch.add_line((x1, y0), (x1, y1), linetype)
        c = sketch.add_line((x1, y1), (x0, y1), linetype)
        d = sketch.add_line((x0, y1), (x0, y0), linetype)
        for p, r in ((a, b), (b, c), (c, d), (d, a)):
            sketch.add_constraint("coincident", [f"{p.id}.end", f"{r.id}.start"], badge=False)
        sketch.add_constraint("horizontal", [a.id])
        sketch.add_constraint("parallel", [a.id, c.id])
        sketch.add_constraint("perpendicular", [a.id, b.id])
        sketch.add_constraint("parallel", [b.id, d.id])
        e = sketch.add_line((x0, y0), (x1, y1), "construction")  # the diagonals, corner to corner
        f = sketch.add_line((x1, y0), (x0, y1), "construction")
        for refs in ((f"{e.id}.start", f"{a.id}.start"), (f"{e.id}.end", f"{c.id}.start"), (f"{f.id}.start", f"{b.id}.start"), (f"{f.id}.end", f"{d.id}.start")):
            sketch.add_constraint("coincident", list(refs), badge=False)
        point = sketch.add_point((cx, cy), "construction")
        sketch.add_constraint("coincident", [point.id, e.id])  # point on line: shows its badge (9.2)
        sketch.add_constraint("coincident", [point.id, f.id])
        if self.center_ref is not None:
            sketch.add_constraint("coincident", [self.center_ref, point.id], badge=False)
        elif self.center_snap is not None:
            self.apply_snap(self.center_snap, point.id)
        self.apply_snap(snap, f"{c.id}.start")
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        self.add_box_dimensions({
            "width": ("distance_x", [f"{a.id}.start", f"{a.id}.end"], 0, (0.0, -gap if y1 >= y0 else gap)),
            "height": ("distance_y", [f"{b.id}.start", f"{b.id}.end"], 0, (gap if x1 >= x0 else -gap, 0.0)),
        })
        return "Rectangle"

    def cancel(self) -> None:
        self.center = self.center_ref = self.center_snap = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.center is not None and self.cursor is not None and self.cursor != self.center:
            cx, cy = self.center
            dx, dy = self.cursor[0] - cx, self.cursor[1] - cy
            (x0, y0), (x1, y1) = (cx - dx, cy - dy), (cx + dx, cy + dy)
            items += [("line", (x0, y0), (x1, y0)), ("line", (x1, y0), (x1, y1)), ("line", (x1, y1), (x0, y1)), ("line", (x0, y1), (x0, y0))]
            items += [("dashed_line", (x0, y0), (x1, y1)), ("dashed_line", (x1, y0), (x0, y1)), ("point", (cx, cy))]
        return items + self.snap_items()


# ---------------------------------------------------------------------------- circles


class _PointsCircleTool(SketchTool):
    """Circles from points on them (2-Point, 3-Point)."""

    POINTS = 2

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.points: list[Point2] = []
        self.point_snaps: list[Snap | None] = []

    def circle_for(self, cursor: Point2 | None) -> tuple[Point2, float] | None:
        raise NotImplementedError

    def press(self, event) -> bool:
        super().press(event)
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snap_hit = self.find_snap(event)
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def _update_live(self) -> None:
        pass

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not click:
            return True
        point, snap = self.find_snap(event)
        if any(self.too_small(point, p, typed=self.typed_size("diameter")) for p in self.points):
            return True
        if len(self.points) + 1 < self.POINTS:
            self.points.append(point)
            self.point_snaps.append(snap)
            self.snap_hit = None
            if len(self.points) == 1 and self.boxes is not None and not self.boxes.shown:
                self.show_boxes()
            self.changed()
            return True
        if not self.check_boxes():
            return True
        if self.circle_for(point) is None:
            self.say(self.IN_A_LINE)
            return True
        self._add(point, snap)
        return True

    IN_A_LINE = "Those points are in a line; no circle passes through them"

    def _add(self, point: Point2, snap: Snap | None) -> None:
        """The circle through the points placed and ``point`` by its operation (item E5b; ``build_given``)."""
        found = self.circle_for(point)
        if found is None:
            return
        centre, radius = found
        if radius <= 0 or self.too_small(centre, (centre[0] + radius, centre[1]), typed=self.typed_size("diameter")):
            return
        places = [place_param(p, s) for p, s in zip(self.points, self.point_snaps)] + [place_param(point, snap)]
        values = self.typed_texts()
        self.points, self.point_snaps = [], []
        self.snap_hit = None
        self.hide_boxes()
        self.operate(places, values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The operation of a circle through points (item E5b): the circle the places give (and the typed Diameter),
        through each existing point a place joins (a point-on-circle coincident)."""
        need_places(self.label, places, self.POINTS, "places on the circle")
        self.points, self.point_snaps = [p for p, _s in places[:-1]], [s for _p, s in places[:-1]]
        self.load_given_boxes(self.boxes)
        point, snap = places[-1]
        found = self.circle_for(point)
        if found is not None and not all(math.isfinite(value) for value in (*found[0], found[1])):
            # Places so far apart that no number holds the circle on them (a place 1e308 mm out: the nightly fuzz of
            # 2026-12-18). Refused here, on purpose: the region split raised on such a circle until item E28, and the
            # commit safety net refused the edit by that accident alone.
            self.say(f"{self.label}: those places are too far apart for a circle a sketch can hold; give nearer places")
            return False
        if found is None or found[1] <= 0 or self.too_small(found[0], (found[0][0] + found[1], found[0][1]), typed=self.typed_size("diameter")):
            self.say(self.IN_A_LINE if found is None else f"{self.label}: the circle is too small to make")
            return False
        centre, radius = found
        sketch = self.editor.sketch
        circle = sketch.add_circle(centre, radius, self.new_linetype)
        for each in [*self.point_snaps, snap]:
            ref = self.point_ref_of(each)
            if ref is not None:
                sketch.add_constraint("coincident", [ref, circle.id])  # through an existing point (point on circle)
        self.add_dimension_for(circle.id, radius)
        return "Circle"

    def add_dimension_for(self, circle_id: str, radius: float) -> None:
        pass

    def cancel(self) -> None:
        self.points, self.point_snaps = [], []
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = [("point", p) for p in self.points]
        if self.points and self.cursor is not None:
            found = self.circle_for(self.cursor)
            if found is not None:
                items.append(("circle", found[0], found[1]))
            elif len(self.points) >= 1:
                items.append(("line", self.points[0], self.cursor))
        return items + self.snap_items()


class TwoPointCircleTool(_PointsCircleTool):
    tool_id = "circle.2point"
    label = "2-Point Circle"
    FIELDS = (ValueField("diameter", "Diameter", "mm", "diameter"),)
    POINTS = 2

    def circle_for(self, cursor):
        if not self.points or cursor is None:
            return None
        a = self.points[0]
        diameter = self.constrained("diameter")
        if diameter is not None:
            ux, uy = _unit(cursor[0] - a[0], cursor[1] - a[1])
            cursor = (a[0] + ux * diameter, a[1] + uy * diameter)
        if math.dist(a, cursor) < 1e-9:
            return None
        return ((a[0] + cursor[0]) / 2.0, (a[1] + cursor[1]) / 2.0), math.dist(a, cursor) / 2.0

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.points and self.cursor is not None:
            self.boxes.set_live("diameter", math.dist(self.points[0], self.cursor))

    def refresh(self) -> None:
        self._update_live()
        self.changed()

    def place_now(self) -> None:
        if self.points and self.cursor_raw is not None:
            self._add(self.cursor_raw, None)

    def add_dimension_for(self, circle_id: str, radius: float) -> None:
        reach = (radius + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()) / math.sqrt(2.0)
        self.add_box_dimensions({"diameter": ("diameter", [circle_id], 0, (reach, reach))})


class ThreePointCircleTool(_PointsCircleTool):
    tool_id = "circle.3point"
    label = "3-Point Circle"
    POINTS = 3

    def circle_for(self, cursor):
        if cursor is None or not self.points:
            return None
        if len(self.points) == 1:
            a = self.points[0]
            return (((a[0] + cursor[0]) / 2.0, (a[1] + cursor[1]) / 2.0), math.dist(a, cursor) / 2.0) if math.dist(a, cursor) > 1e-9 else None
        return circumcircle(self.points[0], self.points[1], cursor)


def not_a_line(label: str, kind: str) -> str:
    """The refusal of a curve a tangent circle cannot take, named in Fusion's words (decision 211, chunk 6b item N18):
    ``2-Tangent Circle takes lines only, not a Sketch Arc: pick a line``."""
    name = (SKETCH_TYPE_NAMES.get(kind) or sketch_type_name(kind))[0]
    return f"{label} takes lines only, not a {name}: pick a line"


class _TangentCircleTool(SketchTool):
    """Circles touching picked lines (2-Tangent, 3-Tangent): lines only, as Fusion's (decision 211)."""

    LINES = 2

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.lines: list[str] = []
        self.picks: list[Point2] = []
        editor.set_selection([])

    def _pick(self, event) -> str | None:
        return pick_kinds(self.editor.sketch, event.xy, self.project, ("line",), PICK_PIXELS, near=self.editor.nearby())

    def move(self, event) -> bool:
        super().move(event)
        self.cursor = event.plane_point
        if len(self.lines) < self.LINES:
            self.editor.set_hover(self._pick(event))
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def _update_live(self) -> None:
        pass

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not click:
            return True
        if len(self.lines) < self.LINES:
            item = self._pick(event)
            if item is None:
                entity = self.editor.sketch.entities.get(pick_kinds(self.editor.sketch, event.xy, self.project, ("line", "arc", "circle", "curve"), PICK_PIXELS, near=self.editor.nearby()) or "")
                self.say(not_a_line(self.label, entity.type) if entity is not None else f"{self.label}: pick a line")
                return True
            if item in self.lines:
                return True
            self.lines.append(item)
            self.picks.append(event.plane_point or self.editor.sketch.entities[item].start)
            self.editor.set_selection(list(self.lines))
            self.editor.set_hover(None)
            if len(self.lines) == self.LINES:
                self.lines_picked()
            self.changed()
            return True
        self.place(event.plane_point)
        return True

    def lines_picked(self) -> None:
        pass

    def place(self, point) -> None:
        pass

    def _add(self, points: list[Point2]) -> None:
        """The circle touching the lines picked, chosen by the places ``points``, by its operation (item E5b;
        ``build_given``): the cursor's place (2-Tangent) or the places the lines were picked at (3-Tangent)."""
        places, values, lines = [place_param(point) for point in points], self.typed_texts(), list(self.lines)
        self.lines, self.picks = [], []
        self.editor.set_selection([])
        self.hide_boxes()
        self.operate(places, values, lines=lines)
        self.changed()

    def circle_given(self, places: list[tuple[Point2, Snap | None]]) -> tuple[Point2, float] | None:
        """The circle the operation's places choose, the lines given (``lines``)."""
        raise NotImplementedError

    NO_CIRCLE = ""

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The operation of a circle touching lines (item E5b): the circle the places choose, a Tangent to each line,
        the typed Radius. Lines only, as Fusion's (decision 211): any other curve is refused naming it."""
        lines = [str(i) for i in ((self.given or {}).get("lines") or [])]
        if len(lines) != self.LINES:
            raise coded(SketchError(f"{self.label} takes {self.LINES} lines, not {len(lines)}"), "command.params.invalid", params=("lines",))
        sketch = self.editor.sketch
        for line_id in lines:
            entity = sketch.entities.get(line_id)
            if entity is None:
                raise coded(SketchError(f"{self.label}: there is no line {line_id} in this sketch"), "handle.gone", params=("lines",), ids=(line_id,))
            if not isinstance(entity, Line):
                raise coded(SketchError(not_a_line(self.label, entity.type)), "command.params.invalid", params=("lines",))
        self.lines = lines
        self.load_given_boxes(self.boxes)
        found = self.circle_given(places)
        if found is None:
            self.say(self.NO_CIRCLE)
            return False
        centre, radius = found
        circle = sketch.add_circle(centre, radius, self.new_linetype)
        for line_id in self.lines:
            sketch.add_constraint("tangent", [line_id, circle.id])
        self.add_dimension_for(circle.id, centre, radius)
        return "Circle"

    def add_dimension_for(self, circle_id: str, centre: Point2, radius: float) -> None:
        pass

    def cancel(self) -> None:
        self.lines, self.picks = [], []
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def stop(self) -> None:
        self.editor.set_hover(None)
        super().stop()


class TwoTangentCircleTool(_TangentCircleTool):
    tool_id = "circle.2tangent"
    label = "2-Tangent Circle"
    FIELDS = (ValueField("radius", "Radius", "mm", "radius"),)
    LINES = 2

    def circle_now(self, cursor) -> tuple[Point2, float] | None:
        if len(self.lines) < 2 or cursor is None:
            return None
        sketch = self.editor.sketch
        return two_tangent_circle(sketch.entities[self.lines[0]], sketch.entities[self.lines[1]], cursor, self.constrained("radius"))

    def lines_picked(self) -> None:
        self.show_boxes()  # the Radius box once both lines are in (5.3)

    def _update_live(self) -> None:
        found = self.circle_now(self.cursor)
        if found is not None and self.boxes is not None and self.boxes.shown:
            self.boxes.set_live("radius", found[1])

    def refresh(self) -> None:
        self._update_live()
        self.changed()

    NO_CIRCLE = "No circle touches both lines there; move to the side the circle should be on"

    def place(self, point) -> None:
        if not self.check_boxes():
            return
        if self.circle_now(point) is None:
            self.say(self.NO_CIRCLE)
            return
        self._add([point])

    def place_now(self) -> None:
        if self.circle_now(self.cursor_raw) is not None:
            self._add([self.cursor_raw])

    def circle_given(self, places):
        need_places(self.label, places, 1, "the place that chooses the side")
        return self.circle_now(places[0][0])

    def add_dimension_for(self, circle_id: str, centre: Point2, radius: float) -> None:
        reach = radius + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_box_dimensions({"radius": ("radius", [circle_id], 0, (reach / math.sqrt(2.0), reach / math.sqrt(2.0)))})

    def preview_items(self) -> list[tuple]:
        found = self.circle_now(self.cursor)
        return [("circle", found[0], found[1])] if found is not None else []


class ThreeTangentCircleTool(_TangentCircleTool):
    tool_id = "circle.3tangent"
    label = "3-Tangent Circle"
    LINES = 3

    NO_CIRCLE = "No circle touches those three lines; pick three lines that are not all parallel"

    def lines_picked(self) -> None:
        sketch = self.editor.sketch
        found = nearest_three_tangent_circle([sketch.entities[i] for i in self.lines], self.picks)
        if found is None:
            self.say(self.NO_CIRCLE)
            self.lines, self.picks = [], []
            self.editor.set_selection([])
            return
        self._add(list(self.picks))  # made at once, started on the circle nearest the picks (departure 14)

    def circle_given(self, places):
        need_places(self.label, places, 3, "the places each line was picked at")
        self.picks = [point for point, _snap in places]
        return nearest_three_tangent_circle([self.editor.sketch.entities[i] for i in self.lines], self.picks)

    def preview_items(self) -> list[tuple]:
        return []


# ---------------------------------------------------------------------------- point


class PointTool(SketchTool):
    tool_id = "point"
    label = "Point"

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snap_hit = self.find_snap(event)
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not click:
            return True
        at, snap = self.find_snap(event)
        if self.point_ref_of(snap) is not None:
            self.say(self.THERE_ALREADY)
            return True
        self.snap_hit = None
        self.operate([place_param(at, snap)])  # the Point operation (item E5b; ``build_given``)
        self.changed()
        return True

    LINETYPE = False  # a point is a construction point whatever the palette says (U16)
    THERE_ALREADY = "There is a point there already"

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Point operation (item E5b): a construction point at the place, with its snap's constraint; refused on
        an existing point."""
        need_places(self.label, places, 1, "where it goes")
        (at, snap), = places
        if self.point_ref_of(snap) is not None:
            self.say(self.THERE_ALREADY)
            return False
        point = self.editor.sketch.add_point(at, "construction")
        self.apply_snap(snap, point.id)
        return "Point"

    def preview_items(self) -> list[tuple]:
        return self.snap_items()


SHAPE_TOOLS: dict[str, Any] = {
    t.tool_id: t for t in (ThreePointRectangleTool, CenterRectangleTool, TwoPointCircleTool, ThreePointCircleTool, TwoTangentCircleTool, ThreeTangentCircleTool, PointTool)
}
