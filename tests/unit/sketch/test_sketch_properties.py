"""Chunk 6 item B10: a Hypothesis stateful test of the sketch editor, headless.

A rule-based state machine drives ``SketchEditor`` on a real ``Session`` and its undo stack: drawing (line, circle,
arc, rectangle), constraints (Horizontal/Vertical, Fix, Parallel, Perpendicular, Equal, Coincident), dimensions and
their values, the modify tools (Trim, Extend, Break, Fillet, Offset, Mirror), undo, redo, and a save and reload
through the file layout (``core.fileformat``). After every rule it checks the invariants:

- the solve report is consistent: not failed or degenerate after a step, the dof not negative and within the
  sketch's unconstrained dof, "empty" exactly when the sketch is, no conflict when it is ok, degenerate entities
  exactly when it is degenerate, a flag for every entity and no other, the status label matching the dof, and the
  same dof and status as a fresh solve of the committed params (the editor's report after an undo, a redo or any
  push is its history listener's re-solve, ``SketchEditor._on_session_event``);
- undo restores the exact parameters the edit replaced (compared with a deep copy taken before the edit, every
  float bit for bit), redo the exact parameters it undid, and a step that pushes nothing leaves them unchanged;
- the file round trip is identical: the reloaded sketch's params equal the saved ones, a save of the loaded document
  is byte-identical to the first file, and the reloaded sketch solves to the same dof;
- every constraint and dimension names entities and points that exist.

Two profiles (``JJCAD_PROPERTY_PROFILE``): ``short`` in the suite, derandomized so every run tries the same examples,
with no example database; ``deep`` for the nightly run (``tools/nightly.py``), random, many more and longer
sequences, its failing examples kept in ``.hypothesis/`` (git-ignored) so the next night tries them first. A failure
prints the shortest sequence of rules that breaks an invariant.
"""

from __future__ import annotations

import copy
import math
import os
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings
from hypothesis import strategies as st
from hypothesis.database import DirectoryBasedExampleDatabase
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule, run_state_machine_as_test

from jjcad.core import fileformat
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.move import MoveSpec
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_modify_random_order import dangling

REPO = Path(__file__).resolve().parents[3]
PROFILE = os.environ.get("JJCAD_PROPERTY_PROFILE", "short")
settings.register_profile(
    "short",
    max_examples=10,
    stateful_step_count=20,
    deadline=None,
    derandomize=True,
    database=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much],
)
settings.register_profile(
    "deep",
    max_examples=200,
    stateful_step_count=40,
    deadline=None,
    database=DirectoryBasedExampleDatabase(str(REPO / ".hypothesis")),
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much],
)

COORD = st.integers(-12, 12).map(lambda v: v * 5.0)
POINT = st.tuples(COORD, COORD)
PICK = st.integers(0, 10**6)
VALUE = st.sampled_from(("5", "8", "12.5", "20", "35", "60"))


