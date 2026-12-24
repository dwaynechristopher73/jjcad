"""PlaneGCS (FreeCAD's sketch solver) through the ``planegcs`` wheel.

Two rules from the planning spike (docs/PHASE2-PLAN.md, section 2.2) live
here:

1. **Tangency at a shared point uses the angle-via-point form.** When the
   two curves of a tangent constraint share a point (a coincident
   constraint joins an endpoint of each, an endpoint lies on the other
   curve by constraint, or a Symmetry holds an endpoint and its image with
   the endpoint on the mirror line), the perpendicular-distance tangent
   has a degenerate gradient exactly at the solution: PlaneGCS reports it
   redundant and the degrees of freedom come out wrong. FreeCAD uses
   ``angle_via_point`` there, with the angle read from the current geometry
   (``calculate_angle_via_point``) and snapped to 0 or pi. Without a shared
   point the plain distance form is right, and two endpoints that only lie
   on top of each other, joined by nothing, share no point: nothing keeps
   them together, so an angle held there let the solve part the curves
   (session PP19, the random-order run's seed 187728). Only for two kinds
   with no distance form (a spline's end) do touching endpoints still count
   as one point, and there the Tangent (or the Curvature) holds the touch
   itself, since the two are tangent only at a point both pass through
   (``_touching_points``; item E22 (b), Confirm row U132). The angle is held
   at the spline's own end point, the only point PlaneGCS knows a B-spline's
   direction at (``_via_point``).
2. **Values derived from the geometry are computed, never assumed**, and
   the solved result is checked for degeneracy (zero-length lines,
   zero-radius circles, zero-sweep arcs) before anything is written back.

Tangent constraints are realised at the first solve, not when they are
added, so that the coincidents they depend on are all known.

Constrained flags (which curves are fully determined) are not exposed by
PlaneGCS, so they are probed. Fixing a free parameter at its value always
lowers the degrees of freedom by one, and fixing a determined one changes
nothing, so the probe fixes every parameter of a *set of entities* at once
and re-diagnoses: an unchanged dof proves the whole set determined, a lower
dof splits the set in two and recurses (chunk 2 spike: the chunk 1 probe,
one diagnosis per parameter, took 31 s on 400 lines). A fully constrained
sketch costs one diagnosis, a mostly free one about two per entity. The
probe stops at its time budget and reports ``probe_complete = False``, the
entities it did not reach reading as not constrained. It is skipped when
nothing can be free (dof 0) or everything is (dof equals the parameter
count); its cost is reported separately in ``SolveResult.probe_seconds``
and measured in the solver case tests.

Collinear is ``parallel`` plus one endpoint on the other line, and Equal on
two lines is two point-to-point distances sharing one free length parameter
(both FreeCAD's forms; PlaneGCS's ``equal_length`` hides the redundancy of a
second equal dimension). Fix on an arc pins the centre, the start point and
the sweep angle: five equations for five degrees of freedom. Symmetry pairs the points of the two entities (endpoints of lines,
the centres, one end pair and a shared sweep for arcs, centres plus equal
radius for circles) and picks the pairing, start with start or start with end, that the
current geometry is nearest to, the way the tangent angle is read from the
geometry; Mirror's copies (chunk 5 item 6) add an ellipse (centre, focus, minor
radius), an elliptical arc (centre, focus, one end pair, a shared sweep), a spline
pole for pole and a text by its corners, and a joint between two copies that the
Symmetries already imply is cleared. Redundancy that only shows at the solution ("collinear twice") is
found by ``diagnose()`` after the solve (chunk 2 spike).

A fixed entity that nothing else refers to (no other constraint or
dimension, no drag) is held as constants: its parameters are fixed in
PlaneGCS and its Fix equations removed before the first solve, so exploded
text is not solved piece by piece (chunk 4 session 3d). Fixed geometry
that something refers to keeps its Fix equations: PlaneGCS skips a
constraint whose parameters are all constants when nothing else is free,
so holding every fixed entity that way turned conflicts into silent
successes in the spike.
"""

from __future__ import annotations

import math
import time
from typing import Any

import planegcs

from jjcad.solver.backend import AXES, CONSTRAINT_TYPES, DEFAULT_PROBE_BUDGET_S, DEGENERATE_LENGTH, ORIGIN, SolveResult, SolverError, ends_apart

CURVE_KINDS = ("line", "circle", "arc", "ellipse", "ellipse_arc", "spline", "bspline")
MIRRORED_KINDS = ("ellipse", "ellipse_arc", "spline", "bspline", "text")  # Symmetry's forms for Mirror's copies (chunk 5 item 6)
SHARED_POINT_TOLERANCE = 1e-6  # mm: endpoints this close count as one point for tangency, where no edge form exists
# the pairs of curve kinds a tangent can hold as the curves grazing with no shared point: exactly the pairs
# ``_distance_tangent`` has a branch for (a pair added there is added here)
EDGE_TANGENT_KINDS = frozenset(
    frozenset(pair) for pair in (("line", "arc"), ("line", "circle"), ("arc", "arc"), ("circle", "circle"), ("circle", "arc"), ("line", "ellipse"), ("line", "ellipse_arc"))
)
RESIDUAL_TOLERANCE = 1e-6  # a constraint whose RMS error stays above this after a solve was not met
_OK = (planegcs.SolveStatus.Success, planegcs.SolveStatus.Converged)
# PlaneGCS's algorithms by the names the backend takes (``solve``'s ``algorithm``): the first is every solve's, the
# others a failed solve's second tries, in FreeCAD's order (``Sketch::internalSolve``; item E22, decision 353)
ALGORITHMS = {"dogleg": planegcs.Algorithm.DogLeg, "levenberg_marquardt": planegcs.Algorithm.LevenbergMarquardt, "bfgs": planegcs.Algorithm.BFGS}
SECOND_TRIES: tuple[str, ...] = ("levenberg_marquardt", "bfgs")


