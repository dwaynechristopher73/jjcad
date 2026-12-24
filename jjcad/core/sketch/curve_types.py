"""The chunk 4 entity types: ellipse, fit-point spline, control-point
B-spline and text (Phase 2 chunk 4 item 3; no Qt), and chunk 5's elliptical
arc, what Trim and Break leave of an ellipse (item 2). Registered through the
same ``EntitySpec`` table as the built-ins (``core.sketch.entity_types``)
and, by the sketch plugin, through API 1.9 like an add-on's.

The forms come from the chunk 4 spikes: the ellipse is PlaneGCS's (centre,
focus, minor radius) with its half-axis lines held by internal alignment
(spike C); the spline is a PlaneGCS B-spline with the fit points held on it
at fixed parameters (spike B, form 2); the B-spline is what Explode Text
leaves (spike A: TrueType outlines are quadratic Beziers); text is two
frame corners in the solver, its letters built from the font (item 4).
"""

from __future__ import annotations

import functools
import logging
import math
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.sketch import splines
from jjcad.core.sketch.entity_types import EntitySpec
from jjcad.core.sketch.model import TEXT_DEFAULTS, BSpline, Ellipse, EllipseArc, Entity, SketchError, Spline, Text, read_angles
from jjcad.kernel.bspline2d import clamp

log = logging.getLogger(__name__)

ELLIPSE_SAMPLES = 64


def _edge_from_curve2d(curve2d, plane) -> Any:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GeomAPI import GeomAPI

    return BRepBuilderAPI_MakeEdge(GeomAPI.To3d_s(curve2d, plane.gp_plane())).Edge()


# ---------------------------------------------------------------------------- ellipse


def _ellipse_curve(e: Ellipse) -> Any:
    from OCP.Geom2d import Geom2d_Ellipse
    from OCP.gp import gp_Ax22d, gp_Dir2d, gp_Pnt2d

    ux, uy = math.cos(e.angle), math.sin(e.angle)
    axes = gp_Ax22d(gp_Pnt2d(*e.center), gp_Dir2d(ux, uy), gp_Dir2d(-uy, ux))
    return Geom2d_Ellipse(axes, e.major, e.minor)


def _ellipse_sample(e: Ellipse) -> list[tuple[float, float]]:
    ux, uy = math.cos(e.angle), math.sin(e.angle)
    out = []
    for i in range(ELLIPSE_SAMPLES + 1):
        t = 2 * math.pi * i / ELLIPSE_SAMPLES
        a, b = e.major * math.cos(t), e.minor * math.sin(t)
        out.append((e.center[0] + a * ux - b * uy, e.center[1] + a * uy + b * ux))
    return out


def _ellipse_from(d: dict[str, Any]) -> Entity:
    major, minor = float(d["major"]), float(d["minor"])
    if minor <= 0 or major < minor:
        raise ValueError(f"needs 0 < minor radius <= major radius, not {minor} and {major}")
    return Ellipse(d["id"], d["linetype"], center=tuple(d["center"]), major=major, minor=minor, angle=float(d.get("angle", 0.0)))


def _ellipse_out(backend, e: Ellipse) -> None:
    cx, cy, major, minor, angle = backend.ellipse(e.id)
    e.center, e.major, e.minor, e.angle = (cx, cy), major, minor, angle


ELLIPSE = EntitySpec(
    "ellipse", "E", Ellipse, ("center",), 5, _ellipse_from,
    add_to_solver=lambda backend, e: backend.add_ellipse(e.id, e.center, e.major, e.minor, e.angle),
    read_from_solver=_ellipse_out, sample=_ellipse_sample,
    make_edge=lambda e, plane: _edge_from_curve2d(_ellipse_curve(e), plane), curve2d=_ellipse_curve,
    noun="ellipse", closed=True, role_names={"center": "centre"},
    drag=lambda e: {f"{e.id}.center": e.center},
)


# ---------------------------------------------------------------------------- elliptical arc (chunk 5 item 2)


def _ellipse_arc_curve(e: EllipseArc) -> Any:
    from OCP.Geom2d import Geom2d_TrimmedCurve

    return Geom2d_TrimmedCurve(_ellipse_curve(e), e.start_param, e.end_param)


def _ellipse_arc_sample(e: EllipseArc) -> list[tuple[float, float]]:
    steps = max(8, int(ELLIPSE_SAMPLES * abs(e.sweep) / (2 * math.pi)) + 1)
    return [e.at(e.start_param + e.sweep * i / steps) for i in range(steps + 1)]


