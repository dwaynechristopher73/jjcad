"""PlaneGCS (FreeCAD's sketch solver) through the ``planegcs`` wheel.

Two rules from the planning spike (docs/PHASE2-PLAN.md, section 2.2) live
here:

1. **Tangency at a shared point uses the angle-via-point form.** When the
   two curves of a tangent constraint share a point (a coincident
   constraint joins an endpoint of each, or two endpoints already lie on
   top of each other), the perpendicular-distance tangent has a degenerate
   gradient exactly at the solution: PlaneGCS reports it redundant and the
   degrees of freedom come out wrong. FreeCAD uses ``angle_via_point``
   there, with the angle read from the current geometry
   (``calculate_angle_via_point``) and snapped to 0 or pi. Without a shared
   point the plain distance form is right.
2. **Values derived from the geometry are computed, never assumed**, and
   the solved result is checked for degeneracy (zero-length lines,
   zero-radius circles, zero-sweep arcs) before anything is written back.

Tangent constraints are realised at the first solve, not when they are
added, so that the coincidents they depend on are all known.

Constrained flags (which curves are fully determined) are not exposed by
PlaneGCS, so they are probed: each coordinate the solver owns is fixed in
turn at its current value and the system re-diagnosed; a coordinate whose
fixing lowers the degrees of freedom was free. The probe is skipped when
nothing can be free (dof 0) or everything is (dof equals the parameter
count); its cost is reported separately in ``SolveResult.probe_seconds``
and measured in the solver case tests.
"""

from __future__ import annotations

import math
import time
from typing import Any

import planegcs

from jjcad.solver.backend import CONSTRAINT_TYPES, DEGENERATE_LENGTH, SolveResult, SolverError

SHARED_POINT_TOLERANCE = 1e-6  # mm: endpoints this close count as one point for tangency
_OK = (planegcs.SolveStatus.Success, planegcs.SolveStatus.Converged)


