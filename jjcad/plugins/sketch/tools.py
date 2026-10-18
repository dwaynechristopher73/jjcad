"""Chunk 1 sketch tools as canvas interaction handlers (API 1.6): Line (L),
2-Point Rectangle (R), Center Diameter Circle (C).

Geometry is placed by clicks (value boxes arrive in chunk 3). A press that
travels past ``CLICK_SLOP`` before release is a drag, otherwise a click, so
a small wobble during a click never leaves a stray segment (reference
5.1). A pick near an existing point snaps to it and writes a coincident
constraint; a nearly horizontal or vertical line is made exactly so
(inference); Ctrl held skips both for that pick (2.3, 14.7). Create tools
keep running for the next entity until Esc or Enter (section 4).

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
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.hittest import SNAP_PIXELS, snap_point

CLICK_SLOP = 3.0
AXIS_PIXELS = 6.0
CHECK_RADIUS = 9.0
MIN_SIZE_PIXELS = 2.0


class SketchTool:
    tool_id = ""
    label = ""
    repeats = True

    def __init__(self, session: Any, editor: SketchEditor) -> None:
        self.session = session
        self.editor = editor
        self.plane = editor.plane
        self.press_pos: tuple[float, float] | None = None
        self.cursor: tuple[float, float] | None = None
        self.snapped: str | None = None
        self.dragging = False

    # helpers -----------------------------------------------------------------
    def project(self, x: float, y: float) -> tuple[float, float]:
        view = self.session.view
        if view is None:
            return (x, y)
        p = view.plane_to_screen(self.plane, x, y)
        return (p.x(), p.y())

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

    # canvas callbacks -------------------------------------------------------------
    def press(self, event) -> bool:
        self.press_pos = event.xy
        self.dragging = False
        return True

    def move(self, event) -> bool:
        if self.press_pos is not None and not self.dragging and math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.dragging = True
        return True

    def release(self, event) -> bool:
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
        self.press_pos = None
        self.cursor = None
        self.changed()

    def accept(self) -> None:
        """Enter: end the tool, keeping what was drawn."""
        self.cancel()

    def stop(self) -> None:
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


class LineTool(SketchTool):
    tool_id = "line"
    label = "Line"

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
        self.changed()

    def _target(self, event):
        exclude = set()
        point, ref = self.snap(event, exclude)
        inference = None
        if ref is None and self.start is not None:
            point, inference = self.infer_axis(self.start, point, event)
        return point, ref, inference

    def press(self, event) -> bool:
        super().press(event)
        if self.start is None:
            point, ref = self.snap(event)
            self.start, self.start_ref, self.chain_first_ref = point, ref, ref
            self.cursor = point
            self.fresh_start = True
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        if self.start is None:
            self.cursor, self.snapped = self.snap(event)
            self.changed()
            return True
        if self.dragging and self.press_pos is not None and self.chain_active() and self.direction is not None and event.plane_point is not None:
            if math.dist(self.project(*self.start), self.press_pos) <= SNAP_PIXELS:
                self.arc_preview = tangent_arc(self.start, self.direction, event.plane_point)
                self.cursor = event.plane_point
                self.changed()
                return True
        self.cursor, self.snapped, self.inference = self._target(event)
        self.changed()
        return True

    def release(self, event) -> bool:
        if self.press_pos is None or self.start is None:
            self.press_pos = None
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.fresh_start:
            self.fresh_start = False
            if click or self.arc_preview is None:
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
        self._add_line(event)
        return True

    def _add_line(self, event) -> None:
        if self.start is None:
            return
        end, ref, inference = self._target(event)
        if self.too_small(self.start, end):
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
        self.chain_entities.append(line.id)
        self.commit("Line")
        if ref is not None:
            self.end_chain()  # closed onto the chain's start, or snapped onto existing geometry: the chain ends
            return
        self.start, self.start_ref = end, f"{line.id}.end"
        self.previous = line.id
        self.direction = (end[0] - line.start[0], end[1] - line.start[1])
        self.cursor = end
        self.changed()

    def _add_arc(self, event) -> None:
        arc_def = self.arc_preview
        self.arc_preview = None
        if arc_def is None or self.start is None or self.previous is None:
            return
        (cx, cy), r, a0, a1 = arc_def
        end = event.plane_point
        if end is None or self.too_small(self.start, end) or r <= 0:
            self.changed()
            return
        sketch = self.editor.sketch
        arc = sketch.add_arc((cx, cy), r, a0, a1, self.editor.linetype)
        if self.start_ref is not None:
            sketch.add_constraint("coincident", [self.start_ref, f"{arc.id}.start"], badge=False)
        sketch.add_constraint("tangent", [self.previous, arc.id])
        self.chain_entities.append(arc.id)
        self.commit("Tangent arc")
        arc = sketch.entities.get(arc.id, arc)
        self.start, self.start_ref = arc.end, f"{arc.id}.end"
        self.previous = arc.id
        sign = 1.0 if (a1 - a0) > 0 else -1.0
        self.direction = (-math.sin(a1) * sign, math.cos(a1) * sign)
        self.cursor = self.start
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

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.corner: tuple[float, float] | None = None
        self.corner_ref: str | None = None

    def press(self, event) -> bool:
        super().press(event)
        if self.corner is None:
            self.corner, self.corner_ref = self.snap(event)
            self.cursor = self.corner
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snapped = self.snap(event)
        self.changed()
        return True

    def release(self, event) -> bool:
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.corner is None:
            return True
        if click and self.cursor is not None and self.too_small(self.corner, self.cursor):
            return True  # the click that placed the first corner
        point, ref = self.snap(event)
        self._add_rectangle(point, ref)
        return True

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
        self.corner = self.corner_ref = None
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

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.center: tuple[float, float] | None = None
        self.center_ref: str | None = None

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
        self.changed()
        return True

    def release(self, event) -> bool:
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.center is None:
            return True
        if click and self.cursor is not None and self.too_small(self.center, self.cursor):
            return True
        point, _ref = self.snap(event)
        radius = math.dist(self.center, point)
        if self.too_small(self.center, point) or radius <= 0:
            return True
        sketch = self.editor.sketch
        circle = sketch.add_circle(self.center, radius, self.editor.linetype)
        if self.center_ref is not None:
            sketch.add_constraint("coincident", [self.center_ref, f"{circle.id}.center"], badge=False)
        self.center = self.center_ref = None
        self.commit("Circle")
        self.changed()
        return True

    def cancel(self) -> None:
        self.center = self.center_ref = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.center is not None and self.cursor is not None and self.cursor != self.center:
            items.append(("circle", self.center, math.dist(self.center, self.cursor)))
        if self.snapped is not None and self.cursor is not None:
            items.append(("snap", self.cursor))
        return items


TOOLS = {LineTool.tool_id: LineTool, RectangleTool.tool_id: RectangleTool, CircleTool.tool_id: CircleTool}