def _ellipse_arc_from(d: dict[str, Any]) -> Entity:
    major, minor = float(d["major"]), float(d["minor"])
    if minor <= 0 or major < minor:
        raise ValueError(f"needs 0 < minor radius <= major radius, not {minor} and {major}")
    t0, t1 = float(d["start_param"]), float(d["end_param"])
    if not 0 < t1 - t0 < 2 * math.pi:
        raise ValueError(f"needs a sweep between nothing and a full turn, not {t1 - t0}")
    return EllipseArc(d["id"], d["linetype"], center=tuple(d["center"]), major=major, minor=minor, angle=float(d.get("angle", 0.0)), start_param=t0, end_param=t1)


def _ellipse_arc_out(backend, e: EllipseArc) -> None:
    cx, cy, major, minor, angle, t0, t1 = backend.ellipse_arc(e.id)
    e.center, e.major, e.minor, e.angle = (cx, cy), major, minor, angle
    e.start_param, e.end_param = read_angles(backend, e.id, (t0, t1), (e.start_param, e.end_param), one_way=True)


ELLIPSE_ARC = EntitySpec(
    "ellipse_arc", "EA", EllipseArc, ("center", "start", "end"), 7, _ellipse_arc_from,
    add_to_solver=lambda backend, e: backend.add_ellipse_arc(e.id, e.center, e.major, e.minor, e.angle, e.start_param, e.end_param),
    read_from_solver=_ellipse_arc_out, sample=_ellipse_arc_sample,
    make_edge=lambda e, plane: _edge_from_curve2d(_ellipse_arc_curve(e), plane), curve2d=_ellipse_arc_curve,
    noun="elliptical arc", end_roles=("start", "end"), role_names={"center": "centre"},
    drag=lambda e: {f"{e.id}.center": e.center, f"{e.id}.start": e.start, f"{e.id}.end": e.end},
)


# ---------------------------------------------------------------------------- fit-point spline


def _whole(value: Any, what: str) -> int:
    """A stored degree or multiplicity: ``int`` alone took 2.5 as 2 and "3" as 3, another curve than the file's."""
    if not splines.is_whole(value):
        raise coded(ValueError(f"its {what} must be a whole number, not {splines.shown(value)}"), "sketch.curve.damaged")
    return int(value)


def _spline_curve(e: Spline) -> Any:
    return splines.curve2d(e.poles, e.knots, e.mults, e.degree, e.closed)


def _spline_from(d: dict[str, Any]) -> Entity:
    fit = [tuple(map(float, p)) for p in d["fit"]]
    if len(fit) < 2:
        raise ValueError("a spline needs at least two fit points")
    return Spline(
        d["id"], d["linetype"], fit=fit, closed=bool(d.get("closed", False)), params=[float(u) for u in d["params"]],
        knots=[float(k) for k in d["knots"]], mults=[_whole(m, "multiplicities") for m in d["mults"]], poles=[tuple(map(float, p)) for p in d["poles"]],
        degree=_whole(d.get("degree", 3), "degree"),
    )


def _spline_out(backend, e: Spline) -> None:
    fit, poles = backend.spline(e.id)
    e.fit, e.poles = list(fit), list(poles)


SPLINE = EntitySpec(
    "spline", "S", Spline, (), lambda e: 2 * len(e.poles), _spline_from,  # 2N + 4 open, 2N + 2 closed; + 2 per curvature handle or dragged fit point handle
    add_to_solver=lambda backend, e: backend.add_spline(e.id, e.fit, e.params, e.knots, e.mults, e.poles, e.degree, e.closed),
    read_from_solver=_spline_out, sample=lambda e: splines.sample(_spline_curve(e), len(e.knots)),
    make_edge=lambda e, plane: _edge_from_curve2d(_spline_curve(e), plane), curve2d=_spline_curve,
    noun="spline", ends=lambda e: () if e.closed else ("p0", f"p{len(e.fit) - 1}"), is_closed=lambda e: e.closed,
    drag=lambda e: {f"{e.id}.p{i}": p for i, p in enumerate(e.fit)},
)


