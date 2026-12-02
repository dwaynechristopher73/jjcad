"""A new constraint's, a new dimension's or Toggle Driving's judgement on a sketch piece too large to count at each
change (Phase 2.5 item E14, decision 481; queue row Q28, the ``hamilton`` subagent's FAIL of session PP40, row 1).

Below ``COUNT_LIMIT`` a new constraint or dimension is judged at once by the sketch's degrees of freedom before and after
it (chunk 2, item E9): one that takes none away is already held, so a constraint is refused and a dimension made driven,
the constraints that already set it named where the search finds them in its budget. Past the bound a change leaves the
piece's freedoms uncounted (``solve.COUNT_LIMIT``), so that judge read no change and refused what it should have added.
There the judge is the piece's own count: the piece holding the new item, counted with it and without it, every piece of
it counted (``count_all``), the new item kept, made driven or refused by the same rule and in the same sentence as below
the bound. ``trial`` finds the piece and makes the job's values; ``judge`` is the one function that answers, run at once
in this process by the typed way (a script, the assistant) and in a worker by the window (the ``sketch.judge`` job on
the Job class, architecture rule 12: a 2,000-segment free outline's piece is about 16 s to solve and 32 s to count).
Its answer carries the piece solved with the new item, so the window takes the solved geometry where every equation is
met and solves nothing of that piece itself.

The search for what already sets a new item (``already_setting``, item E9) lives here so the worker can run it with
every piece counted; the editor calls it the same way below the bound. Past the bound one count costs seconds, so the
search's budget (``NAMING_BUDGET_S``, S156) is spent by the judgement's own two counts and none is named, as below the
bound where a large piece's first check spends it.

A Move of any type or a Scale whose held pieces include one past the bound is judged here too, whole (item E14d, decision
534): ``relocation`` makes its trial, the whole sketch and the pieces holding the selection named; ``relocate`` is the
worker's run of the same model operation on it, its rounds of dropped constraints included (only the held pieces are
solved), and answers with those pieces as it left them, or the refusal in its own words and code. The window takes the
answer and solves nothing of those pieces itself.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import _split, pieces_past_bound, solve_sketch

NAMING_BUDGET_S = 0.3  # the time the names' search may take on a large piece; past it none is named (S156)


@dataclass(frozen=True)
class Trial:
    """A new item past the bound, to be judged by its piece's own count: the job's values and the words around it."""

    # "constraint", "dimension", "driving" (Toggle Driving), "fix" (Fix, judged by its solve alone), "value" (a
    # dimension's new value, judged by its solve alone with the sketch's sides kept: item E14b, decision 524 (c)) or
    # "relocate" (a Move or a Scale run whole: item E14d, decision 534)
    kind: str
    what: str  # what is checked, in the status bar's words: "Horizontal", "the dimension d3", "Toggle Driving on d3"
    undone: str  # what did not happen when the check does not end with it: "Horizontal was not added"
    # the job's: the piece with the item ("with"), without it ("without", None for a Fix), "item", "counted", "naming",
    # "budget"
    params: dict[str, Any]
    curves: int  # the piece's curves


def trial(
    kind: str, what: str, undone: str, sketch: Sketch, item: str, before: dict[str, Any], naming: bool, budget: float = NAMING_BUDGET_S, also: tuple[str, ...] = ()
) -> Trial | None:
    """The trial of ``item`` (a constraint or a dimension of ``sketch``, the working copy with it) when the piece that
    holds it is past the bound, else None: judged at once by the sketch's report, as before. ``before`` is the working
    copy's params without it (for Toggle Driving, the dimension still driven); ``naming``: a refusal names what already
    sets it. Both sides are cut to the piece: the pieces share no equation (decision 104). A Fix (``kind`` "fix") takes
    no judgement by the freedoms (reference 9.3: only a conflict or a collapse refuses it), so its trial is the piece
    solved with it, counted on neither side (``counted`` False; decision 514, Mr. Hamilton's row 6); ``also``, the other
    Fixes of one Fix on several items, whose pieces past the bound join the cut. A dimension's new value (``kind``
    "value", item E14b) is judged as a Fix is, by the piece solved with it, its sides kept as the editor's own solve
    keeps them (item E10); ``also``, the dimensions whose expressions name it and follow it, whose pieces past the
    bound join the cut (the review's note (f), S232). A value's look moves nothing of the working copy (``seated``
    False): the solve reads what is changing from the geometry as the old value left it."""
    found = pieces_past_bound(sketch, (item, *also), seated=kind != "value")
    if found is None:
        return None
    keep = set(found)
    counted = kind not in ("fix", "value")
    params = {
        "with": cut(sketch.to_params(), keep), "without": cut(before, keep) if counted else None, "item": item, "counted": counted,
        "naming": naming, "budget": float(budget), "keep_sides": kind == "value",
    }  # fmt: skip
    return Trial(kind, what, undone, params, len(keep))


def wanted_trial(wanted: Any, what: str, undone: str) -> Trial:
    """The trial of a piece a window's run of a parameter command asked for (``solve.Wanted``; item E14e, decision 541
    (b)): the piece as the regeneration read it, the new values in it, solved alone with its sides kept as the
    regeneration's own solve keeps them, counted on neither side, as a dimension's new value is (kind "value")."""
    params = {
        "with": cut(wanted.params, set(wanted.entities)), "without": None, "item": "", "counted": False, "naming": False,
        "budget": float(NAMING_BUDGET_S), "keep_sides": True,
    }  # fmt: skip
    return Trial("value", what, undone, params, len(wanted.entities))


def cut(params: dict[str, Any], entities: set[str]) -> dict[str, Any]:
    """``params`` cut to ``entities`` and the constraints and dimensions of the pieces they make up."""
    sketch = Sketch.from_params(params)
    items = {i.id for piece in _split(sketch) if piece.entities[0] in entities for i in (*piece.constraints, *piece.dimensions)}
    return {
        **params,
        "entities": [e for e in params["entities"] if e["id"] in entities],
        "constraints": [c for c in params["constraints"] if c["id"] in items],
        "dimensions": [d for d in params.get("dimensions", []) if d["id"] in items],
    }


def relocation(what: str, undone: str, sketch: Sketch, selection: list[str], op: dict[str, Any]) -> Trial | None:
    """A Move's or a Scale's trial (item E14d, decision 534) when a piece holding ``selection`` is past the bound
    (``relocate.held_past_bound``), else None: it is run at once, its held pieces solved alone. ``op`` is the operation
    as the worker runs it (``relocate``) on the whole sketch; ``cut`` names the held pieces' items it answers with."""
    from jjcad.core.sketch.relocate import held_past_bound, holding

    found = held_past_bound(sketch, selection)
    if found is None:
        return None
    # the worker runs on the whole sketch, so a refusal it raises names each entity by its place in the sketch, as within
    # the bound (Mr. Hamilton's row 5, S247); it answers with the held pieces alone, the ones the relocation can change
    held = holding(sketch, set(found))
    cut = {"entities": list(held.entities), "constraints": list(held.constraints), "dimensions": list(held.dimensions)}
    return Trial("relocate", what, undone, {"relocate": dict(op), "with": sketch.to_params(), "cut": cut, "item": "", "counted": False}, len(found))


