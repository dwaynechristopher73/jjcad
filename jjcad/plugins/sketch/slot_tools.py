"""Chunk 4 item 10: Slot in its five modes (reference 5.7; spike C;
departure 8).

| Mode | Clicks | Boxes |
|---|---|---|
| Center to Center | arc centre A, arc centre B, width point | Distance, Angle, then Width |
| Overall | outer end A, outer end B, width point | Overall length, Angle, then Width |
| Center Point | slot centre, one arc centre, width point | Half-length, Angle, then Width |
| 3-Point Arc | centre A, centre B, a point on the arc, width point | Distance, then Width |
| Center Point Arc | arc centre, one end centre, the other end centre, width point | Radius, Angle, then Width |

**Straight slots** (spike C, solver cases 126 to 129): two lines and two
end arcs chained by badge-less coincidents, the four joints tangent, the
end arcs equal, and a construction centreline: centre to centre (its ends
on the arcs' centres) for Center to Center, end to end (the centres on it,
its ends on the arcs) for Overall, and centre to centre with a
construction point at its midpoint for Center Point. dof 5. Distance or
Overall length and Half-length are the centreline's (or the centre point
to the clicked centre), Angle the centreline's to the sketch X axis,
Width the distance between the two sides.

**Curved slots** (spike C, cases 130 and 131): a construction path arc
through the two end centres, the outer and inner arcs and the two end
caps, held by one ``slot_arc`` composite with one badge (departure 21): no
joint coincidents, since every joint form gave a false redundancy at the
tangent joints. dof 6. Distance is the path's chord, Radius its radius,
Angle its sweep (a ``sweep`` dimension: a large change keeps the slot on
its side), Width a cap's diameter.

The width point only sets the width (the distance from the cursor to the
centreline or the path arc); the other clicks take their snaps'
constraints on the point they place.
"""

from __future__ import annotations

import math

from jjcad.core.sketch.value_boxes import ValueField
from jjcad.plugins.sketch.arc_tools import FULL_TURN_MARGIN, TWO_PI, arc_through
from jjcad.plugins.sketch.staged import StagedTool, length_angle_point, unit
from jjcad.plugins.sketch.tools import ANCHOR, DIMENSION_GAP_PIXELS, LINE_LIMIT, X_AXIS, polar_degrees
from jjcad.solver.backend import DEGENERATE_LENGTH

Point2 = tuple[float, float]
WIDTH = ValueField("width", "Width", "mm", "distance")


def _angle_of(v: Point2) -> float:
    return math.atan2(v[1], v[0])


def straight_slot_outline(c1: Point2, c2: Point2, r: float) -> tuple[tuple[Point2, Point2], tuple[Point2, Point2], tuple[Point2, float, float, float], tuple[Point2, float, float, float]]:
    """The two sides and the two end arcs of a straight slot with centres ``c1``, ``c2`` and half-width ``r``:
    top side c1 to c2 on the left of c1 to c2, bottom side back, the arcs counter-clockwise from side to side."""
    ux, uy = unit(c2[0] - c1[0], c2[1] - c1[1])
    n = (-uy, ux)
    top = ((c1[0] + r * n[0], c1[1] + r * n[1]), (c2[0] + r * n[0], c2[1] + r * n[1]))
    bottom = ((c2[0] - r * n[0], c2[1] - r * n[1]), (c1[0] - r * n[0], c1[1] - r * n[1]))
    a = _angle_of(n)
    return top, bottom, (c1, r, a, a + math.pi), (c2, r, a + math.pi, a + 2 * math.pi)


def curved_slot_outline(centre: Point2, radius: float, a0: float, a1: float, w: float) -> list[tuple[Point2, float, float, float]]:
    """Path, outer, inner, start cap, end cap of a curved slot (the path counter-clockwise from ``a0`` to ``a1``)."""
    p0 = (centre[0] + radius * math.cos(a0), centre[1] + radius * math.sin(a0))
    p1 = (centre[0] + radius * math.cos(a1), centre[1] + radius * math.sin(a1))
    return [(centre, radius, a0, a1), (centre, radius + w, a0, a1), (centre, radius - w, a0, a1),
            (p0, w, a0 + math.pi, a0 + 2 * math.pi), (p1, w, a1, a1 + math.pi)]


