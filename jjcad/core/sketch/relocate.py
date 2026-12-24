"""Relocating selected geometry rewritten in place (Phase 2 chunk 5 items 8 and 9: Scale, Move/Copy; reference 6.6,
6.7, 14.14; U39, U40; departure 41; no Qt).

Spike I's method (``tools/spikes/sketch_move_rotate.py``, measured 2026-10-24; ``STATUS.md``, chunk 5 spikes, I): the
selected entities are already at their new places (scaled, turned or moved by ``core.sketch.transform``);
``settle`` holds every parameter of each of them there (``backend.hold_entity``) and solves the rest of the sketch.
A solve that fails names the constraints it cannot keep; of those, the ones that cross the selection's boundary
(``is_boundary``: a constraint touching the selection that reaches outside it, the origin or an axis, or that holds
the selection to the sketch's frame: Horizontal, Vertical, Fix, a horizontal or vertical distance) are dropped,
never one among the selection and never one touching nothing selected (the spike's one correction: an outside
line's own Fix belongs to the rest), and the solve is tried again; two rounds in every spike case. Where the
diagnosis names nothing crossing, each constraint's residual after the held solve is the second judge (PlaneGCS
skips a constraint whose parameters are all held, KB A5 and A6; the spike found both judges drop the same
constraints). A constraint that still holds under the change (a Parallel to an outside line under a scale or a
translation), or that the rest of the sketch can follow (a joint to a free outside line), is kept, as Fusion
keeps what does not forbid the move (6.7). With ``drop`` False (Translate) nothing is dropped: the caller reads
the status and slides instead. The residuals also judge a held solve that reports "ok": with every parameter of
the selection held and nothing else free, PlaneGCS skips a violated constraint instead of failing on it (KB A5,
A6), so a Rotate of a whole sketch would keep its Horizontal and the commit's free solve would turn it back.
"""

from __future__ import annotations

import math
import threading
from collections.abc import Collection, Iterable, Iterator, Sequence
from contextlib import contextmanager
from typing import NamedTuple

from jjcad.core.sketch.describe import describe_constraints
from jjcad.core.sketch import solve as solve_module
from jjcad.core.sketch.model import Entity, Sketch, SketchError
from jjcad.core.sketch.solve import build_backend, write_back
from jjcad.solver.backend import AXES, ORIGIN, SketchSolverBackend, SolverError, apart_of

FRAME_TYPES = ("horizontal", "vertical", "fix", "distance_x", "distance_y")
RESIDUAL = 1e-6  # a constraint whose worst equation error is above this is not met (the second judge)
MAX_ROUNDS = 20
MOVED = 1e-9  # a point that moved less than this has not moved


class SettleResult(NamedTuple):
    status: str  # "ok", or the failed solve's status when ``drop`` is False
    dropped: list[str]  # every ID removed: the crossing constraints and dimensions, and what went with them (an offset link's dimension)
    rounds: int


def items(sketch: Sketch) -> dict:
    return {**sketch.constraints, **sketch.dimensions}


def is_boundary(sketch: Sketch, cid: str, selection) -> bool:
    """A constraint or dimension that touches the selection and either holds it to the frame or reaches outside it
    (another entity, the origin, an axis). One that touches nothing selected belongs to the rest and is never dropped."""
    item = items(sketch)[cid]
    inside = [ref for ref in item.refs if ref != ORIGIN and ref not in AXES and sketch.entity_of(ref) in selection]
    if not inside:
        return False
    if item.type in FRAME_TYPES:
        return True
    return len(inside) < len(item.refs)


def fixed_entities(sketch: Sketch) -> set[str]:
    """Every entity a Fix names, whole or by one of its points."""
    return {sketch.entity_of(r) for c in sketch.constraints.values() if c.type == "fix" for r in c.refs}


