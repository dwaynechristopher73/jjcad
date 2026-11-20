"""Chunk 4 item 10: Polygon in its three modes (reference 5.5; U14; spike C;
departures 7 and 20).

- **Circumscribed:** the centre, then a click that orients it; the cursor
  (or the typed Radius, its direction from the cursor) is the midpoint of
  the first side, so the sides' midpoints lie on the radius's circle.
  Boxes: Radius, Sides.
- **Inscribed:** the centre, then a vertex (or the typed Radius): the
  vertices lie on the circle. Boxes: Radius, Sides.
- **Edge:** the first side's two ends (boxes Length, Angle), then a click
  on the side the polygon goes (box Sides).

Each makes n lines chained by badge-less coincidents, a construction centre
point (departure 7) and one ``polygon`` composite constraint over the
centre and the lines, with one badge at the centre (U14; spike C: equal
centre distances and equal sides, hexagon dof 4 with the centre free).
Deleting the badge leaves free lines. A typed Radius becomes a distance
from the centre to the first side (Circumscribed) or to its first vertex
(Inscribed); Length and Angle become the first side's length and its
angle to the sketch X axis. The Sides box (a count, never a dimension)
starts at 6 and then at the last count placed while the tool runs
(departure 20). The centre and the vertices take their snaps' constraints
like a line's ends; Circumscribed's orienting click on an existing point
makes it the first side's midpoint, and any other snap there only places.
"""

from __future__ import annotations

import math

from jjcad.core.sketch.value_boxes import COUNT, ValueField
from jjcad.plugins.sketch.staged import StagedTool, length_angle_point, unit
from jjcad.plugins.sketch.tools import ANCHOR, DIMENSION_GAP_PIXELS, LINE_LIMIT, X_AXIS, polar_degrees

Point2 = tuple[float, float]
DEFAULT_SIDES = 6
SIDES = ValueField("sides", "Sides", COUNT, "")


def regular_vertices(centre: Point2, n: int, radius: float, phase: float, step_sign: float = 1.0) -> list[Point2]:
    """The n vertices on the circle of ``radius``, the first at angle ``phase``, counter-clockwise (``step_sign`` -1: clockwise)."""
    return [(centre[0] + radius * math.cos(phase + step_sign * 2 * math.pi * i / n),
             centre[1] + radius * math.sin(phase + step_sign * 2 * math.pi * i / n)) for i in range(n)]


def edge_polygon(p0: Point2, p1: Point2, n: int, side: Point2) -> tuple[Point2, list[Point2]] | None:
    """The regular n-gon with its first side from ``p0`` to ``p1`` on the side of ``side``: (centre, vertices from p0)."""
    s = math.dist(p0, p1)
    if s < 1e-9:
        return None
    ux, uy = unit(p1[0] - p0[0], p1[1] - p0[1])
    left = (-uy, ux)
    sign = 1.0 if (side[0] - p0[0]) * left[0] + (side[1] - p0[1]) * left[1] >= 0 else -1.0
    apothem = s / (2.0 * math.tan(math.pi / n))
    mid = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)
    centre = (mid[0] + sign * apothem * left[0], mid[1] + sign * apothem * left[1])
    radius = math.dist(centre, p0)
    phase = math.atan2(p0[1] - centre[1], p0[0] - centre[0])
    verts = regular_vertices(centre, n, radius, phase, sign)  # centre on the left: p0 to p1 runs counter-clockwise
    verts[0], verts[1] = p0, p1  # the first side exactly on the two clicks
    return centre, verts


