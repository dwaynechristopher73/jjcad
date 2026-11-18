"""Chunk 4 item 9: the arcs (reference 5.4; U12, U15; spike C).

Registered through API 1.6 as sketch tools and grouped through API 1.9
``register_tool_subtype`` as the Create panel's Arc dropdown and the
palette's Feature Options. They snap through the item 5 finders like Line.

- **3-Point Arc:** an endpoint, the other endpoint, a point on the arc. The
  bulge follows the cursor live on either side of the chord (U15); box
  Chord length after the first click (a distance dimension between the
  ends when typed).
- **Center Point Arc:** the centre, the first endpoint (it sets the
  radius), then the second endpoint: the sweep follows the cursor's travel
  round the centre, so moving clockwise draws a clockwise arc and going
  past a full turn is held just short of it (U15); box Angle, which
  becomes a ``sweep`` dimension (spike C: the end angle is set to the start
  plus the value before the solve, so a large change does not flip it).
  Arcs are stored counter-clockwise: one drawn clockwise has its ends
  swapped, its first endpoint being the arc's end.
- **Tangent Arc:** the first click must land on the end of a line or an
  arc (5.4: "endpoint on an existing curve"; a click elsewhere says so in
  plain English); the arc leaves that end along the curve, through the
  cursor or at a typed Radius; a badge-less coincident at the joint and a
  Tangent constraint (U12).
"""

from __future__ import annotations

import math

from jjcad.core.errors import coded
from jjcad.core.sketch.model import Arc, Line, SketchError
from jjcad.core.sketch.snaps import Snap
from jjcad.core.sketch.value_boxes import ValueField
from jjcad.plugins.sketch.shape_tools import circumcircle
from jjcad.plugins.sketch.tools import DIMENSION_GAP_PIXELS, SketchTool, need_places, place_param, tangent_arc, tangent_arc_with_radius
from jjcad.solver.backend import DEGENERATE_LENGTH

Point2 = tuple[float, float]
TWO_PI = 2.0 * math.pi
FULL_TURN_MARGIN = math.radians(0.5)  # the Center Point Arc's sweep stops this short of a full turn


def _unit(dx: float, dy: float) -> Point2:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-12 else (1.0, 0.0)


def arc_through(p0: Point2, mid: Point2, p1: Point2) -> tuple[Point2, float, float, float, bool] | None:
    """The arc from ``p0`` to ``p1`` through ``mid``, stored counter-clockwise:
    (centre, radius, start angle, end angle, whether ``p0`` is the start)."""
    found = circumcircle(p0, mid, p1)
    if found is None:
        return None
    (cx, cy), r = found
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    a1 = math.atan2(p1[1] - cy, p1[0] - cx)
    am = math.atan2(mid[1] - cy, mid[0] - cx)
    ccw = (a1 - a0) % TWO_PI
    if (am - a0) % TWO_PI < ccw:  # counter-clockwise from p0 to p1 passes the mid point
        return (cx, cy), r, a0, a0 + ccw, True
    return (cx, cy), r, a1, a1 + (TWO_PI - ccw), False


# ---------------------------------------------------------------------------- 3-Point


