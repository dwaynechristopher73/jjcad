"""The sketch solver behind a small protocol, so the backend can be swapped.

A ``SketchSolverBackend`` takes the sketch's entities and constraints *by
JJ CAD's own IDs* (``L1``, ``L1.end``, ``K3``, ``d1``), solves, diagnoses
and hands the coordinates back. Nothing above this module knows which
library does the solving; ``core.sketch.solve`` builds a backend from a
``Sketch`` and reads the result into a ``SolveReport``.

Point references are ``"<entity id>.<role>"`` (``L1.start``, ``L1.end``,
``C1.center``, ``A1.center``, ``A1.start``, ``A1.end``) or a point entity's
own ID (``P1``). Curve references are entity IDs. Angles are radians, measured
counter-clockwise from +X; an arc runs from ``start_angle`` to ``end_angle``
with a positive sweep counter-clockwise.

Constraint types a backend must accept (``type``, ``refs``, optional
``value`` and ``driving``):

    coincident     [point, point] or [point, curve] (point on curve)
    horizontal     [line] or [point, point]
    vertical       [line] or [point, point]
    fix            [point] or [curve]: pinned where it is now
    parallel       [line, line]
    perpendicular  [line, line]
    equal          [line, line] (length) or [circle | arc, circle | arc] (radius)
    tangent        [curve, curve]
    concentric     [circle | arc, circle | arc]
    midpoint       [point, line | arc] (an arc's middle half way round its sweep)
    collinear      [line, line]
    symmetric      [point, point, axis], [line, line, axis] or [circle | arc, circle | arc, axis],
                   the axis a line (mirror) or a point (point symmetry); for Mirror's copies
                   (chunk 5 item 6) also two ellipses, elliptical arcs, splines, B-splines or texts
    distance       [point, point], [point, line], [line, line] (parallel lines: the second's
                   start to the first), [point | line, circle | arc] (to the edge; use the
                   ``.center`` point reference for the centre) or [circle | arc, circle | arc]
                   (the gap between the edges), value in mm
    distance_x     [point, point]: second x minus first x, value in mm (signed)
    distance_y     [point, point]: second y minus first y, value in mm (signed)
    radius         [circle | arc], value in mm
    diameter       [circle | arc], value in mm
    angle          [line, line], value in radians, signed from the first line's direction
                   to the second's (chunk 3 spike); either line may be ``axis:x`` or ``axis:y``
    sweep          [arc], value in radians: the arc's included angle (the end angle is set to
                   start plus the value before the solve, so a large change cannot land on the
                   complement; chunk 4 spike C)
    ellipse_major  [ellipse, point]: the point is the positive end of the major axis
    ellipse_minor  [ellipse, point]: the positive end of the minor axis
    polygon        [centre point, line 1 ... line n]: every vertex (each line's start) as far
                   from the centre as the others and every side as long as the others, two
                   shared free parameters (chunk 4 spike C; the chain coincidents are separate)
    offset         [source curves..., copy curves...] with ``params`` (``sources``: how many come
                   first; ``of``: each copy's source index; ``distance``): one shared distance;
                   a line copy parallel at it, an arc or circle copy concentric with its radius
                   the distance apart, an open end on the normal through the source's end; an
                   ellipse's or a spline's fit-point copy held as constants (chunk 5 item 5)
    slot_arc       [path arc, outer arc, inner arc, start cap, end cap]: a curved slot by one
                   shared half-width and linear relations, no joint coincidents (chunk 4
                   spike C: every joint form gave a false redundancy at the tangent joints)

Chunk 4 curves: ``add_ellipse`` (centre, semi-major, semi-minor, angle; a hidden
focus point), ``add_spline`` (fit points ``<id>.p<i>`` held at their parameters
on a PlaneGCS B-spline with hidden poles, spike B), ``add_bspline`` (hidden poles,
``.start`` and ``.end`` tied to the first and last), ``add_point_set`` (an entity
that is only named points, such as text's frame corners). Coincident (point on
curve) and Tangent at a shared point accept them; Tangent without a shared point
accepts a line and an ellipse. Chunk 5: ``add_ellipse_arc`` (an ellipse's centre,
semi-axes and angle plus the start and end parameters, ``.center``, ``.start`` and
``.end``; a hidden focus and a hidden carrier ellipse), taken wherever an
ellipse is, ``ellipse_major`` and ``ellipse_minor`` included.

``SolveResult.status`` is ``"ok"`` (solved), ``"failed"`` (the solver did not
converge, usually because of the ``conflicting`` constraints) or
``"degenerate"`` (it converged to a zero-length line, a zero-radius circle
or a zero-sweep arc; the coordinates must not be committed). ``dof`` is the
degrees of freedom left; ``redundant`` lists constraints that add nothing;
``constrained`` tells for each curve or point whether every one of its
coordinates is determined (the per-curve colouring); ``probe_complete`` is
False when the probe ran out of its time budget and left some entities
unknown (reported as not constrained).

``solve(probe=, diagnose=, probe_budget_s=)``: ``diagnose=False`` skips the
diagnosis (a direct drag adds no constraint, so only the solve status is
needed per move; the dof is the last one diagnosed). ``diagnose()`` after a
solve reports redundancy that only shows at the solution (chunk 2 spike).
``solve(algorithm=)`` with one of ``second_tries()`` is a failed solve's
second try, made on a fresh backend loaded from the same start and taken
only when every equation is met (item E22; ``core.sketch.solve``).

``pin(ref, pinned)`` holds a point's two coordinates during a drag: with the
point pinned where the cursor is, the rest of the geometry follows; when the
pinned solve fails the caller unpins and solves plain, so the point slides
along what the constraints allow (the hybrid of the chunk 2 drag spike).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

DEGENERATE_LENGTH = 1e-7  # mm: shorter lines, smaller radii and sweeps are degenerate
# The sketch's own axes as references: a direction through the origin an angle dimension
# can be measured from (chunk 3 item 9, a line's typed angle). A backend makes a fixed
# line for one on first use, so it adds no degrees of freedom.
AXES: dict[str, tuple[float, float]] = {"axis:x": (1.0, 0.0), "axis:y": (0.0, 1.0)}
# The sketch origin as a point reference (session 4g fix 6; reference 2.3, 6.9): every sketch
# has it at (0, 0), and a point snapped or typed onto it is joined to it by a coincident. A
# backend makes a fixed point for it on first use, so it adds no degrees of freedom.
ORIGIN = "origin"
GEOMETRIC_TYPES = (  # constraints without a value
    "coincident", "horizontal", "vertical", "fix", "parallel", "perpendicular", "equal",
    "tangent", "concentric", "midpoint", "collinear", "symmetric",
    # chunk 4: an ellipse's half-axis line ends held on it, and the composites (spike C)
    "ellipse_major", "ellipse_minor", "polygon", "slot_arc",
    # chunk 4 item 11: G2 between a spline's end and a line or an arc (spike E; departure 19)
    "curvature",
    # chunk 5 item 5: the offset link, a composite over a chain and its copy (core.sketch.offset)
    "offset",
    # chunk 5 item 7: a rectangular or circular pattern, a composite over the seeds and their copies (core.sketch.pattern)
    "pattern",
)
DIMENSION_TYPES = ("distance", "radius", "diameter", "angle", "distance_x", "distance_y", "sweep")
CONSTRAINT_TYPES = GEOMETRIC_TYPES + DIMENSION_TYPES
DEFAULT_PROBE_BUDGET_S = 0.050  # the constrained-flag probe stops here and reports a partial result


class SolverError(ValueError):
    """A constraint or reference the backend cannot build (plain English)."""

    code = "sketch.solver.failed"


def ends_apart(message: str, constraint_id: str) -> SolverError:
    """The error of a Tangent or a Curvature between two kinds that are tangent only at a point both pass through (a
    spline's end and a line or an arc), whose ends do not meet: an edit parted them, or they were never joined. Its
    ``ends_apart`` names the constraint, for the caller's own words (``apart_of``; item E22 (b), Confirm row U132)."""
    error = SolverError(message)
    error.ends_apart = constraint_id  # type: ignore[attr-defined]
    return error


def apart_of(exc: BaseException) -> str | None:
    """The constraint whose ends a ``SolverError`` found apart (``ends_apart``); None for any other error."""
    return getattr(exc, "ends_apart", None) if isinstance(exc, SolverError) else None


@dataclass
class SolveResult:
    status: str  # "ok", "failed", "degenerate"
    dof: int
    conflicting: list[str] = field(default_factory=list)
    redundant: list[str] = field(default_factory=list)
    partially_redundant: list[str] = field(default_factory=list)
    degenerate: list[str] = field(default_factory=list)
    constrained: dict[str, bool] = field(default_factory=dict)  # entity ID or point ref -> fully determined
    probe_complete: bool = True  # False when the probe hit its budget (unknown entities read False)
    seconds: float = 0.0  # solve plus diagnose
    probe_seconds: float = 0.0  # the constrained-flag probe, separately
    unmet: bool = False  # failed though the solver said solved and named no conflict: an equation it left out is not met (item E22)
    # the arcs among ``degenerate`` whose two ends met with a radius and a sweep: closed into a full circle, not
    # collapsed to nothing (item E27, S190 (2))
    closed: list[str] = field(default_factory=list)
    # the Tangents and Curvatures that hold two touching points together, no joint between their curves (item E22 (b),
    # Confirm row U132), each with the two points: what Delete Coincident names as still holding the ends it took apart
    # (item E27 (c); a hold at another touching pair of the same curves is not these ends: the review's round 2)
    holding: dict[str, tuple[str, str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "ok"


class SketchSolverBackend(Protocol):
    name: str

    def add_point(self, ref: str, x: float, y: float) -> None: ...
    def add_line(self, entity_id: str, start: tuple[float, float], end: tuple[float, float]) -> None: ...
    def add_circle(self, entity_id: str, center: tuple[float, float], radius: float) -> None: ...
    def add_arc(self, entity_id: str, center: tuple[float, float], radius: float, start_angle: float, end_angle: float) -> None: ...
    def add_constraint(self, constraint_id: str, type: str, refs: list[str], value: float | None = None, driving: bool = True, params: dict | None = None) -> None: ...
    def solve(self, probe: bool = True, diagnose: bool = True, probe_budget_s: float = DEFAULT_PROBE_BUDGET_S, algorithm: str = "dogleg") -> SolveResult: ...
    def second_tries(self) -> tuple[str, ...]: ...
    def diagnose(self) -> SolveResult: ...
    def direction_fixed(self, line_id: str) -> bool: ...
    def settled(self) -> bool: ...
    def diagnosis_work(self) -> int: ...
    def collapsed(self) -> tuple[list[str], list[str]]: ...
    def holding(self) -> dict[str, tuple[str, str]]: ...
    def pin(self, ref: str, pinned: bool = True) -> None: ...
    def hold_entity(self, entity_id: str, held: bool = True) -> None: ...
    def residuals(self) -> dict[str, float]: ...
    def point(self, ref: str) -> tuple[float, float]: ...
    def circle(self, entity_id: str) -> tuple[float, float, float]: ...
    def arc(self, entity_id: str) -> tuple[float, float, float, float, float]: ...
    def set_point(self, ref: str, x: float, y: float) -> None: ...
    def set_radius(self, entity_id: str, radius: float) -> None: ...
    def value_of(self, constraint_id: str) -> float | None: ...
    def entity_ids(self) -> list[str]: ...
    def to_dict(self) -> dict[str, Any]: ...


def create_backend(name: str = "planegcs") -> SketchSolverBackend:
    """The default backend (PlaneGCS through ``planegcs``, section 2.2 of the plan)."""
    if name == "planegcs":
        from jjcad.solver.planegcs_backend import PlaneGCSBackend

        return PlaneGCSBackend()
    raise SolverError(f"Unknown sketch solver backend {name!r}")