class _PolygonTool(StagedTool):
    COMMIT_LABEL = "Polygon"

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.sides = DEFAULT_SIDES

    def side_count(self) -> int:
        return int(round(self.live_value("sides", self.sides)))

    def extras(self) -> dict:
        self._placing = self.side_count()  # the Sides box's count (a count, never a dimension)
        return {"sides": self._placing}

    def load_extras(self, given: dict) -> None:
        self.sides = int(given.get("sides", DEFAULT_SIDES))

    def placed(self) -> None:
        self.sides = self._placing  # the next polygon starts at the last count placed (departure 20)

    _placing = DEFAULT_SIDES

    def snap_for(self, stage, event):
        if stage == 0:
            return self.find_snap(event, placing="center" if self.CENTRED else "point")
        return super().snap_for(stage, event)

    CENTRED = True

    def vertices(self, cursor: Point2) -> tuple[Point2, list[Point2]] | None:
        raise NotImplementedError

    def rubber_band(self) -> list[tuple]:
        found = self.vertices(self.cursor) if self.stage >= 1 else None
        if found is None:
            return [("point", self.points[0])] if self.CENTRED else []
        centre, verts = found
        n = len(verts)
        return [("line", verts[i], verts[(i + 1) % n]) for i in range(n)] + [("point", centre)]

    def _make(self, centre: Point2, verts: list[Point2]) -> tuple[list[str], str]:
        """The lines, their joints, the construction centre point and the composite (one badge)."""
        sketch = self.editor.sketch
        n = len(verts)
        lines = [sketch.add_line(verts[i], verts[(i + 1) % n], self.new_linetype) for i in range(n)]
        for i in range(n):
            sketch.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % n].id}.start"], badge=False)
        point = sketch.add_point(centre, "construction")
        sketch.add_constraint("polygon", [point.id, *(line.id for line in lines)])
        self.sides = n
        return [line.id for line in lines], point.id

    def _centre_snap(self, point_id: str) -> None:
        snap = self.snaps[0]
        ref = self.point_ref_of(snap)
        if ref is not None:
            self.editor.sketch.add_constraint("coincident", [ref, point_id], badge=False)
        else:
            self.apply_snap(snap, point_id)


class _CentredPolygonTool(_PolygonTool):
    STAGE_FIELDS = {1: (ValueField("radius", "Radius", "mm", "distance"), SIDES)}
    INSCRIBED = False

    def update_live(self, stage, cursor) -> None:
        if self.boxes is not None and self.boxes.shown and stage == 1:
            self.boxes.set_live("radius", math.dist(self.points[0], cursor))
            self.boxes.set_live("sides", self.sides)

    def constrained_point(self, stage, raw):
        radius = self.value("radius")
        if stage != 1 or radius is None:
            return None
        return length_angle_point(self.points[0], raw, radius, None)

    def vertices(self, cursor):
        centre = self.points[0]
        if cursor is None or math.dist(centre, cursor) < 1e-9:
            return None
        n = self.side_count()
        angle = math.atan2(cursor[1] - centre[1], cursor[0] - centre[0])
        r = math.dist(centre, cursor)
        if self.INSCRIBED:
            return centre, regular_vertices(centre, n, r, angle)
        return centre, regular_vertices(centre, n, r / math.cos(math.pi / n), angle - math.pi / n)  # the cursor is the first side's midpoint

    def build(self) -> bool:
        found = self.vertices(self.points[1])
        # its first side, a line: the Line's least length (decision 342)
        if found is None or self.too_small(found[1][0], found[1][1], typed=self.typed_size("radius") or self.typed_size("length"), limit=LINE_LIMIT):
            return False
        centre, verts = found
        lines, point_id = self._make(centre, verts)
        self._centre_snap(point_id)
        snap = self.snaps[1]
        if self.INSCRIBED:
            self.apply_snap(snap, f"{lines[0]}.start", anchor_point=point_id)
        elif self.point_ref_of(snap) is not None:
            self.editor.sketch.add_constraint("midpoint", [self.point_ref_of(snap), lines[0]])
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        ux, uy = unit(self.points[1][0] - centre[0], self.points[1][1] - centre[1])
        refs = [point_id, f"{lines[0]}.start"] if self.INSCRIBED else [point_id, lines[0]]
        self.add_typed_dimensions(self.typed_items(), {"radius": ("distance", refs, 0, (-uy * gap, ux * gap))})
        return True