def _refusal(exc: BaseException) -> dict[str, Any]:
    """A refusal raised in the worker as JSON: its words, its code and what is at fault, so the window says it as the
    model operation would have at once."""
    from jjcad.core.errors import code_of

    return {
        "message": str(exc), "code": code_of(exc), "params": [str(p) for p in getattr(exc, "error_params", ())],
        "ids": [str(i) for i in getattr(exc, "error_ids", ())], "fixes": [f.to_dict() for f in getattr(exc, "error_fixes", ())],
        "detail": str(getattr(exc, "detail", "") or ""),
    }  # fmt: skip


def relocate(params: dict[str, Any], report: Callable[[float | None, str], None] | None = None) -> dict[str, Any]:
    """The worker's run of a Move or a Scale past the bound (item E14d, decision 534): the model operation on the whole
    sketch (``relocation``: a refusal names each entity by its place in it, as within the bound, S247 (5)), its held
    solves and rounds of dropped constraints, as it runs at once within the bound. The answer: "ok" with the held pieces
    (the trial's ``cut``) as it left them and the operation's result; "refused" with the refusal's words and code;
    "apart" with a Tangent's parted ends (the solver's error the window words). Any other error fails the job."""
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.scale import scale_entities
    from jjcad.solver.backend import SolverError, apart_of

    tell = report or _quiet
    op = params["relocate"]
    tell(None, "Settling the sketch round the moved selection")  # no figure: a held solve gives none along the way
    sketch = Sketch.from_params(params["with"])
    try:
        if op["kind"] == "scale":
            result: Any = scale_entities(sketch, list(op["items"]), str(op["point"]), float(op["factor"]))
        else:  # a Point to Position's position comes as a list: the operation reads it by index, as a tuple's
            result = move_entities(sketch, list(op["items"]), MoveSpec(**op["spec"]))
    except SketchError as exc:
        return {"status": "refused", "error": _refusal(exc)}
    except SolverError as exc:
        if apart_of(exc) is None:
            raise
        return {"status": "apart", "error": {**_refusal(exc), "constraint": apart_of(exc)}}
    fields = {key: list(value) if isinstance(value, tuple) else value for key, value in result._asdict().items()}
    # each of the cut's tables made a set once (S248 (4): made again for each entity, constraint and dimension of the
    # whole sketch, as ``modify_ops._answer``'s was, S245 (5))
    cut = {key: set(params["cut"][key]) for key in ("entities", "constraints", "dimensions")}
    after = {
        "entities": [e.to_dict() for eid, e in sketch.entities.items() if eid in cut["entities"]],
        "constraints": [c.to_dict() for cid, c in sketch.constraints.items() if cid in cut["constraints"]],
        "dimensions": [d.to_dict() for did, d in sketch.dimensions.items() if did in cut["dimensions"]],
    }
    return {"status": "ok", "after": {**params["with"], **after}, "result": fields}


