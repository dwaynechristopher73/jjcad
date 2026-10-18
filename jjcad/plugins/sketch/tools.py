"""Chunk 1 sketch tools as canvas interaction handlers (API 1.6): Line (L),
2-Point Rectangle (R), Center Diameter Circle (C).

Geometry is placed by clicks. A press that travels past ``CLICK_SLOP``
before release is a drag, otherwise a click, so a small wobble during a
click never leaves a stray segment (reference 5.1). A pick near an
existing point snaps to it and writes a coincident constraint; a nearly
horizontal or vertical line is made exactly so (inference); Ctrl held
skips both for that pick (2.3, 14.7). Create tools keep running for the
next entity until Esc or Enter (section 4).

Line chains end four ways (5.1, 14.3): a click on the chain's first point
closes it; a click onto another existing point ends the chain there with
the tool kept for a new first point; the green check at the current end or
a double-click ends it and keeps Line; Esc leaves the tool, discarding the
rubber-band segment. Press-drag from the last endpoint makes a tangent arc
(tangent constraint to the previous curve, U12) and the chain goes on from
the arc's end.

2-Point Rectangle: two corners, by clicks or by press-drag: four lines,
badge-less coincidents at the corners, two horizontal and two vertical
constraints (a perpendicular on top of those is redundant in the solver;
U13 is a hands-on confirm row). Center Diameter Circle: centre, then a
point on the circumference.

**Value boxes** (chunk 3 item 9, reference section 4, 5.1 to 5.4, 14.4;
API 1.8 ``ToolValueBoxes``): once the first point is placed, boxes appear
beside the cursor, Length and Angle for a line, Width and Height for a
rectangle, Diameter for a circle, Radius for the tangent arc while it is
dragged. The first box takes typed digits with no click; Tab locks a typed
value (never a cursor-derived one) and moves on, Shift+Tab moves back,
Enter commits the typed values and the rest follow the cursor until the
click; with every box locked Enter places the entity. A typed value is
honoured by the rubber band (snapping and inference stand aside for that
entity) and becomes a driving dimension on the new geometry, its expression
the typed text; a click without typing leaves none. A line's angle is
dimensioned to the sketch X axis (``axis:x``). Esc, typed entry or not,
exits the tool and discards the rubber-band entity (U9).
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.dimensions import order_refs_for_extent
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.hittest import SNAP_PIXELS, snap_point
from jjcad.core.sketch.value_boxes import ToolValueBoxes, ValueField

CLICK_SLOP = 3.0
AXIS_PIXELS = 6.0
CHECK_RADIUS = 9.0
MIN_SIZE_PIXELS = 2.0
DIMENSION_GAP_PIXELS = 18.0  # a typed value's dimension text sits this far off the geometry
X_AXIS = "axis:x"


class SketchTool:
    tool_id = ""
    label = ""
    repeats = True
    FIELDS: tuple[ValueField, ...] = ()  # the value boxes the tool shows while placing (chunk 3 item 9)

    def __init__(self, session: Any, editor: SketchEditor) -> None:
        self.session = session
        self.editor = editor
        self.plane = editor.plane
        self.press_pos: tuple[float, float] | None = None
        self.cursor: tuple[float, float] | None = None
        self.cursor_raw: tuple[float, float] | None = None  # the last plane point under the pointer, before snapping
        self.cursor_xy: tuple[float, float] = (0.0, 0.0)  # the last pointer position in canvas pixels
        self.snapped: str | None = None
        self.dragging = False
        self.boxes: ToolValueBoxes | None = self.make_boxes(self.FIELDS) if self.FIELDS else None

    # helpers -----------------------------------------------------------------
    def project(self, x: float, y: float) -> tuple[float, float]:
        view = self.session.view
        if view is None:
            return (x, y)
        p = view.plane_to_screen(self.plane, x, y)
        return (p.x(), p.y())

    def mm_per_pixel(self) -> float:
        a, b = self.project(0.0, 0.0), self.project(1.0, 0.0)
        pixels = math.hypot(b[0] - a[0], b[1] - a[1])
        return 1.0 / pixels if pixels > 1e-9 else 1.0

    def snap(self, event, exclude: set[str] = frozenset()) -> tuple[tuple[float, float], str | None]:
        point = event.plane_point
        if point is None:
            return (self.cursor or (0.0, 0.0)), None
        if event.ctrl:
            return point, None
        ref = snap_point(self.editor.sketch, event.xy, self.project, exclude, SNAP_PIXELS)
        if ref is not None:
            return self.editor.sketch.point(ref), ref
        return point, None

    def infer_axis(self, start, point, event) -> tuple[tuple[float, float], str | None]:
        if event.ctrl:
            return point, None
        sx, sy = self.project(*start)
        px, py = self.project(*point)
        if abs(py - sy) <= AXIS_PIXELS and abs(px - sx) > AXIS_PIXELS:
            return (point[0], start[1]), "horizontal"
        if abs(px - sx) <= AXIS_PIXELS and abs(py - sy) > AXIS_PIXELS:
            return (start[0], point[1]), "vertical"
        return point, None

    def is_click(self, event) -> bool:
        return self.press_pos is not None and math.dist(self.press_pos, event.xy) <= CLICK_SLOP

    def too_small(self, a, b) -> bool:
        return math.dist(self.project(*a), self.project(*b)) < MIN_SIZE_PIXELS

    def changed(self) -> None:
        self.editor.notify("preview")

    def say(self, text: str) -> None:
        self.editor.message = text
        self.editor.notify("message")

    def commit(self, label: str) -> None:
        report = self.editor.commit(label)
        if report.status in ("failed", "degenerate"):
            self.say(report.message)
        elif report.message:
            self.say(report.message)
        if not self.repeats:
            self.editor.set_tool(None)

    def preview_items(self) -> list[tuple]:
        return []

    # value boxes (chunk 3 item 9) -------------------------------------------------
    def make_boxes(self, fields: tuple[ValueField, ...]) -> ToolValueBoxes:
        display_unit = self.session.document.display_unit

        def evaluate(text: str, field: ValueField) -> float:
            return self.editor.evaluate_box_text(text, field.dimension_type)

        return ToolValueBoxes(fields, evaluate=evaluate, format=lambda value, unit: value_text(value, unit, display_unit))

    def boxes_changed(self) -> None:
        self.editor.notify("value_boxes")

    def show_boxes(self, boxes: ToolValueBoxes | None = None) -> None:
        """Show (fresh: nothing typed, the first field active) beside the cursor."""
        if boxes is not None:
            self.boxes = boxes
        if self.boxes is None:
            return
        self.boxes.reset()
        self.boxes.show(self.cursor_xy)
        self.boxes_changed()

    def move_boxes(self) -> None:
        if self.boxes is not None and self.boxes.shown:
            self.boxes.move(self.cursor_xy)
            self.boxes_changed()

    def hide_boxes(self) -> None:
        if self.boxes is not None and self.boxes.shown:
            self.boxes.hide()
            self.boxes.reset()
            self.boxes_changed()

    def constrained(self, key: str) -> float | None:
        return self.boxes.constrained(key) if self.boxes is not None and self.boxes.shown else None

    def any_constrained(self) -> bool:
        return self.boxes is not None and self.boxes.shown and any(self.boxes.constrained(k) is not None for k in self.boxes.keys)

    def box_typed(self, key: str, text: str) -> None:
        """The host: the text of a box changed; the rubber band follows a value that reads."""
        if self.boxes is None:
            return
        self.boxes.set_typed(key, text)
        self.refresh()
        self.boxes_changed()

    def box_tab(self, forward: bool) -> None:
        if self.boxes is None:
            return
        try:
            self.boxes.tab(forward)
        except Exception as exc:  # noqa: BLE001 - a plain message, the box stays
            self.say(f"{self.boxes.field(self.boxes.active).label}: {exc}")
        self.boxes_changed()

    def box_enter(self) -> None:
        """Enter in a box: nothing typed and nothing locked ends the tool
        (section 4); otherwise the typed values are committed and, with
        every box locked, the entity is placed at once."""
        if self.boxes is None or not self.boxes.shown:
            return
        if not self.boxes.any_typed and not self.boxes.locked:
            self.editor.enter()
            return
        try:
            self.boxes.commit()
        except Exception as exc:  # noqa: BLE001 - the message names the box
            self.say(str(exc))
            self.boxes_changed()
            return
        self.refresh()
        if self.boxes.all_locked:
            self.place_now()
        self.boxes_changed()

    def refresh(self) -> None:
        """Recompute the rubber band from the last cursor and the boxes (a typed value changed)."""
        self.changed()

    def place_now(self) -> None:
        """Every box locked and Enter pressed: place the entity without a click."""

    def check_boxes(self) -> bool:
        """Before placing: every typed box must read; else say so and keep placing."""
        if self.boxes is None or not self.boxes.shown:
            return True
        try:
            self.boxes.check()
        except Exception as exc:  # noqa: BLE001
            self.say(str(exc))
            return False
        return True

    def add_box_dimensions(self, targets: dict[str, tuple[str, list[str], int, tuple[float, float]]]) -> None:
        """After the entity is in the working copy: one driving dimension per
        typed box, its expression the typed text (``targets``: key -> (type,
        refs, quadrant, text offset in sketch mm)). An angle past 180 is
        stored as the angle shown with the quadrant that puts the line on
        the right side of the axis."""
        if self.boxes is None or not self.boxes.shown:
            return
        sketch = self.editor.sketch
        for key, text in self.boxes.dimensioned():
            if key not in targets:
                continue
            kind, refs, quadrant, offset = targets[key]
            value = self.boxes.typed_value(key)
            expr = text.strip()
            if kind == "angle":
                value = value % 360.0
                if value > 180.0:
                    value, quadrant, expr = 360.0 - value, 1, ""
            if kind in ("distance_x", "distance_y"):
                refs = order_refs_for_extent(sketch, kind, refs)
            dimension = sketch.add_dimension(kind, refs, value, expr=expr, dimension_id=self.session.document.allocate_dimension_id(), quadrant=quadrant)
            dimension.text_offset = (float(offset[0]), float(offset[1]))

    # canvas callbacks -------------------------------------------------------------
    def track(self, event) -> None:
        self.cursor_xy = event.xy
        if event.plane_point is not None:
            self.cursor_raw = event.plane_point

    def press(self, event) -> bool:
        self.track(event)
        self.press_pos = event.xy
        self.dragging = False
        return True

    def move(self, event) -> bool:
        self.track(event)
        if self.press_pos is not None and not self.dragging and math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.dragging = True
        return True

    def release(self, event) -> bool:
        self.track(event)
        return True

    def double_click(self, event) -> bool:
        return True

    def right_press(self, event) -> bool:
        """A right click while a tool runs opens the marking menu (Cancel, OK)
        without picking anything: body elements are not pickable inside a
        sketch (plan 1.2 departure)."""
        return True

    def escape(self) -> bool:
        """Esc from the canvas: the editor ends the tool (calling ``cancel``)."""
        self.editor.escape()
        return True

    def cancel(self) -> None:
        """Drop the rubber-band entity; the editor then removes the tool."""
        self.hide_boxes()
        self.press_pos = None
        self.cursor = None
        self.changed()

    def accept(self) -> None:
        """Enter: end the tool, keeping what was drawn."""
        self.cancel()

    def stop(self) -> None:
        self.hide_boxes()
        self.cursor = None
        self.changed()


# ---------------------------------------------------------------------------- Line


def tangent_arc(start, direction, target):
    """Centre, radius, start and end angles of the arc tangent to
    ``direction`` at ``start`` through ``target``; None when the target lies
    on the tangent line (no arc)."""
    dx, dy = direction
    length = math.hypot(dx, dy)
    if length < 1e-12:
        return None
    dx, dy = dx / length, dy / length
    nx, ny = -dy, dx
    qx, qy = target[0] - start[0], target[1] - start[1]
    dot = qx * nx + qy * ny
    if abs(dot) < 1e-9:
        return None
    r = (qx * qx + qy * qy) / (2 * dot)
    cx, cy = start[0] + nx * r, start[1] + ny * r
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(target[1] - cy, target[0] - cx)
    sweep = a1 - a0
    while sweep <= -math.pi:
        sweep += 2 * math.pi
    while sweep > math.pi:
        sweep -= 2 * math.pi
    if r > 0 and sweep < 0:
        sweep += 2 * math.pi
    if r < 0 and sweep > 0:
        sweep -= 2 * math.pi
    return (cx, cy), abs(r), a0, a0 + sweep


def tangent_arc_with_radius(start, direction, target, radius: float):
    """The tangent arc of a typed radius: the cursor picks the side of the
    tangent line and how far round the arc goes; None without a direction."""
    dx, dy = direction
    length = math.hypot(dx, dy)
    if length < 1e-12 or radius <= 0:
        return None
    dx, dy = dx / length, dy / length
    nx, ny = -dy, dx
    qx, qy = target[0] - start[0], target[1] - start[1]
    side = 1.0 if qx * nx + qy * ny >= 0 else -1.0
    cx, cy = start[0] + nx * radius * side, start[1] + ny * radius * side
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(target[1] - cy, target[0] - cx)
    sweep = (a1 - a0) % (2 * math.pi)
    if side < 0:
        sweep = sweep - 2 * math.pi  # clockwise
    if abs(sweep) < 1e-6:
        return None
    return (cx, cy), radius, a0, a0 + sweep


def polar_degrees(dx: float, dy: float) -> float:
    """The direction's angle from the sketch X axis, 0 to 360 counter-clockwise."""
    return math.degrees(math.atan2(dy, dx)) % 360.0


