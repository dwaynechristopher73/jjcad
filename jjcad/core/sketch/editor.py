"""``SketchEditor``: the sketch being edited, and ``EditSketch``, the one
undoable command every sketch action becomes (plan 2.4).

The editor owns a *working copy* of its feature's sketch. Tools draw into
the working copy, solve it and then ``commit``: one ``EditSketch`` command
(old params, new params) goes through ``Session.push``, so Ctrl+Z inside a
sketch undoes one completed action (U11), the document is dirty, the
timeline refreshes and ``Document.regenerate`` runs (a solve plus wire
building). After an undo or redo the working copy is re-read from the
feature's params. A commit whose solve fails or degenerates is refused:
the working copy is restored and the report says why.

The editor also holds what the UI needs around the geometry: the active
tool (an interaction handler), the sketch selection and the hovered item,
and the camera to go back to on Finish Sketch. It knows nothing about Qt.

The sketch selection (chunk 2, API 1.7 ``Session.sketch_selection``) is a
list of items kept apart from the 3D element selection: entity IDs
(``L1``), point references (``L1.end``, ``C1.center``), constraint IDs
(``K3``, a badge) and profiles (``profile:L1+L2+L3+L4``, the id made from the profile's boundary, item E2).
``describe_selection`` gives the status bar text in Fusion's words ("2 Sketch
Lines selected", "3 objects selected"; chunk 6b item F7). Entering a sketch clears the 3D selection and leaving it
clears the sketch selection (plan 1.2 departure and the chunk 2 Confirm
row).

Profiles (reference 2.1, 8; measured 118 ms for a 400-entity split):
``regions`` and ``region_faces`` are a cache refreshed from the feature's
regenerated result on every commit (a drag's release, a tool's entity,
undo, redo) and when Show Profile is switched on, never per drag frame or
hover; while a drag is in progress the controller hides the fill. With
``show_profile`` off the cache is empty, so nothing is drawn or picked.
``linetype`` is the Sketch Palette's choice for new geometry;
``toggle_construction`` is the X key (2.4).
"""

from __future__ import annotations

import copy
import logging
import math
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import Any, NamedTuple

from jjcad.core.commands import Command
from jjcad.core.document import Document, Feature
from jjcad.core import errors as error_codes
from jjcad.core.errors import Fix, carry, coded, worded
from jjcad.core.expressions import PLAIN, Quantity, evaluate, names_in, number_text
from jjcad.core.parameters import ModelParameter, Resolved, evaluate_parameters, gone_names_in, resolved_words
from jjcad.core.selection import SKETCH_TYPE_NAMES, selection_words, sketch_type_name
from jjcad.core.sketch.check import refusal_code
from jjcad.core.sketch.describe import collapse_words, describe_constraints, describe_entities, describe_ref
from jjcad.core.sketch.dimension_display import offset_for_text
from jjcad.core.sketch.dimensions import check_value, measure, order_refs_for_extent
from jjcad.solver.backend import DEGENERATE_LENGTH, SolverError, apart_of
from jjcad.core.sketch.constraints import ConstraintSpec, horizontal_vertical_names
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.entity_types import entity_spec, spec_of
from jjcad.core.sketch import judgement, shown
from jjcad.core.sketch.hittest import Nearby
from jjcad.core.sketch.model import Circle, Constraint, Dimension, DEFAULT_OPTIONS, LINETYPES, Sketch, SketchError, entity_from_dict, plain_copy
from jjcad.core.sketch.profiles import SketchPlane, plane_from_params
from jjcad.core.sketch.snaps import Snap, SnapContext, find_drop_point
from jjcad.core.sketch.snaps import build_context as build_snap_context
from jjcad.core.sketch.solve import SolveReport, pieces, solve_sketch, word_report
from jjcad.core.units import format_length

log = logging.getLogger(__name__)
# an add past the bound judged at once while a window is open (item E14, Mr. Hamilton's row 2 of S219 (2)): the window's
# collectors look first and check it in a worker, so one that reaches here is an add the window made without its look
# (an add-on's typed command, or a look that found no trial where the run does), and it stalls the window's thread
AT_ONCE_IN_THE_WINDOW = (
    "%s on a piece of %s curves was judged at once on the window's thread, by %s: a window's add past the bound goes "
    "through its look first (jjcad.plugins.sketch.judging.run_judged)"
)


class _Judged(NamedTuple):
    """A trial's answer (``judgement.judge``) as the add reads it: the solve's report with the new item, the piece's
    freedoms without it, what already sets it, and the piece's entities as solved with it."""

    report: SolveReport
    dof_without: int
    named: list[str]
    entities: list[dict[str, Any]]
    links: dict[str, float]  # each offset link's distance as that solve left it (item E14b)

    def take(self, sketch: Sketch) -> None:
        """The piece's solved entities into ``sketch``, where every equation is met: its solve then moves nothing. An
        offset link's distance comes with its copies, so the next solve finds them seated and shifts them no further."""
        for data in self.entities:
            sketch.entities[data["id"]] = entity_from_dict(data)
        for link_id, distance in self.links.items():
            link = sketch.constraints.get(link_id)
            if link is not None:
                link.params["distance"] = float(distance)


def turned_over(document: Document) -> list[str]:
    """The sketches whose last regeneration was refused because only their mirror solves (item E10)."""
    return [name for name, result in document.sketches.items() if getattr(getattr(result, "report", None), "flipped", False)]


class EditSketch(Command):
    """Replace a sketch feature's params (one completed sketch action); with ``resolved``, also the other sketches'
    dimensions and the user parameters whose expressions named a dimension the edit removed (decision 176)."""

    def __init__(self, document: Document, feature: Feature, old_params: dict[str, Any], new_params: dict[str, Any], label: str = "Edit sketch",
                 resolved: Resolved | None = None) -> None:
        self.document = document
        self.feature = feature
        self.old = dict(old_params)
        self.new = dict(new_params)
        self.label = f"{label} ({feature.name})"
        by_name = {f.name: f for f in document.features}
        self.others = [(by_name[name], by_name[name].params, params) for name, params in (resolved.features.items() if resolved else ())]
        self.tables = (document.parameters.copy(), resolved.parameters.copy()) if resolved and resolved.parameters is not None else None

    def _set(self, new: bool) -> None:
        self.feature.params = dict(self.new if new else self.old)
        for feature, old, params in self.others:
            feature.params = params if new else old
        if self.tables is not None:
            table = self.tables[1 if new else 0]
            self.document.parameters.clear()
            self.document.parameters.update(table.copy())

    def do(self) -> None:
        before = turned_over(self.document)
        self._set(True)
        try:
            self.document.regenerate()
            now = [name for name in turned_over(self.document) if name not in before]
            if now:  # item E10: a value reached another sketch through an expression and only its mirror solves
                raise coded(SketchError(f"the new value would flip {now[0]} over"), "sketch.dimension.flips")
        except Exception:
            # decision 52: a regeneration that raises leaves the document as it was (the undo stack never takes this)
            self._set(False)
            self.document.regenerate()
            raise

    def undo(self) -> None:
        self._set(False)
        self.document.regenerate()