def _line_distance(p: Point2, a: Point2, b: Point2) -> float:
    ux, uy = unit(b[0] - a[0], b[1] - a[1])
    return abs((p[0] - a[0]) * -uy + (p[1] - a[1]) * ux)


class _SlotTool(StagedTool):
    COMMIT_LABEL = "Slot"

    def half_width(self, cursor: Point2 | None) -> float | None:
        typed = self.value("width")
        if typed is not None:
            return typed / 2.0
        return self.width_from(cursor) if cursor is not None else None

    def width_from(self, cursor: Point2) -> float:
        raise NotImplementedError

    def constrained_width_point(self, raw):
        return raw if self.value("width") is not None and raw is not None else None

    def width_stage(self) -> int:
        return self.CLICKS - 1

    def places_geometry(self, stage: int) -> bool:
        return stage != self.width_stage()

    def width_live(self, cursor) -> None:
        r = self.width_from(cursor)
        if self.boxes is not None and self.boxes.shown:
            self.boxes.set_live("width", 2.0 * r)

    def snap_for(self, stage, event):
        if stage == self.width_stage():
            return event.plane_point or self.cursor or self.points[-1], None  # the width point only sets the width
        return super().snap_for(stage, event)

    def place_ref(self, index: int, point_ref: str, entity_id: str | None = None, anchor_ref: str | None = None) -> None:
        """Click ``index``'s snap on the new point ``point_ref`` (an existing point: a badge-less coincident)."""
        snap = self.snaps[index]
        ref = self.point_ref_of(snap)
        if ref is not None:
            self.editor.sketch.add_constraint("coincident", [ref, point_ref], badge=False)
        else:
            self.apply_snap(snap, point_ref, entity_id, anchor_ref)


# ---------------------------------------------------------------------------- straight slots


