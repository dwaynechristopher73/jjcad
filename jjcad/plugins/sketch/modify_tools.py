"""The Modify panel's Trim (T), Extend and Break (Phase 2 chunk 5 item 3;
reference 6.2 to 6.4, 14.15; API 1.6 sketch tools).

All three are hover-preview, click-commit tools that stay active until
Enter or Esc (reference 6, U20). The geometry and what survives are
``core.sketch.modify``'s; the crossings are asked of the editor's
``CrossingCache``, made new after each commit (spike G).

- **Trim**: the piece under the cursor, between the nearest crossings
  with other curves as drawn (decision 7 of 2026-10-24), is drawn in the
  trim highlight colour (departure 39: the theme's conflict red); a click
  removes it, a press-drag removes every piece the stroke crosses, in
  one commit (6.2, 14.15); a curve nothing crosses is deleted whole.
- **Extend**: the end of the curve nearer the cursor and the extension
  to the nearest crossing with another curve as drawn or a line's
  extension (decision 7), in the same colour; a click accepts; a second
  click on that end goes on (U20).
- **Break**: the hovered curve shows its split points (the intersection
  marker); a click splits it there (6.4); Shift-click adds curves to a
  set that the next plain click (or Enter) breaks with it.

Refusals are the editor's plain messages (U20, U45, departure 41).
"""

from __future__ import annotations

from typing import Any

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch import modify
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import Arc, EllipseArc
from jjcad.plugins.sketch.tools import SketchTool


def _curve_kinds(sketch) -> tuple[str, ...]:
    return tuple({e.type for e in sketch.entities.values() if g2.is_trimmable(e)})


def _foot(entity, xy: tuple[float, float]) -> tuple[float, float]:
    """The point of the curve as drawn the cursor stands for (past an end: that end)."""
    u = g2.parameter_on(entity, xy)
    if g2.periodic(entity) is None:
        lo, hi = g2.drawn_range(entity)
        if isinstance(entity, (Arc, EllipseArc)) and u > hi:
            u = hi if u - hi < g2.TAU - u else lo  # beyond the sweep: the nearer end
        else:
            u = min(max(u, lo), hi)
    return g2.point_at(entity, u)


def _segment_hits(a, b, points) -> list[tuple[float, float]]:
    """Where the segment a-b crosses the polyline ``points`` (sketch millimetres)."""
    out = []
    for p, q in zip(points, points[1:]):
        d1 = (b[0] - a[0], b[1] - a[1])
        d2 = (q[0] - p[0], q[1] - p[1])
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-15:
            continue
        t = ((p[0] - a[0]) * d2[1] - (p[1] - a[1]) * d2[0]) / den
        s = ((p[0] - a[0]) * d1[1] - (p[1] - a[1]) * d1[0]) / den
        if 0.0 <= t <= 1.0 and 0.0 <= s <= 1.0:
            out.append((a[0] + t * d1[0], a[1] + t * d1[1]))
    return out


class _ModifyTool(SketchTool):
    """What the three share: the curve under the cursor."""

    def _curve_at(self, event) -> str | None:
        sketch = self.editor.sketch
        return pick_kinds(sketch, event.xy, self.project, _curve_kinds(sketch), PICK_PIXELS)

    def right_press(self, event) -> bool:
        return True