class SketchEditorMachine(RuleBasedStateMachine):
    """One sketch, edited through the editor as its tools and dialogs do."""

    folder: Path = Path(".")

    def __init__(self) -> None:
        super().__init__()
        from jjcad.plugins.sketch.feature import SketchFeature

        self.session = Session()
        self.feature = SketchFeature("Sketch1", Sketch().to_params())
        self.session.document.features.append(self.feature)
        self.session.document.regenerate()
        self.editor = SketchEditor(self.session, self.feature)
        self.session.set_mode("sketch", self.editor)
        self.done: list[dict] = []  # the params each pushed edit replaced, oldest first
        self.undone: list[dict] = []  # the params each undo replaced, for redo
        self.saves = 0
        self.saved: dict | None = None  # the params last saved: an unchanged sketch is not saved again

    # -- picking ----------------------------------------------------------------------------------------------------
    def ids(self, *types: str) -> list[str]:
        return sorted(e.id for e in self.editor.sketch.entities.values() if not types or e.type in types)

    def pick(self, index: int, *types: str) -> str | None:
        ids = self.ids(*types)
        return ids[index % len(ids)] if ids else None

    def on_curve(self, eid: str, t: float = 0.37) -> tuple[float, float]:
        entity = self.editor.sketch.entities[eid]
        if entity.type == "line":
            (x0, y0), (x1, y1) = entity.points()["start"], entity.points()["end"]
            return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        c, r = entity.center, entity.radius
        if entity.type == "arc":
            sweep = (entity.end_angle - entity.start_angle) % (2 * math.pi) or 2 * math.pi
            a = entity.start_angle + sweep * t
        else:
            a = 2 * math.pi * t
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))

    # -- one edit, with the undo model kept -------------------------------------------------------------------------
    def edit(self, action) -> None:
        """Run one editor action; an edit that pushes a command is remembered for undo, one that pushes nothing must
        leave the committed params as they were."""
        before = copy.deepcopy(self.feature.params)
        depth = len(self.session.undo.labels()[0])
        try:
            action()
        except SketchError:  # an operation's plain refusal
            if self.editor.tool is not None:
                self.editor.escape()
        pushed = len(self.session.undo.labels()[0]) - depth
        assert pushed in (0, 1), f"one action pushed {pushed} commands"
        if pushed:
            self.done.append(before)
            self.undone.clear()
        else:
            assert self.feature.params == before, "an action that pushed nothing changed the committed params"

    # -- drawing --------------------------------------------------------------------------------------------------
    @rule(a=POINT, b=POINT)
    def draw_line(self, a, b):
        if math.dist(a, b) >= 5:
            self.edit(lambda: (self.editor.sketch.add_line(a, b), self.editor.commit("Line")))

    @rule(center=POINT, radius=st.sampled_from((3.0, 5.0, 8.0, 12.0, 20.0)))
    def draw_circle(self, center, radius):
        self.edit(lambda: (self.editor.sketch.add_circle(center, radius), self.editor.commit("Circle")))

    @rule(
        center=POINT, radius=st.sampled_from((5.0, 10.0, 15.0)), start=st.sampled_from((0.0, 0.5, 1.0, 2.0, 3.0)), sweep=st.sampled_from((1.0, 2.0, 3.0, 4.5))
    )
    def draw_arc(self, center, radius, start, sweep):
        self.edit(lambda: (self.editor.sketch.add_arc(center, radius, start, start + sweep), self.editor.commit("Arc")))

    @rule(corner=POINT, w=st.sampled_from((10.0, 15.0, 25.0)), h=st.sampled_from((10.0, 20.0)))
    def draw_rectangle(self, corner, w, h):
        self.edit(lambda: (rectangle(self.editor.sketch, corner[0], corner[1], w, h), self.editor.commit("Rectangle")))

    # -- constraints and dimensions -----------------------------------------------------------------------------------
    @precondition(lambda self: self.ids("line"))
    @rule(index=PICK, kind=st.sampled_from(("horizontal_vertical", "fix")))
    def constrain_one(self, index, kind):
        line = self.pick(index, "line")
        if kind == "fix":
            self.edit(lambda: self.editor.fix_items([line]))
        else:
            self.edit(lambda: self.editor.add_constraint(spec_by_type(kind), [line]))

    @precondition(lambda self: len(self.ids("line")) >= 2)
    @rule(first=PICK, second=PICK, kind=st.sampled_from(("parallel", "perpendicular", "equal", "coincident")))
    def constrain_two(self, first, second, kind):
        a, b = self.pick(first, "line"), self.pick(second, "line")
        if a == b:
            return
        refs = [f"{a}.end", f"{b}.start"] if kind == "coincident" else [a, b]
        self.edit(lambda: self.editor.add_constraint(spec_by_type(kind), refs))

    @precondition(lambda self: self.ids("line", "circle", "arc"))
    @rule(index=PICK)
    def dimension(self, index):
        eid = self.pick(index, "line", "circle", "arc")
        kind = self.editor.sketch.entities[eid].type
        if kind == "line":
            self.edit(lambda: self.editor.add_dimension("distance", [f"{eid}.start", f"{eid}.end"]))
        else:
            self.edit(lambda: self.editor.add_dimension("radius" if kind == "arc" else "diameter", [eid]))

    @precondition(lambda self: any(not d.driven for d in self.editor.sketch.dimensions.values()))
    @rule(index=PICK, value=VALUE)
    def set_value(self, index, value):
        driving = sorted(d.id for d in self.editor.sketch.dimensions.values() if not d.driven)
        dim = driving[index % len(driving)]
        self.edit(lambda: self.editor.set_dimension_expression(dim, value))

    # -- the modify tools ---------------------------------------------------------------------------------------------
    @precondition(lambda self: self.ids("line", "circle", "arc"))
    @rule(index=PICK, t=st.sampled_from((0.2, 0.37, 0.5, 0.8)))
    def trim(self, index, t):
        eid = self.pick(index, "line", "circle", "arc")
        self.edit(lambda: self.editor.trim([(eid, self.on_curve(eid, t))]))

    @precondition(lambda self: self.ids("line", "arc"))
    @rule(index=PICK, role=st.sampled_from(("start", "end")))
    def extend(self, index, role):
        eid = self.pick(index, "line", "arc")
        self.edit(lambda: self.editor.extend(eid, role))

    @precondition(lambda self: self.ids("line", "circle", "arc"))
    @rule(index=PICK)
    def break_(self, index):
        eid = self.pick(index, "line", "circle", "arc")
        self.edit(lambda: self.editor.break_at([eid]))

    @precondition(lambda self: len(self.ids("line", "arc")) >= 2)
    @rule(first=PICK, second=PICK, radius=st.sampled_from((1.0, 2.0, 5.0)))
    def fillet(self, first, second, radius):
        a, b = self.pick(first, "line", "arc"), self.pick(second, "line", "arc")
        if a != b:
            self.edit(lambda: self.editor.fillet((a, self.on_curve(a, 0.8)), (b, self.on_curve(b, 0.2)), radius))

    @precondition(lambda self: self.ids("line", "circle", "arc"))
    @rule(index=PICK, distance=st.sampled_from((1.0, 2.0, 5.0)), side=st.sampled_from((1, -1)), mode=st.sampled_from(("one", "two", "symmetric")))
    def offset(self, index, distance, side, mode):
        eid = self.pick(index, "line", "circle", "arc")
        self.edit(lambda: self.editor.offset(eid, distance, side, mode))

    @precondition(lambda self: len(self.ids()) >= 2 and self.ids("line"))
    @rule(line=PICK, other=PICK)
    def mirror(self, line, other):
        axis = self.pick(line, "line")
        objects = [i for i in self.ids() if i != axis]
        if objects:
            self.edit(lambda: self.editor.mirror([objects[other % len(objects)]], axis))

    @precondition(lambda self: self.ids())
    @rule(first=PICK, count=st.integers(1, 3), anchor=PICK, factor=st.sampled_from((0.5, 0.8, 1.5, 2.0)))
    def scale(self, first, count, anchor, factor):
        ids = self.ids()
        objects = sorted({ids[(first + n) % len(ids)] for n in range(count)})
        refs = ["origin", *self.editor.sketch.point_refs()]
        self.edit(lambda: self.editor.scale(objects, refs[anchor % len(refs)], factor))

    @precondition(lambda self: self.ids())
    @rule(
        first=PICK,
        count=st.integers(1, 3),
        kind=st.sampled_from(("translate", "rotate", "free")),
        dx=COORD,
        dy=COORD,
        angle=st.sampled_from((0.3, 1.0, -2.0)),
        make_copy=st.booleans(),
    )
    def move(self, first, count, kind, dx, dy, angle, make_copy):
        ids = self.ids()
        objects = sorted({ids[(first + n) % len(ids)] for n in range(count)})
        if kind == "translate":
            spec = MoveSpec(kind, dx=dx, dy=dy, copy=make_copy)
        elif kind == "rotate":
            spec = MoveSpec(kind, angle=angle, copy=make_copy)
        else:
            spec = MoveSpec(kind, dx=dx, dy=dy, angle=angle, copy=make_copy)
        self.edit(lambda: self.editor.move(objects, spec))

    # -- undo, redo, save and reload --------------------------------------------------------------------------------
    @precondition(lambda self: self.session.undo.can_undo)
    @rule()
    def undo(self):
        replaced = copy.deepcopy(self.feature.params)
        self.session.do_undo()
        assert self.feature.params == self.done.pop(), "undo did not restore the exact params the edit replaced"
        self.undone.append(replaced)

    @precondition(lambda self: self.session.undo.can_redo)
    @rule()
    def redo(self):
        replaced = copy.deepcopy(self.feature.params)
        self.session.do_redo()
        assert self.feature.params == self.undone.pop(), "redo did not restore the exact params the undo replaced"
        self.done.append(replaced)

    @precondition(lambda self: self.feature.params != self.saved)
    @rule()
    def save_and_reload(self):
        self.saved = copy.deepcopy(self.feature.params)
        self.saves += 1
        first = fileformat.save(self.session.document, self.folder / f"round{self.saves}.jjcad")
        loaded = fileformat.load(first)
        again = next(f for f in loaded.features if f.name == self.feature.name)
        assert again.params == self.feature.params, "the reloaded sketch's params differ from the saved ones"
        second = fileformat.save(loaded, self.folder / f"round{self.saves}b.jjcad")
        assert Path(first).read_bytes() == Path(second).read_bytes(), "a save of the loaded document is not byte-identical"
        reloaded = solve_sketch(Sketch.from_params(again.params))
        assert (reloaded.status, reloaded.dof) == (self.editor.report.status, self.editor.report.dof), "the reloaded sketch solves differently"

    # -- the invariants -----------------------------------------------------------------------------------------------
    @invariant()
    def the_solve_report_is_consistent(self):
        report, sketch = self.editor.report, self.editor.sketch
        assert report.status in ("ok", "empty"), f"the working copy's solve is {report.status}: {report.message}"
        assert (report.status == "empty") == (not sketch.entities)
        assert 0 <= report.dof <= sketch.unconstrained_dof(), f"dof {report.dof} outside 0 to {sketch.unconstrained_dof()}"
        assert not report.conflicting and not report.degenerate
        assert set(report.constrained) == set(sketch.entities), "the per-entity flags do not match the entities"
        label = report.label("Sketch1")
        assert label.endswith("Fully constrained") == (report.dof == 0), label
        fresh = solve_sketch(Sketch.from_params(self.feature.params))
        assert (fresh.status, fresh.dof) == (report.status, report.dof), (
            f"a fresh solve of the committed params reads {fresh.status} {fresh.dof}, the editor {report.status} {report.dof}"
        )
        # the regeneration's report, which colours the finished sketch, may carry a value-only change's dof over
        # (SketchFeature.execute): it must read as a fresh solve does (B10's review, finding 4)
        model = self.session.document.sketches["Sketch1"].report
        assert (model.status, model.dof) == (fresh.status, fresh.dof), (
            f"the model's sketch report reads {model.status} {model.dof}, a fresh solve of its params {fresh.status} {fresh.dof}"
        )
        if model.probe_complete and fresh.probe_complete:
            assert model.constrained == fresh.constrained, "the model's per-entity flags differ from a fresh solve's"

    @invariant()
    def every_reference_names_something(self):
        problems = dangling(self.editor.sketch) + dangling(Sketch.from_params(self.feature.params))
        problems += self.session.document.check()  # the design's own check after every rule (item E25)
        assert not problems, problems