def make_spline(sketch, fit: list[tuple[float, float]], closed: bool = False, linetype: str = "normal",
                start_tangent: tuple[float, float] | None = None) -> Spline:
    """A new fit-point spline in ``sketch`` through ``fit`` (the Spline tool,
    item 11); ``start_tangent`` starts it along a curve it leaves (5.8's
    press-drag start)."""
    fit = [tuple(map(float, p)) for p in fit]
    try:
        made = splines.interpolate(fit, closed, start_tangent=None if closed else start_tangent)
    except ValueError as exc:
        raise SketchError(str(exc)) from None
    spline = Spline(sketch.new_id("spline"), linetype, fit=fit, closed=closed, params=made.params, knots=made.knots,
                    mults=made.mults, poles=made.poles, degree=made.degree)
    return sketch._add(spline)


def _rebuild(e: Spline, fit: list[tuple[float, float]], closed: bool, keep_tangents: bool = True) -> None:
    """Interpolate ``e`` again through ``fit`` (open or closed): the end
    handles' directions are kept on an open curve that stays open."""
    tangents = splines.end_tangents(e.poles) if keep_tangents and not e.closed and not closed and len(e.poles) >= 3 else (None, None)
    try:
        made = splines.interpolate(fit, closed, *tangents)
    except ValueError as exc:
        raise SketchError(str(exc)) from None
    e.fit, e.closed, e.params = list(fit), closed, made.params
    e.knots, e.mults, e.poles, e.degree = made.knots, made.mults, made.poles, made.degree


def set_spline_closed(sketch, spline_id: str, closed: bool) -> None:
    """Right-click Close Spline / Open Spline (reference 5.8; departure 27):
    closing joins the last fit point to the first with a periodic curve
    through the same fit points; opening drops the span from the last fit
    point back to the first. Constraints on the fit points stay."""
    e = sketch.entities[spline_id]
    if closed and not e.closed and len(e.fit) >= 2 and math.dist(e.fit[0], e.fit[-1]) < JOINED_ENDS_MM:
        _close_joined(sketch, e)
        return
    if closed and len(e.fit) < 3:
        raise SketchError("A closed spline needs at least three fit points")
    if e.closed != closed:
        _rebuild(e, list(e.fit), closed, keep_tangents=False)


JOINED_ENDS_MM = 1e-6  # an open spline's two ends this near are one place (joined by a Coincident, or drawn or inserted so)


def _close_joined(sketch, e: Spline) -> None:
    """Close Spline on an open spline whose two ends are one place (chunk 6b item F25, decision 287): its last fit
    point repeats its first, so the closed curve goes through the fit points before it. Autodesk's API,
    ``SketchFittedSpline.isClosed``, gives no exception for merged ends: setting it makes the spline periodic. The
    joint between the two ends goes; every constraint and dimension that named the last fit point names the first
    (one that then says nothing, or says what another already says, is dropped); the curve is interpolated closed,
    its end handles gone. Three fit points must remain. A dimension between the two ends refuses the Close, since
    it would measure a point from itself (Confirm row U109)."""
    left = len(e.fit) - 1
    if left < 3:
        raise SketchError(
            f"A closed spline needs at least three fit points: with its two ends at one place this one would have {left}. Insert a fit point first"
        )
    from jjcad.core.sketch.offset import constant_copies

    merged = [e]
    grew = True
    while grew:  # a copy of a copy follows too: each is fitted again from its own source
        grew = False
        for link in sketch.constraints.values():
            if link.type != "offset":
                continue
            # an Offset copy of this spline is fitted again from it after the solve, closed as it now is (``offset.refit``):
            # a copy whose own two ends meet loses its last fit point there, so its joint and what named that point move too
            for copy_id, source_id in constant_copies(sketch, link):
                copy = sketch.entities[copy_id]
                if any(source_id == m.id for m in merged) and not copy.closed and len(copy.fit) >= 2 and math.dist(copy.fit[0], copy.fit[-1]) < MEET_MM and copy not in merged:
                    merged.append(copy)
                    grew = True
    for spline in merged:
        _check_no_dimension_between_ends(sketch, spline)
    for spline in merged:
        _merge_last_into_first(sketch, spline)
    _rebuild(e, list(e.fit[:-1]), True, keep_tangents=False)


MEET_MM = 1e-4  # an Offset copy's two ends this near are one place: the Offset made them one point and joined them (F17)


def _check_no_dimension_between_ends(sketch, e: Spline) -> None:
    from jjcad.core.sketch.describe import describe_dimension

    first, last = f"{e.id}.p0", f"{e.id}.p{len(e.fit) - 1}"
    between = [d for d in sketch.dimensions.values() if first in d.refs and last in d.refs]
    if between:
        raise SketchError(
            f"Close Spline was not done: {describe_dimension(between[0])} measures between the spline's two ends, which would become one point. Delete it first"
        )


