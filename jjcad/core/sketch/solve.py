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
import dataclasses
import hashlib
import marshal
import re
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Iterable, NamedTuple

from jjcad.core.errors import coded, said
from jjcad.core.sketch.check import REACH, past_reach, reach_words
from jjcad.core.sketch.describe import conflict_words, report_message
from jjcad.core.sketch.dimensions import SETTING_DIMENSIONS, apply_setting_dimensions, measure, solver_value
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.offset import after_solve, inherit_flags, seat
from jjcad.core.sketch.passes import walked
from jjcad.core.sketch.model import Arc, Circle, Constraint, Dimension, Sketch, SketchError, entity_from_dict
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
    piece_dof: dict[str, int] = field(default_factory=dict)  # each piece's own freedoms, by its first entity: the value-only path's judge (item E14)
    piece_marks: dict[str, int] = field(default_factory=dict)  # each piece's geometry as written when these were read (``_mark``)
    uncounted: int = 0  # the curves of the pieces whose freedoms are not counted, too large to count at each change (item E14)
    uncounted_pieces: int = 0  # how many pieces those curves make (item E14b: two read as two, never as one of all their curves)
    counted: bool = False  # the person's own count (Count them): a colouring it left partial is that count's end, never offered again
    value_only: bool = False  # made by the value-only path (``_value_only``): the last report carried, nothing diagnosed in full

    @property
    def ok(self) -> bool:
        return self.status in ("ok", "empty")

    @property
    def fully_constrained(self) -> bool:
        """An empty sketch counts as constrained (reference section 3); a sketch with a piece not counted is not known to be."""
        return self.ok and self.dof == 0 and not self.uncounted

    def label(self, sketch_name: str) -> str:
        """The status bar text (a JJ CAD addition, plan departure 1.2)."""
        if self.status == "failed" and self.conflicting:
            return f"{sketch_name}: Over-constrained: {self.conflict_words or conflict_text(self.conflicting)}"
        if self.status == "degenerate" or self.flipped:
            return f"{sketch_name}: {self.message}"
        if self.uncounted and self.ok:
            # short: the bar's message says the whole sentence; the whole of it here left a 1024 px bar no room for a
            # refusal and its offered fix beside it (session PP39's small-screen gate)
            return f"{sketch_name}: Degrees of freedom not counted"
        if self.fully_constrained:
            return f"{sketch_name}: Fully constrained"
        unit = "degree" if self.dof == 1 else "degrees"
        return f"{sketch_name}: {self.dof} {unit} of freedom"


# A piece whose diagnosis would cost past this (``diagnosis_work``: unknowns times equations times the fewer of the two,
# 0.65 to 1.0 ns a unit on this PC) is solved without one and its freedoms counted only when asked (item E14): one
# diagnosis of about 2 to 3 s. A 400-line dimensioned chain (2.3e9, 2.33 s) is still counted at each change; a free
# outline past about 750 segments is not (1,000 segments 6.5e9, 4.25 s; 2,000 5.2e10, 31.9 s; S115's 47 s for two).
COUNT_LIMIT = 3_000_000_000

# Decision 445 (a): the backend told every constraint before any is added, so the Fix and joint equations of fixed
# geometry nothing else names are never made (they were made and cleared one PlaneGCS pass each: 1.2 s at 8,000
# segments). Off, the full form, kept for the test that holds the two to one report.
PLAN_CONSTANTS = True


def uncounted_words(curves: int, pieces: int = 1) -> str:
    """The status bar's one sentence for a sketch whose freedoms wait for the person's ask (item E14), naming the pieces
    as they are (item E14b, decision 524 (b)): one reads "a piece of N curves", several "K pieces of N curves in all"."""
    if pieces > 1:
        return f"Degrees of freedom not counted: {pieces:,} pieces of {curves:,} curves in all are too large to count at each change"
    return f"Degrees of freedom not counted: a piece of {curves:,} curves is too large to count at each change"


# any of ``uncounted_words``' sentences, as the bar may still hold an earlier report's
UNCOUNTED_SENTENCE = re.compile(r"Degrees of freedom not counted: (?:a piece of [\d,]+ curves is|[\d,]+ pieces of [\d,]+ curves in all are) too large to count at each change")


# Decision 444: the probe that colours the fixed curves stopped at its budget, so the curves it did not reach are drawn
# free (never fixed) and the window's status bar says the colours are not complete, offering "Count them"
# (``sketch.count_freedoms`` finishes the check in a worker), as for a count deferred (S203 (10)). The report keeps it as
# ``probe_complete``; the sentence is the status bar's alone (the controller's ``_offer_count``), never joined to a
# tool's own words, which would then turn on whether this machine finished the probe in its 50 ms.
PARTIAL_WORDS = "Constraint colours not complete: the check of which curves are fixed ran out of time at this change"
COUNT_PROBE_BUDGET_S = 600.0  # the probe's budget when the person asks for the count: its end, not a frame's time
# a count the person asked for whose probe still did not finish (a large anchored piece: one 31.9 s diagnosis a split at
# 2,000 segments): said so, and not offered again (Mr. Hamilton's row 4 of session PP38)
COUNT_PARTIAL_WORDS = "Constraint colours not complete: the count's check of which curves are fixed did not finish in its 10 minutes"


def short_words(report: SolveReport | None) -> tuple[str, bool] | None:
    """The status bar's one sentence for a report whose freedoms or colours fall short of the whole (item E14, decision
    444), and whether the count is offered beside it: a piece not counted, or a probe a change cut short, offers Count
    them; a count the person asked for whose probe did not finish says so in its own words and offers nothing again.
    None when nothing falls short."""
    if report is None or not report.ok:
        return None
    if report.uncounted:
        return uncounted_words(report.uncounted, report.uncounted_pieces), True
    if not report.probe_complete:
        return (COUNT_PARTIAL_WORDS, False) if report.counted else (PARTIAL_WORDS, True)
    return None


def joined(words: str, sentence: str) -> str:
    """A tool's own words with the status bar's sentence after them (session PP38's review, blocker 2), the sentence
    once only and no other short sentence before it (an earlier report's, still standing in the bar)."""
    for other in (PARTIAL_WORDS, COUNT_PARTIAL_WORDS):
        if other != sentence:
            words = words.replace(other, "")
    words = UNCOUNTED_SENTENCE.sub(lambda m: m.group(0) if m.group(0) == sentence else "", words)
    words = words.rstrip()
    if not words or sentence in words:
        return words or sentence
    return f"{words}{'' if words.endswith(('.', '!', '?')) else '.'} {sentence}"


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
    if report.uncounted and report.ok and not report.message:  # a piece too large to count at each change (item E14)
        report.message = uncounted_words(report.uncounted, report.uncounted_pieces)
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
    walked("_split", len(sketch.entities))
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


# -- each piece's last proven solve (item E14b, decisions 516 and 524) -------------------------------------------------


class _Proof(NamedTuple):
    """What a solve read of one piece standing where it left it: every equation met there, so a solve of the same params
    reads the same and moves nothing."""

    dof: int
    redundant: tuple[str, ...]
    partially_redundant: tuple[str, ...]
    constrained: dict[str, bool] | None  # the probe's colours; None when read without the probe (a probe asked for loads it)
    probe_complete: bool
    holding: dict[str, tuple[str, str]]
    uncounted: bool  # past the bound: solved without a diagnosis, its freedoms left for the person's ask (item E14)


