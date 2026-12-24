"""What is wrong inside a sketch, in plain words, and the sketch's reach (Phase 2.5 item E25; decisions 358 and 365).

``problems(sketch)``, which ``Sketch.check()`` returns, lists in plain sentences what the sketch holds that no edit
should leave (option 1 of ``docs/research/core-assertions.md``); an empty list says nothing is wrong:

- a reference that names nothing: a constraint's or a dimension's member, a pattern's direction line or centre;
- an id numbered past its counter (``next_ids`` holds the highest number given for each prefix, so a new item could
  be given the id again), or one id given to two items;
- a number that is not finite;
- a constraint or a dimension with the wrong count of members for its kind (the solver's own counts:
  ``jjcad/solver/planegcs_backend.py``'s ``_c_*`` builders);
- a spline whose knots, multiplicities, control points, degree and fit points do not fit one another
  (``splines.misfit``), and an arc of more than ``MOST_TURNS`` turns: a damaged file's, which the solver and the split
  cannot be handed (item E29);
- a place or a size past the sketch's reach, ``REACH_MM`` from its origin (decision 365).

``past_reach(sketch)`` is the last rule alone, which the solve asks before and after it solves (``solve_sketch``), so
a command that would make such a place or size is refused before anything changes, with the code ``sketch.reach``.
The reach is the number system's: the model's least length is 1e-7 mm (``DEGENERATE_LENGTH``), which a double tells
apart up to 1e8 mm (its spacing there 1.5e-8 mm) and no longer at 1e9 mm (1.2e-7 mm). It reads the sketch only.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

from jjcad.core.sketch import splines
from jjcad.core.sketch.model import DIMENSION_TYPES, MOST_TURNS, TURN, Arc, BSpline, Line, Sketch, SketchError, Spline, has_point
from jjcad.core.sketch.passes import walked

log = logging.getLogger(__name__)

REACH_MM = 1e8  # decision 365: no place or size in a sketch past 100 km from its origin
REACH = "sketch.reach"
REACH_WORDS = "past the 100 km (1e8 mm) from its origin a sketch holds"
_ID = re.compile(r"^([A-Za-z]+)(\d+)$")
LENGTH_DIMENSIONS = ("distance", "distance_x", "distance_y", "text_height")
RADIUS_DIMENSIONS = ("radius",)
# How many members each kind takes (the solver's builders; a horizontal or a vertical takes a line or two points)
CONSTRAINT_COUNTS: dict[str, tuple[int, ...]] = {
    "coincident": (2,), "horizontal": (1, 2), "vertical": (1, 2), "fix": (1,), "parallel": (2,), "perpendicular": (2,),
    "equal": (2,), "tangent": (2,), "curvature": (2,), "concentric": (2,), "midpoint": (2,), "collinear": (2,),
    "symmetric": (3,), "ellipse_major": (2,), "ellipse_minor": (2,), "slot_arc": (5,),
}  # fmt: skip
DIMENSION_COUNTS: dict[str, tuple[int, ...]] = {
    "distance": (2,), "distance_x": (2,), "distance_y": (2,), "angle": (2,), "radius": (1,), "diameter": (1,), "sweep": (1,), "text_height": (1,),
}  # fmt: skip


def reach_words(far: list[str]) -> str:
    """``past_reach``'s sentences as one: the first place named, the rest counted."""
    more = f" (and {len(far) - 1} more past it)" if len(far) > 1 else ""
    return f"{far[0][:-1]}{more}." if far else ""


def reach_failures(document: Any) -> dict[int, tuple[str, str]]:
    """The sketches of ``document`` that hold a place or a size past the reach, as a save would hold them: the feature
    (its identity, which a rename keeps) -> its name and the words. A built sketch answers by its last solve's report; a
    sketch with no built result (suppressed, or waiting on a missing add-on's feature) is judged by its stored values
    (item E25's review round 2, blocker 1). A value of a sketch that does not read is the open's to refuse, not this."""
    out: dict[int, tuple[str, str]] = {}
    for feature in document.features:
        if feature.type_name != "Sketch" or not hasattr(feature, "sketch"):
            continue
        result = document.sketches.get(feature.name)
        report = getattr(result, "report", None)
        if report is not None:
            words = str(getattr(report, "reach", "") or "")
        else:
            try:
                words = reach_words(past_reach(Sketch.from_params(feature.params)))
            except Exception:  # noqa: BLE001 - whatever a malformed value raises: what it holds is the open's to refuse
                log.warning("%s was not read while its reach was judged; the open refuses it", feature.name, exc_info=True)
                words = ""
        if words:
            out[id(feature)] = (feature.name, words)
    return out