def offset_partners(sketch: Sketch, selection: Iterable[str]) -> list[str]:
    """What offset links tie to the ``selection``, neither selected itself nor fixed: a source's copies, a copy's source,
    and these partners' own partners."""
    from jjcad.core.sketch.offset import members

    inside = set(selection)
    fixed = fixed_entities(sketch)
    links = [members(c) for c in sketch.constraints.values() if c.type == "offset"]
    pairs = [(sources[of[k]], copy) for sources, copies, of in links for k, copy in enumerate(copies) if of[k] < len(sources)]
    partners: list[str] = []
    grown = True
    while grown:  # a partner's own partners too: a copy chain offset again (X15's review)
        grown = False
        for source, copy in pairs:
            for a, b in ((source, copy), (copy, source)):
                if a in inside and b not in inside and b not in fixed and b in sketch.entities:
                    partners.append(b)
                    inside.add(b)
                    grown = True
    return partners


def follow_offsets(sketch: Sketch, selection: Sequence[str], sim) -> dict[str, Entity]:
    """Before the held solve: each offset partner of the selection (``offset_partners``) goes where ``sim`` takes the
    selection, so each source and its copy are where the link's form (KB A18) is read from, as the link holds them (X15:
    with A1 scaled and its copy A2 left behind, A2's open end read as cut elsewhere and came loose). The solve then sets
    the distance, which the link's dimension holds. Returns the entities moved, each with what it was: ``settle`` puts
    one back whose link it drops."""
    from jjcad.core.sketch.transform import transformed

    followed = {eid: sketch.entities[eid] for eid in offset_partners(sketch, selection)}
    for eid, entity in followed.items():
        sketch.entities[eid] = transformed(entity, sim, eid)
    return followed


def _put_back(sketch: Sketch, held: Sequence[str], followed: dict[str, Entity]) -> None:
    """After a round's drops: what was moved along with the selection for an offset link that is gone stands where it stood
    before (item E29 (c)). Left where the Scale had taken it, a source 170 mm away with its other copy, outside the pieces
    the held solve reads, waited for the commit's own solve, which brought the sketch back out of shape or not at all."""
    if followed:
        still = set(offset_partners(sketch, held))
        for eid in [eid for eid in followed if eid not in still]:
            sketch.entities[eid] = followed.pop(eid)


def follow_joints(sketch: Sketch, moved: Collection[str], sim) -> None:
    """A second start for a move the held solve could not meet: what the ``moved`` entities are joined to, directly or
    through others, goes where ``sim`` takes them, unless a Fix holds it, which pins what it finds. A tangent's side is
    read from the geometry a solve starts at (KB A1, A2), so a line left behind once a joined arc's centre has crossed it
    can never reach the arc (S166's 12 mm, a radius, offset link or not); from here it can, and the solve decides."""
    from jjcad.core.sketch.transform import transformed

    joints = [[sketch.entity_of(r) for r in c.refs if r != ORIGIN] for c in sketch.constraints.values() if c.type == "coincident"]
    held = fixed_entities(sketch)
    reached = set(moved)
    grown = True
    while grown:
        grown = False
        for joint in joints:
            if reached & set(joint):
                for eid in joint:
                    if eid not in reached and eid not in held and eid in sketch.entities:
                        reached.add(eid)
                        sketch.entities[eid] = transformed(sketch.entities[eid], sim, eid)
                        grown = True


def _moved(a: Entity, b: Entity) -> bool:
    here, there = a.points(), b.points()
    return here.keys() != there.keys() or any(math.dist(here[role], there[role]) > MOVED for role in here)


def _sources_first(links: list) -> list:
    """Offset links in an order that seats a source before its own copies: a copy chain offset again (X15's review)."""
    from jjcad.core.sketch.offset import members

    ordered: list = []
    pending = list(links)
    while pending:
        made = {copy for link in pending for copy in members(link)[1]}
        ready = [link for link in pending if not made & set(members(link)[0])] or pending
        ordered += ready
        pending = [link for link in pending if link not in ready]
    return ordered