class TrimTool(_ModifyTool):
    tool_id = "trim"
    label = "Trim"

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        editor.set_selection([])
        self.plan: modify.TrimPlan | None = None
        self.plan_point: tuple[float, float] = (0.0, 0.0)  # the point of the curve the plan was made at
        self.stroke: list[tuple[str, tuple[float, float]]] = []  # (curve, point on it) the press-drag crossed
        self.stroke_plans: list[modify.TrimPlan] = []
        self.last_plane: tuple[float, float] | None = None

    def prompt(self) -> str:
        return "Trim: click the piece to remove, or press-drag across several; Enter or Esc ends"

    def _plan_at(self, entity_id: str, point: tuple[float, float]) -> modify.TrimPlan:
        return modify.plan_trim(self.editor.sketch, self.editor.crossing_cache(), entity_id, point)

    def press(self, event) -> bool:
        super().press(event)
        self.stroke, self.stroke_plans = [], []
        self.last_plane = event.plane_point
        return True

    def move(self, event) -> bool:
        super().move(event)
        sketch = self.editor.sketch
        if self.press_pos is not None and self.dragging and event.plane_point is not None:
            # the press-drag stroke: every curve the pointer's path crosses (reference 6.2, 14.15)
            a, b = self.last_plane or event.plane_point, event.plane_point
            for entity in sketch.entities.values():
                if not g2.is_trimmable(entity):
                    continue
                for hit in _segment_hits(a, b, spec_of(entity).sample(entity)):
                    point = _foot(entity, hit)
                    plan = self._plan_at(entity.id, point)
                    if plan.refusal or any(p.entity_id == plan.entity_id and p.span == plan.span for p in self.stroke_plans):
                        continue
                    self.stroke.append((entity.id, point))
                    self.stroke_plans.append(plan)
            self.last_plane = b
            self.plan = None
        else:
            hit = self._curve_at(event)
            self.plan = None
            if hit is not None and event.plane_point is not None:
                self.plan_point = _foot(sketch.entities[hit], event.plane_point)
                self.plan = self._plan_at(hit, self.plan_point)
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        was_drag = self.dragging and self.press_pos is not None
        self.press_pos = None
        self.dragging = False
        if was_drag:
            picks, self.stroke, self.stroke_plans = self.stroke, [], []
            if picks:
                self.editor.trim(picks)
        elif self.plan is not None:
            plan, self.plan = self.plan, None
            if plan.refusal:
                self.say(plan.refusal)
            else:
                self.editor.trim([(plan.entity_id, self.plan_point)])
        self.changed()
        return True

    def _highlight(self, plan: modify.TrimPlan) -> tuple | None:
        if plan.refusal:
            return None
        entity = self.editor.sketch.entities.get(plan.entity_id)
        if entity is None:
            return None
        return ("highlight", entity if plan.whole else g2.piece(entity, *plan.span, "?"))

    def preview_items(self) -> list[tuple]:
        plans = self.stroke_plans if self.stroke_plans else ([self.plan] if self.plan is not None else [])
        return [item for item in (self._highlight(p) for p in plans) if item is not None]

    def cancel(self) -> None:
        self.plan, self.stroke, self.stroke_plans = None, [], []
        super().cancel()

    def stop(self) -> None:
        self.plan, self.stroke, self.stroke_plans = None, [], []
        super().stop()


class ExtendTool(_ModifyTool):
    tool_id = "extend"
    label = "Extend"

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        editor.set_selection([])
        self.plan: modify.ExtendPlan | None = None

    def prompt(self) -> str:
        return "Extend: click near the end to lengthen; click again to go on to the next curve; Enter or Esc ends"

    def move(self, event) -> bool:
        super().move(event)
        hit = self._curve_at(event)
        sketch = self.editor.sketch
        self.plan = modify.plan_extend(sketch, self.editor.crossing_cache(), hit, event.plane_point) if hit is not None and event.plane_point is not None else None
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        self.press_pos = None
        if click and self.plan is not None:
            plan, self.plan = self.plan, None
            if plan.refusal:
                self.say(plan.refusal)
            else:
                self.editor.extend(plan.entity_id, plan.role)
        self.changed()
        return True

    def preview_items(self) -> list[tuple]:
        plan = self.plan
        if plan is None or plan.refusal or plan.target is None or plan.entity_id not in self.editor.sketch.entities:
            return []
        return [("highlight", modify.extension_piece(self.editor.sketch.entities[plan.entity_id], plan))]

    def cancel(self) -> None:
        self.plan = None
        super().cancel()

    def stop(self) -> None:
        self.plan = None
        super().stop()


class BreakTool(_ModifyTool):
    tool_id = "break"
    label = "Break"

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        editor.set_selection([])
        self.hovered: str | None = None

    def prompt(self) -> str:
        return "Break: click a curve to split it where others cross it; Shift-click to add curves; Enter or Esc ends"

    def move(self, event) -> bool:
        super().move(event)
        self.hovered = self._curve_at(event)
        self.editor.set_hover(self.hovered)
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        self.press_pos = None
        if not click or self.hovered is None:
            return True
        if getattr(event, "shift", False):
            self.editor.toggle_selected(self.hovered)  # the set broken together (reference 6.4: Shift-click selects several)
            return True
        curves = [*(i for i in self.editor.selection if i != self.hovered and i in self.editor.sketch.entities), self.hovered]
        self.editor.set_selection([])
        self.editor.set_hover(None)
        self.hovered = None
        self.editor.break_at(curves)
        self.changed()
        return True

    def preview_items(self) -> list[tuple]:
        if self.hovered is None or self.hovered not in self.editor.sketch.entities:
            return []
        points = modify.break_points(self.editor.sketch, self.editor.crossing_cache(), self.hovered)
        return [("snap_marker", "intersection", p) for p in points]

    def accept(self) -> None:
        """Enter: a set picked with Shift is broken, then the tool ends."""
        curves = [i for i in self.editor.selection if i in self.editor.sketch.entities]
        if curves:
            self.editor.break_at(curves)
        self.editor.set_selection([])
        self.editor.set_hover(None)
        self.hovered = None
        super().accept()

    def cancel(self) -> None:
        self.editor.set_selection([])
        self.editor.set_hover(None)
        self.hovered = None
        super().cancel()

    def stop(self) -> None:
        self.hovered = None
        super().stop()