class PlaneGCSBackend:
    name = "planegcs"

    def __init__(self) -> None:
        self._sketch = planegcs.Sketch()
        self._points: dict[str, int] = {}  # ref -> point id
        self._curves: dict[str, tuple[str, int]] = {}  # entity id -> (kind, solver id)
        self._params: dict[str, list[int]] = {}  # entity id or point ref -> owned param ids
        self._point_params: dict[str, tuple[int, int]] = {}
        self._tags: dict[str, list[int]] = {}  # constraint id -> solver tags
        self._tag_owner: dict[int, str] = {}
        self._values: dict[str, int] = {}  # constraint id -> value param id
        self._pending_tangents: list[tuple[str, list[str], bool]] = []
        self._coincident_pairs: list[tuple[str, str]] = []
        self._order: list[str] = []  # entities in insertion order
        self._constraints: list[tuple[str, str, list[str], float | None, bool]] = []

    # -- entities -------------------------------------------------------------
    def _new_point(self, ref: str, x: float, y: float) -> int:
        if ref in self._points:
            raise SolverError(f"Point {ref} was added twice")
        pid = self._sketch.add_point(float(x), float(y))
        self._points[ref] = pid
        self._point_params[ref] = tuple(self._sketch.solver.get_point_param_ids(pid))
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

    def _check_new(self, entity_id: str) -> None:
        if entity_id in self._curves:
            raise SolverError(f"Entity {entity_id} was added twice")

    def entity_ids(self) -> list[str]:
        return list(self._order)

    # -- references -----------------------------------------------------------
    def _point_id(self, ref: str) -> int:
        try:
            return self._points[ref]
        except KeyError:
            raise SolverError(f"{ref} is not a point of this sketch") from None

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
        return ref in self._points

    def _curve_points(self, entity_id: str) -> list[str]:
        kind = self._curves[entity_id][0]
        if kind == "point":
            return [entity_id]
        if kind == "line":
            return [f"{entity_id}.start", f"{entity_id}.end"]
        if kind == "circle":
            return [f"{entity_id}.center"]
        return [f"{entity_id}.center", f"{entity_id}.start", f"{entity_id}.end"]

    # -- constraints ----------------------------------------------------------
    def add_constraint(self, constraint_id: str, type: str, refs: list[str], value: float | None = None, driving: bool = True) -> None:
        if constraint_id in self._tags or any(c[0] == constraint_id for c in self._pending_tangents):
            raise SolverError(f"Constraint {constraint_id} was added twice")
        if type not in CONSTRAINT_TYPES:
            raise SolverError(f"Unknown constraint type {type!r} on {constraint_id}")
        refs = list(refs)
        self._constraints.append((constraint_id, type, refs, value, driving))
        if type == "tangent":
            self._need(constraint_id, refs, 2)
            for ref in refs:
                self._curve(ref, "line", "circle", "arc")
            self._pending_tangents.append((constraint_id, refs, driving))
            self._tags[constraint_id] = []  # filled at the first solve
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
        kind, sid = self._curve(b, "line", "circle", "arc")
        pt = self._point_id(a)
        if kind == "line":
            return [self._sketch.point_on_line(pt, sid, driving=driving)]
        if kind == "circle":
            return [self._sketch.point_on_circle(pt, sid, driving=driving)]
        return [self._sketch.point_on_arc(pt, sid, driving=driving)]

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
        for point_ref in self._curve_points(ref):
            x, y = self.point(point_ref)
            tags.extend(self._sketch.fix_point(self._point_id(point_ref), x, y, driving=driving))
        if kind in ("circle", "arc"):
            radius = self.circle(ref)[2] if kind == "circle" else self.arc(ref)[2]
            param = self._sketch.add_param(radius, fixed=True)
            fn = self._sketch.circle_radius if kind == "circle" else self._sketch.arc_radius
            tags.append(fn(sid, param, driving=driving))
        return tags

    def _two_lines(self, cid: str, refs: list[str]) -> tuple[int, int]:
        self._need(cid, refs, 2)
        return self._curve(refs[0], "line")[1], self._curve(refs[1], "line")[1]

    def _c_parallel(self, cid, refs, value, driving) -> list[int]:
        return [self._sketch.parallel(*self._two_lines(cid, refs), driving=driving)]

    def _c_perpendicular(self, cid, refs, value, driving) -> list[int]:
        return [self._sketch.perpendicular(*self._two_lines(cid, refs), driving=driving)]

    def _c_equal(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 2)
        (k1, s1), (k2, s2) = self._curve(refs[0], "line", "circle", "arc"), self._curve(refs[1], "line", "circle", "arc")
        if k1 == "line" and k2 == "line":
            return [self._sketch.equal_length(s1, s2, driving=driving)]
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
        self._need(cid, refs, 2)
        point, line = refs
        if not self._is_point(point):
            point, line = line, point
        self._curve(line, "line")
        return [self._sketch.symmetric_point(self._point_id(f"{line}.start"), self._point_id(f"{line}.end"), self._point_id(point), driving=driving)]

    def _c_distance(self, cid, refs, value, driving) -> list[int]:
        self._need(cid, refs, 2)
        param = self._value_param(cid, value, driving)
        a, b = refs
        if self._is_point(a) and self._is_point(b):
            return [self._sketch.p2p_distance(self._point_id(a), self._point_id(b), param, driving=driving)]
        if self._is_point(b):
            a, b = b, a
        if not self._is_point(a):
            raise SolverError(f"{cid}: a distance needs two points, or a point and a line")
        return [self._sketch.p2l_distance(self._point_id(a), self._curve(b, "line")[1], param, driving=driving)]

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
    def _shared_point(self, a: str, b: str) -> str | None:
        """A point of curve ``a`` that is joined to a point of curve ``b`` by a
        coincident constraint, or lies on top of one; None when the curves
        share no point."""
        groups = self._coincidence_groups()
        points_a, points_b = self._curve_points(a), self._curve_points(b)
        for pa in points_a:
            if pa.endswith(".center"):
                continue
            for pb in points_b:
                if pb.endswith(".center"):
                    continue
                if groups.get(pa) is not None and groups.get(pa) == groups.get(pb):
                    return pa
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

    def _realise_tangents(self) -> None:
        pending, self._pending_tangents = self._pending_tangents, []
        for cid, refs, driving in pending:
            a, b = refs
            (ka, sa), (kb, sb) = self._curve(a), self._curve(b)
            shared = self._shared_point(a, b)
            if shared is not None:
                angle = self._sketch.calculate_angle_via_point(sa, sb, self._point_id(shared))
                snapped = 0.0 if abs(angle) < math.pi / 2 else math.pi
                tags = [self._sketch.set_angle_via_point(sa, sb, self._point_id(shared), snapped, driving=driving)]
            else:
                tags = [self._distance_tangent(cid, ka, sa, kb, sb, driving)]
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
        raise SolverError(f"{cid}: Tangent needs lines, arcs or circles")

    # -- solving --------------------------------------------------------------
    def _ids(self, tags) -> list[str]:
        out: list[str] = []
        for tag in tags:
            owner = self._tag_owner.get(int(tag))
            if owner is not None and owner not in out:
                out.append(owner)
        return out

    def diagnose(self) -> SolveResult:
        self._realise_tangents()
        t0 = time.perf_counter()
        diag = self._sketch.diagnose()
        result = SolveResult(
            status="failed" if diag.conflicting else "ok",
            dof=int(diag.dof),
            conflicting=self._ids(diag.conflicting),
            redundant=self._ids(diag.redundant),
            partially_redundant=self._ids(diag.partially_redundant),
        )
        result.seconds = time.perf_counter() - t0
        return result

    def solve(self, probe: bool = True) -> SolveResult:
        self._realise_tangents()
        t0 = time.perf_counter()
        diag = self._sketch.diagnose()
        status = self._sketch.solve()
        result = SolveResult(
            status="ok" if status in _OK and not diag.conflicting else "failed",
            dof=int(diag.dof),
            conflicting=self._ids(diag.conflicting),
            redundant=self._ids(diag.redundant),
            partially_redundant=self._ids(diag.partially_redundant),
        )
        if result.status == "ok":
            result.degenerate = self._degenerate()
            if result.degenerate:
                result.status = "degenerate"
        result.seconds = time.perf_counter() - t0
        if probe and result.status == "ok":
            t1 = time.perf_counter()
            result.constrained = self._probe_constrained(result.dof)
            result.probe_seconds = time.perf_counter() - t1
        return result

    def _degenerate(self) -> list[str]:
        out: list[str] = []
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
        return out

    def _probe_constrained(self, dof: int) -> dict[str, bool]:
        """Which entities and points are fully determined (see the module note)."""
        solver = self._sketch.solver
        all_params = [p for params in self._params.values() for p in params]
        free_params: set[int] = set()
        if dof <= 0:
            pass  # nothing is free
        elif dof >= len(all_params):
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
        x, y = self._sketch.get_point(self._point_id(ref))
        return (float(x), float(y))

    def circle(self, entity_id: str) -> tuple[float, float, float]:
        _kind, sid = self._curve(entity_id, "circle")
        info = self._sketch.get_circle(sid)
        return (float(info.center[0]), float(info.center[1]), float(info.radius))

    def arc(self, entity_id: str) -> tuple[float, float, float, float, float]:
        _kind, sid = self._curve(entity_id, "arc")
        info = self._sketch.get_arc(sid)
        return (float(info.center[0]), float(info.center[1]), float(info.radius), float(info.start_angle), float(info.end_angle))

    def set_point(self, ref: str, x: float, y: float) -> None:
        px, py = self._point_params[ref] if ref in self._point_params else (None, None)
        if px is None:
            raise SolverError(f"{ref} is not a point of this sketch")
        self._sketch.set_param(px, float(x))
        self._sketch.set_param(py, float(y))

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
            else:
                out["curves"][entity_id] = {"type": "point", "values": self.point(entity_id)}
        return out
