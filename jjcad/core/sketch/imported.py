"""Geometry read from an outside 2D file, and its placement in a sketch (Phase 2 chunk 6 items X3, X6 and X7; no Qt).

A reader (``core.sketch.dxf``, later the SVG reader) turns a file into an ``ImportedDrawing``: sketch entities in the
file's own units with placeholder IDs, each with the layer it came from, the file's unit when it names one, and a
count of what was skipped by kind. ``place`` puts a drawing into a sketch as Fusion's Insert DXF does ("inserts a DXF
file as a fixed sketch objects", the SPEC's [A1]): each entity mapped by a ``Similarity`` (the unit's scale, the X
and Y Distance), given the sketch's next ID and a Fix, and the ends that meet within 0.000001 mm joined by badge-less
coincidents (``join_piece_ends``, P18's rule; Confirm rows DX2 and DX3). Insert SVG's ``Similarity`` is
``centred_map``: the drawing's exact bounding box (``drawing_box``) centred on the sketch origin, then flipped, scaled,
turned and moved as its dialog says.

The units are the exact factors to millimetres, not ``ezdxf.units``' (its inch is 25.400000000101603 mm, which a
round trip within 0.000001 mm would feel on a large part).
"""

from __future__ import annotations

import dataclasses
import heapq
import logging
import math
import threading
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.sketch.curve_types import join_piece_ends
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Entity, Line, Point, SketchError
from jjcad.core.sketch.transform import Similarity, composed, transformed

TAU = 2 * math.pi

# millimetres per unit; the first five are Insert DXF's Units choices (Fusion's length units)
UNIT_MM: dict[str, float] = {
    "mm": 1.0,
    "cm": 10.0,
    "m": 1000.0,
    "in": 25.4,
    "ft": 304.8,
    "yd": 914.4,
    "mi": 1609344.0,
    "km": 1.0e6,
    "uin": 25.4e-6,
    "mil": 0.0254,
    "um": 1.0e-3,
    "nm": 1.0e-6,
    "angstrom": 1.0e-7,
    "dm": 100.0,
    "dam": 1.0e4,
    "hm": 1.0e5,
    "us_ft": 1200.0 / 3937.0 * 1000.0,
}
UNIT_NAMES: dict[str, str] = {
    "mm": "millimetres",
    "cm": "centimetres",
    "m": "metres",
    "in": "inches",
    "ft": "feet",
    "yd": "yards",
    "mi": "miles",
    "km": "kilometres",
    "uin": "microinches",
    "mil": "mils",
    "um": "microns",
    "nm": "nanometres",
    "angstrom": "angstroms",
    "dm": "decimetres",
    "dam": "decametres",
    "hm": "hectometres",
    "us_ft": "US survey feet",
}

# what a skipped kind is called in the message: (one, many)
SKIPPED_NOUNS: dict[str, tuple[str, str]] = {
    "text": ("text", "texts"),
    "dimension": ("dimension", "dimensions"),
    "hatch": ("hatch", "hatches"),
    "3d": ("3D object", "3D objects"),
    "small": ("piece too small to draw", "pieces too small to draw"),
    "spline": ("spline that could not be read", "splines that could not be read"),
    "image": ("image", "images"),
    "unreadable": ("element that could not be read", "elements that could not be read"),
}


class ImportFileError(SketchError):
    """A file that cannot be imported, said in one plain-English sentence."""

    code = "import.file.invalid"


