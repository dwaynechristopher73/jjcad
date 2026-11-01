"""Copies and moves of sketch entities by a similarity map (Phase 2 chunk 5 items 6 to 8: Mirror, the patterns and
Scale; reference 6.6, 7; no Qt).

A ``Similarity`` is a uniform scale, a turn and, for a mirror, a reflection, then a shift: every point maps as
``shift + scale * R(turn) * (x, +-y)``, every direction's angle as ``turn +- angle``. ``transformed`` gives an
entity's image with a new ID (the copy Mirror and the patterns add) or the same ID (the entity Scale rewrites):

- a line's ends, a point, a circle's centre and radius map as points and lengths;
- an arc keeps counter-clockwise: under a reflection its image runs from the image of its end to the image of its
  start, so its start and end swap (``FLIPPED_ROLES``);
- an ellipse's and an elliptical arc's axis turns with the map; under a reflection an elliptical arc's parameter
  runs the other way (``t`` becomes ``-t``), so its ends swap too;
- a fit-point spline and a B-spline map pole for pole and fit point for fit point with the same knots, so the image
  is the mapped curve exactly (a B-spline is affine-invariant);
- a text's frame corners map; its height scales; under a reflection its frame turns half a turn more and Flip H
  changes, so the letters read mirrored (U37).

An entity type this module does not know (an add-on's) is refused by name.
"""

from __future__ import annotations

import dataclasses
import math
from typing import NamedTuple

from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Entity, Line, Point, SketchError, Spline, Text

TAU = 2 * math.pi
TRANSFORMABLE = ("point", "line", "circle", "arc", "ellipse", "ellipse_arc", "spline", "bspline", "text")
FLIPPED_ROLES = {"arc": {"start": "end", "end": "start"}, "ellipse_arc": {"start": "end", "end": "start"}}


class Similarity(NamedTuple):
    scale: float = 1.0
    turn: float = 0.0  # radians, counter-clockwise
    flip: bool = False  # a reflection in the x-axis before the turn (a mirror)
    shift: tuple[float, float] = (0.0, 0.0)

    def point(self, p: tuple[float, float]) -> tuple[float, float]:
        x, y = float(p[0]), -float(p[1]) if self.flip else float(p[1])
        c, s = math.cos(self.turn), math.sin(self.turn)
        return (self.shift[0] + self.scale * (c * x - s * y), self.shift[1] + self.scale * (s * x + c * y))

    def angle(self, a: float) -> float:
        return self.turn + (-a if self.flip else a)


def composed(outer: Similarity, inner: Similarity) -> Similarity:
    """The map that applies ``inner`` and then ``outer``: a reflection in ``outer`` turns ``inner``'s turn the other
    way (``F R(t) = R(-t) F``), and two reflections cancel."""
    return Similarity(outer.scale * inner.scale, outer.turn + (-inner.turn if outer.flip else inner.turn), outer.flip != inner.flip, outer.point(inner.shift))


def _about(base: Similarity, centre: tuple[float, float]) -> Similarity:
    """``base`` (no shift) applied about ``centre`` instead of the origin."""
    image = base.point(centre)
    return base._replace(shift=(centre[0] - image[0], centre[1] - image[1]))


def mirror_about(a: tuple[float, float], b: tuple[float, float]) -> Similarity:
    """The reflection in the line through ``a`` and ``b``."""
    if math.dist(a, b) < 1e-9:
        raise SketchError("The mirror line has no length")
    phi = math.atan2(b[1] - a[1], b[0] - a[0])
    return _about(Similarity(1.0, 2 * phi, True), a)


def rotation_about(centre: tuple[float, float], angle: float) -> Similarity:
    return _about(Similarity(1.0, float(angle), False), centre)


def translation(dx: float, dy: float) -> Similarity:
    return Similarity(1.0, 0.0, False, (float(dx), float(dy)))


def scaling_about(centre: tuple[float, float], factor: float) -> Similarity:
    if factor <= 0:
        raise SketchError("The scale factor must be more than zero")
    return _about(Similarity(float(factor), 0.0, False), centre)


def _wrap(a: float) -> float:
    """An angle into (-pi, pi]."""
    a = math.fmod(a, TAU)
    if a <= -math.pi:
        a += TAU
    elif a > math.pi:
        a -= TAU
    return a


def mapped_role(entity: Entity, role: str, sim: Similarity) -> str:
    """The role of the image's point that is the image of ``role`` (an arc's ends swap under a reflection)."""
    return FLIPPED_ROLES.get(entity.type, {}).get(role, role) if sim.flip else role


def transformed(entity: Entity, sim: Similarity, new_id: str | None = None) -> Entity:
    """The image of ``entity`` under ``sim``, with ``new_id`` (or the entity's own ID)."""
    eid = new_id or entity.id
    p, s = sim.point, sim.scale
    if isinstance(entity, Point):
        return dataclasses.replace(entity, id=eid, at=p(entity.at))
    if isinstance(entity, Line):
        return dataclasses.replace(entity, id=eid, start=p(entity.start), end=p(entity.end))
    if isinstance(entity, Circle):
        return dataclasses.replace(entity, id=eid, center=p(entity.center), radius=entity.radius * s)
    if isinstance(entity, Arc):
        a0, a1 = (sim.angle(entity.end_angle), sim.angle(entity.start_angle)) if sim.flip else (sim.angle(entity.start_angle), sim.angle(entity.end_angle))
        start = _wrap(a0)
        return dataclasses.replace(entity, id=eid, center=p(entity.center), radius=entity.radius * s, start_angle=start, end_angle=start + (a1 - a0))
    if isinstance(entity, Ellipse):
        return dataclasses.replace(entity, id=eid, center=p(entity.center), major=entity.major * s, minor=entity.minor * s, angle=_wrap(sim.angle(entity.angle)))
    if isinstance(entity, EllipseArc):
        t0, t1 = (-entity.end_param, -entity.start_param) if sim.flip else (entity.start_param, entity.end_param)
        start = _wrap(t0)
        return dataclasses.replace(entity, id=eid, center=p(entity.center), major=entity.major * s, minor=entity.minor * s,
                                   angle=_wrap(sim.angle(entity.angle)), start_param=start, end_param=start + (t1 - t0))
    if isinstance(entity, Spline):
        return dataclasses.replace(entity, id=eid, fit=[p(q) for q in entity.fit], poles=[p(q) for q in entity.poles],
                                   params=list(entity.params), knots=list(entity.knots), mults=list(entity.mults))
    if isinstance(entity, BSpline):
        return dataclasses.replace(entity, id=eid, poles=[p(q) for q in entity.poles], knots=list(entity.knots), mults=list(entity.mults))
    if isinstance(entity, Text):
        settings = dict(entity.settings)
        settings["height"] = float(settings.get("height", 5.0)) * s
        angle = sim.angle(float(settings.get("angle", 0.0)))
        if sim.flip:  # the frame half a turn round and the letters flipped: the text reads mirrored (U37)
            angle += math.pi
            settings["flip_h"] = not bool(settings.get("flip_h", False))
        settings["angle"] = _wrap(angle)
        return dataclasses.replace(entity, id=eid, corner=p(entity.corner), opposite=p(entity.opposite), settings=settings)
    raise SketchError(f"A {entity.type} cannot be copied or scaled")
