"""Fit Point Spline (Phase 2 chunk 4 item 11; reference 5.8, U16;
departures 25 to 28).

Each click places a fit point, with its snap's constraint on that point (a
coincident on an existing point or curve). A thin preview shows the curve
through the fit points placed and the cursor, so it reshapes as the cursor
moves. The spline is finished by a click on its first point (closed, three
fit points or more) or on the green check beside the last point (open);
the tool then waits for the next spline. Enter finishes a spline in
progress and ends the tool. **Esc** drops the spline in progress and
exits the tool, as the marking menu's Cancel does (reference 5.8: Esc
cancels the last creation, which for a spline is the whole spline;
departure 24 withdrawn on 2026-10-20).

**Press-drag start** (5.8): a press on the end of a line or an arc that is
dragged before the release starts the spline there and leaving along that
curve; the Tangent constraint is written when the spline is finished.
"""

from __future__ import annotations

import math

from jjcad.core.errors import coded
from jjcad.core.sketch import splines
from jjcad.core.sketch.curve_types import curvature_handles, make_spline
from jjcad.core.sketch.entity_types import end_direction
from jjcad.core.sketch.model import Arc, Line, SketchError
from jjcad.core.sketch.snaps import POINT_PIXELS, Snap
from jjcad.plugins.sketch.tools import CHECK_RADIUS, SketchTool, place_param, say_refusal

Point2 = tuple[float, float]


