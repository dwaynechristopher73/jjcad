"""The Modify panel's Fillet (chunk 5 item 4; reference 6.1, 14.2; U19,
U35), Trim (T), Extend and Break (Phase 2 chunk 5 item 3; reference 6.2
to 6.4, 14.15; API 1.6 sketch tools).

All four stay active until Enter or Esc (reference 6, U20, U35). The
geometry and what survives are ``core.sketch.modify``'s; the crossings are
asked of the editor's ``CrossingCache``, made new after each commit (spike
G).

- **Fillet**: click the first curve, then the second; once the cursor is
  over a valid second curve the rounding arc previews at a radius in
  proportion to the smaller curve (6.1). The second click leaves the
  fillet pending: the Radius box (on the canvas, no titled dialog, U35)
  takes typed digits, the radius grip half way along the arc drags it (API
  1.10 ``handles``), Enter makes it (one commit). The tool stays, and every
  later pair is filleted at once on its second click with the radius
  carried (correction A of 2026-10-24); Enter with nothing pending, or Esc,
  ends it. A click on a corner point is refused (U19).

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

Refusals are the editor's plain messages (U20, U45, departure 41). Since
Phase 2.5 item E5d each tool is its command's collector: what it picked
goes to the typed operation (``modify_ops``) through ``run_typed``.
"""

from __future__ import annotations

from typing import Any

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch import modify
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.hittest import PICK_PIXELS, hit_test, pick, pick_kinds
from jjcad.core.sketch.model import ORIGIN, Arc, EllipseArc
from jjcad.core.sketch.value_boxes import ValueField
from jjcad.plugins.sketch.tools import SketchTool, pick_param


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
        return pick_kinds(sketch, event.xy, self.project, _curve_kinds(sketch), PICK_PIXELS, near=self.editor.nearby())

    def right_press(self, event) -> bool:
        return True