class ProvenPieces:
    """Each piece's last proven solve, by its params (item E14b, decision 516): a piece is proven where a solve loaded it,
    found every equation met where it stands and read it ok; a solve given these carries a piece whose params are exactly
    those (its entities, constraints and dimensions as saved, and the bound and the hold of constants that decide how it
    is solved), so it is not loaded into a backend again; any other piece, one a change touched or moved or one a fault
    wrote into, is solved as before. A solve that moves a piece proves nothing of where it wrote it: the next solve of
    those params loads it (item E9's a.4, a written collapse the commit's solve refuses). Pieces share no equation (decision 104), so a
    carried piece is the one a whole solve would leave where it stands, and decision 52's safety net still proves every
    piece the change touched. Kept by a sketch feature for its own solves (the editor's and the regeneration's); content
    keyed, so a copy shares it and an undo finds the params it proved before. Before, an edit beside an 8,000-segment
    import loaded the import in each of its five solves (S223 (1), S227 (4); session PP44's root-cause step)."""

    LIMIT = 64  # proofs kept at the least, the latest used first; a solve keeps every piece it read (``trim``)

    def __init__(self) -> None:
        self._proofs: OrderedDict[bytes, _Proof] = OrderedDict()

    def get(self, key: bytes) -> _Proof | None:
        proof = self._proofs.get(key)
        if proof is not None:
            self._proofs.move_to_end(key)
        return proof

    def put(self, key: bytes, proof: _Proof) -> None:
        self._proofs[key] = proof
        self._proofs.move_to_end(key)

    def trim(self, keep: int = 0) -> None:
        """Past the cap the oldest go, never one of the ``keep`` latest: a solve's own pieces, each read (``get``) or
        proven (``put``) in it, are the latest. Before, the cap of 64 dropped the first pieces a solve of a sketch of more
        read, so beside 100 fixed holes every other solve loaded the import again (the review's major 2, S232)."""
        while len(self._proofs) > max(self.LIMIT, keep):
            self._proofs.popitem(last=False)

    def __len__(self) -> int:
        return len(self._proofs)

    def __deepcopy__(self, memo: dict) -> ProvenPieces:
        return self  # content keyed: what it proved holds of those params wherever they stand

    def __reduce__(self) -> tuple:
        return (ProvenPieces, ())  # a pickled feature starts with none: a worker proves its own


def _provable(piece: _Piece, placing: _Placing) -> bool:
    """A piece whose solve is carried whole when its params are proven: not one holding an offset link (its copies are
    re-fitted after the solve from the backend that holds the link) nor a placed pattern's member (placed from its seed)."""
    if any(c.type in ("offset", "pattern") for c in piece.constraints):
        return False
    return not any(e in placing.copies for e in piece.entities)


def _proof_key(sketch: Sketch, piece: _Piece) -> bytes:
    """The piece's params as they stand, with the settings that decide how it is solved: equal keys, equal solves."""
    walked("_proof_key", len(piece.entities))
    params = (
        [sketch.entities[e].to_dict() for e in piece.entities], [c.to_dict() for c in piece.constraints],
        [d.to_dict() for d in piece.dimensions], COUNT_LIMIT, PLAN_CONSTANTS,
    )
    try:
        # the same bytes for the same params and for no others (version 2 writes no object references, which follow
        # reference counts); an 8,000-curve piece's key 10.6 ms against 27.6 ms as text, five times an edit (item E14c)
        form = marshal.dumps(params, 2)
    except ValueError:  # a value marshal does not write (an add-on's entity): its text
        form = repr(params).encode("utf-8")
    return hashlib.blake2b(form, digest_size=20).digest()


def _carried(proof: _Proof, probe: bool) -> SolveResult:
    """A proven piece's result as a solve of it would give it, nothing loaded or moved."""
    colours = dict(proof.constrained) if probe and proof.constrained is not None else {}
    return SolveResult("ok", 0 if proof.uncounted else proof.dof, [], list(proof.redundant), list(proof.partially_redundant), [], colours,
                       proof.probe_complete, holding=dict(proof.holding))


def _proof_of(result: SolveResult, probe: bool, uncounted: bool) -> _Proof:
    return _Proof(result.dof, tuple(result.redundant), tuple(result.partially_redundant), dict(result.constrained) if probe else None,
                  result.probe_complete, dict(result.holding), uncounted)


# -- a piece's solve given by a worker (item E14e, decision 541 (b)) ---------------------------------------------------


def pieces_wanted(pieces: list[tuple[bytes, tuple[str, ...]]]) -> RuntimeError:
    """What a solve run for the window (``GivenPieces``) raises where it met pieces past the bound it would have to solve
    and was given no answer for: it stops there, nothing solved or written, each such piece named by its content key and
    its entities (``pieces`` on the error). Coded ``command.held``: a refusal, not a fault, the run waiting on a check
    in a worker."""
    curves = sum(len(entities) for _key, entities in pieces)
    stop = coded(RuntimeError(f"a piece of {curves:,} curves waits for its check"), "command.held")
    stop.pieces = pieces  # type: ignore[attr-defined]
    return stop


class Wanted(NamedTuple):
    """One piece a window's run asked for: the sketch feature, the piece's content key as that regeneration loaded it,
    the feature's params as that regeneration read them (the new values in them) and the piece's entities."""

    feature: str
    key: bytes
    params: dict[str, Any]
    entities: tuple[str, ...]


class GivenPieces:
    """What the window hands a design's sketch features for one parameter command's run (item E14e, decision 541 (b);
    S234 (2)): the regeneration's solve then never solves or diagnoses a piece past the bound on the calling thread.
    Where it would (the piece does not stand where every equation is met), it reads the answer a worker made for that
    piece (``judgement.judge``, kind "value"), failed or solved, under the piece's content key (``_proof_key``: its
    params as loaded, so an answer made for other values, another geometry or another bound is never read); with no
    answer it stops (``pieces_wanted``) and the piece is listed in ``wanted`` for the window to have solved, the command
    refusing itself and the design left as it was. With ``ask`` off a piece with no answer is solved at once, as with
    nothing given. Before, Change Parameters on a value a 2,000-segment piece cannot meet held the calling thread
    249,702.0 ms, four solves and two diagnoses inside the regeneration (S234 (2))."""

    def __init__(self, ask: bool = True) -> None:
        self.ask = ask
        self.answers: dict[bytes, dict[str, Any]] = {}
        self.wanted: list[Wanted] = []
        # the pieces the last solve read as their answers solved them: each ``_solve`` starts it afresh, and it is read
        # only once that solve has come back ok (written into the sketch, or left out of the stepped solve)
        self.taken: list[tuple[_Piece, dict[str, Any]]] = []
        # each sketch feature's build as it stood when the check began, with the params and the plane it was made from
        # (``feature.pieces_given`` records it at the first run): any run of the check that stops at those very params,
        # a refusal's put-back or a set that leaves the sketch alone, reads it as the design as it was (item-check
        # rounds 1 and 2: a put-back asked for the old value's piece again and left the sketch out of the design)
        self.kept: dict[str, tuple[Any, tuple[dict[str, Any], Any]]] | None = None

    def reading(self) -> GivenPieces:
        """The same answers for a solve that reads them and asks for nothing (the open sketch's working copy, read
        again after the command's regeneration): a piece with no answer is solved there as before."""
        out = GivenPieces(ask=False)
        out.answers = self.answers
        return out

    def want(self, feature: str, params: dict[str, Any], pieces: list[tuple[bytes, tuple[str, ...]]]) -> None:
        self.wanted.extend(Wanted(feature, key, params, entities) for key, entities in pieces)

    def write(self, sketch: Sketch) -> None:
        """The taken pieces as their answers solved them, into ``sketch``: each entity, and each offset link's distance
        with its copies (``judgement.judge``'s ``links``)."""
        for piece, answer in self.taken:
            for data in answer["entities"]:
                sketch.entities[data["id"]] = entity_from_dict(data)
            for link in piece.constraints:
                if link.type == "offset" and link.id in (answer.get("links") or {}):
                    link.params["distance"] = float(answer["links"][link.id])


