"""A create tool placed by a fixed sequence of clicks, each with its own
value boxes (chunk 4 item 10: Polygon, Slot, Ellipse; reference 5.5 to
5.7).

The first click is taken on the press like every other create tool; each
later click is a click (a press that travels past ``CLICK_SLOP`` is
ignored). ``STAGE_FIELDS[k]`` are the boxes shown while click ``k`` is
placed (``k`` clicks already in): the first box takes typed digits with no
click, Tab locks and moves on, Enter with every box locked places that
click at once (chunk 3's rules, through ``ToolValueBoxes``). A value typed
in an earlier stage is kept as ``(value, text)`` in ``typed`` and becomes a
driving dimension at placement; a count box (the polygon's Sides) is read
when the last click is placed and never becomes a dimension. The
subclass gives the click's snap (``snap_for``), the point the typed boxes
give (``constrained_point``), the live values, the rubber band and what is
built (``build``).
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.snaps import Snap
from jjcad.core.sketch.value_boxes import COUNT, ToolValueBoxes, ValueField
from jjcad.plugins.sketch.tools import SketchTool, need_places, place_param

Point2 = tuple[float, float]


class StagedTool(SketchTool):
    CLICKS = 2
    STAGE_FIELDS: dict[int, tuple[ValueField, ...]] = {}
    COMMIT_LABEL = ""

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.stage_boxes: dict[int, ToolValueBoxes] = {k: self.make_boxes(f) for k, f in self.STAGE_FIELDS.items() if f}
        self.boxes = None
        self.points: list[Point2] = []
        self.snaps: list[Snap | None] = []
        self.typed: dict[str, tuple[float, str]] = {}  # values typed in earlier stages: key -> (value, text)
        self.fresh = False  # the press placed the first point; its release only shows the boxes

    # -- what a subclass gives ------------------------------------------------------------------------
    def snap_for(self, stage: int, event) -> tuple[Point2, Snap | None]:
        """Where click ``stage`` lands and its snap (default: the finders, anchored on the last point)."""
        if not self.points:
            return self.find_snap(event)
        return self.find_snap(event, anchor=self.points[-1], anchor_ref=self.point_ref_of(self.snaps[-1]))

    def constrained_point(self, stage: int, raw: Point2 | None) -> Point2 | None:
        """The point the typed boxes give for click ``stage``, None when nothing typed decides it."""
        return None

    def update_live(self, stage: int, cursor: Point2) -> None:
        """Feed the shown boxes their cursor-derived values."""

    def build(self) -> bool:
        """The last click is in (``points``, ``snaps``): add the geometry to the working copy; False adds nothing."""
        raise NotImplementedError

    def rubber_band(self) -> list[tuple]:
        return []

    def places_geometry(self, stage: int) -> bool:
        """Whether click ``stage`` places a point of the geometry (it must then differ from the last click);
        False for a click that only sets a size or a side."""
        return True

    # -- state ------------------------------------------------------------------------------------------
    @property
    def stage(self) -> int:
        return len(self.points)

    def value(self, key: str) -> float | None:
        """A typed value for ``key``: this stage's box, else one typed in an earlier stage."""
        constrained = self.constrained(key)
        if constrained is not None:
            return constrained
        kept = self.typed.get(key)
        return kept[0] if kept is not None else None

    def typed_size(self, *keys: str) -> bool:
        """Whether every size ``keys`` names was typed, in this stage's box or an earlier one (decision 337)."""
        return bool(keys) and all(self.value(key) is not None for key in keys)

    def stage_typed(self, stage: int) -> bool:
        """Whether click ``stage`` is placed by a size the person typed (a length of that stage's boxes, decision 337):
        its distance from the click before is then never refused by the 2-pixel rule, only when degenerate."""
        return any(self.value(field.key) is not None for field in self.STAGE_FIELDS.get(stage, ()) if field.unit == "mm")

    def live_value(self, key: str, default: float) -> float:
        """A box's value now: typed, else its live value, else ``default`` (the count boxes)."""
        typed = self.value(key)
        if typed is not None:
            return typed
        if self.boxes is not None and key in self.boxes.keys:
            return self.boxes.live.get(key, default)
        return default

    def typed_items(self) -> list[tuple[str, float, str]]:
        return [(key, value, text) for key, (value, text) in self.typed.items()]

    def _keep_typed(self) -> None:
        if self.boxes is None or not self.boxes.shown:
            return
        for key, text in self.boxes.dimensioned():
            self.typed[key] = (self.boxes.typed_value(key), text.strip())

    def _show_stage_boxes(self) -> None:
        if self.boxes is not None and self.boxes.shown:
            self.boxes.hide()
            self.boxes.reset()
        self.boxes = self.stage_boxes.get(self.stage)
        if self.boxes is not None:
            self.show_boxes()
            if self.cursor is not None:
                self.update_live(self.stage, self.cursor)
        self.boxes_changed()

    def reset(self) -> None:
        self.points, self.snaps, self.typed = [], [], {}
        self.fresh = False
        self.snap_hit = None
        for boxes in self.stage_boxes.values():
            boxes.hide()
            boxes.reset()
        self.boxes = None
        self.boxes_changed()

    # -- the clicks -----------------------------------------------------------------------------------------
    def _target(self, event) -> tuple[Point2, Snap | None]:
        constrained = self.constrained_point(self.stage, event.plane_point) if self.points else None
        if constrained is not None:
            return constrained, None  # a typed value: no snap for this click
        return self.snap_for(self.stage, event)

    def refresh(self) -> None:
        if self.points:
            constrained = self.constrained_point(self.stage, self.cursor_raw)
            if constrained is not None:
                self.cursor, self.snap_hit = constrained, None
            if self.cursor is not None:
                self.update_live(self.stage, self.cursor)
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if not self.points:
            point, snap = self.snap_for(0, event)
            self.points, self.snaps = [point], [snap]
            self.snap_hit = None
            self.cursor = point
            self.fresh = True
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snap_hit = self._target(event)
        if self.points and self.cursor is not None:
            self.update_live(self.stage, self.cursor)
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not self.points:
            return True
        if self.fresh:
            self.fresh = False
            self._show_stage_boxes()  # the first point is in: the next click's boxes beside the cursor
            return True
        if not click:
            return True
        if not self.check_boxes():
            return True
        point, snap = self._target(event)
        self.place(point, snap)
        return True

    def place(self, point: Point2, snap: Snap | None) -> None:
        """Click ``stage`` lands at ``point``: the next stage, or the build after the last."""
        if point is None:
            return
        if self.places_geometry(self.stage) and any(self.too_small(point, p, typed=self.stage_typed(self.stage)) for p in self.points[-1:]):
            return
        self._keep_typed()
        self.points.append(point)
        self.snaps.append(snap)
        self.snap_hit = None
        if self.stage < self.CLICKS:
            self._show_stage_boxes()
            self.changed()
            return
        # the last click is in: the entity by the tool's operation (item E5b; ``build_given``)
        places = [place_param(p, s) for p, s in zip(self.points, self.snaps)]
        result = self.operate(places, {key: text for key, (_value, text) in self.typed.items()}, **self.extras())
        if result is None and self.refused_code == "command.params.invalid":
            self.points.pop()  # nothing can be built from the last click: it is placed again
            self.snaps.pop()
            self.changed()
            return
        if result is not None:
            self.placed()
        self.reset()
        self.changed()

    # -- the operation (Phase 2.5 item E5b) -------------------------------------------------------------------
    def extras(self) -> dict[str, Any]:
        """What the operation takes besides the places and the typed values (the polygon's sides, a sweep)."""
        return {}

    def placed(self) -> None:
        """The window's tool after its entity was made (the polygon's Sides starts at the last count, departure 20)."""

    def load_extras(self, given: dict[str, Any]) -> None:
        """With ``given`` set: what ``extras`` handed over, back on the tool before ``build``."""

    def given_typed(self) -> dict[str, tuple[float, str]]:
        """The values the operation was given, as the earlier stages keep a typed value (``typed``: the value and its
        text), in the order of the stages' boxes; a count box is no dimension and is left out. A value that does not
        read is refused with ``command.params.invalid``, naming its box."""
        values = (self.given or {}).get("values") or {}
        typed: dict[str, tuple[float, str]] = {}
        for stage in sorted(self.stage_boxes):
            boxes = self.stage_boxes[stage]
            for f in boxes.fields:
                if f.key in values and f.unit != COUNT:
                    text = str(values[f.key])
                    try:
                        typed[f.key] = (float(boxes.evaluate(text, f)), text.strip())
                    except Exception as exc:  # noqa: BLE001 - the box's own words
                        raise coded(SketchError(f"{self.label}: {f.label}: {exc}"), "command.params.invalid", params=("values",)) from None
        return typed

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The tool's operation (item E5b): its clicks are the places, each later one apart from the one before where
        it places the geometry; the typed values are kept as the stages keep them; then the tool's own ``build``."""
        need_places(self.label, places, self.CLICKS, "its clicks, in order")
        self.points, self.snaps, self.boxes = [], [], None
        self.typed = self.given_typed()
        self.load_extras(self.given or {})
        for point, snap in places:
            if self.points and self.places_geometry(self.stage) and self.too_small(point, self.points[-1], typed=self.stage_typed(self.stage)):
                self.say(f"{self.label}: place {self.stage + 1} is too close to the one before it")
                return False
            self.points.append(point)
            self.snaps.append(snap)
        return (self.COMMIT_LABEL or self.label) if self.build() else False

    def place_now(self) -> None:
        if not self.points:
            return
        point = self.constrained_point(self.stage, self.cursor_raw)
        if point is not None:
            self.place(point, None)

    def cancel(self) -> None:
        self.reset()
        super().cancel()

    def stop(self) -> None:
        for boxes in self.stage_boxes.values():
            boxes.hide()
        super().stop()

    def preview_items(self) -> list[tuple]:
        items = self.rubber_band() if self.points and self.cursor is not None else []
        return items + self.snap_items()


def unit(dx: float, dy: float) -> Point2:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-12 else (1.0, 0.0)


def polar(origin: Point2, length: float, angle_rad: float) -> Point2:
    return (origin[0] + length * math.cos(angle_rad), origin[1] + length * math.sin(angle_rad))


def length_angle_point(origin: Point2, raw: Point2 | None, length: float | None, angle_deg: float | None) -> Point2 | None:
    """The point a typed length and/or angle give from ``origin`` (the Line tool's rule); None when neither is typed."""
    if length is None and angle_deg is None:
        return None
    rx, ry = (raw[0] - origin[0], raw[1] - origin[1]) if raw is not None else (1.0, 0.0)
    if angle_deg is not None:
        ux, uy = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
        if length is None:
            length = max(rx * ux + ry * uy, 0.0)
    else:
        ux, uy = unit(rx, ry)
    return (origin[0] + ux * length, origin[1] + uy * length)