@pytest.mark.usefixtures("sketch_registry")
def test_the_sketch_editor_keeps_its_invariants_through_random_edits(tmp_path):
    SketchEditorMachine.folder = tmp_path
    run_state_machine_as_test(SketchEditorMachine, settings=settings.get_profile(PROFILE))


FOUND = [  # the deep property run's falsifying sequence (session PP19, item E5f's step 2a, night 20261118-203501)
    ("save_and_reload", {}), ("draw_arc", {"center": (0.0, 0.0), "radius": 5.0, "start": 0.0, "sweep": 1.0}),
    ("undo", {}), ("redo", {}), ("save_and_reload", {}), ("break_", {"index": 0}), ("undo", {}), ("save_and_reload", {}),
    ("redo", {}), ("save_and_reload", {}), ("undo", {}), ("redo", {}),
    ("offset", {"distance": 1.0, "index": 0, "mode": "one", "side": 1}), ("save_and_reload", {}),
    ("draw_circle", {"center": (0.0, 5.0), "radius": 3.0}), ("extend", {"index": 0, "role": "start"}), ("save_and_reload", {}),
    ("set_value", {"index": 0, "value": "5"}),
]


Q22 = [  # queue row Q22's falsifying sequence (the nightly property step of 2026-11-24, night 20261124-194044; item E26)
    ("draw_arc", {"center": (0.0, 0.0), "radius": 5.0, "start": 0.0, "sweep": 1.0}),
    ("draw_rectangle", {"corner": (0.0, 0.0), "h": 20.0, "w": 10.0}), ("draw_rectangle", {"corner": (0.0, 0.0), "h": 10.0, "w": 10.0}),
    ("draw_circle", {"center": (0.0, 0.0), "radius": 3.0}), ("draw_circle", {"center": (0.0, 0.0), "radius": 3.0}),
    ("fillet", {"first": 17494, "radius": 5.0, "second": 150}), ("set_value", {"index": 0, "value": "8"}),
    ("constrain_one", {"index": 244, "kind": "fix"}), ("offset", {"distance": 1.0, "index": 0, "mode": "one", "side": 1}),
    ("fillet", {"first": 0, "radius": 2.0, "second": 0}), ("save_and_reload", {}), ("dimension", {"index": 0}), ("undo", {}), ("redo", {}),
    ("save_and_reload", {}), ("offset", {"distance": 5.0, "index": 196570, "mode": "one", "side": -1}),
]