def _given_result(piece: _Piece, answer: dict[str, Any]) -> SolveResult | None:
    """A worker's answer for ``piece`` as the solve of it would have read it: ok and uncounted with its Tangents'
    touching points, or failed with what the worker's diagnosis named. None for an answer that is not this piece's
    (a solved one that does not hold exactly its entities): it is not read."""
    if answer.get("status") == "ok":
        if {str(data.get("id")) for data in answer.get("entities", [])} != set(piece.entities):
            return None
        holding = {str(cid): (str(points[0]), str(points[1])) for cid, points in (answer.get("holding") or {}).items()}
        return SolveResult("ok", 0, holding=holding)
    return SolveResult(
        str(answer.get("status", "failed")), int(answer.get("dof", 0)), [str(c) for c in answer.get("conflicting", [])],
        [str(c) for c in answer.get("redundant", [])], [str(c) for c in answer.get("partially_redundant", [])],
        [str(e) for e in answer.get("degenerate", [])], closed=[str(e) for e in answer.get("closed", [])],
    )


# -- a pattern's copies placed from their seeds (item E14) -------------------------------------------------------------

PLACE_COPIES = True  # False: every copy solved with its ties (the full form), kept to check the placing against (item E14)


class _Placing(NamedTuple):
    """The patterns whose copies are placed from their seeds after the solve, and what that leaves out of it."""

    patterns: list[Constraint]
    copies: dict[str, tuple[Constraint, str, Any]]  # a placed copy -> (its pattern, its seed, its instance's index)
    left_out: frozenset[str]  # the wholly placed patterns and the placed copies' own joints the seeds' joints imply
    kept: dict[str, Constraint]  # a pattern with instances something else holds -> itself over those instances alone


NO_PLACING = _Placing([], {}, frozenset(), {})


def _instance(index: Any) -> Any:
    return tuple(index) if isinstance(index, list) else index


def _placing(sketch: Sketch, selection: Iterable[str] = ()) -> _Placing:
    """Item E14 (decision 19: a pattern adds no freedom): a copy whose every parameter follows its seed by the pattern's
    fixed steps has no freedom of its own, so the seed is solved and diagnosed without it and the copy is placed from
    the solved seed after, taking the seed's colour: a 10 x 10 pattern of a four-line rectangle solves in about a
    millisecond where its ties took 2.3 s (S115, A22). A copy is placed so when nothing names it but the pattern itself,
    the joints within its own instance that its seed's joints imply (the full form clears those,
    ``_clear_pattern_joints``) and driven dimensions (no equation). Anything else on a copy (a constraint, a driving
    dimension, another pattern, an offset, a joint to its seed or another instance) holds the seed through the ties, so
    that copy's instance keeps its ties and is solved with the seed, the pattern loaded over its kept instances alone; the
    other instances are still placed (a 20 x 20 pattern with every copy tied took 172.6 s). A copy a held solve holds
    (``selection``: Scale, Rotate, a Move) holds the seed the same way, so its instance keeps its ties too (session PP38's
    review, blocker 3: held unloaded, it held nothing and the placing undid the hold the full form refused)."""
    from jjcad.core.sketch.pattern import KINDS, members

    patterns = [c for c in sketch.constraints.values() if c.type == "pattern"]
    if not PLACE_COPIES or not patterns:
        return NO_PLACING
    copy_of: dict[str, tuple[Constraint, str, Any]] = {}
    held: set[str] = set()  # the patterns solved whole, every copy tied
    holds: dict[str, set] = {}  # a pattern -> the instances whose copies something else names

    def hold(copy_id: str) -> None:
        pattern, _seed, index = copy_of[copy_id]
        holds.setdefault(pattern.id, set()).add(_instance(index))

    for pattern in patterns:
        seeds, instances, _extras = members(pattern)
        named = [e for _index, ids in instances for e in ids]
        if (pattern.params.get("kind") not in KINDS or not seeds or any(len(ids) != len(seeds) for _i, ids in instances)
                or any(e not in sketch.entities for e in (*seeds, *named))):
            held.add(pattern.id)  # the backend refuses it in its own words, as before
        for index, ids in instances:
            for seed, copy_id in zip(seeds, ids):
                copy_of[copy_id] = (pattern, seed, index)

    def owner(ref: str) -> str:
        return ref if ref in sketch.entities else sketch.entity_of(ref)

    def seed_point(ref: str) -> str:
        _pattern, seed, _index = copy_of[owner(ref)]
        role = ref.partition(".")[2]
        return f"{seed}.{role}" if role else seed

    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    joints: list[Constraint] = []
    for constraint in sketch.constraints.values():  # the seeds' joint groups: every point joint but a copy's own
        refs = constraint.refs
        if constraint.type == "coincident" and len(refs) == 2 and all(sketch.is_point_ref(r) and not sketch.is_origin(r) for r in refs):
            if all(owner(r) in copy_of for r in refs):
                joints.append(constraint)
            else:
                a, b = find(refs[0]), find(refs[1])
                if a != b:
                    parent[a] = b
    implied: set[str] = set()
    for joint in joints:
        (pa, _sa, ia), (pb, _sb, ib) = copy_of[owner(joint.refs[0])], copy_of[owner(joint.refs[1])]
        sa, sb = seed_point(joint.refs[0]), seed_point(joint.refs[1])
        if pa is pb and ia == ib and sa != sb and find(sa) == find(sb):
            implied.add(joint.id)  # any other joint holds both its copies through the loop below, as every constraint does
    for constraint in sketch.constraints.values():
        if constraint.id in implied:
            continue
        own = {e for _i, ids in members(constraint)[1] for e in ids} if constraint.type == "pattern" else set()
        for e in _owners(sketch, constraint.refs):
            if e in copy_of and e not in own:
                hold(e)
    for dimension in sketch.dimensions.values():
        if not dimension.driven:
            for e in _owners(sketch, dimension.refs):
                if e in copy_of:
                    hold(e)
    for e in selection:
        if e in copy_of:
            hold(e)
    copies ={e: v for e, v in copy_of.items() if v[0].id not in held and _instance(v[2]) not in holds.get(v[0].id, set())}
    if not copies:
        return NO_PLACING
    placed = [p for p in patterns if any(v[0] is p for v in copies.values())]
    left = {j.id for j in joints if j.id in implied and owner(j.refs[0]) in copies}
    kept: dict[str, Constraint] = {}
    for pattern in placed:
        seeds, instances, extras = members(pattern)
        keep = [(index, ids) for index, ids in instances if _instance(index) in holds.get(pattern.id, set())]
        if not keep:
            left.add(pattern.id)
        else:
            kept[pattern.id] = dataclasses.replace(pattern, refs=[*seeds, *(e for _i, ids in keep for e in ids), *extras],
                                                   params={**pattern.params, "instances": [index for index, _ids in keep]})
    return _Placing(placed, copies, frozenset(left), kept)


def _without_copies(piece: _Piece, placing: _Placing) -> _Piece:
    """A piece without its placed copies, their own joints and a wholly placed pattern; a pattern with kept instances
    over those alone (a driven dimension on a copy loads nothing and stays, measured after)."""
    if not placing.copies:
        return piece
    constraints = [placing.kept.get(c.id, c) for c in piece.constraints if c.id not in placing.left_out]
    return _Piece([e for e in piece.entities if e not in placing.copies], constraints, piece.dimensions)