class SplineTool(SketchTool):
    tool_id = "spline"
    label = "Fit Point Spline"

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.fit: list[Point2] = []
        self.snaps: list[Snap | None] = []
        self.tangent_to: str | None = None  # the line or arc a press-drag start leaves along
        self.candidate: str | None = None  # the curve whose end the first press landed on
        self.fresh = False  # the press placed the first point; its release decides the press-drag start
        self.closing = False  # the cursor is on the first fit point (three or more placed): a click closes

    # -- state ------------------------------------------------------------------------------------
    def reset(self) -> None:
        self.fit, self.snaps = [], []
        self.tangent_to = self.candidate = None
        self.fresh = self.closing = False
        self.snap_hit = None

    def check_point(self) -> Point2 | None:
        """The green check sits on the last fit point once two are placed (5.8)."""
        return self.fit[-1] if len(self.fit) >= 2 else None

    def _on(self, point: Point2 | None, xy) -> bool:
        return point is not None and math.dist(self.project(*point), xy) <= CHECK_RADIUS

    def _on_start(self, xy) -> bool:
        return bool(self.fit) and math.dist(self.project(*self.fit[0]), xy) <= POINT_PIXELS

    def _end_curve(self, snap: Snap | None) -> str | None:
        """The line or arc whose end ``snap`` lies on, for a press-drag start."""
        ref = self.point_ref_of(snap)
        if ref is None or not ref.endswith((".start", ".end")):
            return None
        entity = self.editor.sketch.entities.get(self.editor.sketch.entity_of(ref))
        return entity.id if isinstance(entity, (Line, Arc)) else None

    def _start_tangent(self) -> Point2 | None:
        """The direction the spline leaves along ``tangent_to`` (away from the curve's end)."""
        entity = self.editor.sketch.entities.get(self.tangent_to) if self.tangent_to else None
        ref = self.point_ref_of(self.snaps[0]) if self.snaps else None
        if entity is None or ref is None:
            return None
        # the curve's own leaving direction: an arc turning right leaves its end clockwise (X12)
        return end_direction(entity, ref.partition(".")[2])

    # -- the preview ------------------------------------------------------------------------------
    def _preview_points(self) -> tuple[list[Point2], bool]:
        if self.closing:
            return list(self.fit), True
        pts = list(self.fit)
        if self.cursor is not None and pts and not self.too_small(pts[-1], self.cursor):
            pts.append(self.cursor)
        return pts, False

    def _preview_polyline(self) -> list[Point2]:
        pts, closed = self._preview_points()
        if len(pts) < 2:
            return []
        try:
            made = splines.interpolate(pts, closed, start_tangent=None if closed else self._start_tangent())
        except ValueError:
            return []
        curve = splines.curve2d(made.poles, made.knots, made.mults, made.degree, made.periodic)
        return splines.sample(curve, len(made.knots))

    # -- canvas callbacks -----------------------------------------------------------------------------
    def press(self, event) -> bool:
        super().press(event)
        if not self.fit:
            point, snap = self.find_snap(event)
            self.fit, self.snaps = [point], [snap]
            self.candidate = self._end_curve(snap)
            self.snap_hit = None
            self.cursor = point
            self.fresh = True
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.closing = len(self.fit) >= 3 and self._on_start(event.xy)
        if self.closing:
            self.cursor, self.snap_hit = self.fit[0], None
        else:
            self.cursor, self.snap_hit = self.find_snap(event)
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not self.fit:
            return True
        if self.fresh:
            self.fresh = False
            if not click and self.candidate is not None:
                self.tangent_to = self.candidate  # press-drag from a line's or an arc's end (5.8)
            self.changed()
            return True
        if not click:
            return True
        if self._on(self.check_point(), event.xy):
            self.finish(closed=False)
            return True
        if self._on_start(event.xy):
            if len(self.fit) >= 3:
                self.finish(closed=True)
            else:
                self.say("A closed spline needs at least three fit points")
            return True
        point, snap = self.find_snap(event)
        if self.too_small(self.fit[-1], point):
            return True
        self.fit.append(point)
        self.snaps.append(snap)
        self.snap_hit = None
        self.changed()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    # -- finishing ----------------------------------------------------------------------------------------
    def finish(self, closed: bool) -> bool:
        """Make the spline through the fit points placed (two or more); the tool waits for the next one."""
        if len(self.fit) < 2:
            self.reset()
            self.changed()
            return False
        # the Spline operation (item E5b; ``build_given``)
        places = [place_param(point, snap) for point, snap in zip(self.fit, self.snaps)]
        extras: dict = {"closed": closed}
        if self.tangent_to is not None and not closed:
            extras["tangent_to"] = self.tangent_to
        result = self.operate(places, None, **extras)
        if result is None and self.refused_code == "command.params.invalid":
            return False  # the spline in progress stays (its words said)
        self.reset()
        self.changed()
        return True

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Fit Point Spline operation (item E5b): the spline through the places in order, open or ``closed`` on the
        first (three or more), each place's snap on its fit point, and, open and ``tangent_to`` a line or an arc whose
        end the first place joins, leaving along that curve with a Tangent (a press-drag start)."""
        if len(places) < 2:
            raise coded(SketchError(f"{self.label} takes two fit points or more"), "command.params.invalid", params=("points",))
        given, sketch = self.given or {}, self.editor.sketch
        closed = bool(given.get("closed", False))
        self.fit, self.snaps = [point for point, _snap in places], [snap for _point, snap in places]
        if any(self.too_small(a, b) for a, b in zip(self.fit, self.fit[1:])):
            self.say(f"{self.label}: two fit points in a row are too close together")
            return False
        tangent_to = given.get("tangent_to")
        if tangent_to is not None and tangent_to not in sketch.entities:
            raise coded(SketchError(f"{self.label}: there is no line or arc {tangent_to} in this sketch"), "handle.gone", params=("tangent_to",), ids=(str(tangent_to),))
        self.tangent_to = str(tangent_to) if tangent_to is not None else None
        try:
            spline = make_spline(sketch, self.fit, closed, self.new_linetype, start_tangent=None if closed else self._start_tangent())
        except SketchError as exc:
            self.say(str(exc))
            return False
        for i, snap in enumerate(self.snaps):
            self.apply_snap(snap, f"{spline.id}.p{i}")
        if self.tangent_to is not None and not closed:
            sketch.add_constraint("tangent", [self.tangent_to, spline.id])
        return "Spline"

    def accept(self) -> None:
        """Enter: finish the spline in progress, then the tool ends (5.8)."""
        if len(self.fit) >= 2:
            self.finish(closed=False)
        super().accept()

    def cancel(self) -> None:
        self.reset()
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.fit:
            polyline = self._preview_polyline()
            if polyline:
                items.append(("polyline", polyline))
            items += [("point", p) for p in self.fit]
            if self.closing:
                items.append(("snap_marker", "endpoint", self.fit[0]))
        items += self.snap_items()
        check = self.check_point()
        if check is not None:
            items.append(("check", check))
        return items


class InsertFitPointTool(SketchTool):
    """Right-click Insert Spline Fit Point (5.8; departure 28): the next
    click on the spline puts a fit point there; the tool then ends. Esc
    exits without one."""

    tool_id = "spline_insert"
    label = "Insert Fit Point"
    repeats = False

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.spline_id = next(iter(editor.selected_splines()), None)

    def release(self, event) -> bool:
        super().release(event)
        click = self.is_click(event)
        self.press_pos = None
        if not click or event.plane_point is None or self.spline_id is None:
            return True
        entity = self.editor.sketch.entities.get(self.spline_id)
        polyline = [self.project(*p) for p in splines.sample(splines.curve2d(entity.poles, entity.knots, entity.mults, entity.degree, entity.closed), len(entity.knots))]
        if min(_segment_distance(event.xy, a, b) for a, b in zip(polyline, polyline[1:])) > POINT_PIXELS:
            self.say("Click on the spline where the fit point goes")
            return True
        at = [float(event.plane_point[0]), float(event.plane_point[1])]
        if self.run_typed({"entity": self.spline_id, "at": at}) is not None:  # the typed operation (item E5d); a refusal is said
            self.editor.set_selection([self.spline_id])
            self.editor.set_tool(None)
        return True


def _segment_distance(p, a, b) -> float:
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 < 1e-12 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length2))
    return math.dist(p, (ax + t * dx, ay + t * dy))


# -- the right-click entries (5.8) ----------------------------------------------------------------------
def _one_spline(session):
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None or editor.tool is not None:
        return None
    selected = editor.selected_splines()
    return (editor, selected[0]) if len(selected) == 1 and len(editor.selection) == 1 else None


def has_one_spline(session) -> bool:
    return _one_spline(session) is not None


def open_close_spline(session) -> None:
    found = _one_spline(session)
    if found is None:
        raise SketchError("Select one spline to open or close it")
    editor, spline_id = found
    say_refusal(session, "sketch.spline.open_close", {"entity": spline_id, "closed": not editor.sketch.entities[spline_id].closed})  # item E5d


def open_close_label(session) -> str:
    found = _one_spline(session)
    return "Open Spline" if found is not None and found[0].sketch.entities[found[1]].closed else "Close Spline"


def toggle_comb(session) -> None:
    """Toggle Curvature Display (5.8): a shown comb goes; a comb turned on opens Setup Curvature Display (N17, U99), its
    Density and Scale, the comb shown meanwhile."""
    found = _one_spline(session)
    if found is None:
        raise SketchError("Select one spline to show its curvature")
    editor, spline_id = found
    if session.invoke("sketch.spline.comb", {"spline": spline_id})["shown"]:  # the collector (item E5f): the typed toggle
        editor.comb_setup = spline_id
        session.invoke(COMB_SETUP)


COMB_PARAMS = {
    "type": "object",
    "properties": {
        "spline": {"type": "string", "format": "handle", "kinds": ["entity"], "description": "The spline whose comb is shown or hidden, by id (S1)."},
        "shown": {"type": "boolean", "description": "Shown or hidden; left out, the other of what it is."},
    },
    "required": ["spline"],
    "additionalProperties": False,
}
COMB_RESULT = {
    "type": "object",
    "properties": {"spline": {"type": "string"}, "shown": {"type": "boolean"}},
    "required": ["spline", "shown"],
    "additionalProperties": False,
}


def execute_comb(ctx, params: dict) -> dict:
    """Toggle Curvature Display, typed (item E5f): the comb is display state, saved nowhere, so the class is read; a
    name that is no spline of the sketch is refused with ``handle.gone``."""
    from jjcad.api import coded

    editor, spline_id = ctx.session.active_sketch, str(params["spline"])
    entity = editor.sketch.entities.get(spline_id)
    if entity is None or entity.type != "spline":
        raise coded(SketchError(f"There is no spline called {spline_id} in this sketch"), "handle.gone", params=("spline",), ids=(spline_id,))
    shown = spline_id in editor.combs
    if params.get("shown") is None or bool(params["shown"]) != shown:
        shown = editor.toggle_comb(spline_id)
    return {"spline": spline_id, "shown": shown}


COMB_SETUP = "sketch.spline.comb_setup"  # comb_dialog.COMMAND, named here so this module stays free of Qt


def _handle(session):
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None or editor.tool is not None or editor.handle_hit is None:
        return None
    spline_id, name = editor.handle_hit
    entity = editor.sketch.entities.get(spline_id)
    if entity is None or entity.type != "spline" or entity.closed or name[0] not in "tk":
        return None  # a fit point's handle has no right-click entries (departure 31)
    return editor, spline_id, int(name[1])


def on_handle(session) -> bool:
    return _handle(session) is not None


def curvature_handle(session) -> None:
    found = _handle(session)
    if found is None:
        raise SketchError("Right-click a spline's handle to activate its curvature handle")
    editor, spline_id, end = found
    active = curvature_handles(editor.sketch.entities[spline_id])[end]
    editor.handle_hit = None
    say_refusal(session, "sketch.spline.curvature_handle", {"entity": spline_id, "end": int(end), "active": not active})  # item E5d


def curvature_handle_label(session) -> str:
    found = _handle(session)
    if found is not None and curvature_handles(found[0].sketch.entities[found[1]])[found[2]]:
        return "Deactivate Curvature Handle"
    return "Activate Curvature Handle"