def _quiet(_fraction: float | None, _message: str) -> None:
    return None


def judge(params: dict[str, Any], report: Callable[[float | None, str], None] | None = None) -> dict[str, Any]:
    """The judgement of a trial's item (``trial``): the piece with it solved and counted, then without it counted, and
    where it adds nothing (its freedoms do not fall, or the solver names it redundant) and ``naming`` asks, what already
    sets it, while the budget lasts. The ``sketch.judge`` job's worker (``core.jobs``: ``report(fraction, message)`` its
    progress) and the typed way's call at once. The answer is JSON: the solve's status and what it names, the two counts,
    the names, and the piece's entities as solved (only when the solve is ok). A solve that fails refuses the item on its
    own, so the piece without it is not counted (Mr. Hamilton's row 8: a count never read), ``dof_without`` then the
    solve's; a Fix's trial (``counted`` False) is the solve alone, a failed one diagnosed to name what it conflicts with,
    as at a commit past the bound."""
    if "relocate" in params:  # a Move or a Scale past the bound, run whole (item E14d)
        return relocate(params, report)
    tell = report or _quiet
    start = time.perf_counter()
    item = str(params["item"])
    budget = float(params.get("budget", NAMING_BUDGET_S))
    counted = bool(params.get("counted", True))
    tell(0.0, "Counting the piece's degrees of freedom with it" if counted else "Solving the piece with it")
    solved = Sketch.from_params(params["with"])
    found = solve_sketch(solved, probe=False, count_all=counted, keep_sides=bool(params.get("keep_sides")))
    dof_without = found.dof
    if counted and found.ok:
        tell(0.5, "Counting them without it")
        dof_without = solve_sketch(Sketch.from_params(params["without"]), write=False, probe=False, count_all=True).dof
    named: list[str] = []
    if params.get("naming") and counted and found.ok and (found.dof >= dof_without or item in found.redundant) and time.perf_counter() - start <= budget:
        named = already_setting(solved, item, budget)
    return {
        "status": found.status, "dof": found.dof, "dof_without": dof_without, "conflicting": list(found.conflicting),
        "redundant": list(found.redundant), "partially_redundant": list(found.partially_redundant), "degenerate": list(found.degenerate),
        "closed": list(found.closed), "reach": str(found.reach), "flipped": bool(found.flipped), "named": named,
        # what the reach's words name and each Tangent's touching points, for a regeneration that reads this answer in
        # place of the piece's solve (item E14e)
        "reach_ids": [str(i) for i in getattr(found.reach, "error_ids", ())],
        "holding": {cid: list(points) for cid, points in found.holding.items()} if found.ok else {},
        "entities": [entity.to_dict() for entity in solved.entities.values()] if found.ok else [],
        # each offset link's distance as the solve left it: taken with the geometry, so the next solve seats nothing
        "links": {c.id: float(c.params.get("distance", 0.0)) for c in solved.constraints.values() if c.type == "offset"} if found.ok else {},
    }  # fmt: skip


# -- what already sets a new item (item E9; decision 290, b.9) -----------------------------------------------------