def _merge_last_into_first(sketch, e: Spline) -> None:
    """Every constraint and dimension that named ``e``'s last fit point names its first, in its references and in
    its saved values (a circular pattern keeps its centre in both). What then names the first twice is dropped (the
    joint itself, a Horizontal between the two ends), a Symmetric of the two ends about an axis becoming the point on
    that axis; what says the same as another of its type on the same references is dropped, of two dimensions the
    driving one kept."""
    first, last = f"{e.id}.p0", f"{e.id}.p{len(e.fit) - 1}"
    seen: set[tuple[str, tuple[str, ...]]] = set()
    for cid, constraint in list(sketch.constraints.items()):
        if cid not in sketch.constraints:
            continue
        named = last in constraint.refs or first in constraint.refs
        moved = [first if ref == last else ref for ref in constraint.refs]
        for key_name, value in list(constraint.params.items()):
            if value == last:
                constraint.params[key_name] = first
        if named and constraint.type == "symmetric" and len(moved) == 3 and moved[:2] == [first, first]:
            constraint.type, moved = "coincident", [first, moved[2]]  # the one point lies on what the two were mirrored about
        key = (constraint.type, tuple(sorted(moved)))
        if named and (moved.count(first) > 1 or key in seen):
            sketch.drop_constraint(cid)
            continue
        constraint.refs = moved
        if named:
            seen.add(key)
    kept: dict[tuple[str, tuple[str, ...]], str] = {}
    for did, dimension in list(sketch.dimensions.items()):
        named = last in dimension.refs or first in dimension.refs
        dimension.refs = [first if ref == last else ref for ref in dimension.refs]
        if not named:
            continue
        key = (dimension.type, tuple(sorted(dimension.refs)))
        other = kept.get(key)
        if other is None:
            kept[key] = did
        elif sketch.dimensions[other].driven and not dimension.driven:
            del sketch.dimensions[other]  # the driving one is kept
            kept[key] = did
        else:
            del sketch.dimensions[did]


def _renumber(sketch, spline_id: str, inserted: int) -> None:
    """A fit point went in at index ``inserted``: every reference to a later one moves up by one."""
    def moved(ref: str) -> str:
        owner, _, role = ref.partition(".")
        if owner == spline_id and role.startswith("p") and role[1:].isdigit() and int(role[1:]) >= inserted:
            return f"{owner}.p{int(role[1:]) + 1}"
        return ref

    for record in [*sketch.constraints.values(), *sketch.dimensions.values()]:
        record.refs = [moved(r) for r in record.refs]


def insert_fit_point(sketch, spline_id: str, at: tuple[float, float]) -> int:
    """Insert Spline Fit Point (reference 5.8; departure 28): a fit point at
    the spline's point nearest ``at``, between the fit points either side of
    it; the curve is interpolated again with its end handles' directions
    kept. Returns the new fit point's index."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    e = sketch.entities[spline_id]
    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*map(float, at)), _spline_curve(e))
    if projector.NbPoints() == 0:
        raise SketchError("Click on the spline to insert a fit point")
    u = projector.LowerDistanceParameter()
    point = projector.NearestPoint()
    params = list(e.params) + ([e.knots[-1]] if e.closed else [])
    index = next((i for i in range(1, len(params)) if u < params[i]), len(params) - 1)
    neighbours = [e.fit[index - 1], e.fit[index % len(e.fit)]]
    if any(math.dist((point.X(), point.Y()), q) < 1e-6 for q in neighbours):
        raise SketchError("A fit point is already there")
    fit = list(e.fit)
    fit.insert(index, (point.X(), point.Y()))
    _renumber(sketch, spline_id, index)
    _rebuild(e, fit, e.closed)
    return index


def curvature_handles(e: Spline) -> tuple[bool, bool]:
    """Whether the start's and the end's curvature handle is active (an open spline only)."""
    if e.closed:
        return (False, False)
    return splines.extra_knots(e.params, e.knots)


def set_curvature_handle(sketch, spline_id: str, end: int, active: bool) -> None:
    """Activate / Deactivate Curvature Handle (reference 5.8; departure 26)
    at the start (``end`` 0) or the end (1) of an open spline: active, the
    end span gets a knot of its own so the end's curvature has a free pole
    (the shape does not change); deactivated, the curve is interpolated
    again with both end handles' directions kept."""
    e = sketch.entities[spline_id]
    if e.closed:
        raise SketchError("A closed spline has no end handles")
    current = curvature_handles(e)
    if current[end] == active:
        return
    if active:
        e.poles, e.knots, e.mults = splines.insert_end_knot(e.poles, e.knots, e.mults, e.degree, e.params, end == 0)
        return
    other = current[1 - end]
    _rebuild(e, list(e.fit), False)
    if other:
        e.poles, e.knots, e.mults = splines.insert_end_knot(e.poles, e.knots, e.mults, e.degree, e.params, end == 1)


