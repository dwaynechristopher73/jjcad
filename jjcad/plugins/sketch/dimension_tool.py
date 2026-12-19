"""The Sketch Dimension tool (D), reference 10.1 (Phase 2 chunk 3 item 7).

One smart tool: the picks and the cursor zone choose the dimension.

    one line, or two points   linear: the cursor roughly perpendicular to the
                              line gives the aligned length; into the
                              horizontal or vertical zone the extent along
                              that axis. For a nearly axis-aligned line the
                              aligned zone is very small (``aligned_zone``).
    point + line              the perpendicular distance
    two parallel lines        the distance between them
    two non-parallel lines    the angle; the text position picks the quadrant
    circle / arc              diameter / radius (right-click Radius/Diameter)
    line or point + circle    to the centre by default; right-click Pick
                              Circle/Arc Tangent measures to the edge
    two circles or arcs       centre to centre by default, edge to edge with
                              Pick Tangent

The first click picks; a second click on another entity that pairs with the
first adds it; a click on empty canvas (or any click once two picks are in)
places the text where the cursor is. Right-click **before** the placement
click offers the overrides in the marking menu's context list (Radius/
Diameter, Driven/Driving, Pick Circle/Arc Center or Tangent, the Aligned/
Horizontal/Vertical lock, Diameter to a centreline); after placement none
of them is offered (14.12): delete and recreate. A new dimension is created
at the measured value; one that would over-constrain the sketch is created
driven with the warning (``SketchEditor.add_dimension``). The tool stays
active for the next dimension and ends on Esc or on Enter with nothing
typed (section 4). Item 8 opens the value box on placement.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from jjcad.core.sketch.constraints import kind_of
from jjcad.core.sketch.dimension_display import anchor_for
from jjcad.core.sketch.dimensions import measure, order_refs_for_extent, quadrant_for, raw_angle
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import Dimension, Line, SketchError
from jjcad.plugins.sketch.tools import CLICK_SLOP, SketchTool

PICK_KINDS = ("point", "line", "circle", "arc")
ROUND = ("circle", "arc")
PARALLEL_DEGREES = 0.05  # two lines closer than this in direction are parallel
AXIS_DEGREES = 0.05  # a line this close to an axis has no extent along the other axis (the zone rule leaves it out)
ALIGNED_ZONE_MIN = 6.0  # degrees either side of the perpendicular, for a nearly axis-aligned line
ALIGNED_ZONE_MAX = 35.0  # for a line at 45 degrees
PROMPT_FIRST = "Pick a line, point, circle or arc to dimension"
PROMPT_SECOND = "Pick a second point, line, circle or arc, or click where the dimension text goes"
PROMPT_PLACE = "Click where the dimension text goes"
PROMPT_NEEDS_SECOND = "A point needs a second pick: another point, a line, a circle or an arc"


def aligned_zone(angle_from_axis: float) -> float:
    """The half-angle (degrees) round the perpendicular in which the cursor
    gives the aligned length; small for a nearly axis-aligned line (10.1)."""
    return max(ALIGNED_ZONE_MIN, min(ALIGNED_ZONE_MAX, angle_from_axis))


def linear_type_for(a: tuple[float, float], b: tuple[float, float], cursor: tuple[float, float]) -> str:
    """``distance`` (aligned), ``distance_x`` or ``distance_y`` for the cursor
    position, all in screen pixels: perpendicular to the pair means aligned,
    otherwise the extent along the axis the cursor moved away along."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return "distance"
    ux, uy = dx / length, dy / length
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    cx, cy = cursor[0] - mx, cursor[1] - my
    if math.hypot(cx, cy) < 1e-9:
        return "distance"
    along = abs(cx * ux + cy * uy)
    across = abs(-cx * uy + cy * ux)
    from_perpendicular = math.degrees(math.atan2(along, across))  # 0 when the cursor is straight off the line
    from_axis = math.degrees(math.atan2(min(abs(ux), abs(uy)), max(abs(ux), abs(uy))))  # 0 for an axis-aligned line, 45 at most
    if from_perpendicular <= aligned_zone(from_axis):
        return "distance"
    # A line (or a point pair) on an axis has no extent along the other axis: that zone is never
    # offered (Dwayne's finding 2: "fx: 0" previewed and the click refused). Its length and its
    # extent along its own axis are the same measure, so every zone outside the aligned one gives that.
    if from_axis <= AXIS_DEGREES:
        return "distance_x" if abs(ux) >= abs(uy) else "distance_y"
    return "distance_x" if abs(cy) >= abs(cx) else "distance_y"


