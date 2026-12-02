"""Which way round a sketch is, and a dimension edit that keeps it (Phase 2.5 item E10).

A value change solves from the geometry as it stands, and a solve may land on the sketch's mirror solution: a
triangle whose side goes back to its old length came back mirrored with no message (the audit's flip hunt, a.6:
seven of 1,386 accepted edits flipped although the same edit in 16 steps kept every side). ``signature`` reads the
signed measures that say which way round the sketch is, each scaled to the sketch's size: the turn at each joint,
each arc's turn and its centre's side of its chord, a point's or a line's side of the line (or a circle's edge) it
is dimensioned from, a tangent circle's side, each point's side of a symmetry axis and each closed loop's signed
area; and since the review's round 1 a point held by distances from two others (its side of the line through them)
and a curve's end held on a circle (its side of the line from the curve's other end to the centre). A measure within
``ZERO`` of nought has no side.

``changing`` names the driving dimensions whose value the geometry does not hold yet (the edit), with the value it
holds; ``follow`` solves the edit again in steps from those values to the new ones, each seeded from the last
(``solve.solve_sketch(keep_sides=True)`` runs it where the direct solve changed a side). A side the steps take
through nought is the edit's own (an angle opened past 180 degrees, a sweep past a half turn); one that jumps from
one step to the next is a flip, and the steps are halved round it until they are fine enough to tell the two
apart: a flip still moves the geometry by a share of its size, a crossing by almost nothing.
"""

from __future__ import annotations

import copy
import math
from typing import Callable

from jjcad.core.sketch.dimensions import SETTING_DIMENSIONS, measure, raw_angle
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Arc, Circle, Dimension, Line, Point, Sketch, SketchError
from jjcad.core.sketch.passes import walked

ZERO = 1e-6  # a scaled measure this close to nought has no side (a point on its line, a flat corner)
FIRST_STEP = 1.0 / 16  # the audit's 16 steps
FINEST_STEP = 1.0 / 8192  # where a side that still changes is judged: a crossing moves almost nothing in a step this short
JUMP = 0.01  # a share of the sketch's size: a step this short that moves a point further than this flipped it
MOST_SOLVES = 400  # a stepped edit that has not reached its value in this many solves is refused
FLIP_WORDS = "the new value would flip the sketch over"


def _sign(value: float) -> int:
    return 0 if abs(value) <= ZERO else (1 if value > 0 else -1)


def size_of(sketch: Sketch) -> float:
    """The diagonal of the box round every point the sketch's entities own (the scale its measures are read in)."""
    xs: list[float] = []
    ys: list[float] = []
    for entity in sketch.entities.values():
        for x, y in entity.points().values():
            xs.append(x)
            ys.append(y)
        if isinstance(entity, (Circle, Arc)):
            xs += [entity.center[0] - entity.radius, entity.center[0] + entity.radius]
            ys += [entity.center[1] - entity.radius, entity.center[1] + entity.radius]
    if not xs:
        return 1.0
    return max(math.hypot(max(xs) - min(xs), max(ys) - min(ys)), 1e-9)


def _ends(sketch: Sketch, entity_id: str) -> tuple[str, str] | None:
    """A curve's two end roles, or None for a point, a closed curve or one with another count of ends."""
    entity = sketch.entities.get(entity_id)
    if entity is None:
        return None
    spec = spec_of(entity)
    if not spec.is_curve:
        return None
    roles = spec.end_roles_of(entity)
    return (roles[0], roles[1]) if len(roles) == 2 else None


class _Curves:
    """Each curve's end roles and its points' places, read once for one signature (8,000 imported segments: each
    place read through ``Sketch.point`` rebuilt the entity's dictionary of points every time)."""

    def __init__(self, sketch: Sketch) -> None:
        self.sketch = sketch
        self._ends: dict[str, tuple[str, str] | None] = {}
        self._places: dict[str, dict[str, tuple[float, float]]] = {}

    def ends(self, entity_id: str) -> tuple[str, str] | None:
        if entity_id not in self._ends:
            self._ends[entity_id] = _ends(self.sketch, entity_id)
        return self._ends[entity_id]

    def at(self, entity_id: str, role: str) -> tuple[float, float]:
        places = self._places.get(entity_id)
        if places is None:
            places = self._places[entity_id] = self.sketch.entities[entity_id].points()
        return places[role]

    def far(self, entity_id: str, role: str) -> str:
        """The curve's other end's role."""
        ends = self.ends(entity_id)
        assert ends is not None
        return ends[1] if role == ends[0] else ends[0]


