"""Chunk 4 item 10: Ellipse (reference 5.6; spike C; departure 6).

The centre, the first axis's end (boxes Major and Angle: its length from
the centre and its angle to the sketch X axis), then a point on the
ellipse or a typed Minor (the other half-axis); the tool keeps running for
the next one until Enter or Esc (5.6 "repeat; Enter ends").

The ellipse comes with two construction half-axis lines from its centre
(departure 6), their starts on the centre (badge-less) and their outer
ends held on the ellipse by ``ellipse_major`` and ``ellipse_minor``
(spike C: dof 5, clean); each shows the point-on-curve coincident badge at
the line's outer end (departure 22). A typed Major, Angle and Minor become
the first line's length and angle and the second line's length. When the
second half-axis comes out longer than the first, the second is the
ellipse's major axis (the model keeps major >= minor) and the first line
is held as the minor one. The centre and the first axis's end take their
snaps' constraints; the third click on an existing point puts that point
on the ellipse.
"""

from __future__ import annotations

import math

from jjcad.core.sketch.value_boxes import ValueField
from jjcad.plugins.sketch.staged import StagedTool, length_angle_point, unit
from jjcad.plugins.sketch.tools import ANCHOR, DIMENSION_GAP_PIXELS, LINE_LIMIT, X_AXIS, polar_degrees

Point2 = tuple[float, float]


def ellipse_through(centre: Point2, axis_end: Point2, point: Point2 | None, second: float | None = None) -> tuple[float, float, float, float] | None:
    """(first half-axis, second half-axis, the first axis's angle, the second axis's angle) of the ellipse
    with the first axis to ``axis_end`` through ``point`` (or with the typed ``second`` half-axis)."""
    a = math.dist(centre, axis_end)
    if a < 1e-9:
        return None
    ux, uy = unit(axis_end[0] - centre[0], axis_end[1] - centre[1])
    theta = math.atan2(uy, ux)
    if second is None:
        if point is None:
            return None
        x = (point[0] - centre[0]) * ux + (point[1] - centre[1]) * uy
        y = (point[0] - centre[0]) * -uy + (point[1] - centre[1]) * ux
        b = abs(y) / math.sqrt(1.0 - (x / a) ** 2) if abs(x) < a * 0.999 else abs(y)
    else:
        b = second
    if b < 1e-9:
        return None
    return a, b, theta, theta + math.pi / 2.0


def ellipse_model(a: float, b: float, theta: float) -> tuple[float, float, float, bool]:
    """(major, minor, angle, whether the first axis is the major one), the major axis's angle such
    that the first axis's end is the positive end of its half-axis (PlaneGCS's positive minor end
    is the major direction turned +90 degrees)."""
    if a >= b:
        return a, b, theta, True
    return b, a, theta - math.pi / 2.0, False