def already_setting(with_new: Sketch, new_id: str, budget: float = NAMING_BUDGET_S) -> list[str]:
    """The existing constraints and dimensions that already set what ``new_id`` (a constraint or a dimension) would
    (item E9; better than Fusion, decision 290, b.9): a minimal set that keeps it redundant, found by a deletion
    filter judged by the degrees of freedom (KB A3). Only the new one's piece of the sketch is read (pieces share no
    equation, decision 104), every piece of it counted (``count_all``: below the bound the same, past it its freedoms).
    Each candidate, the new one's neighbours (what shares an entity with it) first and the newest first, is dropped
    while the new one stays redundant without it, with whatever names it (an offset link's dimension goes with its
    link: round 1's blocker), and kept where dropping it would take a kept one with it; a drop that leaves a sketch that
    does not load names none (round 2). Each time the set found so far may be whole (the neighbours tried, or a
    candidate kept), it is tried alone, every other candidate gone, the dropped ones too; once it alone keeps the new
    one redundant it is the answer. Where two sets each set it (a line's Horizontal and the Fix on both its ends) the
    older is named. Past ``budget``, or where the new one takes a degree of freedom away though the solver called it
    redundant, none is named and the approved words stand alone (S156)."""
    start = time.perf_counter()
    params = piece_params(with_new, new_id)
    rows, dimensions = params["constraints"], params.get("dimensions", [])
    order = [row["id"] for row in [*rows, *dimensions]]
    if not redundant_without(params, new_id, set()):
        return []
    touched = {ref.split(".")[0] for ref in next(r for r in [*rows, *dimensions] if r["id"] == new_id).get("refs", [])}
    newest = [row for row in reversed([*rows, *dimensions]) if row["id"] != new_id]
    near = [row["id"] for row in newest if touched & {ref.split(".")[0] for ref in row.get("refs", [])}]
    candidates = near + [row["id"] for row in newest if row["id"] not in near]  # the neighbours first, then the rest
    named_with = {c: with_dependents(params, c) - {new_id} for c in candidates}  # once, not at every check (round 3)
    dropped: set[str] = set()
    kept: list[str] = []
    for index, candidate in enumerate(candidates):
        if time.perf_counter() - start > budget:  # read before every pair of solves
            return []
        gone = dropped | named_with[candidate]
        try:
            if gone & set(kept):  # dropping it would take a kept one with it (round 3's note): it is kept too
                kept.append(candidate)
            elif redundant_without(params, new_id, gone):
                dropped = gone
                if index + 1 != len(near):
                    continue
            else:
                kept.append(candidate)
        except SketchError:  # a sketch that does not load: no set can be vouched for, so none is named (round 2)
            return []
        if time.perf_counter() - start > budget:
            return []
        # the kept set alone: every other candidate gone, the dropped ones too (round 2's blocker: with the dropped
        # still in, a line's three Fixes named one end's Fix alone)
        if not kept:
            continue
        others = set().union(*(named_with[c] for c in candidates if c not in kept))
        if not others & set(kept):
            try:
                if redundant_without(params, new_id, others):
                    return sorted(kept, key=order.index)
            except SketchError:
                return []
    return sorted(kept, key=order.index)


def piece_params(sketch: Sketch, item_id: str) -> dict[str, Any]:
    """``sketch``'s params cut to the piece that holds the constraint or dimension ``item_id``."""
    params = sketch.to_params()
    for piece in _split(sketch):
        items = {c.id for c in piece.constraints} | {d.id for d in piece.dimensions}
        if item_id in items:
            entities = set(piece.entities)
            return {
                **params,
                "entities": [e for e in params["entities"] if e["id"] in entities],
                "constraints": [r for r in params["constraints"] if r["id"] in items],
                "dimensions": [d for d in params.get("dimensions", []) if d["id"] in items],
            }
    return params


def with_dependents(params: dict[str, Any], item_id: str) -> set[str]:
    """``item_id`` and every constraint or dimension that names it (an offset link's dimension names its link)."""
    found, grown = {item_id}, True
    while grown:
        named = {row["id"] for row in [*params["constraints"], *params.get("dimensions", [])] if found & set(row.get("refs", []))}
        grown = not named <= found
        found |= named
    return found


def redundant_without(params: dict[str, Any], new_id: str, gone: set[str]) -> bool:
    """Whether ``new_id`` still takes no degree of freedom away with the constraints and dimensions ``gone``, every
    piece counted (``count_all``: past the bound a piece's freedoms are otherwise left out, and every drop read as no
    change)."""
    without = {
        **params,
        "constraints": [r for r in params["constraints"] if r["id"] not in gone],
        "dimensions": [d for d in params.get("dimensions", []) if d["id"] not in gone],
    }
    alone = {
        **without,
        "constraints": [r for r in without["constraints"] if r["id"] != new_id],
        "dimensions": [d for d in without["dimensions"] if d["id"] != new_id],
    }
    with_it = solve_sketch(Sketch.from_params(without), write=False, probe=False, count_all=True).dof
    return with_it >= solve_sketch(Sketch.from_params(alone), write=False, probe=False, count_all=True).dof