class ThreePointArcTool(SketchTool):
    tool_id = "arc.3point"
    label = "3-Point Arc"
    FIELDS = (ValueField("chord", "Chord length", "mm", "distance"),)

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.p0: Point2 | None = None
        self.p0_ref: str | None = None
        self.p0_snap: Snap | None = None
        self.p1: Point2 | None = None
        self.p1_snap: Snap | None = None
        self.chord: tuple[float, str] | None = None  # the typed Chord length: (value, text)

    def _reset(self) -> None:
        self.p0 = self.p0_ref = self.p0_snap = self.p1 = self.p1_snap = None
        self.chord = None
        self.snap_hit = None

    def _second_end(self, raw: Point2 | None) -> Point2 | None:
        length = self.constrained("chord")
        if length is None or self.p0 is None or self.p1 is not None:
            return None
        ux, uy = _unit(raw[0] - self.p0[0], raw[1] - self.p0[1]) if raw is not None else (1.0, 0.0)
        return (self.p0[0] + ux * length, self.p0[1] + uy * length)

    def current_arc(self):
        if self.p0 is None or self.p1 is None or self.cursor is None:
            return None
        return arc_through(self.p0, self.cursor, self.p1)

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.p0 is not None and self.p1 is None and self.cursor is not None:
            self.boxes.set_live("chord", math.dist(self.p0, self.cursor))

    def refresh(self) -> None:
        end = self._second_end(self.cursor_raw)
        if end is not None:
            self.cursor, self.snap_hit = end, None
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
            end = self._second_end(event.plane_point)
            if end is not None:
                self.cursor, self.snap_hit = end, None
            else:
                self.cursor, self.snap_hit = self.find_snap(event, anchor=self.p0, anchor_ref=self.p0_ref)
        else:
            self.cursor, self.snap_hit = event.plane_point, None  # the bulge follows the cursor (U15)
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
            if self.cursor is None or self.too_small(self.p0, self.cursor, typed=self.typed_size("chord")):
                if self.boxes is not None and not self.boxes.shown:
                    self.show_boxes()  # the first end is in: Chord length beside the cursor (5.4)
                return True
            if not self.check_boxes():
                return True
            self._place_second(self.cursor, self.snap_hit)
            return True
        self._add(event.plane_point)
        return True

    def _place_second(self, end: Point2, snap: Snap | None) -> None:
        typed = self.boxes.dimensioned() if self.boxes is not None and self.boxes.shown else []
        self.chord = (self.boxes.typed_value("chord"), typed[0][1].strip()) if typed else None
        self.p1, self.p1_snap = end, snap
        self.snap_hit = None
        self.hide_boxes()
        self.changed()

    def place_now(self) -> None:
        end = self._second_end(self.cursor_raw)
        if end is not None and self.p0 is not None and not self.too_small(self.p0, end, typed=self.typed_size("chord")):
            self._place_second(end, None)

    def _add(self, mid: Point2 | None) -> None:
        """The arc through ``mid`` by its operation (item E5b; ``build_given``); the tool then waits for the next one."""
        if self.p0 is None or self.p1 is None or mid is None:
            return
        if arc_through(self.p0, mid, self.p1) is None:
            self.say(self.IN_A_LINE)
            return
        places = [place_param(self.p0, self.p0_snap, self.p0_ref), place_param(self.p1, self.p1_snap), place_param(mid)]
        values = {"chord": self.chord[1]} if self.chord is not None else {}
        self._reset()
        self.operate(places, values)
        self.changed()

    IN_A_LINE = "The three points are in a line; move the third point off the chord"

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The 3-Point Arc operation (item E5b): the arc from the first place to the second through the third, each
        end's snap, the typed Chord length as a distance between its ends."""
        need_places(self.label, places, 3, "one end, the other end and a place on the arc")
        (p0, snap0), (p1, snap1), (mid, _snap) = places
        self.p0, self.p0_ref = p0, self.point_ref_of(snap0)
        self.p0_snap = snap0 if self.p0_ref is None else None
        self.p1, self.p1_snap = p1, snap1
        self.load_given_boxes(self.boxes)
        chord = self.constrained("chord")
        self.chord = (chord, str(self.given["values"]["chord"]).strip()) if chord is not None and self.given is not None else None
        found = arc_through(p0, mid, p1)
        if found is None:
            self.say(self.IN_A_LINE)
            return False
        centre, r, a0, a1, p0_is_start = found
        sketch = self.editor.sketch
        arc = sketch.add_arc(centre, r, a0, a1, self.new_linetype)
        role0, role1 = ("start", "end") if p0_is_start else ("end", "start")
        if self.p0_ref is not None:
            sketch.add_constraint("coincident", [self.p0_ref, f"{arc.id}.{role0}"], badge=False)
        elif self.p0_snap is not None:
            self.apply_snap(self.p0_snap, f"{arc.id}.{role0}")
        self.apply_snap(self.p1_snap, f"{arc.id}.{role1}", None, None)
        if self.chord is not None:
            value, text = self.chord
            dimension = sketch.add_dimension("distance", [f"{arc.id}.start", f"{arc.id}.end"], value, expr=text, dimension_id=self.session.document.allocate_dimension_id())
            mid_angle = (a0 + a1) / 2.0
            gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
            dimension.text_offset = (-math.cos(mid_angle) * gap, -math.sin(mid_angle) * gap)  # inside the chord, off the arc
        return "Arc"

    def cancel(self) -> None:
        self._reset()
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.p0 is not None and self.cursor is not None:
            if self.p1 is None:
                if self.cursor != self.p0:
                    items.append(("line", self.p0, self.cursor))
            else:
                found = self.current_arc()
                if found is not None:
                    centre, r, a0, a1, _ = found
                    items.append(("arc", centre, r, a0, a1))
                else:
                    items.append(("line", self.p0, self.p1))
        return items + self.snap_items()