# The most a file's references may draw again (Phase 2.5 item E15; decisions 615 (c) and 616 (b)): an SVG's ``use``
# elements and a DXF's block references name a piece once and draw it many times, so a file of a thousand bytes can ask
# for any number of copies (16 levels of two are 65,536 copies from 1,297 bytes). Each reader counts its work as it
# does it and marks what it reaches: what a reference reaches for the first time is the file's own, bounded by the
# file's size, and what it reaches again is counted. ``EXPANDED_MOST`` is the most any file may draw again, set from
# what the slower of the two readers draws through its references within a second (measured on Dwayne's PC at the
# item), the least any file may draw again. Item E28 made Insert fast (a worker, the region split in linear time) and the
# most now follows what the file draws once (decision 615 (e)): its pieces drawn the first time, those no reference
# reaches among them, and its references that draw, ``own``, the same in an SVG and a DXF; counted in pieces, never in
# bytes, so a comment, or a block or a definition nothing draws, raises nothing (S345 (4): a file's size is padded at no
# cost). A file may draw again ``EXPANDED_TIMES`` what it draws once, at least
# ``EXPANDED_MOST`` and never past ``EXPANDED_CEILING`` (``most_again``): a page of text drawn glyph by glyph through
# ``use`` draws 12,224 pieces once (80 glyphs of 2,224 pieces and 10,000 references) and 279,649 again.
EXPANDED_MOST = 20_000
RULE_TIMES = 100  # the rule's factor (decision 615 (e))
# The factor in force; the floor's own tests set it to nothing. It stands since every way a window takes a drawing in (a
# new sketch, the sketch being edited, File > Open) runs a large one in a worker (item E28, S354).
EXPANDED_TIMES = RULE_TIMES
EXPANDED_CEILING = 500_000
BILLION = 10**9  # a count past it is told in words (S347 (7)): no real drawing comes near


def most_again(own: float, most: int | None = None) -> int:
    """The most a file that draws ``own`` pieces once may draw again through its references (decision 615 (e)); no more
    than ``most`` where the caller gives one (a window's thread, which leaves a larger drawing to a worker, item E28)."""
    ruled = int(min(EXPANDED_CEILING, max(EXPANDED_MOST, EXPANDED_TIMES * own)))
    return ruled if most is None else min(ruled, most)


def most_while_read(most: int | None = None) -> int:
    """What a reader may draw again before its walk has counted all a file draws once: the most any file may draw
    (``EXPANDED_CEILING``; the floor where the rule's factor is nothing). The rule itself (``most_again``) is judged
    once the walk is done, on all the file draws once, so the order of a file's elements does not change its verdict."""
    return most_again(math.inf, most)


def _counted(count: float) -> str:
    return "more than a billion" if count > BILLION else f"{int(count):,}"


def too_many_drawn(name: str, through: str, count: float | None = None, own: float = 0) -> ImportFileError:
    """The refusal of a file whose references (``through``: "use elements", "block references") would draw again
    past the most for what it draws once (``most_again(own)``), in one sentence with the count: the file's own where
    the reader has counted it before reading."""
    most = most_again(own)
    # the floor is the most of any file; a most the file's own drawing raised says what the file draws once
    if most == EXPANDED_MOST:
        source = "one file"
    elif most == EXPANDED_CEILING:
        source = "any file"
    else:
        source = f"a file that draws {_counted(own)} pieces once"
    if count is None:  # counted as the pieces were drawn
        words = f"{name} was not read: its {through} would draw more than {most:,} pieces, the most JJ CAD reads that way from {source}."
    else:  # the DXF reader's: counted from the blocks before any is drawn
        words = (
            f"{name} was not read: its {through} repeat {_counted(count)} pieces, a curve counted by its points and each copy of a block once, "
            f"more than the {most:,} JJ CAD reads that way from {source}."
        )
    return coded(ImportFileError(words), "import.file.too_much", detail=f"{through}: past {most}")


# What an SVG's ``use`` elements may reach again, drawn or not (item E15; decision 615 (c)): every element the walk
# reaches a second time counts one (``REACHED_MOST``: a hundred thousand walks take 0.2 s here), and one more for each
# character of it read again (``FOLLOWED_MOST``: its attributes' values, but the three parsed once for an element
# however often it is reached, a path's data, a polyline's points and a transform). Both are fixed as the pieces are,
# whatever the file's size (S345 (5)): a text of 10,000 glyphs reaches 19,944 elements and reads 277,791 characters
# again, under both.
REACHED_MOST = 100_000
FOLLOWED_MOST = 25 * EXPANDED_MOST
NESTED_MOST = 200  # the depth of blocks within blocks a DXF's count follows; deeper is refused


def too_many_reached(name: str) -> ImportFileError:
    """The refusal of an SVG whose ``use`` elements reach past ``REACHED_MOST`` elements of it again, whatever they
    draw (thirty levels of two of a text draw nothing and would never end)."""
    words = f"{name} was not read: its use elements would reach more than {REACHED_MOST:,} elements of it again, drawn or not, the most JJ CAD follows in one file."
    return coded(ImportFileError(words), "import.file.too_much", detail=f"use elements: past {REACHED_MOST} elements reached again")