def seat_dragged(sketch: Sketch, selection: Sequence[str], moved: Collection[str], start: dict[str, Entity]) -> None:
    """Before the held solve of a move with no turn: an offset source the ``selection`` drags along by its joints, not
    itself among the ``moved`` (the selection and its partners), takes its copies with it. The solve would start each
    copy from where it stood, so a source dragged past that place put the copy on the far side, which the link cannot
    meet (S166). Where the sources go from ``start``, the entities before the move, comes from a first solve of a trial
    sketch without the links, the selection held; the copies are then seated at the link's distance, as ``offset.seat``
    does for a new distance, sources before their copies. A fixed copy stays: a Fix pins what it finds, so seating it would
    take the Fix along. A cleaned link (KB A18), a copy that would collapse or a first solve that fails stays where it stood
    for the held solve, the side check in ``fits`` and the caller's judging what comes of it."""
    from jjcad.core.sketch.offset import members, one_to_one, seat_copies

    part = holding(sketch, selection)  # only the pieces holding the selection: never a large piece beside it (E14d)
    links = [c for c in part.constraints.values() if c.type == "offset" and one_to_one(c) and not set(members(c)[0]) <= set(moved)]
    if not links:
        return
    trial = part.copy()
    for link in links:
        trial.drop_constraint(link.id)
    held = [eid for eid in dict.fromkeys(selection) if eid in trial.entities]
    backend = build_backend(trial, held=held)
    for eid in held:
        backend.hold_entity(eid)
    if stuck(trial, held, backend) or backend.solve(probe=False, diagnose=False).status != "ok":
        return
    write_back(trial, backend)
    keep = {*selection, *fixed_entities(sketch)}
    seated: set[str] = set()
    for link in _sources_first(links):
        sources, copies, _of = members(link)
        dragged = [s for s in sources if s not in moved and s not in seated and s in trial.entities and _moved(start[s], trial.entities[s])]
        if not dragged and not seated & set(sources):
            continue
        sketch.entities.update({s: trial.entities[s] for s in dragged})
        if seat_copies(sketch, link, float(link.params.get("distance", 0.0)), keep=keep, whole=True):
            seated |= set(copies) - keep


def links_off_their_side(sketch: Sketch) -> set[str]:
    """The offset links whose copies are not on the side they were made on (``offset.on_its_side``): a Rotate or an older
    file can leave one, and a solve reads it ok. Read before a move, so the move answers only for what it changes."""
    from jjcad.core.sketch.offset import on_its_side

    return {c.id for c in sketch.constraints.values() if c.type == "offset" and not on_its_side(sketch, c)}


def fits(sketch: Sketch, selection: Sequence[str], off_side: Collection[str] = ()) -> bool:
    """Whether the rest can be solved with the (already rewritten) selection held where it is, every constraint
    met and no offset link off its side but those in ``off_side``: a held move's trial, without a diagnosis (X15). Only
    the pieces holding the selection are solved (item E14d, decision 534): a piece beside them is untouched by the move,
    and a 2,000-segment free outline beside a held-short translate was solved whole at each of up to 40 shares (P100)."""
    part = holding(sketch, selection)
    held = [eid for eid in dict.fromkeys(selection) if eid in part.entities]
    backend = build_backend(part, held=held)  # a held copy keeps its pattern's ties (E14)
    for eid in held:
        backend.hold_entity(eid)
    if stuck(part, held, backend) or backend.solve(probe=False, diagnose=False).status != "ok":
        return False
    known = items(part)
    if not all(error <= RESIDUAL for cid, error in backend.residuals().items() if cid in known):
        return False
    solved = part.copy()
    write_back(solved, backend)
    return links_off_their_side(solved) <= set(off_side)


class _Pieces(NamedTuple):
    """A held solve past the bound, piece by piece (``_held_pieces``): the round's reading and what writes it back."""

    status: str
    conflicting: list[str]
    left_out: bool  # a diagnosed piece's solve that met its equations only by leaving some out (``SolveResult.unmet``)
    unmet: list[str]  # each piece's constraints and dimensions its own solve left unmet
    solved: list[tuple[Sketch, SketchSolverBackend]]  # each solved piece's own sketch and backend