def _turns(sketch: Sketch, placing: _Placing) -> dict[str, tuple[float, ...]]:
    """What a placed copy carries beside the pattern's map, read before the solve as the full form reads it at its load:
    a circular copy's arc keeps its angles' turn from its seed's, which a whole turn may part (``_c_pattern``: the turn
    as the copy carries it); along the sketch axes an arc's angles and, either way, an elliptical arc's parameters are
    its seed's own."""
    out: dict[str, tuple[float, ...]] = {}
    for copy_id, (pattern, seed, _index) in placing.copies.items():
        c, s = sketch.entities[copy_id], sketch.entities[seed]
        if pattern.params.get("kind") == "circular" and isinstance(c, Arc) and isinstance(s, Arc):
            out[copy_id] = (c.start_angle - s.start_angle, c.end_angle - s.end_angle)
    return out


_GEOMETRY = {
    "point": ("at",), "line": ("start", "end"), "circle": ("center", "radius"), "arc": ("center", "radius", "start_angle", "end_angle"),
    "ellipse": ("center", "major", "minor", "angle"), "ellipse_arc": ("center", "major", "minor", "angle", "start_param", "end_param"),
    "spline": ("fit", "poles", "params", "knots", "mults"), "bspline": ("poles", "knots", "mults"), "text": ("corner", "opposite"),
}


def _place_copies(sketch: Sketch, placing: _Placing, turns: dict[str, tuple[float, ...]]) -> None:
    """Each placed copy where its pattern's map puts its solved seed (``pattern.similarity``, the direction lines or the
    centre as solved), its own settings kept (a line type, a text's words); its angles and parameters as the full
    form's ties hold them (``_turns``). Written in place, as ``read_from_solver`` writes an entity."""
    from jjcad.core.sketch.pattern import similarity
    from jjcad.core.sketch.transform import transformed

    maps: dict[tuple[str, Any], Any] = {}
    for copy_id, (pattern, seed, index) in placing.copies.items():
        key = (pattern.id, tuple(index) if isinstance(index, list) else index)
        if key not in maps:
            maps[key] = similarity(sketch, pattern.params, index)
        old, origin = sketch.entities[copy_id], sketch.entities[seed]
        image = transformed(origin, maps[key], copy_id)
        values = {f: getattr(image, f) for f in _GEOMETRY[old.type]}  # every kind named, every field its (Mr. Hamilton's row 13)
        if isinstance(old, Arc) and isinstance(origin, Arc):
            d0, d1 = turns.get(copy_id, (0.0, 0.0))
            values.update(start_angle=origin.start_angle + d0, end_angle=origin.end_angle + d1)
        if old.type == "ellipse_arc":
            values.update(start_param=origin.start_param, end_param=origin.end_param)  # type: ignore[attr-defined]
        if old.type == "text":
            values["settings"] = dict(old.settings, angle=image.settings.get("angle", 0.0))  # type: ignore[attr-defined]
        for name, value in values.items():
            setattr(old, name, value)


def _copy_flags(sketch: Sketch, placing: _Placing, flags: dict[str, bool], solved: list[tuple[_Piece, SketchSolverBackend]]) -> dict[str, bool]:
    """Each placed copy's colour: its seed's, and only while what its map turns on is determined too: a circular
    pattern's centre; a picked direction line's angle (``direction_fixed``, its place no matter), for an instance that
    steps along it."""
    from jjcad.core.sketch.pattern import step_of

    out: dict[str, bool] = {}
    held_dir: dict[str, bool] = {}

    def direction(line: str) -> bool:
        if line not in held_dir:
            if flags.get(line, False):
                held_dir[line] = True
            else:
                backend = next((b for piece, b in solved if line in piece.entities), None)
                held_dir[line] = backend is not None and backend.direction_fixed(line)
        return held_dir[line]

    for copy_id, (pattern, seed, index) in placing.copies.items():
        p = pattern.params
        ok = flags.get(seed, False)
        if ok and p.get("kind") == "circular":
            centre = str(p.get("center") or "")
            ok = sketch.is_origin(centre) or flags.get(centre, False)
        elif ok:
            d1, d2 = p["direction1"], p["direction2"]
            i, j = index
            l1, l2 = d1.get("line"), d2.get("line") or d1.get("line")
            if l1 and i and step_of(float(d1["distance"]), int(d1["quantity"]), p.get("distance_type", "extent")):
                ok = direction(l1)
            if ok and l2 and j and step_of(float(d2["distance"]), int(d2["quantity"]), p.get("distance_type", "extent")):
                ok = direction(l2)
        out[copy_id] = ok
    return out


def build_backend(sketch: Sketch, backend: SketchSolverBackend | None = None, held: Iterable[str] = (),
                  only: Iterable[str] | None = None) -> SketchSolverBackend:
    """Load every entity, constraint and dimension of ``sketch`` into a backend, but a placed pattern's copies, which
    ``write_back`` places from their solved seeds (item E14: a drag of a 10 x 10 pattern's seed took 149 ms a frame
    with every copy tied, 14 s at 20 x 20). ``held``: what the caller will hold (``hold_entity``), whose copies are
    loaded with their instances' ties.

    With ``only`` (entity ids, item E14c) the backend holds the pieces those entities are in and nothing else: pieces
    share no equation (decision 104), so a solve of them moves what a solve of the whole sketch moves, and
    ``write_back`` reads and re-fits those pieces alone (a drag beside an 8,000-segment import loaded all of it for its
    first move, 7.2 s, S230 (5) (b))."""
    placing = _placing(sketch, held)  # its copies held keep their instances tied (blocker 3)
    whole = _Piece(list(sketch.entities), list(sketch.constraints.values()), list(sketch.dimensions.values()))
    if only is not None:
        whole = pieces_of(sketch, only)
    out = _load(backend or create_backend(), sketch, *_without_copies(whole, placing))
    if only is not None:
        out.loaded = whole  # type: ignore[attr-defined]  # read by ``write_back``: the pieces this backend holds
    if placing.copies:
        out.placed = (placing, _turns(sketch, placing))  # type: ignore[attr-defined]  # read by ``write_back``
    return out


def pieces_of(sketch: Sketch, entities: Iterable[str]) -> _Piece:
    """The pieces that hold ``entities`` as one, each member in the sketch's order (item E14c)."""
    named = set(entities)
    out = _Piece([], [], [])
    for piece in _split(sketch):
        if not named.isdisjoint(piece.entities):
            out.entities.extend(piece.entities)
            out.constraints.extend(piece.constraints)
            out.dimensions.extend(piece.dimensions)
    return out


def _load(backend: SketchSolverBackend, sketch: Sketch, entities: Iterable[str], constraints: Iterable[Constraint], dimensions: Iterable[Dimension]) -> SketchSolverBackend:
    constraints, dimensions = list(constraints), list(dimensions)
    expect = getattr(backend, "expect_constants", None)
    if PLAN_CONSTANTS and callable(expect):  # decision 445 (a): a fixed curve's own equations are not made either (row 5)
        expect([(c.id, c.type, list(c.refs), True) for c in constraints]
               + [(d.id, d.type, list(d.refs), True) for d in dimensions if not d.driven and d.type not in SETTING_DIMENSIONS])
    for entity_id in entities:
        entity = sketch.entities[entity_id]
        try:
            spec = spec_of(entity)
        except SketchError as exc:
            raise SolverError(str(exc)) from None
        spec.add_to_solver(backend, entity)
    constraints = list(constraints)
    # A driven dimension adds no equation and is measured in core afterwards: loaded as a free parameter with a stale
    # value it pulls the geometry (chunk 3 spike). A text height holds no geometry: apply_setting_dimensions sets it
    # before the solve.
    driving = [d for d in dimensions if not d.driven and d.type not in SETTING_DIMENSIONS]
    plan = getattr(backend, "plan_constants", None)
    if PLAN_CONSTANTS and callable(plan):  # decision 445 (a): no equation made for fixed geometry nothing else names
        plan([(c.id, c.type, list(c.refs), True) for c in constraints] + [(d.id, d.type, list(d.refs), True) for d in driving])
    for constraint in constraints:
        backend.add_constraint(constraint.id, constraint.type, constraint.refs, params=constraint.params)
    for dimension in driving:
        backend.add_constraint(dimension.id, dimension.type, dimension.refs, solver_value(dimension), driving=True)
    return backend