def replay(steps, folder) -> SketchEditorMachine:
    SketchEditorMachine.folder = folder
    machine = SketchEditorMachine()
    for name, kwargs in steps:
        getattr(machine, name)(**kwargs)
        machine.every_reference_names_something()
        machine.the_solve_report_is_consistent()
    return machine


@pytest.mark.usefixtures("sketch_registry")
def test_the_sequence_the_deep_run_found_keeps_the_invariants(tmp_path):
    # its last step, a dimension set to 5 after an Extend, takes the sketch from 8 freedoms to 7: the regeneration's
    # value-only path carried the last full solve's 8 over, which a fresh solve of the same params does not read
    replay(FOUND, tmp_path).teardown()


FOUND_E14 = [  # the deep property run"s falsifying sequence (session PP37, item E14, night 20261126-174413): a Scale"s
    # regeneration took the value-only path, which carried the freedoms its pieces had before the Scale (34; fresh 33)
    ("save_and_reload", {}), ("draw_line", {"a": (-60.0, -25.0), "b": (55.0, -60.0)}),
    ("draw_rectangle", {"corner": (0.0, -40.0), "h": 10.0, "w": 10.0}), ("save_and_reload", {}),
    ("offset", {"distance": 5.0, "index": 4835, "mode": "symmetric", "side": 1}),
    ("draw_rectangle", {"corner": (-30.0, -55.0), "h": 20.0, "w": 15.0}), ("extend", {"index": 696, "role": "start"}),
    ("move", {"angle": 1.0, "count": 3, "dx": 60.0, "dy": -45.0, "first": 723808, "kind": "rotate", "make_copy": True}),
    ("dimension", {"index": 0}),
    ("move", {"angle": 0.3, "count": 2, "dx": -20.0, "dy": -55.0, "first": 98365, "kind": "rotate", "make_copy": True}),
    ("extend", {"index": 1366, "role": "end"}), ("save_and_reload", {}),
    ("offset", {"distance": 5.0, "index": 218803, "mode": "one", "side": 1}),
    ("set_value", {"index": 422, "value": "35"}), ("scale", {"anchor": 235, "count": 1, "factor": 0.8, "first": 0}),
    ("extend", {"index": 0, "role": "start"}), ("draw_line", {"a": (0.0, -55.0), "b": (30.0, 0.0)}),
    ("mirror", {"line": 120, "other": 1225}), ("save_and_reload", {}),
    ("scale", {"anchor": 194390, "count": 1, "factor": 1.5, "first": 21098}),
    ("fillet", {"first": 0, "radius": 1.0, "second": 192}), ("save_and_reload", {}),
    ("trim", {"index": 17636, "t": 0.2}), ("scale", {"anchor": 2891, "count": 2, "factor": 0.8, "first": 74}),
    ("extend", {"index": 415602, "role": "start"}), ("break_", {"index": 13819}), ("save_and_reload", {}),
    ("move", {"angle": 0.3, "count": 1, "dx": -55.0, "dy": -60.0, "first": 0, "kind": "translate", "make_copy": True}),
    ("scale", {"anchor": 15049, "count": 1, "factor": 2.0, "first": 569}),
]