class CircumscribedPolygonTool(_CentredPolygonTool):
    tool_id = "polygon.circumscribed"
    label = "Circumscribed Polygon"


class InscribedPolygonTool(_CentredPolygonTool):
    tool_id = "polygon.inscribed"
    label = "Inscribed Polygon"
    INSCRIBED = True


class EdgePolygonTool(_PolygonTool):
    tool_id = "polygon.edge"
    label = "Edge Polygon"
    CLICKS = 3
    CENTRED = False
    STAGE_FIELDS = {1: (ValueField("length", "Length", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle")), 2: (SIDES,)}

    def update_live(self, stage, cursor) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        if stage == 1:
            dx, dy = cursor[0] - self.points[0][0], cursor[1] - self.points[0][1]
            self.boxes.set_live("length", math.hypot(dx, dy))
            self.boxes.set_live("angle", polar_degrees(dx, dy) if math.hypot(dx, dy) > 1e-12 else 0.0)
        elif stage == 2:
            self.boxes.set_live("sides", self.sides)

    def constrained_point(self, stage, raw):
        if stage == 1:
            return length_angle_point(self.points[0], raw, self.value("length"), self.value("angle"))
        if stage == 2 and self.value("sides") is not None and raw is not None:
            return raw  # Enter with Sides typed: the cursor's side
        return None

    def snap_for(self, stage, event):
        if stage == 2:
            return event.plane_point or self.cursor or self.points[-1], None  # the side click only chooses the side
        return super().snap_for(stage, event)

    def places_geometry(self, stage: int) -> bool:
        return stage != 2  # the third click only chooses the side

    def vertices(self, cursor):
        if self.stage == 1:
            return None
        return edge_polygon(self.points[0], self.points[1], self.side_count(), cursor) if cursor is not None else None

    def rubber_band(self) -> list[tuple]:
        if self.stage == 1:
            return [("line", self.points[0], self.cursor)] if self.cursor != self.points[0] else []
        return super().rubber_band()

    def build(self) -> bool:
        found = edge_polygon(self.points[0], self.points[1], self.side_count(), self.points[2])
        if found is None or self.too_small(found[1][0], found[1][1], typed=self.typed_size("length"), limit=LINE_LIMIT):  # decision 342
            return False
        centre, verts = found
        lines, _point_id = self._make(centre, verts)
        first, second = self.snaps[0], self.snaps[1]
        ref0 = self.point_ref_of(first)
        if ref0 is not None:
            self.editor.sketch.add_constraint("coincident", [ref0, f"{lines[0]}.start"], badge=False)
        else:
            self.apply_snap(first, f"{lines[0]}.start")
        self.apply_snap(second, f"{lines[0]}.end", lines[0], ref0 or ANCHOR)
        p0, p1 = self.points[0], self.points[1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        outward = (centre[0] - (p0[0] + p1[0]) / 2.0, centre[1] - (p0[1] + p1[1]) / 2.0)
        ox, oy = unit(-outward[0], -outward[1])
        theta = polar_degrees(dx, dy)
        bisector = math.radians(theta / 2.0 if theta <= 180.0 else theta / 2.0 + 180.0)
        reach = (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_typed_dimensions(self.typed_items(), {
            "length": ("distance", [f"{lines[0]}.start", f"{lines[0]}.end"], 0, (ox * gap, oy * gap) if length > 1e-12 else (0.0, gap)),
            "angle": ("angle", [X_AXIS, lines[0]], 0, (reach * math.cos(bisector), reach * math.sin(bisector))),
        })
        return True


POLYGON_TOOLS = {t.tool_id: t for t in (CircumscribedPolygonTool, InscribedPolygonTool, EdgePolygonTool)}