class EllipseTool(StagedTool):
    tool_id = "ellipse"
    label = "Ellipse"
    COMMIT_LABEL = "Ellipse"
    CLICKS = 3
    STAGE_FIELDS = {1: (ValueField("major", "Major", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle")), 2: (ValueField("minor", "Minor", "mm", "distance"),)}

    def snap_for(self, stage, event):
        if stage == 0:
            return self.find_snap(event, placing="center")
        return super().snap_for(stage, event)

    def update_live(self, stage, cursor) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        c = self.points[0]
        if stage == 1:
            dx, dy = cursor[0] - c[0], cursor[1] - c[1]
            self.boxes.set_live("major", math.hypot(dx, dy))
            self.boxes.set_live("angle", polar_degrees(dx, dy) if math.hypot(dx, dy) > 1e-12 else 0.0)
        elif stage == 2:
            found = ellipse_through(c, self.points[1], cursor)
            if found is not None:
                self.boxes.set_live("minor", found[1])

    def constrained_point(self, stage, raw):
        if stage == 1:
            return length_angle_point(self.points[0], raw, self.value("major"), self.value("angle"))
        if stage == 2 and self.value("minor") is not None:
            found = ellipse_through(self.points[0], self.points[1], None, self.value("minor"))
            if found is not None:
                return (self.points[0][0] + found[1] * math.cos(found[3]), self.points[0][1] + found[1] * math.sin(found[3]))
        return None

    def snap_point_is_on(self) -> bool:
        return self.value("minor") is None

    def current(self, cursor):
        if self.stage < 2 or cursor is None:
            return None
        return ellipse_through(self.points[0], self.points[1], cursor, self.value("minor"))

    def rubber_band(self) -> list[tuple]:
        c = self.points[0]
        if self.stage == 1:
            return [("point", c)] + ([("dashed_line", c, self.cursor)] if self.cursor != c else [])
        found = self.current(self.cursor)
        items = [("point", c), ("dashed_line", c, self.points[1])]
        if found is not None:
            a, b, theta, phi = found
            items.append(("dashed_line", c, (c[0] + b * math.cos(phi), c[1] + b * math.sin(phi))))
            steps = 72
            ux, uy, vx, vy = math.cos(theta), math.sin(theta), math.cos(phi), math.sin(phi)
            items.append(("polyline", [(c[0] + a * math.cos(t) * ux + b * math.sin(t) * vx, c[1] + a * math.cos(t) * uy + b * math.sin(t) * vy)
                                       for t in (2 * math.pi * i / steps for i in range(steps + 1))]))
        return items

    def build(self) -> bool:
        found = ellipse_through(self.points[0], self.points[1], self.points[2], self.value("minor"))
        if found is None:
            self.say("The point is on the first axis; move it off the axis to give the ellipse its width")
            return False
        a, b, theta, phi = found
        c = self.points[0]
        # its two half-axes are construction lines: each the Line's least length (decision 342; the review's round 2)
        major = self.value("major")  # a typed Major (stage 1's) drives its half-axis after the places (S140 (2), decision 342)
        if (
            self.too_small(c, self.points[1], typed=self.stage_typed(1), limit=LINE_LIMIT)
            or self.too_small(c, (c[0] + b, c[1]), typed=self.typed_size("minor"), limit=LINE_LIMIT)
            or (self.given is not None and major is not None and major < LINE_LIMIT)
        ):
            return False
        major, minor, angle, first_is_major = ellipse_model(a, b, theta)
        sketch = self.editor.sketch
        ellipse = sketch.add_ellipse(c, major, minor, angle, self.new_linetype)
        first_end = self.points[1]
        # the second half-axis line goes to the positive end of the other half-axis
        if first_is_major:
            second_end = (c[0] + b * math.cos(phi), c[1] + b * math.sin(phi))
        else:
            second_end = (c[0] + b * math.cos(angle), c[1] + b * math.sin(angle))
        l1 = sketch.add_line(c, first_end, "construction")
        l2 = sketch.add_line(c, second_end, "construction")
        for line in (l1, l2):
            sketch.add_constraint("coincident", [f"{line.id}.start", f"{ellipse.id}.center"], badge=False)
        major_line, minor_line = (l1, l2) if first_is_major else (l2, l1)
        sketch.add_constraint("ellipse_major", [ellipse.id, f"{major_line.id}.end"])
        sketch.add_constraint("ellipse_minor", [ellipse.id, f"{minor_line.id}.end"])
        ref0 = self.point_ref_of(self.snaps[0])
        if ref0 is not None:
            sketch.add_constraint("coincident", [ref0, f"{ellipse.id}.center"], badge=False)
        elif self.snaps[0] is not None:
            self.apply_snap(self.snaps[0], f"{ellipse.id}.center", ellipse.id)
        self.apply_snap(self.snaps[1], f"{l1.id}.end", l1.id, ref0 or ANCHOR)
        on = self.point_ref_of(self.snaps[2])
        if on is not None and self.snap_point_is_on():
            sketch.add_constraint("coincident", [on, ellipse.id])
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        ux, uy = unit(first_end[0] - c[0], first_end[1] - c[1])
        vx, vy = unit(second_end[0] - c[0], second_end[1] - c[1])
        t = polar_degrees(ux, uy)
        bisector = math.radians(t / 2.0 if t <= 180.0 else t / 2.0 + 180.0)
        reach = (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_typed_dimensions(self.typed_items(), {
            "major": ("distance", [f"{l1.id}.start", f"{l1.id}.end"], 0, (-uy * gap, ux * gap)),
            "angle": ("angle", [X_AXIS, l1.id], 0, (reach * math.cos(bisector), reach * math.sin(bisector))),
            "minor": ("distance", [f"{l2.id}.start", f"{l2.id}.end"], 0, (vy * gap, -vx * gap)),
        })
        return True


ELLIPSE_TOOLS = {EllipseTool.tool_id: EllipseTool}