def _held_pieces(sketch: Sketch, held: Sequence[str]) -> _Pieces:
    """A held solve past the bound (item E14, decision 469 (a)), piece by piece as ``solve._solve`` solves a sketch: the
    pieces share no equation (decision 104). Each piece is loaded alone, its held entities held. One under the bound is
    solved with its diagnosis, as the whole copy is under it. One past it is solved without one, as the full path's gate
    solves a piece too large to diagnose at each change, and solved again with its diagnosis only when that solve is not
    ok, its answer taken, as the gated full path takes a failed quick solve's (round 7, major 2). ``settle`` gives it only
    the pieces that hold the selection (``holding``, item E14d): a large free outline beside it is never loaded. Before,
    the whole copy was solved undiagnosed and then diagnosed again whole, or each piece holding a held entity diagnosed at
    any size (session PP40's review rounds 5 and 6), and only the conflicts were taken from a diagnosed solve, never its
    result (round 6, major 2)."""
    known = items(sketch)
    results, unmet, solved = [], [], []
    for piece in solve_module._split(sketch):
        mine = [eid for eid in held if eid in piece.entities]
        part = Sketch(dict(sketch.plane))
        part.entities.update((eid, sketch.entities[eid]) for eid in piece.entities)
        part.constraints.update((c.id, c) for c in piece.constraints)
        part.dimensions.update((d.id, d) for d in piece.dimensions)

        def load(part=part, mine=mine):
            backend = build_backend(part, held=mine)
            for eid in mine:
                backend.hold_entity(eid)
            return backend

        backend = load()
        if backend.diagnosis_work() > solve_module.COUNT_LIMIT:
            result = backend.solve(probe=False, diagnose=False)
            if result.status != "ok":  # as the gated full path takes a quick solve that fails: diagnosed, its answer taken
                backend = load()
                result = backend.solve(probe=False, diagnose=True)
        else:
            result = backend.solve(probe=False, diagnose=True)
        results.append(result)
        solved.append((part, backend))
        unmet += [cid for cid, error in backend.residuals().items() if error > RESIDUAL and cid in known]
    statuses = {r.status for r in results}
    status = "failed" if "failed" in statuses else "degenerate" if "degenerate" in statuses else "ok"
    return _Pieces(status, [c for r in results for c in r.conflicting], any(r.unmet for r in results), unmet, solved)


