"""``SketchFeature``: the one history feature that holds a whole sketch in
its params (plan 2.1), registered through the public API like every
other feature.

``execute`` solves the stored sketch (its coordinates are the start point,
so a saved, solved sketch converges at once), builds the OCCT edges and
closed profiles on the plane and stores a ``SketchResult`` in
``ctx.sketches``. A sketch is not a body.

A sketch whose constraints cannot be solved is still a valid feature: the
result carries the unsolved coordinates, with the report saying what
conflicts, so the user can open the sketch and fix it (reference 9.3).

Its dimensions are the document's model parameters (``d1``, ``d2``...,
reference 10.5): ``model_parameters`` hands them to the document and
``set_model_parameter`` takes an evaluated value, a new expression or a
comment back (copy-on-write, so an undo record that shares the old params
is never changed under it).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from jjcad.core import state
from jjcad.core.document import Feature, RegenContext
from jjcad.core.expressions import number_text
from jjcad.core.parameters import ModelParameter
from jjcad.core.sketch.dimensions import unit_of
from jjcad.core.sketch.model import DEFAULT_OPTIONS, Sketch
from jjcad.core.sketch.profiles import SketchResult, build_result, plane_from_params
from jjcad.core.sketch import shown
from jjcad.core.sketch.solve import GivenPieces, ProvenPieces, SolveReport, solve_sketch

# Item E28: a regeneration that finds the sketch's params the very ones its last build was made from, on the same plane,
# keeps that build and solves nothing. False solves and builds every sketch at every regeneration, the form this one is
# proved equal to (tests/unit/sketch/test_insert_job.py).
REUSE_BUILD = True


def structure_key(params: dict[str, Any]) -> str:
    """What a value-only change leaves alone: the entities, the constraints
    and the dimensions' types, references, driven flags and quadrants."""
    return json.dumps([
        [[e.get("id"), e.get("type")] for e in params.get("entities", [])],
        [[c.get("id"), c.get("type"), c.get("refs")] for c in params.get("constraints", [])],
        [[d.get("id"), d.get("type"), d.get("refs"), bool(d.get("driven")), d.get("quadrant", 0), bool(d.get("diametral", False))] for d in params.get("dimensions", [])],
    ], sort_keys=True)