def refuse_past_reach(sketch: Sketch, name: str, kind: str) -> None:
    """File > Open of a drawing (``kind`` DXF or SVG, the file ``name``) whose sketch would hold a place or a size past
    the reach opens nothing (item E25's review, blocker 2): refused with ``sketch.reach``, the first place named, and
    Insert at a nearer place offered."""
    from jjcad.core.errors import coded

    far = past_reach(sketch)
    if far:
        raise coded(SketchError(f"{name} was not opened: {far[0]} Insert it into a sketch with Insert {kind} at a nearer place or at a smaller scale."), REACH)


def refusal_code(words: object, default: str) -> str:
    """The code a refused sketch edit is given: ``sketch.reach`` when the words are the reach's (the solve refused the
    edit for a place or a size past it, or the step that moved a sketch past it was taken back), ``design.check`` when
    the switch's, else ``default``, the caller's own."""
    code = getattr(words, "code", None)
    return code if code in (REACH, "design.check") else default


def _a(kind: str) -> str:
    return f"an {kind}" if kind[:1] in "aeiou" else f"a {kind}"


def _n(count: int, word: str, plural: str = "") -> str:
    return f"{count} {word if count == 1 else plural or word + 's'}"


def _mm(value: float) -> str:
    return f"{value:,.0f} mm" if value < 1e15 else f"{value:.3g} mm"