class _StraightSlotTool(_SlotTool):
    CLICKS = 3
    LENGTH = ValueField("distance", "Distance", "mm", "distance")

    def __init__(self, session, editor) -> None:
        self.STAGE_FIELDS = {1: (self.LENGTH, ValueField("angle", "Angle", "deg", "angle")), 2: (WIDTH,)}
        super().__init__(session, editor)

    def centres(self, second: Point2, r: float | None = None) -> tuple[Point2, Point2] | None:
        """The two arc centres from the first click, the second, and the half-width."""
        raise NotImplementedError

    def width_from(self, cursor):
        a, b = self.points[0], self.points[1]
        return _line_distance(cursor, a, b)

    def update_live(self, stage, cursor) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        if stage == 1:
            dx, dy = cursor[0] - self.points[0][0], cursor[1] - self.points[0][1]
            self.boxes.set_live(self.LENGTH.key, math.hypot(dx, dy))
            self.boxes.set_live("angle", polar_degrees(dx, dy) if math.hypot(dx, dy) > 1e-12 else 0.0)
        else:
            self.width_live(cursor)

    def constrained_point(self, stage, raw):
        if stage == 1:
            return length_angle_point(self.points[0], raw, self.value(self.LENGTH.key), self.value("angle"))
        return self.constrained_width_point(raw)

    def outline(self, cursor):
        r = self.half_width(cursor)
        found = self.centres(self.points[1], r) if r is not None and r > 1e-9 else None
        if found is None:
            return None
        return found, r, straight_slot_outline(found[0], found[1], r)

    def rubber_band(self) -> list[tuple]:
        if self.stage == 1:
            return [("dashed_line", self.points[0], self.cursor)] if self.cursor != self.points[0] else []
        found = self.outline(self.cursor)
        if found is None:
            return [("dashed_line", self.points[0], self.points[1])]
        (c1, c2), _r, (top, bottom, cap1, cap2) = found
        a, b = self.centreline(c1, c2, _r)
        return [("line", *top), ("line", *bottom), ("arc", *cap1), ("arc", *cap2), ("dashed_line", a, b)]

    def centreline(self, c1: Point2, c2: Point2, r: float) -> tuple[Point2, Point2]:
        return c1, c2

    def build(self) -> bool:
        found = self.outline(self.points[2])
        if found is None:
            return False
        (c1, c2), r, (top, bottom, cap1, cap2) = found
        # its two sides are as long as the centres are apart, a line's least length (decision 342); the end arcs' radius (decision 338)
        if self.too_small(c1, c2, typed=self.stage_typed(1), limit=LINE_LIMIT) or self.too_small(top[0], bottom[1], typed=self.typed_size("width")) or r < DEGENERATE_LENGTH:
            return False
        sketch = self.editor.sketch
        linetype = self.new_linetype
        l1 = sketch.add_line(*top, linetype)
        l2 = sketch.add_line(*bottom, linetype)
        a1 = sketch.add_arc(*cap1, linetype)
        a2 = sketch.add_arc(*cap2, linetype)
        for p, q in ((f"{l1.id}.start", f"{a1.id}.start"), (f"{a1.id}.end", f"{l2.id}.end"), (f"{l2.id}.start", f"{a2.id}.start"), (f"{a2.id}.end", f"{l1.id}.end")):
            sketch.add_constraint("coincident", [p, q], badge=False)
        for p, q in ((l1.id, a1.id), (a1.id, l2.id), (l2.id, a2.id), (a2.id, l1.id)):
            sketch.add_constraint("tangent", [p, q])
        sketch.add_constraint("equal", [a1.id, a2.id])
        start, end = self.centreline(c1, c2, r)
        l3 = sketch.add_line(start, end, "construction")
        self.join_centreline(l3.id, a1.id, a2.id)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        ux, uy = unit(c2[0] - c1[0], c2[1] - c1[1])
        theta = polar_degrees(ux, uy)
        bisector = math.radians(theta / 2.0 if theta <= 180.0 else theta / 2.0 + 180.0)
        reach = (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        targets = {
            "angle": ("angle", [X_AXIS, l3.id], 0, (reach * math.cos(bisector), reach * math.sin(bisector))),
            "width": ("distance", [l1.id, l2.id], 0, (ux * (r + gap), uy * (r + gap))),
        }
        targets.update(self.length_target(l3.id, (-uy * (r + gap), ux * (r + gap))))
        self.add_typed_dimensions(self.typed_items(), targets)
        return True

    def join_centreline(self, l3: str, a1: str, a2: str) -> None:
        sketch = self.editor.sketch
        sketch.add_constraint("coincident", [f"{l3}.start", f"{a1}.center"], badge=False)
        sketch.add_constraint("coincident", [f"{l3}.end", f"{a2}.center"], badge=False)
        self.place_ref(0, f"{l3}.start")
        self.place_ref(1, f"{l3}.end", l3, self.point_ref_of(self.snaps[0]) or ANCHOR)

    def length_target(self, l3: str, offset: Point2) -> dict:
        return {self.LENGTH.key: ("distance", [f"{l3}.start", f"{l3}.end"], 0, offset)}


class CenterToCenterSlotTool(_StraightSlotTool):
    tool_id = "slot.center_to_center"
    label = "Center to Center Slot"

    def centres(self, second, r=None):
        return (self.points[0], second) if math.dist(self.points[0], second) > 1e-9 else None


class OverallSlotTool(_StraightSlotTool):
    tool_id = "slot.overall"
    label = "Overall Slot"
    LENGTH = ValueField("overall", "Overall length", "mm", "distance")

    def centres(self, second, r=None):
        e1 = self.points[0]
        length = math.dist(e1, second)
        if r is None or 2 * r >= length - 1e-9:
            return None
        ux, uy = unit(second[0] - e1[0], second[1] - e1[1])
        return (e1[0] + r * ux, e1[1] + r * uy), (second[0] - r * ux, second[1] - r * uy)

    def centreline(self, c1, c2, r):
        ux, uy = unit(c2[0] - c1[0], c2[1] - c1[1])
        return (c1[0] - r * ux, c1[1] - r * uy), (c2[0] + r * ux, c2[1] + r * uy)

    def join_centreline(self, l3, a1, a2) -> None:
        sketch = self.editor.sketch
        sketch.add_constraint("coincident", [f"{a1}.center", l3])
        sketch.add_constraint("coincident", [f"{a2}.center", l3])
        sketch.add_constraint("coincident", [f"{l3}.start", a1])
        sketch.add_constraint("coincident", [f"{l3}.end", a2])
        self.place_ref(0, f"{l3}.start")
        self.place_ref(1, f"{l3}.end", l3, self.point_ref_of(self.snaps[0]) or ANCHOR)


class CenterPointSlotTool(_StraightSlotTool):
    tool_id = "slot.center_point"
    label = "Center Point Slot"
    LENGTH = ValueField("half_length", "Half-length", "mm", "distance")

    def centres(self, second, r=None):
        m = self.points[0]
        if math.dist(m, second) < 1e-9:
            return None
        return (2 * m[0] - second[0], 2 * m[1] - second[1]), second

    def width_from(self, cursor):
        m, b = self.points[0], self.points[1]
        return _line_distance(cursor, m, b)

    def rubber_band(self) -> list[tuple]:
        return super().rubber_band() + [("point", self.points[0])]

    def join_centreline(self, l3, a1, a2) -> None:
        sketch = self.editor.sketch
        sketch.add_constraint("coincident", [f"{l3}.start", f"{a1}.center"], badge=False)
        sketch.add_constraint("coincident", [f"{l3}.end", f"{a2}.center"], badge=False)
        line = sketch.entities[l3]
        point = sketch.add_point(((line.start[0] + line.end[0]) / 2.0, (line.start[1] + line.end[1]) / 2.0), "construction")
        sketch.add_constraint("midpoint", [point.id, l3])
        self._centre_point = point.id
        self.place_ref(0, point.id)
        self.place_ref(1, f"{l3}.end", l3, self.point_ref_of(self.snaps[0]) or ANCHOR)  # level with the centre: the centreline is horizontal

    def length_target(self, l3, offset):
        return {"half_length": ("distance", [self._centre_point, f"{l3}.end"], 0, offset)}


# ---------------------------------------------------------------------------- curved slots


class _CurvedSlotTool(_SlotTool):
    CLICKS = 4

    def path(self, cursor: Point2 | None) -> tuple[Point2, float, float, float, bool] | None:
        """The path arc (centre, radius, start, end counter-clockwise) and whether the first end centre is its start."""
        raise NotImplementedError

    def width_from(self, cursor):
        found = self.path(None)
        if found is None:
            return 0.0
        centre, radius = found[0], found[1]
        return abs(math.dist(cursor, centre) - radius)

    def outline(self, cursor):
        found = self.path(None)
        r = self.half_width(cursor)
        if found is None or r is None or r < DEGENERATE_LENGTH or r > found[1] - DEGENERATE_LENGTH:  # decision 338
            return None
        centre, radius, a0, a1, _first_is_start = found
        return found, r, curved_slot_outline(centre, radius, a0, a1, r)

    def rubber_band(self) -> list[tuple]:
        if self.stage < 3:
            return self.path_band()
        found = self.outline(self.cursor)
        if found is None:
            return self.path_band()
        return [("arc", *a) for a in found[2][1:]]

    def path_band(self) -> list[tuple]:
        return []

    def build(self) -> bool:
        found = self.outline(self.points[3])
        if found is None:
            if self.path(None) is not None:
                r = self.half_width(self.points[3])
                if r is not None and r < DEGENERATE_LENGTH:  # decision 338: too thin to be a slot at all
                    self.say("The slot is too narrow to make; make it wider")
                else:
                    self.say("The slot is wider than its arc's radius allows; make it narrower")
            return False
        (centre, radius, a0, a1, first_is_start), w, arcs = found
        sketch = self.editor.sketch
        linetype = self.new_linetype
        path = sketch.add_arc(*arcs[0], "construction")
        members = [sketch.add_arc(*a, linetype) for a in arcs[1:]]
        sketch.add_constraint("slot_arc", [path.id, *(m.id for m in members)])
        self.join_path(path.id, first_is_start)
        mid = (a0 + a1) / 2.0
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        cap = arcs[3]
        self.add_typed_dimensions(self.typed_items(), {
            "distance": ("distance", [f"{path.id}.start", f"{path.id}.end"], 0, (-math.cos(mid) * gap, -math.sin(mid) * gap)),
            "radius": ("radius", [path.id], 0, (0.6 * radius * math.cos(mid), 0.6 * radius * math.sin(mid))),
            "angle": ("sweep", [path.id], 0, (0.4 * radius * math.cos(mid), 0.4 * radius * math.sin(mid))),
            "width": ("diameter", [members[2].id], 0, ((w + gap) * math.cos(cap[2] + math.pi / 2), (w + gap) * math.sin(cap[2] + math.pi / 2))),
        })
        return True

    def join_path(self, path_id: str, first_is_start: bool) -> None:
        raise NotImplementedError


class ThreePointArcSlotTool(_CurvedSlotTool):
    tool_id = "slot.3point_arc"
    label = "3-Point Arc Slot"
    STAGE_FIELDS = {1: (ValueField("distance", "Distance", "mm", "distance"),), 3: (WIDTH,)}

    def path(self, cursor):
        return arc_through(self.points[0], self.points[2], self.points[1]) if self.stage >= 3 else None

    def place(self, point, snap) -> None:
        if self.stage == 2 and (point is None or arc_through(self.points[0], point, self.points[1]) is None):
            self.say("The three points are in a line; move the point on the arc off the line between the centres")
            return
        super().place(point, snap)

    def current_path(self, cursor):
        if self.stage == 2 and cursor is not None:
            return arc_through(self.points[0], cursor, self.points[1])
        if self.stage >= 3:
            return arc_through(self.points[0], self.points[2], self.points[1])
        return None

    def path_band(self) -> list[tuple]:
        if self.stage == 1:
            return [("dashed_line", self.points[0], self.cursor)] if self.cursor != self.points[0] else []
        found = self.current_path(self.cursor)
        if found is None:
            return [("dashed_line", self.points[0], self.points[1])]
        centre, r, a0, a1, _ = found
        return [("arc", centre, r, a0, a1)]

    def update_live(self, stage, cursor) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        if stage == 1:
            self.boxes.set_live("distance", math.dist(self.points[0], cursor))
        elif stage == 3:
            self.width_live(cursor)

    def constrained_point(self, stage, raw):
        if stage == 1:
            return length_angle_point(self.points[0], raw, self.value("distance"), None)
        if stage == 3:
            return self.constrained_width_point(raw)
        return None

    def snap_for(self, stage, event):
        if stage == 2:
            return event.plane_point or self.cursor or self.points[-1], None  # the point on the arc only shapes it (U15)
        return super().snap_for(stage, event)

    def join_path(self, path_id, first_is_start) -> None:
        role0, role1 = ("start", "end") if first_is_start else ("end", "start")
        self.place_ref(0, f"{path_id}.{role0}")
        self.place_ref(1, f"{path_id}.{role1}")


class CenterPointArcSlotTool(_CurvedSlotTool):
    tool_id = "slot.center_point_arc"
    label = "Center Point Arc Slot"
    STAGE_FIELDS = {1: (ValueField("radius", "Radius", "mm", "radius"),), 2: (ValueField("angle", "Angle", "deg", "sweep"),), 3: (WIDTH,)}

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.sweep = 0.0
        self._last_angle: float | None = None
        self.final_sweep = 0.0

    def reset(self) -> None:
        super().reset()
        self.sweep, self._last_angle, self.final_sweep = 0.0, None, 0.0

    def _start_angle(self) -> float:
        c, p = self.points[0], self.points[1]
        return math.atan2(p[1] - c[1], p[0] - c[0])

    def follow(self, point: Point2) -> None:
        """The Center Point Arc's rule: the cursor's turn round the centre since the last move adds to the sweep (U15)."""
        c = self.points[0]
        angle = math.atan2(point[1] - c[1], point[0] - c[0])
        if self._last_angle is None:
            self._last_angle = self._start_angle()
        step = (angle - self._last_angle + math.pi) % TWO_PI - math.pi
        self._last_angle = angle
        self.sweep = max(-(TWO_PI - FULL_TURN_MARGIN), min(TWO_PI - FULL_TURN_MARGIN, self.sweep + step))

    def current_sweep(self) -> float:
        typed = self.value("angle")
        sweep = self.sweep if self.stage == 2 else self.final_sweep
        if typed is None:
            return sweep
        return math.radians(typed) * (1.0 if sweep >= 0 else -1.0)

    def path(self, cursor):
        if self.stage < 3:
            return None
        return self._path_now()

    def _path_now(self):
        if self.stage < 2:
            return None
        sweep = self.current_sweep()
        if abs(sweep) < 1e-6:
            return None
        c, radius, a0 = self.points[0], math.dist(self.points[0], self.points[1]), self._start_angle()
        if sweep > 0:
            return c, radius, a0, a0 + sweep, True
        return c, radius, a0 + sweep, a0, False  # drawn clockwise: stored with its ends swapped

    def path_band(self) -> list[tuple]:
        c = self.points[0]
        if self.stage == 1:
            return [("point", c)] + ([("dashed_line", c, self.cursor)] if self.cursor != c else [])
        found = self._path_now()
        items = [("point", c), ("dashed_line", c, self.points[1])]
        if found is not None:
            items.append(("arc", *found[:4]))
        return items

    def move(self, event) -> bool:
        if self.stage == 2 and event.plane_point is not None:
            self.track(event)
            self.follow(event.plane_point)
        return super().move(event)

    def snap_for(self, stage, event):
        if stage == 0:
            return self.find_snap(event, placing="center")
        if stage == 2:
            return event.plane_point or self.cursor or self.points[-1], None  # the sweep follows the cursor's travel
        return super().snap_for(stage, event)

    def update_live(self, stage, cursor) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        if stage == 1:
            self.boxes.set_live("radius", math.dist(self.points[0], cursor))
        elif stage == 2:
            self.boxes.set_live("angle", math.degrees(abs(self.sweep)))
        elif stage == 3:
            self.width_live(cursor)

    def constrained_point(self, stage, raw):
        if stage == 1:
            return length_angle_point(self.points[0], raw, self.value("radius"), None)
        if stage == 2 and self.value("angle") is not None:
            c, radius, a0 = self.points[0], math.dist(self.points[0], self.points[1]), self._start_angle()
            sweep = self.current_sweep()
            return (c[0] + radius * math.cos(a0 + sweep), c[1] + radius * math.sin(a0 + sweep))
        if stage == 3:
            return self.constrained_width_point(raw)
        return None

    def place(self, point, snap) -> None:
        if self.stage == 2:
            if point is not None and self.value("angle") is None:
                self.follow(point)
            self.final_sweep = self.current_sweep() if self.value("angle") is None else self.sweep
            if abs(self.current_sweep()) < 1e-6:
                return
        super().place(point, snap)

    def join_path(self, path_id, first_is_start) -> None:
        self.place_ref(0, f"{path_id}.center", path_id)
        self.place_ref(1, f"{path_id}.{'start' if first_is_start else 'end'}")

    def extras(self) -> dict:
        return {"sweep": math.degrees(self.final_sweep)}  # the cursor's travel round the centre (item E5b)

    def load_extras(self, given: dict) -> None:
        self.final_sweep = math.radians(float(given.get("sweep", 0.0)))


SLOT_TOOLS = {t.tool_id: t for t in (CenterToCenterSlotTool, OverallSlotTool, CenterPointSlotTool, ThreePointArcSlotTool, CenterPointArcSlotTool)}