class FilletTool(_ModifyTool):
    tool_id = "fillet"
    label = "Fillet"
    FIELDS = (ValueField("radius", "Radius", "mm", "radius"),)

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        editor.set_selection([])
        self.first: tuple[str, tuple[float, float]] | None = None  # the first curve picked and the point on it
        self.second: tuple[str, tuple[float, float]] | None = None  # set: a fillet pending, waiting for Enter
        self.radius = 0.0  # the pending fillet's radius from the pointer: the first offered, or the grip's drag
        self.carried: tuple[float, str] | None = None  # (radius, its typed text) for every later pair (correction A, U35)
        self.plan: modify.FilletPlan | None = None  # what the preview draws

    def prompt(self) -> str:
        if self.second is not None:
            return "Fillet: type the radius or drag its handle, then Enter; Esc cancels"
        if self.first is not None:
            return "Fillet: click the second curve"
        return "Fillet: click two curves to round the corner between them; Enter or Esc ends"

    def _curve_or_point(self, event) -> str | None:
        """What a click picks: a curve, or a point reference (a corner point, refused, U19), points first (U23);
        the sketch origin is not a Fillet pick, so a curve through it is taken there."""
        item = pick(self.editor.sketch, event.xy, self.project, PICK_PIXELS, near=self.editor.nearby())
        return hit_test(self.editor.sketch, event.xy, self.project, PICK_PIXELS, near=self.editor.nearby()) if item == ORIGIN else item

    def _radius(self) -> float:
        typed = self.constrained("radius")
        return typed if typed is not None else self.radius

    def _offer(self, second: tuple[str, tuple[float, float]]) -> modify.FilletPlan:
        sketch = self.editor.sketch
        if self.carried is not None:
            return modify.plan_fillet(sketch, *self.first, *second, self.carried[0])
        return modify.first_fillet(sketch, *self.first, *second)

    def move(self, event) -> bool:
        super().move(event)  # a held grip's drag goes to ``drag_handle`` (API 1.10)
        if self.grabbed is not None or self.second is not None:
            self.changed()
            return True
        sketch = self.editor.sketch
        item = self._curve_or_point(event)
        curve = item if item is not None and not modify.fillet_pick_refusal(sketch, item) else None
        self.editor.set_hover(curve)
        self.plan = None
        if self.first is not None and curve is not None and curve != self.first[0] and event.plane_point is not None:
            plan = self._offer((curve, _foot(sketch.entities[curve], event.plane_point)))
            self.plan = plan if plan.arc is not None else None  # the preview once the cursor is over a valid second curve (6.1)
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.let_go():
            return True
        click = self.press_pos is not None and not self.dragging
        self.press_pos = None
        if not click or self.second is not None or event.plane_point is None:
            return True  # a pending fillet waits for Enter, the typed radius or its grip
        sketch = self.editor.sketch
        item = self._curve_or_point(event)
        if item is None:
            return True
        refusal = modify.fillet_pick_refusal(sketch, item)
        if refusal:
            self.say(refusal)
            return True
        point = _foot(sketch.entities[item], event.plane_point)
        if self.first is None:
            self.first = (item, point)
            self.editor.set_selection([item])
            self.changed()
            return True
        if item == self.first[0]:
            self.say("Pick a second, different curve to round the corner between them")
            return True
        if self.carried is not None:  # the radius carried from the last fillet: this pair is filleted at once (U35)
            self._make((item, point), *self.carried)
            return True
        plan = modify.first_fillet(sketch, *self.first, item, point)
        if plan.refusal:
            self.say(plan.refusal)
            return True
        self.second, self.radius, self.plan = (item, point), plan.radius, plan
        self.boxes.set_live("radius", plan.radius)
        self.show_boxes()
        self.changed()
        return True

    def _clear(self) -> None:
        self.first = self.second = self.plan = None
        self.hide_boxes()
        self.editor.set_selection([])
        self.editor.set_hover(None)

    def _make(self, second: tuple[str, tuple[float, float]], radius: float, expr: str) -> None:
        first = self.first
        if self.second is None:
            self._clear()  # a pair filleted at once with the carried radius (U35): the next pair is picked afresh either way
        # the typed operation (item E5d): the typed text when there is one, which becomes the dimension's expression
        made = self.run_typed({"first": pick_param(first), "second": pick_param(second), "radius": expr.strip() or float(radius), "scale": self.mm_per_pixel()})
        if made is not None:
            self.carried = (radius, expr)
            self._clear()
        # refused: a pending pair keeps its curves and its Radius box, as for a zero radius (U49: only Esc drops it)
        self.changed()

    def refresh(self) -> None:
        if self.second is not None:
            self.plan = modify.plan_fillet(self.editor.sketch, *self.first, *self.second, self._radius())
        self.changed()

    def place_now(self) -> None:
        """Enter with the fillet pending: made at the typed radius, else the offered or dragged one."""
        if self.second is None or not self.check_boxes():
            return
        typed = self.boxes.typed.get("radius", "") if self.boxes is not None else ""
        self._make(self.second, self._radius(), typed)

    def consume_enter(self) -> bool:
        """Enter: a pending fillet is made and the tool stays (U35); with nothing pending the tool ends."""
        if self.second is None:
            return False
        self.place_now()
        return True

    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        if self.second is None or self.plan is None or self.plan.arc is None:
            return []
        return [("radius", modify.arc_middle(self.plan.arc))]  # the radius grip, half way along the arc (6.1)

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        if name != "radius" or self.second is None:
            return
        self.radius = modify.radius_toward(self.editor.sketch, *self.first, *self.second, self._radius(), point)
        if self.boxes is not None:
            self.boxes.set_typed("radius", "")  # the drag takes over from any typed text
            self.boxes.set_live("radius", self.radius)
            self.boxes_changed()
        self.plan = modify.plan_fillet(self.editor.sketch, *self.first, *self.second, self.radius)

    def preview_items(self) -> list[tuple]:
        if self.plan is None or self.plan.arc is None:
            return []
        return [("entity", self.plan.arc)]

    def cancel(self) -> None:
        self._clear()
        super().cancel()

    def stop(self) -> None:
        if self.first is not None:
            self.editor.set_selection([])
        self.first = self.second = self.plan = None
        super().stop()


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
                self.run_typed({"picks": [pick_param(p) for p in picks]})
        elif self.plan is not None:
            plan, self.plan = self.plan, None
            if plan.refusal:
                self.say(plan.refusal)
            else:
                self.run_typed({"picks": [pick_param((plan.entity_id, self.plan_point))]})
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
                self.run_typed({"curve": plan.entity_id, "end": plan.role})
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
        self.run_typed({"curves": curves})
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
            self.run_typed({"curves": curves})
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