def too_many_followed(name: str) -> ImportFileError:
    """The refusal of an SVG whose ``use`` elements read past ``FOLLOWED_MOST`` characters of it again, whatever they
    draw."""
    words = f"{name} was not read: its use elements would read more than {FOLLOWED_MOST:,} characters of it again, drawn or not, the most JJ CAD follows in one file."
    return coded(ImportFileError(words), "import.file.too_much", detail=f"use elements: past {FOLLOWED_MOST} characters read again")


def on_its_own_thread(read, *args):
    """``read(*args)`` on a thread of its own, the caller waiting for it as before: its result given back, or what it
    raised raised here (item E15; S344 (8), S345 (6)). CPython 3.12 keeps a thread's frames in chunks of 16 KB, and a
    call that crosses a chunk's end takes a new chunk, which its return gives back: a walk whose often-made calls
    stood across such an end paid for a chunk at every one (one read of 4,096 block references took 48 ms from most
    callers and 224 ms from one 48 frames down). Where a reader's calls stand turned on how deep its caller's stack
    stood, which is no part of the file. A new thread's stack starts empty, so a read takes the same time from a
    test, a typed command and a dialog deep in the window's event handling; with ``run_nested`` its calls are few and
    all stand in the thread's first chunk."""
    outcome: list = []

    def run() -> None:
        try:
            outcome.append((read(*args), None))
        except BaseException as raised:  # noqa: BLE001 - raised again below, on the caller's thread
            outcome.append((None, raised))

    thread = threading.Thread(target=run, name="jjcad import read", daemon=True)
    thread.start()
    thread.join()
    result, raised = outcome[0]
    if raised is not None:
        raise raised
    return result


def run_nested(first) -> None:
    """Run ``first``, a generator, and each generator it or any under it yields, every one to its end before the one
    that yielded it goes on. This is how a reader follows what its file nests (a block reference inside a block, a
    group inside a group, a ``use``): from a list of the walks still open, never by a call within a call, so that a
    read's calls stand no deeper for a file nested two hundred deep than for a flat one. By calls within calls the
    same 16,384 lines took 115 ms, or 392 ms when six more groups stood around them (``on_its_own_thread`` says why).
    Should one raise, those that wait on it are closed, innermost first, each tidying after itself."""
    waiting = [first]
    try:
        while waiting:
            nested = next(waiting[-1], None)
            if nested is None:
                waiting.pop()
            else:
                waiting.append(nested)
    finally:
        for left in reversed(waiting):
            left.close()


DAMAGED = "damaged"  # the skipped kind of an entity whose numbers are not a drawing's: "2 damaged entities", "1 damaged element"
# What a reader says of a file never grows with the file (item E15; S344 (6), S345 (3)): a message or a log line
# quotes ``QUOTED_MOST`` characters of the file's own text, the skipped sentence names ``NAMED_MOST`` kinds in the
# file's own words (a type's or an element's name; the kinds JJ CAD has words for are all named, and the rest told
# together), and a read writes ``TOLD_MOST`` lines to the log about single entities and counts the rest (``Told``).
QUOTED_MOST = 60
NAMED_MOST = 8
TOLD_MOST = 20


def clipped(text: str) -> str:
    """``text`` as a message quotes it: its first ``QUOTED_MOST`` characters, so no message grows with the file."""
    return text if len(text) <= QUOTED_MOST else text[:QUOTED_MOST] + "..."


class Told:
    """A read's lines to the log about single entities or elements (``noun``), ``TOLD_MOST`` of them at most: a damaged
    file can hold as many damaged entities as it has bytes for, and a line for each (a traceback with it, for a
    damaged entity) made the log and the time spent writing it grow with the file, a hundred microseconds an entity.
    ``close`` writes how many more there were."""

    def __init__(self, log: logging.Logger, noun: str) -> None:
        self.log, self.noun, self.lines = log, noun, 0

    def __call__(self, level: int, message: str, *args: object, exc_info: bool = False) -> None:
        self.lines += 1
        if self.lines <= TOLD_MOST:
            self.log.log(level, message, *args, exc_info=exc_info)

    def close(self, name: str) -> None:
        if self.lines > TOLD_MOST:
            self.log.warning("%s: %d more lines about single %s were not written", name, self.lines - TOLD_MOST, self.noun)