def settle(sketch: Sketch, selection: Sequence[str], drop: bool = True, what: str = "change", followed: dict[str, Entity] | None = None) -> SettleResult:
    """Hold the (already rewritten) ``selection`` where it is and solve the rest; with ``drop``, the crossing
    constraints the solve cannot keep go, round by round, until it solves, and the solved rest is written back.
    Raises ``SketchError`` when the solve names nothing crossing (``what`` names the operation in the message). Only
    the pieces holding the selection are loaded and solved (item E14d, decision 534): a piece beside it is left as it
    stands, met or not, as the change leaves it. ``followed`` (``follow_offsets``' answer): what was moved along with the
    selection, put back where a drop unties it."""
    held = [i for i in dict.fromkeys(selection) if i in sketch.entities]
    followed = dict(followed or {})
    dropped: list[str] = []
    for rounds in range(1, MAX_ROUNDS + 1):
        # only the pieces holding the selection (item E14d, decision 534): the rest is untouched by the change
        part = holding(sketch, held)
        backend = build_backend(part, held=held)
        for eid in held:
            backend.hold_entity(eid)
        known = items(part)
        # S244 (4) (b): a crossing constraint between two constant sides, unmet as they stand, that a solve of it alone
        # does not keep (``stuck``, S247) is dropped as a round's crossing constraint is, before the piece's held solve
        # (with it, a 2,000-segment piece's held solve ran more than 600 s in PlaneGCS's DogLeg, on a system it cannot meet)
        gone = stuck(part, held, backend)
        if gone:
            if not drop:  # the held solve's own word: "unmet" where every side is held (PlaneGCS skips such an
                # equation and says ok, KB A5 and A6), "failed" where a Fix holds a side (its equations conflict)
                fixed = [r for cid in gone for r in known[cid].refs if r != ORIGIN and r not in AXES and part.entity_of(r) not in held]
                return SettleResult("failed" if fixed else "unmet", dropped, rounds)
            for cid in gone:
                dropped += _drop(sketch, cid)
            _put_back(sketch, held, followed)
            continue
        # Past the bound (item E14, decision 469 (a)) the copy is solved piece by piece, none diagnosed where the full
        # path's gate would not diagnose it (``_held_pieces``): two diagnoses of a 2,000-segment free outline beside the
        # selection were 2 x 31.9 s on the window's thread (Mr. Hamilton's FAIL of session PP39). The window runs a
        # relocation whose held pieces include one past the bound in a worker (``held_past_bound``, item E14d).
        if backend.diagnosis_work() > solve_module.COUNT_LIMIT:
            pieces = _held_pieces(part, held)
            status, conflicting, left_out, unmet, solved = pieces.status, pieces.conflicting, pieces.left_out, pieces.unmet, pieces.solved
        else:
            result = backend.solve(probe=False, diagnose=True)
            status, conflicting, left_out, solved = result.status, result.conflicting, result.unmet, [(part, backend)]
            unmet = [cid for cid, error in backend.residuals().items() if error > RESIDUAL and cid in known]
        if status == "ok" and not unmet:
            for piece, solver in solved:
                write_back(piece, solver)
                # what the write-back put in a piece's own tables (a re-fitted offset copy) is the sketch's
                sketch.entities.update(piece.entities)
            return SettleResult("ok", dropped, rounds)
        # A solve that says "ok" with a constraint unmet: PlaneGCS skips a constraint whose parameters are all held
        # when nothing else is free (KB A5, A6), so a Horizontal on a turned line reads "ok" with nothing named when
        # the selection is the whole sketch (item 9's smoke run); the residuals judge an "ok" solve too. Since item
        # E22 the backend judges every solve so and calls that one failed, ``unmet``: the same case, the same word here.
        if not drop:
            return SettleResult("unmet" if status == "ok" or left_out else status, dropped, rounds)
        named = [cid for cid in conflicting if cid in known]
        crossing = [cid for cid in named if is_boundary(sketch, cid, held)]
        if not crossing:  # the second judge: each constraint's residual after the held solve
            named = unmet
            crossing = [cid for cid in named if is_boundary(sketch, cid, held)]
        if not crossing:
            words = describe_constraints(sketch, named) if named else "its constraints"
            raise SketchError(f"The {what} cannot be made: {words} cannot be kept")
        for cid in crossing:
            dropped += _drop(sketch, cid)
        _put_back(sketch, held, followed)
    raise SketchError(f"The {what} cannot be made: the sketch did not settle in {MAX_ROUNDS} rounds")


def _drop(sketch: Sketch, cid: str) -> list[str]:
    """A crossing constraint or dimension dropped: every ID removed with it (an offset link's dimension)."""
    if cid in sketch.constraints:
        return sketch.drop_constraint(cid)
    if cid in sketch.dimensions:
        del sketch.dimensions[cid]
        return [cid]
    return []


_KEPT = threading.local()  # while a relocation runs (``kept_pieces``): its sketch, the ids its split was made for, the split


@contextmanager
def kept_pieces(sketch: Sketch) -> Iterator[None]:
    """While a Move or a Scale runs, ``holding`` splits ``sketch`` once and again only when its entities, constraints or
    dimensions change (a round's drop): split at every held solve, a held-short translate beside an 8,000-segment import
    split it 63 times, 2.9 s of the window's thread (item-check's round 1, row 9, S247)."""
    before = getattr(_KEPT, "now", None)
    _KEPT.now = [sketch, None, None]
    try:
        yield
    finally:
        _KEPT.now = before


def _split_of(sketch: Sketch) -> list:
    kept = getattr(_KEPT, "now", None)
    if kept is None or kept[0] is not sketch:
        return solve_module._split(sketch)
    ids = (tuple(sketch.entities), tuple(sketch.constraints), tuple(sketch.dimensions))
    if kept[1] != ids:
        kept[1], kept[2] = ids, solve_module._split(sketch)
    return kept[2]