class DimensionTool(SketchTool):
    tool_id = "dimension"
    label = "Sketch Dimension"

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        self.picks: list[str] = []
        self.lock: str | None = None  # "distance", "distance_x", "distance_y" (the Aligned/Horizontal/Vertical lock)
        self.radius_mode: bool | None = None  # None: circle -> diameter, arc -> radius
        self.driven = False  # Driven/Driving before placement
        self.tangent = False  # Pick Circle/Arc Tangent (edge) rather than Center
        self.diametral = False  # Diameter mode to a centreline
        self.candidate: Dimension | None = None  # the preview while placing
        self.on_placed: Callable[[Dimension], None] | None = None  # item 8: open the value box
        self.confirm_driven: Callable[[], bool] | None = None  # the host's over-constraint dialog (reference 9.3): True creates driven, False nothing
        self.placed: list[str] = []
        preselected = [i for i in editor.selection if kind_of(editor.sketch, i) in PICK_KINDS]
        editor.set_selection([])
        if preselected and self._pair_ok(preselected):
            self.picks = preselected
            editor.set_selection(list(self.picks))
        self.say(self._prompt())

    # -- state -----------------------------------------------------------------------------------
    def prompt(self) -> str:
        return f"{self.label}: {self._prompt()}"

    def _prompt(self) -> str:
        if not self.picks:
            return PROMPT_FIRST
        if len(self.picks) == 1:
            return PROMPT_SECOND if self._resolve(self.cursor) is not None else PROMPT_NEEDS_SECOND
        return PROMPT_PLACE

    @property
    def placing(self) -> bool:
        """Picks are in and the next click places the text: the right-click overrides apply now (14.12)."""
        return bool(self.picks) and self._resolve(self.cursor or (0.0, 0.0)) is not None

    def is_placing(self) -> bool:
        return self.placing

    def kinds(self) -> list[str]:
        return [kind_of(self.editor.sketch, p) or "?" for p in self.picks]

    def _distinct(self, items: list[str]) -> bool:
        """Picks on different entities, or a text's two frame corners (5.11: the frame takes dimensions)."""
        sketch = self.editor.sketch
        owners = [sketch.entity_of(i) for i in items]
        if len(set(owners)) == len(owners):
            return True
        return len(items) == 2 and items[0] != items[1] and all("." in i for i in items) and getattr(sketch.entities.get(owners[0]), "type", "") == "text"

    def _pair_ok(self, items: list[str]) -> bool:
        if len(items) > 2 or not self._distinct(items):
            return False
        kinds = [kind_of(self.editor.sketch, i) for i in items]
        if any(k not in PICK_KINDS for k in kinds):
            return False
        if len(kinds) == 1:
            return True
        a, b = kinds
        if a in ROUND and b in ROUND:
            return True
        return not (a in ROUND and b in ROUND) and True

    def has_round(self) -> bool:
        return any(k in ROUND for k in self.kinds())

    def has_centreline(self) -> bool:
        sketch = self.editor.sketch
        return any(isinstance(sketch.entities.get(sketch.entity_of(p)), Line) and sketch.entities[sketch.entity_of(p)].linetype == "centerline" for p in self.picks)

    def offers_radius_diameter(self) -> bool:
        return len(self.picks) == 1 and self.kinds()[0] in ROUND

    def offers_center_tangent(self) -> bool:
        """A circle or arc with another pick, or a point or line waiting for the circle (reference 10.1)."""
        kinds = self.kinds()
        if len(kinds) == 2:
            return any(k in ROUND for k in kinds)
        return len(kinds) == 1 and kinds[0] in ("point", "line")

    def offers_lock(self) -> bool:
        kinds = self.kinds()
        return kinds == ["line"] or kinds == ["point", "point"] or (len(kinds) == 2 and "point" in kinds and any(k in ROUND for k in kinds) and not self.tangent)

    def offers_diametral(self) -> bool:
        kinds = self.kinds()
        return len(kinds) == 2 and self.has_centreline() and all(k in ("point", "line") for k in kinds)

    # -- resolution (reference 10.1) ------------------------------------------------------------------
    def _round_ref(self, item: str) -> str:
        """A circle or arc pick measured to its centre by default, to its edge with Pick Tangent."""
        return item if self.tangent else f"{item}.center"

    def _resolve(self, cursor: tuple[float, float] | None) -> tuple[str, list[str], int] | None:
        """``(type, refs, quadrant)`` for the picks and the cursor (sketch coordinates), or None."""
        sketch = self.editor.sketch
        kinds = self.kinds()
        picks = list(self.picks)
        if not picks:
            return None
        if len(picks) == 1:
            kind = kinds[0]
            if kind == "line":
                return self._linear([f"{picks[0]}.start", f"{picks[0]}.end"], cursor)
            if kind in ROUND:
                radius = self.radius_mode if self.radius_mode is not None else (kind == "arc")
                return ("radius" if radius else "diameter", picks, 0)
            return None  # a point alone
        a, b = picks
        ka, kb = kinds
        if ka in ROUND and kb in ROUND:
            if self.tangent:
                return ("distance", [a, b], 0)
            return self._linear([f"{a}.center", f"{b}.center"], cursor)
        if ka in ROUND or kb in ROUND:
            round_item, other, round_first = (a, b, True) if ka in ROUND else (b, a, False)
            other_kind = kb if round_first else ka
            round_ref = self._round_ref(round_item)
            if self.tangent:
                return ("distance", [other, round_ref] if other_kind == "point" or other_kind == "line" else [round_ref, other], 0)
            if other_kind == "point":
                return self._linear([other, round_ref], cursor)
            return ("distance", [round_ref, other], 0)  # a line and the centre: the perpendicular distance
        if ka == "point" and kb == "point":
            return self._linear([a, b], cursor)
        if ka == "line" and kb == "line":
            try:
                if abs(raw_angle(sketch, a, b)) < PARALLEL_DEGREES or abs(abs(raw_angle(sketch, a, b)) - 180.0) < PARALLEL_DEGREES:
                    return ("distance", [a, b], 0)
            except SketchError:
                return None
            quadrant = quadrant_for(sketch, a, b, cursor) if cursor is not None else 0
            return ("angle", [a, b], quadrant)
        point, line = (a, b) if ka == "point" else (b, a)
        return ("distance", [point, line], 0)

    def _linear(self, refs: list[str], cursor: tuple[float, float] | None) -> tuple[str, list[str], int]:
        if self.lock is not None:
            kind = self.lock
        elif cursor is None:
            kind = "distance"
        else:
            sketch = self.editor.sketch
            a, b = self.project(*sketch.point(refs[0])), self.project(*sketch.point(refs[1]))
            kind = linear_type_for(a, b, self.project(*cursor))
        if kind in ("distance_x", "distance_y"):
            refs = order_refs_for_extent(self.editor.sketch, kind, refs)
        return (kind, refs, 0)

    def _update_candidate(self) -> None:
        resolved = self._resolve(self.cursor) if self.cursor is not None else None
        if resolved is None:
            self.candidate = None
            self.changed()
            return
        kind, refs, quadrant = resolved
        probe = Dimension("new", kind, refs, 0.0, driven=self.driven, quadrant=quadrant, diametral=self.diametral)
        try:
            probe.value = measure(self.editor.sketch, probe)
            anchor = anchor_for(kind)(self.editor.sketch, probe)
        except SketchError:
            self.candidate = None
            self.changed()
            return
        probe.text_offset = (self.cursor[0] - anchor[0], self.cursor[1] - anchor[1])
        self.candidate = probe
        self.changed()

    # -- the right-click overrides (before placement only) ---------------------------------------------
    def set_radius(self, radius: bool) -> None:
        self.radius_mode = radius
        self._update_candidate()

    def set_driven(self, driven: bool) -> None:
        self.driven = driven
        self._update_candidate()

    def set_tangent(self, tangent: bool) -> None:
        self.tangent = tangent
        self._update_candidate()

    def set_lock(self, kind: str | None) -> None:
        self.lock = kind
        self._update_candidate()

    def set_diametral(self, diametral: bool) -> None:
        self.diametral = diametral
        self._update_candidate()

    # -- input ---------------------------------------------------------------------------------------
    def _pick(self, event) -> str | None:
        item = pick_kinds(self.editor.sketch, event.xy, self.project, PICK_KINDS, PICK_PIXELS, near=self.editor.nearby())
        if item is None:
            return None
        if not self._distinct([*self.picks, item]):
            return None
        return item

    def move(self, event) -> bool:
        super().move(event)
        self.cursor = event.plane_point
        if len(self.picks) < 2:
            self.editor.set_hover(self._pick(event))
        else:
            self.editor.set_hover(None)
        self._update_candidate()
        return True

    def release(self, event) -> bool:
        if self.press_pos is None or math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.press_pos = None
            return True
        self.press_pos = None
        self.cursor = event.plane_point
        ctl = getattr(self, "ctl", None)
        if ctl is not None and ctl.dimension_box_click_at(event.xy):
            return True  # a dimension's name went into the open value box
        item = self._pick(event) if len(self.picks) < 2 else None
        if item is not None and (not self.picks or self._pair_ok([*self.picks, item])):
            self.picks.append(item)
            self.editor.set_selection(list(self.picks))
            self._update_candidate()
            self.say(self._prompt())
            return True
        if not self.picks:
            self.say(PROMPT_FIRST)
            return True
        if self._resolve(self.cursor) is None:
            self.say(PROMPT_NEEDS_SECOND)
            return True
        self._place()
        return True

    def _place(self) -> None:
        resolved = self._resolve(self.cursor)
        if resolved is None or self.cursor is None:
            return
        kind, refs, quadrant = resolved
        # what the click resolved to, handed to the typed operation (Phase 2.5 item E5c): one execute, one undo step
        params: dict[str, Any] = {"type": kind, "refs": list(refs), "quadrant": quadrant, "text": [float(self.cursor[0]), float(self.cursor[1])]}
        if self.driven:
            params["driven"] = True
        if self.diametral:
            params["diametral"] = True
        if self.confirm_driven is not None:  # the window asks its question (reference 9.3) before one is made driven
            params["over_constrained"] = "refuse"
        from jjcad.plugins.sketch.judging import run_judged

        # on a piece past the bound it is judged by the piece's own count in a worker first (item E14, decision 481): the
        # click is done and the tool waits for its next pick meanwhile; the placement runs once the answer comes
        waited = [False]
        if not run_judged(self.session, self.command_id, params, lambda: self._placed(params, later=waited[0])):
            waited[0] = True
            self._reset()

    def _placed(self, params: dict[str, Any], later: bool = False) -> None:
        """The placement's run of the typed operation and what the tool says after it; ``later``: once a check's answer
        came, when the tool may have ended meanwhile, and what it says then outlives it."""
        here = not later or self.editor.tool is self
        dimension, words = self._make(params)
        if words and dimension is None:
            self.say(words) if here else self.tell(words)  # a refusal; a dimension made driven says so through the editor, and that stays
        if not here or (later and self.picks):  # ended meanwhile, or a pick for the next one made while it was checked: kept
            return
        self._reset()
        if not words:
            self.say(PROMPT_FIRST)  # the step is done and the tool waits for its next pick (decision 207); what the editor said stays
        if dimension is not None:
            self.placed.append(dimension.id)
            if self.on_placed is not None:
                self.on_placed(dimension)

    def _make(self, params: dict[str, Any]) -> tuple[Dimension | None, str]:
        """The dimension ``params`` make and the words left standing: a refusal's, a dimension made driven's, or none.
        One that would over-constrain the sketch is refused first, the question asked (Create driven makes it driven,
        Cancel makes nothing and says nothing), so the record holds what the person chose."""
        from jjcad.core.execute import CommandRefused

        try:
            result = self.session.invoke(self.command_id, params)
        except CommandRefused as exc:
            if exc.error.code != "sketch.dimension.over_constrained" or self.confirm_driven is None:
                return None, exc.error.message
            if not self.confirm_driven():
                return None, ""
            again = {key: value for key, value in params.items() if key != "over_constrained"}
            try:
                result = self.session.invoke(self.command_id, {**again, "driven": True})
            except CommandRefused as second:
                return None, second.error.message
        made = self.editor.sketch.dimensions.get(result["dimension"]) if isinstance(result, dict) else None
        return made, str(result.get("message", "")) if isinstance(result, dict) else ""

    def _reset(self) -> None:
        self.picks = []
        self.lock = None
        self.radius_mode = None
        self.driven = False
        self.tangent = False
        self.diametral = False
        self.candidate = None
        self.editor.set_selection([])
        self.changed()

    def cancel(self) -> None:
        ctl = getattr(self, "ctl", None)
        if ctl is not None:
            ctl.dimension_box.close(keep=True)
        self._reset()
        self.editor.set_hover(None)
        super().cancel()

    def accept(self) -> None:
        self.cancel()

    def preview_items(self) -> list[tuple]:
        return [("dimension", self.candidate)] if self.candidate is not None else []


def active_dimension_tool(session) -> DimensionTool | None:
    editor = session.active_sketch
    tool = getattr(editor, "tool", None) if session.mode == "sketch" and editor is not None else None
    return tool if isinstance(tool, DimensionTool) else None