LINE_FIELDS = (ValueField("length", "Length", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle"))
ARC_FIELDS = (ValueField("radius", "Radius", "mm", "radius"),)


class LineTool(SketchTool):
    tool_id = "line"
    label = "Line"
    FIELDS = LINE_FIELDS

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.start: tuple[float, float] | None = None
        self.start_ref: str | None = None  # the point reference the chain continues from
        self.chain_first_ref: str | None = None
        self.chain_entities: list[str] = []
        self.previous: str | None = None  # the previous curve of the chain (for tangency)
        self.direction: tuple[float, float] | None = None  # tangent direction at the current end
        self.arc_preview = None
        self.inference: str | None = None
        self.fresh_start = False  # the press just placed the first point: its release adds nothing
        self.line_boxes = self.boxes
        self.arc_boxes = self.make_boxes(ARC_FIELDS)

    def chain_active(self) -> bool:
        return self.start is not None and bool(self.chain_entities)

    def check_point(self):
        return self.start if self.chain_active() else None

    def _on_check(self, event) -> bool:
        p = self.check_point()
        return p is not None and math.dist(self.project(*p), event.xy) <= CHECK_RADIUS

    def end_chain(self) -> None:
        self.start = self.start_ref = self.chain_first_ref = None
        self.chain_entities = []
        self.previous = None
        self.direction = None
        self.arc_preview = None
        self.hide_boxes()
        self.changed()

    # -- the end of the segment being placed --------------------------------------------------------
    def _constrained_end(self, raw: tuple[float, float] | None) -> tuple[float, float] | None:
        """The end the typed length and angle give (None when neither is typed)."""
        if self.start is None:
            return None
        length, angle = self.constrained("length"), self.constrained("angle")
        if length is None and angle is None:
            return None
        sx, sy = self.start
        rx, ry = (raw[0] - sx, raw[1] - sy) if raw is not None else (1.0, 0.0)
        if angle is not None:
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            if length is None:
                length = max(rx * ux + ry * uy, 0.0)
        else:
            norm = math.hypot(rx, ry)
            ux, uy = (rx / norm, ry / norm) if norm > 1e-12 else (1.0, 0.0)
        return (sx + ux * length, sy + uy * length)

    def _target(self, event):
        """The segment's end for the cursor: snapped, inferred, or set by the boxes."""
        constrained = self._constrained_end(event.plane_point if event is not None else self.cursor_raw)
        if constrained is not None:
            return constrained, None, None  # a typed value: no snap, no inference for this segment
        exclude = set()
        point, ref = self.snap(event, exclude)
        inference = None
        if ref is None and self.start is not None:
            point, inference = self.infer_axis(self.start, point, event)
        return point, ref, inference

    def _update_live(self) -> None:
        if self.boxes is self.line_boxes and self.boxes is not None and self.boxes.shown and self.start is not None and self.cursor is not None:
            dx, dy = self.cursor[0] - self.start[0], self.cursor[1] - self.start[1]
            self.boxes.set_live("length", math.hypot(dx, dy))
            self.boxes.set_live("angle", polar_degrees(dx, dy) if math.hypot(dx, dy) > 1e-12 else 0.0)

    def refresh(self) -> None:
        if self.start is None:
            return
        if self.arc_preview is not None and self.boxes is self.arc_boxes:
            self._update_arc_preview(self.cursor_raw)
        else:
            constrained = self._constrained_end(self.cursor_raw)
            if constrained is not None:
                self.cursor, self.snapped, self.inference = constrained, None, None
            self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.start is None:
            point, ref = self.snap(event)
            self.start, self.start_ref, self.chain_first_ref = point, ref, ref
            self.cursor = point
            self.fresh_start = True
            self.changed()
        return True

    def _update_arc_preview(self, target) -> None:
        if self.start is None or self.direction is None or target is None:
            return
        radius = self.constrained("radius")
        if radius is not None:
            self.arc_preview = tangent_arc_with_radius(self.start, self.direction, target, radius)
        else:
            self.arc_preview = tangent_arc(self.start, self.direction, target)
        if self.arc_preview is not None and self.boxes is self.arc_boxes and self.boxes.shown:
            self.boxes.set_live("radius", self.arc_preview[1])
        self.cursor = target

    def move(self, event) -> bool:
        super().move(event)
        if self.start is None:
            self.cursor, self.snapped = self.snap(event)
            self.changed()
            return True
        if self.dragging and self.press_pos is not None and self.chain_active() and self.direction is not None and event.plane_point is not None:
            if math.dist(self.project(*self.start), self.press_pos) <= SNAP_PIXELS:
                if self.boxes is not self.arc_boxes:
                    self.show_boxes(self.arc_boxes)  # the radius box, typed during the drag (5.4)
                self._update_arc_preview(event.plane_point)
                self.move_boxes()
                self.changed()
                return True
        self.cursor, self.snapped, self.inference = self._target(event)
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None or self.start is None:
            self.press_pos = None
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.fresh_start:
            self.fresh_start = False
            if click or self.arc_preview is None:
                self.show_boxes(self.line_boxes)  # the first point is in: Length and Angle beside the cursor (5.1)
                return True
        if self.arc_preview is not None and not click:
            self._add_arc(event)
            return True
        self.arc_preview = None
        if not click:
            self.cursor, self.snapped, self.inference = self._target(event)  # a plain drag ends where it was released
        if self.chain_active() and self._on_check(event):
            self.end_chain()
            return True
        if self.cursor is None or self.too_small(self.start, self.cursor):
            return True  # the press that placed the first point, or a click on the current end
        if not self.check_boxes():
            return True
        end, ref, inference = self._target(event)
        self._add_line_to(end, ref, inference)
        return True

    def place_now(self) -> None:
        end = self._constrained_end(self.cursor_raw)
        if end is not None and self.start is not None and not self.too_small(self.start, end):
            self._add_line_to(end, None, None)

    def _add_line_to(self, end, ref, inference) -> None:
        if self.start is None or self.too_small(self.start, end):
            return
        sketch = self.editor.sketch
        line = sketch.add_line(self.start, end, self.editor.linetype)
        if self.start_ref is not None:
            sketch.add_constraint("coincident", [self.start_ref, f"{line.id}.start"], badge=False)
        if inference == "horizontal":
            sketch.add_constraint("horizontal", [line.id])
        elif inference == "vertical":
            sketch.add_constraint("vertical", [line.id])
        if ref is not None:
            sketch.add_constraint("coincident", [f"{line.id}.end", ref], badge=False)
        self._add_line_dimensions(line.id, self.start, end)
        self.chain_entities.append(line.id)
        self.commit("Line")
        if line.id not in sketch.entities and line.id not in self.editor.sketch.entities:
            self.chain_entities.pop()  # the commit was refused (the typed values cannot be met): nothing placed
            self.changed()
            return
        if ref is not None:
            self.end_chain()  # closed onto the chain's start, or snapped onto existing geometry: the chain ends
            return
        sketch = self.editor.sketch
        placed = sketch.entities[line.id]
        self.start, self.start_ref = placed.end, f"{line.id}.end"
        self.previous = line.id
        self.direction = (placed.end[0] - placed.start[0], placed.end[1] - placed.start[1])
        self.cursor = placed.end
        self.show_boxes(self.line_boxes)  # fresh boxes for the next segment
        self.changed()

    def _add_line_dimensions(self, line_id: str, start, end) -> None:
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        normal = (-dy / length * gap, dx / length * gap) if length > 1e-12 else (0.0, gap)
        angle = self.constrained("angle")
        theta = (angle if angle is not None else polar_degrees(dx, dy)) % 360.0
        bisector = math.radians(theta / 2.0 if theta <= 180.0 else theta / 2.0 + 180.0)
        reach = (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_box_dimensions({
            "length": ("distance", [f"{line_id}.start", f"{line_id}.end"], 0, normal),
            "angle": ("angle", [X_AXIS, line_id], 0, (reach * math.cos(bisector), reach * math.sin(bisector))),
        })

    def _add_arc(self, event) -> None:
        arc_def = self.arc_preview
        self.arc_preview = None
        if arc_def is None or self.start is None or self.previous is None:
            self.show_boxes(self.line_boxes)
            return
        (cx, cy), r, a0, a1 = arc_def
        end = event.plane_point if self.constrained("radius") is None else (cx + r * math.cos(a1), cy + r * math.sin(a1))
        if end is None or self.too_small(self.start, end) or r <= 0 or not self.check_boxes():
            self.show_boxes(self.line_boxes)
            self.changed()
            return
        sketch = self.editor.sketch
        arc = sketch.add_arc((cx, cy), r, a0, a1, self.editor.linetype)
        if self.start_ref is not None:
            sketch.add_constraint("coincident", [self.start_ref, f"{arc.id}.start"], badge=False)
        sketch.add_constraint("tangent", [self.previous, arc.id])
        mid = (a0 + a1) / 2.0
        reach = r + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_box_dimensions({"radius": ("radius", [arc.id], 0, (reach * math.cos(mid), reach * math.sin(mid)))})
        self.chain_entities.append(arc.id)
        self.commit("Tangent arc")
        if arc.id not in self.editor.sketch.entities:
            self.chain_entities.pop()
            self.show_boxes(self.line_boxes)
            self.changed()
            return
        arc = self.editor.sketch.entities.get(arc.id, arc)
        self.start, self.start_ref = arc.end, f"{arc.id}.end"
        self.previous = arc.id
        sign = 1.0 if (a1 - a0) > 0 else -1.0
        self.direction = (-math.sin(a1) * sign, math.cos(a1) * sign)
        self.cursor = self.start
        self.show_boxes(self.line_boxes)
        self.changed()

    def double_click(self, event) -> bool:
        self.press_pos = None
        if self.chain_active():
            self.end_chain()
        return True

    def cancel(self) -> None:
        self.end_chain()
        super().cancel()

    def accept(self) -> None:
        self.end_chain()
        super().accept()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.start is not None and self.cursor is not None:
            if self.arc_preview is not None:
                (cx, cy), r, a0, a1 = self.arc_preview
                items.append(("arc", (cx, cy), r, a0, a1))
            elif self.cursor != self.start:
                items.append(("line", self.start, self.cursor))
        if self.snapped is not None and self.cursor is not None:
            items.append(("snap", self.cursor))
        check = self.check_point()
        if check is not None:
            items.append(("check", check))
        return items


# ---------------------------------------------------------------------------- Rectangle


class RectangleTool(SketchTool):
    tool_id = "rectangle"
    label = "2-Point Rectangle"
    FIELDS = (ValueField("width", "Width", "mm", "distance"), ValueField("height", "Height", "mm", "distance"))

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.corner: tuple[float, float] | None = None
        self.corner_ref: str | None = None

    def _opposite(self, raw: tuple[float, float] | None) -> tuple[float, float] | None:
        """The opposite corner the typed width and height give (None when neither is typed)."""
        if self.corner is None:
            return None
        width, height = self.constrained("width"), self.constrained("height")
        if width is None and height is None:
            return None
        x0, y0 = self.corner
        rx, ry = (raw[0] - x0, raw[1] - y0) if raw is not None else (1.0, 1.0)
        dx = (width if width is not None else abs(rx)) * (1.0 if rx >= 0 else -1.0)
        dy = (height if height is not None else abs(ry)) * (1.0 if ry >= 0 else -1.0)
        return (x0 + dx, y0 + dy)

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.corner is not None and self.cursor is not None:
            self.boxes.set_live("width", abs(self.cursor[0] - self.corner[0]))
            self.boxes.set_live("height", abs(self.cursor[1] - self.corner[1]))

    def refresh(self) -> None:
        opposite = self._opposite(self.cursor_raw)
        if opposite is not None:
            self.cursor, self.snapped = opposite, None
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.corner is None:
            self.corner, self.corner_ref = self.snap(event)
            self.cursor = self.corner
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        opposite = self._opposite(event.plane_point)
        if opposite is not None:
            self.cursor, self.snapped = opposite, None
        else:
            self.cursor, self.snapped = self.snap(event)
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
        if self.corner is None:
            return True
        if click and self.cursor is not None and self.too_small(self.corner, self.cursor):
            if self.boxes is not None and not self.boxes.shown:
                self.show_boxes()  # the first corner is in: Width and Height beside the cursor (5.2)
            return True  # the click that placed the first corner
        if not self.check_boxes():
            return True
        opposite = self._opposite(event.plane_point)
        point, ref = (opposite, None) if opposite is not None else self.snap(event)
        self._add_rectangle(point, ref)
        return True

    def place_now(self) -> None:
        opposite = self._opposite(self.cursor_raw)
        if opposite is not None:
            self._add_rectangle(opposite, None)

    def _add_rectangle(self, point, ref) -> None:
        if self.corner is None:
            return
        (x0, y0), (x1, y1) = self.corner, point
        if abs(x1 - x0) < 1e-9 or abs(y1 - y0) < 1e-9 or self.too_small(self.corner, point):
            return
        sketch = self.editor.sketch
        linetype = self.editor.linetype
        a = sketch.add_line((x0, y0), (x1, y0), linetype)
        b = sketch.add_line((x1, y0), (x1, y1), linetype)
        c = sketch.add_line((x1, y1), (x0, y1), linetype)
        d = sketch.add_line((x0, y1), (x0, y0), linetype)
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            sketch.add_constraint("coincident", [f"{p.id}.end", f"{q.id}.start"], badge=False)
        sketch.add_constraint("horizontal", [a.id])
        sketch.add_constraint("vertical", [b.id])
        sketch.add_constraint("horizontal", [c.id])
        sketch.add_constraint("vertical", [d.id])
        if self.corner_ref is not None:
            sketch.add_constraint("coincident", [self.corner_ref, f"{a.id}.start"], badge=False)
        if ref is not None:
            sketch.add_constraint("coincident", [ref, f"{c.id}.start"], badge=False)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        self.add_box_dimensions({
            "width": ("distance_x", [f"{a.id}.start", f"{a.id}.end"], 0, (0.0, -gap if y1 >= y0 else gap)),  # outside the bottom side
            "height": ("distance_y", [f"{b.id}.start", f"{b.id}.end"], 0, (gap if x1 >= x0 else -gap, 0.0)),  # outside the right side
        })
        self.corner = self.corner_ref = None
        self.hide_boxes()
        self.commit("Rectangle")
        self.changed()

    def cancel(self) -> None:
        self.corner = self.corner_ref = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.corner is not None and self.cursor is not None and self.cursor != self.corner:
            (x0, y0), (x1, y1) = self.corner, self.cursor
            items += [("line", (x0, y0), (x1, y0)), ("line", (x1, y0), (x1, y1)), ("line", (x1, y1), (x0, y1)), ("line", (x0, y1), (x0, y0))]
        if self.snapped is not None and self.cursor is not None:
            items.append(("snap", self.cursor))
        return items


# ---------------------------------------------------------------------------- Circle


class CircleTool(SketchTool):
    tool_id = "circle"
    label = "Center Diameter Circle"
    FIELDS = (ValueField("diameter", "Diameter", "mm", "diameter"),)

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.center: tuple[float, float] | None = None
        self.center_ref: str | None = None

    def _radius(self, point) -> float:
        diameter = self.constrained("diameter")
        if diameter is not None:
            return diameter / 2.0
        return math.dist(self.center, point) if self.center is not None and point is not None else 0.0

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.center is not None and self.cursor is not None:
            self.boxes.set_live("diameter", 2.0 * math.dist(self.center, self.cursor))

    def refresh(self) -> None:
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.center is None:
            self.center, self.center_ref = self.snap(event)
            self.cursor = self.center
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snapped = self.snap(event)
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
        if click and self.cursor is not None and self.too_small(self.center, self.cursor) and self.constrained("diameter") is None:
            if self.boxes is not None and not self.boxes.shown:
                self.show_boxes()  # the centre is in: Diameter beside the cursor (5.3)
            return True
        if not self.check_boxes():
            return True
        point, _ref = self.snap(event)
        self._add_circle(self._radius(point))
        return True

    def place_now(self) -> None:
        self._add_circle(self._radius(self.cursor_raw))

    def _add_circle(self, radius: float) -> None:
        if self.center is None or radius <= 0:
            return
        edge = (self.center[0] + radius, self.center[1])
        if self.too_small(self.center, edge):
            return
        sketch = self.editor.sketch
        circle = sketch.add_circle(self.center, radius, self.editor.linetype)
        if self.center_ref is not None:
            sketch.add_constraint("coincident", [self.center_ref, f"{circle.id}.center"], badge=False)
        reach = (radius + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()) / math.sqrt(2.0)
        self.add_box_dimensions({"diameter": ("diameter", [circle.id], 0, (reach, reach))})
        self.center = self.center_ref = None
        self.hide_boxes()
        self.commit("Circle")
        self.changed()

    def cancel(self) -> None:
        self.center = self.center_ref = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.center is not None and self.cursor is not None and self.cursor != self.center:
            radius = self._radius(self.cursor)
            if radius > 0:
                items.append(("circle", self.center, radius))
        if self.snapped is not None and self.cursor is not None:
            items.append(("snap", self.cursor))
        return items


TOOLS = {LineTool.tool_id: LineTool, RectangleTool.tool_id: RectangleTool, CircleTool.tool_id: CircleTool}