def _side(point: tuple[float, float], start: tuple[float, float], end: tuple[float, float], size: float) -> float | None:
    """The point's signed distance from the line through ``start`` and ``end``, left positive, over ``size``."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if length <= ZERO * size:
        return None
    return (dx * (point[1] - start[1]) - dy * (point[0] - start[0])) / length / size


def _round(sketch: Sketch, ref: str) -> tuple[tuple[float, float], float] | None:
    entity = sketch.entities.get(ref)
    return (entity.center, entity.radius) if isinstance(entity, (Circle, Arc)) else None


def _line(sketch: Sketch, ref: str) -> tuple[tuple[float, float], tuple[float, float]] | None:
    entity = sketch.entities.get(ref)
    return (entity.start, entity.end) if isinstance(entity, Line) else None


def _points_of(sketch: Sketch, ref: str) -> list[tuple[str, tuple[float, float]]]:
    """A point reference's place, or every point an entity owns, each with its reference."""
    if sketch.is_point_ref(ref):
        return [(ref, sketch.point(ref))]
    entity = sketch.entities.get(ref)
    if entity is None:
        return []
    return [(f"{ref}.{role}" if role else ref, at) for role, at in entity.points().items()]


def _turns(joined: dict[str, int], curves: _Curves, out: dict[str, float]) -> dict[int, list[str]]:
    """The turn at each joint (two curve ends joined by a coincident): the sine of the angle from the first curve's way
    into the joint to the second's way out, each way read from the curve's far end. Returns the joints' curve ends."""
    groups: dict[int, list[str]] = {}
    walked("_turns", len(joined))
    for ref, group in joined.items():
        entity_id, _sep, role = ref.partition(".")
        ends = curves.ends(entity_id)
        if ends is not None and role in ends:
            groups.setdefault(group, []).append(ref)
    for refs in groups.values():
        for i, a in enumerate(refs):
            for b in refs[i + 1 :]:
                ea, ra = a.split(".", 1)
                eb, rb = b.split(".", 1)
                if ea == eb:
                    continue
                joint = curves.at(ea, ra)
                p, q = curves.at(ea, curves.far(ea, ra)), curves.at(eb, curves.far(eb, rb))
                ux, uy, vx, vy = joint[0] - p[0], joint[1] - p[1], q[0] - joint[0], q[1] - joint[1]
                lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
                if lu > 0.0 and lv > 0.0:
                    out[f"turn:{a}~{b}"] = (ux * vy - uy * vx) / (lu * lv)
    return groups


def _arcs(sketch: Sketch, size: float, out: dict[str, float]) -> None:
    """Each arc's turn (its sweep's sign) and its centre's side of its chord (which of the two arcs on that chord)."""
    for entity in sketch.entities.values():
        sweep = getattr(entity, "sweep", None)
        if isinstance(sweep, float):
            out[f"sweep:{entity.id}"] = sweep
        if isinstance(entity, Arc):
            side = _side(entity.center, entity.start, entity.end, size)
            if side is not None:
                out[f"bulge:{entity.id}"] = side


def _dimension_sides(sketch: Sketch, dimension: Dimension, size: float, out: dict[str, float]) -> None:
    """A distance's sides: a point's or a line's side of the line it is measured from, a point's, a line's or a circle's
    side of the circle's edge it is measured to, a circle's centre's side of the line."""
    if dimension.type != "distance" or len(dimension.refs) != 2:
        return
    a, b = dimension.refs
    for first, second in ((a, b), (b, a)):
        line = _line(sketch, second)
        if line is not None and sketch.is_point_ref(first):
            side = _side(sketch.point(first), *line, size)
            if side is not None:
                out[f"side:{dimension.id}"] = side
            return
    line_a, line_b = _line(sketch, a), _line(sketch, b)
    if line_a is not None and line_b is not None:
        side = _side(line_b[0], *line_a, size)  # measured from the second line's start to the first
        if side is not None:
            out[f"side:{dimension.id}"] = side
        return
    round_a, round_b = _round(sketch, a), _round(sketch, b)
    for first, other in ((a, round_b), (b, round_a)):
        if other is None:
            continue
        line = _line(sketch, first)
        if sketch.is_point_ref(first):
            out[f"edge:{dimension.id}"] = (math.dist(sketch.point(first), other[0]) - other[1]) / size
            return
        if line is not None:
            side = _side(other[0], *line, size)
            if side is not None:
                out[f"side:{dimension.id}"] = side
                out[f"edge:{dimension.id}"] = (abs(side) * size - other[1]) / size
            return
    if round_a is not None and round_b is not None:
        out[f"edge:{dimension.id}"] = (math.dist(round_a[0], round_b[0]) - round_a[1] - round_b[1]) / size


