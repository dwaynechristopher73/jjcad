"""Split, trim and extend a sketch curve, re-attaching what can survive
(Phase 2 chunk 5 item 2; no Qt), and round a corner with a fillet (item 4,
the last section). ``Sketch.split_entity``, ``Sketch.trim_entity`` and
``Sketch.extend_entity`` call these; Break, Trim, Extend (item 3) and Fillet
(item 4) are the tools on top. The geometry is
``core.sketch.geometry2d``'s.

What survives a split (docs/PHASE2-PLAN.md, chunk 5, item 2; reference 6.2
to 6.4, 14.15):

- the pieces keep the curve's place in the entity order and are joined end
  to end by badge-less coincidents (cyclically for a closed curve); the
  first piece keeps the curve's ID when its type stays (a line, an arc, an
  elliptical arc, an open spline, a B-spline), a circle's, an ellipse's and
  a closed spline's pieces all get new IDs (an arc, an elliptical arc, an
  open spline);
- a point reference follows its point: the start to the first piece, the
  end to the last, the centre to the first, a spline's fit point to the
  piece it lies in, so a coincident at an end that still exists stays;
- Horizontal, Vertical, Parallel, Perpendicular, Collinear, Concentric, Fix,
  and Equal on a circle or an arc hold the curve's carrier and go on every
  piece (a split line's Horizontal on both halves);
- Tangent and Curvature go with the piece that keeps the shared end, else
  with the piece nearest the other curve; a point held on the curve goes to
  the piece it lies on; the ellipse's axis constraints go to the first
  piece;
- a dimension of the curve's own length or sweep goes (the length it
  measured is gone); a radius, a diameter, or a distance or an angle to a
  line goes to the first piece (the same circle or line);
- anything else on the whole curve (Midpoint, Symmetry, Equal on a line, a
  composite such as the polygon, the slot, an offset or a pattern) is
  removed.

Trim removes a piece: the dimensions on the trimmed entity are removed too
(reference 6.2), and a curve with nothing to trim to is deleted whole (6.2:
an isolated circle vanishes). Extend moves a free end of a line, an arc or an
elliptical arc along the curve as extended; a dimension of its length or
sweep is removed (it would pull the end back). Every operation returns the
IDs of the constraints and dimensions it removed, for the message that
names them (§6.2, departure 41).

Decisions 6, 10 and 11 of 2026-10-24 (STATUS.md, chunk 5, "Decisions 6 to
9" and "Decisions 10 to 12"): a trimmed or extended end is joined to the
curve it stopped at by an ordinary point-on-curve coincident, drawn with
its badge like one the user makes (the Fusion API creates constraints by
default; U42, U46), a point held on the doomed piece at a cut goes to the
piece that keeps that cut; Extend has one rule with no "who made it": an
end joined point-to-point to anything (another curve's end, a point, a
centre, the origin) and any end of a fixed curve are refused, and an end
held only by point-on-curve coincidents is extended with each of them
replaced by one to the new curve (U20's chaining, U45), returned for the
message. Which crossings count (decision 7: Trim and Break at curves as
drawn, Extend also at a line's infinite extension) is the callers' choice,
``geometry2d.CrossingCache``'s.

Chunk 6b item N28 (backlog P24; the Fusion API's ``SketchCurve.extend``: "If the extend joins a curve to another, the
two original curves are deleted and a new curve is returned", "If an arc is extended so as to become a circle, the
original arc is deleted and a new circle is returned"): an end whose extension reaches a collinear line, or an arc of
the same circle, before any crossing is merged with it into one curve, which keeps the extended curve's ID and takes
what can survive of the other's constraints and dimensions (``merge_extend``); an arc that comes round to a curve at
its own other end becomes a circle, a new entity (``close_arc``). What survives is not in Autodesk's words: Confirm
row U106.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import NamedTuple

from jjcad.core.errors import Fix, carry, coded, said, worded
from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch.model import Arc, BSpline, Circle, Constraint, Ellipse, EllipseArc, Entity, Line, Sketch, SketchError, Spline

CARRIER_TYPES = ("horizontal", "vertical", "parallel", "perpendicular", "collinear", "concentric", "fix")
FOLLOW_THE_JOINT = ("tangent", "curvature")
FIRST_PIECE = ("ellipse_major", "ellipse_minor")
FIRST_PIECE_DIMENSIONS = ("radius", "diameter", "distance", "distance_x", "distance_y", "angle")


class ModifyResult(NamedTuple):
    pieces: list[str]  # the curves that stand for the original, in its order; empty when it was deleted
    removed: list[str]  # the constraints and dimensions removed (for the message)
    replaced: tuple[str, ...] = ()  # Extend: the point-on-curve coincidents at the end, replaced by one to the new curve (decision 11)
    joined: str = ""  # Extend: the collinear line or same-circle arc the curve was merged with, now gone (chunk 6b item N28)
    closed: bool = False  # Extend: the arc became a circle, ``pieces[0]`` (N28)


def _ends(entity: Entity) -> tuple[str, str]:
    """The roles of a piece's first and last point."""
    if isinstance(entity, Spline):
        return ("p0", f"p{len(entity.fit) - 1}")
    return ("start", "end")


def _check(sketch: Sketch, entity_id: str) -> Entity:
    entity = sketch.entities.get(entity_id)
    if entity is None:
        raise coded(SketchError(f"{entity_id} is not in the sketch"), "handle.gone", ids=(entity_id,))
    if not g2.is_trimmable(entity):
        raise coded(SketchError(f"{entity_id} is not a curve that can be cut"), "sketch.pick.invalid")
    return entity


def _places(entity: Entity, points: list[tuple[float, float]]) -> list[float]:
    """The cut places along the curve as drawn, sorted, without repeats or ends."""
    lo, hi = g2.drawn_range(entity)
    tol = g2.END_TOLERANCE / g2._length_scale(entity)
    period = g2.periodic(entity)
    out: list[float] = []
    for xy in points:
        u = g2._snap_to_ends(entity, g2.parameter_on(entity, xy))
        if period is None and not (lo + tol < u < hi - tol):
            continue  # at an end or off the curve as drawn: no cut there
        if all(abs(u - v) > tol for v in out):
            out.append(u)
    return sorted(out)


def _replace(sketch: Sketch, entity_id: str, pieces: list[Entity]) -> None:
    """Put the pieces where the curve was in the entity order."""
    entities = {}
    for eid, e in sketch.entities.items():
        if eid == entity_id:
            for p in pieces:
                entities[p.id] = p
        else:
            entities[eid] = e
    sketch.entities = entities