def _numbers(value: Any):
    """Every number in a saved value, nested lists and mappings included (a flag is not a number)."""
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _numbers(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _numbers(v)


SHOWN_DIGITS = 40  # of a number quoted in a sentence: a damaged file's integer can run to any length


def _unfit(number: Any) -> str:
    """"" for a number a design can hold; else what it is, in words: a number that is not finite, or a whole number
    past any a float holds (a damaged file's integer of hundreds of digits, on which ``math.isfinite`` raises: the
    nightly fuzz of 2026-12-18, where it crashed the open's check)."""
    try:
        return "" if math.isfinite(number) else "a number that is not finite"
    except OverflowError:
        return "a whole number too large for any design"


def not_finite(what: str, values: dict[str, Any]) -> list[str]:
    """A sentence for each of ``values`` (by its key) that holds a number no design can hold: one that is not finite,
    or a whole number too large for a float. The number is quoted by its first ``SHOWN_DIGITS`` characters."""
    out = []
    for key, value in values.items():
        bad, wrong = next(((n, wrong) for n in _numbers(value) if (wrong := _unfit(n))), (None, ""))
        if wrong:
            shown = repr(bad)
            if len(shown) > SHOWN_DIGITS:
                shown = f"{shown[:SHOWN_DIGITS]}..., {len(shown.lstrip('-'))} digits"
            out.append(f"{what} holds {wrong} in its {key.replace('_', ' ')} ({shown}).")
    return out


def damaged_curve(entity: Any) -> list[str]:
    """A sentence for a spline whose numbers make no curve, or an arc wound past any a drag leaves (item E29)."""
    if isinstance(entity, (Spline, BSpline)):
        through = {"params": entity.params, "fit": len(entity.fit)} if isinstance(entity, Spline) else {}
        why = splines.misfit(entity.knots, entity.mults, len(entity.poles), entity.degree, bool(getattr(entity, "closed", False)), **through)
        return [f"{entity.id}'s curve is damaged: {why}."] if why else []
    if isinstance(entity, Arc) and abs(entity.sweep) > MOST_TURNS * TURN:
        turns = abs(entity.sweep) / TURN
        return [f"{entity.id} is damaged: it turns {f'{turns:,.0f}' if turns < 1e15 else f'{turns:.3g}'} times round its centre, where an arc takes {MOST_TURNS:,} turns at most."]
    return []


def _role(entity: Any, role: str) -> str:
    from jjcad.core.sketch.entity_types import spec_of

    try:
        names = spec_of(entity).role_names
    except SketchError:
        names = {}
    return names.get(role, role) if role else "place"


def past_reach(sketch: Sketch) -> list[str]:
    """A sentence for each place or size of ``sketch`` past ``REACH_MM`` (decision 365): a point (an end, a centre, a
    fit point, a pole, a text's frame corner), a radius or a half-axis, a line's length, a text's height, and a
    length, radius or diameter dimension's value. A number that is not finite is ``problems``' to name, not this."""
    out: list[str] = []

    def far(value: Any) -> bool:
        return isinstance(value, (int, float)) and math.isfinite(value) and abs(value) > REACH_MM

    walked("past_reach", len(sketch.entities))
    for entity in sketch.entities.values():
        try:
            points = entity.points()
        except ValueError:  # an angle that is not finite has no point (item E29): ``problems`` names it
            continue
        for role, point in points.items():
            distance = math.hypot(*point) if all(math.isfinite(c) for c in point) else 0.0
            if distance > REACH_MM:
                out.append(f"{entity.id}'s {_role(entity, role)} lies {_mm(distance)} from the sketch's origin, {REACH_WORDS}.")
        for size in ("radius", "major", "minor"):
            value = getattr(entity, size, None)
            if isinstance(value, (int, float)) and far(value):
                out.append(f"{entity.id}'s {'radius' if size == 'radius' else size + ' radius'} of {_mm(abs(value))} is {REACH_WORDS}.")
        for i, pole in enumerate(getattr(entity, "poles", None) or []):
            distance = math.hypot(*pole) if all(math.isfinite(c) for c in pole) else 0.0
            if distance > REACH_MM:
                out.append(f"{entity.id}'s control point {i + 1} lies {_mm(distance)} from the sketch's origin, {REACH_WORDS}.")
                break
        if isinstance(entity, Line) and far(entity.length):
            out.append(f"{entity.id}'s length of {_mm(entity.length)} is {REACH_WORDS}.")
        height = getattr(entity, "settings", {}).get("height") if isinstance(getattr(entity, "settings", None), dict) else None
        if isinstance(height, (int, float)) and far(height):
            out.append(f"{entity.id}'s text height of {_mm(abs(height))} is {REACH_WORDS}.")
    for dimension in sketch.dimensions.values():
        value = float(dimension.value) if isinstance(dimension.value, (int, float)) else 0.0
        size = value / 2 if dimension.type == "diameter" or dimension.diametral else value  # a diameter is twice its radius
        if dimension.type in (*LENGTH_DIMENSIONS, *RADIUS_DIMENSIONS, "diameter") and far(size):
            out.append(f"{dimension.parameter_name}'s value of {_mm(abs(value))} is {REACH_WORDS}.")
    return out


def _resolvable(sketch: Sketch, ref: str) -> str:
    """'' when ``ref`` names something the sketch holds (``Sketch._check_refs``' rule: an axis, the origin, an offset
    link, an entity or one of its points); else what is wrong with it, in words."""
    if sketch.is_axis(ref) or sketch.is_origin(ref):
        return ""
    if ref in sketch.constraints and sketch.constraints[ref].type == "offset":
        return ""
    entity_id, sep, role = ref.partition(".")
    entity = sketch.entities.get(entity_id)
    if entity is None:
        return f"{ref}, which is not in the sketch"
    if sep and not has_point(entity, role):
        return f"{ref}, but {entity_id} has no point called {role!r}"
    return ""


def _counts(item: Any, counts: dict[str, tuple[int, ...]], noun: str) -> str:
    """The sentence for a member count its kind does not take, '' when the count is right or the kind has its own rule."""
    allowed = counts.get(item.type)
    if allowed is None or len(item.refs) in allowed:
        return ""
    takes = " or ".join(str(n) for n in allowed)
    return f"{item.id} ({_a(item.type.replace('_', ' '))} {noun}) has {_n(len(item.refs), 'member')} where it takes {takes}."


def _composite_counts(sketch: Sketch, constraint: Any) -> list[str]:
    """The polygon's, the offset link's and the pattern's own rules for their members."""
    from jjcad.core.sketch.pattern import extras_of, members

    name = f"{constraint.id} ({_a(constraint.type)})"
    refs, params = constraint.refs, constraint.params
    if constraint.type == "polygon" and len(refs) < 4:
        return [f"{name} has {len(refs)} members where it takes a centre and at least three sides."]
    if constraint.type == "offset":
        try:
            n = int(params.get("sources", len(refs) // 2))
            of = [int(i) for i in params.get("of", range(len(refs) - n))]
        except (TypeError, ValueError):
            return [f"The settings of {name} do not read."]
        if n < 1 or len(refs) - n < 1 or len(of) != len(refs) - n or any(not 0 <= i < n for i in of):
            return [f"{name} has {_n(len(refs), 'member')} for {_n(n, 'source curve')} and {_n(len(of), 'copy', 'copies')}."]
    if constraint.type == "pattern":
        try:
            seeds, copies, _extras = members(constraint)
            extras = extras_of(params)
        except (KeyError, TypeError, ValueError, IndexError):
            return [f"The settings of {name} do not read."]
        if len(refs) != len(seeds) + len(seeds) * len(copies) + len(extras):
            return [f"{name} has {_n(len(refs), 'member')} for {_n(len(seeds), 'seed')} and {_n(len(copies), 'instance')}."]
        return [f"The settings of {name} name {ref}, which is not in the sketch." for ref in extras if _resolvable(sketch, ref)]
    return []


def problems(sketch: Sketch) -> list[str]:
    """What is wrong inside ``sketch``, one plain sentence each; empty when nothing is (``Sketch.check()``)."""
    from jjcad.solver.backend import GEOMETRIC_TYPES

    out: list[str] = []
    # ids: each given once, none past the counter its prefix has given
    seen: dict[str, str] = {}
    for table, noun in ((sketch.entities, "an entity"), (sketch.constraints, "a constraint"), (sketch.dimensions, "a dimension")):
        for item_id in table:
            if item_id in seen:
                out.append(f"{item_id} is the id of both {seen[item_id]} and {noun}.")
            seen.setdefault(item_id, noun)
            match = _ID.match(item_id)
            if match and int(match.group(2)) > int(sketch.next_ids.get(match.group(1), 0)):
                prefix = match.group(1)
                out.append(
                    f"{item_id} is numbered past the highest {prefix} number the sketch has given ({int(sketch.next_ids.get(prefix, 0))}), so a new one could be given an id in use."
                )
    # numbers
    for entity in sketch.entities.values():
        wrong = not_finite(entity.id, {k: v for k, v in entity.to_dict().items() if k not in ("id", "type", "linetype")})
        out += wrong or damaged_curve(entity)
    for constraint in sketch.constraints.values():
        out += not_finite(constraint.id, {"settings": constraint.params})
    for dimension in sketch.dimensions.values():
        out += not_finite(dimension.id, {"value": dimension.value, "text place": list(dimension.text_offset)})
    # members: their count for the kind, then that each names something
    for constraint in sketch.constraints.values():
        if constraint.type not in GEOMETRIC_TYPES:
            out.append(f"{constraint.id} is a constraint of a kind JJ CAD does not have ({constraint.type!r}).")
            continue
        words = _counts(constraint, CONSTRAINT_COUNTS, "constraint")
        out += [words] if words else _composite_counts(sketch, constraint)
        for ref in constraint.refs:
            wrong = _resolvable(sketch, ref)
            if wrong:
                out.append(f"{constraint.id} ({_a(constraint.type.replace('_', ' '))} constraint) names {wrong}.")
    for dimension in sketch.dimensions.values():
        if dimension.type not in DIMENSION_TYPES:
            out.append(f"{dimension.id} is a dimension of a kind JJ CAD does not have ({dimension.type!r}).")
            continue
        on_link = dimension.type == "distance" and len(dimension.refs) == 1 and dimension.refs[0] in sketch.constraints
        words = "" if on_link else _counts(dimension, DIMENSION_COUNTS, "dimension")
        if words:
            out.append(words)
        for ref in dimension.refs:
            wrong = _resolvable(sketch, ref)
            if wrong:
                out.append(f"{dimension.id} ({_a(dimension.type.replace('_', ' '))} dimension) names {wrong}.")
    return out + past_reach(sketch)