def holding(sketch: Sketch, held: Collection[str]) -> Sketch:
    """The pieces of ``sketch`` that hold any of ``held``, as a sketch of their own sharing its objects, each in the
    sketch's order (item E14d, decision 534): the pieces share no equation (decision 104), so a relocation solves only
    these and leaves a piece beside them as it stands. Only the pieces' ids are read from the split, so one kept while a
    relocation runs (``kept_pieces``) serves however its entities are rewritten."""
    wanted = set(held)
    pieces = [piece for piece in _split_of(sketch) if wanted.intersection(piece.entities)]
    entities = {eid for piece in pieces for eid in piece.entities}
    named = {item.id for piece in pieces for item in (*piece.constraints, *piece.dimensions)}
    part = Sketch(dict(sketch.plane))
    part.entities.update((eid, entity) for eid, entity in sketch.entities.items() if eid in entities)
    part.constraints.update((cid, c) for cid, c in sketch.constraints.items() if cid in named)
    part.dimensions.update((did, d) for did, d in sketch.dimensions.items() if did in named)
    return part


def stuck(sketch: Sketch, held: Collection[str], backend: SketchSolverBackend) -> list[str]:
    """S244 (4) (b): the crossing constraints and driving dimensions (``is_boundary``) whose every reference is a
    constant, unmet as they stand, and that a solve of it alone does not keep (``_kept_alone``): a held solve that
    loads one can only fail, and past the bound PlaneGCS's DogLeg spent more than 600 s failing on one (a line moved
    off the fixed arc it is joined to, at 2,000 segments). A reference is a constant when it is the origin or an axis,
    or its entity is held (the selection, held where the change put it) or fixed whole, or it is a point a Fix names.
    Read from the loaded ``backend``'s residuals where the geometry stands, then each confirmed by its own small solve."""
    inside = set(held)
    fixed = {ref for c in sketch.constraints.values() if c.type == "fix" for ref in c.refs}

    def constant(ref: str) -> bool:
        if ref == ORIGIN or ref in AXES:
            return True
        if ref in sketch.constraints or ref in sketch.dimensions:
            return False
        owner = sketch.entity_of(ref)
        return owner in inside or owner in fixed or ref in fixed

    candidates = [cid for cid, item in items(sketch).items() if item.refs and all(constant(r) for r in item.refs) and is_boundary(sketch, cid, inside)]
    if not candidates:
        return []
    errors = backend.residuals()
    unmet = [cid for cid in candidates if errors.get(cid, 0.0) > RESIDUAL]
    if not unmet:
        return []
    # an item may carry a free parameter of its own (an offset link with no driving dimension keeps its distance free;
    # Equal, a slot, a polygon, a pattern have helpers too), so unmet where it stands is not yet unkeepable: each is
    # confirmed by a solve of it alone (item-check's round 1, Mr. Hamilton's FAIL, S247), the sketch read once for all
    # of them (S248 (5): read again for each, a Rotate of 1,000 lines each held level or plumb spent 156.3 ms on it)
    index = _AloneIndex(sketch, inside)
    return [cid for cid in unmet if not _kept_alone(sketch, cid, inside, index)]


class _AloneIndex:
    """What ``_kept_alone`` reads of a sketch, read once for every candidate of one ``stuck`` (S248 (5)): the items by id,
    each entity's place in the sketch's order, the driving dimensions naming each item (an offset link's distance; no
    constraint names an item, ``Sketch._check_refs``), the Fixes on each entity, and the entities a Fix holds whole."""

    def __init__(self, sketch: Sketch, held: Collection[str]) -> None:
        self.known = items(sketch)
        self.place = {key: k for table in (sketch.entities, sketch.constraints, sketch.dimensions) for k, key in enumerate(table)}
        self.naming: dict[str, set[str]] = {}
        self.fixes: dict[str, set[str]] = {}
        for c in sketch.constraints.values():
            if c.type == "fix":
                for eid in {sketch.entity_of(r) for r in c.refs}:
                    self.fixes.setdefault(eid, set()).add(c.id)
        for d in sketch.dimensions.values():
            for ref in d.refs:
                if ref in self.known and not d.driven:
                    self.naming.setdefault(ref, set()).add(d.id)
        self.constant = {*held, *(ref for c in sketch.constraints.values() if c.type == "fix" for ref in c.refs if ref in sketch.entities)}