def same_params(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Whether two params are one sketch's with no look inside its lists: a change makes a new list of what it changes
    (``set_model_parameter``, an edit's new params), and an undo step puts back the very lists it took. Its ``options`` are
    not asked: they say what is shown of it, and nothing of it is built by them (``SketchFeature._give``)."""
    return a is b or (a.keys() == b.keys() and all(k == "options" or a[k] is b[k] or (not isinstance(a[k], list) and a[k] == b[k]) for k in a))


class SketchFeature(Feature):
    type_name = "Sketch"

    def __init__(self, name: str, params=None) -> None:
        super().__init__(name, params)
        if not self.params:
            self.params = Sketch().to_params()
        self._solve_cache: tuple[str, SolveReport] | None = None  # (structure key, last good report)
        self.last_solve_was_value_only = False
        # each piece's last proven solve, by its params (item E14b): this feature's solves, the editor's and the
        # regeneration's, carry a piece a change did not touch instead of loading it again
        self.proven = ProvenPieces()
        self._built: SketchResult | None = None  # the last regeneration's result: its faces kept where nothing changed (E14b)
        self._built_from: tuple[dict[str, Any], Any] | None = None  # the params and the plane that result was built from
        # a large sketch's build before this one, so that an undo or a redo of the step between them builds nothing
        # (item E28: an insert into the open sketch undone and done again stood 90 s at 279,649 curves)
        self._before: tuple[SketchResult, tuple[dict[str, Any], Any]] | None = None
        # the window's hand-over for one parameter command's run (``pieces_given``, item E14e): the regeneration reads a
        # piece past the bound as a worker solved it, or stops and asks for it; None at every other time
        self.given: GivenPieces | None = None

    def sketch(self) -> Sketch:
        """A working copy of the stored sketch."""
        return Sketch.from_params(self.params)

    def hand_over(self, result: SketchResult, plane: Any) -> None:
        """A build of these very params made elsewhere (a worker's, item E28) taken as this feature's last: the next
        regeneration keeps it while the params and the plane stand (``REUSE_BUILD``)."""
        self._keep_before(len(result.edges))
        self._built, self._built_from = result, (self.params, plane)

    def take(self, made: SketchFeature) -> Callable[[], None]:
        """The build ``made`` holds taken as this feature's, for the very params this one is about to be given (an edit of
        the open sketch a worker made whole, ``SketchEditor.take_built``), with what was read of them beforehand. What
        it gives back puts this feature's own builds back, for an edit that is refused."""
        assert made._built is not None and made._built_from is not None
        own = (self._built, self._built_from, self._before)

        def put_back() -> None:
            self._built, self._built_from, self._before = own

        self._keep_before(len(made._built.edges))
        self._built, self._built_from = made._built, made._built_from
        state.hand_over(made, self)
        return put_back

    def _keep_before(self, curves: int) -> None:
        """The last build kept beside the one that takes its place, where either is large."""
        if self._built is not None and self._built_from is not None and max(curves, len(self._built.edges)) >= shown.LARGE_SKETCH:
            self._before = (self._built, self._built_from)
        else:
            self._before = None

    def built_of(self, params: dict[str, Any]) -> SketchResult | None:
        """The last build, where it is of these very params and of a large sketch: an editor reads it instead of
        solving them once more (item E28)."""
        if self._built is None or self._built_from is None or len(self._built.edges) < shown.LARGE_SKETCH or self._built.report.reach or self._built.name != self.name:
            return None
        return self._built if same_params(self._built_from[0], params) else None

    def execute(self, ctx: RegenContext) -> None:
        plane = plane_from_params(dict(self.params.get("plane") or Sketch().plane), ctx.bodies, self.name)
        if self._before is not None and self._before[0].name == self.name and self._before[1][1] == plane and same_params(self._before[1][0], self.params):
            before, self._before = self._before, None  # the step between the two undone or done again: they change places
            if self._built is not None and self._built_from is not None:
                self._before = (self._built, self._built_from)
            self._built, self._built_from = before
        made_from = self._built_from
        if REUSE_BUILD and self.given is None and self._built is not None and self._built.name == self.name and made_from is not None and same_params(made_from[0], self.params) and made_from[1] == plane:
            # nothing this build reads has changed since the last: the very params (a change makes new ones, a
            # parameter's included) on the same plane. A large insert's design was solved and built again at every
            # command: 8.9 s a regeneration at 279,649 curves (item E28, session PP76)
            self._give(ctx, self._built)
            return
        sketch = self.sketch()
        key = structure_key(self.params)
        previous = self._solve_cache[1] if self._solve_cache is not None and self._solve_cache[0] == key else None
        # the stored geometry is the last edit's solution; a parameter's change of a dimension's value since is solved
        # keeping its sides, or the report is failed and flipped (item E10)
        try:
            report = solve_sketch(sketch, previous=previous, keep_sides=True, proven=self.proven, given=self.given)
        except RuntimeError as stop:  # the window's run (``solve.pieces_wanted``): the pieces it has a worker solve, as this regeneration read them
            pieces = getattr(stop, "pieces", None)
            if pieces is not None and self.given is not None:
                kept = (self.given.kept or {}).get(self.name)
                if kept is not None and kept[1] == (self.params, plane):
                    # the params and the plane this sketch's build was made from when the check began: a refusal's
                    # put-back, in any run of the check, or a set that leaves this sketch alone. That build is the design
                    # as it was, so nothing is asked for (item-check rounds 1 and 2: after a met value the stored geometry
                    # is the old one, and a put-back asked for its piece again and left the sketch out of the design)
                    self._built, self._built_from = kept
                    ctx.sketches[self.name] = kept[0]
                    return
                self.given.want(self.name, self.params, pieces)
            raise
        # by the path taken (the review's note (e), S232): a full solve that carries every piece probes nothing either
        self.last_solve_was_value_only = previous is not None and report.status == "ok" and report.value_only and previous.status == "ok"
        self._solve_cache = (key, report) if report.status == "ok" else None
        if report.reach:  # solved past the sketch's reach (item E25): the stored geometry is built, never the far places
            sketch = self.sketch()
        result = build_result(self.name, sketch, plane, report, previous=self._built)
        self._keep_before(len(result.edges))
        self._built = ctx.sketches[self.name] = result
        self._built_from = (self.params, plane)

    def _give(self, ctx: RegenContext, built: SketchResult) -> None:
        """A kept build given again, its sketch showing what the params now say: a box ticked since is written in the build's
        own sketch, and an undo or a redo puts back params with the box as it was."""
        built.sketch.options = {**DEFAULT_OPTIONS, **self.params.get("options", {})}
        ctx.sketches[self.name] = built

    def id_counters(self) -> dict[str, int]:
        """The sketch's own counters (``next_ids``): the design keeps each as a mark an undo does not lower."""
        return {str(prefix): int(number) for prefix, number in self.params.get("next_ids", {}).items()}

    # -- model parameters (reference 10.5) --------------------------------------------------
    def model_parameters(self) -> list[ModelParameter]:
        """The dimensions by name (the d-number, or the name a rename gave it, chunk 4 item 14), each with its ID."""
        out = []
        for d in self.params.get("dimensions", []):
            value = float(d["value"])
            out.append(ModelParameter(
                d.get("name") or d["id"], str(d.get("expr") or number_text(value)), value, unit_of(d["type"]),  # an angle or a sweep in degrees
                bool(d.get("driven", False)), self.name, str(d.get("comment", "")), id=d["id"],
            ))
        return out

    def set_model_parameter(self, name: str, *, value: float | None = None, expr: str | None = None, comment: str | None = None,
                            new_name: str | None = None) -> None:
        dimensions = [dict(d) for d in self.params.get("dimensions", [])]
        for d in dimensions:
            if (d.get("name") or d["id"]) == name:
                if value is not None:
                    d["value"] = float(value)
                if expr is not None:
                    d["expr"] = str(expr)
                if comment is not None:
                    d["comment"] = str(comment)
                if new_name is not None:
                    d.pop("name", None)
                    if new_name != d["id"]:
                        d["name"] = str(new_name)  # the ID stays; back to the d-number, no name is stored (as Dimension.to_dict)
                self.params = {**self.params, "dimensions": dimensions}
                return
        raise KeyError(name)



@contextmanager
def pieces_given(document: Any, given: GivenPieces) -> Iterator[GivenPieces]:
    """``given`` handed to every sketch feature of ``document`` for the run inside the block and taken away after it,
    whatever the run did (item E14e, decision 541 (b): a given result is used only by the run it was made for)."""
    features = [feature for feature in document.features if isinstance(feature, SketchFeature)]
    if given.kept is None:  # the check's first run: each sketch's build as it stands now, the design as it was
        given.kept = {f.name: (f._built, f._built_from) for f in features if f._built is not None and f._built_from is not None}
    for feature in features:
        feature.given = given
    try:
        yield given
    finally:
        for feature in features:
            feature.given = None