def _tangent_sides(sketch: Sketch, size: float, out: dict[str, float]) -> None:
    """A tangent circle's side: its centre's side of the line, or inside or outside the other circle."""
    for constraint in sketch.constraints.values():
        if constraint.type != "tangent" or len(constraint.refs) != 2:
            continue
        a, b = constraint.refs
        round_a, round_b = _round(sketch, a), _round(sketch, b)
        for line_ref, round_ in ((a, round_b), (b, round_a)):
            line = _line(sketch, line_ref)
            if line is not None and round_ is not None:
                side = _side(round_[0], *line, size)
                if side is not None:
                    out[f"tangent:{constraint.id}"] = side
                break
        else:
            if round_a is not None and round_b is not None:
                out[f"tangent:{constraint.id}"] = (math.dist(round_a[0], round_b[0]) - max(round_a[1], round_b[1])) / size


def _symmetry_sides(sketch: Sketch, size: float, out: dict[str, float]) -> None:
    """Each point's side of a symmetry line (a Symmetric about a line, a Mirror's copies)."""
    for constraint in sketch.constraints.values():
        if constraint.type != "symmetric" or len(constraint.refs) != 3:
            continue
        axis = _line(sketch, constraint.refs[2])
        if axis is None:
            continue
        for ref in constraint.refs[:2]:
            for name, at in _points_of(sketch, ref):
                side = _side(at, *axis, size)
                if side is not None:
                    out[f"symmetric:{constraint.id}:{name}"] = side


def _edge_area(sketch: Sketch, curves: _Curves, entity_id: str, forward: bool) -> float:
    """Twice the area a curve sweeps about the origin walked from its first end to its second (or back): exact for a
    line and an arc, the chord for any other curve."""
    entity = sketch.entities[entity_id]
    if isinstance(entity, Arc):
        (cx, cy), r, a0, a1 = entity.center, entity.radius, entity.start_angle, entity.end_angle
        twice = r * r * (a1 - a0) + r * (cx * (math.sin(a1) - math.sin(a0)) - cy * (math.cos(a1) - math.cos(a0)))
    else:
        ends = curves.ends(entity_id)
        assert ends is not None
        (x0, y0), (x1, y1) = curves.at(entity_id, ends[0]), curves.at(entity_id, ends[1])
        twice = x0 * y1 - x1 * y0
    return twice if forward else -twice


def _loops(sketch: Sketch, curves: _Curves, groups: dict[int, list[str]], size: float, out: dict[str, float]) -> None:
    """Each closed loop's signed area: curves joined end to end, every joint holding two ends, walked from the first
    curve's first end."""
    at: dict[str, int] = {ref: group for group, refs in groups.items() for ref in refs}
    seen: set[str] = set()
    for entity_id in sketch.entities:
        ends = curves.ends(entity_id)
        if entity_id in seen or ends is None:
            continue
        first, last = f"{entity_id}.{ends[0]}", f"{entity_id}.{ends[1]}"
        if first not in at or last not in at or at[first] == at[last]:
            continue
        walk, twice, current, group = {entity_id}, _edge_area(sketch, curves, entity_id, True), entity_id, at[last]
        closed = False
        while len(groups[group]) == 2:
            nxt = next((ref for ref in groups[group] if ref.split(".", 1)[0] != current), None)
            if nxt is None:
                break
            eid, role = nxt.split(".", 1)
            if eid == entity_id:
                closed = True
                break
            ends_n = curves.ends(eid)
            assert ends_n is not None  # a joint holds curve ends only (_turns)
            far = f"{eid}.{curves.far(eid, role)}"
            if eid in walk or far not in at:
                break
            twice += _edge_area(sketch, curves, eid, role == ends_n[0])
            walk.add(eid)
            current, group = eid, at[far]
        seen |= walk
        if closed and len(walk) >= 2:
            out[f"loop:{entity_id}"] = twice / 2.0 / (size * size)