def _end_handles(e: Spline) -> list[tuple[str, tuple[float, float], tuple[float, float], int]]:
    if e.closed or len(e.poles) < 3:
        return []
    n = len(e.poles)
    out = [("t0", e.poles[0], e.poles[1], 1), ("t1", e.poles[-1], e.poles[-2], n - 2)]
    k0, k1 = curvature_handles(e)
    if k0:
        out.append(("k0", e.poles[1], e.poles[2], 2))
    if k1:
        out.append(("k1", e.poles[-2], e.poles[-3], n - 3))
    return out


def _fit_handle(e: Spline, i: int) -> list[tuple[str, tuple[float, float], tuple[float, float], int]]:
    """Fit point ``i``'s tangent handle (departures 25 and 31): from the
    point to each of the two poles it depends on once its knot is raised
    (``tangent_knot``), named ``f<i>a`` and ``f<i>b``; the pole indices are
    those of the raised curve, which ``raise_fit_knot`` makes the spline's."""
    poles, _knots, _mults, (j, k) = splines.tangent_knot(e.poles, e.knots, e.mults, e.degree, e.closed, e.params[i])
    point = e.fit[i]
    return [(f"f{i}a", point, poles[j], j), (f"f{i}b", point, poles[k], k)]


def spline_handles(e: Spline, fit_points: tuple[int, ...] = (), ends: bool = True) -> list[tuple[str, tuple[float, float], tuple[float, float], int]]:
    """A spline's handles (reference 5.8; departure 25 as changed on
    2026-10-20): ``(name, from, to, pole index)``. With ``ends``, an open
    spline's ``t0``/``t1`` tangent handles from each end to the next pole and
    ``k0``/``k1`` an active curvature handle from there to the third pole;
    for each fit point in ``fit_points`` (a clicked one) its own tangent
    handle, which at an open spline's end is that end's handles. Dragging a
    handle's end moves that pole."""
    out = _end_handles(e) if ends else []
    last = len(e.fit) - 1
    for i in fit_points:
        if not 0 <= i <= last:
            continue
        if not e.closed and i in (0, last):
            if not ends:
                out += [h for h in _end_handles(e) if h[0][1] == ("0" if i == 0 else "1")]
            continue
        out += _fit_handle(e, i)
    return out


def handle_of(e: Spline, name: str) -> tuple[str, tuple[float, float], tuple[float, float], int] | None:
    """The handle ``name`` (``t0``, ``k1``, ``f2b``...) of ``e``, or None."""
    fit = (int(name[1:-1]),) if name.startswith("f") and name[1:-1].isdigit() else ()
    return next((h for h in spline_handles(e, fit) if h[0] == name), None)


def raise_fit_knot(e: Spline, i: int) -> bool:
    """Before fit point ``i``'s handle is first dragged: the knot at its
    parameter is raised (``splines.tangent_knot``; shape unchanged, one more
    pole, two more degrees of freedom). Returns True when the curve changed."""
    poles, knots, mults, _pair = splines.tangent_knot(e.poles, e.knots, e.mults, e.degree, e.closed, e.params[i])
    if mults == list(e.mults) and len(knots) == len(e.knots):
        return False
    e.poles, e.knots, e.mults = poles, knots, mults
    return True


# ---------------------------------------------------------------------------- control-point B-spline


def _bspline_curve(e: BSpline) -> Any:
    return splines.curve2d(e.poles, e.knots, e.mults, e.degree, False)


def _bspline_from(d: dict[str, Any]) -> Entity:
    poles = [(float(x), float(y)) for x, y in d["poles"]]
    if len(poles) < 2:
        raise ValueError("a B-spline needs at least two poles")
    degree = _whole(d["degree"], "degree")
    # a design saved before item E29 can hold an inserted curve whose ends are not clamped by its knots: the same curve, clamped
    poles, knots, mults = clamp(poles, [float(k) for k in d["knots"]], [_whole(m, "multiplicities") for m in d["mults"]], degree)
    return BSpline(d["id"], d["linetype"], poles=poles, knots=knots, mults=mults, degree=degree)