def _seat_middles(sketch: Sketch, wound: set[str]) -> None:
    """After arcs the solve wound past a turn were written back as the arcs their ends leave (item E29 (e)): the middle of
    such an arc is half a turn from the wound one's, so the point a Midpoint holds there is put on it and its piece
    solved once more. Left to the solver, the arc met the point half way: its radius went from 9 to 20 mm. A fixed
    point stays: a Fix holds what it finds."""
    from jjcad.core.sketch.snaps import arc_middle

    fixed = {sketch.entity_of(ref) for c in sketch.constraints.values() if c.type == "fix" for ref in c.refs}
    held = [c for c in sketch.constraints.values() if c.type == "midpoint" and not wound.isdisjoint(c.refs)] if wound else []
    stood: dict[str, tuple[float, float]] = {}
    for constraint in held:
        curve = next(ref for ref in constraint.refs if ref in wound)
        arc = sketch.entities[curve]
        for ref in constraint.refs:
            if ref != curve and not sketch.is_origin(ref) and sketch.entity_of(ref) not in fixed and isinstance(arc, Arc):
                stood.setdefault(ref, sketch.point(ref))
                sketch.set_point(ref, *arc_middle(arc))
    if held:
        backend = build_backend(sketch, only=[ref for c in held for ref in c.refs if ref in wound])
        if backend.solve(probe=False, diagnose=False).status == "ok":
            write_back(sketch, backend, refit=False)
        else:  # not half made: the commit's own solve starts from where the solve before left it
            for ref, place in stood.items():
                sketch.set_point(ref, *place)


def write_back(sketch: Sketch, backend: SketchSolverBackend, refit: bool = True) -> bool:
    """The solved coordinates into the entities; then each offset link's distance follows the solver and its
    constant copies are re-fitted from the solved sources (chunk 5 item 5). True when a copy changed, so the
    caller seats the joints on it with one more solve. A placed pattern's copies (``build_backend``) are placed from
    their solved seeds (item E14)."""
    placing, turns = getattr(backend, "placed", (NO_PLACING, {}))
    loaded: _Piece | None = getattr(backend, "loaded", None)  # the pieces a backend of part of the sketch holds (item E14c)
    for entity in sketch.entities.values() if loaded is None else [sketch.entities[e] for e in loaded.entities]:
        if entity.id not in placing.copies:
            spec_of(entity).read_from_solver(backend, entity)
    if placing.copies:
        _place_copies(sketch, placing, turns)
    if refit:
        _seat_middles(sketch, getattr(backend, "wound", set()))
    if loaded is None:
        changed = after_solve(sketch, backend) if refit else False
        measure_driven(sketch)
    else:  # what no loaded piece holds did not move: its links and its driven dimensions stand as they are
        changed = after_solve(sketch, backend, loaded.constraints) if refit else False
        measure_driven(sketch, loaded.dimensions)
    return changed


class _Links:
    """The pieces' backends as one for ``after_solve``: an offset link's distance from the backend that holds it."""

    def __init__(self, by_link: dict[str, SketchSolverBackend]) -> None:
        self._by_link = by_link

    def offset_distance(self, link_id: str) -> float:
        return self._by_link[link_id].offset_distance(link_id)  # type: ignore[attr-defined]


# Item E28: past this many pieces a solved piece's geometry is read off its backend at once and the backend let go. Each
# outline of a text is a piece, its backend some 330 KB: kept to the end of the solve and, held in a cycle of the
# package's own, until a collection after it, they took 7 GB for the 20,000 outlines of a 10,000-character text.
LET_GO_PAST = 100
_PLAIN = frozenset({"line", "arc", "circle", "ellipse", "ellipse_arc", "bspline", "point"})  # read back as new values, never into a list in place


class _Read:
    """A solved piece's geometry as its backend gave it, the backend gone."""

    def __init__(self, sketch: Sketch, piece: _Piece, backend: SketchSolverBackend) -> None:
        self.fields: dict[str, dict[str, Any]] = {}
        for entity_id in piece.entities:
            entity = copy.copy(sketch.entities[entity_id])
            spec_of(entity).read_from_solver(backend, entity)
            self.fields[entity_id] = {field.name: getattr(entity, field.name) for field in dataclasses.fields(entity)}
        self.wound: set[str] = set(getattr(backend, "wound", ()))  # the arcs read back within a turn (item E29 (e))

    def write(self, entity: Any) -> None:
        for name, value in self.fields[entity.id].items():
            setattr(entity, name, value)


def _let_go(sketch: Sketch, piece: _Piece, backend: SketchSolverBackend, pieces: int, placing: _Placing) -> Any:
    """``backend``, or where the sketch is of many pieces and nothing after the solve asks it anything but the piece's
    geometry (no offset link's distance, no placed copy's seed), that geometry alone."""
    if pieces <= LET_GO_PAST or placing.copies or any(c.type == "offset" for c in piece.constraints) or any(sketch.entities[e].type not in _PLAIN for e in piece.entities):
        return backend
    read = _Read(sketch, piece, backend)
    close = getattr(backend, "close", None)
    if callable(close):
        close()
    return read


def _write_pieces(sketch: Sketch, solved: list[tuple[_Piece, Any]], placing: _Placing = NO_PLACING, turns: dict | None = None) -> bool:
    """``write_back`` for the pieces: each entity from its piece's backend, the placed copies from their solved seeds
    (item E14), then the offset links once."""
    by_link: dict[str, SketchSolverBackend] = {}
    wound: set[str] = set()
    for piece, backend in solved:
        for entity_id in piece.entities:
            entity = sketch.entities[entity_id]
            if isinstance(backend, _Read):
                backend.write(entity)
            else:
                spec_of(entity).read_from_solver(backend, entity)
        wound |= getattr(backend, "wound", set())
        if not isinstance(backend, _Read):  # a piece that holds an offset link keeps its backend
            by_link.update((link.id, backend) for link in piece.constraints if link.type == "offset")
    if placing.copies:
        _place_copies(sketch, placing, turns or {})
    _seat_middles(sketch, wound)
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


# Item E14c (S232 (4) (c)): the solve that seats the joints on a re-fitted offset copy loads the pieces that hold an
# offset link, no other (pieces share no equation, decision 104). False loads the whole sketch, the form this one is
# proved equal to (tests/unit/sketch/test_edits_beside_an_import.py).
SEAT_PIECES = True


def _seat_again(sketch: Sketch, skip: frozenset[str] = frozenset()) -> None:
    """A re-fitted offset copy moved: one more solve, without a diagnosis, seats the joints on it. ``skip``: the entities
    of the pieces read as a worker solved them (item E14e), which stand as their answers seated them: their links are not
    loaded, nor solved here (the reviewer's note on item-check round 1)."""
    linked = [owner for link in sketch.constraints.values() if link.type == "offset" for owner in _owners(sketch, link.refs)]
    if skip:
        linked = [owner for owner in linked if owner not in skip]
        if not linked:
            return
    backend = build_backend(sketch, only=linked if SEAT_PIECES else None)
    if backend.solve(probe=False, diagnose=False).status == "ok":
        write_back(sketch, backend, refit=False)