def _gap(entity: Entity, xy: tuple[float, float]) -> float:
    """How far ``xy`` lies from the curve as drawn (its nearest point, an end included)."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    ends = min(math.dist(xy, q) for q in entity.points().values())
    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*map(float, xy)), g2._curve2d(entity))
    return min(ends, projector.LowerDistance()) if projector.NbPoints() else ends


def _nearest_piece(pieces: list[Entity], xy: tuple[float, float]) -> Entity:
    return min(pieces, key=lambda p: _gap(p, xy))


def _line_gap(line: Line, xy: tuple[float, float]) -> float:
    """How far ``xy`` lies from the line continued both ways."""
    (x0, y0), (x1, y1) = line.start, line.end
    return abs((x1 - x0) * (xy[1] - y0) - (y1 - y0) * (xy[0] - x0)) / max(line.length, 1e-12)


def _curve_through(sketch: Sketch, xy: tuple[float, float], skip: set[str], line_extensions: bool = False) -> str | None:
    """The first curve, in entity order and not in ``skip``, that passes through ``xy`` as drawn, or with
    ``line_extensions`` a line through it continued both ways (Extend's virtual intersection, decision 7)."""
    for other_id, other in sketch.entities.items():
        if other_id in skip or not g2.is_trimmable(other):
            continue
        gap = _line_gap(other, xy) if line_extensions and isinstance(other, Line) else _gap(other, xy)
        if gap <= g2.END_TOLERANCE:
            return other_id
    return None


def is_point_on_curve(sketch: Sketch, constraint: Constraint) -> bool:
    """A coincident holding a point on a curve (drawn with its badge, reference 9.2), not a point-to-point join;
    whoever made it, the user, a snap, Trim or Extend (decisions 10 and 11)."""
    return (constraint.type == "coincident" and len(constraint.refs) == 2
            and sum(sketch.is_point_ref(r) for r in constraint.refs) == 1)


def _curve_end(sketch: Sketch, ref: str) -> bool:
    """Whether ``ref`` is an end of a curve (not a centre, a point or the origin): a join to it is a corner."""
    entity_id, _sep, role = ref.partition(".")
    other = sketch.entities.get(entity_id)
    return other is not None and g2.is_trimmable(other) and role in _ends(other)


def _join(sketch: Sketch, ref: str, curve_id: str | None) -> None:
    if curve_id is not None:
        sketch.add_constraint("coincident", [ref, curve_id])  # an ordinary point-on-curve coincident, its badge shown (decision 10)


def _shared_ends(sketch: Sketch, entity: Entity) -> dict[str, set[str]]:
    """For each point of the curve, the other entities that share it, by a coincident or by position (KB A1), read
    before the split changes anything: Tangent and Curvature go with the piece that keeps it."""
    groups = sketch.joined_points()
    out: dict[str, set[str]] = {}
    for role, xy in entity.points().items():
        ref = f"{entity.id}.{role}"
        others = {sketch.entity_of(r) for r, g in groups.items() if ref in groups and g == groups[ref]}
        for other_id, other in sketch.entities.items():
            if other_id != entity.id and any(math.dist(xy, q) <= g2.END_TOLERANCE for q in other.points().values()):
                others.add(other_id)
        others.discard(entity.id)
        if others:
            out[ref] = others
    return out


def _joined_piece(sketch: Sketch, pieces: list[Entity], point_map: dict[str, str], shared: dict[str, set[str]], other: str) -> Entity:
    """The piece that keeps the end the curve shared with ``other``, else the piece nearest ``other``."""
    from jjcad.core.sketch.entity_types import spec_of

    for ref, others in shared.items():
        if other in others and ref in point_map:
            return sketch.entities[sketch.entity_of(point_map[ref])]
    near = spec_of(sketch.entities[other]).sample(sketch.entities[other]) if other in sketch.entities else []
    return min(pieces, key=lambda p: min((_gap(p, b) for b in near), default=0.0))


def split_entity(sketch: Sketch, entity_id: str, points: list[tuple[float, float]]) -> ModifyResult:
    """Split a curve at points on it (Break, reference 6.4): the module note says what survives."""
    entity = _check(sketch, entity_id)
    us = _places(entity, points)
    period = g2.periodic(entity)
    if period is None and not us:
        raise coded(SketchError(f"{entity_id} has no point between its ends to be split at"), "sketch.pick.invalid")
    if period is not None and len(us) < 2:
        raise coded(SketchError(f"A closed {g2._noun(entity)} is split at two points or more"), "sketch.pick.invalid")
    lo, hi = g2.drawn_range(entity)
    bounds = [lo, *us, hi] if period is None else [*us, us[0] + period]
    same_type = isinstance(entity, (Line, Arc, EllipseArc, BSpline)) or (isinstance(entity, Spline) and not entity.closed)
    pieces: list[Entity] = []
    for k in range(len(bounds) - 1):
        probe = g2.piece(entity, bounds[k], bounds[k + 1], "?")
        new_id = entity_id if (k == 0 and same_type) else sketch.new_id(probe.type)
        probe.id = new_id
        pieces.append(probe)
    point_map = _point_map(entity, pieces, period is not None)
    shared = _shared_ends(sketch, entity)
    _replace(sketch, entity_id, pieces)
    joints = {
        sketch.add_constraint("coincident", [f"{a.id}.{_ends(a)[1]}", f"{b.id}.{_ends(b)[0]}"], badge=False).id
        for a, b in zip(pieces, pieces[1:] + ([pieces[0]] if period is not None else []))
    }
    removed = _reattach(sketch, entity, pieces, point_map, shared, joints)
    return ModifyResult([p.id for p in pieces], removed)


def _point_map(entity: Entity, pieces: list[Entity], closed: bool) -> dict[str, str]:
    """Each point reference of the original curve -> the piece's reference that stands for it now."""
    out: dict[str, str] = {}
    first, last = pieces[0], pieces[-1]
    for role, xy in entity.points().items():
        ref = f"{entity.id}.{role}"
        if role == "center":
            out[ref] = f"{first.id}.center"
        elif role == "start" and not closed:
            out[ref] = f"{first.id}.{_ends(first)[0]}"
        elif role == "end" and not closed:
            out[ref] = f"{last.id}.{_ends(last)[1]}"
        elif isinstance(entity, Spline) and not closed and role == _ends(entity)[1]:
            # an open spline's last end by its place along it, never by position: joined to the first end it is
            # the same place, and the search below gave it the first piece's start (F17)
            out[ref] = f"{last.id}.{_ends(last)[1]}"
        elif isinstance(entity, Spline):
            for p in pieces:  # a fit point: the piece it lies in, at its place there
                j = next((j for j, q in enumerate(p.fit) if math.dist(q, xy) <= g2.END_TOLERANCE), None)
                if j is not None:
                    out[ref] = f"{p.id}.p{j}"
                    break
    return out


def _new_constraint(sketch: Sketch, like: Constraint, refs: list[str]) -> str:
    return sketch.add_constraint(like.type, refs, badge=like.badge, params=like.params).id


def _reattach(sketch: Sketch, original: Entity, pieces: list[Entity], point_map: dict[str, str], shared: dict[str, set[str]], skip: set[str]) -> list[str]:
    """Re-attach every constraint and dimension that referred to the original curve (the module note); ``skip`` are
    the new joints between the pieces. Returns the IDs removed."""
    oid = original.id
    removed: list[str] = []
    round_curve = isinstance(original, (Arc, Circle))

    def remap(ref: str) -> str:  # a point of the original -> the piece's point that stands for it; others unchanged
        return point_map.get(ref, ref) if ref != oid and sketch.entity_of(ref) == oid else ref

    def lost(refs: list[str]) -> bool:  # a point of the original that no piece stands for
        return any(r != oid and sketch.entity_of(r) == oid and r not in point_map for r in refs)

    for cid, c in list(sketch.constraints.items()):
        if cid in skip or not any(sketch.entity_of(r) == oid for r in c.refs):
            continue
        if lost(c.refs):
            pass
        elif oid not in c.refs:
            c.refs = [remap(r) for r in c.refs]
            if c.type == "pattern" and c.params.get("center"):
                # a circular pattern keeps the point it turns about in its params too: it follows the reference, or
                # the pattern names a curve that is gone (the random-order run's seed 189028, S190)
                c.params = {**c.params, "center": remap(c.params["center"])}
            continue
        elif c.type == "coincident":  # a point held on the curve: the piece it lies on
            point = remap(next(r for r in c.refs if r != oid))
            target = _nearest_piece(pieces, sketch.point(point)).id
            c.refs = [target if r == oid else remap(r) for r in c.refs]
            continue
        elif c.type in CARRIER_TYPES or (c.type == "equal" and round_curve):
            refs = [remap(r) for r in c.refs]
            c.refs = [pieces[0].id if r == oid else r for r in refs]
            for p in pieces[1:]:
                _new_constraint(sketch, c, [p.id if r == oid else r for r in refs])
            continue
        elif c.type in FOLLOW_THE_JOINT:
            other = next((sketch.entity_of(r) for r in c.refs if r != oid), "")
            target = _joined_piece(sketch, pieces, point_map, shared, other).id
            c.refs = [target if r == oid else remap(r) for r in c.refs]
            continue
        elif c.type in FIRST_PIECE and isinstance(pieces[0], EllipseArc):
            c.refs = [pieces[0].id if r == oid else remap(r) for r in c.refs]
            continue
        removed += sketch.drop_constraint(cid)  # an offset link's dimension goes with it
    for did, d in list(sketch.dimensions.items()):
        if not any(sketch.entity_of(r) == oid for r in d.refs):
            continue
        own = sorted(d.refs) == sorted([f"{oid}.start", f"{oid}.end"]) or d.type == "sweep"
        if own or lost(d.refs) or (oid in d.refs and d.type not in FIRST_PIECE_DIMENSIONS):
            del sketch.dimensions[did]
            removed.append(did)
            continue
        d.refs = [pieces[0].id if r == oid else remap(r) for r in d.refs]
    return removed


def _dimensions_on(sketch: Sketch, entity_id: str) -> list[str]:
    return [did for did, d in sketch.dimensions.items() if any(sketch.entity_of(r) == entity_id for r in d.refs)]


def trim_entity(sketch: Sketch, entity_id: str, below: tuple[float, float] | None, above: tuple[float, float] | None) -> ModifyResult:
    """Remove the piece of a curve from ``below`` to ``above`` (points on it; None: to that end of an open curve)
    (Trim, reference 6.2). With nothing to trim to the curve is deleted whole; the dimensions on it are removed."""
    entity = _check(sketch, entity_id)
    removed = _dimensions_on(sketch, entity_id)
    for did in removed:
        del sketch.dimensions[did]
    period = g2.periodic(entity)
    if period is None and below is not None and above is not None and g2.parameter_on(entity, below) > g2.parameter_on(entity, above):
        below, above = above, below
    cuts = [p for p in (below, above) if p is not None]
    interior = _places(entity, cuts)
    if (period is None and not interior) or (period is not None and len(interior) < 2):
        # nothing to trim to, or the piece runs end to end: the curve is deleted whole (reference 6.2)
        return ModifyResult([], removed + [r for r in sketch.remove_entity(entity_id) if r != entity_id])
    before = set(sketch.constraints)
    start = None if below is None else g2.point_at(entity, g2._snap_to_ends(entity, g2.parameter_on(entity, below)))
    cut_points = [g2.point_at(entity, u) for u in interior]
    stops = {k: _curve_through(sketch, xy, {entity_id}) for k, xy in enumerate(cut_points)}  # the curves it stops at (decision 6)
    result = split_entity(sketch, entity_id, cuts)
    removed += result.removed
    pieces = [sketch.entities[p] for p in result.pieces]

    def starts_at(p: Entity) -> bool:
        return start is not None and math.dist(p.points()[_ends(p)[0]], start) <= g2.END_TOLERANCE

    if period is not None or len(pieces) == 3:
        doomed = next(p for p in pieces if starts_at(p))  # the piece that runs on from ``below``
    elif below is None or not any(starts_at(p) for p in pieces[1:]):
        doomed = pieces[0]  # from the start (``below`` none, or at the start) to the one cut
    else:
        doomed = pieces[-1]  # from the one cut to the end
    kept = [p for p in pieces if p.id != doomed.id]
    ends_at_cuts = {k: next(f"{p.id}.{role}" for p in kept for role in _ends(p) if math.dist(p.points()[role], xy) <= g2.END_TOLERANCE)
                    for k, xy in enumerate(cut_points)}
    for c in sketch.constraints.values():  # a point held on the doomed piece at a cut: the piece that keeps that cut
        if c.type == "coincident" and doomed.id in c.refs:
            point = next(r for r in c.refs if r != doomed.id)
            k = next((k for k, xy in enumerate(cut_points) if math.dist(sketch.point(point), xy) <= g2.END_TOLERANCE), None)
            if k is not None:
                c.refs = [sketch.entity_of(ends_at_cuts[k]) if r == doomed.id else r for r in c.refs]
    gone = sketch.remove_entity(doomed.id)
    removed += [r for r in gone if r != doomed.id and r in before]
    for k, ref in ends_at_cuts.items():
        _join(sketch, ref, stops[k])
    return ModifyResult([p.id for p in kept], removed)


def extend_refusal(sketch: Sketch, entity_id: str, role: str) -> str:
    """Why the end ``role`` cannot be extended, in plain English, or "" (decision 11, U45): a fixed curve or end, or
    an end joined point-to-point to anything (another curve's end: a corner; a point, a centre, the origin). An end
    held only by point-on-curve coincidents, whoever made them, can be extended."""
    entity = sketch.entities[entity_id]
    noun = g2._noun(entity)
    ref = f"{entity_id}.{role}"
    if any(c.type == "fix" and c.refs in ([entity_id], [ref]) for c in sketch.constraints.values()):
        return said(f"The {noun} is fixed, so it cannot be extended", "sketch.fixed")
    joins = [c for c in sketch.constraints.values() if c.type == "coincident" and ref in c.refs and not is_point_on_curve(sketch, c)]
    if any(_curve_end(sketch, r) for c in joins for r in c.refs if r != ref):
        return said(f"That end of the {noun} meets the end of another curve; Extend moves a free end", "sketch.end.joined")
    if joins:
        return said(f"That end of the {noun} is joined to other geometry; Extend moves a free end", "sketch.end.joined")
    return ""


def _free_the_end(sketch: Sketch, entity_id: str, role: str) -> tuple[Entity, list[str], list[str]]:
    """What every Extend does first: the curve and its end checked and refused in plain words (decision 11), its own
    length or sweep dimension removed (it would pull the end back) and each point-on-curve coincident holding the end
    taken off. Returns the curve, the dimensions removed and the holds taken off."""
    entity = _check(sketch, entity_id)
    if not isinstance(entity, (Line, Arc, EllipseArc)):
        raise coded(SketchError(f"Only a line, an arc or an elliptical arc can be extended, not a {g2._noun(entity)}"), "sketch.pick.invalid")
    if role not in ("start", "end"):
        raise SketchError(f"{entity_id} has no end called {role!r}")
    ref = f"{entity_id}.{role}"
    refusal = extend_refusal(sketch, entity_id, role)
    if refusal:
        raise carry(SketchError(refusal), refusal)
    held = [c.id for c in sketch.constraints.values() if c.type == "coincident" and ref in c.refs]  # point-on-curve only, past the refusal
    removed = [did for did, d in sketch.dimensions.items()
               if sorted(d.refs) == sorted([f"{entity_id}.start", f"{entity_id}.end"]) or (d.type == "sweep" and d.refs == [entity_id])]
    for did in removed:
        del sketch.dimensions[did]
    for cid in held:  # each point-on-curve hold, the user's, Trim's or Extend's: replaced by one to the new curve
        del sketch.constraints[cid]
    return entity, removed, held


def extend_entity(sketch: Sketch, entity_id: str, role: str, point: tuple[float, float]) -> ModifyResult:
    """Move the end ``role`` of a line, an arc or an elliptical arc to ``point`` along the curve as extended (Extend,
    reference 6.3) and join it to the curve it reaches there (decision 6). A dimension of its length or sweep is
    removed; a fixed curve and a point-to-point join are refused, and each point-on-curve coincident holding the end
    is replaced by the new join and returned as ``replaced`` (decision 11)."""
    entity, removed, held = _free_the_end(sketch, entity_id, role)
    if isinstance(entity, Arc) and math.dist(point, entity.points()["start" if role == "end" else "end"]) <= g2.END_TOLERANCE:
        raise SketchError("An arc extended to its own other end becomes a circle: carry the plan out with apply_extend")
    g2.extended_to(entity, role, point)
    _join(sketch, f"{entity_id}.{role}", _curve_through(sketch, point, {entity_id}, line_extensions=True))
    return ModifyResult([entity_id], removed, tuple(held))


def extend_to_corner(sketch: Sketch, id1: str, id2: str) -> ModifyResult:
    """Two lines that stop short of where they cross go on to that corner and are joined there (Extend with ``to``,
    item E6b: the fix offered when Fillet refuses two lines that do not meet). A line that reaches the corner already
    stays as it is; each end that moves is checked and freed as Extend checks and frees it (a fixed line, a joined end,
    its own length dimension). ``pieces`` lists the lines moved, ``removed`` their dimensions removed and ``replaced``
    the holds taken off their moved ends (decision 11). The moved end is joined to the other line: end to end where the
    corner is that line's own end, else on it."""
    if id1 == id2:
        raise coded(SketchError("Pick two different lines to extend to their corner"), "sketch.pick.invalid")
    lines = [sketch.entities.get(i) for i in (id1, id2)]
    if not all(isinstance(line, Line) for line in lines):
        raise coded(SketchError("Extend to a corner takes two lines"), "sketch.pick.invalid")
    a, c = lines[0].start, lines[0].end  # type: ignore[union-attr]
    b, d = lines[1].start, lines[1].end  # type: ignore[union-attr]
    (ux, uy), (vx, vy) = (c[0] - a[0], c[1] - a[1]), (d[0] - b[0], d[1] - b[1])
    cross = ux * vy - uy * vx
    if abs(cross) <= 1e-12 * max(1.0, math.hypot(ux, uy) * math.hypot(vx, vy)):
        raise coded(SketchError("The lines are parallel, so they have no corner to extend to"), "sketch.pick.invalid")
    t = ((b[0] - a[0]) * vy - (b[1] - a[1]) * vx) / cross
    corner = (a[0] + t * ux, a[1] + t * uy)
    moved: list[tuple[str, str]] = []
    removed: list[str] = []
    held: list[str] = []
    for line in lines:
        start, end = line.start, line.end  # type: ignore[union-attr]
        dx, dy = end[0] - start[0], end[1] - start[1]
        u = ((corner[0] - start[0]) * dx + (corner[1] - start[1]) * dy) / (dx * dx + dy * dy)
        reach = g2.END_TOLERANCE / math.hypot(dx, dy)
        if -reach <= u <= 1.0 + reach:
            continue  # the corner lies on the line as drawn
        role = "end" if u > 1.0 else "start"
        entity, gone, taken = _free_the_end(sketch, line.id, role)  # type: ignore[union-attr]
        g2.extended_to(entity, role, corner)
        moved.append((entity.id, role))
        removed += gone
        held += taken
    if not moved:
        raise coded(SketchError("The lines already meet"), "sketch.pick.invalid")
    if len(moved) == 2:
        sketch.add_constraint("coincident", [f"{moved[0][0]}.{moved[0][1]}", f"{moved[1][0]}.{moved[1][1]}"], badge=False)
    else:
        eid, role = moved[0]
        stayed = next(line for line in lines if line.id != eid)  # type: ignore[union-attr]
        at_end = next((r for r in ("start", "end") if math.dist(getattr(stayed, r), corner) <= g2.END_TOLERANCE), None)
        if at_end is not None:  # the corner is the other line's own end: the two ends joined, as when both move
            sketch.add_constraint("coincident", [f"{eid}.{role}", f"{stayed.id}.{at_end}"], badge=False)  # type: ignore[union-attr]
        else:
            _join(sketch, f"{eid}.{role}", stayed.id)  # type: ignore[union-attr]
    return ModifyResult([eid for eid, _role in moved], removed, tuple(held))


MERGE_TYPES = ("horizontal", "vertical", "parallel", "perpendicular", "collinear", "concentric")  # held by the carrier both curves share
CIRCLE_TYPES = ("coincident", "tangent", "concentric", "equal")  # what an arc's constraint on the whole curve means on a circle too


def _is_fixed(sketch: Sketch, entity_id: str) -> bool:
    return any(c.type == "fix" and any(sketch.entity_of(r) == entity_id for r in c.refs) for c in sketch.constraints.values())


def _same_exists(sketch: Sketch, own_id: str, kind: str, refs: list[str], dimension: bool = False) -> bool:
    """Whether another constraint (or dimension) of the same type on the same references is in the sketch already."""
    items = sketch.dimensions if dimension else sketch.constraints
    return any(i != own_id and item.type == kind and sorted(item.refs) == sorted(refs) for i, item in items.items())


def merge_refusal(sketch: Sketch, entity_id: str, other_id: str) -> str:
    """Why the curve cannot be merged with the one its extension reaches, in plain English, or "": a fixed curve is
    not deleted by an Extend (decisions 11 and 14's rule for a fixed curve)."""
    if _is_fixed(sketch, other_id):
        noun = g2._noun(sketch.entities[other_id])
        return said(f"The {noun} it would join is fixed, so the two cannot be made one {noun}", "sketch.fixed")
    return ""


def merge_extend(sketch: Sketch, entity_id: str, role: str, other_id: str) -> ModifyResult:
    """Extend the end ``role`` to join ``other_id``, a collinear line or an arc of the same circle ahead of it: one
    curve from this curve's other end to the other's far end, under this curve's ID; the other is deleted (chunk 6b
    item N28). Of what the other carried: a reference to its far end goes to this curve's moved end; Horizontal,
    Vertical, Parallel, Perpendicular, Collinear, Concentric, an arc's Equal, a point held on it and a dimension to
    it as a line or of its radius go to this curve, unless this curve has the same already; a point joined to its
    near end, now inside the curve, is held on the curve; a Tangent or Curvature at its far end stays. Everything
    else on it is removed and returned for the message, with any dimension to the end that moves. Two arcs that
    close the circle become a circle. The other curve must be the one ``geometry2d.join_ahead`` finds."""
    entity = _check(sketch, entity_id)
    other = _check(sketch, other_id)
    if type(other) is not type(entity) or not isinstance(entity, (Line, Arc)):
        raise coded(SketchError(f"A {g2._noun(entity)} cannot be merged with a {g2._noun(other)}"), "sketch.pick.invalid")
    refusal = merge_refusal(sketch, entity_id, other_id)
    if refusal:
        raise carry(SketchError(refusal), refusal)
    if role not in ("start", "end"):
        raise SketchError(f"{entity_id} has no end called {role!r}")
    ahead = g2.join_ahead(sketch, entity, role)
    if ahead is None or ahead[1].other != other_id:
        raise coded(SketchError(f"The {g2._noun(other)} does not lie ahead of that end of the {g2._noun(entity)}, on its line or circle, so the two cannot be made one"), "sketch.pick.invalid")
    far_xy = ahead[1].point  # its far end by its place along the extension, never by the straight-line distance (N28's review)
    far_role, near_role = sorted(("start", "end"), key=lambda r: math.dist(other.points()[r], far_xy))
    entity, removed, held = _free_the_end(sketch, entity_id, role)
    end = f"{entity_id}.{role}"
    for did, d in list(sketch.dimensions.items()):  # a dimension to the end that moves would pull the one curve back: removed and named
        if end in d.refs:
            del sketch.dimensions[did]
            removed.append(did)
    shared = _shared_ends(sketch, other)
    closes = isinstance(entity, Arc) and math.dist(far_xy, entity.points()["start" if role == "end" else "end"]) <= g2.END_TOLERANCE
    if not closes:
        g2.extended_to(entity, role, far_xy)
    removed += _absorb(sketch, entity, role, other, near_role, far_role, shared)
    removed += [r for r in sketch.remove_entity(other_id) if r != other_id]
    if closes and isinstance(entity, Arc):
        circle_id, gone = _to_circle(sketch, entity)
        return ModifyResult([circle_id], removed + gone, tuple(held), other_id, True)
    return ModifyResult([entity_id], removed, tuple(held), other_id)


def _absorb(sketch: Sketch, entity: Entity, role: str, other: Entity, near_role: str, far_role: str, shared: dict[str, set[str]]) -> list[str]:
    """Move to ``entity`` what survives of the constraints and dimensions on ``other`` (``merge_extend`` says what);
    returns the IDs removed for the message. A constraint this curve has already, or one that would tie the curve to
    itself (Collinear between the two lines), goes without a word: the merged curve satisfies it by being one curve."""
    aid, bid = entity.id, other.id
    near, far, end = f"{bid}.{near_role}", f"{bid}.{far_role}", f"{aid}.{role}"
    moved = {far: end, f"{bid}.center": f"{aid}.center"}
    removed: list[str] = []
    for cid, c in list(sketch.constraints.items()):
        if cid not in sketch.constraints or not any(sketch.entity_of(r) == bid for r in c.refs):
            continue
        refs: list[str] | None = None
        if near in c.refs:
            others = [r for r in c.refs if r != near]
            if c.type == "coincident" and len(others) == 1 and sketch.is_point_ref(others[0]) and sketch.entity_of(others[0]) not in (aid, bid):
                refs = [others[0], aid]  # the point that met the near end stays on the merged curve
        elif bid in c.refs:
            partner = next((sketch.entity_of(r) for r in c.refs if r != bid), "")
            keeps = (c.type == "coincident" or c.type in MERGE_TYPES or (c.type == "equal" and isinstance(other, Arc))
                     or (c.type in FOLLOW_THE_JOINT and partner in shared.get(far, set())))
            if keeps:
                refs = [aid if r == bid else moved.get(r, r) for r in c.refs]
        else:
            refs = [moved.get(r, r) for r in c.refs]
        if refs is not None and any(sketch.entity_of(r) == bid for r in refs):
            refs = None  # still naming the curve that goes
        along = (c.type in ("horizontal", "vertical") and isinstance(entity, Line) and len(c.refs) == 2 and len(set(c.refs)) == 2
                 and all(r not in (aid, bid) and sketch.entity_of(r) in (aid, bid) for r in c.refs))
        if along:
            refs = [aid]  # between two points of the one line: the line itself is horizontal or vertical (the review's round 2)
        both = any(sketch.entity_of(r) == aid for r in c.refs)  # it named the two curves that are now one
        # a tie of the curve to itself: it named both curves and now names the one curve whole (Collinear, Parallel, a
        # point of the curve held on the curve); a constraint between two of its points is not one
        tie = refs is not None and not along and both and aid in refs and all(sketch.entity_of(r) == aid for r in refs)
        quiet = refs is not None and (tie or _same_exists(sketch, cid, c.type, refs))
        if refs is not None and not quiet and len(set(refs)) < len(refs):
            refs = None  # one point named twice (a Symmetry of the two centres): it means nothing now, removed and named
        if refs is None or quiet:
            gone = sketch.drop_constraint(cid)
            removed += gone[1:] if quiet else gone
        else:
            c.refs = refs
    for did, d in list(sketch.dimensions.items()):
        if did not in sketch.dimensions or not any(sketch.entity_of(r) == bid for r in d.refs):
            continue
        refs = [aid if r == bid else moved.get(r, r) for r in d.refs]
        own = sorted(d.refs) == sorted([near, far]) or d.type == "sweep"
        whole = bid in d.refs and d.type not in FIRST_PIECE_DIMENSIONS
        if own or whole or near in d.refs or len(set(refs)) < len(refs) or _same_exists(sketch, did, d.type, refs, dimension=True):
            del sketch.dimensions[did]
            removed.append(did)
        else:
            d.refs = refs
    return removed


def close_arc(sketch: Sketch, entity_id: str, role: str) -> ModifyResult:
    """Extend the end ``role`` of an arc all the way round to its own other end: the arc is deleted and a circle
    takes its place (chunk 6b item N28; the Fusion API's words). ``_to_circle`` says what the circle keeps."""
    entity, removed, held = _free_the_end(sketch, entity_id, role)
    if not isinstance(entity, Arc):
        raise coded(SketchError(f"Only an arc becomes a circle, not a {g2._noun(entity)}"), "sketch.pick.invalid")
    circle_id, gone = _to_circle(sketch, entity)
    return ModifyResult([circle_id], removed + gone, tuple(held), "", True)


def _to_circle(sketch: Sketch, arc: Arc) -> tuple[str, list[str]]:
    """Put a circle (a new ID: the type changes, as a split circle's arcs get new IDs) where the arc was. It keeps
    the arc's centre and what named the whole arc where that means the same on a circle: a point held on it,
    Tangent, Concentric, Equal, its radius or diameter and a distance to it; a point that was joined to one of the
    arc's ends is held on the circle. The rest (the sweep, anything else at the ends, a composite) is removed and
    returned."""
    aid = arc.id
    circle = Circle(sketch.new_id("circle"), arc.linetype, center=arc.center, radius=arc.radius)
    _replace(sketch, aid, [circle])
    moved = {aid: circle.id, f"{aid}.center": f"{circle.id}.center"}
    removed: list[str] = []
    for cid, c in list(sketch.constraints.items()):
        if cid not in sketch.constraints or not any(sketch.entity_of(r) == aid for r in c.refs):
            continue
        ends = [r for r in c.refs if sketch.entity_of(r) == aid and r not in moved]
        refs: list[str] | None = None
        if ends:
            others = [r for r in c.refs if r not in ends]
            if c.type == "coincident" and len(ends) == 1 and len(others) == 1 and sketch.entity_of(others[0]) != aid and others[0] != circle.id and _is_point(sketch, others[0], aid):
                refs = [others[0], circle.id]
        elif aid not in c.refs or c.type in CIRCLE_TYPES:
            refs = [moved.get(r, r) for r in c.refs]
        if refs is None:
            removed += sketch.drop_constraint(cid)
        elif len(set(refs)) < len(refs) or _same_exists(sketch, cid, c.type, refs):
            removed += sketch.drop_constraint(cid)[1:]
        else:
            c.refs = refs
    for did, d in list(sketch.dimensions.items()):
        if did not in sketch.dimensions or not any(sketch.entity_of(r) == aid for r in d.refs):
            continue
        ends = [r for r in d.refs if sketch.entity_of(r) == aid and r not in moved]
        if ends or d.type == "sweep" or (aid in d.refs and d.type not in FIRST_PIECE_DIMENSIONS):
            del sketch.dimensions[did]
            removed.append(did)
        else:
            d.refs = [moved.get(r, r) for r in d.refs]
    return circle.id, removed


def _is_point(sketch: Sketch, ref: str, gone_id: str) -> bool:
    """``Sketch.is_point_ref`` for a reference to an entity other than the arc just taken out of the sketch."""
    return sketch.entity_of(ref) != gone_id and sketch.is_point_ref(ref)


def apply_extend(sketch: Sketch, plan: "ExtendPlan") -> ModifyResult:
    """Carry out a plan made on this sketch (``plan_extend``): the end moved to the crossing and joined there, the
    curve merged with the one it joins, or the arc made a circle (chunk 6b item N28)."""
    if plan.refusal or plan.target is None:
        raise coded(SketchError(plan.refusal or "Nothing to extend to"), "sketch.pick.invalid")
    if plan.target.kind == "merge":
        return merge_extend(sketch, plan.entity_id, plan.role, plan.target.other)
    if plan.target.kind == "close":
        return close_arc(sketch, plan.entity_id, plan.role)
    return extend_entity(sketch, plan.entity_id, plan.role, plan.target.point)


# -- what the tools would do at the cursor (chunk 5 item 3): the hover preview and the click share these ----------


class TrimPlan(NamedTuple):
    """The piece Trim removes for a cursor on a curve (reference 6.2)."""

    entity_id: str
    below: tuple[float, float] | None  # the cut points bounding the piece (None: it runs to that end)
    above: tuple[float, float] | None
    span: tuple[float, float]  # the piece's parameters along the curve (``geometry2d.parameter_on``), for the highlight
    whole: bool  # nothing crosses the curve: it is deleted whole (an isolated circle vanishes)
    refusal: str  # non-empty: it cannot be trimmed, in plain English


def plan_trim(sketch: Sketch, cache: g2.CrossingCache, entity_id: str, point: tuple[float, float]) -> TrimPlan:
    """The piece of ``entity_id`` from ``point`` to the nearest cuts either side, where other curves are drawn
    (decision 7); the whole curve with no cut; refused when the curve meets others only at its ends (6.2)."""
    entity = sketch.entities[entity_id]
    lo, hi = g2.drawn_range(entity)
    period = g2.periodic(entity)
    cuts = cache.cuts(entity_id)
    if not cuts:
        return TrimPlan(entity_id, None, None, (lo, hi), True, "")
    tol = g2.END_TOLERANCE / g2._length_scale(entity)
    if period is None and not any(lo + tol < c.u < hi - tol for c in cuts):
        return TrimPlan(entity_id, None, None, (lo, hi), False,
                        f"The {g2._noun(entity)} meets other curves only at its ends, so there is nothing to trim")
    u, below, above = cache.nearest(entity_id, point)
    if period is not None:
        if len({round(c.u / tol) for c in cuts}) < 2:  # one place: the piece would run all the way round
            return TrimPlan(entity_id, None, None, (lo, hi), True, "")
        end = above.u if above.u > below.u else above.u + period
        return TrimPlan(entity_id, below.point, above.point, (below.u, end), False, "")
    u0 = below.u if below is not None and below.u > lo + tol else lo
    u1 = above.u if above is not None and above.u < hi - tol else hi
    return TrimPlan(entity_id, below.point if u0 > lo else None, above.point if u1 < hi else None, (u0, u1), False, "")


def apply_trim(sketch: Sketch, plan: TrimPlan) -> ModifyResult:
    """Carry out a plan made on this sketch (``plan_trim``)."""
    if plan.refusal:
        raise coded(SketchError(plan.refusal), "sketch.pick.invalid")
    if plan.whole:
        return trim_entity(sketch, plan.entity_id, None, None)
    return trim_entity(sketch, plan.entity_id, plan.below, plan.above)


class ExtendPlan(NamedTuple):
    """Where Extend takes the end of a curve nearest the cursor (reference 6.3)."""

    entity_id: str
    role: str  # "start" or "end"
    target: g2.Crossing | None  # the crossing it reaches; None: nothing to reach
    refusal: str  # non-empty: it cannot be extended, in plain English


def plan_extend(sketch: Sketch, cache: g2.CrossingCache, entity_id: str, point: tuple[float, float]) -> ExtendPlan:
    """The end of ``entity_id`` nearer ``point`` and the nearest crossing its extension reaches (decision 7)."""
    entity = sketch.entities[entity_id]
    noun = g2._noun(entity)
    if not isinstance(entity, (Line, Arc, EllipseArc)):
        return ExtendPlan(entity_id, "", None, f"Only a line, an arc or an elliptical arc can be extended, not a {noun}")
    ends = entity.points()
    role = min(("start", "end"), key=lambda r: math.dist(ends[r], point))
    refusal = extend_refusal(sketch, entity_id, role)
    if refusal:
        return ExtendPlan(entity_id, role, None, refusal)
    target = cache.extension(entity_id, role)
    if target is None:
        return ExtendPlan(entity_id, role, None, f"The {noun}'s extension meets no other curve, so there is nothing to extend to")
    if target.kind == "merge":
        refusal = merge_refusal(sketch, entity_id, target.other)
        if refusal:
            return ExtendPlan(entity_id, role, None, refusal)
    return ExtendPlan(entity_id, role, target, "")


def extension_piece(entity: Entity, plan: ExtendPlan) -> Entity:
    """The curve Extend would add (the preview's highlight): from the end to the target along the curve as extended."""
    if plan.target is None:
        raise coded(SketchError(plan.refusal or "Nothing to extend to"), "sketch.pick.invalid")
    if isinstance(entity, Line):
        return Line("?", entity.linetype, start=entity.points()[plan.role], end=plan.target.point)
    _lo, sweep = g2.drawn_range(entity)
    span = (sweep, plan.target.u) if plan.role == "end" else (plan.target.u, g2.TAU)
    return g2.piece(entity, *span, "?")


def break_points(sketch: Sketch, cache: g2.CrossingCache, entity_id: str) -> list[tuple[float, float]]:
    """Where Break splits a curve (reference 6.4): its cuts with other curves as drawn, not at its ends (decision 7),
    nor where another curve only touches it and runs on (X14); a curve that ends there, tangent or not, meets it as at
    any junction and is a cut (X14's review)."""
    entity = sketch.entities[entity_id]
    lo, hi = g2.drawn_range(entity)
    tol = g2.END_TOLERANCE / g2._length_scale(entity)
    closed = g2.periodic(entity) is not None
    out: list[tuple[float, float]] = []
    for c in cache.cuts(entity_id):
        if c.touch and all(math.dist(p, c.point) > g2.END_TOLERANCE for p in g2.end_points(sketch.entities[c.other])):
            continue
        if (closed or lo + tol < c.u < hi - tol) and all(math.dist(c.point, q) > g2.END_TOLERANCE for q in out):
            out.append(c.point)
    return out


# -- the fillet (chunk 5 item 4; reference 6.1, 14.2; spike H; decision 4; departure 44; U19, U35) -----------------
#
# The rounding arc's geometry is ``geometry2d.fillet`` (spike H's method). What the corner becomes, the way spike H
# measured it clean (nothing redundant, nothing moves on the solve):
#
# - each picked curve is cut back to its touch point on the corner's side, the side the arc heads for as it leaves
#   the touch point, wherever the curve was clicked (X13): a line, an arc or an
#   elliptical arc keeps its ID and has that end moved, so a dimension on the line survives and the shortened line
#   obeys it (decision 4 of 2026-10-24, Jeff Strater of Autodesk: "If you dimension to the line itself, instead, the
#   dimension should survive") and a dimension to the moved end stays attached to it (departure 44); a line whose
#   touch point lies beyond that end is lengthened to it, unless the other curve is a line too (two lines that do not
#   meet are refused, decision 177); a spline or a B-spline is split at the touch point and the
#   far piece removed; a circle or an ellipse stays whole and the arc's end is held on it;
# - the coincidents the corner had at the moved ends go (they would pull the ends back together);
# - the arc (counter-clockwise, the short way between the touch points), a coincident at each joint (point to
#   point, so without a badge, 14.9; a point held on a closed curve is point-on-curve and shows its badge as every
#   such coincident does, decision 10), two Tangent constraints (by angle via point at the shared point, KB A1) and
#   a radius dimension with the typed or dragged value.
#
# Refused in plain English before anything changes: a corner point picked instead of two curves (U19), two parallel
# lines (U19), a line through a full circle ("trim it first", 6.1), a radius that does not fit, and a fixed curve
# (decision 14 of 2026-10-24, U51: one rule with Extend's decision 11; the hover takes the same rule). An exploded
# letter's B-spline is accepted: measured with its Fix removed and a line crossing it (decision 14), the fillet is
# tangent to both within 4.4e-16 mm and solves clean with nothing redundant (tests/unit/sketch/test_fillet.py).

INITIAL_SHARE = 0.2  # the first radius offered: this share of the smaller curve (6.1: "proportional to the smaller curve")
VERTEX_REFUSAL = "Fillet rounds the corner between two curves: click each of the two curves, not the corner point"
_NO_FIT = ("No fillet of radius", "The fillet does not fit")  # the refusals a smaller radius may cure


class FilletPlan(NamedTuple):
    """The fillet two picks would make at a radius: what the preview draws and the click makes (reference 6.1)."""

    arc: Arc | None  # the rounding arc, not in the sketch; None when refused
    radius: float
    refusal: str  # non-empty: it cannot be made, in plain English


class FilletResult(NamedTuple):
    arc_id: str
    dimension_id: str
    removed: list[str]  # the coincidents the corner had at the moved ends, and what a split spline's far piece took
    remeasured: list[tuple[str, str]]  # (dimension, curve): a curve's own length or sweep, now of the shortened curve (decision 4)


def curve_size(entity: Entity) -> float:
    """A curve's length (a closed curve's radius or semi-minor axis): what the first radius is in proportion to."""
    if isinstance(entity, Line):
        return entity.length
    if isinstance(entity, Arc):
        return entity.radius * abs(entity.sweep)
    if isinstance(entity, Circle):
        return entity.radius
    if isinstance(entity, Ellipse):
        return entity.minor
    from jjcad.core.sketch.entity_types import spec_of

    points = spec_of(entity).sample(entity)
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def fillet_pick_refusal(sketch: Sketch, item: str) -> str:
    """Why ``item`` cannot be one of Fillet's two picks, in plain English (a corner point, U19; a centre, a point,
    text; a fixed curve, decision 14, U51), or "" for a curve."""
    if item not in sketch.entities:
        owner = sketch.entities.get(sketch.entity_of(item))
        if owner is not None and g2.is_trimmable(owner) and item.partition(".")[2] in _ends(owner):
            return said(VERTEX_REFUSAL, "sketch.pick.invalid")
        return said("Pick two curves to round the corner between them", "sketch.pick.invalid")
    if not g2.is_trimmable(sketch.entities[item]):
        return said(f"A {g2._noun(sketch.entities[item])} cannot be filleted; pick two curves", "sketch.pick.invalid")
    if any(c.type == "fix" and c.refs == [item] for c in sketch.constraints.values()):  # decision 14, U51
        return said(f"The {g2._noun(sketch.entities[item])} is fixed, so it cannot be filleted", "sketch.fixed")
    return ""


def _fillet_curves(sketch: Sketch, id1: str, id2: str) -> tuple[Entity, Entity]:
    """The two picked curves, or a plain refusal: a corner point (U19), a centre or a point, text, the same curve twice."""
    for item in (id1, id2):
        refusal = fillet_pick_refusal(sketch, item)
        if refusal:
            raise carry(SketchError(refusal), refusal)
    if id1 == id2:
        raise coded(SketchError("Pick two different curves to round the corner between them"), "sketch.pick.invalid")
    return sketch.entities[id1], sketch.entities[id2]


def _leaving(found: g2.Fillet, first: bool) -> tuple[float, float]:
    """The way the fillet arc leaves its touch point on the first (or second) curve for the other: into the corner it
    cuts off (the arc runs counter-clockwise from ``touch1`` to ``touch2`` unless ``_arc_through`` swaps them)."""
    _start, _end, swapped = _arc_through(found.center, found.touch1, found.touch2)
    touch = found.touch1 if first else found.touch2
    ccw = (found.center[1] - touch[1], touch[0] - found.center[0])
    return ccw if swapped != first else (-ccw[0], -ccw[1])


def _cut_role(entity: Entity, touch: tuple[float, float], leaving: tuple[float, float], fits: bool, other: Entity, name: Callable[[], str]) -> str:
    """Which end of ``entity`` goes to the touch point: the one the arc heads for as it leaves the touch point
    (``leaving``), the corner's, wherever the curve was clicked (X13; a spline's too, which is split there, X13's
    review). "" for a closed curve, which stays whole. Raises when the fillet does not fit on the curve: past the end
    it keeps (a fillet beyond the far end rounds no corner), on a curve that is not a line either way, or short of a
    line's moved end when the other curve is a line too (two lines that do not meet are never lengthened, decision
    177); a line short of any other curve is lengthened to its touch point (spike H). ``name`` gives the curve's name
    for that refusal, asked only then."""
    noun = g2._noun(entity)
    if g2.periodic(entity) is not None:
        return ""
    if not fits and not isinstance(entity, Line):
        raise coded(SketchError(f"The fillet does not fit on the {noun}; try a smaller radius"), "sketch.fillet.no_fit")
    if not isinstance(entity, (Line, Arc, EllipseArc, Spline, BSpline)):
        raise coded(SketchError(f"A {noun} cannot be filleted"), "sketch.pick.invalid")
    u = g2.parameter_on(entity, touch)
    ahead, behind = g2.point_at(entity, u + 1e-6), g2.point_at(entity, u - 1e-6)
    role = "end" if (ahead[0] - behind[0]) * leaving[0] + (ahead[1] - behind[1]) * leaving[1] > 0 else "start"
    if fits:
        return role
    if ("end" if u > 1.0 else "start") != role:
        raise coded(SketchError(f"The fillet does not fit on the {noun}: it would reach past its far end"), "sketch.fillet.no_fit")
    if isinstance(other, Line):
        near = "end" if u > 1.0 else "start"  # the end the fillet would touch beyond, the one Extend takes to the corner
        corner = Fix("sketch.extend", {"curve": entity.id, "end": near, "to": other.id}, "extend both lines to their corner")
        words = f"The lines do not meet: the fillet would touch {name()} beyond its near end, and Fillet does not lengthen a line"
        raise coded(SketchError(words), "sketch.fillet.apart", ids=(entity.id, other.id), fixes=(corner,))
    return role


def _cut_roles(sketch: Sketch, found: g2.Fillet, e1: Entity, e2: Entity) -> tuple[str, str]:
    """Both curves' ``_cut_role``, each named as the message names it (in pick order, as "the second line"), the
    name made only for a refusal (the hover and the radius grip plan a fillet many times)."""
    from jjcad.core.sketch.describe import describe_entities

    picked = [e1.id, e2.id]
    role1 = _cut_role(e1, found.touch1, _leaving(found, True), found.fits1, e2, lambda: describe_entities(sketch, [e1.id], picked))
    role2 = _cut_role(e2, found.touch2, _leaving(found, False), found.fits2, e1, lambda: describe_entities(sketch, [e2.id], picked))
    return role1, role2


def _arc_through(center: tuple[float, float], t1, t2) -> tuple[float, float, bool]:
    """The start and end angles of the short counter-clockwise arc between the touch points, and whether it runs from
    ``t2`` to ``t1``."""
    a1 = math.atan2(t1[1] - center[1], t1[0] - center[0])
    a2 = math.atan2(t2[1] - center[1], t2[0] - center[0])
    sweep = (a2 - a1) % g2.TAU
    if sweep <= math.pi:
        return a1, a1 + sweep, False
    return a2, a2 + (g2.TAU - sweep), True


def plan_fillet(sketch: Sketch, id1: str, pick1: tuple[float, float], id2: str, pick2: tuple[float, float], radius: float) -> FilletPlan:
    """The fillet of ``radius`` between the picked curves near the picks, or the refusal; the sketch is not changed."""
    try:
        e1, e2 = _fillet_curves(sketch, id1, id2)
        found = g2.fillet(e1, pick1, e2, pick2, radius)
        _cut_roles(sketch, found, e1, e2)
    except SketchError as exc:
        return FilletPlan(None, radius, worded(exc))  # its words with its code and its fix (item E6b)
    start, end, _swapped = _arc_through(found.center, found.touch1, found.touch2)
    linetype = e1.linetype if e1.linetype == e2.linetype else "normal"
    return FilletPlan(Arc("?", linetype, center=found.center, radius=radius, start_angle=start, end_angle=end), radius, "")


def first_fillet(sketch: Sketch, id1: str, pick1: tuple[float, float], id2: str, pick2: tuple[float, float]) -> FilletPlan:
    """The fillet a pair is offered first: a radius in proportion to the smaller curve (6.1), halved while it does
    not fit (at most six times)."""
    e1, e2 = sketch.entities.get(id1), sketch.entities.get(id2)
    radius = INITIAL_SHARE * min(curve_size(e1), curve_size(e2)) if e1 is not None and e2 is not None and g2.is_trimmable(e1) and g2.is_trimmable(e2) else 1.0
    plan = plan_fillet(sketch, id1, pick1, id2, pick2, radius)
    for _ in range(6):
        if plan.arc is not None or not plan.refusal.startswith(_NO_FIT):
            break
        radius /= 2
        plan = plan_fillet(sketch, id1, pick1, id2, pick2, radius)
    return plan


def arc_middle(arc: Arc) -> tuple[float, float]:
    """The point half way along an arc: where Fillet's radius handle sits."""
    a = (arc.start_angle + arc.end_angle) / 2
    return (arc.center[0] + arc.radius * math.cos(a), arc.center[1] + arc.radius * math.sin(a))


def radius_toward(sketch: Sketch, id1: str, pick1, id2: str, pick2, radius: float, point: tuple[float, float]) -> float:
    """The radius whose arc's middle lies nearest ``point``, from ``radius``: the radius handle's drag. Newton steps
    on the arc's middle, which moves smoothly with the radius (along the bisector for two lines); a step to a
    radius that does not fit is halved, and the last radius that fits is kept."""
    plan = plan_fillet(sketch, id1, pick1, id2, pick2, radius)
    if plan.arc is None:
        return radius
    for _ in range(8):
        middle = arc_middle(plan.arc)
        h = max(radius * 1e-5, 1e-7)
        ahead = plan_fillet(sketch, id1, pick1, id2, pick2, radius + h)
        if ahead.arc is None:
            break
        m2 = arc_middle(ahead.arc)
        d = ((m2[0] - middle[0]) / h, (m2[1] - middle[1]) / h)
        dd = d[0] * d[0] + d[1] * d[1]
        if dd < 1e-18:
            break
        step = ((point[0] - middle[0]) * d[0] + (point[1] - middle[1]) * d[1]) / dd
        for _half in range(8):
            trial = radius + step
            nxt = plan_fillet(sketch, id1, pick1, id2, pick2, trial) if trial > 0 else FilletPlan(None, trial, "no")
            if nxt.arc is not None:
                break
            step /= 2
        else:
            break
        radius, plan = trial, nxt
        if abs(step) < 1e-9:
            break
    return radius


def _cut_back(sketch: Sketch, entity: Entity, touch: tuple[float, float], role: str) -> tuple[str, list[str]]:
    """Cut ``entity`` back to ``touch`` by the plan's ``role``: the point reference the arc joins (the curve's ID for
    a closed curve, which stays whole) and what was removed. A spline is split at the touch point and the piece
    holding the end that stays is kept."""
    if role == "":
        return entity.id, []
    if isinstance(entity, (Spline, BSpline)):
        lo, hi = g2.drawn_range(entity)
        stays = g2.point_at(entity, lo if role == "end" else hi)
        result = sketch.split_entity(entity.id, [touch])
        pieces = [sketch.entities[p] for p in result.pieces]
        kept = _nearest_piece(pieces, stays)
        far = next(p for p in pieces if p.id != kept.id)
        removed = result.removed + [r for r in sketch.remove_entity(far.id) if r != far.id]
        end = next(r for r in _ends(kept) if math.dist(kept.points()[r], touch) <= g2.END_TOLERANCE)
        return f"{kept.id}.{end}", removed
    if isinstance(entity, Line):
        entity.set_point(role, *touch)
    else:
        u = g2.parameter_on(entity, touch)
        if isinstance(entity, Arc):  # the arc keeps its way round (X12)
            if role == "start":
                entity.start_angle = g2.angle_at(entity, u)
            else:
                entity.end_angle = g2.angle_at(entity, u)
        elif role == "start":
            entity.start_param += u
        else:
            entity.end_param = entity.start_param + u
    return f"{entity.id}.{role}", []


def fillet_entities(sketch: Sketch, id1: str, pick1: tuple[float, float], id2: str, pick2: tuple[float, float], radius: float,
                    allocate=None, expr: str = "", text_gap: float = 0.0) -> FilletResult:
    """Round the corner between two curves near the picks with an arc of ``radius`` (the section note). ``allocate``
    gives the radius dimension its document-wide d-number (chunk 3), asked only once nothing is refused; its text
    sits ``text_gap`` millimetres beyond the arc's middle, outside the fillet."""
    e1, e2 = _fillet_curves(sketch, id1, id2)
    found = g2.fillet(e1, pick1, e2, pick2, radius)  # refuses parallel lines, a line through a full circle, no fit
    role1, role2 = _cut_roles(sketch, found, e1, e2)
    joint1, removed1 = _cut_back(sketch, e1, found.touch1, role1)
    joint2, removed2 = _cut_back(sketch, e2, found.touch2, role2)
    removed = removed1 + removed2
    moved = {j for j in (joint1, joint2) if j not in sketch.entities}
    moved_curves = {sketch.entity_of(j) for j in moved}
    for cid, c in list(sketch.constraints.items()):  # the corner's coincidents at the moved ends would pull them back
        held = c.type == "coincident" and any(r in moved for r in c.refs)
        # so would a Symmetry on the whole cut curve (Mirror's, which holds both its ends; decision 78, U76), and a point
        # Symmetric on a moved end, which the solve kept by turning the cut line (a fillet never turns it; decision 88)
        held = held or (c.type == "symmetric" and any(r in moved_curves or r in moved for r in c.refs[:2]))
        if held:
            del sketch.constraints[cid]
            removed.append(cid)
    start, end, swapped = _arc_through(found.center, found.touch1, found.touch2)
    linetype = e1.linetype if e1.linetype == e2.linetype else "normal"
    arc = sketch.add_arc(found.center, radius, start, end, linetype)
    for arc_end, joint in (("start", joint2 if swapped else joint1), ("end", joint1 if swapped else joint2)):
        refs = [f"{arc.id}.{arc_end}", joint]
        sketch.add_constraint("coincident", refs, badge=not all(sketch.is_point_ref(r) for r in refs))
    curves = [sketch.entity_of(joint1), sketch.entity_of(joint2)]
    for curve in curves:
        sketch.add_constraint("tangent", [curve, arc.id])
    dimension = sketch.add_dimension("radius", [arc.id], radius, expr=expr, dimension_id=allocate() if allocate is not None else None)
    middle = arc_middle(arc)
    out = ((middle[0] - arc.center[0]) / radius, (middle[1] - arc.center[1]) / radius)
    dimension.text_offset = (out[0] * (radius + text_gap), out[1] * (radius + text_gap))
    remeasured = [(did, curve) for did, d in sketch.dimensions.items() for curve in curves
                  if sorted(d.refs) == sorted([f"{curve}.start", f"{curve}.end"]) or (d.type == "sweep" and d.refs == [curve])]
    return FilletResult(arc.id, dimension.id, removed, remeasured)