LARGEST = 1e15  # in the file's units: past this a double no longer tells one unit from the next, so no drawing is that far out


def _a_drawing_number(value: object) -> bool:
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value) and abs(value) <= LARGEST
    if isinstance(value, (tuple, list)):
        return all(_a_drawing_number(v) for v in value)
    return True


def drawable(entity: Entity) -> bool:
    """Whether every number an entity read from a file holds is finite and no further out than ``LARGEST``: a
    damaged file's 1e999 reads as infinity, and what is worked out from it as not-a-number (item E20's fuzz)."""
    return all(_a_drawing_number(getattr(entity, f.name)) for f in dataclasses.fields(entity))


class Spellings:
    """One string for each name, found by a given string's identity, never by its text past the first time that
    string is given (item E15b): a reader gives one entity of a block's strings again at each copy, and a file may
    spell one name more than once (a line in model space and a reference each hold their own layer, two entities of
    one unknown kind each their own kind's name), so a count, set or filter over the strings handed back meets one
    string for a name and compares nothing in full at a copy. Each string given is kept, so its id stays its own;
    the keeping is linear in the file, a string the file holds."""

    def __init__(self) -> None:
        self._given: dict[int, tuple[str, str]] = {}  # id -> (the string given, kept; the one string for its name)
        self._names: dict[str, str] = {}  # a name -> the one string for it

    def __call__(self, name: str) -> str:
        known = self._given.get(id(name))
        if known is None:
            known = self._given[id(name)] = (name, self._names.setdefault(name, name))
        return known[1]