def measure_driven(sketch: Sketch, dimensions: Iterable[Dimension] | None = None) -> None:
    """Driven dimensions show the measured value (reference 10.3); ``dimensions``: those of the pieces that moved."""
    for dimension in sketch.dimensions.values() if dimensions is None else dimensions:
        if dimension.driven:
            try:
                dimension.value = measure(sketch, dimension)
            except SketchError:
                pass


def solve_sketch(sketch: Sketch, write: bool = True, probe: bool = True, previous: SolveReport | None = None, keep_sides: bool = False,
                 count_all: bool = False, proven: ProvenPieces | None = None, given: GivenPieces | None = None) -> SolveReport:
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
    and ``Session.push`` takes back a step whose rebuild left a sketch past it.

    With ``proven`` (a sketch feature's ``ProvenPieces``, item E14b) a piece whose params are the ones its last written
    solve left is carried, not loaded, and each piece this solve writes is proven for the next; a count (``count_all``)
    reads every piece.

    With ``given`` (the window's run of a parameter command, item E14e) a piece past the bound that would be solved
    here is read as the worker's answer for it solved it, or the solve stops (``pieces_wanted``, ``GivenPieces``)."""
    far = past_reach(sketch)
    if far:
        return _past_reach(sketch, previous, far)
    if keep_sides and write and sketch.entities:
        values = changing(sketch)
        report = _solve_keeping_sides(sketch, probe, previous, values, proven, given) if values else _solve_with(sketch, write, probe, previous, proven, given)
    else:  # the ordinary call kept as it was (a test's stand-in for _solve takes its four)
        report = _solve(sketch, write, probe, previous, count_all=True) if count_all else _solve_with(sketch, write, probe, previous, proven, given)
    far = past_reach(sketch) if write and report.ok else []
    return _past_reach(sketch, previous or report, far) if far else report


def _solve_with(sketch: Sketch, write: bool, probe: bool, previous: SolveReport | None, proven: ProvenPieces | None,
                given: GivenPieces | None = None) -> SolveReport:
    """``_solve`` with the proven pieces and the given ones when there are any; called with its four otherwise (a test's
    stand-in takes them)."""
    if given is not None:
        return _solve(sketch, write, probe, previous, proven=proven, given=given)
    return _solve(sketch, write, probe, previous, proven=proven) if proven is not None else _solve(sketch, write, probe, previous)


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


def _changing_part(sketch: Sketch, values: dict[str, tuple[float, float]], skip: frozenset[str] = frozenset()) -> Sketch:
    """The pieces that hold the changing dimensions as a sketch of their own, sharing the sketch's entities,
    constraints and dimensions (decision 104: pieces share no equation, so they step alone; the review's round 1: each
    step solved and read the whole sketch, 8,000 imported segments with it). ``skip``: the first entity of each piece
    left out, one read as a worker solved it, its sides kept there (item E14e): no step solves it here."""
    part = Sketch(dict(sketch.plane))
    for piece in _split(sketch):
        if piece.entities[0] in skip:
            continue
        if any(dimension.id in values for dimension in piece.dimensions):
            part.entities.update((entity_id, sketch.entities[entity_id]) for entity_id in piece.entities)
            part.constraints.update((constraint.id, constraint) for constraint in piece.constraints)
            part.dimensions.update((dimension.id, dimension) for dimension in piece.dimensions)
    return part


def _solve_keeping_sides(sketch: Sketch, probe: bool, previous: SolveReport | None, values: dict[str, tuple[float, float]],
                         proven: ProvenPieces | None = None, given: GivenPieces | None = None) -> SolveReport:
    """``solve_sketch`` with ``keep_sides`` once a value changed: see there. The steps solve only the pieces that hold
    the changing dimensions, a jump judged against their size; the report is the direct solve's (the same equations,
    the stepped geometry). A piece read as a worker solved it (``given``, item E14e) was solved there with its sides
    kept, so it takes no step here and is written again as given once the others have stepped."""
    start = snapshot(sketch)
    held = sides(signature(sketch))
    report = _solve_with(sketch, True, probe, previous, proven, given)
    if not report.ok:
        return report  # a solve that fails writes nothing: refused as before, in its own words
    if not turned(held, signature(sketch)):
        return report
    skip = frozenset(piece.entities[0] for piece, _answer in given.taken) if given is not None else frozenset()
    direct_size = size_of(_changing_part(sketch, values, skip))  # the pieces as the direct solve left them
    put_back(sketch, start)
    part = _changing_part(sketch, values, skip)
    if given is not None and skip:
        values = {key: value for key, value in values.items() if key in part.dimensions}
        if not values:  # only a given piece changes: the worker's own stepped solve is its answer
            given.write(sketch)
            measure_driven(sketch)
            return report
    if follow(part, values, sides(signature(part)), _step, max(size_of(part), direct_size)):
        sketch.entities.update(part.entities)
        if given is not None:
            given.write(sketch)
        measure_driven(sketch)
        return report
    put_back(sketch, start)
    measure_driven(sketch)
    dof = previous.dof if previous is not None else report.dof
    constrained = dict(previous.constrained) if previous is not None else {eid: False for eid in sketch.entities}
    return word_report(SolveReport("failed", dof, constrained=constrained, flipped=True), sketch)


def _solve(sketch: Sketch, write: bool, probe: bool, previous: SolveReport | None, count_all: bool = False,
           proven: ProvenPieces | None = None, given: GivenPieces | None = None) -> SolveReport:
    """``solve_sketch`` without the sides kept."""
    if given is not None:
        given.taken = []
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
    if previous is not None and previous.status == "ok" and previous.piece_dof:
        carried = _value_only(sketch, write, previous, proven)
        if carried is not None:
            return carried
    placing = _placing(sketch)
    turns = _turns(sketch, placing)
    whole = _split(sketch)
    solved: list[tuple[_Piece, Any]] = []  # each with its backend, or what was read of it (``_let_go``)
    results: list[SolveResult] = []
    uncounted: list[_Piece] = []
    spent = 0.0
    # each piece found standing where every equation is met and read ok, by its params as loaded (item E14b): proven
    to_prove: list[tuple[bytes, SolveResult, bool]] = []
    wanted: list[tuple[bytes, tuple[str, ...]]] = []  # the pieces past the bound a window's run has no answer for (item E14e)
    refused: dict[str, Any] | None = None  # the first given answer refused for a flip or the reach: its report is the sketch's
    refused_result: SolveResult | None = None  # that answer as read, told apart from the other pieces' results
    for full_piece in whole:
        key = _proof_key(sketch, full_piece) if proven is not None and not count_all and _provable(full_piece, placing) else None
        if key is not None and proven is not None:
            proof = proven.get(key)
            if proof is not None and (not probe or (proof.constrained is not None and proof.probe_complete)):
                # standing where a solve found every equation met (item E14b, decision 516): read as that solve read it
                results.append(_carried(proof, probe))
                if proof.uncounted:
                    uncounted.append(full_piece)
                continue
        piece = _without_copies(full_piece, placing)  # a placed pattern's copies wait for their solved seeds (item E14)
        backend = _load(create_backend(), sketch, *piece)
        if not count_all and backend.diagnosis_work() > COUNT_LIMIT:
            # too large to diagnose at each change (item E14): solved and judged by its residuals, as a drag's move is,
            # its freedoms and colours left for the person's ask (sketch.count_freedoms); a failed solve is diagnosed
            # after all, so what failed is named. One standing where every equation is met is left there: PlaneGCS's
            # solve of a 2,000-segment free outline took 15.6 s with nothing to move
            standing = backend.settled()
            if given is not None and not standing:
                # the window's run of a parameter command (item E14e): the piece is not solved or diagnosed here; it is
                # read as the worker's answer for these very params solved it, or the run stops and asks for it
                asked = _proof_key(sketch, full_piece)
                answer = given.answers.get(asked)
                found = _given_result(full_piece, answer) if answer is not None else None
                if found is not None and answer is not None:
                    results.append(found)
                    if found.status == "ok":
                        uncounted.append(full_piece)
                        given.taken.append((full_piece, answer))
                    elif refused is None and (answer.get("flipped") or answer.get("reach")):
                        refused, refused_result = answer, found
                    continue
                if given.ask:
                    wanted.append((asked, tuple(full_piece.entities)))
                    continue
            quick = _standing(backend) if standing else backend.solve(probe=False, diagnose=False)
            if quick.status == "ok":
                quick.constrained, quick.dof = {}, 0
                uncounted.append(full_piece)
                results.append(quick)
                solved.append((piece, backend))
                if key is not None and standing:  # left where it stands: what any solve of these params reads
                    to_prove.append((key, quick, True))
                continue
            if standing and quick.status == "degenerate":
                # its collapse named where it stands is the piece's result: loaded again and solved in full it was two
                # diagnoses past the bound on the calling thread to name the same collapse (Mr. Hamilton's PP39 row 3)
                results.append(quick)
                solved.append((piece, backend))
                continue
            backend = _load(create_backend(), sketch, *piece)
        # one probe budget for the whole sketch, spent by the probes alone: the pieces' loads and solves before
        # a piece never count against it (X1's review, finding 1: a line after 500 fixed slots went unprobed)
        # asked for (Count them), the probe runs to its end in the worker: a colouring cut short is never the answer (decision 444)
        budget = COUNT_PROBE_BUDGET_S if count_all else max(0.0, DEFAULT_PROBE_BUDGET_S - spent)
        # a piece is proven only where it stands with every equation met as loaded: a solve that moves it proves
        # nothing of where it wrote it (a free rectangle's sides made perpendicular solved and wrote two collapsed lines,
        # which the commit's solve of the written params then refuses: item E9's a.4)
        stood = key is not None and backend.settled()
        result = backend.solve(probe=probe, probe_budget_s=budget)
        if result.status == "failed":
            backend, result = _try_again(sketch, piece, backend, result, probe, budget)
        spent += result.probe_seconds
        results.append(result)
        solved.append((piece, _let_go(sketch, piece, backend, len(whole), placing)))
        if stood and key is not None:
            to_prove.append((key, result, False))
    if wanted:
        raise pieces_wanted(wanted)
    if given is not None and refused is not None and all(r.status == "ok" for r in results if r is not refused_result):
        # the worker's solve of a given piece kept its sides or its reach by refusing the value, and every other piece
        # solved: the report the solve here makes of such a value (``_solve_keeping_sides``, ``_past_reach``), nothing
        # written. A piece that failed otherwise is named first, as the whole solve names a conflict before it judges
        # the sides or the reach (the reviewer's note on item-check round 1)
        dof = previous.dof if previous is not None else 0
        constrained = dict(previous.constrained) if previous is not None else {eid: False for eid in sketch.entities}
        if refused.get("reach"):
            words = said(str(refused["reach"]), REACH, ids=[str(i) for i in refused.get("reach_ids", [])])
            return SolveReport("failed", dof, constrained=constrained, message=words, reach=words)
        return word_report(SolveReport("failed", dof, constrained=constrained, flipped=True), sketch)
    result = _merge(results)
    flags = dict(result.constrained)
    degenerate, closed = list(result.degenerate), list(result.closed)
    if placing.copies:
        if result.status == "ok":
            flags.update(_copy_flags(sketch, placing, flags, solved))
        # a placed copy collapses with its seed, named where the full form names it: its piece, the sketch's order
        gone = set(degenerate) | {c for c, (_p, seed, _i) in placing.copies.items() if seed in degenerate}
        shut = set(closed) | {c for c, (_p, seed, _i) in placing.copies.items() if seed in closed}
        degenerate = [e for full_piece in whole for e in full_piece.entities if e in gone]
        closed = [e for full_piece in whole for e in full_piece.entities if e in shut]
    redundant = list(result.redundant)
    report = SolveReport(
        result.status, result.dof, list(result.conflicting), redundant,
        list(result.partially_redundant), degenerate,
        {eid: flags.get(eid, False) for eid in sketch.entities},
        result.probe_complete, result.seconds, result.probe_seconds, closed=closed, holding=dict(result.holding),
        piece_dof={full_piece.entities[0]: r.dof for full_piece, r in zip(whole, results) if full_piece not in uncounted} if result.status == "ok" else {},
        uncounted=sum(len(p.entities) for p in uncounted) if result.status == "ok" else 0,
        uncounted_pieces=len(uncounted) if result.status == "ok" else 0,
    )
    inherit_flags(sketch, report.constrained)
    word_report(report, sketch)
    if write and result.status == "ok":
        if given is not None:
            given.write(sketch)  # before the others' links are followed: a given link keeps the distance its answer holds
        if _write_pieces(sketch, solved, placing, turns):
            _seat_again(sketch, frozenset(e for piece, _answer in given.taken for e in piece.entities) if given is not None else frozenset())
        report.piece_marks = {full_piece.entities[0]: _mark(sketch, full_piece) for full_piece in whole}
    if proven is not None:
        _prove(proven, to_prove, probe, len(whole))
    return report


def _prove(proven: ProvenPieces, read: list[tuple[bytes, SolveResult, bool]], probe: bool, pieces: int) -> None:
    """Each piece a solve found standing where every equation is met as loaded and read ok (item E14b): proven at the
    params it stood at. Pieces share no equation (decision 104), so another piece's failure takes nothing from it. The
    proofs are then trimmed keeping twice the solve's pieces, so none it read or proved goes (and a read-back's few more)."""
    for key, result, uncounted in read:
        if result.status == "ok" and not result.unmet:
            proven.put(key, _proof_of(result, probe, uncounted))
    proven.trim(2 * pieces)


def _standing(backend: SketchSolverBackend) -> SolveResult:
    """A settled piece left where it stands, unsolved (item E14): judged as a solve would judge it there, its collapses
    named (Mr. Hamilton's row 3 of session PP38: the shortcut skipped the check the solve makes, architecture rule 5)."""
    out = SolveResult("ok", 0, holding=backend.holding())  # its Tangents' touching points too (Mr. Hamilton, PP40 note 3)
    out.degenerate, out.closed = backend.collapsed()
    if out.degenerate:
        out.status = "degenerate"
    return out


def count_job(params: dict, report) -> dict:
    """A ``sketch.count`` job's worker (item E14, ``core.jobs``): the sketch's params solved with every piece's freedoms
    counted, nothing written, its report as JSON for the window to take while the sketch is as it was asked for. No
    marks: a mark is a hash, which differs from process to process, so the window marks what it takes (``marks``)."""
    report(None, "Counting the degrees of freedom")
    out = solve_sketch(Sketch.from_params(params["sketch"]), write=False, count_all=True)
    return {"status": out.status, "dof": out.dof, "conflicting": out.conflicting, "redundant": out.redundant,
            "partially_redundant": out.partially_redundant, "degenerate": out.degenerate, "constrained": out.constrained,
            "probe_complete": out.probe_complete, "piece_dof": out.piece_dof, "closed": out.closed,
            "holding": {cid: list(points) for cid, points in out.holding.items()}}


COUNTED_FIELDS = ("status", "dof", "conflicting", "redundant", "partially_redundant", "degenerate", "constrained", "probe_complete", "piece_dof", "closed")


def counted_report(fields: dict) -> SolveReport:
    """A ``count_job``'s answer as a report (the message and words are the editor's to write, the marks the window's)."""
    out = SolveReport(**{name: fields[name] for name in COUNTED_FIELDS})
    out.holding = {cid: (points[0], points[1]) for cid, points in fields["holding"].items()}
    return out


def pieces_past_bound(sketch: Sketch, item_ids: Iterable[str], seated: bool) -> list[str] | None:
    """The entities of every piece that holds one of ``item_ids`` (constraints or dimensions) and whose diagnosis would
    pass ``COUNT_LIMIT``; None when none does. With ``seated`` it is read as the full path's gate reads it (``_solve``:
    the setting dimensions applied, the offsets seated, a placed pattern's copies left out). There a change is solved
    without a diagnosis and its freedoms are not counted, so a new constraint, a new dimension or Toggle Driving is
    judged by that piece's own count (item E14, decision 481; ``core.sketch.judgement``). Loading a piece realises its
    Tangents, so one whose touching ends a move parted raises the solver's error here, as the solve would. The sketch is
    made ready and split once and each such piece loaded once, however many of the items it holds (Fix on several
    items: the review's blocker on ``4cbf66c``, one load for each Fix before). With ``seated`` False (a dimension's new
    value, item E14b; the caller says which, there is no default) nothing of the sketch is made ready
    or moved: a diagnosis's work is its piece's unknowns and equations, the same wherever its geometry stands, and the
    solve that follows must find the geometry as the old value left it, since that is how it reads what is changing and
    which sides to keep (item E10; the review's note (g), S232: seated first, an offset distance's edit reached its solve
    with nothing changing and went unguarded, within the bound too)."""
    wanted = set(item_ids)
    if seated:
        apply_setting_dimensions(sketch)
        seat(sketch)
    if any(isinstance(e, (Circle, Arc)) and e.radius <= 0 for e in sketch.entities.values()):
        # a seat that leaves a curve with no radius cannot be loaded, so no trial is made of it and the solve names the
        # collapse. A dimension's new value seats nothing here (``seated`` False): an offset distance that would
        # collapse its copy past the bound is named by its piece's own solve, in the worker, in the same words
        return None
    placing = _placing(sketch)
    found: list[str] = []
    for full_piece in _split(sketch):
        if any(c.id in wanted for c in full_piece.constraints) or any(d.id in wanted for d in full_piece.dimensions):
            backend = _load(create_backend(), sketch, *_without_copies(full_piece, placing))
            if backend.diagnosis_work() > COUNT_LIMIT:
                found.extend(full_piece.entities)
    return found or None


def marks(sketch: Sketch) -> dict[str, int]:
    """Each piece's mark (``_mark``) as the sketch stands, by its first entity: what a count taken in this process
    carries, so the value-only path keeps it where the geometry is the one counted (session PP38's review, blocker 1)."""
    return {piece.entities[0]: _mark(sketch, piece) for piece in _split(sketch)}


def _mark(sketch: Sketch, piece: _Piece) -> int:
    """A piece's geometry, every entity as it is saved (``to_dict``, so params read back mark the same; item E14): the
    value-only path carries a piece's freedoms without a diagnosis only where its geometry is the one they were read
    at. A Move or a Scale rewrites the geometry and keeps the structure, and freedoms are read at a place (the deep
    property run: 34 carried after a Scale, 33 fresh)."""
    return hash(repr([sketch.entities[e].to_dict() for e in piece.entities]))


def _value_only(sketch: Sketch, write: bool, previous: SolveReport, proven: ProvenPieces | None = None) -> SolveReport | None:
    """``solve_sketch``'s value-only path (a dimension's or a parameter's edit, or a commit's params read back), piece by
    piece (item E14, decisions 350 and 372): each piece is loaded, and one whose every equation is met where it stands
    keeps its freedoms, redundancy and colours as the last report read them, nothing solved; one a change moved is
    solved without a diagnosis and diagnosed again at its solution, since a value can take the geometry where equations
    meet or part (a dimension set to 5 after an Extend took a sketch from 8 freedoms to 7: the deep property run of session
    PP19). The last report carries over only while each such piece's freedoms and redundancy read as they did; else, or
    on a solve that fails, None, and the full solve names what changed. The pieces share no equation (decision 104), so
    a piece left where it stood is the one a whole solve would leave there: before, one backend held the whole sketch and
    an 8,000-segment import beside a dimensioned line made the line's edit 15.4 s, all of it the import's solve and
    diagnosis (S172's 15 s). With ``proven`` (item E14b) a piece standing at params a solve proved (``ProvenPieces``) is
    not loaded, while that proof reads as the last report does; a piece this path finds standing where every equation is
    met and diagnoses is proven, without its colours (a solve asked to colour it loads it)."""
    placing = _placing(sketch)
    turns = _turns(sketch, placing)
    whole = _split(sketch)
    if {piece.entities[0] for piece in whole} != set(previous.piece_dof):
        return None
    redundant = set(previous.redundant)
    holding = dict(previous.holding)
    solved: list[tuple[_Piece, SketchSolverBackend]] = []
    read: list[tuple[bytes, SolveResult, bool]] = []
    seconds = 0.0
    for full_piece in whole:
        key = full_piece.entities[0]
        proof_key = _proof_key(sketch, full_piece) if proven is not None and _provable(full_piece, placing) else None
        if proof_key is not None and proven is not None:
            proof = proven.get(proof_key)
            ids = {c.id for c in full_piece.constraints} | {d.id for d in full_piece.dimensions}
            if proof is not None and not proof.uncounted and proof.dof == previous.piece_dof[key] and set(proof.redundant) == redundant & ids:
                continue  # proven where it stands, and read as the last report reads it (item E14b)
        piece = _without_copies(full_piece, placing)
        backend = _load(create_backend(), sketch, *piece)
        settled = backend.settled()
        if settled and previous.piece_marks.get(key) == _mark(sketch, full_piece):
            continue  # where the last report read it: its freedoms, redundancy and colours stand
        if backend.diagnosis_work() > COUNT_LIMIT:
            # a piece counted on the person's ask, since moved: never diagnosed in full here (31.9 s at 2,000 segments,
            # on the calling thread); the full path's gate solves it without one, uncounted again (Mr. Hamilton's row 1)
            return None
        if settled:  # standing elsewhere (a Move or a Scale since): read where it stands, its collapses as a solve's
            quick = None
            if backend.collapsed()[0]:
                return None  # the full path names the collapse (Mr. Hamilton's row 3)
        else:
            quick = backend.solve(probe=False, diagnose=False)
            if quick.status != "ok":
                return None
        at = backend.diagnose()
        ids = {c.id for c in piece.constraints} | {d.id for d in piece.dimensions}
        if at.conflicting or at.dof != previous.piece_dof[key] or set(at.redundant) != redundant & ids:
            return None
        seconds += at.seconds
        if quick is not None:
            for cid in [c for c in holding if c in ids]:
                del holding[cid]
            holding.update(quick.holding)
            seconds += quick.seconds
            solved.append((piece, backend))
        elif proof_key is not None:  # standing where every equation is met as loaded, and read: proven (item E14b)
            read.append((proof_key, SolveResult("ok", at.dof, [], list(at.redundant), list(at.partially_redundant), holding=backend.holding()), False))
    report = SolveReport(
        "ok", previous.dof, [], list(previous.redundant), list(previous.partially_redundant), [],
        dict(previous.constrained), previous.probe_complete, seconds, 0.0, previous.message, previous.conflict_words,
        holding=holding, piece_dof=dict(previous.piece_dof), counted=previous.counted, value_only=True,
    )
    if write:
        if solved and _write_pieces(sketch, solved, placing, turns):
            _seat_again(sketch)
        elif not solved:
            measure_driven(sketch)
        report.piece_marks = {full_piece.entities[0]: _mark(sketch, full_piece) for full_piece in whole}
    if proven is not None:
        _prove(proven, read, False, len(whole))
    return report