# ---------------------------------------------------------------------------- Center Point


class CenterPointArcTool(SketchTool):
    tool_id = "arc.center"
    label = "Center Point Arc"
    FIELDS = (ValueField("angle", "Angle", "deg", "sweep"),)

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.center: Point2 | None = None
        self.center_ref: str | None = None
        self.center_snap: Snap | None = None
        self.first: Point2 | None = None
        self.first_snap: Snap | None = None
        self.sweep = 0.0  # signed radians, following the cursor's travel round the centre (U15)
        self._last_angle: float | None = None

    def _reset(self) -> None:
        self.center = self.center_ref = self.center_snap = self.first = self.first_snap = None
        self.sweep, self._last_angle = 0.0, None
        self.snap_hit = None

    @property
    def radius(self) -> float:
        return math.dist(self.center, self.first) if self.center is not None and self.first is not None else 0.0

    def _start_angle(self) -> float:
        return math.atan2(self.first[1] - self.center[1], self.first[0] - self.center[0])

    def follow(self, point: Point2) -> None:
        """Add the cursor's turn round the centre since the last move to the sweep."""
        angle = math.atan2(point[1] - self.center[1], point[0] - self.center[0])
        if self._last_angle is None:
            self._last_angle = self._start_angle()
        step = (angle - self._last_angle + math.pi) % TWO_PI - math.pi
        self._last_angle = angle
        self.sweep = max(-(TWO_PI - FULL_TURN_MARGIN), min(TWO_PI - FULL_TURN_MARGIN, self.sweep + step))

    def current_sweep(self) -> float:
        typed = self.constrained("angle")
        if typed is None:
            return self.sweep
        return math.radians(typed) * (1.0 if self.sweep >= 0 else -1.0)

    def current_arc(self) -> tuple[Point2, float, float, float] | None:
        """(centre, radius, start angle, end angle) as stored: counter-clockwise."""
        sweep = self.current_sweep()
        if self.first is None or abs(sweep) < 1e-6:
            return None
        a0 = self._start_angle()
        return (self.center, self.radius, a0, a0 + sweep) if sweep > 0 else (self.center, self.radius, a0 + sweep, a0)

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.first is not None:
            self.boxes.set_live("angle", math.degrees(abs(self.sweep)))

    def refresh(self) -> None:
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.center is None:
            self.center, snap = self.find_snap(event, placing="center")
            self.center_ref = self.point_ref_of(snap)
            self.center_snap = snap if self.center_ref is None else None
            self.snap_hit = None
            self.cursor = self.center
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        if self.center is None:
            self.cursor, self.snap_hit = self.find_snap(event, placing="center")
        elif self.first is None:
            self.cursor, self.snap_hit = self.find_snap(event)
        else:
            self.cursor, self.snap_hit = event.plane_point, None
            if self.cursor is not None:
                self.follow(self.cursor)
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
        if self.center is None or not click:
            return True
        if self.first is None:
            if self.cursor is None or self.too_small(self.center, self.cursor):
                return True  # the click that placed the centre
            self.first, self.first_snap = self.cursor, self.snap_hit
            self.snap_hit = None
            self.sweep, self._last_angle = 0.0, self._start_angle()
            self.show_boxes()  # the radius is set: Angle beside the cursor (5.4)
            self.changed()
            return True
        if not self.check_boxes():
            return True
        if event.plane_point is not None:
            self.follow(event.plane_point)
        self._add()
        return True

    def place_now(self) -> None:
        self._add()

    def _add(self) -> None:
        """The arc by its operation (item E5b; ``build_given``): the centre, the first end and the sweep the cursor
        travelled; the tool then waits for the next one."""
        found = self.current_arc()
        if found is None or self.center is None or self.first is None:
            return
        centre, r, _a0, _a1 = found
        if self.too_small(centre, (centre[0] + r, centre[1])):
            return
        places = [place_param(self.center, self.center_snap, self.center_ref), place_param(self.first, self.first_snap)]
        values, sweep = self.typed_texts(), math.degrees(self.sweep)
        self.hide_boxes()
        self._reset()
        self.operate(places, values, sweep=sweep)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Center Point Arc operation (item E5b): the arc about the first place from the second, through ``sweep``
        degrees (signed: clockwise below zero, stored with its ends swapped), or the typed Angle on that side; the
        centre's and the first end's snaps, the typed Angle as a sweep dimension."""
        need_places(self.label, places, 2, "the centre and the first end")
        (center, center_snap), (first, first_snap) = places
        self.center, self.center_ref = center, self.point_ref_of(center_snap)
        self.center_snap = center_snap if self.center_ref is None else None
        self.first, self.first_snap = first, first_snap
        self.sweep = math.radians(float(self.given.get("sweep", 0.0))) if self.given is not None else 0.0
        self.load_given_boxes(self.boxes)
        found = self.current_arc()
        if found is None or self.too_small(found[0], (found[0][0] + found[1], found[0][1])):
            self.say(f"{self.label}: give the first end away from the centre and a sweep, or an Angle")
            return False
        centre, r, a0, a1 = found
        clockwise = self.current_sweep() < 0
        sketch = self.editor.sketch
        arc = sketch.add_arc(centre, r, a0, a1, self.new_linetype)
        if self.center_ref is not None:
            sketch.add_constraint("coincident", [self.center_ref, f"{arc.id}.center"], badge=False)
        elif self.center_snap is not None:
            self.apply_snap(self.center_snap, f"{arc.id}.center", arc.id)
        first_role = "end" if clockwise else "start"  # drawn clockwise: stored with its ends swapped
        first_ref = self.point_ref_of(self.first_snap)
        if first_ref is not None:
            sketch.add_constraint("coincident", [first_ref, f"{arc.id}.{first_role}"], badge=False)
        elif self.first_snap is not None:
            self.apply_snap(self.first_snap, f"{arc.id}.{first_role}")
        mid = (a0 + a1) / 2.0
        reach = 0.6 * r
        self.add_box_dimensions({"angle": ("sweep", [arc.id], 0, (reach * math.cos(mid), reach * math.sin(mid)))})
        return "Arc"

    def cancel(self) -> None:
        self._reset()
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.center is not None and self.cursor is not None:
            items.append(("point", self.center))
            if self.first is None:
                if self.cursor != self.center:
                    items.append(("dashed_line", self.center, self.cursor))
            else:
                found = self.current_arc()
                items.append(("dashed_line", self.center, self.first))
                if found is not None:
                    centre, r, a0, a1 = found
                    items.append(("arc", centre, r, a0, a1))
        return items + self.snap_items()


# ---------------------------------------------------------------------------- Tangent


class TangentArcTool(SketchTool):
    tool_id = "arc.tangent"
    label = "Tangent Arc"
    FIELDS = (ValueField("radius", "Radius", "mm", "radius"),)
    NOT_ON_AN_END = "Tangent Arc starts on the end of a line or an arc; click one"

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.start: Point2 | None = None
        self.start_ref: str | None = None
        self.curve: str | None = None
        self.direction: Point2 | None = None
        self.arc_def = None

    def _reset(self) -> None:
        self.start = self.start_ref = self.curve = self.direction = self.arc_def = None
        self.snap_hit = None

    def direction_at(self, ref: str) -> Point2 | None:
        """Leaving a line's or an arc's end along it, away from the curve."""
        sketch = self.editor.sketch
        entity = sketch.entities.get(sketch.entity_of(ref))
        role = ref.partition(".")[2]
        if isinstance(entity, Line) and role in ("start", "end"):
            (x0, y0), (x1, y1) = entity.start, entity.end
            return _unit(x1 - x0, y1 - y0) if role == "end" else _unit(x0 - x1, y0 - y1)
        if isinstance(entity, Arc) and role in ("start", "end"):
            sign = 1.0 if entity.sweep > 0 else -1.0
            a = entity.end_angle if role == "end" else entity.start_angle
            tangent = (-math.sin(a) * sign, math.cos(a) * sign)  # the direction of travel at that angle
            return tangent if role == "end" else (-tangent[0], -tangent[1])
        return None

    def _arc_for(self, target: Point2 | None):
        if self.start is None or self.direction is None or target is None:
            return None
        radius = self.constrained("radius")
        return tangent_arc_with_radius(self.start, self.direction, target, radius) if radius is not None else tangent_arc(self.start, self.direction, target)

    def _update_live(self) -> None:
        if self.arc_def is not None and self.boxes is not None and self.boxes.shown:
            self.boxes.set_live("radius", self.arc_def[1])

    def refresh(self) -> None:
        self.arc_def = self._arc_for(self.cursor_raw)
        self._update_live()
        self.changed()

    def move(self, event) -> bool:
        super().move(event)
        if self.start is None:
            self.cursor, self.snap_hit = self.find_snap(event)
            if self.snap_hit is not None and (self.snap_hit.kind != "endpoint" or self.direction_at(self.snap_hit.ref) is None):
                self.snap_hit = None  # only a curve's end starts a tangent arc: show nothing elsewhere
        else:
            self.cursor, self.snap_hit = event.plane_point, None
            self.arc_def = self._arc_for(self.cursor)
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
        if not click:
            return True
        if self.start is None:
            _point, snap = self.find_snap(event)
            ref = self.point_ref_of(snap)
            direction = self.direction_at(ref) if ref is not None and snap.kind == "endpoint" else None
            if direction is None:
                self.say(self.NOT_ON_AN_END)
                return True
            self.start, self.start_ref, self.direction = self.editor.sketch.point(ref), ref, direction
            self.curve = self.editor.sketch.entity_of(ref)
            self.snap_hit = None
            self.show_boxes()  # Radius beside the cursor (5.4)
            self.changed()
            return True
        if not self.check_boxes():
            return True
        self._add(event.plane_point)
        return True

    def place_now(self) -> None:
        self._add(self.cursor_raw)

    TO_ONE_SIDE = "Move off the curve's direction: a tangent arc needs the end point to one side"

    def _add(self, target: Point2 | None) -> None:
        """The arc through ``target`` (or of the typed radius) by its operation (item E5b; ``build_given``)."""
        arc_def = self._arc_for(target)
        if arc_def is None or self.start is None or self.start_ref is None or target is None:
            if self.start is not None:
                self.say(self.TO_ONE_SIDE)
            return
        (cx, cy), r, a0, a1 = arc_def
        if r <= 0 or self.too_small(self.start, (cx + r * math.cos(a1), cy + r * math.sin(a1)), typed=self.typed_size("radius")):
            return
        places, values = [place_param(self.start, None, self.start_ref), place_param(target)], self.typed_texts()
        self.hide_boxes()
        self._reset()
        self.operate(places, values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Tangent Arc operation (item E5b): from the end of a line or an arc the first place joins, leaving along
        that curve (or along ``direction``, tangent to ``curve``: the Line chain's press-drag arc), through the second
        place or at the typed Radius on its side; a joint with no badge, a Tangent, the typed Radius."""
        need_places(self.label, places, 2, "the curve's end it leaves from and where it ends")
        (_at, snap), (target, _snap) = places
        sketch, given = self.editor.sketch, self.given or {}
        ref = self.point_ref_of(snap)
        curve = given.get("curve") or (sketch.entity_of(ref) if ref is not None else None)
        direction = given.get("direction")
        if direction is None and ref is not None and snap is not None and snap.kind == "endpoint":
            direction = self.direction_at(ref)
        if ref is None or direction is None or curve not in sketch.entities:
            raise coded(SketchError(self.NOT_ON_AN_END), "command.params.invalid", params=("points",))
        self.start, self.start_ref, self.curve, self.direction = sketch.point(ref), ref, curve, (float(direction[0]), float(direction[1]))
        self.load_given_boxes(self.boxes)
        arc_def = self._arc_for(target)
        if arc_def is None:
            self.say(self.TO_ONE_SIDE)
            return False
        (cx, cy), r, a0, a1 = arc_def
        if r < DEGENERATE_LENGTH or self.too_small(self.start, (cx + r * math.cos(a1), cy + r * math.sin(a1)), typed=self.typed_size("radius")):  # its radius too (decision 338)
            self.say(f"{self.label}: the arc is too small to make")
            return False
        arc = sketch.add_arc((cx, cy), r, a0, a1, self.new_linetype)
        sketch.add_constraint("coincident", [self.start_ref, f"{arc.id}.start"], badge=False)
        sketch.add_constraint("tangent", [self.curve, arc.id])
        mid = (a0 + a1) / 2.0
        reach = r + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_box_dimensions({"radius": ("radius", [arc.id], 0, (reach * math.cos(mid), reach * math.sin(mid)))})
        return "Tangent arc"

    def cancel(self) -> None:
        self._reset()
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.start is not None and self.arc_def is not None:
            centre, r, a0, a1 = self.arc_def
            items.append(("arc", centre, r, a0, a1))
        return items + self.snap_items()


ARC_TOOLS = {t.tool_id: t for t in (ThreePointArcTool, CenterPointArcTool, TangentArcTool)}