def _held_by_distances(sketch: Sketch, joined: dict[str, int], size: float, out: dict[str, float]) -> None:
    """A point held by distances from two other points (joined points one point): its side of the line through the
    first two (a triangle's apex dimensioned from both ends of its base has a place each side of it; the review's
    round 1)."""
    partners: dict[str, list[str]] = {}
    first: dict[str, str] = {}

    def key(ref: str) -> str:
        return f"#{joined[ref]}" if ref in joined else ref

    for dimension in sketch.dimensions.values():
        if dimension.type != "distance" or len(dimension.refs) != 2 or not all(sketch.is_point_ref(r) for r in dimension.refs):
            continue
        a, b = dimension.refs
        for here, there in ((a, b), (b, a)):
            first.setdefault(key(here), here)
            known = partners.setdefault(key(here), [])
            if key(there) != key(here) and key(there) not in {key(r) for r in known}:
                known.append(there)
    for k, refs in partners.items():
        if len(refs) >= 2:
            side = _side(sketch.point(first[k]), sketch.point(refs[0]), sketch.point(refs[1]), size)
            if side is not None:
                out[f"between:{first[k]}"] = side


def _ends_on_circles(sketch: Sketch, curves: _Curves, size: float, out: dict[str, float]) -> None:
    """A curve's end held on a circle or an arc: its side of the line from the curve's other end to the centre (a line
    from a fixed point meets a circle in two places, one each side of that line; the review's round 1)."""
    for constraint in sketch.constraints.values():
        if constraint.type != "coincident" or len(constraint.refs) != 2:
            continue
        for ref, other in (constraint.refs, constraint.refs[::-1]):
            round_ = _round(sketch, other)
            entity_id, _sep, role = ref.partition(".")
            if round_ is None or not role:
                continue
            ends = curves.ends(entity_id)
            if ends is None or role not in ends:
                continue
            side = _side(curves.at(entity_id, role), curves.at(entity_id, curves.far(entity_id, role)), round_[0], size)
            if side is not None:
                out[f"on:{constraint.id}"] = side


def signature(sketch: Sketch) -> dict[str, float]:
    """The sketch's signed measures, each scaled to its size (see the module); their signs say which way round it is."""
    size = size_of(sketch)
    out: dict[str, float] = {}
    walked("signature", len(sketch.entities))
    curves = _Curves(sketch)
    joined = sketch.joined_points()
    groups = _turns(joined, curves, out)
    _arcs(sketch, size, out)
    for dimension in sketch.dimensions.values():
        _dimension_sides(sketch, dimension, size, out)  # reads only references it has checked: it raises nothing
    _tangent_sides(sketch, size, out)
    _symmetry_sides(sketch, size, out)
    _held_by_distances(sketch, joined, size, out)
    _ends_on_circles(sketch, curves, size, out)
    _loops(sketch, curves, groups, size, out)
    return out


def sides(measures: dict[str, float]) -> dict[str, int]:
    """The measures' signs, nought for a measure with no side."""
    return {key: _sign(value) for key, value in measures.items()}


def turned(before: dict[str, int], after: dict[str, float]) -> list[str]:
    """The measures whose side ``before`` had and ``after`` changed: none held at nought, none gone."""
    return [key for key, side in before.items() if side and key in after and _sign(after[key]) not in (0, side)]


# -- the edit ------------------------------------------------------------------------------------------------------


def _held_value(sketch: Sketch, dimension: Dimension, target: float) -> float | None:
    """The value the geometry gives ``dimension`` now, on the target's own scale (an angle as the one of its turns
    nearest the value typed, so an angle at 0 a hair below its line reads 0, not 360, and 350 to 10 steps through 0);
    None when it cannot be read."""
    try:
        if dimension.type != "angle":
            return measure(sketch, dimension)
        first, second = dimension.refs
        raw = raw_angle(sketch, first, second)
    except (SketchError, ValueError):
        return None
    sign = -1.0 if dimension.quadrant % 2 else 1.0
    flip = 180.0 if dimension.quadrant >= 2 else 0.0
    held = math.fmod(sign * (raw - flip), 360.0) % 360.0
    return min((held - 360.0, held, held + 360.0), key=lambda value: abs(value - target))