def _kept_alone(sketch: Sketch, cid: str, held: Collection[str], index: _AloneIndex | None = None) -> bool:
    """Whether a solve can keep the crossing item ``cid`` with its own entities where they stand: the entities it names,
    the held ones and those a Fix holds whole held, the Fixes on them, the item and every driving dimension that names it
    (an offset link's), loaded alone and solved without a diagnosis; a few unknowns, so its failure costs nothing like
    the piece's (S247). A fixed entity is held as the piece's solve holds it: loaded free under its Fix's equations, the
    offset link of a fixed 80-segment outline's whole copy took 3.7 s a solve, at each of a held-short translate's 40
    shares (S248 (5))."""
    index = index or _AloneIndex(sketch, held)
    item = index.known[cid]
    mine = {sketch.entity_of(r) for r in item.refs if r != ORIGIN and r not in AXES} & sketch.entities.keys()
    # the item, what names it (a driving dimension of an offset link), and the Fixes on its entities alone
    chosen = {cid, *index.naming.get(cid, ())}
    chosen |= {fid for eid in mine for fid in index.fixes.get(eid, ()) if all(sketch.entity_of(r) in mine for r in sketch.constraints[fid].refs)}
    owners = sorted(mine, key=index.place.__getitem__)  # each table in the sketch's own order, as the piece loads it
    part = Sketch(dict(sketch.plane))
    part.entities.update((eid, sketch.entities[eid]) for eid in owners)
    part.constraints.update((k, sketch.constraints[k]) for k in sorted(chosen & sketch.constraints.keys(), key=index.place.__getitem__))
    part.dimensions.update((k, sketch.dimensions[k]) for k in sorted(chosen & sketch.dimensions.keys(), key=index.place.__getitem__))
    part = part.copy()  # nothing of the sketch's own objects in the trial
    still = [eid for eid in owners if eid in index.constant]
    try:
        alone = build_backend(part, held=[eid for eid in owners if eid in held])
        for eid in still:
            alone.hold_entity(eid)
        if alone.solve(probe=False, diagnose=False).status != "ok":
            return False
    except SolverError as exc:
        # an item whose own form needs a joint it does not load alone (a Curvature or a Tangent read at a spline's end,
        # the ends a move parted) is not kept: where that joint is between constants it is a crossing item dropped with
        # it, as the residual judge dropped both before (item-check's round 2, the reviewer's blocker, S248)
        if apart_of(exc) is None:
            raise
        return False
    return alone.residuals().get(cid, 0.0) <= RESIDUAL


def held_past_bound(sketch: Sketch, selection: Collection[str]) -> list[str] | None:
    """The entities of the pieces holding ``selection`` when one of them, loaded with the selection held as a relocation
    holds it, would pass ``COUNT_LIMIT``; None when none does (item E14d, decision 534). Past it the window runs the
    whole relocation in the ``sketch.judge`` worker; under it the pieces holding the selection solve at once."""
    wanted = [eid for eid in dict.fromkeys(selection) if eid in sketch.entities]
    found: list[str] = []
    past = False
    for piece in solve_module._split(sketch):
        mine = [eid for eid in wanted if eid in piece.entities]
        if not mine:
            continue
        found.extend(piece.entities)
        if past:
            continue
        part = Sketch(dict(sketch.plane))
        part.entities.update((eid, sketch.entities[eid]) for eid in piece.entities)
        part.constraints.update((c.id, c) for c in piece.constraints)
        part.dimensions.update((d.id, d) for d in piece.dimensions)
        backend = build_backend(part, held=mine)
        for eid in mine:
            backend.hold_entity(eid)
        past = backend.diagnosis_work() > solve_module.COUNT_LIMIT
    return found if past else None


__all__ = [
    "FRAME_TYPES", "MAX_ROUNDS", "RESIDUAL", "SettleResult", "fits", "fixed_entities", "follow_joints", "follow_offsets", "held_past_bound", "holding", "is_boundary",
    "items", "kept_pieces", "links_off_their_side", "offset_partners", "seat_dragged", "settle", "stuck",
]  # fmt: skip