class SketchEditor:
    @property
    def sketch(self) -> Sketch:
        """The working copy. Every copy the editor takes learns the document's unit (``Sketch.length_unit``), so a
        number it writes as a dimension's expression is read back unchanged (chunk 6 item X2's review)."""
        return self._sketch

    @sketch.setter
    def sketch(self, sketch: Sketch) -> None:
        unit = getattr(getattr(self.session, "document", None), "display_unit", None)
        sketch.length_unit = getattr(unit, "value", "mm")
        # An id is never used twice in a design's life: a working copy made from params an undo put back starts past
        # every number the sketch has given (the design's marks, item E2), so the line drawn after an undo is L3.
        marks = getattr(getattr(self.session, "document", None), "id_marks", {}).get(getattr(self, "name", ""), {})
        for prefix, number in marks.items():
            sketch.next_ids[prefix] = max(sketch.next_ids.get(prefix, 0), number)
        self._sketch = sketch

    def __init__(self, session: Any, feature: Feature) -> None:
        self._probing = False  # the window looks before an add (``probe``): the add stops where it would be judged
        self._looked: judgement.Trial | None = None  # what the look found there: the trial past the bound, or None
        # a check's answer the window's worker gave (decision 481): the trial's job values and the answer, for the one run
        # of the add that follows it; an add whose own trial is another is refused, never judged here on its thread
        self.judged: tuple[dict[str, Any], dict[str, Any]] | None = None
        self.session = session
        self.feature = feature
        self.name = feature.name
        self._taking: Sketch | None = None  # an edit a worker made whole, as the working copy it leaves (``take_built``)
        self.sketch = Sketch.from_params(feature.params)
        # the stored geometry with the values a parameter may have changed since: solved keeping its sides (item E10); a
        # large sketch's last build of these very params solved them so already (item E28)
        built = self._built()
        self.report: SolveReport = self._word(self._solved(self.sketch, keep_sides=True) if built is None else copy.copy(built.report))
        self._kept_ids: tuple[int, dict[str, int]] | None = None
        self._pushing: dict | None = None  # the params this editor's commit is pushing, while it pushes them (item E14)
        self._keep_ids()
        self.plane: SketchPlane = plane_from_params(self.sketch.plane, session.document.bodies, self.name)
        self.tool: Any = None  # the running interaction handler, or None
        self.tool_id: str = ""
        self.selection: list[str] = []  # entity IDs, point references and constraint IDs
        self.hover: str | None = None  # the item under the cursor with no tool running
        self.drag: DragSession | None = None  # the direct drag in progress (reference 6.9)
        # the drag's path as ``drag_to`` was given it, and the zoom and Ctrl of its last move: what the window hands
        # ``sketch.drag`` when it is let go, whose replay makes the same solves (item E5e)
        self.drag_path: list[tuple[float, float]] = []
        self.drag_scale: float | None = None
        self.drag_ctrl = False
        self._drag_raised = False  # the drag raised a fit point's knot in the working copy (departure 31)
        self.drop: Snap | None = None  # the point the dragged point would be joined to if let go now (F24): its marker and glyph are drawn
        self.drop_refusal: str = ""  # why letting go on ``drop`` joins nothing (a line's end on its own other end): no marker then
        self.drop_pointer: Any = None  # where the pointer was when ``drop`` was found, in the caller's own units (the glyph is drawn beside it)
        self.saved_camera: Any = None  # restored on Finish when Auto look at sketch is on
        self.message: str = ""  # the last plain-English message for the status bar
        self.tool_words: str = ""  # the running tool's last prompt or refusal: gone from the status bar when the tool ends (P38, U88)
        self.linetype: str = "normal"  # for new geometry (the palette's Linetype, 2.1)
        self.regions: list[Any] = []  # core.sketch.regions.Region, smallest first (the profiles)
        self.region_faces: list[Any] = []  # the OCCT face of each region, same order
        self.region_ids: list[str] = []  # each region's id, made from its boundary (``profile:<id>`` in the selection), same order
        self._listeners: list[Callable[[str], None]] = []
        self._snap_context: SnapContext | None = None
        self.snap_context_builds = 0  # how often the snap tables were built (once per commit; the tests read it)
        self._nearby: Nearby | None = None  # a large sketch's entities by place (``nearby``, item E28)
        self._taken_nearby: Nearby | None = None
        self._arrays: tuple[Any, Any, Any, Any] | None = None  # a large sketch as it is shown open (``arrays``): the build, the report, the show options and the arrays
        self._crossings: Any = None  # geometry2d.CrossingCache for the modify tools' hover (a new one per commit)
        self.combs: set[str] = set()  # splines showing their curvature comb (display only, departure 29)
        self.comb_settings: dict[str, tuple[int, float]] = {}  # a comb's Density and Scale from Setup Curvature Display (N17), display only
        self.comb_setup: str | None = None  # the spline Setup Curvature Display is open for (N17)
        self.handle_hit: tuple[str, str] | None = None  # the spline handle a right-click landed on: (spline, t0/t1/k0/k1/f<i>a/f<i>b)
        session.subscribe(self._on_session_event)
        self._refresh_regions()

    # -- plain English (core.sketch.describe, chunk 3 item 5) -------------------------
    def _length(self, value_mm: float) -> str:
        return format_length(value_mm, self.session.document.display_unit)

    def _word(self, report: SolveReport, picked: Sequence[str] = ()) -> SolveReport:
        """Word the report's message relative to the picked items and in the document's unit."""
        return word_report(report, self.sketch, picked, self._length)

    def _solved(self, sketch: Sketch, **kwargs: Any) -> SolveReport:
        """``solve_sketch`` with the sketch feature's proven pieces (item E14b, decision 516): every solve an edit makes
        (its own, the commit's, the commit's read-back, the history event's) carries a piece standing at params a solve
        proved, never loading it again; a piece the edit touched, or one anything else wrote into, is solved as before,
        so the commit's safety net still proves it (decision 52)."""
        return solve_sketch(sketch, proven=getattr(self.feature, "proven", None), **kwargs)

    def words_for(self, ids: Sequence[str], picked: Sequence[str] = ()) -> str:
        """Constraints and dimensions in words ("the Fix constraints on this line's two ends", "d1 (40 mm)")."""
        return describe_constraints(self.sketch, ids, picked, self._length)

    # -- events -------------------------------------------------------------------
    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners = [c for c in self._listeners if c != callback]

    def snap_context(self) -> SnapContext:
        """The snap finders' tables for the working copy (``core.sketch.snaps``):
        built on first use after a change of the sketch (a commit, undo, redo,
        a refused edit) and kept for every cursor move until the next one."""
        if self._snap_context is None or self._snap_context.sketch is not self.sketch:
            self._snap_context = build_snap_context(self.sketch)
            self.snap_context_builds += 1
        return self._snap_context

    def nearby(self) -> Nearby | None:
        """A large sketch's entities by place, for a pick (``hittest.pick``): made on first use after a change of the
        sketch, as ``snap_context`` is. None for a sketch small enough to ask whole, and while a drag moves it."""
        if len(self.sketch.entities) < shown.LARGE_SKETCH or self.drag is not None:
            return None
        if self._nearby is None or self._nearby.sketch is not self.sketch:
            self._nearby = Nearby(self.sketch)
        return self._nearby

    def arrays(self) -> Any:
        """A large sketch ready to draw while it is open (``core.sketch.shown``, item E28): everything in it but what is
        selected or hovered, which is drawn over it. The design's own build's where it shows the same; None for a
        sketch small enough to show by its shapes, and while a drag moves it."""
        sketch = self.sketch
        if len(sketch.entities) < shown.LARGE_SKETCH or self.drag is not None:
            return None
        result = self.session.document.sketches.get(self.name)
        if result is None or result.sketch.entities.keys() != sketch.entities.keys():
            return None  # the edit is not the design's yet
        construction = bool(sketch.options.get("show_construction", True))
        options = (construction, *shown.options_of(sketch))
        kept = self._arrays
        same = kept is not None and kept[0] is result and kept[1] is self.report and kept[2][0] is construction  # the same curves in the same colours
        if kept is not None and same and kept[2] == options:
            return kept[3]
        own, built = self.report, result.report
        alike = own.status == built.status and own.conflicting == built.conflicting and own.constrained == built.constrained  # the same colours
        hidden = not construction and any(entity.linetype == "construction" for entity in sketch.entities.values())
        if alike and not hidden:
            arrays = shown.of_result(result)
        else:
            arrays = shown.arrays_of(result, report=own, construction=construction, curves=kept[3] if kept is not None and same else None)
        self._arrays = (result, own, options, arrays)
        return arrays

    def notify(self, event: str) -> None:
        """``"sketch"`` (geometry or report changed), ``"selection"``, ``"hover"``, ``"tool"``, ``"preview"``. Nothing is
        told while the window looks before an add (``probe``): what it changes is a copy, put back."""
        if self._probing:
            return
        if event == "sketch":
            self._snap_context = None  # the geometry changed: the next snap query rebuilds the tables
            self._crossings = None  # and the modify tools' crossing lists start again
            self._nearby, self._taken_nearby = self._taken_nearby, None  # and a large sketch's places, but those a worker made of it
        for callback in list(self._listeners):
            callback(event)

    def _on_session_event(self, event: str) -> None:
        if event == "history" and self.session.active_sketch is self:
            # undo, redo or another command touched the document: re-read the working copy
            if self.feature not in self.session.document.features:
                return
            # the first history event after a push is that push's (at once, or at its command's end): read once, then
            # every later one (an undo, a redo, another command) is read whole
            own, self._pushing = self._pushing is not None and self.feature.params == self._pushing, None
            handed = getattr(self.feature, "given", None)
            built, made_from = getattr(self.feature, "_built", None), getattr(self.feature, "_built_from", None)
            taken, self._taking = self._taking, None
            whole = self._built()
            if whole is not None:  # a large sketch just built of these very params (item E28): nothing is solved again
                self.sketch = taken if taken is not None else Sketch.from_params(self.feature.params)
                self._keep_ids()
                self.report = self._word(copy.copy(whole.report))
            elif handed is not None and built is not None and made_from is not None and made_from[0] == self.feature.params and not built.report.reach:
                # a parameter command the window ran (item E14e): the design's build of these very params, made from a
                # worker's answers or read as it stood when the check began, is the working copy, so no piece is solved
                # here (item-check round 2: after a met value the params hold the old geometry, and solving them again
                # here took 17 s at 2,000 segments)
                self.sketch = Sketch.from_params(built.sketch.to_params())
                self._keep_ids()
                self.report = self._word(copy.copy(built.report))
            else:
                self.sketch = Sketch.from_params(self.feature.params)
                self._keep_ids()
                # as the regeneration solved it (item E10); this editor's own commit, the params it has just solved, read
                # again through the value-only path, which keeps a count the person asked for where its piece stands as
                # counted (item E14: re-solved whole, a counted piece past the bound was uncounted again at every commit);
                # a parameter command the window ran whose build is not of these params: the working copy reads the
                # pieces as the worker solved them (item E14e), and solves none of them here
                given = handed.reading() if handed is not None else None
                self.report = self._word(self._solved(self.sketch, previous=self.report if own else None, keep_sides=True, given=given))
            self._refresh_regions()
            kept = [i for i in self.selection if self.is_selectable(i)]
            pruned = kept != self.selection
            self.selection = kept
            # the running tool hears of it before anything is drawn: a modify dialog's tool drops the names the
            # change took away (Undo, Redo and Delete all land here; Dwayne's finding F1, session 7b)
            heard = getattr(self.tool, "sketch_changed", None)
            if callable(heard):
                heard()
            self.notify("sketch")
            if pruned:  # what was selected went with the change (Explode Text takes the text): the selection label follows
                self.notify("selection")

    # -- the working copy -------------------------------------------------------------
    def solve(self) -> SolveReport:
        self.report = self._word(self._solved(self.sketch))
        self.notify("sketch")
        return self.report

    def commit(self, label: str = "Edit sketch", structural: bool = True) -> SolveReport:
        """Solve the working copy and push it as one undoable action. A solve
        that fails or degenerates is refused: the working copy goes back to
        the feature's params and the report carries the message. A
        value-only change (``structural=False``: a dimension's value) keeps
        the last report's dof and flags and skips the diagnosis.

        The commit safety net (decision 52; architecture rules 5 and 8): an
        edit whose params do not solve again on their own (an undo, a redo
        and a reload start from them) or whose regeneration raises is refused
        the same way, the document and the undo stack as they were, with a
        plain-English message and never the crash dialog."""
        if self._probing:  # the window's look before an add reached no judgement: refused here, it is judged at once (``probe``)
            return SolveReport("failed", self.report.dof)
        try:
            report = self._word(self._solved(self.sketch, previous=None if structural else self.report))
        except SolverError as exc:
            if apart_of(exc) is None:
                raise
            return self._refuse(SolveReport("failed", self.report.dof), self._ends_apart(exc), said=True)
        if report.status in ("failed", "degenerate"):
            return self._refuse(report, report.message)
        resolved_text, resolved = self._resolve_removed()
        self.report = report
        self.message = report.message
        new_params = self.sketch.to_params()
        if new_params != self.feature.params:
            read_back = Sketch.from_params(new_params)
            try:
                again = word_report(self._solved(read_back, write=False, probe=False, previous=report), read_back, (), self._length)
            except Exception:  # noqa: BLE001 - the safety net: params the solver cannot even load are refused like any other (item E22 (b))
                log.exception("The commit safety net refused %s: its params could not be read back", label)
                return self._refuse(SolveReport("failed", report.dof), f"{label} was not done, so nothing changed: the result could not be read back after an undo, a redo or a reload.", said=True)
            if again.status in ("failed", "degenerate"):
                log.warning("The commit safety net refused %s: its params do not solve again: %s", label, again.message)
                return self._refuse(again, f"{label} was not done, so nothing changed: the result would not solve again after an undo, a redo or a reload. {again.message}", said=True)
            self._pushing = new_params  # what the history event of this push finds in the feature (``_on_session_event``)
            try:
                self.session.push(EditSketch(self.session.document, self.feature, self.feature.params, new_params, label, resolved))
            except Exception as exc:  # noqa: BLE001 - the safety net: whatever the regeneration raised, the edit is refused
                self._pushing = None  # never pushed: the next history event is read whole
                if error_codes.code_of(exc) == "sketch.dimension.flips":  # another sketch would turn over (item E10)
                    return self._refuse(SolveReport("failed", report.dof, flipped=True), error_codes.said(str(exc), "sketch.dimension.flips"), said=True)
                if error_codes.code_of(exc) in ("sketch.reach", "design.check"):  # another sketch past its reach; the switch's finding (E25)
                    words = error_codes.said(str(exc), str(error_codes.code_of(exc)))
                    return self._refuse(SolveReport("failed", report.dof, reach=words if error_codes.code_of(exc) == "sketch.reach" else ""), words, said=True)
                log.exception("The commit safety net refused %s: the regeneration raised", label)
                return self._refuse(SolveReport("failed", report.dof), f"{label} was not done, so nothing changed: the model could not be rebuilt with the result.", said=True)
        self._keep_ids()  # what the design keeps now: a later refusal puts the ids back no further than this
        if resolved_text:  # said with the edit's own words: Delete's, or a tool's ahead of them (decision 176)
            self.message = report.message = f"{report.message}; {resolved_text}" if report.message else resolved_text
        self._refresh_regions()
        self.notify("sketch")
        if resolved_text:
            self.notify("message")
        return report

    def _resolve_removed(self) -> tuple[str, Resolved | None]:
        """Decision 176 (item X16): the dimensions this edit removed that other expressions name. Each driving dimension
        of the working copy that named one takes its value now, the geometry unchanged; those of other sketches and
        the user parameters come back as a ``Resolved`` for the commit's one undo step. Returns the words naming every
        dependent ("" when none) and that result."""
        gone = {d.get("name") or d["id"] for d in self.feature.params.get("dimensions", []) if d["id"] not in self.sketch.dimensions}
        if not gone:
            return "", None
        dependents: list[tuple[str, list[str], float, str]] = []
        for dimension in self.sketch.dimensions.values():
            used = gone_names_in(dimension.expr, gone)
            if used and not dimension.driven:
                dimension.expr = self.sketch.plain_expr(dimension.type, number_text(dimension.value))
                dependents.append((dimension.parameter_name, used, dimension.value, dimension.unit))
        resolved = self.session.document.resolve_names(gone, skip_feature=self.feature.name)
        return resolved_words([*dependents, *resolved.dependents], self.session.document.display_unit), resolved

    def _refuse(self, report: SolveReport, message: str, said: bool = False) -> SolveReport:
        """The working copy back to the feature's params, the message kept (and said when ``said``: a caller that does
        not read a refusal's status still shows it); ``report`` carries the message back. The ids the refused edit
        took (a dimension's d-number, the sketch's id marks a refused push raised) are put back: what was never kept
        leaves no mark (item E3a's rule for a commit refused outside a transaction; item E5b)."""
        self._put_back_ids()
        self.sketch = Sketch.from_params(self.feature.params)
        self.report = self._word(self._solved(self.sketch, keep_sides=True))
        self.message = report.message = message
        log.info("Sketch edit refused: %s", message)
        self._refresh_regions()
        self.notify("sketch")
        if said:
            self.notify("message")
        return report

    def revert(self) -> None:
        """Drop uncommitted changes to the working copy (a cancelled tool, a transaction taken back): the working copy
        and the kept ids (``_keep_ids``) as the design holds them now. A d-number a window tool took outside any
        transaction for an edit it then refused (Offset's two sides) stays held; items E5c and E5d make those tools
        typed operations, whose failed transactions put the counters back."""
        self._pushing = None  # a push taken back with its transaction never sees its history event (S212 (4))
        self.sketch = Sketch.from_params(self.feature.params)
        self._keep_ids()
        self.report = self._word(self._solved(self.sketch, keep_sides=True))
        self._refresh_regions()
        self.notify("sketch")

    def _keep_ids(self) -> None:
        """The design's d-number counter and this sketch's id marks as the design keeps them now (the working copy just
        taken from the sketch's params, or a commit just kept)."""
        document = getattr(self.session, "document", None)
        if document is not None:
            self._kept_ids = (int(document.dimension_counter), dict(document.id_marks.get(self.name, {})))

    def _put_back_ids(self) -> None:
        """A refused edit's ids back to the kept ones (``_keep_ids``): a d-number its dimension took and the marks a
        refused push raised were never kept, so the next edit names what a replay of the record names."""
        document = getattr(self.session, "document", None)
        if document is None or self._kept_ids is None:
            return
        counter, marks = self._kept_ids
        document.dimension_counter = counter
        if marks:
            document.id_marks[self.name] = dict(marks)
        else:
            document.id_marks.pop(self.name, None)

    def label(self) -> str:
        return self.report.label(self.name)

    # -- a new item judged past the bound (item E14, decision 481) ----------------------------------------------------
    def probe(self, run: Callable[[], Any]) -> judgement.Trial | None:
        """The window's look before an add (item E14, decision 481): ``run`` (the command's own execute, as the window
        is about to invoke it) on a copy of the working copy, stopped where the add would be judged: the add answers as
        refused there and the command's own refusal ends the run, which is let go; nothing is committed, told or kept, the
        document's d-number counter as it was. The trial the add would be judged by, when the piece that holds the new
        item is past the bound (the window then counts it in a worker first); None when it is judged at once, as below
        the bound, or the add is refused or ends before any judgement (the add itself then says so when it runs)."""
        document = self.session.document
        held = (self.sketch, self.report, self.message, self.tool_words, self.over_constrained_by, document.dimension_counter)
        self.sketch = copy.deepcopy(self.sketch)
        self._probing, self._looked = True, None
        try:
            run()
        except Exception:  # noqa: BLE001 - the add's refusal where the look stopped it, or one before its judgement
            pass
        finally:
            self._probing = False
            self.sketch, self.report, self.message, self.tool_words, self.over_constrained_by, document.dimension_counter = held
        found, self._looked = self._looked, None
        return found

    def _trial(self, kind: str, what: str, undone: str, item: str, before: dict[str, Any], judged: bool = True, also: tuple[str, ...] = ()) -> judgement.Trial | None:
        """Where an add is judged: the trial of ``item`` when its piece is past the bound (``judgement.trial``), else
        None; with ``judged`` False (a dimension made driven from the start, or on a pattern's copy) none is made. While
        the window looks before the add (``probe``) what is found here is kept for the look, and the add stops after it.
        A refusal names what already sets a new constraint or dimension; Toggle Driving's and Fix's name none."""
        naming = kind in ("constraint", "dimension")
        found = judgement.trial(kind, what, undone, self.sketch, item, before, naming, self.NAMING_BUDGET_S, also) if judged else None
        if self._probing:
            self._looked = found
        return found

    def _answer(self, trial: judgement.Trial) -> dict[str, Any]:
        """A trial's answer as the job gives it: the window's worker's (``judged``), or at once in this process (the
        typed way: a script, the assistant); one the window gave for another trial is refused, never judged here on the
        window's thread."""
        if self.judged is None:
            if getattr(self.session, "ui", None) is not None:  # a window is open: said, naming the command
                journal = getattr(self.session, "journal", None)
                command = journal.running_command() if journal is not None else ""
                log.warning(AT_ONCE_IN_THE_WINDOW, trial.what, f"{trial.curves:,}", command or "no command")
            return judgement.judge(trial.params)
        if self.judged[0] == trial.params:
            return self.judged[1]
        log.warning("A check's answer was given for another change than %s: refused", trial.what)
        raise coded(SketchError(f"{trial.undone}: the sketch changed while it was checked, so nothing changed. Try it again."), "sketch.edit.unsolved")

    def _judged(self, trial: judgement.Trial) -> _Judged:
        """A trial's answer (``_answer``) as the add reads it."""
        answer = self._answer(trial)
        report = SolveReport(
            answer["status"], int(answer["dof"]), list(answer["conflicting"]), list(answer["redundant"]), list(answer["partially_redundant"]),
            list(answer["degenerate"]), closed=list(answer["closed"]), reach=str(answer["reach"]), flipped=bool(answer.get("flipped", False)),
        )  # fmt: skip
        if report.reach:
            report.message = report.reach
        return _Judged(report, int(answer["dof_without"]), list(answer["named"]), list(answer["entities"]), dict(answer.get("links") or {}))

    def _dof_before(self, before: SolveReport, after: SolveReport) -> int:
        """``before``'s degrees of freedom over the pieces ``after`` counts (item E14, decision 481): the person's own
        count holds the freedoms of a piece past the bound, which a change's report leaves out, so read whole against
        it every change took freedoms away and a constraint that adds nothing went in unjudged. Below the bound and
        uncounted alike, the pieces a change leaves uncounted are the ones it did not touch, under their first entity."""
        if not after.uncounted or not before.piece_dof:
            return before.dof
        uncounted = {first for first in (piece[0] for piece in pieces(self.sketch)) if first not in after.piece_dof}
        return sum(dof for first, dof in before.piece_dof.items() if first not in uncounted)

    def count_freedoms(self) -> SolveReport:
        """Count Freedoms at once (item E14): the working copy's degrees of freedom with every piece counted, nothing
        moved or saved; a headless or typed count (the window counts in a worker, the controller's ``count_freedoms``)."""
        from jjcad.core.sketch.solve import solve_sketch as solve

        return self.take_count(solve(Sketch.from_params(self.sketch.to_params()), write=False, count_all=True))

    def take_count(self, report: SolveReport) -> SolveReport:
        """A count's report as this editor's, in words: the status bar and the colours follow it (item E14). It is marked
        with the sketch as it stands, the one counted (the job's is taken only while the sketch is the one asked about),
        so the next value edit keeps it beside a piece it leaves where it was (session PP38's review, blocker 1)."""
        from jjcad.core.sketch.solve import marks

        if report.ok:
            report.piece_marks = marks(self.sketch)
        report.counted = True
        self.report = self._word(report)
        self.message = self.report.message
        self.notify("sketch")
        return self.report

    # -- profiles and options (reference 2.1) -----------------------------------------------
    def _refresh_regions(self) -> None:
        """Take the regions and faces from the feature's regenerated result
        (current after every commit, undo and redo); nothing while Show
        Profile is off. A selected profile that no longer exists is dropped."""
        result = self.session.document.sketches.get(self.name)
        if result is None or not self.sketch.options.get("show_profile", True):
            self.regions, self.region_faces, self.region_ids = [], [], []
        else:
            self.regions, self.region_faces, self.region_ids = list(result.regions), list(result.profiles), list(result.profile_ids)
        kept = [i for i in self.selection if not i.startswith("profile:") or self.is_selectable(i)]
        if kept != self.selection:
            self.selection = kept
            self.notify("selection")

    def option(self, key: str) -> Any:
        return self.sketch.options.get(key, DEFAULT_OPTIONS.get(key))

    def set_option(self, key: str, value: Any) -> None:
        """A Sketch Palette option, saved with the sketch (``Sketch.options``)
        without an undo step: the working copy, the feature's params and the
        regenerated sketch the 3D view shows once the sketch is finished all
        take it, and the document is marked changed. (The regenerated copy
        kept the options of the last regeneration, so Show Points turned off
        still showed the free ends after Finish Sketch; session 4f fix 3.)"""
        if self.sketch.options.get(key) == value:
            return
        missing = object()
        held = (self.sketch.options.get(key, missing), self.feature.params.get("options", {}).get(key, missing))
        self._put_option(key, value)

        def put_back() -> None:
            """A transaction taken back puts the one option back (item E5a); Undo never sees it. Only the option: the
            params stand as the transaction's rollback left them, so an earlier step it undid stays undone (the item's
            review, blocker 2)."""
            in_sketch, in_params = held
            if in_sketch is missing:
                self.sketch.options.pop(key, None)
            else:
                self.sketch.options[key] = in_sketch
            self._put_option(key, None if in_params is missing else in_params, drop=in_params is missing, working=False)

        self.session.outside_undo(put_back)

    def _put_option(self, key: str, value: Any, drop: bool = False, working: bool = True) -> None:
        """The option in the working copy (``working``), the feature's params as they stand and the regenerated
        sketch, and the view told; ``drop`` takes it out where it was not set."""
        if working:
            self.sketch.options[key] = value
        options = dict(self.feature.params.get("options", {}))
        if drop:
            options.pop(key, None)
        else:
            options[key] = value
        self.feature.params = {**self.feature.params, "options": options}
        result = self.session.document.sketches.get(self.name)
        if result is not None:
            if drop:
                result.sketch.options.pop(key, None)
            else:
                result.sketch.options[key] = value
        if key == "show_profile":
            self._refresh_regions()
        self._taken_nearby = self._nearby  # no curve moved: a large sketch's places stand, half a second to make at 110,000 curves
        self.notify("sketch")
        self.notify("options")

    def set_linetype(self, linetype: str, entities: list[str] | None = None) -> SolveReport | None:
        """The palette's Linetype (2.1): for new geometry, and ``entities`` (the selected ones when None) converted to
        it in one commit, whose report is returned (None when none changed). New geometry's linetype has no undo step;
        a transaction taken back puts it back (item E5e)."""
        if linetype not in LINETYPES:
            raise SketchError(f"{linetype!r} is not a linetype; choose normal, construction or centerline")
        if linetype != self.linetype:
            held = self.linetype

            def put_back() -> None:
                self.linetype = held
                self.notify("options")

            self.linetype = linetype
            self.session.outside_undo(put_back, design=False)
        chosen = self.selection if entities is None else entities
        changing = [i for i in chosen if i in self.sketch.entities and self.sketch.entities[i].linetype != linetype]
        report = None
        if changing:
            for entity_id in changing:
                self.sketch.entities[entity_id].linetype = linetype
            report = self.commit("Linetype")
        self.notify("options")
        return report

    def profile_item(self, index: int) -> str:
        """The selection's name for the profile at ``index`` of ``regions``: ``profile:`` and its boundary's id."""
        return f"profile:{self.region_ids[index]}"

    def selected_profiles(self) -> list[int]:
        """The selected profiles as places in ``regions`` (the painter fills them by place)."""
        keys = [i.split(":", 1)[1] for i in self.selection if i.startswith("profile:")]
        return [self.region_ids.index(key) for key in keys if key in self.region_ids]

    def toggle_construction(self, items: Sequence[str] | None = None) -> list[str]:
        """X (reference 2.4): the selected entities go from normal to
        construction and back; a centerline goes to normal. One commit.
        ``items`` (the typed operation's, Phase 2.5 item E5d) in place of
        the selection."""
        entities = [i for i in (self.selection if items is None else items) if i in self.sketch.entities]
        if not entities:
            # Nothing selected: the linetype for new geometry flips instead (the palette's
            # Linetype follows), never a refusal dialog (Dwayne's chunk 2 check; a Confirm row).
            self.linetype = "construction" if self.linetype == "normal" else "normal"
            self.message = f"New geometry will be {self.linetype}; select geometry first to convert it"
            self.notify("options")
            self.notify("message")
            return []
        for entity_id in entities:
            entity = self.sketch.entities[entity_id]
            entity.linetype = "construction" if entity.linetype == "normal" else "normal"
        self.commit("Normal / Construction")
        return entities

    # -- tools --------------------------------------------------------------------------
    def set_tool(self, tool: Any, tool_id: str = "") -> None:
        if self.tool is not None and self.tool is not tool:
            stop = getattr(self.tool, "stop", None)
            if callable(stop):
                stop()
        self.tool = tool
        self.tool_id = tool_id if tool is not None else ""
        self.notify("tool")
        self.session.notify("mode")  # the contexts changed (sketch_command)

    def escape(self) -> bool:
        """Esc: the tool first (exit it, drop the rubber-band entity), else
        clear the selection. Never leaves the sketch (section 14.1).
        Returns True when something was done."""
        if self.tool is not None:
            handler = getattr(self.tool, "cancel", None)
            if callable(handler):
                handler()
            self.set_tool(None)
            return True
        if self.selection:
            self.set_selection([])
            return True
        return False

    def enter(self) -> None:
        """Enter with nothing typed ends the tool (section 4); a tool with something pending takes it instead
        (``consume_enter`` returning True: Fillet's picked pair is made and the tool stays, U35)."""
        if self.tool is not None:
            earlier, self.tool_words = self.tool_words, ""
            consume = getattr(self.tool, "consume_enter", None)
            if callable(consume) and consume():
                self.tool_words = self.tool_words or earlier
                return
            handler = getattr(self.tool, "accept", None)
            if callable(handler):
                handler()
            self.tool_words = "" if self.tool_words else earlier  # a refusal said as the tool ends stays to be read
            self.set_tool(None)

    # -- selection (entities, points, badges; reference section 8) ---------------------
    def is_selectable(self, item: str) -> bool:
        sketch = self.sketch
        if item in sketch.entities or item in sketch.constraints or item in sketch.dimensions:
            return True
        if item.startswith("profile:"):
            return item.split(":", 1)[1] in self.region_ids
        if sketch.is_origin(item):
            return True  # the sketch origin: picked and selected like a point, never deleted or dragged (P20)
        return "." in item and item.split(".", 1)[0] in sketch.entities and sketch.is_point_ref(item)

    def kind_of(self, item: str) -> str:
        """``line``, ``arc``, ``circle``, ``point`` (a point entity or a point reference) or ``constraint``."""
        if item in self.sketch.constraints:
            return "constraint"
        if item in self.sketch.dimensions:
            return "dimension"
        if item.startswith("profile:"):
            return "profile"
        if "." in item or self.sketch.is_origin(item):
            return "point"
        return self.sketch.entities[item].type

    def set_selection(self, items: list[str]) -> None:
        items = list(dict.fromkeys(i for i in items if self.is_selectable(i)))
        if items != self.selection:
            self.selection = items
            self.notify("selection")

    def add_selected(self, items: list[str]) -> None:
        """Shift: add only (section 8)."""
        self.set_selection([*self.selection, *items])

    def toggle_selected(self, item: str) -> None:
        """Ctrl: add or remove (section 8)."""
        if item in self.selection:
            self.set_selection([i for i in self.selection if i != item])
        else:
            self.set_selection([*self.selection, item])

    def toggle_each(self, items: list[str]) -> None:
        """Ctrl with a box: every item flips."""
        current = list(self.selection)
        for item in items:
            if item in current:
                current.remove(item)
            else:
                current.append(item)
        self.set_selection(current)

    def set_hover(self, item: str | None) -> None:
        if item is not None and not self.is_selectable(item):
            item = None
        if item != self.hover:
            self.hover = item
            self.notify("hover")

    def describe_selection(self) -> str:
        """Status bar text in Fusion's words (chunk 6b item F7): ``1 Sketch Line selected``, ``2 Sketch Points
        selected``, ``3 objects selected`` for more than one type (Confirm row U94), ``""`` when empty."""
        kinds = [self.kind_of(item) for item in self.selection]
        names = dict(SKETCH_TYPE_NAMES)
        for kind in set(kinds) - names.keys():  # an add-on's entity type (API 1.9): "Sketch <Noun>" (F7's review)
            try:
                noun = entity_spec(kind).noun
            except SketchError:
                noun = ""
            names[kind] = sketch_type_name(kind, noun)
        return selection_words(kinds, names)

    def delete_selection(self, items: Sequence[str] | None = None) -> list[str]:
        """Del: remove the selected entities with their constraints and
        dimensions (U22) and the selected constraints (badges, section 6.8).
        A selected point reference is an endpoint or centre of an entity and
        cannot go on its own. ``items`` (Delete's typed operation, Phase 2.5
        item E5d) in place of the selection, which then keeps what is left."""
        chosen = list(self.selection if items is None else items)
        entities = [i for i in chosen if i in self.sketch.entities]
        constraints = [i for i in chosen if i in self.sketch.constraints or i in self.sketch.dimensions]
        if not entities and not constraints:
            if any(i.startswith("profile:") for i in chosen):
                raise SketchError("A profile is the space between curves and cannot be deleted; delete the curves around it")
            if any(self.sketch.is_origin(i) for i in chosen):
                raise SketchError("The sketch origin is part of every sketch and cannot be deleted")  # reference 2.3
            if chosen:
                raise SketchError("A line's end or a circle's centre cannot be deleted on its own; delete the line or circle")
            raise SketchError("Select a sketch line, arc, circle or point to delete")
        removed: list[str] = []
        for entity_id in entities:
            if entity_id in self.sketch.entities:
                removed += self.sketch.remove_entity(entity_id)
        for constraint_id in constraints:
            if constraint_id in self.sketch.constraints or constraint_id in self.sketch.dimensions:
                self.sketch.remove_constraint(constraint_id)
                removed.append(constraint_id)
        self.selection = [] if items is None else [i for i in self.selection if i not in chosen and self.is_selectable(i)]
        self.hover = None
        self.notify("selection")
        self.commit("Delete")
        return removed

    # -- Trim, Extend and Break (chunk 5 item 3; reference 6.2 to 6.4; core.sketch.modify) ------------------------
    def crossing_cache(self) -> Any:
        """The crossing lists of the working copy (``geometry2d.CrossingCache``): made new after every change of the
        sketch (a commit, undo, redo, a refused edit) and asked on every hover until the next (spike G)."""
        from jjcad.core.sketch.geometry2d import CrossingCache

        if self._crossings is None or self._crossings.sketch is not self.sketch:
            self._crossings = CrossingCache(self.sketch)
        return self._crossings

    def _removed_words(self, before: Sketch, removed: Sequence[str], every: bool = False, picked: Sequence[str] = ()) -> str:
        """The dimensions, offset links and patterns an edit removed, in words (departure 41), from the sketch before it;
        with ``every``, each constraint it removed (Break's split: a Symmetry too, X14), named as the picks are."""
        named = [i for i in dict.fromkeys(removed) if i in before.dimensions or (i in before.constraints and (every or before.constraints[i].type in ("offset", "pattern")))]
        return describe_constraints(before, named, picked, self._length) if named else ""

    def _ends_apart(self, exc: SolverError) -> str:
        """The refusal of an edit after which the ends a Tangent or a Curvature holds touching would not meet (item E22
        (b), Confirm row U132: two kinds with no grazing form are tangent only at a point both pass through; a Move of
        one curve alone parts them, Close Spline takes the end away): its reason and its fix, coded. Worded from the
        design's own sketch, where the constraint stands as it was before the edit."""
        cid = str(apart_of(exc))
        kept = Sketch.from_params(self.feature.params)
        named = describe_constraints(kept, [cid]) if cid in kept.constraints else "a constraint"
        # item E27 (c): an end of each curve, not "the two curves' ends", and "at once", which "together" was not
        words = (
            f"{named[0].upper()}{named[1:]} needs an end of each curve to meet, and they would not after this edit, so "
            "nothing changed. Delete the constraint first, or move both curves at once."
        )
        return error_codes.said(words, "sketch.edit.unsolved", ids=[cid], fixes=[Fix("edit.delete", {"items": [cid]}, "delete the constraint")])

    def _refused(self, text: str) -> None:
        """A refusal while a tool or a dialog runs: said, and gone when it ends (P38, U88)."""
        self.message = self.tool_words = text
        self.notify("message")

    def take_back(self, words: str) -> None:
        """A refusal is over before its tool is, the field it came from holding a valid value (decisions 65 and 92): its words
        go from the status bar, if they are still the tool's last."""
        if words and self.tool_words == words:
            self.message = ""
            self.notify("refusal_over")

    def _modify(self, label: str, change: Callable[[Sketch], str]) -> bool:
        """Run one modify operation on the working copy and commit it (one undo step); ``change`` returns the
        message. A refusal (``SketchError``) or a failed solve leaves the sketch as it was, with the message said."""
        try:
            message = change(self.sketch)
        except SketchError as exc:
            self.revert()
            self._refused(worded(exc))  # its words, with its code and its fixes (item E6b)
            return False
        except SolverError as exc:  # the tool rewrote one of two curves a Tangent holds touching, and its solve read them apart
            if apart_of(exc) is None:
                raise
            words = self._ends_apart(exc)
            self.revert()
            self._refused(words)
            return False
        report = self.commit(label)
        if report.status in ("failed", "degenerate"):
            self._refused(self.message)
            return False
        self.message = message if not report.message else f"{message}. {report.message}"
        self.notify("message")
        return True

    def trim(self, picks: Sequence[tuple[str, tuple[float, float]]]) -> bool:
        """Trim (reference 6.2): for each (curve, point on it), the piece between the nearest cuts where other curves
        are drawn goes, or the whole curve when nothing crosses it; one commit for a click or a press-drag stroke.
        The message names the dimensions and offset links removed (departure 41)."""
        from jjcad.core.sketch import modify
        from jjcad.core.sketch.geometry2d import CrossingCache, is_trimmable

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            removed: list[str] = []
            trimmed: list[str] = []
            refusals: list[str] = []
            for entity_id, point in picks:
                current = entity_id if entity_id in sketch.entities and modify._gap(sketch.entities[entity_id], point) <= 1e-6 else next(
                    (e.id for e in sketch.entities.values() if is_trimmable(e) and modify._gap(e, point) <= 1e-6), None)
                if current is None:
                    continue  # its piece went with an earlier pick of the stroke
                plan = modify.plan_trim(sketch, CrossingCache(sketch), current, point)
                if plan.refusal:
                    refusals.append(plan.refusal)
                    continue
                noun = describe_entities(sketch, [current], [current])
                removed += modify.apply_trim(sketch, plan).removed
                trimmed.append(f"deleted {noun}: nothing crosses it" if plan.whole else f"trimmed {noun}")
            if not trimmed:
                raise coded(SketchError(refusals[0] if refusals else "Nothing to trim there"), "sketch.pick.invalid")
            words = self._removed_words(before, removed)
            text = trimmed[0][0].upper() + trimmed[0][1:] if len(trimmed) == 1 else f"Trimmed {len(trimmed)} curves"
            return f"{text}; removed {words}" if words else text

        return self._modify("Trim", change)

    def extend_to_corner(self, entity_id: str, other_id: str) -> bool:
        """Extend with ``to`` (item E6b, the fix for a Fillet whose lines do not meet): both lines go on to where they
        cross and are joined there; one undo step."""
        from jjcad.core.sketch import modify

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            result = modify.extend_to_corner(sketch, entity_id, other_id)
            what = describe_entities(before, result.pieces, [entity_id, other_id])
            # the dimensions removed and the holds taken off the moved ends, each named (decision 11, departure 41)
            words = self._removed_words(before, [*result.replaced, *result.removed], every=True, picked=[entity_id, other_id])
            text = f"Extended {what} to the corner"
            return f"{text}; removed {words}" if words else text

        return self._modify("Extend", change)

    def extend(self, entity_id: str, role: str) -> bool:
        """Extend (reference 6.3): the end ``role`` goes on to the nearest crossing with another curve as drawn or a
        line's extension (decision 7) and is joined there (decision 6); a second Extend goes on to the next (U20).
        An end that reaches a collinear line or an arc of its own circle first is merged with it into one curve, and
        an arc that comes round to a curve at its own other end becomes a circle (chunk 6b item N28, the Fusion API).
        The point-on-curve coincidents the end had are replaced, and the message names them (decision 11)."""
        from jjcad.core.sketch import modify
        from jjcad.core.sketch.geometry2d import CrossingCache

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            entity = sketch.entities[entity_id]
            plan = modify.plan_extend(sketch, CrossingCache(sketch), entity_id, entity.points().get(role, (0.0, 0.0)))
            if plan.refusal:
                raise coded(SketchError(plan.refusal), "sketch.pick.invalid")
            result = modify.apply_extend(sketch, plan)
            what = describe_entities(before, [entity_id], [entity_id])
            if result.joined:  # merged with the collinear line, or the arc of the same circle, it reached (N28)
                noun = "a circle" if result.closed else f"one {before.entities[entity_id].type}"
                text = f"Extended {what} to join {describe_entities(before, [result.joined], [entity_id])}: {noun} now"
            elif result.closed:
                text = f"Extended {what} all the way round: a circle now"
            else:
                text = f"Extended {what} to {describe_entities(before, [plan.target.other], [entity_id])}"
            if result.joined or result.closed:
                # nothing replaces the holds the end had, and every constraint the one curve could not keep is named, as
                # Break names what a split removes (X14; N28's review)
                words = self._removed_words(before, [*result.replaced, *result.removed], every=True, picked=[entity_id])
                return f"{text}; removed {words}" if words else text
            if result.replaced:
                text += f"; replaced {describe_constraints(before, list(result.replaced), [entity_id], self._length)}"
            words = self._removed_words(before, result.removed)
            return f"{text}; removed {words}" if words else text

        return self._modify("Extend", change)

    def break_at(self, entity_ids: Sequence[str]) -> bool:
        """Break (reference 6.4): each curve is split where other curves cross it as drawn (decision 7), never where one
        only touches it (X14); a curve crossing nothing is refused (U20). One commit for the set. The message names
        every constraint and dimension the split removed (departure 41, decision 77(e); a Symmetry too, X14)."""
        from jjcad.core.sketch import modify
        from jjcad.core.sketch.geometry2d import CrossingCache

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            cache = CrossingCache(sketch)  # every curve's breaks are read before any is split
            points = {eid: modify.break_points(sketch, cache, eid) for eid in entity_ids}
            what = describe_entities(sketch, list(entity_ids), list(entity_ids))
            pieces = 0
            removed: list[str] = []
            for eid in entity_ids:
                if not points[eid]:
                    noun = describe_entities(sketch, [eid], [eid])
                    raise SketchError(f"{noun[0].upper()}{noun[1:]} crosses no other curve, so there is nowhere to break it")
                result = sketch.split_entity(eid, points[eid])
                pieces += len(result.pieces)
                removed += result.removed
            gone = self._removed_words(before, removed, every=True, picked=list(entity_ids))
            text = f"Broke {what} into {pieces} pieces"
            return f"{text}; removed {gone}" if gone else text

        return self._modify("Break", change)

    # -- Fillet (chunk 5 item 4; reference 6.1, 14.2; core.sketch.modify's fillet section) ----------------------------
    def fillet(self, first: tuple[str, tuple[float, float]], second: tuple[str, tuple[float, float]], radius: float, expr: str = "",
               text_gap: float = 0.0) -> bool:
        """Round the corner between two picked curves (each (curve, point on it near the corner)) with an arc of
        ``radius``, its radius dimension's expression ``expr`` (the typed text; empty: the value) and its text
        ``text_gap`` millimetres outside the arc; one commit. A
        corner point picked instead of a curve, parallel lines, a line through a full circle and a radius that does
        not fit are refused (U19, 6.1). The message names the dimensions that now measure a shortened curve
        (decision 4 of 2026-10-24)."""
        from jjcad.core.sketch import modify

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            (id1, pick1), (id2, pick2) = first, second
            result = modify.fillet_entities(sketch, id1, pick1, id2, pick2, radius, allocate=self.session.document.allocate_dimension_id,
                                            expr=expr.strip(), text_gap=text_gap)
            picked = [id1, id2]
            text = f"Filleted {describe_entities(before, picked, picked)} with a {self._length(radius)} radius"
            remeasured = [f"{describe_constraints(before, [did], picked, self._length)} now measures {describe_entities(before, [curve], picked)} shortened"
                          for did, curve in result.remeasured]
            removed = [i for i in result.removed if i in before.constraints and before.constraints[i].type == "symmetric"]
            points = [i for i in removed if any(before.is_point_ref(r) for r in before.constraints[i].refs[:2])]
            symmetries = [i for i in removed if i not in points]
            dropped = []
            if symmetries:  # decision 78 (U76): a Symmetry held a moved end (Mirror's holds the whole curve), named by the picks
                curves = list(dict.fromkeys(before.entity_of(r) for i in symmetries for r in before.constraints[i].refs[:2] if before.entity_of(r) in picked))
                lines = list(dict.fromkeys(before.constraints[i].refs[2] for i in symmetries))
                whom = "them" if len(curves) == 2 else describe_entities(before, curves, picked)
                dropped = [f"removed the Symmetry constraint{'s' if len(symmetries) != 1 else ''} mirroring {whom} about {describe_entities(before, lines, picked)}"]
            if points:  # decision 88 (U76): a point Symmetric held one moved corner end by itself, named with both its points
                dropped.append(f"removed {describe_constraints(before, points, picked, self._length)}")
            return "; ".join([text, *remeasured, *dropped])

        return self._modify("Fillet", change)

    # -- Offset (chunk 5 item 5; reference 6.5, 14.13; core.sketch.offset) ---------------------------------------
    def offset_chain(self, entity_id: str):
        """The chain a pick selects whole (6.5): for the tool's highlight and the cursor's side."""
        from jjcad.core.sketch.offset import chain_from

        return chain_from(self.sketch, entity_id)

    def offset_side(self, entity_id: str, point: tuple[float, float]) -> int:
        """+1 when ``point`` (the cursor) lies to the right of the chain's travel, else -1."""
        from jjcad.core.sketch.offset import chain_from, side_of

        return side_of(self.sketch, chain_from(self.sketch, entity_id), point)

    def offset_preview(self, entity_id: str, distance: float, side: int) -> list:
        """The copies an offset would make, as free-standing entities for the preview; [] when it cannot be made."""
        from jjcad.core.sketch.offset import preview_entities

        try:
            return preview_entities(self.sketch, entity_id, distance, side)
        except SketchError:
            return []

    def offset(self, entity_id: str, distance: float, side: int, mode: str = "one", expr: str = "") -> bool:
        """Offset (6.5): the chain of ``entity_id`` by ``distance`` to ``side`` (+1 the right of its travel, -1 the
        left; the tool takes the cursor's side) in ``mode`` "one" (One Side), "two" (Two Sides: a link each side at
        the distance) or "symmetric" (a link each side at half the distance); ``expr`` is the typed text, the
        dimension's expression; one commit. Nothing left, or a corner that cannot meet, is refused in plain English."""
        from jjcad.core.sketch.offset import offset_entities

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            allocate = self.session.document.allocate_dimension_id
            if mode == "two":
                results = [offset_entities(sketch, entity_id, distance, side, allocate, expr), offset_entities(sketch, entity_id, distance, -side, allocate, expr)]
                tail = " on both sides"
            elif mode == "symmetric":
                half = distance / 2
                results = [offset_entities(sketch, entity_id, half, side, allocate), offset_entities(sketch, entity_id, half, -side, allocate)]
                tail = f" symmetrically, {self._length(half)} each side"
            else:
                results = [offset_entities(sketch, entity_id, distance, side, allocate, expr)]
                tail = ""
            count = len(results[0].chain.ids)
            what = describe_entities(before, [entity_id], [entity_id])
            if count > 1:
                what += f"'s chain of {count} curves"
            return f"Offset {what} by {self._length(distance)}{tail}"

        return self._modify("Offset", change)

    def add_offset_dimension(self, link_id: str) -> bool:
        """Right-click an offset badge, Add Offset Dimension (6.5): the link's dimension back at its distance."""
        from jjcad.core.sketch.offset import add_offset_dimension

        def change(sketch: Sketch) -> str:
            made = add_offset_dimension(sketch, link_id, allocate=self.session.document.allocate_dimension_id)
            return f"Added {made.id} ({self._length(made.value)}) to the offset"

        return self._modify("Add Offset Dimension", change)

    # -- Mirror (chunk 5 item 6; reference 7, 14.13; core.sketch.mirror) -------------------------------------------
    def mirror_preview(self, entity_ids: Sequence[str], line_id: str) -> list:
        """The copies a mirror would make, as free-standing entities for the preview; [] when it cannot be made."""
        from jjcad.core.sketch.mirror import preview_entities

        try:
            return preview_entities(self.sketch, entity_ids, line_id)
        except SketchError:
            return []

    def mirror(self, entity_ids: Sequence[str], line_id: str) -> bool:
        """Mirror (7): a copy of each entity about the straight line ``line_id`` (normal or construction), each pair
        tied by a Symmetry constraint with its badges; one commit. A curve as the line, or nothing to mirror, is
        refused in plain English."""
        from jjcad.core.sketch.mirror import mirror_entities

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            result = mirror_entities(sketch, entity_ids, line_id)
            picked = list(result.copies)
            what = describe_entities(before, picked, picked) if len(picked) == 1 else f"{len(picked)} objects"
            return f"Mirrored {what} about the mirror line"

        return self._modify("Mirror", change)

    # -- Rectangular and Circular Pattern (chunk 5 item 7; reference 7, 14.13; core.sketch.pattern) ----------------
    def pattern_refusal(self, kind: str, entity_ids: Sequence[str], params: dict[str, Any]) -> str:
        """Why the pattern cannot be made ("" when it can), without changing anything."""
        from jjcad.core.sketch.pattern import refusal

        try:
            return refusal(self.sketch, kind, entity_ids, dict(params, kind=kind))
        except SketchError as exc:
            return worded(exc)

    def pattern_preview(self, kind: str, entity_ids: Sequence[str], params: dict[str, Any]) -> list:
        """The copies a pattern would make, as free-standing entities for the preview; [] when it cannot be made."""
        from jjcad.core.sketch.pattern import preview_entities

        try:
            return preview_entities(self.sketch, kind, entity_ids, dict(params, kind=kind))
        except SketchError:
            return []

    def pattern(self, kind: str, entity_ids: Sequence[str], params: dict[str, Any]) -> bool:
        """Rectangular or Circular Pattern (7): the copies of every instance with their joints, tied to the seed
        by one ``pattern`` constraint with its badge; one commit. Refused in plain English (the cap of departure
        43 among the reasons)."""
        from jjcad.core.sketch.pattern import pattern_entities

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            result = pattern_entities(sketch, kind, entity_ids, params)
            seeds = [i for i in entity_ids if i in before.entities]
            what = describe_entities(before, seeds, seeds) if len(seeds) == 1 else f"{len(seeds)} objects"
            n = len(result.copies)
            return f"Made {n} cop{'ies' if n != 1 else 'y'} of {what} in a {kind} pattern"

        return self._modify("Rectangular Pattern" if kind == "rectangular" else "Circular Pattern", change)

    def pattern_params(self, constraint_id: str) -> dict[str, Any] | None:
        """A pattern constraint's settings (the badge's dialog opens with them, U38), or None."""
        constraint = self.sketch.constraints.get(constraint_id)
        # a copy all the way down, so a caller that changes a direction's settings does not change the sketch
        return plain_copy(constraint.params) if constraint is not None and constraint.type == "pattern" else None

    def edit_pattern(self, constraint_id: str, params: dict[str, Any]) -> bool:
        """Change a pattern's settings through its badge (decision 21, U38): the copies that stay keep their IDs,
        new ones get new IDs, removed ones take what referred to them, named in the status bar; one commit."""
        from jjcad.core.sketch.pattern import edit_pattern

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            result = edit_pattern(sketch, constraint_id, params)
            kind = sketch.constraints[constraint_id].params.get("kind", "rectangular")
            words = f"Changed the {kind} pattern: {len(result.kept)} cop{'ies' if len(result.kept) != 1 else 'y'} kept, {len(result.added)} added"
            gone = [i for i in result.removed if i in before.entities]
            if gone:
                words += f", {len(gone)} removed"
                named = self._removed_words(before, [i for i in result.removed if i not in before.entities])
                if named:
                    words += f"; removed {named}"
            return words

        return self._modify("Edit Pattern", change)

    # -- Scale (chunk 5 item 8; reference 6.6; U21, U39; core.sketch.scale) ---------------------------------------
    def scale_refusal(self, entity_ids: Sequence[str], point_ref: str | None, factor: float) -> str:
        """Why the scale cannot be made ("" when it can), without changing anything."""
        from jjcad.core.sketch.scale import refusal

        try:
            return refusal(self.sketch, entity_ids, point_ref, factor)
        except SketchError as exc:
            return worded(exc)

    def scale_preview(self, entity_ids: Sequence[str], point_ref: str | None, factor: float) -> list:
        """The scaled images, as free-standing entities for the preview; [] when the scale cannot be made."""
        from jjcad.core.sketch.scale import preview_entities

        try:
            return preview_entities(self.sketch, entity_ids, point_ref, factor)
        except SketchError:
            return []

    def scale(self, entity_ids: Sequence[str], point_ref: str, factor: float) -> bool:
        """Scale (6.6): the selected entities rewritten about ``point_ref`` by ``factor``, keeping their IDs; the
        constraints among them kept, the plain-number length dimensions among them rescaled, an expression-driven
        one refused by name, the links to the rest the solve cannot keep dropped and named (U39, departure 41);
        one commit. Past the bound (a piece holding the selection too large to diagnose at each change) the scale is run
        whole in the window's worker first and its answer taken here (item E14d, decision 534)."""
        from jjcad.core.sketch.scale import ScaleResult, objects_of, refusal, scale_entities

        trial = None
        if not refusal(self.sketch, entity_ids, point_ref, factor):
            objects = objects_of(self.sketch, entity_ids)
            op = {"kind": "scale", "items": objects, "point": point_ref, "factor": float(factor)}
            trial = self._relocation_trial("the scale", "The scale was not made", objects, op)
        if self._probing:  # the window's look before the scale ends here (``probe``)
            return False
        answer = self._answer(trial) if trial is not None else None

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            if trial is not None and answer is not None:
                result = ScaleResult(**self._take_relocation(sketch, trial, answer))
            else:
                result = scale_entities(sketch, entity_ids, point_ref, float(factor))
            picked = list(result.scaled)
            what = describe_entities(before, picked, picked) if len(picked) == 1 else f"{len(picked)} objects"
            words = f"Scaled {what} by {number_text(float(factor))} about {describe_ref(before, point_ref, [point_ref])}"
            if result.rescaled:
                words += f"; rescaled {describe_constraints(sketch, result.rescaled, picked, self._length)}"
            if result.removed:
                words += f"; removed {describe_constraints(before, result.removed, picked, self._length)}"
            return words

        return self._modify("Scale", change)

    def evaluate_number(self, text: str) -> float:
        """A plain number or an expression without a unit (a scale factor); the document's parameters and this
        sketch's dimensions may be named. A length or an angle, or text that does not read, is refused in plain
        English."""
        text = text.strip()
        if not text:
            raise SketchError("Type a value or an expression")
        quantity = evaluate(text, self.parameter_lookup(), self.session.document.display_unit)
        if quantity.kind != PLAIN:
            raise SketchError("A scale factor is a plain number, without a unit")
        return float(quantity.value)

    # -- Move/Copy (chunk 5 item 9; reference 6.7, 14.14; U40, U64; decision 39; core.sketch.move) ----------------
    def move_refusal(self, entity_ids: Sequence[str], spec: Any) -> str:
        """Why the move cannot be made ("" when it can), without changing anything."""
        from jjcad.core.sketch.move import refusal

        try:
            return refusal(self.sketch, entity_ids, spec)
        except SketchError as exc:
            return worded(exc)

    def move_preview(self, entity_ids: Sequence[str], spec: Any) -> list:
        """The moved images, as free-standing entities for the preview; [] when the move cannot be made."""
        from jjcad.core.sketch.move import preview_entities

        try:
            return preview_entities(self.sketch, entity_ids, spec)
        except SketchError:
            return []

    def move_centre(self, entity_ids: Sequence[str]) -> tuple[float, float] | None:
        """The selection's centre, the default pivot and the manipulator's seat; None with nothing movable selected."""
        from jjcad.core.sketch.move import centre_of

        try:
            return centre_of(self.sketch, entity_ids)
        except SketchError:
            return None

    def move(self, entity_ids: Sequence[str], spec: Any) -> bool:
        """Move/Copy (6.7): the selected entities rewritten by the move ``spec`` describes (a ``MoveSpec``), keeping
        their IDs; Translate, a Free Move with no turn, Point to Point and Point to Position honour the constraints
        (held short, the selection moves whole as far as they allow, or the move is refused, X15), Rotate and a Free Move with a turn drop the links to the rest
        that forbid it and name them (U40, U65, decision 40, departure 41); a Fix among the selection goes with it (decision 39); Create Copy leaves the originals and
        copies the constraints and plain-number dimensions among the selection onto the copies; one commit. Past the bound
        (a piece holding the selection too large to diagnose at each change) a move that settles the sketch is run whole
        in the window's worker first and its answer taken here (item E14d, decision 534); a copy settles nothing."""
        from jjcad.core.sketch.move import MoveResult, centre_of, degrees_text, move_entities, objects_of, refusal, similarity

        trial = None
        if not spec.copy and not refusal(self.sketch, entity_ids, spec):
            objects = objects_of(self.sketch, entity_ids)
            noun = "the rotation" if spec.move_type == "rotate" else "the move"
            op = {"kind": "move", "items": objects, "spec": {k: list(v) if isinstance(v, tuple) else v for k, v in spec._asdict().items()}}
            trial = self._relocation_trial(noun, f"{noun[0].upper()}{noun[1:]} was not made", objects, op)
        if self._probing:  # the window's look before the move ends here (``probe``)
            return False
        answer = self._answer(trial) if trial is not None else None

        def change(sketch: Sketch) -> str:
            before = Sketch.from_params(sketch.to_params())
            if trial is not None and answer is not None:
                fields = self._take_relocation(sketch, trial, answer)
                result = MoveResult(**{**fields, "shift": tuple(fields["shift"])})
            else:
                result = move_entities(sketch, entity_ids, spec, allocate=self.session.document.allocate_dimension_id)
            picked = [i for i in dict.fromkeys(entity_ids) if i in before.entities]
            what = describe_entities(before, picked, picked) if len(picked) == 1 else f"{len(picked)} objects"
            sim = similarity(before, picked, spec)
            centre = centre_of(before, picked)
            image = sim.point(centre)
            shift = self._shift_words((image[0] - centre[0], image[1] - centre[1]))  # the move the selection's centre was asked to make
            turn = f"{degrees_text(sim.turn)} degrees about {describe_ref(before, spec.pivot_ref, [spec.pivot_ref]) if spec.pivot_ref else 'the centre of the selection'}"
            kind = spec.move_type
            if kind == "rotate":
                words = f"{'Copied' if spec.copy else 'Rotated'} {what} {'turned ' if spec.copy else ''}{turn}"
            elif kind == "point_to_point":
                words = f"{'Copied' if spec.copy else 'Moved'} {what} from {describe_ref(before, spec.from_ref)} onto {describe_ref(before, spec.to_ref)}: {shift}"
            elif kind == "point_to_position":
                x, y = spec.position
                words = f"{'Copied' if spec.copy else 'Moved'} {what} so {describe_ref(before, spec.from_ref)} lies at ({self._length(x)}, {self._length(y)})"
            else:
                how = shift if abs(sim.turn) < 1e-9 else (turn if abs(sim.shift[0]) < 1e-9 and abs(sim.shift[1]) < 1e-9 else f"{shift}, turned {turn}")
                words = f"{'Copied' if spec.copy else 'Moved'} {what} {how}"
            if result.slid:
                words = f"Moved {what} as far as {'its' if len(picked) == 1 else 'their'} constraints allow: {self._shift_words(result.shift)}; asked for {shift}"
            if result.removed:
                words += f"; removed {describe_constraints(before, result.removed, picked, self._length)}"
            if spec.copy:
                constraints = [i for i in result.copied if i in sketch.constraints]
                dimensions = [i for i in result.copied if i in sketch.dimensions]
                kept = []
                if constraints:
                    kept.append(f"{len(constraints)} constraint{'s' if len(constraints) != 1 else ''}")
                if dimensions:
                    kept.append(describe_constraints(sketch, dimensions, result.moved, self._length))
                if kept:
                    words += f"; the copy keeps {' and '.join(kept)}"
                if result.skipped:
                    words += f"; {describe_constraints(before, result.skipped, picked, self._length)} stays on the original only, driven by an expression"
            return words

        return self._modify("Move/Copy", change)

    def _relocation_trial(self, what: str, undone: str, objects: list[str], op: dict[str, Any]) -> judgement.Trial | None:
        """Where a Move or a Scale is judged (item E14d, decision 534): its trial when a piece holding ``objects`` is past
        the bound (``judgement.relocation``), else None, run at once. While the window looks (``probe``) what is found
        here is kept for the look."""
        found = judgement.relocation(what, undone, self.sketch, objects, op)
        if self._probing:
            self._looked = found
        return found

    def _take_relocation(self, sketch: Sketch, trial: judgement.Trial, answer: dict[str, Any]) -> dict[str, Any]:
        """A relocation's answer from the worker (``judgement.relocate``) taken into ``sketch``: the cut pieces as the
        worker left them (moved, settled, the crossing constraints it dropped gone), nothing of them solved here; its
        result's fields returned. A refusal is raised in its own words and code, a Tangent's parted ends as the
        solver's error, as the model operation raises them at once."""
        error = answer.get("error") or {}
        # each is the worker's own error, made (and counted) where the model operation raises it, raised again here
        if answer["status"] == "refused":
            raised = SketchError(str(error.get("message", "")))
            code = error.get("code")
            if code:
                fixes = [Fix(str(f["command"]), dict(f.get("params") or {}), str(f.get("label", ""))) for f in error.get("fixes") or []]
                raised = coded(raised, code, params=error.get("params") or (), ids=error.get("ids") or (), fixes=fixes, detail=str(error.get("detail") or ""))
            raise raised
        if answer["status"] == "apart":
            from jjcad.solver.backend import ends_apart

            parted = ends_apart(str(error.get("message", "")), str(error.get("constraint", "")))
            raise parted
        after = Sketch.from_params(answer["after"])
        cut = trial.params["cut"]
        for eid in cut["entities"]:
            sketch.entities[eid] = after.entities[eid]
        for cid in cut["constraints"]:
            if cid in after.constraints:
                sketch.constraints[cid] = after.constraints[cid]
            else:
                sketch.constraints.pop(cid, None)
        for did in cut["dimensions"]:
            if did in after.dimensions:
                sketch.dimensions[did] = after.dimensions[did]
            else:
                sketch.dimensions.pop(did, None)
        return dict(answer["result"])

    def _shift_words(self, shift: tuple[float, float]) -> str:
        return f"{self._length(shift[0])} along X and {self._length(shift[1])} along Y"

    # -- constraints (reference 9.1 to 9.3, chunk 2) ---------------------------------------------
    REDUNDANT_MESSAGE = "Already satisfied by the existing constraints, so nothing was added"
    # item E9: the approved words with the constraints that already set it named (better than Fusion, decision 290)
    REDUNDANT_NAMED = "Already satisfied by the existing constraints ({names}), so nothing was added"
    NAMING_BUDGET_S = judgement.NAMING_BUDGET_S  # defined once, in judgement (decision 524 (d)); a test may set this copy

    def add_constraint(self, spec: ConstraintSpec, refs: list[str]) -> bool:
        """Write one geometric constraint from a tool's picks and solve. A
        conflicting or collapsing result is refused with a message naming
        the constraints involved (9.3); one that is already satisfied is
        refused with ``REDUNDANT_NAMED``, naming what already sets it (item
        E9; ``REDUNDANT_MESSAGE`` where none is found); one the commit refuses
        answers False too, in its own words; otherwise the change is one
        undoable commit. Fix on already fixed geometry removes the Fix
        (UnFix, 9.2). Returns True when a constraint was added or removed.

        Every refusal leaves the working copy as it was before the call,
        entity for entity, constraint for constraint and its id counters
        too, so the next proposal of a batch is judged on its own (item
        E27, S193 (n2)); a fault raised on the way (the solver's, the
        prepare's, the model's, the commit's) is raised with the working
        copy put back the same way, unless the commit kept the change."""
        type_name = spec.resolve_type(self.sketch, refs) if spec.resolve_type is not None else spec.type
        before = self.report
        with self._put_back_on_fault() as snapshot:
            if spec.type == "fix":
                return self._toggle_fix(refs[0])
            return self._add_constraint(spec, refs, type_name, before, snapshot)

    @contextmanager
    def _put_back_on_fault(self) -> Iterator[dict[str, Any]]:
        """The working copy's params on entry; an exception raised inside puts the working copy and its report back as
        they were and is raised again, unless a commit inside kept the change (item E27). A batch reports a coded fault
        as a refusal and goes on (``sketch.constraints.apply``), so a working copy left holding it refused every
        proposal after it."""
        before, snapshot, kept, words = self.report, self.sketch.to_params(), self.feature.params, self.message
        try:
            yield snapshot
        except Exception:
            # nothing reached the design (a push refused puts back an equal copy, not the same dict: the review's note)
            if self.feature.params == kept:
                self.sketch = Sketch.from_params(snapshot)
                self.report, self.message = before, words
                self.notify("sketch")
            raise

    def _add_constraint(self, spec: ConstraintSpec, refs: list[str], type_name: str, before: SolveReport, snapshot: dict[str, Any]) -> bool:
        """``add_constraint`` past its Fix: see there."""
        sketch = self.sketch
        label = horizontal_vertical_names(type_name) if spec.type == "horizontal_vertical" else spec.label
        if spec.prepare is not None:
            spec.prepare(sketch, refs)
        badge = not (type_name == "coincident" and all(sketch.is_point_ref(r) for r in refs))
        constraint = sketch.add_constraint(type_name, refs, badge=badge)
        try:
            # past the bound its piece's own count judges it (item E14, decision 481): the window's worker's answer, or
            # at once here; below the bound the solve's report, as before
            trial = self._trial("constraint", label, f"{label} was not added", constraint.id, snapshot)
            if self._probing:  # the window's look before the add ends here (``probe``)
                return False
            judged = self._judged(trial) if trial is not None else None
            report = self._solved(sketch) if judged is None else judged.report
        except SolverError as exc:
            # the constraint's own move (Coincident's and Equal's second pick, a Midpoint's point, a Concentric arc)
            # parted the ends a Tangent already there holds touching (item E22's review, round 2); or the new one is a
            # Tangent or a Curvature between curves that share no end (item E27); any other is a fault, raised
            culprit = apart_of(exc)
            if culprit is None:
                raise
            self._take_back(snapshot)
            self.message = self._no_shared_end(label, constraint, refs) if culprit == constraint.id else self._ends_apart(exc)
            self.notify("sketch")
            self.notify("message")
            return False
        if report.status in ("failed", "degenerate"):
            self._take_back(snapshot)
            self.message = (error_codes.said(f"{label} cannot be added: {report.reach}", "sketch.reach", ids=[constraint.id]) if report.reach
                            else self._cannot_add(label, report, constraint.id, refs))
            self.notify("sketch")
            self.notify("message")
            return False
        # A constraint that adds nothing leaves the degrees of freedom where they were (PlaneGCS
        # names only one member of a dependent group redundant, and not always the new one).
        before_dof = judged.dof_without if judged is not None else self._dof_before(before, report)
        if report.dof >= before_dof or constraint.id in report.redundant:
            setting = judged.named if judged is not None else self._already_setting(sketch, constraint.id)
            self._take_back(snapshot)
            words = self.REDUNDANT_NAMED.format(names=self.words_for(setting, refs)) if setting else self.REDUNDANT_MESSAGE
            self.message = error_codes.said(words, "sketch.constraint.redundant", ids=setting)
            self.notify("sketch")
            self.notify("message")
            return False
        if judged is not None:  # the piece as its count solved it: every equation met, so nothing of it is solved here
            judged.take(sketch)
            report = self._solved(sketch)
        self.report = self._word(report, refs)
        self.message = ""
        committed = self.commit(f"Add {label}")
        if committed.status in ("failed", "degenerate"):
            # the commit's own solve refused what the first passed (item E9, the audit's a.4: a free rectangle's two
            # horizontal sides made perpendicular collapsed both, and this answered True with the commit's sentence);
            # the commit put the sketch back, so the refusal is said in the constraint's own words
            if committed.conflicting or committed.degenerate:
                self.message = self._cannot_add(label, committed, constraint.id, refs)
            else:
                self._code_commit_refusal()
            self.notify("message")
            return False
        return True

    def _take_back(self, snapshot: dict[str, Any]) -> None:
        """A refused constraint's working copy as it was before it (item E27): read again from ``snapshot``, the
        params taken before the constraint's own move, and solved for its report."""
        self.sketch = Sketch.from_params(snapshot)
        self.report = self._word(self._solved(self.sketch))

    def _code_commit_refusal(self) -> None:
        """A commit's own sentence (a result that would not solve again, a rebuild that raised) coded as the edit it
        refused; another sketch past its reach and the switch's finding keep their own codes."""
        if not refusal_code(self.message, ""):
            self.message = error_codes.said(self.message, "sketch.edit.unsolved")

    def _no_shared_end(self, label: str, constraint: Constraint, refs: Sequence[str]) -> str:
        """The refusal of a Tangent or a Curvature between two curves of kinds that are tangent only where an end of one
        is joined to the other (a spline and a line, an arc, a circle or a spline; Confirm row U132), where none is
        (item E27 (b), S193 (n3)): the two curves named as the user sees them, what to do, and the Coincident that does
        it where the Coincident tool takes it (two ends joined; an end put on a circle); said of the working copy put
        back. A closed spline has no end a Tangent can hold (backlog row P94). The solver's own sentence, its id in
        it, is never shown."""
        sketch = self.sketch
        curves = [r for r in constraint.refs if r in sketch.entities]
        ends = {c: [f"{c}.{role}" for role in spec_of(sketch.entities[c]).end_roles_of(sketch.entities[c])] for c in curves}
        closed = [c for c in curves if not ends[c] and sketch.entities[c].type in ("spline", "bspline")]
        conflict = "sketch.constraint.conflict"
        if closed:
            name = describe_entities(sketch, closed, refs)
            shut = "is closed, so it has no end" if len(closed) == 1 else "are closed, so neither has an end"
            return error_codes.said(f"{label} cannot be added: {name} {shut} where {label} can hold it.", conflict, ids=curves)
        words = f"{label} cannot be added: {describe_entities(sketch, curves, refs)} can be tangent only where an end of one is joined to the other"
        endless = [c for c in curves if not ends[c]]  # a circle or an ellipse
        if len(endless) == 2:
            return error_codes.said(f"{words}, and neither has an end.", conflict, ids=curves)
        if endless:
            (round_,) = endless
            (other,) = [c for c in curves if c != round_]
            circle = sketch.entities[round_]
            fixes = []
            if isinstance(circle, Circle):  # the Coincident tool takes a point and a circle, not an ellipse
                end = min(ends[other], key=lambda ref: abs(math.dist(sketch.point(ref), circle.center) - circle.radius))
                fixes = [Fix("sketch.constraint.coincident", {"refs": [end, round_]}, "put the end on the curve")]
            move = f"Put an end of {describe_entities(sketch, [other], refs)} on {describe_entities(sketch, [round_], refs)} first."
            return error_codes.said(f"{words}, and none is. {move}", conflict, ids=curves, fixes=fixes)
        first, second = curves  # a Tangent's and a Curvature's two curves
        pair = min(((a, b) for a in ends[first] for b in ends[second]), key=lambda ab: math.dist(sketch.point(ab[0]), sketch.point(ab[1])))
        fix = Fix("sketch.constraint.coincident", {"refs": list(pair)}, "join the nearest ends")
        return error_codes.said(f"{words}, and none is. Join their nearest ends with Coincident first.", conflict, ids=curves, fixes=[fix])

    def _cannot_add(self, label: str, report: SolveReport, new_id: str, refs: Sequence[str]) -> str:
        """A constraint refused because the sketch would conflict, collapse a curve or not solve with it: the words
        and their code, said of the sketch as it stands without it (9.3)."""
        others = [c for c in report.conflicting if c != new_id]
        conflict = "sketch.constraint.conflict"
        if others:
            words = f"{label} cannot be added: it conflicts with {self.words_for(others, refs)}"
            return error_codes.said(words, conflict, ids=others, fixes=self._conflict_fixes(others))
        if report.degenerate:
            words = f"{label} cannot be added: with the existing constraints it would {collapse_words(self.sketch, report.degenerate, report.closed, refs)}"
            return error_codes.said(words, conflict, ids=report.degenerate)
        return error_codes.said(f"{label} cannot be added: the sketch cannot be solved with it", conflict)

    def _already_setting(self, with_new: Sketch, new_id: str) -> list[str]:
        """The existing constraints and dimensions that already set what ``new_id`` (a constraint or a dimension) would
        (item E9): ``judgement.already_setting`` (see there) in the editor's budget, ``NAMING_BUDGET_S``; a trial past the
        bound runs the same search in its worker (item E14, decision 481)."""
        return judgement.already_setting(with_new, new_id, self.NAMING_BUDGET_S)

    def _conflict_fixes(self, others: Sequence[str]) -> tuple[Fix, ...]:
        """What would mend a conflict with one named item (item E6b): a dimension made driven, or the constraint
        deleted; none when the conflict names several."""
        if len(others) != 1:
            return ()
        other = others[0]
        dimension = self.sketch.dimensions.get(other)
        if dimension is not None:
            return (Fix("sketch.toggle_driven", {"dimension": other}, f"make {dimension.parameter_name or other} driven"),)
        if other in self.sketch.constraints:
            return (Fix("edit.delete", {"items": [other]}, "delete the constraint it conflicts with"),)
        return ()

    def fix_on(self, item: str) -> str | None:
        """The ID of the Fix constraint holding ``item`` (an entity or a point reference), or None."""
        for constraint in self.sketch.constraints.values():
            if constraint.type == "fix" and constraint.refs == [item]:
                return constraint.id
        return None

    def _toggle_fix(self, item: str) -> bool:
        existing = self.fix_on(item)
        if existing is not None:
            if self._probing:  # UnFix takes nothing away: judged at once, the window's look ends here
                return False
            self.sketch.remove_constraint(existing)
            self.message = ""
            return self._committed("UnFix")
        snapshot = self.sketch.to_params()
        constraint = self.sketch.add_constraint("fix", [item])
        # past the bound its piece is solved with it in the window's worker like every other new constraint (decision
        # 514, Mr. Hamilton's row 6), or at once by the typed way; Fix takes no judgement by the freedoms (9.3)
        trial = self._trial("fix", "Fix", "Fix was not added", constraint.id, snapshot)
        if self._probing:  # the window's look before the add ends here (``probe``)
            return False
        report = self._fixed(trial)
        # Fix is allowed to repeat what other constraints already hold (the end of a
        # horizontal line with a fixed start: its y was determined, its x was not), as
        # in Fusion (9.3); only a conflict or a collapse refuses it.
        if report.status in ("failed", "degenerate"):
            self.sketch = Sketch.from_params(snapshot)
            self.report = self._word(self._solved(self.sketch))
            others = [c for c in report.conflicting if c != constraint.id]
            self.message = f"Fix cannot be added: it conflicts with {self.words_for(others, [item]) or 'the existing constraints'}"
            self.notify("sketch")
            self.notify("message")
            return False
        self.report = self._word(report, [item])
        self.message = ""
        return self._committed("Fix")

    def _fixed(self, trial: judgement.Trial | None) -> SolveReport:
        """The working copy with its new Fix (or Fixes) solved: past the bound by its trial's answer (``_judged``), the
        piece taken as the answer solved it, so the solve here moves nothing of it; a refusal's report as the answer
        gave it; below the bound by the solve alone, as before."""
        judged = self._judged(trial) if trial is not None else None
        if judged is not None and judged.report.status in ("failed", "degenerate"):
            return judged.report
        if judged is not None:
            judged.take(self.sketch)
        return self._solved(self.sketch)

    def _committed(self, label: str) -> bool:
        """Fix's and UnFix's commit: True when it kept the change; a commit that refused it (the safety net) answers
        False with its sentence coded, the working copy put back by the commit (item E27: it answered True)."""
        if self.commit(label).ok:
            return True
        self._code_commit_refusal()
        self.notify("message")
        return False

    def fix_items(self, items: list[str]) -> bool:
        """Fix on a pre-selection of several items (a box round everything,
        then Fix): every unfixed one gets a Fix in one commit; when all of
        them are fixed already the same call unfixes them all (UnFix)."""
        items = [i for i in dict.fromkeys(items) if self.is_selectable(i) and i not in self.sketch.constraints and not i.startswith("profile:") and not self.sketch.is_origin(i)]
        if not items:
            raise SketchError("Select sketch geometry to fix")
        with self._put_back_on_fault():  # item E27: a fault on the way leaves no Fix in the working copy
            return self._fix_items(items)

    def _fix_items(self, items: list[str]) -> bool:
        if len(items) == 1:
            return self._toggle_fix(items[0])
        unfixed = [i for i in items if self.fix_on(i) is None]
        if not unfixed:
            if self._probing:  # as ``_toggle_fix``'s UnFix
                return False
            for item in items:
                self.sketch.remove_constraint(self.fix_on(item))
            self.message = ""
            return self._committed("UnFix")
        snapshot = self.sketch.to_params()
        added = [self.sketch.add_constraint("fix", [item]).id for item in unfixed]
        # as ``_toggle_fix``: every piece past the bound that takes one of the Fixes in one trial
        trial = self._trial("fix", "Fix", "Fix was not added", added[0], snapshot, also=tuple(added[1:]))
        if self._probing:  # the window's look before the add ends here (``probe``)
            return False
        report = self._fixed(trial)
        if report.status in ("failed", "degenerate"):
            self.sketch = Sketch.from_params(snapshot)
            self.report = self._word(self._solved(self.sketch))
            others = [c for c in report.conflicting if c in self.sketch.constraints or c in self.sketch.dimensions]  # the ones that were there before
            self.message = f"Fix cannot be added: it conflicts with {self.words_for(others, items) or 'the existing constraints'}"
            self.notify("sketch")
            self.notify("message")
            return False
        self.report = self._word(report, items)
        self.message = ""
        return self._committed("Fix")

    def coincident_at(self, point_ref: str) -> list[str]:
        """Point-to-point coincident constraints that join ``point_ref`` (the badge-less joint of a chain)."""
        out = []
        for constraint in self.sketch.constraints.values():
            if constraint.type == "coincident" and point_ref in constraint.refs and all(self.sketch.is_point_ref(r) for r in constraint.refs):
                out.append(constraint.id)
        return out

    def delete_coincident(self, point_ref: str | None = None) -> list[str]:
        """Right-click Delete Coincident on a point (6.8, 14.9): the joint
        comes apart and the two ends show as free dots."""
        if point_ref is None:
            points = [i for i in self.selection if "." in i]
            if len(points) != 1:
                raise SketchError("Select one point whose coincident you want to delete")
            point_ref = points[0]
        ids = self.coincident_at(point_ref)
        if not ids:
            raise SketchError(f"{describe_ref(self.sketch, point_ref, [point_ref]).capitalize()} is not joined to another point")
        parted = {r for cid in ids for r in self.sketch.constraints[cid].refs if "." in r}
        joined = sorted({self.sketch.entity_of(r) for r in parted})
        for cid in ids:
            self.sketch.remove_constraint(cid)
        self.set_selection([])
        report = self.commit("Delete Coincident")
        # a Tangent or a Curvature between two kinds with no grazing form (a spline's end and a line or an arc) is
        # met only at a point both pass through, so it holds these ends together itself (item E22 (b), Confirm row
        # U132): said, since the ends show as free and do not come apart. Only those the solver holds so: two curves
        # still joined at another point (a joint, a point on the other curve, a Symmetry's apex) are tangent there,
        # and these ends part (item E27 (c), S191 (n1); the review's major 2)
        # and the two points it holds are two of these (a hold at another touching pair of the same curves is not these
        # ends: the review's round 2)
        holding = [
            c.id for c in self.sketch.constraints.values()
            if report.ok and c.id in report.holding and set(report.holding[c.id]) <= parted and set(c.refs) <= set(joined)
        ]
        if holding:
            words = describe_constraints(self.sketch, holding)
            one = len(holding) == 1
            still = f"These ends stay together: {words} {'holds' if one else 'hold'} them. Delete {'it' if one else 'them'} to part the ends."
            self.message = report.message = f"{report.message} {still}" if report.message else still
            self.notify("message")
        return ids

    # -- direct drag (reference 6.9, chunk 2) --------------------------------------------------
    # -- dimensions (reference 10.1 to 10.4, chunk 3 item 4) ----------------------------------
    DRIVEN_MESSAGE = (
        "{id} would over-constrain the sketch: that measure is already set by {by}, so it was created driven "
        "(shown in parentheses). Delete or change one of them, then Toggle Driving."
    )
    SET_BY_OTHERS = "the other constraints and dimensions"  # where none is named (item E9)
    # what set the last over-constraining dimension's measure (item E9): the typed path's refusal names them
    over_constrained_by: tuple[str, ...] = ()
    # decision 18 (U55): a dimension on a pattern copy is driven, always; the pattern drives the copy from its seed
    PATTERN_DRIVEN_MESSAGE = (
        "{id} measures a pattern copy, which the pattern drives from its seed, so it was created driven (shown in "
        "parentheses). Dimension the seed to change every copy."
    )

    def on_pattern_copy(self, refs: Sequence[str]) -> bool:
        """Does any reference name a pattern copy's geometry (decision 18)?"""
        from jjcad.core.sketch.pattern import pattern_copies

        copies = pattern_copies(self.sketch)
        return any(self.sketch.entity_of(r) in copies for r in refs)

    def add_dimension(self, type: str, refs: list[str], quadrant: int = 0, text_offset: tuple[float, float] | None = None, driven: bool = False, diametral: bool = False, confirm_driven: Callable[[], bool] | None = None) -> Dimension | None:
        """Create a dimension at the measured value. One that would
        over-constrain the sketch is created driven (reference 14.5, 10.3),
        judged as chunk 2 judged a redundant constraint: the new dimension
        is named redundant or the dof does not drop (chunk 3 spike: at the
        measured value it never conflicts). With ``confirm_driven`` (the UI's
        dialog, reference 9.3) the user is asked first: False creates
        nothing and leaves the sketch as it was; without it the dimension is
        created driven and ``message`` says so (the headless path).
        ``driven`` creates it driven from the start (right-click Driven
        before placing, 10.1) with no question; ``diametral`` is Diameter
        mode to a centreline (the value is twice the distance). Returns
        the dimension, or None when nothing was created."""
        sketch = self.sketch
        before = self.report
        snapshot = sketch.to_params()
        refs = list(refs)
        if type in ("distance_x", "distance_y"):
            if len(refs) == 1:
                refs = [f"{refs[0]}.start", f"{refs[0]}.end"]
            refs = order_refs_for_extent(sketch, type, refs)
        probe = Dimension("new", type, refs, 0.0, quadrant=int(quadrant), diametral=bool(diametral))
        value = measure(sketch, probe)
        if type != "angle" and value <= DEGENERATE_LENGTH:
            raise SketchError("There is no distance between the picked geometry to dimension")
        dimension = sketch.add_dimension(type, refs, value, driven=bool(driven), dimension_id=self.session.document.allocate_dimension_id(), quadrant=int(quadrant), diametral=bool(diametral))
        if text_offset is not None:
            dimension.text_offset = (float(text_offset[0]), float(text_offset[1]))
        on_copy = self.on_pattern_copy(refs)  # decision 18 (U55): the pattern drives a copy, so a dimension on one is driven, always
        # past the bound its piece's own count judges it (item E14, decision 481); one made driven from the start or on a
        # copy is not judged
        trial = self._trial("dimension", f"the dimension {dimension.id}", f"{dimension.id} was not added", dimension.id, snapshot, judged=not (driven or on_copy))
        if self._probing:  # the window's look before the add ends here (``probe``)
            return None
        judged = self._judged(trial) if trial is not None else None
        report = self._solved(sketch) if judged is None else judged.report
        if report.status in ("failed", "degenerate"):
            self.sketch = Sketch.from_params(snapshot)
            self.report = self._word(self._solved(self.sketch))
            self.message = (error_codes.said(f"{dimension.id} cannot be added: {report.reach}", "sketch.reach") if report.reach
                            else f"{dimension.id} cannot be added: the sketch cannot be solved with it")
            self.notify("sketch")
            self.notify("message")
            return None
        warning = ""
        before_dof = judged.dof_without if judged is not None else self._dof_before(before, report)
        if not driven and (on_copy or dimension.id in report.redundant or report.dof >= before_dof):
            # item E9: what already sets the measure, named in the headless words and the typed refusal
            self.over_constrained_by = () if on_copy else tuple(judged.named if judged is not None else self._already_setting(sketch, dimension.id))
            if confirm_driven is not None:
                if not confirm_driven():
                    self.sketch = Sketch.from_params(snapshot)  # Cancel: nothing created, nothing pushed
                    self.report = self._word(self._solved(self.sketch))
                    self.message = ""
                    self.notify("sketch")
                    return None
            else:
                by = self.words_for(self.over_constrained_by, refs) if self.over_constrained_by else self.SET_BY_OTHERS
                warning = (self.PATTERN_DRIVEN_MESSAGE if on_copy else self.DRIVEN_MESSAGE).format(id=dimension.id, by=by)
            dimension.driven = True
            report = self._solved(sketch)
        elif judged is not None:  # at its measured value it holds where the piece stands: the solve moves nothing of it
            report = self._solved(sketch)
        self.report = self._word(report, refs)
        if self.commit(f"Add {dimension.id}").status in ("failed", "degenerate"):
            return None  # refused: the working copy is back and the commit's words stand (decision 52)
        self.message = warning  # after the commit, which reports the solve's own message
        self.notify("message")
        return sketch.dimensions.get(dimension.id)

    def parameter_lookup(self, exclude: str | None = None) -> Callable[[str], Quantity]:
        """Names an expression in this sketch may use: the document's user
        parameters, this sketch's dimensions (the working copy, by their
        parameter names: a renamed one by its new name, chunk 4 item 14)
        and the other sketches' dimensions."""
        document = self.session.document
        others = {m.name: m for m in document.model_parameters() if m.feature != self.name}
        mine = {d.parameter_name: d for d in self.sketch.dimensions.values()}

        def lookup(name: str) -> Quantity:
            if name == exclude:
                raise KeyError(name)
            if name in document.parameters:
                return document.parameters.quantity(name)
            dimension = mine.get(name)
            if dimension is not None:
                return Quantity(dimension.value, dimension.unit)
            if name in others:
                return others[name].quantity()
            raise KeyError(name)

        return lookup

    def evaluate_text(self, text: str, unit: str, exclude: str | None = None) -> float:
        """The value ``text`` gives, in millimetres (``unit`` "mm") or degrees
        ("deg"): a number in the document's unit, a unit suffix, a parameter,
        a dimension's name or an expression; a plain-English error otherwise.
        ``exclude`` is a name the text may not use (the dimension itself)."""
        text = text.strip()
        if not text:
            raise SketchError("Type a value or an expression")
        if exclude is not None and exclude in names_in(text):
            raise SketchError(f"{exclude} cannot refer to itself")
        quantity = evaluate(text, self.parameter_lookup(exclude=exclude), self.session.document.display_unit)
        return quantity.angle_deg() if unit == "deg" else quantity.length_mm(self.session.document.display_unit)

    def evaluate_dimension_text(self, dimension: Dimension, text: str) -> float:
        """The value ``text`` gives for ``dimension``, in its unit, or a plain-English error."""
        value = self.evaluate_text(text, dimension.unit, exclude=dimension.parameter_name)
        check_value(dimension.type, value)
        return value

    def evaluate_box_text(self, text: str, dimension_type: str) -> float:
        """A create tool's value box (chunk 3 item 9): the text as the value
        of the dimension it becomes, with the dimension's range rule."""
        value = self.evaluate_text(text, "deg" if dimension_type in ("angle", "sweep") else "mm")
        check_value(dimension_type, value)
        return value

    def set_dimension_expression(self, dimension_id: str, text: str) -> bool:
        """Give a driving dimension a value, a unit, another dimension's name
        or an expression (reference 10.1, 10.4). Refused with a message for
        a driven dimension, text that does not read, an unknown name, a
        cycle, a value out of range, or a value the sketch cannot take; then
        nothing changes. Returns True when the dimension was set."""
        dimension = self.sketch.dimensions.get(dimension_id)
        if dimension is None:
            raise SketchError(f"There is no dimension {dimension_id} in this sketch")
        name = dimension.parameter_name  # what the user calls it (a renamed dimension keeps its ID)
        if dimension.driven:
            raise SketchError(f"{name} is a driven dimension and shows the measured value; Toggle Driving to set it")
        text = text.strip()
        value = self.evaluate_dimension_text(dimension, text)
        # a cycle through other parameters shows up in the document-wide evaluation
        document = self.session.document
        trial = [m for m in document.model_parameters() if m.feature != self.name]
        for other in self.sketch.dimensions.values():
            trial.append(ModelParameter(other.parameter_name, text if other.id == dimension_id else other.expr, other.value, other.unit, other.driven, self.name, other.comment, id=other.id))
        evaluated, errors = evaluate_parameters(document.parameters, trial, document.display_unit)
        if name in errors:
            raise carry(SketchError(errors[name]), errors[name])
        snapshot = self.sketch.to_params()
        dimension.expr, dimension.value = text, value
        follow: list[str] = []
        for other in self.sketch.dimensions.values():  # the dimensions whose expressions name it move with it (item E10)
            if other.id != dimension_id and not other.driven and other.parameter_name in evaluated:
                if other.value != evaluated[other.parameter_name]:
                    follow.append(other.id)
                other.value = evaluated[other.parameter_name]
        # past the bound the piece's own solve judges the value (item E14b, decision 524 (c)): the window's worker's, or
        # at once here (the typed way). A value a 2,000-segment piece cannot meet held the window's thread 241 s (its
        # quick solve failed in 41 s, its diagnosis took 121 s and two second tries 39 s each: session PP44). The pieces
        # of the dimensions that follow it are judged with it, each past the bound cut into the same trial
        trial = self._trial("value", f"{name} = {text}", f"{name} was not changed", dimension_id, snapshot, also=tuple(follow))
        if self._probing:  # the window's look before the edit ends here (``probe``)
            return False
        judged = self._judged(trial) if trial is not None else None
        if judged is not None and judged.report.ok:
            judged.take(self.sketch)  # the piece as its solve left it, every equation met: nothing of it solved here
        # a solve that would turn the sketch over is stepped from the old value, or refused (item E10)
        solved = judged.report if judged is not None and not judged.report.ok else self._solved(self.sketch, previous=self.report, keep_sides=True)
        report = self._word(solved, dimension.refs)
        if report.status in ("failed", "degenerate"):
            self.sketch = Sketch.from_params(snapshot)
            self.report = self._word(self._solved(self.sketch))
            self.message = f"{name} cannot be {text}: {report.message}"
            if report.flipped:
                self.message = error_codes.said(self.message, "sketch.dimension.flips", params=("value",), ids=(dimension_id,))
            elif report.reach:  # a value past the sketch's reach keeps its own code (item E25)
                self.message = error_codes.said(self.message, "sketch.reach", params=("value",), ids=(dimension_id,))
            self.notify("sketch")
            self.notify("message")
            return False
        self.report = report
        self.message = ""
        committed = self.commit(f"Set {name}", structural=False)
        if committed.flipped:  # another sketch's dimension names this one and would turn over (item E10)
            self.message = error_codes.said(f"{name} cannot be {text}: {committed.message}", "sketch.dimension.flips", params=("value",), ids=(dimension_id,))
            self.notify("message")
            return False
        if committed.reach:  # another sketch's dimension names this one and would lie past its reach (item E25)
            self.message = error_codes.said(f"{name} cannot be {text}: {committed.message}", "sketch.reach", params=("value",), ids=(dimension_id,))
            self.notify("message")
            return False
        if committed.status in ("failed", "degenerate"):  # the commit's own refusal (the switch's, a rebuild that raised): never "done"
            return False
        return True

    def toggle_driven(self, dimension_id: str) -> bool:
        """Toggle Driven / Toggle Driving (reference 10.3). Driving to driven
        flattens the expression to the value (toggling back does not
        restore it); driven to driving is refused when the sketch would be
        over-constrained."""
        dimension = self.sketch.dimensions.get(dimension_id)
        if dimension is None:
            raise SketchError(f"There is no dimension {dimension_id} in this sketch")
        snapshot = self.sketch.to_params()
        before = self.report
        name = dimension.parameter_name
        dimension.expr = self.sketch.plain_expr(dimension.type, number_text(dimension.value))
        if dimension.driven:
            dimension.driven = False
            # past the bound its piece's own count judges it (item E14, decision 481), as a new dimension is judged
            trial = self._trial("driving", f"Toggle Driving on {name}", f"{name} was not made driving", dimension.id, snapshot)
            if self._probing:  # the window's look before the add ends here (``probe``)
                return False
            judged = self._judged(trial) if trial is not None else None
            report = self._word(self._solved(self.sketch) if judged is None else judged.report, dimension.refs)
            before_dof = judged.dof_without if judged is not None else self._dof_before(before, report)
            if report.status in ("failed", "degenerate") or dimension.id in report.redundant or report.dof >= before_dof:
                self.sketch = Sketch.from_params(snapshot)
                self.report = self._word(self._solved(self.sketch))
                self.message = f"{name} cannot be made driving: that measure is already set by the other constraints and dimensions, so the sketch would be over-constrained. Delete or change one of them first."
                self.notify("sketch")
                self.notify("message")
                return False
            if judged is not None:  # driving at its measured value it holds where the piece stands: the solve moves nothing
                report = self._word(self._solved(self.sketch), dimension.refs)
            self.report = report
            self.message = ""
            self.commit(f"Toggle Driving {name}")
            return True
        if self._probing:  # driving to driven takes no judgement: judged at once, the window's look ends here
            return False
        dimension.driven = True
        self.report = self._word(self._solved(self.sketch))
        self.message = ""
        self.commit(f"Toggle Driven {name}")
        return True

    def set_dimension_offset(self, dimension_id: str, offset: tuple[float, float]) -> None:
        """Where the text sits relative to the dimension (dragging the text, reference 10.2); one undo step."""
        dimension = self.sketch.dimensions.get(dimension_id)
        if dimension is None:
            raise SketchError(f"There is no dimension {dimension_id} in this sketch")
        dimension.text_offset = (float(offset[0]), float(offset[1]))
        self.commit(f"Move {dimension_id} text", structural=False)

    def preview_dimension_offset(self, dimension_id: str, offset: tuple[float, float]) -> None:
        """The text follows the pointer during a drag: the working copy only,
        no commit (``set_dimension_offset`` on the release is the one undo step)."""
        dimension = self.sketch.dimensions.get(dimension_id)
        if dimension is None:
            raise SketchError(f"There is no dimension {dimension_id} in this sketch")
        dimension.text_offset = (float(offset[0]), float(offset[1]))
        self.notify("preview")

    def dimension_text_offset_for(self, dimension_id: str, text: tuple[float, float]) -> tuple[float, float]:
        """The offset that puts ``dimension_id``'s text at ``text`` (sketch coordinates)."""
        dimension = self.sketch.dimensions.get(dimension_id)
        if dimension is None:
            raise SketchError(f"There is no dimension {dimension_id} in this sketch")
        return offset_for_text(self.sketch, dimension, text)

    # -- splines (chunk 4 item 11; reference 5.8) ----------------------------------------------
    def selected_splines(self) -> list[str]:
        return [i for i in self.selection if getattr(self.sketch.entities.get(i), "type", "") == "spline"]

    def _spline_edit(self, label: str, change: Callable[[], Any]) -> bool:
        """One undoable spline edit; a plain refusal leaves the sketch as it was."""
        try:
            change()
        except SketchError as exc:
            self.revert()
            self._refused(str(exc))
            return False
        saved = self.feature.params
        try:
            report = self.commit(label)
        except Exception:  # noqa: BLE001 - whatever the solve raised on the edited copy, the edit is refused whole (decision 52)
            if self.feature.params is not saved:
                raise  # the edit was pushed before something else failed: "nothing changed" would not be true
            log.exception("%s could not be solved", label)
            self.revert()
            self._refused(f"{label} was not done, so nothing changed: the sketch could not be solved with the result")
            return False
        if report.status in ("failed", "degenerate"):
            self._refused(self.message)
            return False
        return True

    def set_spline_closed(self, spline_id: str, closed: bool) -> bool:
        from jjcad.core.sketch.curve_types import set_spline_closed

        return self._spline_edit("Close Spline" if closed else "Open Spline", lambda: set_spline_closed(self.sketch, spline_id, closed))

    def insert_fit_point(self, spline_id: str, at: tuple[float, float]) -> bool:
        from jjcad.core.sketch.curve_types import insert_fit_point

        return self._spline_edit("Insert Fit Point", lambda: insert_fit_point(self.sketch, spline_id, at))

    def set_curvature_handle(self, spline_id: str, end: int, active: bool) -> bool:
        from jjcad.core.sketch.curve_types import set_curvature_handle

        label = "Activate Curvature Handle" if active else "Deactivate Curvature Handle"
        return self._spline_edit(label, lambda: set_curvature_handle(self.sketch, spline_id, end, active))

    # -- text (chunk 4 item 12; reference 5.11; departures 9 and 10) ----------------------------------
    def selected_texts(self) -> list[str]:
        return [i for i in self.selection if getattr(self.sketch.entities.get(i), "type", "") == "text"]

    def text_height_dimension(self, text_id: str) -> Dimension | None:
        return next((d for d in self.sketch.dimensions.values() if d.type == "text_height" and d.refs == [text_id]), None)

    def _text_height(self, height_text: str, exclude: str | None = None) -> float:
        value = self.evaluate_text(height_text, "mm", exclude=exclude)
        check_value("text_height", value)
        return value

    def place_text(self, corner: tuple[float, float], opposite: tuple[float, float], string: str, settings: dict[str, Any],
                   height_text: str, on_made: Callable[[Any], None] | None = None, linetype: str | None = None) -> Any:
        """OK in the Text dialog for a new text: the text in its frame, its
        height a model parameter (a ``text_height`` dimension holding the typed
        expression, departure 9), the letters built once (5.11: on OK, not per
        keystroke); ``on_made(text)`` adds the frame corners' snap constraints.
        One undo step. A missing font or letter, an empty string or a height
        that does not read is refused in plain English (``message``) and
        nothing changes. Returns the text, or None. ``linetype`` is the Text
        operation's (item E5b); by default the palette's."""
        from jjcad.core.sketch.curve_types import text_problem

        try:
            if not string.strip():
                raise SketchError("Type the text first")
            height = self._text_height(height_text)
            text = self.sketch.add_text(corner, opposite, string, {**settings, "height": height}, self.linetype if linetype is None else linetype)
            problem = text_problem(text)
            if problem:
                raise SketchError(problem)
            if on_made is not None:
                on_made(text)
            self.sketch.add_dimension("text_height", [text.id], height, expr=height_text.strip(), dimension_id=self.session.document.allocate_dimension_id())
        except SketchError as exc:
            self.revert()
            self._refused(str(exc))
            return None
        report = self.commit("Text")
        if report.status in ("failed", "degenerate"):
            self._refused(self.message)
            return None
        return self.sketch.entities.get(text.id)

    def edit_text(self, text_id: str, string: str, settings: dict[str, Any], height_text: str) -> bool:
        """OK in the Text dialog opened by Edit Text: the new string and
        settings, the height parameter's new expression; one undo step;
        refused in plain English like ``place_text``."""
        from jjcad.core.sketch.curve_types import text_problem

        text = self.sketch.entities.get(text_id)
        if getattr(text, "type", "") != "text":
            raise SketchError(f"{text_id} is not a text")
        dimension = self.text_height_dimension(text_id)
        try:
            if not string.strip():
                raise SketchError("Type the text first")
            height = self._text_height(height_text, exclude=dimension.parameter_name if dimension is not None else None)
            text.string = str(string)
            text.settings = {**text.settings, **settings, "height": height}
            problem = text_problem(text)
            if problem:
                raise SketchError(problem)
            if dimension is None:
                self.sketch.add_dimension("text_height", [text_id], height, expr=height_text.strip(), dimension_id=self.session.document.allocate_dimension_id())
            else:
                dimension.value, dimension.expr = height, height_text.strip()
        except SketchError as exc:
            self.revert()
            self._refused(str(exc))
            return False
        report = self.commit("Edit Text")
        if report.status in ("failed", "degenerate"):
            self._refused(self.message)
            return False
        return True

    def explode_text(self, text_id: str) -> bool:
        """Explode Text (5.11; departure 10): fixed lines and B-splines, one undo step."""
        from jjcad.core.sketch.curve_types import explode_text

        made: list[str] = []

        def change() -> None:
            made.extend(explode_text(self.sketch, text_id))

        if not self._spline_edit("Explode Text", change):
            return False
        self.set_selection([])
        return True

    def _built(self) -> Any:
        """The design's build of this sketch's params as they stand, where it is a large sketch's (``built_of``)."""
        of = getattr(self.feature, "built_of", None)
        return of(self.feature.params) if callable(of) else None

    def take_built(self, made: Any, working: Nearby, label: str) -> None:
        """Insert DXF or SVG of a large drawing into this sketch, made whole by a worker (item E28): ``made`` a sketch
        feature holding this sketch's params with the drawing in it, solved, and their build; ``working`` the same
        sketch once more by place, the working copy from now on. One undo step; nothing is solved or built here."""
        self.cancel_drag()
        feature: Any = self.feature
        put_back = feature.take(made)
        self._taking, self._taken_nearby = working.sketch, working
        self._pushing = made.params  # read where the sketch is small for all its file's size: solved again as this editor's own commit is
        try:
            self.session.push(EditSketch(self.session.document, self.feature, self.feature.params, made.params, label))
        except Exception:
            self._taking = self._pushing = self._taken_nearby = None
            put_back()
            raise
        self.message = self.report.message
        self.set_selection([])

    def insert_drawing(self, drawing, sim, layers: list[str] | None, label: str) -> list[str] | None:
        """Insert DXF or SVG into this sketch (chunk 6 items X4 and X7): the drawing's entities on ``layers`` placed by
        ``sim``, each fixed, their ends joined, one undo step; None when refused (the message says why)."""
        from jjcad.core.sketch.imported import place

        made: list[str] = []

        def change() -> None:
            made.extend(place(self.sketch, drawing, sim, layers))
            if not made:
                raise SketchError(f"{drawing.name} has no geometry on the layers ticked")

        if not self._spline_edit(label, change):
            return None
        self.set_selection([])
        return made

    def toggle_comb(self, spline_id: str) -> bool:
        """Toggle Curvature Display (5.8): the comb is display state, not part of the file."""
        if spline_id in self.combs:
            self.combs.discard(spline_id)
        else:
            self.combs.add(spline_id)
        self.notify("sketch")
        return spline_id in self.combs

    def set_comb_settings(self, spline_id: str, settings: tuple[int, float] | None) -> None:
        """Setup Curvature Display (N17, reference 5.8, Confirm row U99): the comb's Density (its teeth along the spline)
        and Scale (times its longest tooth), each spline its own, display state as the comb is; None: the comb as it
        was drawn before N17."""
        if settings is None:
            self.comb_settings.pop(spline_id, None)
        else:
            self.comb_settings[spline_id] = (int(settings[0]), float(settings[1]))
        self.notify("preview")

    def drag_refusal(self, item: str) -> str:
        """Why a drag on ``item`` is refused ("" when it may go): a lone pattern copy (decision 93, U77)."""
        from jjcad.core.sketch.pattern import drag_refusal

        return drag_refusal(self.sketch, item)

    def begin_drag(self, item: str, point: tuple[float, float]) -> DragSession:
        """Start dragging ``item`` (an entity ID, a point reference or a
        spline handle ``<id>#t0``) from ``point`` in sketch coordinates. The
        working copy is edited on every ``drag_to`` and committed once by
        ``end_drag``."""
        if self.tool is not None:
            raise SketchError("Finish the running tool before dragging geometry")
        why = self.drag_refusal(item)
        if why:
            raise carry(SketchError(why), why)  # a pattern copy's own code (item E6b)
        self._drag_raised = False
        self.drag_path, self.drag_scale, self.drag_ctrl = [], None, False
        if "#" in item and item.split("#", 1)[0] in self.sketch.entities:
            spline_id, name = item.split("#", 1)
            if name.startswith("f") and name[1:-1].isdigit():
                # a fit point's handle (departures 25 and 31): its knot is raised first (shape unchanged)
                from jjcad.core.sketch.curve_types import raise_fit_knot

                self._drag_raised = raise_fit_knot(self.sketch.entities[spline_id], int(name[1:-1]))
            self.drag = DragSession(self.sketch, item, point)
            return self.drag
        if self.sketch.is_origin(item):
            raise SketchError("The sketch origin does not move")
        if not self.is_selectable(item) or item in self.sketch.constraints or item.startswith("profile:"):
            raise SketchError("Only sketch geometry and dimension text can be dragged")
        self.drag = DragSession(self.sketch, item, point)
        return self.drag

    def drag_to(self, point: tuple[float, float], mm_per_px: float | None = None, ctrl: bool = False, pointer: Any = None) -> bool:
        """Move the drag to ``point``; the geometry on screen follows (one
        solve, no diagnosis, no probe). Returns True when something moved.

        With ``mm_per_px`` (the scale at the pointer) a dragged point also looks for the point it would be joined to
        if let go here (``drop``, chunk 6b item F24); Ctrl held finds none, as it turns a drawing tool's snaps off
        (reference 2.3)."""
        if self.drag is None:
            return False
        self.drag_path.append((float(point[0]), float(point[1])))
        self.drag_scale, self.drag_ctrl = mm_per_px, bool(ctrl)
        changed = self.drag.move_to(point)
        before = (self.drop, self.drop_refusal)
        self.drop, self.drop_refusal = self._drop_at(point, mm_per_px, ctrl)
        self.drop_pointer = pointer
        if changed:
            self.notify("sketch")  # the display follows; the report (dof, colours) waits for the release
        elif (self.drop, self.drop_refusal) != before:
            self.notify("preview")  # the marker came or went though nothing moved (a point held where it is)
        return changed

    def _drop_at(self, point: tuple[float, float], mm_per_px: float | None, ctrl: bool) -> tuple[Snap | None, str]:
        """The point a release at ``point`` would join the dragged point to, and why it would not ("" when it would).
        Only a point drag joins (a curve's end, a centre, a fit point, a sketch point), never a curve dragged by its
        body or a spline's handle; a point already joined to the dragged one is no target (nothing to write)."""
        drag = self.drag
        if drag is None or mm_per_px is None or ctrl or "#" in drag.item or not self.sketch.is_point_ref(drag.item):
            return None, ""
        from jjcad.core.sketch.constraints import validate_coincident

        sketch = self.sketch
        groups = sketch.joined_points()
        joined = {ref for ref, group in groups.items() if drag.item in groups and group == groups[drag.item]}
        drop = find_drop_point(sketch, point, mm_per_px, frozenset({drag.item, *joined, *self._no_drop_targets(drag.item)}))
        if drop is None or drop.ref is None:
            return None, ""
        if validate_coincident(sketch, [drag.item, drop.ref]) is None:
            # two points of one curve: a line or an arc would have no length left (a spline's own two ends may meet, F17)
            mine = describe_ref(sketch, drag.item, [drag.item]).capitalize()
            return drop, f"{mine} was not joined and went back: two points of the same curve cannot be joined to each other"
        return drop, ""

    def _no_drop_targets(self, item: str) -> set[str]:
        """Points the dragged point ``item`` is never let go on (F24's review, notes 1 and 5): a point of hidden
        construction geometry (Show Construction Geometries off: Select picks none of it), and a point of the
        dragged point's own curve it cannot be joined to, which would only stand in the way of a point behind it (a
        spline's neighbouring fit point, an arc's centre). A curve's end on its own other end stays a target, to be
        refused with its reason (the SPEC's line and arc)."""
        from jjcad.core.sketch.constraints import validate_coincident
        from jjcad.core.sketch.entity_types import spec_of

        sketch = self.sketch
        own = sketch.entities.get(sketch.entity_of(item))
        ends = {own.id if not role else f"{own.id}.{role}" for role in spec_of(own).end_roles_of(own)} if own is not None else set()
        hidden = not sketch.options.get("show_construction", True)
        out: set[str] = set()
        for ref in sketch.point_refs():
            owner = sketch.entities[sketch.entity_of(ref)]
            if hidden and owner.linetype == "construction":
                out.add(ref)
            elif owner is own and ref != item and not (item in ends and ref in ends) and validate_coincident(sketch, [item, ref]) is None:
                out.add(ref)
        return out

    def _clear_drop(self) -> None:
        self.drop, self.drop_refusal, self.drop_pointer = None, "", None

    def end_drag(self, join: bool = True) -> SolveReport | None:
        """Release: one undoable commit with the full solve, or nothing when
        the geometry did not move. A dragged point let go on another point (``drop``) is joined to it in the same
        step, unless ``join`` is False (Ctrl held at the release, F24)."""
        drag, self.drag = self.drag, None
        drop, refusal = (self.drop, self.drop_refusal) if join else (None, "")
        self._clear_drop()
        if drag is not None and drag.sketch is not self.sketch:
            drop = None  # the working copy was replaced under the drag (Ctrl+Z with the button down): the target was the old copy's
        if drag is not None and drop is not None and drop.ref is not None:
            return self._join_drop(drag, drop.ref, refusal)
        if drag is None or not drag.moved:
            if drag is not None and self._drag_raised:
                self.revert()  # a fit point's handle pressed but not moved: its raised knot goes too
            elif drag is not None:
                self.notify("preview")  # a marker shown over a point that did not move goes
            return None
        return self.commit("Drag")

    def _join_drop(self, drag: DragSession, target: str, refusal: str) -> SolveReport:
        """Chunk 6b item F24 (decision 287): the dragged point lands on the point ``target`` and is joined to it by the join a
        drawn chain's ends have, a point-to-point coincident with no badge (reference 14.9), the drag and the join one
        undo step. Autodesk's API, ``SketchPoint.merge``: "This is the equivalent of dragging a sketch point on top
        of another sketch point in the user interface." The target keeps its place where the dragged point can reach
        it: the point is moved onto it first, as a drag there would, and then the join is written. A drop the sketch
        refuses goes back to where the drag began, nothing written, its reason said (Confirm rows U111 to U115)."""
        from jjcad.core.sketch.constraints import validate_coincident

        sketch = self.sketch
        refs = None if refusal else validate_coincident(sketch, [drag.item, target])
        if refs is None:
            return self._refuse(SolveReport("failed", self.report.dof), refusal or "The point was not joined and went back: these two points cannot be joined", said=True)
        for _ in range(3):  # the target can move with the dragged point (two ends of one chain): walk onto it
            goal, now, pressed = sketch.point(target), sketch.point(drag.item), drag.points[drag.item]
            if abs(goal[0] - now[0]) < 1e-9 and abs(goal[1] - now[1]) < 1e-9:
                break
            drag.move_to((drag.start[0] + goal[0] - pressed[0], drag.start[1] + goal[1] - pressed[1]))
        if not sketch.is_origin(refs[0]):
            refs = [target, drag.item]  # as a drawing tool writes it: the point picked, then the point that came to it
        for cid, held in list(sketch.constraints.items()):
            # a point held on a curve and now joined to a point of that curve: the on-curve Coincident says nothing more
            # (SketchPoint.merge leaves one point where there were two; F24's review, note 2)
            if held.type == "coincident" and len(held.refs) == 2:
                for mine, other in ((drag.item, target), (target, drag.item)):
                    if mine in held.refs and not sketch.is_origin(other):
                        curve = held.refs[1] if held.refs[0] == mine else held.refs[0]
                        if curve in sketch.entities and not sketch.is_point_ref(curve) and curve == sketch.entity_of(other) and cid in sketch.constraints:
                            sketch.drop_constraint(cid)
        constraint = sketch.add_constraint("coincident", list(refs), badge=False)
        report = self._solved(sketch)
        if report.status in ("failed", "degenerate"):
            mine = describe_ref(sketch, drag.item, [drag.item]).capitalize()
            others = [c for c in report.conflicting if c != constraint.id]
            if others:
                why = f"the join conflicts with {self.words_for(others, [drag.item, target])}"
            elif report.degenerate:
                why = f"the join would {collapse_words(sketch, report.degenerate, report.closed, [drag.item, target])}"
            else:
                why = "the sketch cannot be solved with the two points joined"
            if report.reach:  # item E25: the join would put a place past the sketch's reach
                return self._refuse(report, error_codes.said(f"{mine} was not joined and went back: {report.reach}", "sketch.reach"), said=True)
            return self._refuse(report, f"{mine} was not joined and went back: {why}", said=True)
        return self.commit("Drag")

    def cancel_drag(self) -> None:
        if self.drag is not None:
            self.drag = None
            self._clear_drop()
            self.revert()

    # -- leaving ------------------------------------------------------------------------------
    def leave(self) -> None:
        """Finish Sketch: stop the tool, keep the feature (an empty sketch
        stays, U5) and stop listening to the session."""
        if self.tool is not None:
            self.set_tool(None)
        if self.drag is not None:
            self.cancel_drag()
        self.hover = None
        if self.selection:
            self.selection = []
            self.notify("selection")
        self.session.unsubscribe(self._on_session_event)
        self.notify("leave")