@dataclass
class ImportedDrawing:
    name: str  # the file's name, for messages
    entities: list[Entity] = field(default_factory=list)  # in the file's units, placeholder IDs
    layers: list[str] = field(default_factory=list)  # the layer of each entity
    unit: str | None = None  # a key of UNIT_MM; None when the file names no unit
    # The unit the file itself states its lengths in, for the design made by opening it (item E19, decision 298): a
    # DXF's ``$INSUNITS``, the unit an SVG's size is given in; None when it states none (an SVG sized in pixels).
    stated_unit: str | None = None
    skipped: Counter = field(default_factory=Counter)  # kind -> count (SKIPPED_NOUNS, or an entity's own type name)
    notes: list[str] = field(default_factory=list)  # what was changed to read it (a repaired file, an approximated spline)
    noun: tuple[str, str] = ("entity", "entities")  # what the file's items are called: a DXF's entities, an SVG's elements

    def add(self, entity: Entity, layer: str) -> None:
        """Take one entity read from the file; one holding a number no drawing has (``drawable``) is skipped and
        counted as damaged, so nothing that is not a finite number ever reaches the sketch (item E20)."""
        if not drawable(entity):
            self.skipped[DAMAGED] += 1
            return
        self.entities.append(entity)
        self.layers.append(self._spelled(layer))

    def __post_init__(self) -> None:
        # Each layer's name held as one string (item E15b; decision 617, Mr. Hamilton's J1): a block's layer, the same
        # string at every copy of the block, costs its length once however many copies stand on it, and every count,
        # set and filter over ``layers`` meets one string for a name (``on_layers``).
        self._spelled = Spellings()

    def __getstate__(self) -> dict[str, Any]:
        """The drawing as a pickle takes it, without its ``Spellings`` (decision 629 (d)): they find a string by its
        ``id``, which names nothing in another process, or once the string has gone."""
        state = dict(vars(self))
        state.pop("_spelled", None)
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        """A pickled drawing loaded: its ``Spellings`` begun again from its own layers, so an ``add`` after it spells
        a name as the drawing already does and a new string as its own."""
        vars(self).update(state)
        self._spelled = Spellings()
        self.layers = [self._spelled(layer) for layer in self.layers]

    @property
    def size(self) -> int:
        """How many entities it holds."""
        return len(self.entities)

    def layer_names(self) -> list[str]:
        """The layers that hold geometry, in the order they first appear."""
        return list(dict.fromkeys(self.layers))

    def held_layers(self, layers: Iterable[str]) -> set[str]:
        """The drawing's own string for each name in ``layers`` that is one of its layers (item E15b): a name given from
        outside the drawing (the dialog's list hands one back from Qt, a feature's parameters one from its file) is a
        string of its own, which a filter compared in full with each entity's layer, a block's long name at each of its
        copies (19,800 lines on a layer of a million two-byte characters: 0.65 s a pass). Each name given is compared
        once here, with each distinct layer; an entity's layer is then the very string found."""
        asked = set(layers)
        return {name for name in self.layer_names() if name in asked}

    def on_layers(self, layers: Iterable[str] | None) -> Iterator[tuple[Entity, str]]:
        """Each entity on ``layers`` (all when None) with its layer, in the file's order: Insert DXF's one filter, the
        preview's, ``place``'s, the box's and the count's, each name given compared once (``held_layers``)."""
        if layers is None:
            yield from zip(self.entities, self.layers)
            return
        wanted = self.held_layers(layers)
        for entity, layer in zip(self.entities, self.layers):
            if layer in wanted:
                yield entity, layer

    def count(self, layers: list[str] | None = None) -> int:
        """How many entities lie on ``layers`` (all when None)."""
        if layers is None:
            return len(self.layers)
        return sum(1 for _entity in self.on_layers(layers))

    def layer_counts(self) -> Counter:
        """How many entities each layer holds, every layer counted in one pass (item E15; item-check's round on
        session PP72's fix): Insert DXF's list asked ``count`` for each layer in turn, a walk of every entity a layer,
        which is the layers times the entities in a file whose every line has a layer of its own."""
        return Counter(self.layers)

    def layer_rows(self) -> list[tuple[str, int]]:
        """Insert DXF's list: each layer that holds geometry, in the order the layers first appear, with how many
        entities it holds, the whole of it from one pass over the drawing (``layer_counts``)."""
        counts = self.layer_counts()
        return [(name, counts[name]) for name in self.layer_names()]

    def by_layer(self) -> dict[str, ImportedDrawing]:
        """The drawing's entities put by layer in one pass: a drawing for each layer, in the order the layers first
        appear, each holding its layer's entities in the file's order (One Sketch per Layer places each in turn)."""
        parts: dict[str, ImportedDrawing] = {}
        for entity, layer in zip(self.entities, self.layers):
            part = parts.get(layer)
            if part is None:
                part = parts[layer] = dataclasses.replace(self, entities=[], layers=[])
            part.entities.append(entity)
            part.layers.append(layer)
        return parts

    def skipped_message(self) -> str:
        """One plain-English sentence naming what was skipped and how many, or ``""`` (a JJ CAD addition: Fusion
        documents no message). Its length does not grow with the file: every kind JJ CAD has words for is named, and
        of the kinds in the file's own words (a DXF type's name, an SVG element's) the ``NAMED_MOST`` largest, each
        clipped to ``QUOTED_MOST`` characters; the rest are told together, "and 12 entities of 5 other kinds"."""
        counted = [(kind, n) for kind, n in self.skipped.items() if n > 0]  # a count of nothing is never named

        def order(counted_kind: tuple[str, int]) -> tuple[int, bool, str]:
            return (-counted_kind[1], counted_kind[0] not in SKIPPED_NOUNS, counted_kind[0])

        own = [(kind, n) for kind, n in counted if kind not in SKIPPED_NOUNS and kind != DAMAGED]  # in the file's words
        named = heapq.nsmallest(NAMED_MOST, own, key=order)
        parts = []
        for kind, n in sorted([*(pair for pair in counted if pair[0] in SKIPPED_NOUNS or pair[0] == DAMAGED), *named], key=order):
            one, many = SKIPPED_NOUNS.get(kind, (f"{clipped(kind)} {self.noun[0]}", f"{clipped(kind)} {self.noun[1]}"))
            parts.append(f"{n} {one if n == 1 else many}")
        if len(own) > len(named):
            rest, kinds = sum(n for _kind, n in own) - sum(n for _kind, n in named), len(own) - len(named)
            parts.append(f"{rest} {self.noun[0] if rest == 1 else self.noun[1]} of {kinds} other kind{'' if kinds == 1 else 's'}")
        if not parts:
            return ""
        listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
        return f"Skipped {listed} in {self.name}: only sketch geometry is inserted."