class PlaneGCSBackend:
    name = "planegcs"

    def __init__(self) -> None:
        self._sketch = planegcs.Sketch()
        self._points: dict[str, int] = {}  # ref -> point id
        self._curves: dict[str, tuple[str, int]] = {}  # entity id -> (kind, solver id)
        self._params: dict[str, list[int]] = {}  # entity id or point ref -> owned param ids
        self._point_params: dict[str, tuple[int, int]] = {}
        # entity id -> its point and handle refs: holding one entity looked them up by prefix among every ref, 1.0 s
        # at 2,000 fixed imported segments (chunk 6 item X1's spike)
        self._refs_by_entity: dict[str, list[str]] = {}
        self._tags: dict[str, list[int]] = {}  # constraint id -> solver tags
        self._tag_owner: dict[int, str] = {}
        self._values: dict[str, int] = {}  # constraint id -> value param id
        self._pending_tangents: list[tuple[str, list[str], bool]] = []
        self._pending_curvatures: list[tuple[str, list[str], bool]] = []  # G2, realised at the first solve like Tangent
        # the Tangents and Curvatures realised as holding two touching points together, each with the two points (E27)
        self._holding: dict[str, tuple[str, str]] = {}
        self._handles: dict[str, int] = {}  # "<spline>.pole<i>" -> pole point id: a handle drag moves it (reference 5.8)
        self._handle_params: dict[str, tuple[int, int]] = {}
        self._coincident_pairs: list[tuple[str, str]] = []
        self._axes: dict[str, int] = {}  # "axis:x" / "axis:y" -> the fixed line made for it
        self._origin: int | None = None  # the fixed point made for the sketch origin (``ORIGIN``) on first use
        self._points_on_curves: list[tuple[str, str]] = []  # (point ref, curve id) from point-on-curve coincidents
        self._order: list[str] = []  # entities in insertion order
        self._constraints: list[tuple[str, str, list[str], float | None, bool]] = []
        self._pinned: set[str] = set()  # point refs held during a drag
        self._internal_params: list[int] = []  # free parameters owned by constraints (Equal on lines)
        self._internal_tags: list[int] = []  # equations that belong to an entity (a spline's fit points): never named, checked in the residuals
        self._ellipses: dict[str, dict[str, Any]] = {}  # entity id -> focus point, minor-radius parameter, last angle
        self._round: list[tuple[int, float, float, int]] = []  # a point's free parameter on a closed spline, the curve's first knot, its lap, the tag
        self._splines: dict[str, dict[str, Any]] = {}  # entity id -> poles, knots, mults, degree, periodic (splines and B-splines)
        self._point_sets: dict[str, list[str]] = {}  # entity id -> its point refs (an entity made of points only, such as text)
        self._zero_param: int | None = None  # a fixed 0, shared by the difference relations
        self._slots: list[tuple[list[str], int]] = []  # curved slots: (path, outer, inner, start cap, end cap), the half-width parameter
        self._slots_seated = False
        self._offsets: dict[str, int] = {}  # offset links (chunk 5 item 5): the shared distance parameter
        self._offset_constants: list[str] = []  # offset copies held as constants (an ellipse's or a spline's fit-point copy)
        self._constraint_params: dict[str, dict] = {}  # a composite's params (an offset link's chain), by constraint
        self._entity_tags: dict[str, list[int]] = {}  # entity id -> its own internal equations (a B-spline's ends on its poles)
        self._constant_params: set[int] = set()  # parameters held as constants (fixed geometry nothing else refers to)
        self._mirror_pairs: list[tuple[str, str, str]] = []  # (point, its mirror image, axis) for every Symmetry (chunk 5 item 6)
        self._mirror_joints_checked = False
        self._pattern_pairs: list[tuple[str, str]] = []  # (a copy's point, the seed point it copies) for every pattern (chunk 5 item 7)
        self._pattern_instance: dict[str, tuple[str, int]] = {}  # a copy's point -> its pattern and instance (item E14)
        self._pattern_joints_checked = False
        self.constant_entities: list[str] = []
        self._constants_held = False
        self._planned_fixes: set[str] = set()  # driving Fixes of geometry nothing else names: no equation made (decision 445 (a))
        self._planned_joints: set[str] = set()  # joints between fixed geometry that meet: no equation made (``_joints_by_construction``)
        self._expected: set[str] = set()  # entities that may be held as constants, told before they are added (``expect_constants``)
        self._deferred_own: dict[str, Any] = {}  # such an entity -> the maker of its own equations, made only if it is not held
        self._last_dof: int = 0
        self._diagnosis_s = 0.0  # the last diagnosis's own time: the probe starts none it cannot finish (item E14)
        self._moved_at_load = False  # a loader wrote geometry before any solve (a sweep's end, a Symmetry's turn): not ``settled``
        # the arcs read back within a turn whose angles stood past one here, noted as they are read (``model.unwound``, E29)
        self.wound: set[str] = set()

    def close(self) -> None:
        """This backend is done with: the solver goes as its last reference does, not at some later collection. The
        package's sketch and the recorder it makes round its solver hold each other; nothing is asked of either after."""
        self._sketch._solver = None

    def _diagnose(self):
        """PlaneGCS's diagnosis, its time kept (``_diagnosis_s``)."""
        t0 = time.perf_counter()
        out = self._sketch.diagnose()
        self._diagnosis_s = time.perf_counter() - t0
        return out

    # -- entities -------------------------------------------------------------
    def _new_point(self, ref: str, x: float, y: float) -> int:
        if ref in self._points:
            raise SolverError(f"Point {ref} was added twice")
        pid = self._sketch.add_point(float(x), float(y))
        self._points[ref] = pid
        self._point_params[ref] = tuple(self._sketch.solver.get_point_param_ids(pid))
        self._refs_by_entity.setdefault(ref.split(".", 1)[0], []).append(ref)
        return pid

    def add_point(self, ref: str, x: float, y: float) -> None:
        self._check_new(ref)
        self._new_point(ref, x, y)
        self._curves[ref] = ("point", self._points[ref])
        self._params[ref] = list(self._point_params[ref])
        self._order.append(ref)

    def add_line(self, entity_id: str, start: tuple[float, float], end: tuple[float, float]) -> None:
        self._check_new(entity_id)
        p1 = self._new_point(f"{entity_id}.start", *start)
        p2 = self._new_point(f"{entity_id}.end", *end)
        self._curves[entity_id] = ("line", self._sketch.add_line(p1, p2))
        self._params[entity_id] = [*self._point_params[f"{entity_id}.start"], *self._point_params[f"{entity_id}.end"]]
        self._order.append(entity_id)

    def add_circle(self, entity_id: str, center: tuple[float, float], radius: float) -> None:
        self._check_new(entity_id)
        if radius <= 0:
            raise SolverError(f"{entity_id} has a radius of {radius}; a circle needs a positive radius")
        c = self._new_point(f"{entity_id}.center", *center)
        r = self._sketch.add_param(float(radius))
        self._curves[entity_id] = ("circle", self._sketch.add_circle(c, r))
        self._params[entity_id] = [*self._point_params[f"{entity_id}.center"], r]
        self._order.append(entity_id)

    def add_arc(self, entity_id: str, center: tuple[float, float], radius: float, start_angle: float, end_angle: float) -> None:
        self._check_new(entity_id)
        if radius <= 0:
            raise SolverError(f"{entity_id} has a radius of {radius}; an arc needs a positive radius")
        cx, cy = center
        c = self._new_point(f"{entity_id}.center", cx, cy)
        s = self._new_point(f"{entity_id}.start", cx + radius * math.cos(start_angle), cy + radius * math.sin(start_angle))
        e = self._new_point(f"{entity_id}.end", cx + radius * math.cos(end_angle), cy + radius * math.sin(end_angle))
        r = self._sketch.add_param(float(radius))
        a0 = self._sketch.add_param(float(start_angle))
        a1 = self._sketch.add_param(float(end_angle))
        # add_arc adds the arc rules (start and end follow centre, radius and angles).
        self._curves[entity_id] = ("arc", self._sketch.add_arc(c, s, e, r, a0, a1))
        self._params[entity_id] = [*self._point_params[f"{entity_id}.center"], r, a0, a1]
        self._order.append(entity_id)

    def add_ellipse(self, entity_id: str, center: tuple[float, float], major: float, minor: float, angle: float) -> None:
        """An ellipse by its centre, semi-major and semi-minor radii and the
        major axis's angle. PlaneGCS holds a centre, a focus and the minor
        radius; ``add_ellipse`` takes that radius as a number and makes its
        own parameter (spike C: passing a parameter ID made a stray free
        parameter), whose ID is the one just before the next."""
        self._check_new(entity_id)
        if minor <= 0 or major < minor:
            raise SolverError(f"{entity_id} needs 0 < minor radius <= major radius, not {minor} and {major}")
        cx, cy = center
        c = self._new_point(f"{entity_id}.center", cx, cy)
        focal = math.sqrt(max(major * major - minor * minor, 0.0))
        focus = self._sketch.add_point(cx + focal * math.cos(angle), cy + focal * math.sin(angle))
        eid = self._sketch.add_ellipse(c, focus, float(minor))
        radmin = int(self._sketch.add_param(0.0, fixed=True)) - 1
        self._curves[entity_id] = ("ellipse", eid)
        self._params[entity_id] = [*self._point_params[f"{entity_id}.center"], *self._sketch.solver.get_point_param_ids(focus), radmin]
        self._ellipses[entity_id] = {"focus": focus, "radmin": radmin, "angle": float(angle)}
        self._order.append(entity_id)

    def add_ellipse_arc(self, entity_id: str, center: tuple[float, float], major: float, minor: float, angle: float, start_param: float, end_param: float) -> None:
        """An elliptical arc (chunk 5 item 2, spike G): PlaneGCS's arc of
        ellipse, a centre, a focus, the minor radius and two angles (the
        ellipse's own parameter), 7 degrees of freedom; ``add_arc_of_ellipse``
        makes the radius and the two angles as its own parameters, the three
        IDs just before the next. The wheel's point-on-ellipse, internal
        alignment and line tangent take ellipses only, so a hidden carrier
        ellipse shares the arc's centre and focus, its minor radius tied to
        the arc's by a difference (measured clean: dof 7 free, nothing named,
        nothing moved); those constraints use the carrier."""
        self._check_new(entity_id)
        if minor <= 0 or major < minor:
            raise SolverError(f"{entity_id} needs 0 < minor radius <= major radius, not {minor} and {major}")
        s = self._sketch
        cx, cy = center
        ux, uy = math.cos(angle), math.sin(angle)

        def at(t: float) -> tuple[float, float]:
            a, b = major * math.cos(t), minor * math.sin(t)
            return (cx + a * ux - b * uy, cy + a * uy + b * ux)

        c = self._new_point(f"{entity_id}.center", cx, cy)
        focal = math.sqrt(max(major * major - minor * minor, 0.0))
        focus = s.add_point(cx + focal * ux, cy + focal * uy)
        p0 = self._new_point(f"{entity_id}.start", *at(start_param))
        p1 = self._new_point(f"{entity_id}.end", *at(end_param))
        aid = s.add_arc_of_ellipse(c, focus, float(minor), float(start_param), float(end_param), p0, p1)
        after = int(s.add_param(0.0, fixed=True))
        radmin, t0, t1 = after - 3, after - 2, after - 1
        carrier = s.add_ellipse(c, focus, float(minor))
        carrier_radmin = int(s.add_param(0.0, fixed=True)) - 1
        self._own_equations(entity_id, lambda: [s.difference(radmin, carrier_radmin, self._zero())])
        self._curves[entity_id] = ("ellipse_arc", aid)
        self._params[entity_id] = [*self._point_params[f"{entity_id}.center"], *s.solver.get_point_param_ids(focus), radmin, t0, t1]
        self._ellipses[entity_id] = {"focus": focus, "radmin": radmin, "angle": float(angle), "carrier": carrier, "t0": t0, "t1": t1,
                                     "carrier_radmin": carrier_radmin}
        self._order.append(entity_id)

    def _ellipse_id(self, ref: str) -> int:
        """The PlaneGCS ellipse an ellipse-only constraint uses: the ellipse itself, or an elliptical arc's carrier."""
        kind, sid = self._curve(ref, "ellipse", "ellipse_arc")
        return self._ellipses[ref]["carrier"] if kind == "ellipse_arc" else sid

    def add_spline(self, entity_id: str, fit: list[tuple[float, float]], params: list[float], knots: list[float], mults: list[int], poles: list[tuple[float, float]], degree: int, closed: bool) -> None:
        """A fit-point spline (spike B, form 2): a PlaneGCS B-spline with the
        poles and knots given (OCCT's interpolation when it was made), each fit
        point ``<id>.p<i>`` held on it at its parameter; the poles are hidden
        points. Open: 2N + 4 degrees of freedom; closed: 2N + 2."""
        self._check_new(entity_id)
        self._check_form(entity_id, knots, mults, poles, degree, closed, params, len(fit))
        s = self._sketch
        fit_refs = [f"{entity_id}.p{i}" for i in range(len(fit))]
        fit_ids = [self._new_point(ref, x, y) for ref, (x, y) in zip(fit_refs, fit)]
        # the curve's own start and end start where the curve does: on the first (and, open, the last) fit point;
        # a closed spline's first pole is not on the curve, and starting there made a free closed spline move on a solve
        start = s.add_point(*map(float, fit[0]))
        end = s.add_point(*map(float, fit[0] if closed else fit[-1]))
        bs, pole_ids = self._bspline(poles, knots, mults, degree, closed, start=start, end=end)
        def fit_on_curve() -> list[int]:
            tags = [s.point_on_bspline(pid, bs["id"], s.add_param(float(u), fixed=True)) for pid, u in zip(fit_ids, params)]
            tags.append(s.coincident(bs["start"], fit_ids[0]))
            tags.append(s.coincident(bs["end"], fit_ids[0] if closed else fit_ids[-1]))
            return tags

        self._own_equations(entity_id, fit_on_curve)
        for i, pid in enumerate(pole_ids):
            self._handles[f"{entity_id}.pole{i}"] = pid
            self._handle_params[f"{entity_id}.pole{i}"] = tuple(s.solver.get_point_param_ids(pid))
            self._refs_by_entity.setdefault(entity_id, []).append(f"{entity_id}.pole{i}")
        self._curves[entity_id] = ("spline", bs["id"])
        self._params[entity_id] = [p for ref in fit_refs for p in self._point_params[ref]] + [p for pid in pole_ids for p in s.solver.get_point_param_ids(pid)]
        self._splines[entity_id] = {**bs, "poles": pole_ids, "knots": list(knots), "mults": list(mults), "degree": int(degree), "periodic": bool(closed), "fit": fit_refs}
        self._order.append(entity_id)

    def add_bspline(self, entity_id: str, poles: list[tuple[float, float]], knots: list[float], mults: list[int], degree: int) -> None:
        """A control-point B-spline (Explode Text): hidden poles, ``.start``
        and ``.end`` tied to the first and last pole (clamped)."""
        self._check_new(entity_id)
        self._check_form(entity_id, knots, mults, poles, degree, False)
        s = self._sketch
        start = self._new_point(f"{entity_id}.start", *poles[0])
        end = self._new_point(f"{entity_id}.end", *poles[-1])
        bs, pole_ids = self._bspline(poles, knots, mults, degree, False, start=start, end=end)
        self._own_equations(entity_id, lambda: [s.coincident(start, pole_ids[0]), s.coincident(end, pole_ids[-1])])
        self._curves[entity_id] = ("bspline", bs["id"])
        ends = [*self._point_params[f"{entity_id}.start"], *self._point_params[f"{entity_id}.end"]]
        self._params[entity_id] = ends + [p for pid in pole_ids for p in s.solver.get_point_param_ids(pid)]
        self._splines[entity_id] = {**bs, "poles": pole_ids, "knots": list(knots), "mults": list(mults), "degree": int(degree), "periodic": False, "fit": []}
        self._order.append(entity_id)

    @staticmethod
    def _check_form(entity_id: str, knots, mults, poles, degree, closed: bool, params=None, fit: int | None = None) -> None:
        """A spline whose numbers do not fit one another is refused before PlaneGCS is handed it (item E29 (a)): it reads
        past its arrays by them and ends the process."""
        from jjcad.core.errors import coded
        from jjcad.core.sketch.splines import misfit

        why = misfit(knots, mults, len(poles), degree, closed, params, fit)
        if why:
            raise coded(SolverError(f"{entity_id}'s curve is damaged: {why}"), "sketch.curve.damaged", ids=[entity_id])

    def _bspline(self, poles, knots, mults, degree: int, periodic: bool, start: int | None = None, end: int | None = None) -> tuple[dict[str, int], list[int]]:
        s = self._sketch
        pole_ids = [s.add_point(float(x), float(y)) for x, y in poles]
        weights = [s.add_param(1.0, fixed=True) for _ in poles]
        knot_ids = [s.add_param(float(k), fixed=True) for k in knots]
        if start is None:  # a fit-point spline ties its start and end to its fit points
            start = s.add_point(*poles[0])
        if end is None:
            end = s.add_point(*poles[-1])
        bs = s.add_bspline(start, end, pole_ids, weights, knot_ids, [int(m) for m in mults], int(degree), bool(periodic))
        return {"id": bs, "start": start, "end": end}, pole_ids

    def add_point_set(self, entity_id: str, kind: str, points: dict[str, tuple[float, float]]) -> None:
        """An entity that is only named points (text: its frame's two corners)."""
        self._check_new(entity_id)
        for role, (x, y) in points.items():
            self._new_point(f"{entity_id}.{role}", x, y)
        self._curves[entity_id] = (kind, -1)
        self._params[entity_id] = [p for role in points for p in self._point_params[f"{entity_id}.{role}"]]
        self._point_sets[entity_id] = [f"{entity_id}.{role}" for role in points]
        self._order.append(entity_id)

    def _check_new(self, entity_id: str) -> None:
        if entity_id in self._curves:
            raise SolverError(f"Entity {entity_id} was added twice")

    def entity_ids(self) -> list[str]:
        return list(self._order)

    # -- references -----------------------------------------------------------
    def _point_id(self, ref: str) -> int:
        if ref == ORIGIN:
            return self._origin_point()
        try:
            return self._points[ref]
        except KeyError:
            raise SolverError(f"{ref} is not a point of this sketch") from None

    def _origin_point(self) -> int:
        """The sketch origin as a fixed point at (0, 0), made once on first
        use like the axes: it adds no degrees of freedom, and a point joined
        to it can no longer move (reference 6.9)."""
        if self._origin is None:
            self._origin = self._sketch.add_fixed_point(0.0, 0.0)
        return self._origin

    def _curve(self, ref: str, *kinds: str) -> tuple[str, int]:
        try:
            kind, sid = self._curves[ref]
        except KeyError:
            what = "a point" if "." in ref else "an entity"
            raise SolverError(f"{ref} is not {what} of this sketch") from None
        if kinds and kind not in kinds:
            raise SolverError(f"{ref} is a {kind}, which this constraint does not accept")
        return kind, sid

    def _is_point(self, ref: str) -> bool:
        return ref in self._points or ref == ORIGIN

    def _curve_points(self, entity_id: str) -> list[str]:
        kind = self._curves[entity_id][0]
        if kind == "point":
            return [entity_id]
        if kind == "line":
            return [f"{entity_id}.start", f"{entity_id}.end"]
        if kind in ("circle", "ellipse"):
            return [f"{entity_id}.center"]
        if kind == "spline":
            return list(self._splines[entity_id]["fit"])
        if kind == "bspline":
            return [f"{entity_id}.start", f"{entity_id}.end"]
        if entity_id in self._point_sets:
            return list(self._point_sets[entity_id])
        return [f"{entity_id}.center", f"{entity_id}.start", f"{entity_id}.end"]

    # -- constraints ----------------------------------------------------------
    def add_constraint(self, constraint_id: str, type: str, refs: list[str], value: float | None = None, driving: bool = True, params: dict | None = None) -> None:
        if constraint_id in self._tags or any(c[0] == constraint_id for c in self._pending_tangents + self._pending_curvatures):
            raise SolverError(f"Constraint {constraint_id} was added twice")
        self._constraint_params[constraint_id] = dict(params or {})
        if type not in CONSTRAINT_TYPES:
            raise SolverError(f"Unknown constraint type {type!r} on {constraint_id}")
        refs = list(refs)
        self._constraints.append((constraint_id, type, refs, value, driving))
        planned = constraint_id in self._planned_joints or (constraint_id in self._planned_fixes and refs[0] in self._order)
        if planned and not self._constants_held:
            # decision 445 (a): an equation ``_hold_fixed_as_constants`` would clear at once is never made (a Fix naming
            # no loaded entity goes the usual way, to its usual refusal)
            if type == "coincident":
                self._coincident_pairs.append((refs[0], refs[1]))
            self._tags[constraint_id] = []
            return
        if type == "tangent":
            self._need(constraint_id, refs, 2)
            for ref in refs:
                self._curve(ref, *CURVE_KINDS)
            self._pending_tangents.append((constraint_id, refs, driving))
            self._tags[constraint_id] = []  # filled at the first solve
            return
        if type == "curvature":
            self._need(constraint_id, refs, 2)
            kinds = sorted(self._curve(ref, *CURVE_KINDS)[0] for ref in refs)
            if kinds not in (["line", "spline"], ["arc", "spline"]):
                raise SolverError(f"{constraint_id}: Curvature joins a spline's end to a line or an arc")
            self._pending_curvatures.append((constraint_id, refs, driving))
            self._tags[constraint_id] = []
            return
        method = getattr(self, f"_c_{type}")
        tags = method(constraint_id, refs, value, driving)
        self._record(constraint_id, tags)

    def _record(self, constraint_id: str, tags: list[int]) -> None:
        self._tags[constraint_id] = list(tags)
        for tag in tags:
            self._tag_owner[int(tag)] = constraint_id

    @staticmethod
    def _need(constraint_id: str, refs: list[str], count: int) -> None:
        if len(refs) != count:
            raise SolverError(f"{constraint_id} needs {count} reference(s), got {len(refs)}")

    def _value_param(self, constraint_id: str, value: float | None, driving: bool) -> int:
        if value is None:
            raise SolverError(f"{constraint_id} needs a value")
        param = self._sketch.add_param(float(value), fixed=driving)
        self._values[constraint_id] = param
        return param

    def _c_coincident(self, cid: str, refs: list[str], value, driving: bool) -> list[int]:
        self._need(cid, refs, 2)
        a, b = refs
        if self._is_point(a) and self._is_point(b):
            self._coincident_pairs.append((a, b))
            return [self._sketch.coincident(self._point_id(a), self._point_id(b), driving=driving)]
        if self._is_point(b) and not self._is_point(a):
            a, b = b, a
        if not self._is_point(a):
            raise SolverError(f"{cid}: coincident needs two points, or a point and a curve")
        kind, sid = self._curve(b, *CURVE_KINDS)
        pt = self._point_id(a)
        self._points_on_curves.append((a, b))
        if kind == "line":
            return [self._sketch.point_on_line(pt, sid, driving=driving)]
        if kind == "circle":
            return [self._sketch.point_on_circle(pt, sid, driving=driving)]
        if kind in ("ellipse", "ellipse_arc"):
            return [self._sketch.point_on_ellipse(pt, self._ellipse_id(b), driving=driving)]
        if kind in ("spline", "bspline"):
            # on a B-spline at a free parameter, started at the nearest point of the curve as it is now
            place = self._nearest_parameter(b, self.point(a))
            if self._splines[b]["periodic"]:  # on the curve run twice round, half a lap or more from either end of it
                first, lap = float(self._splines[b]["knots"][0]), float(self._splines[b]["knots"][-1]) - float(self._splines[b]["knots"][0])
                sid, place = self._twice_round(b), place + lap if place - first < lap / 2 else place
            u = self._sketch.add_param(place)
            self._internal_params.append(u)
            tag = self._sketch.point_on_bspline(pt, sid, u, driving=driving)
            if self._splines[b]["periodic"]:
                self._round.append((u, first, lap, tag))
            return [tag]
        return [self._sketch.point_on_arc(pt, sid, driving=driving)]

    def _spline_curve(self, entity_id: str):
        from jjcad.core.sketch.splines import curve2d

        data = self._splines[entity_id]
        poles = [self._sketch.get_point(pid) for pid in data["poles"]]
        return curve2d(poles, data["knots"], data["mults"], data["degree"], data["periodic"])

    def _nearest_parameter(self, entity_id: str, point: tuple[float, float]) -> float:
        from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
        from OCP.gp import gp_Pnt2d

        projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*point), self._spline_curve(entity_id))
        if projector.NbPoints() == 0:
            raise SolverError(f"{entity_id}: the point cannot be put on the spline from where it is")
        u, data = float(projector.LowerDistanceParameter()), self._splines[entity_id]
        return float(data["knots"][0]) if data["periodic"] and u >= data["knots"][-1] else u  # a closed curve's seam: its first knot (E29 (a))

    def _axis(self, cid: str, refs: list[str], driving: bool, line_fn, points_fn) -> list[int]:
        if len(refs) == 1:
            _kind, sid = self._curve(refs[0], "line")
            return [line_fn(sid, driving=driving)]
        self._need(cid, refs, 2)
        return [points_fn(self._point_id(refs[0]), self._point_id(refs[1]), driving=driving)]

    def _c_horizontal(self, cid, refs, value, driving) -> list[int]:
        return self._axis(cid, refs, driving, self._sketch.horizontal, self._sketch.horizontal_points)

    def _c_vertical(self, cid, refs, value, driving) -> list[int]:
        return self._axis(cid, refs, driving, self._sketch.vertical, self._sketch.vertical_points)

    def _c_fix(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 1)
        ref = refs[0]
        tags: list[int] = []
        if self._is_point(ref) and self._curves.get(ref, ("point",))[0] == "point":
            x, y = self.point(ref)
            tags.extend(self._sketch.fix_point(self._point_id(ref), x, y, driving=driving))
            return tags
        kind, sid = self._curve(ref)
        if kind in ("spline", "bspline"):
            # the poles: the fit points (or the clamped ends) follow from them, so fixing those too would be redundant
            for pid in self._splines[ref]["poles"]:
                x, y = self._sketch.get_point(pid)
                tags.extend(self._sketch.fix_point(pid, x, y, driving=driving))
            return tags
        if kind == "ellipse":
            data = self._ellipses[ref]
            for pid in (self._point_id(f"{ref}.center"), data["focus"]):
                x, y = self._sketch.get_point(pid)
                tags.extend(self._sketch.fix_point(pid, x, y, driving=driving))
            value = self._sketch.add_param(self._sketch.get_param(data["radmin"]), fixed=True)
            tags.append(self._sketch.difference(value, data["radmin"], self._zero(), driving=driving))
            return tags
        if kind == "ellipse_arc":
            # the centre, the focus, the minor radius and both angles: seven equations for seven degrees of freedom
            data = self._ellipses[ref]
            for pid in (self._point_id(f"{ref}.center"), data["focus"]):
                x, y = self._sketch.get_point(pid)
                tags.extend(self._sketch.fix_point(pid, x, y, driving=driving))
            for param in (data["radmin"], data["t0"], data["t1"]):
                value = self._sketch.add_param(self._sketch.get_param(param), fixed=True)
                tags.append(self._sketch.difference(value, param, self._zero(), driving=driving))
            return tags
        if kind == "arc":
            # centre, start point and sweep: five equations for the arc's five degrees of
            # freedom (fixing all three points plus the radius wrote seven, two redundant)
            _cx, _cy, _r, a0, a1 = self.arc(ref)
            for point_ref in (f"{ref}.center", f"{ref}.start"):
                x, y = self.point(point_ref)
                tags.extend(self._sketch.fix_point(self._point_id(point_ref), x, y, driving=driving))
            sweep = self._sketch.add_param(a1 - a0, fixed=True)
            tags.append(self._sketch.arc_angle(sid, sweep, driving=driving))
            return tags
        for point_ref in self._curve_points(ref):
            x, y = self.point(point_ref)
            tags.extend(self._sketch.fix_point(self._point_id(point_ref), x, y, driving=driving))
        if kind == "circle":
            param = self._sketch.add_param(self.circle(ref)[2], fixed=True)
            tags.append(self._sketch.circle_radius(sid, param, driving=driving))
        return tags

    def _zero(self) -> int:
        if self._zero_param is None:
            self._zero_param = self._sketch.add_param(0.0, fixed=True)
        return self._zero_param

    def _constant(self, value: float) -> int:
        return self._sketch.add_param(float(value), fixed=True)

    # -- chunk 4: the ellipse's axis ends, the composites, the sweep ----------------
    def _c_ellipse_major(self, cid, refs, value, driving) -> list[int]:
        return self._ellipse_axis(cid, refs, driving, "Major")

    def _c_ellipse_minor(self, cid, refs, value, driving) -> list[int]:
        return self._ellipse_axis(cid, refs, driving, "Minor")

    def _ellipse_axis(self, cid: str, refs: list[str], driving: bool, which: str) -> list[int]:
        self._need(cid, refs, 2)
        eid = self._ellipse_id(refs[0])
        pt = self._point_id(refs[1])
        t = planegcs.InternalAlignmentType
        return [
            self._sketch.internal_alignment_point2ellipse(eid, pt, getattr(t, f"EllipsePositive{which}X"), driving=driving),
            self._sketch.internal_alignment_point2ellipse(eid, pt, getattr(t, f"EllipsePositive{which}Y"), driving=driving),
        ]

    def _c_polygon(self, cid, refs, value, driving) -> list[int]:
        """[centre point, line 1 ... line n]: every vertex (each line's start)
        as far from the centre as the others, every side as long as the
        others; two shared free parameters, read from the geometry."""
        if len(refs) < 4:
            raise SolverError(f"{cid}: a polygon needs a centre point and at least three sides")
        centre, lines = refs[0], refs[1:]
        for line in lines:
            self._curve(line, "line")
        s = self._sketch
        c = self._point_id(centre)
        r = s.add_param(math.dist(self.point(centre), self.point(f"{lines[0]}.start")))
        side = s.add_param(math.dist(self.point(f"{lines[0]}.start"), self.point(f"{lines[0]}.end")))
        self._internal_params += [r, side]
        tags = [s.p2p_distance(c, self._point_id(f"{line}.start"), r, driving=driving) for line in lines]
        tags += [s.p2p_distance(self._point_id(f"{line}.start"), self._point_id(f"{line}.end"), side, driving=driving) for line in lines]
        return tags

    def _c_slot_arc(self, cid, refs, value, driving) -> list[int]:
        """[path, outer, inner, start cap, end cap]: the parametric curved slot
        of spike C (one free half-width; the outer and inner arcs concentric
        with the path at radius plus and minus it, the same angles; the caps
        centred on the path's ends with the half-width as radius and angles
        from the path's). The joints coincide by construction."""
        self._need(cid, refs, 5)
        for ref in refs:
            self._curve(ref, "arc")
        path, outer, inner, cap0, cap1 = (self._params[r] for r in refs)
        s = self._sketch
        cx, cy, r, a0, a1 = 0, 1, 2, 3, 4
        w = s.add_param(self.arc(refs[3])[2])
        self._internal_params.append(w)
        self._slots.append((list(refs), w))
        zero, half, full = self._zero(), self._constant(math.pi), self._constant(2 * math.pi)
        d = s.difference
        tags = [
            d(path[cx], outer[cx], zero, driving=driving), d(path[cy], outer[cy], zero, driving=driving),
            d(path[cx], inner[cx], zero, driving=driving), d(path[cy], inner[cy], zero, driving=driving),
            d(path[r], outer[r], w, driving=driving), d(inner[r], path[r], w, driving=driving),
            d(path[a0], outer[a0], zero, driving=driving), d(path[a1], outer[a1], zero, driving=driving),
            d(path[a0], inner[a0], zero, driving=driving), d(path[a1], inner[a1], zero, driving=driving),
            d(w, cap0[r], zero, driving=driving), d(w, cap1[r], zero, driving=driving),
            d(path[a0], cap0[a0], half, driving=driving), d(path[a0], cap0[a1], full, driving=driving),
            d(path[a1], cap1[a0], zero, driving=driving), d(path[a1], cap1[a1], half, driving=driving),
        ]
        for cap, end in ((refs[3], f"{refs[0]}.start"), (refs[4], f"{refs[0]}.end")):
            tags.append(s.coincident(self._point_id(f"{cap}.center"), self._point_id(end), driving=driving))
        return tags

    def _c_offset(self, cid, refs, value, driving) -> list[int]:
        """[source curves..., copy curves...] with ``params`` ``sources`` (how many come first), ``of``
        (each copy's source index) and ``distance`` (chunk 5 item 5; ``core.sketch.offset``): one shared
        distance parameter. Each copy is tied to its source: a line copy parallel at the distance
        (``p2l_distance`` of its start), an arc or circle copy concentric with its radius the distance
        larger or smaller (``difference``), an ellipse's or a spline's fit-point copy held as constants
        (``_hold_fixed_as_constants``) and re-fitted from the solved source afterwards. The joints between
        the copies are the link's: the model's point-to-point coincidents between two copies are implied by
        it and their equations cleared (a joint beside the parallel and concentric forms is the tangent
        double root of KB A1, named redundant on the bracket's tangent joints), and each joint end is held
        on the other copy's curve at a corner, or on the normal through the source joint at a tangent
        joint (the radius through it for an arc, the perpendicular for two lines); an open end is held on
        the normal through the source's end. In a result that was cut down (``offset.clean``: not one copy a
        source) the pieces meet at crossings too, of sources that need not be neighbours, and a crossing is a
        corner: read from the sources' nearest ends it could pass for a tangent joint and get equations the
        geometry never met (queue row Q22, item E26, S195). A joint with a constant copy keeps its own equations (they pin
        the free copy's end to the constant one) and that copy drops its distance equation, which the pin
        gives. A closed loop's copy keeps one degree of freedom, the distance, which the offset dimension
        fixes."""
        p = self._constraint_params.get(cid, {})
        n = int(p.get("sources", len(refs) // 2))
        sources, copies = refs[:n], refs[n:]
        of = [int(i) for i in p.get("of", range(len(copies)))]
        if not copies or len(of) != len(copies) or any(i >= n for i in of):
            raise SolverError(f"{cid}: an offset link's params do not match its references")
        s = self._sketch
        w = s.add_param(abs(float(p.get("distance", 1.0))))
        self._internal_params.append(w)
        self._offsets[cid] = w
        source_of = {copy: sources[of[k]] for k, copy in enumerate(copies)}
        whole = len(copies) == n and sorted(of) == list(range(n))  # one copy a source: not a result cut down (``offset.one_to_one``)
        joints = []
        for jcid, type_, jrefs, _v, _d in self._constraints:  # the model's joints between two copies of this link
            if type_ != "coincident" or len(jrefs) != 2 or not all(self._is_point(r) for r in jrefs):
                continue
            a, b = jrefs
            ea, eb = a.split(".", 1)[0], b.split(".", 1)[0]
            # one copy's own two ends joined: a constant copy of a spline whose ends are joined to each other (F17)
            if (ea != eb or self._curves[ea][0] == "spline") and ea in source_of and eb in source_of:
                joints.append((jcid, a, b, ea, eb))
        constant = {copy for copy in copies if self._curves[copy][0] == "spline"}
        held = {copy: sum(1 for _j, _a, _b, ea, eb in joints if (ea == copy and eb in constant) or (eb == copy and ea in constant)) for copy in copies}
        tags: list[int] = []
        for copy, source in source_of.items():  # the carriers
            (ks, sid), (kc, copy_sid) = self._curve(source), self._curve(copy)
            if ks == "line" and kc == "line":
                if held[copy] < 2:
                    tags.append(s.parallel(copy_sid, sid, driving=driving))
                if held[copy] == 0:
                    tags.append(s.p2l_distance(self._point_id(f"{copy}.start"), sid, w, driving=driving))
            elif ks in ("arc", "circle") and kc in ("arc", "circle"):
                if held[copy] < 2:
                    tags.append(s.coincident(self._point_id(f"{copy}.center"), self._point_id(f"{source}.center"), driving=driving))
                if held[copy] != 1:
                    rs, rc = self._params[source][2], self._params[copy][2]
                    if float(s.get_param(rc)) >= float(s.get_param(rs)):
                        tags.append(s.difference(rs, rc, w, driving=driving))
                    else:
                        tags.append(s.difference(rc, rs, w, driving=driving))
            elif kc == "spline":
                self._offset_constants.append(copy)
            else:
                raise SolverError(f"{cid}: an offset copy must be a line, an arc, a circle or a spline, not a {kc}")
        joined: set[str] = set()
        for jcid, a, b, ea, eb in joints:
            joined.update((a, b))
            if ea in constant and eb in constant:
                self._clear(jcid)  # two constants meet by construction
                continue
            if ea in constant or eb in constant:
                continue  # the joint's own equations pin the free copy's end to the constant one
            self._clear(jcid)  # implied by the link while it exists
            sa, sb = source_of[ea], source_of[eb]
            ja, jb = self._source_joint(sa, sb, self.point(a), self.point(b))
            # A cut-down result's pieces also meet at crossings, of sources that need not be neighbours: only a joint
            # whose two copy ends stand on the normals through the sources' joint ends is the chain's own (item E26).
            own = whole or (self._offset_end(sa, a) == ja and self._offset_end(sb, b) == jb)
            if own and self._tangent_joint(sa, sb, ja, jb):
                for end_ref, source, source_end in ((a, sa, ja), (b, sb, jb)):
                    tags.append(self._on_normal(end_ref, source, source_end, driving))
            else:
                tags.append(self._on_curve(a, eb, driving))
                tags.append(self._on_curve(b, ea, driving))
        for copy, source in source_of.items():  # the open ends
            kc, ks = self._curves[copy][0], self._curves[source][0]
            if kc not in ("line", "arc") or ks not in ("line", "arc"):
                continue
            for role in ("start", "end"):
                ref = f"{copy}.{role}"
                end = None if ref in joined else self._offset_end(source, ref)
                if end is not None:
                    tags.append(self._on_normal(ref, source, end, driving))
        return tags

    def _clear(self, constraint_id: str) -> None:
        """Take a constraint's equations out of the system (satisfied by construction or implied by a link)."""
        for tag in self._tags.get(constraint_id, []):
            self._sketch.clear_by_tag(tag)
            self._tag_owner.pop(int(tag), None)
        self._tags[constraint_id] = []

    def _source_end_at(self, source: str, joint: tuple[float, float]) -> str:
        """The source's end at a joint point (the nearer of its two)."""
        return min((f"{source}.start", f"{source}.end"), key=lambda e: math.dist(self.point(e), joint))

    def _direction_at(self, source: str, at: tuple[float, float]) -> tuple[float, float]:
        """A line's direction, or an arc's tangent direction at ``at`` (up to sign)."""
        if self._curves[source][0] == "line":
            (x0, y0), (x1, y1) = self.point(f"{source}.start"), self.point(f"{source}.end")
            dx, dy = x1 - x0, y1 - y0
        else:
            cx, cy = self.point(f"{source}.center")
            dx, dy = -(at[1] - cy), at[0] - cx
        n = math.hypot(dx, dy) or 1.0
        return (dx / n, dy / n)

    def _source_joint(self, sa: str, sb: str, at_a: tuple[float, float], at_b: tuple[float, float]) -> tuple[str, str]:
        """The two sources' ends at a joint of their copies, whose two ends stand at ``at_a`` and ``at_b``: the
        ends a model coincident joins (of several, the pair nearest), else each source's end nearer its own copy's
        end. Read from the model first, not from where the copies are: Scale and Move/Copy move part of a chain
        before the solve, so one copy at the joint can have moved and the other not (X15's review: a copy chain
        offset again). Each source against its own copy's end, never both against one place: a held solve drops
        the sources' joint and leaves one source, with its copy, far from the other, where the far source's wrong
        end was the nearer to the other copy's end (seed 189094, item E26, S196)."""
        ends_a, ends_b = (f"{sa}.start", f"{sa}.end"), (f"{sb}.start", f"{sb}.end")
        pairs = []
        for _cid, type_, refs, _v, _d in self._constraints:
            if type_ == "coincident" and len(refs) == 2:
                if refs[0] in ends_a and refs[1] in ends_b:
                    pairs.append((refs[0], refs[1]))
                elif refs[1] in ends_a and refs[0] in ends_b:
                    pairs.append((refs[1], refs[0]))
        if pairs:
            return min(pairs, key=lambda p: math.dist(self.point(p[0]), at_a) + math.dist(self.point(p[1]), at_b))
        return self._source_end_at(sa, at_a), self._source_end_at(sb, at_b)

    def _tangent_joint(self, sa: str, sb: str, ja: str, jb: str) -> bool:
        """Two sources meet smoothly at their joint ends ``ja`` and ``jb`` (collinear lines, a line tangent to an
        arc, two tangent arcs), each read at its own end: read at the copies' joint, where one source may have
        moved and the other not, a tangent joint read as a corner (X15's review)."""
        (ax, ay), (bx, by) = self._direction_at(sa, self.point(ja)), self._direction_at(sb, self.point(jb))
        return abs(ax * by - ay * bx) <= 1e-6

    def _on_normal(self, end_ref: str, source: str, source_end: str, driving: bool) -> int:
        """Hold a copy's end on the normal of its source through the source's end: the perpendicular through it
        for a line, the radius through it for an arc."""
        s = self._sketch
        if self._curves[source][0] == "line":
            return s.perpendicular(s.add_line(self._point_id(source_end), self._point_id(end_ref)), self._curves[source][1], driving=driving)
        radius = s.add_line(self._point_id(f"{source}.center"), self._point_id(source_end))
        return s.point_on_line(self._point_id(end_ref), radius, driving=driving)

    def _on_curve(self, point_ref: str, copy: str, driving: bool) -> int:
        """Hold a point on a copy's curve as extended (a corner: the crossing of the two offset curves)."""
        s = self._sketch
        kind, sid = self._curves[copy]
        pid = self._point_id(point_ref)
        if kind == "line":
            return s.point_on_line(pid, sid, driving=driving)
        if kind == "circle":
            return s.point_on_circle(pid, sid, driving=driving)
        return s.point_on_arc(pid, sid, driving=driving)

    def _offset_end(self, source: str, copy_end: str) -> str | None:
        """The source's end an open copy end stands for: the nearer one, when the copy end lies on the normal
        (or the radius) through it, the offset of that end; None for a copy end cut elsewhere."""
        ends = [f"{source}.start", f"{source}.end"]
        xy = self.point(copy_end)
        end = min(ends, key=lambda e: math.dist(self.point(e), xy))
        ex, ey = self.point(end)
        if self._curves[source][0] == "line":
            (x0, y0), (x1, y1) = self.point(ends[0]), self.point(ends[1])
            ux, uy = x1 - x0, y1 - y0
            along = abs((xy[0] - ex) * ux + (xy[1] - ey) * uy) / (math.hypot(ux, uy) or 1.0)
            return end if along <= 1e-6 else None
        cx, cy = self.point(f"{source}.center")
        diff = (math.atan2(xy[1] - cy, xy[0] - cx) - math.atan2(ey - cy, ex - cx) + math.pi) % (2 * math.pi) - math.pi
        return end if abs(diff) <= 1e-6 else None

    def offset_distance(self, constraint_id: str) -> float:
        """An offset link's shared distance as solved (``core.sketch.offset.after_solve``)."""
        return float(self._sketch.get_param(self._offsets[constraint_id]))

    # -- the pattern composite (chunk 5 item 7; core.sketch.pattern; spike J) ------------------------------------
    def _tie_points(self, entity_id: str) -> list[tuple[str, int, tuple[int, int]]]:
        """The points a copy's tie covers, as (key, point id, (x, y) params): an entity's point references, an
        ellipse's focus, and a spline's or a B-spline's poles alone (pole for pole, as Mirror's form: the fit
        points, the curve's own start and end and a B-spline's ends follow the poles by the entity's own
        equations, and tying them too named the tie redundant). An arc's or an elliptical arc's ends follow its
        centre, radius and angles by its own rules, so they are left alone too."""
        kind = self._curves[entity_id][0]
        if kind == "point":
            refs = [entity_id]
        elif kind == "line":
            refs = [f"{entity_id}.start", f"{entity_id}.end"]
        elif kind in ("circle", "arc", "ellipse", "ellipse_arc"):
            refs = [f"{entity_id}.center"]
        elif kind in ("spline", "bspline"):
            refs = []
        else:
            refs = list(self._point_sets.get(entity_id, []))
        out = [(ref, self._points[ref], self._point_params[ref]) for ref in refs]
        if kind in ("ellipse", "ellipse_arc"):
            focus = self._ellipses[entity_id]["focus"]
            out.append((f"{entity_id}#focus", focus, tuple(self._sketch.solver.get_point_param_ids(focus))))
        if kind in ("spline", "bspline"):
            for i, pid in enumerate(self._splines[entity_id]["poles"]):
                out.append((f"{entity_id}.pole{i}", pid, tuple(self._sketch.solver.get_point_param_ids(pid))))
        return out

    def _tie_scalars(self, entity_id: str) -> list[tuple[str, int]]:
        """(what, param) for an entity's parameters that are not points: ``length`` for a radius (equal in every
        copy), ``angle`` for an arc's absolute angles (turned with a circular copy), ``param`` for an elliptical
        arc's parameters (measured from its own axis, so equal)."""
        kind = self._curves[entity_id][0]
        p = self._params[entity_id]
        if kind == "circle":
            return [("length", p[2])]
        if kind == "arc":
            return [("length", p[2]), ("angle", p[3]), ("angle", p[4])]
        if kind == "ellipse":
            return [("length", p[4])]
        if kind == "ellipse_arc":
            return [("length", p[4]), ("param", p[5]), ("param", p[6])]
        return []

    def _c_pattern(self, cid, refs, value, driving) -> list[int]:
        """[seeds..., copies..., the direction lines or the centre] with ``params`` ``kind``, ``seeds`` (how many
        come first), ``instances`` (each copy instance's index) and the settings (``core.sketch.pattern``). Every
        parameter of each copy is tied to its seed's by the pattern's own fixed steps (decision 19: a pattern adds
        no freedom), spike J's form: a rectangular copy's points by ``difference`` relations along the sketch axes,
        or, along a picked direction line, by a leg of fixed length at the line's angle (``p2p_angle`` on the line
        and on the leg, their difference fixed; with Direction 1 picked and no Direction 2 line, Direction 2 is a
        quarter turn on, decision 26); a circular copy's points at the seed point's distance from the centre
        (one shared parameter per seed point) and its angle one fixed turn on. Radii and an elliptical arc's
        parameters are equal; an arc's absolute angles turn with a circular copy. One point per joint: a point
        the instance's own joints already hold is not tied again (spike J: every point tied named 32 equations
        redundant on a 3 x 2 pattern of a rectangle). A seed point joined to its copy's point by a coincident (a
        point on the circular centre, decision 29) is held by that joint, not tied."""
        from jjcad.core.sketch.pattern import angle_step, step_of

        p = self._constraint_params.get(cid, {})
        kind = p.get("kind")
        n = int(p.get("seeds", 0))
        instances = list(p.get("instances", []))
        seeds = refs[:n]
        copies = [refs[n + k * n:n + (k + 1) * n] for k in range(len(instances))]
        if kind not in ("rectangular", "circular") or not seeds or any(len(c) != n for c in copies):
            raise SolverError(f"{cid}: a pattern's params do not match its references")
        for eid in refs[:n + n * len(instances)]:
            self._curve(eid)
        s = self._sketch
        zero = self._zero()
        joined = set()
        for _jcid, type_, jrefs, _v, _d in self._constraints:
            if type_ == "coincident" and len(jrefs) == 2 and all(self._is_point(r) for r in jrefs):
                joined.add((jrefs[0], jrefs[1]))
                joined.add((jrefs[1], jrefs[0]))
        tags: list[int] = []
        for number, instance in enumerate(copies):  # every copy point, its seed point and its instance (``_clear_pattern_joints``)
            for seed, copy in zip(seeds, instance):
                for role in self._roles_of(seed):
                    point = f"{copy}.{role}" if role else copy
                    self._pattern_pairs.append((point, f"{seed}.{role}" if role else seed))
                    self._pattern_instance[point] = (cid, number)
        if kind == "rectangular":
            d1, d2 = p["direction1"], p["direction2"]
            s1 = step_of(float(d1["distance"]), int(d1["quantity"]), p.get("distance_type", "extent"))
            s2 = step_of(float(d2["distance"]), int(d2["quantity"]), p.get("distance_type", "extent"))
            lines = [d.get("line") for d in (d1, d2)]
            phi: dict[int, int] = {}  # direction -> the angle parameter of its line
            for which, line in enumerate(lines):
                if line:
                    (x0, y0), (x1, y1) = self.point(f"{line}.start"), self.point(f"{line}.end")
                    phi[which] = s.add_param(math.atan2(y1 - y0, x1 - x0))
                    self._internal_params.append(phi[which])
                    tags.append(s.p2p_angle(self._point_id(f"{line}.start"), self._point_id(f"{line}.end"), phi[which], driving=driving))
            if lines[0] and not lines[1]:
                phi[1] = phi[0]  # Direction 2 perpendicular to the picked Direction 1 (decision 26)
            u1 = self._unit_of(lines[0]) if lines[0] else (1.0, 0.0)
            u2 = self._unit_of(lines[1]) if lines[1] else ((-u1[1], u1[0]) if lines[0] else (0.0, 1.0))
            for index, instance in zip(instances, copies):
                i, j = int(index[0]), int(index[1])
                legs = [(amount, which, u) for amount, which, u in ((i * s1, 0, u1), (j * s2, 1, u2)) if abs(amount) > 1e-12]
                for seed, copy in zip(seeds, instance):
                    for (sref, spid, sparams), (cref, cpid, cparams) in zip(self._tie_points(seed), self._tie_points(copy)):
                        if (sref, cref) in joined:
                            continue
                        tags += self._translate_legs(spid, sparams, cpid, cparams, legs, phi, zero, driving)
                    for (what, sp), (_w, cp) in zip(self._tie_scalars(seed), self._tie_scalars(copy)):
                        tags.append(s.difference(sp, cp, zero, driving=driving))
            return tags
        centre_ref = p["center"]
        centre = self._point_id(centre_ref)
        cx, cy = self.point(centre_ref)
        step = angle_step(p)
        polar: dict[str, tuple[int, int]] = {}  # a seed point -> its (distance, angle) parameters about the centre
        for index, instance in zip(instances, copies):
            theta = int(index) * step
            theta_param = self._constant(theta)
            for seed, copy in zip(seeds, instance):
                for (sref, spid, sparams), (cref, cpid, cparams) in zip(self._tie_points(seed), self._tie_points(copy)):
                    if (sref, cref) in joined:
                        continue
                    sx, sy = s.get_point(spid)
                    if math.hypot(sx - cx, sy - cy) <= 1e-9:  # on the centre with its joint deleted: held together
                        tags.append(s.coincident(spid, cpid, driving=driving))
                        continue
                    if sref not in polar:
                        rho = s.add_param(math.hypot(sx - cx, sy - cy))
                        phi_s = s.add_param(math.atan2(sy - cy, sx - cx))
                        self._internal_params += [rho, phi_s]
                        tags += [s.p2p_distance(centre, spid, rho, driving=driving), s.p2p_angle(centre, spid, phi_s, driving=driving)]
                        polar[sref] = (rho, phi_s)
                    rho, phi_s = polar[sref]
                    phi_c = s.add_param(float(s.get_param(phi_s)) + theta)
                    self._internal_params.append(phi_c)
                    tags += [s.p2p_distance(centre, cpid, rho, driving=driving), s.p2p_angle(centre, cpid, phi_c, driving=driving),
                             s.difference(phi_s, phi_c, theta_param, driving=driving)]
                for (what, sp), (_w, cp) in zip(self._tie_scalars(seed), self._tie_scalars(copy)):
                    if what == "angle":  # the turn as the copy carries it: theta up to whole turns (an arc's angles are wrapped)
                        tags.append(s.difference(sp, cp, self._constant(float(s.get_param(cp)) - float(s.get_param(sp))), driving=driving))
                    else:
                        tags.append(s.difference(sp, cp, zero, driving=driving))
        return tags

    def _roles_of(self, entity_id: str) -> list[str]:
        """Every point reference role of an entity ("" for a point entity itself)."""
        if self._curves[entity_id][0] == "point":
            return [""]
        prefix = f"{entity_id}."
        return [ref[len(prefix):] for ref in self._point_params if ref.startswith(prefix)]

    def _unit_of(self, line: str) -> tuple[float, float]:
        (x0, y0), (x1, y1) = self.point(f"{line}.start"), self.point(f"{line}.end")
        n = math.hypot(x1 - x0, y1 - y0)
        if n < 1e-9:
            raise SolverError(f"{line} has no length, so it cannot give a pattern its direction")
        return ((x1 - x0) / n, (y1 - y0) / n)

    def _clear_pattern_joints(self) -> None:
        """Before the geometry is first solved or moved: a joint between two copy points of one pattern instance
        whose seed points are joined already is implied by the ties (the copies' joints are the seed's, copied),
        and two equations for one fact are a redundancy (spike J: every point tied named 32 equations on a 3 x 2
        pattern of a rectangle), so its equations are cleared, as Mirror's are (``_clear_mirrored_joints``).
        Deleting the pattern brings the copies' joints back into force, so each copy stays a joined chain."""
        if self._pattern_joints_checked:
            return
        self._pattern_joints_checked = True
        if not self._pattern_pairs:
            return
        seed_of = dict(self._pattern_pairs)
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            while parent.get(x, x) != x:
                x = parent[x]
            return x

        for cid, type_, refs, _value, driving in self._constraints:  # the joints among the seeds (and everything else)
            if type_ != "coincident" or not driving or len(refs) != 2 or not all(self._is_point(r) for r in refs):
                continue
            a, b = refs
            if a in seed_of and b in seed_of:
                continue  # a copy's joint: judged below
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        for cid, type_, refs, _value, driving in self._constraints:
            if type_ != "coincident" or not driving or len(refs) != 2 or not all(self._is_point(r) for r in refs):
                continue
            a, b = refs
            # within one instance only: a joint across two instances is no copy of a seed's joint, and the pattern may part
            # it (session PP38's review round 1, major 6: it was cleared, so one that cannot hold read "ok")
            if (a in seed_of and b in seed_of and find(seed_of[a]) == find(seed_of[b]) and seed_of[a] != seed_of[b]
                    and self._pattern_instance[a] == self._pattern_instance[b]):
                self._clear(cid)

    def _translate_legs(self, spid: int, sparams, cpid: int, cparams, legs, phi: dict[int, int], zero: int, driving: bool) -> list[int]:
        """Tie a copy point to its seed point by the instance's legs: along a sketch axis a fixed ``difference`` on
        each coordinate; along a picked line a leg of fixed length at the line's angle (plus the fixed quarter
        turn of a perpendicular Direction 2). Two legs meet at a helper point."""
        s = self._sketch
        tags: list[int] = []
        if not legs:
            return [s.coincident(spid, cpid, driving=driving)]
        cur_pid, cur_params = spid, sparams
        for leg_index, (amount, which, u) in enumerate(legs):
            last = leg_index == len(legs) - 1
            if last:
                nxt_pid, nxt_params = cpid, cparams
            else:
                x, y = s.get_point(cur_pid)
                nxt_pid = s.add_point(x + amount * u[0], y + amount * u[1])
                nxt_params = tuple(s.solver.get_point_param_ids(nxt_pid))
                self._internal_params += list(nxt_params)
            if which not in phi:  # a sketch axis: the step is a fixed shift
                tags += [s.difference(cur_params[0], nxt_params[0], self._constant(amount * u[0]), driving=driving),
                         s.difference(cur_params[1], nxt_params[1], self._constant(amount * u[1]), driving=driving)]
            else:
                (x0, y0), (x1, y1) = s.get_point(cur_pid), s.get_point(nxt_pid)
                leg_angle = math.atan2(y1 - y0, x1 - x0)
                turn = leg_angle - float(s.get_param(phi[which]))
                turn = (turn + math.pi) % (2 * math.pi) - math.pi
                # the leg's angle starts where its turn from the line puts it, never at its own atan2: the two can
                # differ by a whole turn (a line along minus x reads pi, a leg a hair below it -pi), and the difference
                # equation below then starts 2 pi out (the random-order run's seed 187655, session PP19)
                phi_leg = s.add_param(float(s.get_param(phi[which])) + turn)
                self._internal_params.append(phi_leg)
                tags += [s.p2p_distance(cur_pid, nxt_pid, self._constant(abs(amount)), driving=driving),
                         s.p2p_angle(cur_pid, nxt_pid, phi_leg, driving=driving),
                         s.difference(phi[which], phi_leg, self._constant(turn), driving=driving)]
            cur_pid, cur_params = nxt_pid, nxt_params
        return tags

    def _c_sweep(self, cid, refs, value, driving) -> list[int]:
        """An arc's included angle (radians), signed the way the arc turns (X12). The end angle is set to the start plus
        it before the solve: a jump from 45 to 300 degrees otherwise converged to -60, the complement (spike C)."""
        self._need(cid, refs, 1)
        _kind, sid = self._curve(refs[0], "arc")
        cx, cy, radius, a0, a1 = self.arc(refs[0])
        value = -float(value) if value is not None and a1 < a0 else value  # an arc turning right holds its end clockwise
        param = self._value_param(cid, value, driving)
        if driving and value is not None:
            self._moved_at_load = self._moved_at_load or abs(a0 + float(value) - a1) > 1e-12
            a1 = a0 + float(value)
            self._sketch.set_param(self._params[refs[0]][4], a1)
            self.set_point(f"{refs[0]}.end", cx + radius * math.cos(a1), cy + radius * math.sin(a1))
        return [self._sketch.arc_angle(sid, param, driving=driving)]

    def _axis_line(self, ref: str) -> int:
        """The sketch's X or Y axis as a fixed line through the origin (made
        once, on first use): two fixed points, so it adds no degrees of
        freedom; an angle dimension to it fixes a line's direction (chunk 3
        item 9, a line's typed angle)."""
        if ref not in self._axes:
            dx, dy = AXES[ref]
            p1 = self._sketch.add_fixed_point(0.0, 0.0)
            p2 = self._sketch.add_fixed_point(float(dx), float(dy))
            self._axes[ref] = self._sketch.add_line(p1, p2)
        return self._axes[ref]

    def _line_or_axis(self, ref: str) -> int:
        return self._axis_line(ref) if ref in AXES else self._curve(ref, "line")[1]

    def _two_lines(self, cid: str, refs: list[str]) -> tuple[int, int]:
        self._need(cid, refs, 2)
        return self._line_or_axis(refs[0]), self._line_or_axis(refs[1])

    def _c_parallel(self, cid, refs, value, driving) -> list[int]:
        return [self._sketch.parallel(*self._two_lines(cid, refs), driving=driving)]

    def _c_perpendicular(self, cid, refs, value, driving) -> list[int]:
        return [self._sketch.perpendicular(*self._two_lines(cid, refs), driving=driving)]

    def _c_equal(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 2)
        (k1, s1), (k2, s2) = self._curve(refs[0], "line", "circle", "arc"), self._curve(refs[1], "line", "circle", "arc")
        if k1 == "line" and k2 == "line":
            # FreeCAD's form: two point-to-point distances sharing one free length parameter.
            # PlaneGCS's own equal_length hides the redundancy of a second equal dimension
            # (dof 5 where the geometry has 6, chunk 2 measurement); this form reports it.
            (x0, y0), (x1, y1) = self.point(f"{refs[0]}.start"), self.point(f"{refs[0]}.end")
            length = self._sketch.add_param(math.hypot(x1 - x0, y1 - y0))
            self._internal_params.append(length)
            return [
                self._sketch.p2p_distance(self._point_id(f"{refs[0]}.start"), self._point_id(f"{refs[0]}.end"), length, driving=driving),
                self._sketch.p2p_distance(self._point_id(f"{refs[1]}.start"), self._point_id(f"{refs[1]}.end"), length, driving=driving),
            ]
        if "line" in (k1, k2):
            raise SolverError(f"{cid}: Equal needs two lines, or two circles or arcs")
        if k1 == "circle" and k2 == "circle":
            return [self._sketch.equal_radius_cc(s1, s2, driving=driving)]
        if k1 == "arc" and k2 == "arc":
            return [self._sketch.equal_radius_aa(s1, s2, driving=driving)]
        circle, arc = (s1, s2) if k1 == "circle" else (s2, s1)
        return [self._sketch.equal_radius_ca(circle, arc, driving=driving)]

    def _c_concentric(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 2)
        for ref in refs:
            self._curve(ref, "circle", "arc")
        a, b = f"{refs[0]}.center", f"{refs[1]}.center"
        self._coincident_pairs.append((a, b))
        return [self._sketch.coincident(self._point_id(a), self._point_id(b), driving=driving)]

    def _c_midpoint(self, cid, refs, value, driving) -> list[int]:
        """A point at the middle of a line (the ends symmetric about it) or of an arc (9.2; chunk 6b item N19): on the
        arc's circle, its angle about the centre a parameter half way between the arc's two angles (m - a0 = h and
        a1 - m = h, h free), four equations on two new parameters, two degrees of freedom. The angle form holds the
        middle of either sweep, a negative one or one past a half turn, where the chord's perpendicular from the centre
        also meets the far side (the spike's cases: dof 0 on a fixed arc, 5 on a free arc and a free point)."""
        self._need(cid, refs, 2)
        point, curve = refs
        if not self._is_point(point):
            point, curve = curve, point
        kind, sid = self._curve(curve, "line", "arc")
        pt = self._point_id(point)
        if kind == "line":
            return [self._sketch.symmetric_point(self._point_id(f"{curve}.start"), self._point_id(f"{curve}.end"), pt, driving=driving)]
        s = self._sketch
        a0, a1 = self._params[curve][3], self._params[curve][4]
        v0, v1 = float(s.get_param(a0)), float(s.get_param(a1))
        middle, half = s.add_param((v0 + v1) / 2), s.add_param((v1 - v0) / 2)
        self._internal_params += [middle, half]
        self._points_on_curves.append((point, curve))  # on the arc: a Tangent there takes the angle form (KB A1)
        return [
            s.point_on_arc(pt, sid, driving=driving),
            s.p2p_angle(self._point_id(f"{curve}.center"), pt, middle, driving=driving),
            s.difference(a0, middle, half, driving=driving),
            s.difference(middle, a1, half, driving=driving),
        ]

    def _c_collinear(self, cid, refs, value, driving) -> list[int]:
        l1, l2 = self._two_lines(cid, refs)
        return [self._sketch.parallel(l1, l2, driving=driving), self._sketch.point_on_line(self._point_id(f"{refs[1]}.start"), l1, driving=driving)]

    def _mirror(self, axis: str, point: tuple[float, float]) -> tuple[float, float]:
        """The mirror image of ``point`` about the axis as it lies now (a line
        reflects, a point inverts)."""
        px, py = point
        if self._is_point(axis):
            cx, cy = self.point(axis)
            return (2 * cx - px, 2 * cy - py)
        (x0, y0), (x1, y1) = self.point(f"{axis}.start"), self.point(f"{axis}.end")
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        if length2 < DEGENERATE_LENGTH:
            return point
        t = ((px - x0) * dx + (py - y0) * dy) / length2
        fx, fy = x0 + t * dx, y0 + t * dy
        return (2 * fx - px, 2 * fy - py)

    def _symmetric_points(self, a: str, b: str, axis: str, driving: bool) -> list[int]:
        pa, pb = self._point_id(a), self._point_id(b)
        if self._is_point(axis):
            return [self._sketch.symmetric_point(pa, pb, self._point_id(axis), driving=driving)]
        return self._symmetric_about_line(pa, pb, self._curve(axis, "line")[1], driving)

    def _symmetric_about_line(self, pa: int, pb: int, line: int, driving: bool) -> list[int]:
        """Two points mirrored about a line. PlaneGCS's form is a Perpendicular between the line and the segment
        joining the pair, scaled by one over their lengths when the system is built, and the pair's midpoint on the
        line. A pair that mirrors onto itself (a point on the line or its extension: an end on the mirror line, U58)
        joins a segment of no length, so the scale was about 1e14 for the 1e-14 mm a copy lies off its original, and
        infinite once a solve had left the two equal: the Symmetry read as redundant (dof 11 for 4) or could not be
        solved at all after an undo, a redo or a reload (fault 4, decision 51). Such a pair is held instead by a unit
        helper segment from the first point square to the line, the second point on it, and the midpoint on the
        line: the same two equations, well conditioned at the line."""
        s = self._sketch
        (x1, y1), (x2, y2) = s.get_point(pa), s.get_point(pb)
        if math.hypot(x2 - x1, y2 - y1) > SHARED_POINT_TOLERANCE:
            return [s.symmetric_line(pa, pb, line, driving=driving)]
        ends = s.get_line(line)
        (ax, ay), (bx, by) = ends.p1, ends.p2
        length = math.hypot(bx - ax, by - ay) or 1.0
        q = s.add_point(x1 - (by - ay) / length, y1 + (bx - ax) / length)
        helper = s.add_line(pa, q)
        return [
            s.perpendicular(helper, line, driving=driving),
            s.p2p_distance(pa, q, self._constant(1.0), driving=driving),
            s.point_on_line(pb, helper, driving=driving),
            s.midpoint_on_line(s.add_line(pa, pb), line, driving=driving),
        ]

    def _c_symmetric(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 3)
        a, b, axis = refs
        if not self._is_point(axis):
            self._curve(axis, "line")
        if self._is_point(a) and self._is_point(b):
            self._mirrored(axis, (a, b))
            return self._symmetric_points(a, b, axis, driving)
        if self._is_point(a) or self._is_point(b):
            raise SolverError(f"{cid}: Symmetry needs two points, two lines, or two circles or arcs, then the axis")
        kind = self._curve(a)[0]
        if kind == self._curve(b)[0] and kind in MIRRORED_KINDS:
            return self._symmetric_copy(cid, a, b, axis, kind, driving)
        (ka, _sa), (kb, _sb) = self._curve(a, "line", "circle", "arc"), self._curve(b, "line", "circle", "arc")
        if ka == "line" and kb == "line":
            pairs = self._best_pairing(a, b, axis, ("start", "end"), ("start", "end"))
            self._mirrored(axis, *pairs)
            return [tag for p, q in pairs for tag in self._symmetric_points(p, q, axis, driving)]
        if "line" in (ka, kb):
            other = kb if ka == "line" else ka
            raise SolverError(f"{cid}: Symmetry needs two lines, or two circles or arcs, not a line and a {other}")
        if ka == "arc" and kb == "arc":
            return self._symmetric_arcs(a, b, axis, driving)
        if ka != "circle" or kb != "circle":
            raise SolverError(f"{cid}: Symmetry needs two circles or two arcs, not a circle and an arc")
        self._mirrored(axis, (f"{a}.center", f"{b}.center"))
        tags = self._symmetric_points(f"{a}.center", f"{b}.center", axis, driving)
        tags.extend(self._c_equal(cid, [a, b], None, driving))
        return tags

    def _symmetric_copy(self, cid: str, a: str, b: str, axis: str, kind: str, driving: bool) -> list[int]:
        """Symmetry between two entities of one kind that chunk 2's forms do not take (chunk 5 item 6, Mirror's
        copies): an ellipse by its centre and focus mirrored and an equal minor radius, five equations for its
        five degrees of freedom; an elliptical arc by its centre, its focus, one end pair and a shared sweep of
        its parameter (decision 1's arc form; the minor radius follows from the end on the curve, so an equal
        radius as well would be a double root); a spline or a B-spline pole for pole (spike J: mirrored by its fit
        points a spline kept its two end tangents free, by its poles it was held exactly with nothing named); a
        text by its frame's two corners."""
        s = self._sketch
        line = None if self._is_point(axis) else self._curve(axis, "line")[1]

        def mirror(pa: int, pb: int) -> list[int]:
            return [s.symmetric_point(pa, pb, self._point_id(axis), driving=driving)] if line is None else self._symmetric_about_line(pa, pb, line, driving)

        if kind in ("ellipse", "ellipse_arc"):
            da, db = self._ellipses[a], self._ellipses[b]
            pairs = [(f"{a}.center", f"{b}.center")]
            tags = [*self._symmetric_points(*pairs[0], axis, driving), *mirror(da["focus"], db["focus"])]
            if kind == "ellipse":
                tags.append(s.difference(da["radmin"], db["radmin"], self._zero(), driving=driving))
            else:
                ends = self._best_pairing(a, b, axis, ("start", "end"), ("end", "start"))
                tags += self._symmetric_points(*ends[0], axis, driving)
                sweep = s.add_param(float(s.get_param(da["t1"])) - float(s.get_param(da["t0"])))
                self._internal_params.append(sweep)
                tags += [s.difference(da["t0"], da["t1"], sweep, driving=driving), s.difference(db["t0"], db["t1"], sweep, driving=driving)]
                pairs += ends
            self._mirrored(axis, *pairs)
            return tags
        if kind in ("spline", "bspline"):
            pa, pb = self._splines[a]["poles"], self._splines[b]["poles"]
            if len(pa) != len(pb):
                raise SolverError(f"{cid}: Symmetry between two splines needs the same number of poles")
            if kind == "spline":
                self._mirrored(axis, *zip(self._splines[a]["fit"], self._splines[b]["fit"]))
            else:
                self._mirrored(axis, (f"{a}.start", f"{b}.start"), (f"{a}.end", f"{b}.end"))
            return [tag for p, q in zip(pa, pb) for tag in mirror(p, q)]
        pairs = [(f"{a}.{role}", f"{b}.{role}") for role in ("corner", "opposite")]  # a text's frame
        self._mirrored(axis, *pairs)
        return [tag for p, q in pairs for tag in self._symmetric_points(p, q, axis, driving)]

    def _mirrored(self, axis: str, *pairs: tuple[str, str]) -> None:
        """Record the point pairs a Symmetry holds mirrored about ``axis`` (``_clear_mirrored_joints`` reads them)."""
        self._mirror_pairs.extend((p, q, axis) for p, q in pairs)

    def _clear_mirrored_joints(self) -> None:
        """Before the geometry is first solved or moved: a joint between two points whose mirror images about
        one axis are joined already (Mirror copies the objects' joints, chunk 5 item 6) is implied by the
        Symmetry constraints, and two equations for one fact are a redundancy, so its equations are cleared;
        the earlier joint (the original's) is kept, in the order the constraints were made. Deleting a Symmetry
        brings the copy's joint back into force, so the copy stays a joined chain."""
        if self._mirror_joints_checked:
            return
        self._mirror_joints_checked = True
        if not self._mirror_pairs:
            return
        partner: dict[tuple[str, str], str] = {}
        for p, q, axis in self._mirror_pairs:
            partner[(p, axis)] = q
            partner[(q, axis)] = p
        axes = list(dict.fromkeys(axis for _p, _q, axis in self._mirror_pairs))
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            while parent.get(x, x) != x:
                x = parent[x]
            return x

        for cid, type_, refs, _value, driving in self._constraints:
            if type_ != "coincident" or not driving or len(refs) != 2 or not all(self._is_point(r) for r in refs):
                continue
            a, b = refs
            own_image = next((axis for axis in axes if partner.get((a, axis)) == b and not self._is_point(axis)), None)
            if own_image is not None:
                self._hold_joint_on_axis(cid, a, b, own_image)
            elif any((a, axis) in partner and (b, axis) in partner and find(partner[(a, axis)]) == find(partner[(b, axis)]) for axis in axes):
                self._clear(cid)
                continue
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

    def _hold_joint_on_axis(self, cid: str, point: str, image: str, axis: str) -> None:
        """A joint between a point and its own mirror image about a line (a V joined at its apex on its centreline,
        chunk 6b item N23, backlog P27, Confirm row U73): the pair's mirroring and the joint overlap, two equations for
        one fact, so the Symmetry was refused as already satisfied. A point joined to its own image lies on the axis,
        so while the Symmetry exists the joint's equations are replaced by that one, which with the pair's mirroring
        holds the two points together; the model keeps the joint (KB A18's rule), so deleting the Symmetry brings it
        back into force. A point already held on the axis needs nothing more: the joint is cleared alone
        (``_held_on_axis``)."""
        self._clear(cid)
        if self._held_on_axis(point, image, axis):
            return
        tag = self._sketch.point_on_line(self._point_id(point), self._curve(axis, "line")[1], driving=True)
        self._tags[cid] = [tag]
        self._tag_owner[int(tag)] = cid

    def _held_on_axis(self, point: str, image: str, axis: str) -> bool:
        """Whether the joined pair is held on the axis line already, so the joint's place takes no equation (N23's
        review, major 1): a point joined to it (by driving point-to-point coincidents, the sketch origin included) is
        an end of the axis, or lies on it by a point-on-line coincident or a Midpoint. Each is how a snap writes the apex
        as the V is drawn: on the line, at its end, at the origin the line starts from, at its middle."""
        pairs = [
            refs for _cid, type_, refs, _value, on in self._constraints
            if type_ == "coincident" and on and len(refs) == 2 and all(self._is_point(r) for r in refs)
        ]
        joined, grew = {point, image}, True
        while grew:
            grew = False
            for p, q in pairs:
                if (p in joined) != (q in joined):
                    joined.update((p, q))
                    grew = True
        if {f"{axis}.start", f"{axis}.end"} & joined:
            return True
        return any(
            type_ in ("coincident", "midpoint") and on and len(refs) == 2 and axis in refs and (refs[1] if refs[0] == axis else refs[0]) in joined
            for _cid, type_, refs, _value, on in self._constraints
        )

    def _symmetric_arcs(self, a: str, b: str, axis: str, driving: bool) -> list[int]:
        """Two arcs mirrored: the centres mirrored, one end pair mirrored and a
        shared sweep parameter, five equations (chunk 5 decision 1, spike J).
        Chunk 2's form, both end pairs plus equal radius, was named redundant
        at exactly a half-turn, where the chord is a diameter and the equal
        radius meets a double root (KB A9's mechanism), so a slot's caps could
        not be mirrored. The second arc's end angle is moved by whole turns
        to the first's sweep before the solve, which leaves its points where
        they are."""
        pairing = self._best_pairing(a, b, axis, ("start", "end"), ("end", "start"))
        first_pair = pairing[0]
        self._mirrored(axis, (f"{a}.center", f"{b}.center"), *pairing)
        pa, pb = self._params[a], self._params[b]
        s = self._sketch
        sweep_a = float(s.get_param(pa[4])) - float(s.get_param(pa[3]))
        sweep_b = float(s.get_param(pb[4])) - float(s.get_param(pb[3]))
        turns = round((sweep_a - sweep_b) / (2 * math.pi))
        if turns:
            s.set_param(pb[4], float(s.get_param(pb[4])) + turns * 2 * math.pi)
            self._moved_at_load = True
        sweep = s.add_param(sweep_a)
        self._internal_params.append(sweep)
        return [
            *self._symmetric_points(f"{a}.center", f"{b}.center", axis, driving),
            *self._symmetric_points(*first_pair, axis, driving),
            s.difference(pa[3], pa[4], sweep, driving=driving),
            s.difference(pb[3], pb[4], sweep, driving=driving),
        ]

    def _best_pairing(self, a: str, b: str, axis: str, roles_a: tuple[str, str], roles_b: tuple[str, str]) -> list[tuple[str, str]]:
        """Pair the two points of ``a`` with those of ``b`` the way the current
        geometry fits best under the mirror: ``roles_b`` is the natural
        pairing, its reverse the other."""
        natural = [(f"{a}.{ra}", f"{b}.{rb}") for ra, rb in zip(roles_a, roles_b)]
        flipped = [(f"{a}.{ra}", f"{b}.{rb}") for ra, rb in zip(roles_a, reversed(roles_b))]

        def misfit(pairs) -> float:
            return sum(math.dist(self._mirror(axis, self.point(p)), self.point(q)) for p, q in pairs)

        return natural if misfit(natural) <= misfit(flipped) else flipped

    def _c_distance(self, cid, refs, value, driving) -> list[int]:
        """The chunk 3 spike's forms: ``p2p_distance``, ``p2l_distance`` (a point and a line;
        two parallel lines through the second's start), ``c2l``, ``a2l``, ``p2c``, ``p2a`` and
        ``c2c`` for the edge of a circle or arc (a ``.center`` reference is just a point); on an
        offset link alone, the link's shared distance (chunk 5 item 5, the offset dimension)."""
        if len(refs) == 1 and refs[0] in self._offsets:
            param = self._value_param(cid, value, driving)
            return [self._sketch.equal(self._offsets[refs[0]], param, driving=driving)]
        self._need(cid, refs, 2)
        param = self._value_param(cid, value, driving)
        a, b = refs
        s = self._sketch
        if self._is_point(a) and self._is_point(b):
            return [s.p2p_distance(self._point_id(a), self._point_id(b), param, driving=driving)]
        if self._is_point(b):
            a, b = b, a
        if self._is_point(a):
            kind, sid = self._curve(b, "line", "circle", "arc")
            if kind == "line":
                return [s.p2l_distance(self._point_id(a), sid, param, driving=driving)]
            if kind == "circle":
                return [s.p2c_distance(self._point_id(a), sid, param, driving=driving)]
            return [s.p2a_distance(self._point_id(a), sid, param, driving=driving)]
        (ka, sa), (kb, sb) = self._curve(a, "line", "circle", "arc"), self._curve(b, "line", "circle", "arc")
        if ka == "line" and kb == "line":
            return [s.p2l_distance(self._point_id(f"{b}.start"), sa, param, driving=driving)]
        if ka == "line" or kb == "line":
            line, (kind, sid) = (sa, (kb, sb)) if ka == "line" else (sb, (ka, sa))
            fn = s.c2l_distance if kind == "circle" else s.a2l_distance
            return [fn(sid, line, param, driving=driving)]
        if ka == "circle" and kb == "circle":
            return [s.c2c_distance(sa, sb, param, driving=driving)]
        if ka == "circle" and kb == "arc":
            return [s.c2a_distance(sa, sb, param, driving=driving)]
        if ka == "arc" and kb == "circle":
            return [s.c2a_distance(sb, sa, param, driving=driving)]
        return [s.a2a_distance(sa, sb, param, driving=driving)]

    def _c_distance_x(self, cid, refs, value, driving) -> list[int]:
        return self._extent(cid, refs, value, driving, 0)

    def _c_distance_y(self, cid, refs, value, driving) -> list[int]:
        return self._extent(cid, refs, value, driving, 1)

    def _extent(self, cid, refs, value, driving, axis: int) -> list[int]:
        """``difference`` on the two x (or y) parameters: second minus first (chunk 3 spike)."""
        self._need(cid, refs, 2)
        for ref in refs:
            if not self._is_point(ref):
                raise SolverError(f"{cid}: a horizontal or vertical distance needs two points")
        param = self._value_param(cid, value, driving)
        first = self._sketch.get_point_param_ids(self._point_id(refs[0]))[axis]
        second = self._sketch.get_point_param_ids(self._point_id(refs[1]))[axis]
        return [self._sketch.difference(first, second, param, driving=driving)]

    def _c_radius(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 1)
        kind, sid = self._curve(refs[0], "circle", "arc")
        param = self._value_param(cid, value, driving)
        fn = self._sketch.circle_radius if kind == "circle" else self._sketch.arc_radius
        return [fn(sid, param, driving=driving)]

    def _c_diameter(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 1)
        kind, sid = self._curve(refs[0], "circle", "arc")
        param = self._value_param(cid, value, driving)
        fn = self._sketch.circle_diameter if kind == "circle" else self._sketch.arc_diameter
        return [fn(sid, param, driving=driving)]

    def _c_angle(self, cid, refs, value, driving) -> list[int]:
        l1, l2 = self._two_lines(cid, refs)
        return [self._sketch.l2l_angle(l1, l2, self._value_param(cid, value, driving), driving=driving)]

    # -- tangency -------------------------------------------------------------
    def _shared_point(self, a: str, b: str, touching: bool = True) -> str | None:
        """A point of curve ``a`` that is joined to a point of curve ``b`` by a
        coincident constraint or by a Symmetry with the point held on its
        mirror line, or (with ``touching``) lies on top of one; None when the
        curves share no point."""
        groups = self._coincidence_groups()
        points_a, points_b = self._curve_points(a), self._curve_points(b)
        for point_ref, curve in self._points_on_curves:
            # an endpoint of one curve constrained onto the other curve is the tangent point
            if curve == b and point_ref in points_a and not point_ref.endswith(".center"):
                return point_ref
            if curve == a and point_ref in points_b and not point_ref.endswith(".center"):
                return point_ref
        for pa in points_a:
            if pa.endswith(".center"):
                continue
            for pb in points_b:
                if pb.endswith(".center"):
                    continue
                if groups.get(pa) is not None and groups.get(pa) == groups.get(pb):
                    return pa
        # a point and its image under a Symmetry, the point held on the mirror line: one point with no coincident
        # (an arc's end on the line and its mirrored copy's, a dome's top: N23's apex rule, ``_held_on_axis``)
        for p, q, axis in self._mirror_pairs:
            for pa, pb in ((p, q), (q, p)):
                if pa in points_a and pb in points_b and not pa.endswith(".center") and self._held_on_axis(pa, pb, axis):
                    return pa
        if not touching:
            return None
        for pa in points_a:
            if pa.endswith(".center"):
                continue
            xa, ya = self.point(pa)
            for pb in points_b:
                if pb.endswith(".center"):
                    continue
                xb, yb = self.point(pb)
                if math.hypot(xa - xb, ya - yb) <= SHARED_POINT_TOLERANCE:
                    return pa
        return None

    def _coincidence_groups(self) -> dict[str, int]:
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            while parent.get(x, x) != x:
                x = parent[x]
            return x

        for a, b in self._coincident_pairs:
            ra, rb = find(a), find(b)
            parent.setdefault(a, a)
            parent.setdefault(b, b)
            if ra != rb:
                parent[ra] = rb
        roots: dict[str, int] = {}
        out: dict[str, int] = {}
        for ref in parent:
            root = find(ref)
            out[ref] = roots.setdefault(root, len(roots))
        return out

    def _touching_points(self, a: str, b: str) -> tuple[str, str] | None:
        """A point of curve ``a`` and a point of curve ``b`` that lie on top of each other, joined by nothing."""
        for pa in self._curve_points(a):
            if pa.endswith(".center"):
                continue
            for pb in self._curve_points(b):
                if not pb.endswith(".center") and math.dist(self.point(pa), self.point(pb)) <= SHARED_POINT_TOLERANCE:
                    return pa, pb
        return None

    def _via_point(self, shared: str, a: str, b: str) -> int:
        """The solver point an angle between ``a`` and ``b`` is held at, for their shared point ``shared``: a
        spline's own start or end point where the shared point is that end. PlaneGCS knows a B-spline's direction
        only at its two ends and tells them by comparing the point's two values with the end's exactly
        (``BSpline::CalculateNormal``); a joined point that differs in the last bit (an arc's end, computed from its
        angle: 9.999999999999998 for 10) got no direction, the Tangent read redundant and the solve was shown as
        solved with the curves meeting at 50 degrees (item E22, S189). The spline's own point is the end itself."""
        here = self.point(shared)
        for curve in (a, b):
            data = self._splines.get(curve)
            if data is None or data["periodic"]:
                continue
            for end in ("start", "end"):
                if math.dist(tuple(map(float, self._sketch.get_point(data[end])))[:2], here) <= SHARED_POINT_TOLERANCE:
                    return data[end]
        return self._point_id(shared)

    def _realise_tangents(self) -> None:
        pending, self._pending_tangents = self._pending_tangents, []
        for cid, refs, driving in pending:
            a, b = refs
            (ka, sa), (kb, sb) = self._curve(a), self._curve(b)
            # at a joint, the tangent is at the joint; ends that only touch are no joint: nothing keeps them together,
            # so the curves graze where their kinds have that form (a tangent held as an angle at a point that only
            # touches let the solve part the curves, the line off the arc's circle, and the read-back, the ends apart
            # by then, held them grazing, which that geometry did not meet: the random-order run's seed 187728)
            shared = self._shared_point(a, b, touching=False)
            touch = None
            if shared is None and frozenset((ka, kb)) not in EDGE_TANGENT_KINDS:
                # two kinds with no grazing form (a spline's end and a line or an arc) are tangent only at a point
                # both pass through, so the Tangent itself holds the touching points together: held as an angle
                # alone, an edit parted the ends and the read-back, finding no point to hold the angle at, refused
                # the sketch the editor had kept (item E22 (b), Confirm row U132; S118 (b))
                touch = self._touching_points(a, b)
                shared = touch[0] if touch is not None else None
            if shared is not None:
                via = self._via_point(shared, a, b)
                angle = self._sketch.calculate_angle_via_point(sa, sb, via)
                snapped = 0.0 if abs(angle) < math.pi / 2 else math.pi
                tags = [self._sketch.set_angle_via_point(sa, sb, via, snapped, driving=driving)]
                if touch is not None:
                    tags.append(self._sketch.coincident(self._point_id(touch[0]), self._point_id(touch[1]), driving=driving))
                    self._holding[cid] = (touch[0], touch[1])
            else:
                tags = [self._distance_tangent(cid, ka, sa, kb, sb, driving)]
            self._record(cid, tags)

    def _spline_end_at(self, spline_id: str, other: str) -> tuple[int, str | None] | None:
        """Which end of an open spline (0 start, 1 end) is joined to a point of ``other``, and, when the two only
        lie on top of each other with nothing joining them, the point of ``other`` it touches (else None)."""
        data = self._splines[spline_id]
        if data["periodic"]:
            return None
        ends = (data["fit"][0], data["fit"][-1])
        groups = self._coincidence_groups()
        others = [r for r in self._curve_points(other) if not r.endswith(".center")]
        for index, end in enumerate(ends):
            if any(groups.get(end) is not None and groups.get(end) == groups.get(r) for r in others):
                return index, None
            if any((end, other) == pair for pair in self._points_on_curves):
                return index, None
        for index, end in enumerate(ends):
            for r in others:
                if math.dist(self.point(end), self.point(r)) <= SHARED_POINT_TOLERANCE:
                    return index, r
        return None

    def _realise_curvatures(self) -> None:
        """Curvature (G2; spike E): the spline's end is tangent to the other
        curve (angle via point), and its curvature there is the other's: zero
        to a line (the third pole on the line), 1/R to an arc. For the arc,
        ``kappa = c h / a**2`` (``a`` the end pole to the next, ``h`` the third
        pole's distance from the end tangent, ``c`` from the knots) is made a
        right angle by the geometric mean theorem: T = P1 + c (P0 - C) away
        from the centre, Q on the normal P1T with P0Q perpendicular to P0T,
        and the third pole on the parallel to the tangent through Q, so the
        spline bends towards the arc's centre. Helper points and parameters
        belong to the constraint."""
        pending, self._pending_curvatures = self._pending_curvatures, []
        s = self._sketch
        for cid, refs, driving in pending:
            spline_id, other = refs if self._curves[refs[0]][0] == "spline" else refs[::-1]
            found = self._spline_end_at(spline_id, other)
            if found is None:
                raise ends_apart(f"{cid}: Curvature joins a spline's end to the end of a line or an arc; join them at a point first", cid)
            end, touching = found
            data = self._splines[spline_id]
            poles = data["poles"] if end == 0 else data["poles"][::-1]
            p0, p1, p2 = poles[0], poles[1], poles[2]
            joint = self._point_id(data["fit"][0] if end == 0 else data["fit"][-1])
            kind, other_sid = self._curves[other]
            sid = self._curves[spline_id][1]
            angle = s.calculate_angle_via_point(sid, other_sid, joint)
            tags = [s.set_angle_via_point(sid, other_sid, joint, 0.0 if abs(angle) < math.pi / 2 else math.pi, driving=driving)]
            if touching is not None:  # ends that only touch: the Curvature holds the touch, as a Tangent there does (E22 (b))
                tags.append(s.coincident(joint, self._point_id(touching), driving=driving))
                self._holding[cid] = (data["fit"][0] if end == 0 else data["fit"][-1], touching)
            if kind == "line":
                tags.append(s.point_on_line(p2, other_sid, driving=driving))
                self._record(cid, tags)
                continue
            from jjcad.core.sketch.splines import curvature_end_factor

            c = curvature_end_factor(data["knots"], data["mults"], end == 0)
            centre = self._point_id(f"{other}.center")
            radius = float(s.get_param(self._params[other][2]))
            xy = {pid: tuple(map(float, s.get_point(pid)))[:2] for pid in (p0, p1, centre)}
            (x0, y0), (x1, y1), (cx, cy) = xy[p0], xy[p1], xy[centre]
            a2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            nx, ny = cx - x0, cy - y0  # towards the turn
            norm = math.hypot(nx, ny) or 1.0
            nx, ny = nx / norm, ny / norm
            h = a2 / (c * radius) if c * radius > 1e-12 else 0.0
            t_point = s.add_point(x1 - c * (cx - x0), y1 - c * (cy - y0))
            q_point = s.add_point(x1 + h * nx, y1 + h * ny)
            helpers = []
            for axis in (0, 1):
                cp = s.solver.get_point_param_ids(centre)[axis]
                pp0 = s.solver.get_point_param_ids(p0)[axis]
                pp1 = s.solver.get_point_param_ids(p1)[axis]
                tp = s.solver.get_point_param_ids(t_point)[axis]
                u = s.add_param((x0, y0)[axis] - (cx, cy)[axis])
                w = s.add_param(c * ((x0, y0)[axis] - (cx, cy)[axis]))
                helpers += [u, w]
                tags += [s.difference(cp, pp0, u, driving=driving), s.proportional(w, u, c, driving=driving), s.difference(pp1, tp, w, driving=driving)]
            normal = s.add_line(p1, t_point)
            tags.append(s.point_on_line(q_point, normal, driving=driving))
            tags.append(s.perpendicular(s.add_line(p0, q_point), s.add_line(p0, t_point), driving=driving))
            tags.append(s.parallel(s.add_line(q_point, p2), s.add_line(p0, p1), driving=driving))
            self._internal_params += helpers + [*s.solver.get_point_param_ids(t_point), *s.solver.get_point_param_ids(q_point)]
            self._record(cid, tags)

    def _distance_tangent(self, cid: str, ka: str, sa: int, kb: str, sb: int, driving: bool) -> int:
        kinds = {ka, kb}
        if kinds == {"line", "arc"}:
            line, arc = (sa, sb) if ka == "line" else (sb, sa)
            return self._sketch.tangent_line_arc(line, arc, driving=driving)
        if kinds == {"line", "circle"}:
            line, circle = (sa, sb) if ka == "line" else (sb, sa)
            return self._sketch.tangent_line_circle(line, circle, driving=driving)
        if kinds == {"arc"}:
            return self._sketch.tangent_arc_arc(sa, sb, driving=driving)
        if kinds == {"circle"}:
            return self._sketch.tangent_circle_circle(sa, sb, driving=driving)
        if kinds == {"circle", "arc"}:
            circle, arc = (sa, sb) if ka == "circle" else (sb, sa)
            return self._sketch.tangent_circle_arc(circle, arc, driving=driving)
        if kinds in ({"line", "ellipse"}, {"line", "ellipse_arc"}):
            line, other = (sa, sb) if ka == "line" else (sb, sa)
            if "ellipse_arc" in kinds:  # the arc's carrier ellipse (add_ellipse_arc)
                arc_id = next(e for e, (k, sid) in self._curves.items() if k == "ellipse_arc" and sid == other)
                other = self._ellipses[arc_id]["carrier"]
            return self._sketch.tangent_line_ellipse(line, other, driving=driving)
        raise ends_apart(f"{cid}: a {ka} and a {kb} can be made tangent only where they meet; join them at a point first", cid)

    # -- solving --------------------------------------------------------------
    def _ids(self, tags) -> list[str]:
        out: list[str] = []
        for tag in tags:
            owner = self._tag_owner.get(int(tag))
            if owner is not None and owner not in out:
                out.append(owner)
        return out

    def _joints_by_construction(self) -> list[str]:
        """Driving point-to-point coincidents between two entities that each
        carry their own driving Fix, at points that already meet (an exploded
        text's joints, session 4d Fix C): the Fixes hold both points, so the
        joint is satisfied by construction and adds no equation of its own.
        It is cleared with the Fix equations and is not a use of either
        entity, so the pieces stay constants. A joint whose points do not
        meet is solved as usual, so its conflict is still named."""
        fixed = {refs[0] for _cid, type_, refs, _value, driving in self._constraints if type_ == "fix" and driving and len(refs) == 1}
        out = []
        for cid, type_, refs, _value, driving in self._constraints:
            if type_ != "coincident" or not driving or len(refs) != 2 or not all(self._is_point(r) for r in refs):
                continue
            if all(r.split(".", 1)[0] in fixed for r in refs) and math.dist(self.point(refs[0]), self.point(refs[1])) <= SHARED_POINT_TOLERANCE:
                out.append(cid)
        return out

    def expect_constants(self, constraints: list[tuple[str, str, list[str], bool]]) -> None:
        """Before any entity is added, every constraint and driving dimension (id, type, references, driving): the
        entities that may be held as constants are those with a driving Fix of their own whose every other use is a
        joint to another such entity, whatever the joint's points (``plan_constants`` reads them once loaded). Each such
        curve's own equations (a B-spline's ends on its poles, a spline's fit points on it, an elliptical arc's tie to its
        carrier) are put off, and made at the hold only if it is not held after all (Mr. Hamilton's row 5 of session
        PP38: made and cleared, one PlaneGCS pass a clear, for every Bezier of an SVG import)."""
        fixed = {refs[0] for _cid, type_, refs, driving in constraints if type_ == "fix" and driving and len(refs) == 1}
        uses: dict[str, list[tuple[str, list[str], bool]]] = {}
        for _cid, type_, refs, driving in constraints:
            owners = {ref.split(".", 1)[0] for ref in refs}
            if type_ == "coincident" and driving and len(refs) == 2 and all("." in ref for ref in refs) and owners <= fixed:
                continue  # a joint between fixed geometry: no use, should its points meet
            for entity_id in owners:
                uses.setdefault(entity_id, []).append((type_, list(refs), driving))
        self._expected = {e for e in fixed if uses.get(e) == [("fix", [e], True)]}

    def _own_equations(self, entity_id: str, make) -> None:
        """An entity's own equations (``make`` makes them and returns their tags): made now, or put off for an entity
        that may be held as a constant (``expect_constants``)."""
        if entity_id in self._expected:
            self._deferred_own[entity_id] = make
            self._entity_tags[entity_id] = []
            return
        tags = list(make())
        self._internal_tags.extend(tags)
        self._entity_tags[entity_id] = tags

    def plan_constants(self, constraints: list[tuple[str, str, list[str], bool]]) -> None:
        """Before the constraints are added, every one of them (id, type, references, driving), the entities loaded
        (decision 445 (a), S203 (4)): the Fixes of the fixed geometry nothing else names and the joints between fixed
        geometry whose points meet, the equations ``_hold_fixed_as_constants`` clears before the first solve, are then
        never made. Clearing them took one PlaneGCS pass over its whole list each, 1.2 s for an 8,000-segment import.
        The rule is ``_joints_by_construction``'s and ``_constant_entities``' on the whole list, so the same geometry is
        held and every other equation is made in the same order; a planned Fix whose geometry is not held at the hold (a
        drag pinned it) gets its equations there."""
        if self._constants_held:
            return
        fixed = {refs[0] for _cid, type_, refs, driving in constraints if type_ == "fix" and driving and len(refs) == 1}
        joints = set()
        for cid, type_, refs, driving in constraints:
            if type_ != "coincident" or not driving or len(refs) != 2 or not all(self._is_point(r) for r in refs):
                continue
            if all(r.split(".", 1)[0] in fixed for r in refs) and math.dist(self.point(refs[0]), self.point(refs[1])) <= SHARED_POINT_TOLERANCE:
                joints.add(cid)
        uses: dict[str, list[tuple[str, list[str], bool]]] = {}
        for cid, type_, refs, driving in constraints:
            if cid in joints:
                continue
            for entity_id in {ref.split(".", 1)[0] for ref in refs}:
                uses.setdefault(entity_id, []).append((type_, list(refs), driving))
        self._planned_joints = joints
        self._planned_fixes = {
            cid for cid, type_, refs, driving in constraints if type_ == "fix" and driving and len(refs) == 1 and uses.get(refs[0]) == [("fix", [refs[0]], True)]
        }

    def _constant_entities(self) -> list[str]:
        """The fixed entities nothing else refers to: a driving Fix on the
        entity itself is the only constraint or dimension naming it or one of
        its points (a joint by construction does not count), and no point of
        it is pinned by a drag."""
        skip = set(self._joints_by_construction())
        uses: dict[str, list[tuple[str, list[str], bool]]] = {}
        for cid, type_, refs, _value, driving in self._constraints:
            if cid in skip:
                continue
            for entity_id in {ref.split(".", 1)[0] for ref in refs}:
                uses.setdefault(entity_id, []).append((type_, refs, driving))
        pinned = {ref.split(".", 1)[0] for ref in self._pinned}
        return [e for e in self._order if uses.get(e) == [("fix", [e], True)] and e not in pinned]

    def _hold_fixed_as_constants(self) -> None:
        """Before the geometry is first solved or moved (FreeCAD holds blocked
        geometry this way): each fixed entity nothing else refers to has its
        parameters held as constants, and its Fix equations and its own
        internal ones go, so it is not solved. Such a block is fully
        determined, consistent and shares no equation with the rest, so taking
        it out changes no dof, redundancy or conflict; a fixed entity that
        something refers to keeps its equations, so a conflict with it still
        names its Fix (session 3d spike: "JJ CAD 42" exploded, 121 fixed
        pieces, took 351 ms to solve and diagnose as equations)."""
        self._clear_mirrored_joints()
        self._clear_pattern_joints()
        if self._constants_held:
            return
        self._constants_held = True
        fixes = {refs[0]: cid for cid, type_, refs, _value, _driving in self._constraints if type_ == "fix" and len(refs) == 1}
        constants = self._constant_entities()
        joints = self._joints_by_construction()
        for cid in joints:
            for tag in self._tags[cid]:  # none for a joint planned away (decision 445 (a))
                self._sketch.clear_by_tag(tag)
                self._tag_owner.pop(int(tag), None)
            self._tags[cid] = []
        for entity_id in constants:
            self._hold_entity(entity_id)
            fix = fixes[entity_id]
            for tag in self._tags[fix]:  # none for a Fix planned away
                self._sketch.clear_by_tag(tag)
                self._tag_owner.pop(int(tag), None)
            self._tags[fix] = []
        # a planned equation whose geometry is not held after all (a drag pinned it before the first solve) is made now:
        # its own equations first, as they are made at the load, then its Fix and joints
        held = set(constants)
        for entity_id, make in self._deferred_own.items():
            if entity_id not in held:
                tags = list(make())
                self._internal_tags.extend(tags)
                self._entity_tags[entity_id] = tags
        self._deferred_own = {}
        for cid, type_, refs, value, driving in self._constraints:
            if (cid in self._planned_fixes and refs[0] not in held) or (cid in self._planned_joints and cid not in joints):
                if type_ == "coincident":
                    self._coincident_pairs.remove((refs[0], refs[1]))  # ``_c_coincident`` records the pair again
                self._record(cid, getattr(self, f"_c_{type_}")(cid, refs, value, driving))
        self._planned_fixes, self._planned_joints = set(), set()
        for entity_id in self._offset_constants:  # an offset link's fit-point copies (chunk 5 item 5), re-fitted after the solve
            if entity_id not in self.constant_entities and entity_id in self._params:
                self._hold_entity(entity_id)

    def _hold_entity(self, entity_id: str) -> None:
        """Hold every parameter of an entity as a constant and clear its own internal equations (a spline's fit
        points on the curve, a B-spline's ends on its poles)."""
        solver = self._sketch.solver
        params = set(self._params.get(entity_id, ()))
        for ref in self._refs_by_entity.get(entity_id, ()):
            params.update(self._point_params.get(ref) or self._handle_params[ref])
        spline = self._splines.get(entity_id)
        if spline is not None:  # the curve's own start and end points
            for pid in (spline["start"], spline["end"]):
                params.update(solver.get_point_param_ids(pid))
        ellipse = self._ellipses.get(entity_id, {})
        if "carrier_radmin" in ellipse:  # an elliptical arc's carrier: its minor radius is free once the tie below goes (X16)
            params.add(ellipse["carrier_radmin"])
        for param in params:
            solver.set_param_fixed(param, True)
        self._constant_params.update(params)
        internal = self._entity_tags.pop(entity_id, [])
        for tag in internal:
            self._sketch.clear_by_tag(tag)
            self._tag_owner.pop(int(tag), None)
        self._internal_tags = [t for t in self._internal_tags if t not in internal]
        self.constant_entities.append(entity_id)

    def diagnose(self) -> SolveResult:
        self._realise_tangents()
        self._realise_curvatures()
        self._hold_fixed_as_constants()
        t0 = time.perf_counter()
        diag = self._diagnose()
        self._last_dof = int(diag.dof)
        result = SolveResult(
            status="failed" if diag.conflicting else "ok",
            dof=int(diag.dof),
            conflicting=self._ids(diag.conflicting),
            redundant=self._ids(diag.redundant),
            partially_redundant=self._ids(diag.partially_redundant),
        )
        result.seconds = time.perf_counter() - t0
        return result

    def diagnosis_work(self) -> int:
        """A diagnosis's cost before it runs (item E14): the system's unknowns times its equations times the fewer of the
        two, once the fixed geometry is held as constants, the shape of the QR of its Jacobian. On this PC 0.65 to 1.0 ns a
        unit: a free outline's one diagnosis 304 ms at 400 segments, 4.26 s at 1,000, a 400-line dimensioned chain 2.35 s."""
        self._realise_tangents()
        self._realise_curvatures()
        self._hold_fixed_as_constants()
        solver = self._sketch.solver
        params = {p for ps in (*self._params.values(), *self._point_params.values(), *self._handle_params.values()) for p in ps}
        params.update(self._internal_params)
        unknowns = sum(1 for p in params if not solver.is_param_fixed(p))
        equations = sum(len(tags) for tags in self._tags.values()) + len(self._internal_tags)
        return unknowns * equations * min(unknowns, equations)

    def settled(self) -> bool:
        """Whether every equation is met where the parameters stand, nothing solved (item E14: the value-only path
        solves and diagnoses only the pieces a change moved off their solution). The fixed geometry is held as constants
        first, as a solve holds it: PlaneGCS reads each equation's error by a pass over its whole list, so 24,000 of an
        8,000-segment import's equations read where they stand took 2.0 s against 1.1 s held (the holding itself clears
        one equation at a time, the same pass each: E14's report). A backend whose loading wrote geometry (a sweep's
        new end, an arc put whole turns round for a Symmetry) is not settled: what it holds is not what the sketch holds."""
        if self._moved_at_load:
            return False
        self._realise_tangents()
        self._realise_curvatures()
        self._hold_fixed_as_constants()
        return self.worst_residual() <= RESIDUAL_TOLERANCE

    def direction_fixed(self, line_id: str) -> bool:
        """Whether a line's direction is determined at the current parameters (item E14: a pattern's copies placed along
        a picked line follow the line's angle alone, not its place). A helper angle tied to the line's two points adds
        one unknown and one equation; held, it lowers the dof only when the angle could still turn. The helper stays
        held and its equation goes, so the system is as it was."""
        s = self._sketch
        (x0, y0), (x1, y1) = self.point(f"{line_id}.start"), self.point(f"{line_id}.end")
        phi = s.add_param(math.atan2(y1 - y0, x1 - x0))
        tag = s.p2p_angle(self._point_id(f"{line_id}.start"), self._point_id(f"{line_id}.end"), phi)
        try:
            free = int(s.diagnose().dof)
            s.solver.set_param_fixed(phi, True)
            return int(s.diagnose().dof) == free
        finally:
            s.solver.set_param_fixed(phi, True)
            s.clear_by_tag(tag)

    def _seat_slots(self) -> None:
        """Before the first solve, put each curved slot's outer, inner and cap
        arcs exactly where its path arc and half-width say. A ``sweep``
        dimension moves only the path before the solve; left at the old
        sweep, the members' large residual was spread over the free centre
        and a 45 to 300 degree change moved the whole slot about 50 mm. A slot
        with a point pinned by a drag is left as it is."""
        if self._slots_seated:
            return
        self._slots_seated = True
        for refs, w_param in self._slots:
            if any(self._is_point(p) and p in self._pinned for r in refs for p in (f"{r}.center", f"{r}.start", f"{r}.end")):
                continue
            cx, cy, radius, a0, a1 = self.arc(refs[0])
            w = float(self._sketch.get_param(w_param))
            if not 0.0 < w < radius:
                continue
            p0 = (cx + radius * math.cos(a0), cy + radius * math.sin(a0))
            p1 = (cx + radius * math.cos(a1), cy + radius * math.sin(a1))
            seats = ((refs[1], (cx, cy), radius + w, a0, a1), (refs[2], (cx, cy), radius - w, a0, a1),
                     (refs[3], p0, w, a0 + math.pi, a0 + 2 * math.pi), (refs[4], p1, w, a1, a1 + math.pi))
            for entity_id, (x, y), r, b0, b1 in seats:
                params = self._params[entity_id]
                for param, value in zip(params, (x, y, r, b0, b1)):
                    self._sketch.set_param(param, float(value))
                self.set_point(f"{entity_id}.start", x + r * math.cos(b0), y + r * math.sin(b0))
                self.set_point(f"{entity_id}.end", x + r * math.cos(b1), y + r * math.sin(b1))

    def second_tries(self) -> tuple[str, ...]:
        """The algorithms a failed solve is tried again with, in turn, each on a fresh backend loaded from the same
        start (``core.sketch.solve``; item E22; with an offset link too since item E26)."""
        return SECOND_TRIES

    def _run(self, algorithm: str):
        """PlaneGCS's solve; then each point's free parameter on a closed spline is put back near the middle of the curve
        run twice round (``_twice_round``), the same place of it, so the next solve too has half a lap to either side. A
        solve that took one past both laps, where PlaneGCS reads past its arrays or carries the end span on, is made again
        from inside them; one that ends outside once more is judged from inside, unsolved, by the residuals."""
        status = self._sketch.solve(ALGORITHMS[algorithm])
        if self._brought_round():
            status = self._sketch.solve(ALGORITHMS[algorithm])
            self._brought_round()
        return status

    def _brought_round(self) -> bool:
        """Every point's parameter on a closed spline put within half a lap of the middle; whether one was past both laps."""
        past = False
        for param, first, lap, tag in self._round:
            u = float(self._sketch.get_param(param))
            if math.isfinite(u) and not lap / 2 <= u - first <= 3 * lap / 2:
                past = past or not 0 <= u - first < 2 * lap
                self._sketch.set_param(param, first + lap / 2 + (u - first - lap / 2) % lap)
                self._sketch.constraint_error(tag)  # PlaneGCS looks for the parameter's span as it reads the error, and only then
        return past

    def _twice_round(self, entity_id: str) -> int:
        """A closed spline as PlaneGCS is given it for a point held on it (item E29 (a)): the same control points, the curve
        run through twice, so its seam is an inner knot half way. On the curve itself a point pulled over the seam had its
        parameter run on past the last knot, where PlaneGCS reads past its knots (JJ CAD's closed splines have two there)
        or carries the last span on: the point left the curve, the solve calling itself ok. Made once for each curve."""
        data = self._splines[entity_id]
        if "twice" not in data:
            s, knots, mults = self._sketch, data["knots"], data["mults"]
            lap = float(knots[-1]) - float(knots[0])
            ids = [s.add_param(float(k), fixed=True) for k in (*knots, *(k + lap for k in knots[1:]))]
            weights = [s.add_param(1.0, fixed=True) for _ in range(2 * len(data["poles"]))]
            data["twice"] = s.add_bspline(data["start"], data["end"], [*data["poles"], *data["poles"]], weights, ids, [*mults, *mults[1:]], data["degree"], True)
        return data["twice"]

    def solve(self, probe: bool = True, diagnose: bool = True, probe_budget_s: float = DEFAULT_PROBE_BUDGET_S, algorithm: str = "dogleg") -> SolveResult:
        """With ``algorithm`` another than the first (a failed solve's second try, item E22, decision 353), the
        result is taken only when PlaneGCS says ``Success`` (never ``Converged``, a least error that is not zero),
        every equation is met within ``RESIDUAL_TOLERANCE`` and the diagnosis at the solution names no conflict:
        nothing is diagnosed before it, so a try that fails costs its solve alone."""
        self._realise_tangents()
        self._realise_curvatures()
        self._hold_fixed_as_constants()
        self._seat_slots()
        t0 = time.perf_counter()
        second = algorithm != "dogleg"
        if diagnose and not second:
            diag = self._diagnose()
            self._last_dof = int(diag.dof)
            conflicting, redundant, partial = self._ids(diag.conflicting), self._ids(diag.redundant), self._ids(diag.partially_redundant)
        else:
            conflicting, redundant, partial = [], [], []
        status = self._run(algorithm)
        met = status in _OK and not conflicting
        left_out = False
        if met:
            # Without a diagnosis a constraint whose parameters are all pinned has no unknowns
            # and is skipped rather than violated (the solve still says Success), so the
            # residuals decide: every constraint must be met (a drag's pinned point that the
            # constraints forbid shows up here). With one, PlaneGCS leaves out of the solve what
            # the diagnosis at the start read as redundant, and a reading made at a singular start
            # can be wrong: a solve is ok only with every equation met (item E22).
            met = self.worst_residual() <= RESIDUAL_TOLERANCE
            left_out = diagnose and not met
        after = None
        if second or (conflicting and status in _OK):
            # A conflict named before the solve is the start's: where two equations move with one parameter alone,
            # to first order, the diagnosis reads them as conflicting though a solution lies a finite step away (a
            # Tangent at ends that only touch, a dimension pulling the touching end straight out along the radius:
            # S118 (a)). So is a second try's result, which nothing diagnosed. Both are judged at the solution: the
            # solver's own Success, every equation met, and no conflict in the diagnosis there (item E22 (a)).
            # With an offset link as without one (item E26): a link's joints are read from the model where it says
            # (a whole link, a model joint between the sources) and else from each copy beside its own source, never
            # from one place for both (``_c_offset``, ``_source_joint``), so the params a far solution writes give
            # the same equations when read back (seed 189094 of the random-order run, S190, S196).
            met = status == planegcs.SolveStatus.Success and self.worst_residual() <= RESIDUAL_TOLERANCE
            if met and diagnose:
                after = self._diagnose()
                met = not after.conflicting
                if met:
                    self._last_dof = int(after.dof)
                    conflicting, redundant, partial = [], self._ids(after.redundant), self._ids(after.partially_redundant)
        result = SolveResult(
            status="ok" if met else "failed",
            dof=self._last_dof,
            conflicting=conflicting,
            redundant=redundant,
            partially_redundant=partial,
            unmet=left_out,
            holding=dict(self._holding),
        )
        if diagnose and not (second and not met):
            # Redundancy (and the dof it hides) often shows only at the solution: before the
            # solve, "collinear twice" or "parallel on two horizontal lines" count as independent
            # equations (chunk 2 spike). A failed solve is re-diagnosed where it stopped, which
            # can name the conflicting set the first pass could not.
            after = after if after is not None else self._diagnose()
            if result.status == "ok":
                self._last_dof = int(after.dof)
                result.dof = self._last_dof
                for cid in self._ids(after.redundant):
                    if cid not in result.redundant:
                        result.redundant.append(cid)
                for cid in self._ids(after.partially_redundant):
                    if cid not in result.partially_redundant:
                        result.partially_redundant.append(cid)
            elif not result.conflicting:
                result.conflicting = self._ids(after.conflicting)
        if result.status == "ok":
            result.degenerate, result.closed = self._degenerate()
            if result.degenerate:
                result.status = "degenerate"
        result.seconds = time.perf_counter() - t0
        if probe and result.status == "ok":
            t1 = time.perf_counter()
            result.constrained, result.probe_complete = self._probe_constrained(result.dof, probe_budget_s)
            result.probe_seconds = time.perf_counter() - t1
        return result

    def residuals(self) -> dict[str, float]:
        """Each constraint's and dimension's worst equation error at the current parameters (the second judge of a
        held solve beside the diagnosis, ``core.sketch.relocate``; spike I)."""
        return {cid: max((abs(float(self._sketch.constraint_error(tag))) for tag in tags), default=0.0) for cid, tags in self._tags.items()}

    def worst_residual(self) -> float:
        """The largest RMS error over every constraint, at the current parameters."""
        worst = 0.0
        for tags in [*self._tags.values(), self._internal_tags]:
            for tag in tags:
                worst = max(worst, abs(float(self._sketch.constraint_error(tag))))
        return worst

    def pin(self, ref: str, pinned: bool = True) -> None:
        """Hold a point's two coordinates fixed (a direct drag) or release them;
        a spline's pole (``<id>.pole<i>``, a handle) too."""
        params = self._point_params.get(ref, self._handle_params.get(ref))
        if params is None:
            raise SolverError(f"{ref} is not a point of this sketch")
        self._realise_tangents()  # read from the geometry as loaded, before a drag moves a point of it (item E22)
        self._realise_curvatures()
        if pinned:
            self._pinned.add(ref)  # first: a pinned entity keeps its equations, as before any constant was held
        else:
            self._pinned.discard(ref)
        self._hold_fixed_as_constants()
        for p in params:
            if p not in self._constant_params:  # a constant stays one when the pin is released
                self._sketch.solver.set_param_fixed(p, pinned)

    def hold_entity(self, entity_id: str, held: bool = True) -> None:
        """Hold every parameter of an entity fixed where it is, or release them: its points and handles as ``pin``
        does, then its other parameters (a radius, an arc's angles, an ellipse's axis). Scale and Move/Copy hold the
        rewritten selection and solve the rest (chunk 5 items 8 and 9; ``core.sketch.relocate``)."""
        for ref in list(self._refs_by_entity.get(entity_id, ())):
            self.pin(ref, held)
        for p in self._params.get(entity_id, []):
            if p not in self._constant_params:
                self._sketch.solver.set_param_fixed(p, held)

    def collapsed(self) -> tuple[list[str], list[str]]:
        """The entities collapsed where the parameters stand, and the arcs among them closed into a full circle: the check
        a solve makes at its solution, for a piece left standing unsolved (item E14, ``core.sketch.solve._standing``)."""
        return self._degenerate()

    def holding(self) -> dict[str, tuple[str, str]]:
        """Each Tangent and Curvature holding two touching points, as read so far (``SolveResult.holding``): a piece left
        standing unsolved reports it as a solve would (Mr. Hamilton's check of session PP40, note 3)."""
        self._realise_tangents()
        self._realise_curvatures()
        return dict(self._holding)

    def _degenerate(self) -> tuple[list[str], list[str]]:
        """The entities the solution collapses, and among them the arcs it closes into a full circle (item E27)."""
        out: list[str] = []
        closed: list[str] = []
        for entity_id in self._order:
            kind = self._curves[entity_id][0]
            if kind == "line":
                (x0, y0), (x1, y1) = self.point(f"{entity_id}.start"), self.point(f"{entity_id}.end")
                if math.hypot(x1 - x0, y1 - y0) < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "circle":
                if self.circle(entity_id)[2] < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "arc":
                _cx, _cy, r, a0, a1 = self.arc(entity_id)
                if r < DEGENERATE_LENGTH or abs(a1 - a0) < DEGENERATE_LENGTH:
                    out.append(entity_id)
                elif math.dist(self.point(f"{entity_id}.start"), self.point(f"{entity_id}.end")) < DEGENERATE_LENGTH:
                    # its two ends on one place: an arc of a whole turn, which no edge can be built from (the
                    # random-order run's seed 189071: both ends held on a small arc slid together, S190)
                    out.append(entity_id)
                    closed.append(entity_id)
            elif kind == "ellipse":
                if self.ellipse(entity_id)[3] < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "ellipse_arc":
                values = self.ellipse_arc(entity_id)
                if values[3] < DEGENERATE_LENGTH or abs(values[6] - values[5]) < DEGENERATE_LENGTH:
                    out.append(entity_id)
                elif math.dist(self.point(f"{entity_id}.start"), self.point(f"{entity_id}.end")) < DEGENERATE_LENGTH:
                    out.append(entity_id)  # a whole turn, as an arc's above: an elliptical arc of one does not read back
                    closed.append(entity_id)
            elif kind == "spline":
                fit = [self.point(ref) for ref in self._splines[entity_id]["fit"]]
                if any(math.dist(a, b) < DEGENERATE_LENGTH for a, b in zip(fit, fit[1:])):
                    out.append(entity_id)  # two fit points on top of each other
        return out, closed

    def _anchored(self) -> bool:
        """Whether anything can hold this system in place: a Fix, a constant, a pinned or held parameter, a reference
        to the origin or an axis, or an offset link or a pattern (kept here to be safe). Without one every equation
        is unchanged by a translation, so every point moves with it and no entity is determined: the probe has
        nothing to find (chunk 6 item X1's spike: a free imported piece's probe ran past its budget to say so)."""
        solver = self._sketch.solver
        for _cid, type_, refs, _value, _driving in self._constraints:
            if type_ in ("fix", "offset", "pattern") or any(ref == ORIGIN or ref in AXES for ref in refs):
                return True
        params = [p for ps in (*self._params.values(), *self._point_params.values(), *self._handle_params.values()) for p in ps]
        return any(solver.is_param_fixed(p) for p in params)

    def _probe_constrained(self, dof: int, budget_s: float = DEFAULT_PROBE_BUDGET_S) -> tuple[dict[str, bool], bool]:
        """Which entities and points are fully determined (see the module note).
        Returns the flags and whether the probe finished inside its budget."""
        solver = self._sketch.solver
        all_params = [p for params in self._params.values() for p in params]
        out: dict[str, bool] = {}
        complete = True
        if dof <= 0:
            for ref in list(self._params) + list(self._point_params):
                out[ref] = True
            return out, True
        if (dof >= len(all_params) and not self._internal_params) or not self._anchored():
            for ref in list(self._params) + list(self._point_params):
                out[ref] = False
            return out, True
        deadline = time.perf_counter() + budget_s

        def lowers_dof(refs: list[str]) -> bool:
            params = [p for ref in refs for p in self._params.get(ref, self._point_params.get(ref, ())) if not solver.is_param_fixed(p)]
            if not params:
                return False
            for p in params:
                solver.set_param_fixed(p, True)
            try:
                return self._diagnose().dof < dof
            finally:
                for p in params:
                    solver.set_param_fixed(p, False)

        def probe(refs: list[str]) -> None:
            nonlocal complete
            # PlaneGCS cannot be stopped inside a diagnosis, so none is started that the last one's time says would end
            # past the budget (item E14: one diagnosis of a 10 x 10 pattern's ties ran the probe to 475 ms of its 50)
            if time.perf_counter() + self._diagnosis_s > deadline:
                complete = False
                for ref in refs:
                    out[ref] = False
                return
            if not lowers_dof(refs):
                for ref in refs:
                    out[ref] = True
                return
            if len(refs) == 1:
                out[refs[0]] = False
                return
            half = len(refs) // 2
            probe(refs[:half])
            probe(refs[half:])

        probe(list(self._order))
        # points: those of a determined entity are determined; the others are probed while the budget lasts
        free_points: list[str] = []
        for entity_id in self._order:
            for ref in self._curve_points(entity_id):
                if ref == entity_id:
                    continue
                if out.get(entity_id):
                    out[ref] = True
                else:
                    free_points.append(ref)
        if free_points:
            probe(free_points)
        return out, complete

    def _probe_constrained_per_param(self, dof: int) -> dict[str, bool]:
        """The chunk 1 probe, one diagnosis per parameter; kept to check the
        set-splitting probe against in the tests."""
        solver = self._sketch.solver
        all_params = [p for params in self._params.values() for p in params]
        free_params: set[int] = set()
        if dof <= 0:
            pass  # nothing is free
        elif dof >= len(all_params) and not self._internal_params:
            free_params = set(all_params)
        else:
            for param in all_params:
                if solver.is_param_fixed(param):
                    continue
                solver.set_param_fixed(param, True)
                try:
                    lower = self._sketch.diagnose().dof
                finally:
                    solver.set_param_fixed(param, False)
                if lower < dof:
                    free_params.add(param)
        out: dict[str, bool] = {}
        for ref, params in self._params.items():
            out[ref] = not any(p in free_params for p in params)
        for ref, params in self._point_params.items():
            out.setdefault(ref, not any(p in free_params for p in params))
        return out

    # -- reading back ---------------------------------------------------------
    def point(self, ref: str) -> tuple[float, float]:
        x, y = self._sketch.get_point(self._handles[ref] if ref in self._handles else self._point_id(ref))
        return (float(x), float(y))

    def circle(self, entity_id: str) -> tuple[float, float, float]:
        _kind, sid = self._curve(entity_id, "circle")
        info = self._sketch.get_circle(sid)
        return (float(info.center[0]), float(info.center[1]), float(info.radius))

    def arc(self, entity_id: str) -> tuple[float, float, float, float, float]:
        _kind, sid = self._curve(entity_id, "arc")
        info = self._sketch.get_arc(sid)
        return (float(info.center[0]), float(info.center[1]), float(info.radius), float(info.start_angle), float(info.end_angle))

    def ellipse(self, entity_id: str) -> tuple[float, float, float, float, float]:
        """Centre x, y, semi-major, semi-minor and the major axis's angle. A
        circle-like ellipse (focus on the centre) keeps the angle it had."""
        _kind, sid = self._curve(entity_id, "ellipse")
        info = self._sketch.get_ellipse(sid)
        (cx, cy), (fx, fy), minor = info.center, info.focus1, float(info.radmin)
        focal = math.hypot(fx - cx, fy - cy)
        data = self._ellipses[entity_id]
        if focal > 1e-12:
            data["angle"] = math.atan2(fy - cy, fx - cx)
        return (float(cx), float(cy), math.hypot(focal, minor), minor, data["angle"])

    def ellipse_arc(self, entity_id: str) -> tuple[float, float, float, float, float, float, float]:
        """Centre x, y, semi-major, semi-minor, the major axis's angle and the start and end parameters."""
        _kind, sid = self._curve(entity_id, "ellipse_arc")
        info = self._sketch.get_arc_of_ellipse(sid)
        (cx, cy), (fx, fy), minor = info.center, info.focus1, float(info.radmin)
        focal = math.hypot(fx - cx, fy - cy)
        data = self._ellipses[entity_id]
        if focal > 1e-12:
            data["angle"] = math.atan2(fy - cy, fx - cx)
        return (float(cx), float(cy), math.hypot(focal, minor), minor, data["angle"], float(info.start_angle), float(info.end_angle))

    def spline(self, entity_id: str) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        """A fit-point spline's fit points and poles; a B-spline's fit list is empty."""
        self._curve(entity_id, "spline", "bspline")
        data = self._splines[entity_id]
        poles = [tuple(map(float, self._sketch.get_point(pid))) for pid in data["poles"]]
        return [self.point(ref) for ref in data["fit"]], poles

    def set_point(self, ref: str, x: float, y: float) -> None:
        px, py = self._point_params.get(ref, self._handle_params.get(ref, (None, None)))
        if px is None:
            raise SolverError(f"{ref} is not a point of this sketch")
        self._hold_fixed_as_constants()
        if px in self._constant_params:
            return  # fixed geometry stays where its Fix holds it (the equations pulled it back before)
        self._sketch.set_param(px, float(x))
        self._sketch.set_param(py, float(y))

    def set_radius(self, entity_id: str, radius: float) -> None:
        """Write a circle's or arc's radius parameter (a drag on the edge)."""
        self._curve(entity_id, "circle", "arc")
        if radius <= 0:
            raise SolverError(f"{entity_id} needs a positive radius, not {radius}")
        self._hold_fixed_as_constants()
        if self._params[entity_id][2] in self._constant_params:
            return  # a fixed circle keeps its radius
        self._sketch.set_param(self._params[entity_id][2], float(radius))

    def value_of(self, constraint_id: str) -> float | None:
        param = self._values.get(constraint_id)
        return float(self._sketch.get_param(param)) if param is not None else None

    def to_dict(self) -> dict[str, Any]:
        """Every point and curve as plain numbers (for tests and debugging)."""
        out: dict[str, Any] = {"points": {ref: self.point(ref) for ref in self._points}, "curves": {}}
        for entity_id in self._order:
            kind = self._curves[entity_id][0]
            if kind == "circle":
                out["curves"][entity_id] = {"type": "circle", "values": self.circle(entity_id)}
            elif kind == "arc":
                out["curves"][entity_id] = {"type": "arc", "values": self.arc(entity_id)}
            elif kind == "line":
                out["curves"][entity_id] = {"type": "line", "values": (*self.point(f"{entity_id}.start"), *self.point(f"{entity_id}.end"))}
            elif kind == "ellipse":
                out["curves"][entity_id] = {"type": "ellipse", "values": self.ellipse(entity_id)}
            elif kind == "ellipse_arc":
                out["curves"][entity_id] = {"type": "ellipse_arc", "values": self.ellipse_arc(entity_id)}
            elif kind in ("spline", "bspline"):
                fit, poles = self.spline(entity_id)
                out["curves"][entity_id] = {"type": kind, "values": {"fit": fit, "poles": poles}}
            elif entity_id in self._point_sets:
                out["curves"][entity_id] = {"type": kind, "values": {ref: self.point(ref) for ref in self._point_sets[entity_id]}}
            else:
                out["curves"][entity_id] = {"type": "point", "values": self.point(entity_id)}
        return out