def test_the_sequence_the_deep_run_found_after_a_scale_keeps_the_invariants(tmp_path):
    # item E14: the value-only path read a piece standing where its equations are met as standing where the last report
    # read it, so after a Scale (the geometry rewritten, the structure kept) the regeneration carried 34 freedoms where a
    # fresh solve reads 33; a piece's freedoms are carried without a diagnosis only at the geometry they were read at
    replay(FOUND_E14, tmp_path).teardown()


@pytest.mark.usefixtures("sketch_registry")
def test_q22s_offset_of_a_filleted_part_fixed_loop_is_accepted_and_solves_after_a_reload_as_before(tmp_path):
    # its last step offsets a filleted, part fixed loop inward by 5 mm after a save and a reload: a result cut down to
    # three pieces that meet at crossings, one of which the solver read as a chain's smooth joint (S195), so the
    # accepted edit left a working copy whose solve read 'failed' ("d4 (5 mm) conflicts with ...")
    machine = replay(Q22, tmp_path)
    link = next(c for c in machine.editor.sketch.constraints.values() if c.type == "offset" and c.params["distance"] == 5.0)
    assert link.params["of"] == [3, 4, 1], "the Offset was accepted: its cut-down result is in the sketch"
    machine.save_and_reload()  # after a save and a reload as before one
    machine.the_solve_report_is_consistent()
    machine.teardown()