def unit_scale(unit: str) -> float:
    try:
        return UNIT_MM[unit]
    except KeyError:
        raise SketchError(f"{unit!r} is not a unit JJ CAD knows") from None


def _sweep_holds(t: float, t0: float, t1: float) -> bool:
    """Is the angle ``t`` inside the counter-clockwise sweep from ``t0`` to ``t1``?"""
    return (t - t0) % TAU <= (t1 - t0) + 1e-12


def _conic_points(centre, a: float, b: float, phi: float, t0: float, t1: float) -> list[tuple[float, float]]:
    """An ellipse's arc from parameter ``t0`` to ``t1`` (a circle's when ``a == b``): its ends and its points of
    extreme x and y inside the sweep, the four parameters where the derivative of x or y is zero."""
    c, s = math.cos(phi), math.sin(phi)
    t0, t1 = min(t0, t1), max(t0, t1)  # a sweep drawn clockwise (a negative sweep) covers the same points

    def at(t: float) -> tuple[float, float]:
        return (centre[0] + a * c * math.cos(t) - b * s * math.sin(t), centre[1] + a * s * math.cos(t) + b * c * math.sin(t))

    tx, ty = math.atan2(-b * s, a * c), math.atan2(b * c, a * s)
    extremes = [t for t in (tx, tx + math.pi, ty, ty + math.pi) if t1 - t0 >= TAU - 1e-12 or _sweep_holds(t, t0, t1)]
    return [at(t) for t in (t0, t1, *extremes)]