def changing(sketch: Sketch) -> dict[str, tuple[float, float]]:
    """The driving dimensions whose value the geometry does not hold: id -> (the value it holds, the value set)."""
    out: dict[str, tuple[float, float]] = {}
    for dimension in sketch.dimensions.values():
        if dimension.driven or dimension.type in SETTING_DIMENSIONS:
            continue
        target = float(dimension.value)
        held = _held_value(sketch, dimension, target)
        if held is not None and abs(held - target) > 1e-7 * max(1.0, abs(target)):
            out[dimension.id] = (held, target)
    return out


_PLAIN = (Point, Line, Circle, Arc)  # entities whose fields are all immutable: a shallow copy keeps them


def _copies(entities: dict) -> dict:
    """The entities copied: a point, a line, a circle or an arc shallow (their fields are never changed in place), any
    other deep (a text's settings, a spline's lists). 8,000 imported lines: 38 ms deep, about a third of it so."""
    return {key: copy.copy(e) if type(e) in _PLAIN else copy.deepcopy(e) for key, e in entities.items()}


Kept = tuple[dict, dict]  # the entities, and each offset link's params (its distance follows the solver)


def snapshot(sketch: Sketch) -> Kept:
    """What a solve writes, kept to put back: the entities and each offset link's params (``seat`` and
    ``after_solve`` write the link's distance; the review's note on round 1)."""
    links = {cid: copy.deepcopy(c.params) for cid, c in sketch.constraints.items() if c.type == "offset"}
    return _copies(sketch.entities), links


def put_back(sketch: Sketch, kept: Kept) -> None:
    """The sketch as ``snapshot`` kept it (fresh copies, so the kept one can be put back again)."""
    entities, links = kept
    sketch.entities.clear()
    sketch.entities.update(_copies(entities))
    for cid, params in links.items():
        sketch.constraints[cid].params = copy.deepcopy(params)


def _moved(state: Kept, sketch: Sketch) -> float:
    """The furthest any point moved from ``state`` (what a step started from) to the sketch now."""
    most = 0.0
    for entity_id, entity in sketch.entities.items():
        old = state[0][entity_id]  # a step makes no entity
        before = old.points()
        for role, at in entity.points().items():
            if role in before:
                most = max(most, math.dist(at, before[role]))
        if isinstance(entity, (Circle, Arc)) and isinstance(old, (Circle, Arc)):
            most = max(most, abs(entity.radius - old.radius))
    return most


def follow(sketch: Sketch, values: dict[str, tuple[float, float]], start: dict[str, int], step: Callable[[Sketch], bool], size: float) -> bool:
    """Solve the edit in steps from each dimension's held value to its new one, each step seeded from the last (the
    sketch holds the start and is left at the last step taken). A step that changes a side the last step had is
    halved until it is ``FINEST_STEP`` long; there it is the edit's own crossing when it moved no point further than
    ``JUMP`` of the sketch's size, else a flip. True when the steps reached the new values keeping every side but the
    edit's own crossings; False when they cannot (a step that will not solve that fine, a flip, ``MOST_SOLVES``)."""
    dimensions = [sketch.dimensions[dimension_id] for dimension_id in values]
    held = dict(start)
    state = snapshot(sketch)
    t, dt, solves = 0.0, FIRST_STEP, 0
    try:
        while t < 1.0:
            if solves >= MOST_SOLVES:
                return False
            t1 = min(1.0, t + dt)
            for dimension in dimensions:
                old, new = values[dimension.id]
                dimension.value = new if t1 >= 1.0 else old + (new - old) * t1
            put_back(sketch, state)
            solves += 1
            solved = step(sketch)
            now = signature(sketch) if solved else {}
            jumped = turned(held, now) if solved else []
            if solved and (not jumped or (dt <= FINEST_STEP and _moved(state, sketch) <= JUMP * size)):
                held.update((key, side) for key, side in sides(now).items() if side)
                state = snapshot(sketch)
                t, dt = t1, min(FIRST_STEP, dt * 2.0)
                continue
            if dt <= FINEST_STEP:
                return False
            dt /= 2.0
        return True
    finally:
        for dimension in dimensions:
            dimension.value = values[dimension.id][1]