def _bspline_out(backend, e: BSpline) -> None:
    _fit, poles = backend.spline(e.id)
    e.poles = list(poles)


BSPLINE = EntitySpec(
    "bspline", "B", BSpline, ("start", "end"), lambda e: 2 * len(e.poles), _bspline_from,
    add_to_solver=lambda backend, e: backend.add_bspline(e.id, e.poles, e.knots, e.mults, e.degree),
    read_from_solver=_bspline_out, sample=lambda e: splines.sample(_bspline_curve(e), len(e.knots)),
    make_edge=lambda e, plane: _edge_from_curve2d(_bspline_curve(e), plane), curve2d=_bspline_curve,
    noun="curve", end_roles=("start", "end"),
    drag=lambda e: {f"{e.id}.start": e.poles[0], f"{e.id}.end": e.poles[-1]},
)


# ---------------------------------------------------------------------------- text


def _text_from(d: dict[str, Any]) -> Entity:
    settings = {**TEXT_DEFAULTS, **dict(d.get("settings", {}))}
    unknown = set(settings) - set(TEXT_DEFAULTS)
    if unknown:
        raise ValueError(f"unknown text settings {sorted(unknown)}")
    return Text(d["id"], d["linetype"], corner=tuple(map(float, d["corner"])), opposite=tuple(map(float, d["opposite"])), string=str(d.get("string", "")), settings=settings)


def _text_out(backend, e: Text) -> None:
    e.corner = backend.point(f"{e.id}.corner")
    e.opposite = backend.point(f"{e.id}.opposite")


def _frame_edge(e: Text, plane) -> Any:
    """The frame as a closed wire: drawn for an empty string, or when the letters cannot be built."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon

    corners = e.frame()
    if math.dist(corners[0], corners[2]) < 1e-9:
        raise SketchError(f"{e.id}'s frame has no size")
    return BRepBuilderAPI_MakePolygon(*(plane.pnt(*c) for c in corners), True).Wire()


def _text_key(e: Text) -> tuple:
    s = {**TEXT_DEFAULTS, **e.settings}
    return (e.string, s["font"], float(s["height"]), bool(s["bold"]), bool(s["italic"]), float(s["spacing"]), bool(s["flip_h"]), bool(s["flip_v"]), str(s["h_align"]), str(s["v_align"]), float(s["angle"]), tuple(e.corner), tuple(e.opposite))


@functools.lru_cache(maxsize=64)
def _placed_letters(key: tuple) -> tuple:
    """The letters as trimmed Geom2d curves in sketch millimetres, laid out in the frame (cached: the display asks every frame)."""
    from jjcad.kernel import text as kernel_text

    string, font, height, bold, italic, spacing, flip_h, flip_v, h_align, v_align, angle, corner, opposite = key
    if not string.strip():
        return ()
    try:
        # the setting is Fusion's character spacing in percent (5.11), here of the height; the kernel adds millimetres
        letters = kernel_text.letters(string, font, height, bold, italic, height * spacing / 100.0)
    except kernel_text.TextError as exc:
        raise SketchError(str(exc)) from None
    ux, uy = math.cos(angle), math.sin(angle)
    vx, vy = -uy, ux
    dx, dy = opposite[0] - corner[0], opposite[1] - corner[1]
    w, h = dx * ux + dy * uy, dx * vx + dy * vy
    ox, oy = min(0.0, w), min(0.0, h)  # the frame's lower-left corner in its own axes
    origin = (corner[0] + ox * ux + oy * vx, corner[1] + ox * uy + oy * vy)
    matrices = kernel_text.layout_matrix(letters, origin, angle, abs(w), abs(h), h_align, v_align, flip_h, flip_v)
    return tuple(kernel_text.placed_pieces(letters, matrices))


def text_pieces(e: Text) -> list[Any]:
    """The letters' curves (U18: they bound profiles); raises ``SketchError`` in plain English for a missing font or letter."""
    return list(_placed_letters(_text_key(e)))


def text_problem(e: Text) -> str | None:
    """Why the letters cannot be built, or None."""
    try:
        text_pieces(e)
    except SketchError as exc:
        return str(exc)
    return None