def bezier_points(poles: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """A single Bezier span of degree 2 or 3 (the SVG reader's curves): its ends and its points of extreme x and y,
    where the derivative's polynomial in t is zero inside (0, 1)."""
    n = len(poles) - 1

    def at(t: float) -> tuple[float, float]:
        pts = list(poles)
        for _k in range(n):  # de Casteljau
            pts = [((1 - t) * p[0] + t * q[0], (1 - t) * p[1] + t * q[1]) for p, q in zip(pts, pts[1:])]
        return pts[0]

    ts: list[float] = []
    for axis in (0, 1):
        v = [p[axis] for p in poles]
        if n == 2:  # B'(t) / 2 = (v1 - v0) + t (v0 - 2 v1 + v2)
            d = v[0] - 2 * v[1] + v[2]
            if abs(d) > 1e-15:
                ts.append((v[0] - v[1]) / d)
        else:  # B'(t) / 3 = A t^2 + B t + C
            qa, qb, qc = -v[0] + 3 * v[1] - 3 * v[2] + v[3], 2 * (v[0] - 2 * v[1] + v[2]), v[1] - v[0]
            if abs(qa) < 1e-15:
                if abs(qb) > 1e-15:
                    ts.append(-qc / qb)
            else:
                disc = qb * qb - 4 * qa * qc
                if disc >= 0:
                    r = math.sqrt(disc)
                    ts += [(-qb + r) / (2 * qa), (-qb - r) / (2 * qa)]
    return [poles[0], poles[-1], *(at(t) for t in ts if 0.0 < t < 1.0)]


def entity_points(entity: Entity) -> list[tuple[float, float]]:
    """Points whose bounding box is the entity's own: exact for a point, a line, a circle, an arc, an ellipse, an
    elliptical arc and a single-span Bezier (all the SVG reader makes); any other curve by its drawn polyline."""
    if isinstance(entity, Point):
        return [entity.at]
    if isinstance(entity, Line):
        return [entity.start, entity.end]
    if isinstance(entity, Circle):
        return _conic_points(entity.center, entity.radius, entity.radius, 0.0, 0.0, TAU)
    if isinstance(entity, Arc):
        return _conic_points(entity.center, entity.radius, entity.radius, 0.0, entity.start_angle, entity.end_angle)
    if isinstance(entity, Ellipse):
        return _conic_points(entity.center, entity.major, entity.minor, entity.angle, 0.0, TAU)
    if isinstance(entity, EllipseArc):
        return _conic_points(entity.center, entity.major, entity.minor, entity.angle, entity.start_param, entity.end_param)
    if isinstance(entity, BSpline) and entity.degree in (2, 3) and len(entity.poles) == entity.degree + 1:
        return bezier_points([(float(x), float(y)) for x, y in entity.poles])
    return [(float(x), float(y)) for x, y in spec_of(entity).sample(entity)]


def drawing_box(drawing: ImportedDrawing, layers: list[str] | None = None) -> tuple[float, float, float, float] | None:
    """The bounding box ``(x0, y0, x1, y1)`` of the drawing's geometry on ``layers`` (all when None), or None when
    it has none: Insert SVG centres it on the sketch origin and flips about its centre ([A6] [A7])."""
    points = [p for entity, _layer in drawing.on_layers(layers) for p in entity_points(entity)]  # each name given compared once
    if not points:
        return None
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


# Insert SVG's flips as maps about the origin (the geometry is centred there first): Horizontal mirrors left to right
# (x to -x), Vertical top to bottom (y to -y), both a half turn (Confirm row DX21)
FLIPS = {(False, False): Similarity(), (True, False): Similarity(1.0, math.pi, True), (False, True): Similarity(1.0, 0.0, True), (True, True): Similarity(1.0, math.pi, False)}


def centred_map(box: tuple[float, float, float, float], dx: float = 0.0, dy: float = 0.0, z_angle: float = 0.0, h_flip: bool = False, v_flip: bool = False,
                scale: float = 1.0) -> Similarity:
    """Insert SVG's placement, in the dialog's order (the SPEC's X7, [A6] [A7], Confirm rows DX15, DX19, DX21): the
    geometry's bounding-box centre moved onto the sketch origin ("the image geometry is centered on the sketch
    origin"), flipped about it, scaled by ``scale`` (once), turned by ``z_angle`` radians ("Positive values are
    clockwise") and moved by X Distance ``dx`` ("Positive values move geometry to the right of the origin") and Y
    Distance ``dy`` ("Positive values move geometry below the origin")."""
    if not scale > 0:
        raise SketchError("The scale must be more than zero")
    centre = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    centred = Similarity(1.0, 0.0, False, (-centre[0], -centre[1]))
    placed = Similarity(float(scale), -float(z_angle), False, (float(dx), -float(dy)))
    return composed(placed, composed(FLIPS[(bool(h_flip), bool(v_flip))], centred))


def checked_layers(drawing: ImportedDrawing, asked: list | None) -> list[str]:
    """The layers Insert DXF is to place: those ``asked`` for by name, each of which must hold geometry, or every
    layer that does when none is named; refused in words for a layer the drawing has not, or for none. Each name is
    looked up in a set of the drawing's layers, not sought down their list (the square of them, in a file whose every
    line has a layer of its own)."""
    names = drawing.layer_names()
    layers = [str(layer) for layer in asked] if asked is not None else names
    known = set(names)
    for i, layer in enumerate(layers):
        if layer not in known:
            raise coded(SketchError(f"{drawing.name} has no layer {layer} with geometry on it"), "command.params.invalid", params=(f"layers[{i}]",))
    if not layers:
        raise coded(SketchError("Tick at least one layer"), "command.params.invalid", params=("layers",))
    return layers


def place(sketch, drawing: ImportedDrawing, sim: Similarity, layers: list[str] | None = None) -> list[str]:
    """Add the drawing's entities on ``layers`` (all when None) to ``sketch``, each mapped by ``sim`` into sketch
    millimetres, with a Fix; join the ends that meet. Returns the new entity IDs in the file's order. A refusal
    (``SketchError``) can leave the entities placed before it in ``sketch``: a command places into its working copy and
    reverts that copy on a refusal (``SketchEditor``'s edits)."""
    made: list[str] = []
    for entity, _layer in drawing.on_layers(layers):  # each name given compared once, never at each entity
        image = transformed(entity, sim, sketch.new_id(entity.type))
        spec_of(image)  # a type the sketch cannot hold is refused before this entity is added
        if not all(math.isfinite(c) for point in image.points().values() for c in point):  # item E23: a scale or a place far out
            raise coded(SketchError(f"{drawing.name} placed there would lie beyond the numbers a sketch can hold; give a smaller scale or a nearer place"), "command.params.invalid")
        sketch._add(image)
        sketch.add_constraint("fix", [image.id])
        made.append(image.id)
    join_piece_ends(sketch, made)
    return made
