"""Build the solver system from a ``Sketch``, run it and write the result back.

``solve_sketch`` returns a ``SolveReport``: the status, the degrees of
freedom, the conflicting and redundant constraint IDs, the degenerate
entities, the per-entity constrained flags (for the colouring) and a
plain-English message naming the culprits. On a good solve the coordinates
go back into the entities and driven dimensions take their measured value;
on a failed or degenerate solve nothing is written (rule: never commit
invalid geometry).

Each independent connected piece is solved and diagnosed on its own backend
(decision 104, chunk 6 item X1): entities joined by a constraint or a
dimension are one piece (an offset distance joins its link's curves; the
sketch origin and axes join nothing, each backend makes its own fixed copy).
The pieces share no equation, so the dof is their sum and their conflicts and
redundancies are the whole sketch's (the spike ``tools/spikes/sketch_import_pieces.py``
ran its prototype of this split on 191 solver cases and sketches, every outcome
the same; ``tests/unit/sketch/test_pieces.py`` holds this code to one backend's
reports; a failed solve's dof is the one exception, S115), while the diagnosis,
which grows about cubically with the equations, runs on each piece's few: 500
free slots of four segments solve in 0.15 s against 52.7 s on one backend. The
probes share one 50 ms budget, spent by the probes' own time. One large free
piece still costs its own diagnosis (47 s at 2,000 segments): the split cannot
help it (S115, an open known issue).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Iterable, NamedTuple

from jjcad.core.errors import said
from jjcad.core.sketch.check import REACH, past_reach, reach_words
from jjcad.core.sketch.describe import conflict_words, report_message
from jjcad.core.sketch.dimensions import SETTING_DIMENSIONS, apply_setting_dimensions, measure, solver_value
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.offset import after_solve, inherit_flags, seat
from jjcad.core.sketch.model import Arc, Circle, Constraint, Dimension, Sketch, SketchError
from jjcad.core.sketch.orientation import FLIP_WORDS, changing, follow, put_back, signature, sides, size_of, snapshot, turned
from jjcad.solver.backend import AXES, DEFAULT_PROBE_BUDGET_S, ORIGIN, SketchSolverBackend, SolveResult, SolverError, create_backend


@dataclass
class SolveReport:
    status: str  # "ok", "failed", "degenerate", "empty"
    dof: int = 0
    conflicting: list[str] = field(default_factory=list)
    redundant: list[str] = field(default_factory=list)
    partially_redundant: list[str] = field(default_factory=list)
    degenerate: list[str] = field(default_factory=list)
    constrained: dict[str, bool] = field(default_factory=dict)  # entity ID -> fully determined
    probe_complete: bool = True  # False: the constrained probe hit its budget, the colouring is partial
    seconds: float = 0.0
    probe_seconds: float = 0.0
    message: str = ""  # plain English: what is wrong, naming the culprits in words (core.sketch.describe)
    conflict_words: str = ""  # the conflicting constraints in words, for the status label
    flipped: bool = False  # failed because the new values are reached only by flipping the sketch over (item E10)
    reach: str = ""  # failed because a place or a size would lie past the sketch's reach: the words, coded (item E25)
    closed: list[str] = field(default_factory=list)  # the arcs among ``degenerate`` the solution closes into a full circle (item E27)
    holding: dict[str, tuple[str, str]] = field(default_factory=dict)  # each Tangent and Curvature holding two touching points: the points (``SolveResult.holding``)

    @property
    def ok(self) -> bool:
        return self.status in ("ok", "empty")

    @property
    def fully_constrained(self) -> bool:
        """An empty sketch counts as constrained (reference section 3)."""
        return self.ok and self.dof == 0

    def label(self, sketch_name: str) -> str:
        """The status bar text (a JJ CAD addition, plan departure 1.2)."""
        if self.status == "failed" and self.conflicting:
            return f"{sketch_name}: Over-constrained: {self.conflict_words or conflict_text(self.conflicting)}"
        if self.status == "degenerate" or self.flipped:
            return f"{sketch_name}: {self.message}"
        if self.fully_constrained:
            return f"{sketch_name}: Fully constrained"
        unit = "degree" if self.dof == 1 else "degrees"
        return f"{sketch_name}: {self.dof} {unit} of freedom"


def conflict_text(ids: list[str]) -> str:
    """The fallback wording by ID, for a report built without a sketch."""
    if len(ids) == 1:
        return f"{ids[0]} cannot be satisfied"
    *others, last = ids
    return f"{last} conflicts with {', '.join(others)}"


def word_report(report: SolveReport, sketch: Sketch, picked=(), format_length=None) -> SolveReport:
    """Write the report's message and conflict words in plain English,
    relative to ``picked`` and in the document's unit (``format_length``);
    the editor calls this again with what it knows."""
    if report.flipped:  # the solve found the values, on the sketch's mirror side only (item E10)
        report.message, report.conflict_words = FLIP_WORDS, ""
        return report
    if report.reach:  # a place or a size past the sketch's reach (item E25, decision 365): its own coded words
        report.message, report.conflict_words = report.reach, ""
        return report
    report.message = report_message(sketch, report.status, report.conflicting, report.degenerate, report.redundant, picked, format_length, report.closed)
    report.conflict_words = conflict_words(sketch, report.conflicting, picked, format_length) if report.conflicting else ""
    return report


def _owners(sketch: Sketch, refs: list[str]) -> list[str]:
    """The entities a constraint's or a dimension's references name (an offset distance names its link, whose
    curves it joins; the origin and the axes name none)."""
    out: list[str] = []
    for ref in refs:
        if ref == ORIGIN or ref in AXES:
            continue
        link = sketch.constraints.get(ref)
        if link is not None:
            out += _owners(sketch, link.refs)
        else:
            out.append(sketch.entity_of(ref))
    return out


class _Piece(NamedTuple):
    entities: list[str]
    constraints: list[Constraint]
    dimensions: list[Dimension]


def _split(sketch: Sketch) -> list[_Piece]:
    """The pieces with the constraints and dimensions each holds, in one pass over each (a pass per piece took
    0.7 s at 500 pieces in X1's spike). A constraint naming no entity of the sketch goes with the first piece,
    where the backend refuses it as it did before the split."""
    parent = {e: e for e in sketch.entities}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    items = [*sketch.constraints.values(), *sketch.dimensions.values()]
    owners = [[e for e in _owners(sketch, item.refs) if e in parent] for item in items]
    for named in owners:
        for other in named[1:]:
            a, b = find(named[0]), find(other)
            if a != b:
                parent[b] = a
    out: dict[str, _Piece] = {}
    for e in sketch.entities:
        out.setdefault(find(e), _Piece([], [], [])).entities.append(e)
    if not out:
        return []
    first = next(iter(out.values()))
    for item, named in zip(items, owners):
        piece = out[find(named[0])] if named else first
        if isinstance(item, Constraint):
            piece.constraints.append(item)
        else:
            piece.dimensions.append(item)
    return list(out.values())


def pieces(sketch: Sketch) -> list[list[str]]:
    """The sketch's independent connected pieces (decision 104): entities joined by a constraint or a dimension,
    each piece in the sketch's order, the pieces in the order of their first entity."""
    return [piece.entities for piece in _split(sketch)]


def build_backend(sketch: Sketch, backend: SketchSolverBackend | None = None) -> SketchSolverBackend:
    """Load every entity, constraint and dimension of ``sketch`` into a backend."""
    return _load(backend or create_backend(), sketch, list(sketch.entities), sketch.constraints.values(), sketch.dimensions.values())


def _load(backend: SketchSolverBackend, sketch: Sketch, entities: Iterable[str], constraints: Iterable[Constraint], dimensions: Iterable[Dimension]) -> SketchSolverBackend:
    for entity_id in entities:
        entity = sketch.entities[entity_id]
        try:
            spec = spec_of(entity)
        except SketchError as exc:
            raise SolverError(str(exc)) from None
        spec.add_to_solver(backend, entity)
    for constraint in constraints:
        backend.add_constraint(constraint.id, constraint.type, constraint.refs, params=constraint.params)
    for dimension in dimensions:
        # A driven dimension adds no equation and is measured in core afterwards: loaded
        # as a free parameter with a stale value it pulls the geometry (chunk 3 spike). A text
        # height holds no geometry: apply_setting_dimensions sets it before the solve.
        if not dimension.driven and dimension.type not in SETTING_DIMENSIONS:
            backend.add_constraint(dimension.id, dimension.type, dimension.refs, solver_value(dimension), driving=True)
    return backend


def write_back(sketch: Sketch, backend: SketchSolverBackend, refit: bool = True) -> bool:
    """The solved coordinates into the entities; then each offset link's distance follows the solver and its
    constant copies are re-fitted from the solved sources (chunk 5 item 5). True when a copy changed, so the
    caller seats the joints on it with one more solve."""
    for entity in sketch.entities.values():
        spec_of(entity).read_from_solver(backend, entity)
    changed = after_solve(sketch, backend) if refit else False
    measure_driven(sketch)
    return changed


class _Links:
    """The pieces' backends as one for ``after_solve``: an offset link's distance from the backend that holds it."""

    def __init__(self, by_link: dict[str, SketchSolverBackend]) -> None:
        self._by_link = by_link

    def offset_distance(self, link_id: str) -> float:
        return self._by_link[link_id].offset_distance(link_id)  # type: ignore[attr-defined]


def _write_pieces(sketch: Sketch, solved: list[tuple[_Piece, SketchSolverBackend]]) -> bool:
    """``write_back`` for the pieces: each entity from its piece's backend, then the offset links once."""
    by_link: dict[str, SketchSolverBackend] = {}
    for piece, backend in solved:
        for entity_id in piece.entities:
            entity = sketch.entities[entity_id]
            spec_of(entity).read_from_solver(backend, entity)
        by_link.update((link.id, backend) for link in piece.constraints if link.type == "offset")
    changed = after_solve(sketch, _Links(by_link))
    measure_driven(sketch)
    return changed


def _merge(results: list[SolveResult]) -> SolveResult:
    """The pieces' results as the sketch's: failed when one failed, degenerate when one collapsed, the dof their
    sum; the constrained flags only when every piece solved (a failed solve probes nothing)."""
    status = "failed" if any(r.status == "failed" for r in results) else "degenerate" if any(r.status == "degenerate" for r in results) else "ok"
    return SolveResult(
        status, sum(r.dof for r in results),
        [c for r in results for c in r.conflicting], [c for r in results for c in r.redundant],
        [c for r in results for c in r.partially_redundant], [e for r in results for e in r.degenerate],
        {k: v for r in results for k, v in r.constrained.items()} if status == "ok" else {},
        all(r.probe_complete for r in results), sum(r.seconds for r in results), sum(r.probe_seconds for r in results),
        closed=[e for r in results for e in r.closed], holding={c: points for r in results for c, points in r.holding.items()},
    )


def _try_again(sketch: Sketch, piece: _Piece, backend: SketchSolverBackend, failed: SolveResult, probe: bool, budget: float) -> tuple[SketchSolverBackend, SolveResult]:
    """A piece's failed solve tried again with the backend's other algorithms in turn (item E22, decision 353:
    FreeCAD's practice in ``Sketch::internalSolve``): each on a fresh backend loaded from the sketch, which a failed
    solve never writes to, so each starts where the first did. The first that solves is taken, the backend judging
    it by every equation; when none does, the first solve's failure stands with its own conflict named."""
    for algorithm in backend.second_tries():
        other = _load(create_backend(), sketch, *piece)
        again = other.solve(probe=probe, probe_budget_s=budget, algorithm=algorithm)
        if again.status == "ok":
            return other, again
    return backend, failed


def _seat_again(sketch: Sketch) -> None:
    """A re-fitted offset copy moved: one more solve, without a diagnosis, seats the joints on it."""
    backend = build_backend(sketch)
    if backend.solve(probe=False, diagnose=False).status == "ok":
        write_back(sketch, backend, refit=False)


def measure_driven(sketch: Sketch) -> None:
    """Driven dimensions show the measured value (reference 10.3)."""
    for dimension in sketch.dimensions.values():
        if dimension.driven:
            try:
                dimension.value = measure(sketch, dimension)
            except SketchError:
                pass


def solve_sketch(sketch: Sketch, write: bool = True, probe: bool = True, previous: SolveReport | None = None, keep_sides: bool = False) -> SolveReport:
    """Solve ``sketch`` in place (unless ``write`` is False) and report. The
    backend diagnoses again at the solution, so the dof and the redundant
    list are those of the solved geometry (a second Collinear on the same
    lines reads redundant only there).

    With ``previous`` (the report of the same sketch before a value-only
    change: a dimension or parameter edit), the solve runs without a
    diagnosis or the constrained probe and the dof, the redundancy and
    the per-entity flags are carried over, since a value change leaves
    them alone (chunk 3 spike: the diagnosis costs 0.9 s at 400 dimensions
    against a few milliseconds for the solve). A failed value-only solve
    falls back to the full solve so the conflict is named.

    With ``keep_sides`` (a solve from geometry the sketch was solved to, whose dimensions' values may since have
    changed: a dimension's or a parameter's edit, the params read back after one), a solve that turns the sketch
    over is not taken (item E10, ``core.sketch.orientation``): when the direct solve changed a side the geometry
    had, the edit is solved again in steps from the values the geometry held; when no stepped solve keeps the sides
    the report is ``failed`` and ``flipped``, its message "the new value would flip the sketch over", and the
    geometry is left as it was.

    The sketch's reach (item E25, decision 365): a sketch holding a place or a size past ``REACH_MM`` from its
    origin (a point, a radius, a line's length, a length dimension's value) is not solved, and one the solve put
    there is refused: the report is ``failed`` with ``reach``, its message the plain sentence coded ``sketch.reach``,
    so the commit that asked for it is refused before anything changes. The solved places stay in ``sketch`` (no copy
    is kept on the way): the editor's refusal reads its working copy again, the rebuild builds the stored geometry,
    and ``Session.push`` takes back a step whose rebuild left a sketch past it."""
    far = past_reach(sketch)
    if far:
        return _past_reach(sketch, previous, far)
    if keep_sides and write and sketch.entities:
        values = changing(sketch)
        report = _solve_keeping_sides(sketch, probe, previous, values) if values else _solve(sketch, write, probe, previous)
    else:
        report = _solve(sketch, write, probe, previous)
    far = past_reach(sketch) if write and report.ok else []
    return _past_reach(sketch, previous or report, far) if far else report


def _past_reach(sketch: Sketch, previous: SolveReport | None, far: list[str]) -> SolveReport:
    """The failed report of a sketch past its reach: the dof and the flags as they were, the first place named."""
    words = said(reach_words(far), REACH, ids=[far[0].split("'", 1)[0]])
    dof = previous.dof if previous is not None else 0
    constrained = dict(previous.constrained) if previous is not None else {eid: False for eid in sketch.entities}
    return SolveReport("failed", dof, constrained=constrained, message=words, reach=words)


def _step(sketch: Sketch) -> bool:
    """One step of a stepped edit: the sketch solved from where it stands, with no diagnosis; False when it will not."""
    apply_setting_dimensions(sketch)
    seat(sketch)
    if any(isinstance(e, (Circle, Arc)) and e.radius <= 0 for e in sketch.entities.values()):
        return False
    backend = build_backend(sketch)
    if backend.solve(probe=False, diagnose=False).status != "ok":
        return False
    if write_back(sketch, backend):
        _seat_again(sketch)
    return True


def _changing_part(sketch: Sketch, values: dict[str, tuple[float, float]]) -> Sketch:
    """The pieces that hold the changing dimensions as a sketch of their own, sharing the sketch's entities,
    constraints and dimensions (decision 104: pieces share no equation, so they step alone; the review's round 1: each
    step solved and read the whole sketch, 8,000 imported segments with it)."""
    part = Sketch(dict(sketch.plane))
    for piece in _split(sketch):
        if any(dimension.id in values for dimension in piece.dimensions):
            part.entities.update((entity_id, sketch.entities[entity_id]) for entity_id in piece.entities)
            part.constraints.update((constraint.id, constraint) for constraint in piece.constraints)
            part.dimensions.update((dimension.id, dimension) for dimension in piece.dimensions)
    return part


def _solve_keeping_sides(sketch: Sketch, probe: bool, previous: SolveReport | None, values: dict[str, tuple[float, float]]) -> SolveReport:
    """``solve_sketch`` with ``keep_sides`` once a value changed: see there. The steps solve only the pieces that hold
    the changing dimensions, a jump judged against their size; the report is the direct solve's (the same equations,
    the stepped geometry)."""
    start = snapshot(sketch)
    held = sides(signature(sketch))
    report = _solve(sketch, True, probe, previous)
    if not report.ok:
        return report  # a solve that fails writes nothing: refused as before, in its own words
    if not turned(held, signature(sketch)):
        return report
    direct_size = size_of(_changing_part(sketch, values))  # the pieces as the direct solve left them
    put_back(sketch, start)
    part = _changing_part(sketch, values)
    if follow(part, values, sides(signature(part)), _step, max(size_of(part), direct_size)):
        sketch.entities.update(part.entities)
        measure_driven(sketch)
        return report
    put_back(sketch, start)
    measure_driven(sketch)
    dof = previous.dof if previous is not None else report.dof
    constrained = dict(previous.constrained) if previous is not None else {eid: False for eid in sketch.entities}
    return word_report(SolveReport("failed", dof, constrained=constrained, flipped=True), sketch)


def _solve(sketch: Sketch, write: bool, probe: bool, previous: SolveReport | None) -> SolveReport:
    """``solve_sketch`` without the sides kept."""
    apply_setting_dimensions(sketch)
    if not sketch.entities:
        return SolveReport("empty", 0)
    unseated = copy.deepcopy(sketch.entities) if any(c.type == "offset" for c in sketch.constraints.values()) else None
    seat(sketch)  # an offset's copies at their dimension's distance before the solve (chunk 5 item 5)
    # an offset distance past a copy's radius seats it at zero or less, which the solver cannot load: the change
    # would collapse that curve, so it is reported as a collapse and refused (chunk 6 item B10's property test), the
    # geometry put back as it was before the seat so a regeneration still builds valid edges (B10's review, finding 5)
    collapsed = [e.id for e in sketch.entities.values() if isinstance(e, (Circle, Arc)) and e.radius <= 0]
    if collapsed:
        if unseated is not None:
            sketch.entities.update(unseated)
        report = SolveReport("degenerate", 0, degenerate=collapsed, constrained={eid: False for eid in sketch.entities})
        return word_report(report, sketch)
    if previous is not None and previous.status == "ok":
        backend = build_backend(sketch)  # one backend for the whole sketch: no probe runs on this path
        quick = backend.solve(probe=False, diagnose=False)
        # a value can take the geometry where equations meet or part (a dimension set to 5 after an Extend took a
        # sketch from 8 freedoms to 7: the deep property run of session PP19), so the freedoms are read again at the
        # solution, and the last report's carry over only while they and the redundancy are as they were
        at = backend.diagnose() if quick.status == "ok" else None
        if at is not None and at.dof == previous.dof and not at.conflicting and set(at.redundant) == set(previous.redundant):
            report = SolveReport(
                "ok", previous.dof, [], list(previous.redundant), list(previous.partially_redundant), [],
                dict(previous.constrained), previous.probe_complete, quick.seconds, 0.0, previous.message, previous.conflict_words,
                holding=dict(quick.holding),
            )
            if write and write_back(sketch, backend):
                _seat_again(sketch)
            return report
    solved: list[tuple[_Piece, SketchSolverBackend]] = []
    results: list[SolveResult] = []
    for piece in _split(sketch):
        backend = _load(create_backend(), sketch, *piece)
        # one probe budget for the whole sketch, spent by the probes alone: the pieces' loads and solves before
        # a piece never count against it (X1's review, finding 1: a line after 500 fixed slots went unprobed)
        spent = sum(r.probe_seconds for r in results)
        budget = max(0.0, DEFAULT_PROBE_BUDGET_S - spent)
        result = backend.solve(probe=probe, probe_budget_s=budget)
        if result.status == "failed":
            backend, result = _try_again(sketch, piece, backend, result, probe, budget)
        results.append(result)
        solved.append((piece, backend))
    result = _merge(results)
    redundant = list(result.redundant)
    report = SolveReport(
        result.status, result.dof, list(result.conflicting), redundant,
        list(result.partially_redundant), list(result.degenerate),
        {eid: result.constrained.get(eid, False) for eid in sketch.entities},
        result.probe_complete, result.seconds, result.probe_seconds, closed=list(result.closed), holding=dict(result.holding),
    )
    inherit_flags(sketch, report.constrained)
    word_report(report, sketch)
    if write and result.status == "ok" and _write_pieces(sketch, solved):
        _seat_again(sketch)
    return report