def _text_edge(e: Text, plane) -> Any:
    """The letters as one compound of edges on the plane; the frame when the
    string is empty or the letters cannot be built (a font missing on this
    PC: the sketch still opens, the frame shows where the text is)."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GeomAPI import GeomAPI
    from OCP.TopoDS import TopoDS_Compound

    try:
        pieces = text_pieces(e)
    except SketchError as exc:
        log.warning("%s: %s; its frame is drawn instead", e.id, exc)
        pieces = []
    if not pieces:
        return _frame_edge(e, plane)
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    surface = plane.gp_plane()
    for piece in pieces:
        builder.Add(compound, BRepBuilderAPI_MakeEdge(GeomAPI.To3d_s(piece, surface)).Edge())
    return compound


def explode_text(sketch, text_id: str) -> list[str]:
    """Explode Text (reference 5.11; departure 10): the text's letters
    become fixed ordinary geometry, a line for each straight piece and a
    control-point B-spline for each curved one (TrueType's quadratic
    Beziers, spike A), each with a Fix; the text, its height parameter and
    whatever referred to it go. The pieces are joined where their ends meet
    (``join_piece_ends``). Returns the new entity IDs."""
    from OCP.Geom2d import Geom2d_Line
    from OCP.Geom2dConvert import Geom2dConvert

    e = sketch.entities.get(text_id)
    if getattr(e, "type", "") != "text":
        raise SketchError("Select a text to explode it")
    pieces = text_pieces(e)  # a missing font or letter: the plain message, nothing changes
    if not pieces:
        raise SketchError("The text has no letters to explode")
    linetype = e.linetype
    sketch.remove_entity(text_id)
    made = []
    for piece in pieces:
        first, last = piece.Value(piece.FirstParameter()), piece.Value(piece.LastParameter())
        if isinstance(piece.BasisCurve(), Geom2d_Line):
            entity = sketch.add_line((first.X(), first.Y()), (last.X(), last.Y()), linetype)
        else:
            curve = Geom2dConvert.CurveToBSplineCurve_s(piece)
            entity = sketch.add_bspline(
                [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)],
                [curve.Knot(i) for i in range(1, curve.NbKnots() + 1)], [curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)],
                curve.Degree(), linetype,
            )
        sketch.add_constraint("fix", [entity.id])
        made.append(entity.id)
    join_piece_ends(sketch, made)
    return made


JOIN_MM = 1e-6  # exploded pieces' ends this close are one point of the outline


def join_piece_ends(sketch, entity_ids: list[str]) -> None:
    """Join exploded or imported pieces where their ends meet: each further
    end at a point gets a badge-less point-to-point coincident to the first
    end there (14.9), so a letter's outline is one closed chain with no free
    ends (session 4d Fix C, backlog P18; an imported DXF or SVG, chunk 6
    item X3). The pieces are fixed, so the solver takes these joints as
    satisfied by construction and the pieces stay constants. The first ends
    are kept in a grid of ``JOIN_MM`` cells, so a large import joins in
    linear time; the earliest first end within ``JOIN_MM`` wins, as before."""
    from jjcad.core.sketch.entity_types import entity_spec
    from jjcad.core.sketch.regions import cell

    cells: dict[tuple[float, float], list[tuple[int, tuple[float, float], str]]] = {}
    count = 0
    for entity_id in entity_ids:
        entity = sketch.entities[entity_id]
        spec = entity_spec(entity.type)
        for role in spec.end_roles_of(entity) if spec.is_curve else ():
            ref = f"{entity_id}.{role}"
            point = sketch.point(ref)
            cx, cy = cell(point[0], JOIN_MM), cell(point[1], JOIN_MM)  # never a raise far out (item E23)
            near = [hit for i in (-1, 0, 1) for j in (-1, 0, 1) for hit in cells.get((cx + i, cy + j), ()) if math.dist(hit[1], point) <= JOIN_MM]
            if near:
                sketch.add_constraint("coincident", [min(near)[2], ref], badge=False)
            else:
                cells.setdefault((cx, cy), []).append((count, point, ref))
                count += 1


def _text_pieces_or_none(e: Text) -> list[Any]:
    """For the region split: no letters (and a log line) when they cannot be built."""
    try:
        return text_pieces(e)
    except SketchError as exc:
        log.warning("%s: %s; it bounds no profile", e.id, exc)
        return []


TEXT = EntitySpec(
    "text", "T", Text, ("corner", "opposite"), 4, _text_from,
    add_to_solver=lambda backend, e: backend.add_point_set(e.id, "text", {"corner": e.corner, "opposite": e.opposite}),
    read_from_solver=_text_out, sample=lambda e: [*e.frame(), e.frame()[0]], make_edge=_text_edge, curve2d=None,
    noun="text", role_names={"corner": "corner", "opposite": "opposite corner"}, pieces=_text_pieces_or_none,
)

CURVE_SPECS: dict[str, EntitySpec] = {s.type: s for s in (ELLIPSE, ELLIPSE_ARC, SPLINE, BSPLINE, TEXT)}


# ---------------------------------------------------------------------------- a curve drawn fine at the screen's scale (chunk 6b item F22)

FINE_TOLERANCE = 0.25  # how far a drawn chord may stand off its curve, pixels
FINE_PIXELS = 3.0  # the length of a spline's drawn pieces, pixels
FINE_CAP = 2048  # the most pieces one curve is drawn in


def _round_steps(radius_pixels: float, sweep: float) -> int:
    """The chords that keep within ``FINE_TOLERANCE`` of a round curve of this radius on screen over ``sweep``."""
    if radius_pixels <= FINE_TOLERANCE:
        return 1
    return math.ceil(abs(sweep) / (2.0 * math.acos(1.0 - FINE_TOLERANCE / radius_pixels)))


def fine_steps(entity: Entity, pixels_per_mm: float, coarse: list[tuple[float, float]] | None = None) -> int:
    """How many straight pieces draw ``entity`` as a smooth curve at this scale, at most ``FINE_CAP``; 0 for what
    has no curve to refine (a line, a point, text). A fixed polyline (a circle of 32 sides whatever its size on
    screen) looks many-sided at a close zoom (PL25's finding, decision 283). ``coarse`` is the curve's own polyline,
    for a spline's length."""
    from jjcad.core.sketch.model import Arc, Circle

    if isinstance(entity, Circle):
        steps = _round_steps(entity.radius * pixels_per_mm, 2.0 * math.pi)
    elif isinstance(entity, Arc):
        steps = _round_steps(entity.radius * pixels_per_mm, entity.end_angle - entity.start_angle)
    elif isinstance(entity, Ellipse):
        steps = _round_steps(entity.major * pixels_per_mm, 2.0 * math.pi)
    elif isinstance(entity, EllipseArc):
        steps = _round_steps(entity.major * pixels_per_mm, entity.sweep)
    elif isinstance(entity, (Spline, BSpline)):
        points = coarse if coarse is not None else splines.sample(_spline_curve(entity) if isinstance(entity, Spline) else _bspline_curve(entity), len(entity.knots))
        length = sum(math.dist(p, q) for p, q in zip(points, points[1:]))
        steps = math.ceil(length * pixels_per_mm / FINE_PIXELS)
    else:
        return 0
    return min(steps, FINE_CAP)


def fine_polyline(entity: Entity, steps: int) -> list[tuple[float, float]]:
    """``entity`` as a polyline of about ``steps`` pieces (a spline's count is rounded up to its sampler's), for the
    types ``fine_steps`` counts."""
    from jjcad.core.sketch.model import Arc, Circle

    steps = max(1, steps)
    if isinstance(entity, (Circle, Arc)):
        a0, a1 = (0.0, 2.0 * math.pi) if isinstance(entity, Circle) else (entity.start_angle, entity.end_angle)
        cx, cy = entity.center
        return [(cx + entity.radius * math.cos(a0 + (a1 - a0) * i / steps), cy + entity.radius * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    if isinstance(entity, Ellipse):
        ux, uy = math.cos(entity.angle), math.sin(entity.angle)
        out = []
        for i in range(steps + 1):
            t = 2.0 * math.pi * i / steps
            a, b = entity.major * math.cos(t), entity.minor * math.sin(t)
            out.append((entity.center[0] + a * ux - b * uy, entity.center[1] + a * uy + b * ux))
        return out
    if isinstance(entity, EllipseArc):
        return [entity.at(entity.start_param + entity.sweep * i / steps) for i in range(steps + 1)]
    if isinstance(entity, Spline):
        return splines.sample(_spline_curve(entity), math.ceil(steps / splines.SAMPLES_PER_SPAN))
    if isinstance(entity, BSpline):
        return splines.sample(_bspline_curve(entity), math.ceil(steps / splines.SAMPLES_PER_SPAN))
    raise SketchError(f"A {entity.type} has no finer polyline")
