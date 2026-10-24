"""Split, trim and extend a sketch curve, re-attaching what can survive
(Phase 2 chunk 5 item 2; no Qt). ``Sketch.split_entity``,
``Sketch.trim_entity`` and ``Sketch.extend_entity`` call these; Break, Trim
and Extend (item 3) are the tools on top. The geometry is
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
"""

from __future__ import annotations

import math
from typing import NamedTuple

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch.model import Arc, BSpline, Circle, Constraint, EllipseArc, Entity, Line, Sketch, SketchError, Spline

CARRIER_TYPES = ("horizontal", "vertical", "parallel", "perpendicular", "collinear", "concentric", "fix")
FOLLOW_THE_JOINT = ("tangent", "curvature")
FIRST_PIECE = ("ellipse_major", "ellipse_minor")
FIRST_PIECE_DIMENSIONS = ("radius", "diameter", "distance", "distance_x", "distance_y", "angle")


class ModifyResult(NamedTuple):
    pieces: list[str]  # the curves that stand for the original, in its order; empty when it was deleted
    removed: list[str]  # the constraints and dimensions removed (for the message)


def _ends(entity: Entity) -> tuple[str, str]:
    """The roles of a piece's first and last point."""
    if isinstance(entity, Spline):
        return ("p0", f"p{len(entity.fit) - 1}")
    return ("start", "end")


def _check(sketch: Sketch, entity_id: str) -> Entity:
    entity = sketch.entities.get(entity_id)
    if entity is None:
        raise SketchError(f"{entity_id} is not in the sketch")
    if not g2.is_trimmable(entity):
        raise SketchError(f"{entity_id} is not a curve that can be cut")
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
        raise SketchError(f"{entity_id} has no point between its ends to be split at")
    if period is not None and len(us) < 2:
        raise SketchError(f"A closed {g2._noun(entity)} is split at two points or more")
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
        del sketch.constraints[cid]
        removed.append(cid)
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
    gone = sketch.remove_entity(doomed.id)
    removed += [r for r in gone if r != doomed.id and r in before]
    return ModifyResult([p.id for p in pieces if p.id != doomed.id], removed)


def extend_entity(sketch: Sketch, entity_id: str, role: str, point: tuple[float, float]) -> ModifyResult:
    """Move the free end ``role`` of a line, an arc or an elliptical arc to ``point`` along the curve as extended
    (Extend, reference 6.3). A dimension of its length or sweep is removed; a joined end or a fixed curve is refused."""
    entity = _check(sketch, entity_id)
    if not isinstance(entity, (Line, Arc, EllipseArc)):
        raise SketchError(f"Only a line, an arc or an elliptical arc can be extended, not a {g2._noun(entity)}")
    if role not in ("start", "end"):
        raise SketchError(f"{entity_id} has no end called {role!r}")
    ref = f"{entity_id}.{role}"
    if any(c.type == "fix" and c.refs in ([entity_id], [ref]) for c in sketch.constraints.values()):
        raise SketchError(f"The {g2._noun(entity)} is fixed, so it cannot be extended")
    if any(c.type == "coincident" and ref in c.refs for c in sketch.constraints.values()):
        raise SketchError(f"That end of the {g2._noun(entity)} is joined to other geometry; Extend moves a free end")
    removed = [did for did, d in sketch.dimensions.items()
               if sorted(d.refs) == sorted([f"{entity_id}.start", f"{entity_id}.end"]) or (d.type == "sweep" and d.refs == [entity_id])]
    for did in removed:
        del sketch.dimensions[did]
    g2.extended_to(entity, role, point)
    return ModifyResult([entity_id], removed)
