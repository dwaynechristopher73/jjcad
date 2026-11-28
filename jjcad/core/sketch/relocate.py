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
from collections.abc import Collection, Sequence
from typing import NamedTuple

from jjcad.core.sketch.describe import describe_constraints
from jjcad.core.sketch import solve as solve_module
from jjcad.core.sketch.model import Entity, Sketch, SketchError
from jjcad.core.sketch.solve import build_backend, write_back
from jjcad.solver.backend import AXES, ORIGIN, SketchSolverBackend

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


def follow_offsets(sketch: Sketch, selection: Sequence[str], sim) -> list[str]:
    """Before the held solve: each offset partner of the selection (a source's copy, a copy's source) that is not
    selected itself and not fixed goes where ``sim`` takes the selection, so each source and its copy are where
    the link's form (KB A18) is read from, as the link holds them (X15: with A1 scaled and its copy A2 left
    behind, A2's open end read as cut elsewhere and came loose). The solve then sets the distance, which the
    link's dimension holds. Returns the entities moved."""
    from jjcad.core.sketch.offset import members
    from jjcad.core.sketch.transform import transformed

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
    for eid in partners:
        sketch.entities[eid] = transformed(sketch.entities[eid], sim, eid)
    return partners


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

    links = [c for c in sketch.constraints.values() if c.type == "offset" and one_to_one(c) and not set(members(c)[0]) <= set(moved)]
    if not links:
        return
    trial = sketch.copy()
    for link in links:
        trial.drop_constraint(link.id)
    backend = build_backend(trial, held=selection)
    for eid in dict.fromkeys(selection):
        if eid in trial.entities:
            backend.hold_entity(eid)
    if backend.solve(probe=False, diagnose=False).status != "ok":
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
    met and no offset link off its side but those in ``off_side``: a held move's trial, without a diagnosis (X15)."""
    backend = build_backend(sketch, held=selection)  # a held copy keeps its pattern's ties (E14)
    for eid in dict.fromkeys(selection):
        if eid in sketch.entities:
            backend.hold_entity(eid)
    if backend.solve(probe=False, diagnose=False).status != "ok":
        return False
    known = items(sketch)
    if not all(error <= RESIDUAL for cid, error in backend.residuals().items() if cid in known):
        return False
    solved = sketch.copy()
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
    ok, its answer taken, as the gated full path takes a failed quick solve's (round 7, major 2); one that holds nothing of
    the selection and stands where its equations meet (a large free outline beside it) is left as it stands. Before, the whole copy was solved undiagnosed
    and then diagnosed again whole, or each piece holding a held entity diagnosed at any size (session PP40's review
    rounds 5 and 6), and only the conflicts were taken from a diagnosed solve, never its result (round 6, major 2)."""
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
            if not mine and backend.settled():
                continue  # untouched by the change and standing where its equations meet: nothing to solve or write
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


def settle(sketch: Sketch, selection: Sequence[str], drop: bool = True, what: str = "change") -> SettleResult:
    """Hold the (already rewritten) ``selection`` where it is and solve the rest; with ``drop``, the crossing
    constraints the solve cannot keep go, round by round, until it solves, and the solved rest is written back.
    Raises ``SketchError`` when the solve names nothing crossing (``what`` names the operation in the message)."""
    held = [i for i in dict.fromkeys(selection) if i in sketch.entities]
    dropped: list[str] = []
    for rounds in range(1, MAX_ROUNDS + 1):
        backend = build_backend(sketch, held=held)
        for eid in held:
            backend.hold_entity(eid)
        # Past the bound (item E14, decision 469 (a)) the copy is solved piece by piece, none diagnosed where the full
        # path's gate would not diagnose it (``_held_pieces``): two diagnoses of a 2,000-segment free outline beside the
        # selection were 2 x 31.9 s on the window's thread (Mr. Hamilton's FAIL of session PP39).
        known = items(sketch)
        if backend.diagnosis_work() > solve_module.COUNT_LIMIT:
            pieces = _held_pieces(sketch, held)
            status, conflicting, left_out, unmet, solved = pieces.status, pieces.conflicting, pieces.left_out, pieces.unmet, pieces.solved
        else:
            result = backend.solve(probe=False, diagnose=True)
            status, conflicting, left_out, solved = result.status, result.conflicting, result.unmet, [(sketch, backend)]
            unmet = [cid for cid, error in backend.residuals().items() if error > RESIDUAL and cid in known]
        if status == "ok" and not unmet:
            for part, solver in solved:
                write_back(part, solver)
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
            if cid in sketch.constraints:
                dropped += sketch.drop_constraint(cid)
            elif cid in sketch.dimensions:
                del sketch.dimensions[cid]
                dropped.append(cid)
    raise SketchError(f"The {what} cannot be made: the sketch did not settle in {MAX_ROUNDS} rounds")


__all__ = ["FRAME_TYPES", "MAX_ROUNDS", "RESIDUAL", "SettleResult", "fits", "fixed_entities", "follow_joints", "follow_offsets", "is_boundary", "items", "links_off_their_side", "seat_dragged", "settle"]
