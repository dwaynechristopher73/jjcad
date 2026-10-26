"""Chunk 5 session 7, item B (decision 48 of 2026-10-26): the modify tools in a random order, headless, parked here
as a spike because it fails on two faults that are open points (STATUS.md, chunk 5, "Session 7 hand-off"). It moves
to ``tests/unit/sketch/test_modify_random_order.py`` once those are decided and fixed; the pytest test below is kept
whole for that.

Fixed seeds drive sequences that mix drawing (line, circle, rectangle, arc) and dimensions; Trim, Extend, Break,
Fillet, Offset and Mirror; both patterns, with copies suppressed, and patterns edited; Scale; Move/Copy (every move
type, with and without Create Copy); deleting entities, constraints and dimensions; and undo and redo, through
``SketchEditor`` on a real ``Session`` and its undo stack. Some steps run a modify tool as its dialog does (the
``*_tools`` modules' ``PatternTool``, ``MirrorTool``, ``ScaleTool``, ``MoveTool`` and ``OffsetTool``): the fields
typed, half-typed expressions among them, and an undo, a redo or a Delete while the tool runs, before OK or Esc
(Dwayne's finding F1 of 2026-10-26).

After every step: no exception but an operation's plain refusal (``False`` with a message, or ``SketchError``); every
constraint and dimension names entities and points that exist, in the working copy and in the committed feature,
a pattern's direction lines and centre too; the working copy's solve is not "failed" or "degenerate". After each
sequence the document is saved and loaded through the file layout (``core.fileformat``) and the sketch regenerates
the same: the same params and the same solved points. A failure names the seed and the step.

Run: ``python tools/spikes/sketch_random_order.py 1 60`` (a census of seeds 1 to 60: the first failure of each,
grouped), ``python tools/spikes/sketch_random_order.py --replay 33 41`` (one seed step by step, the committed
params solved afresh after each), or ``pytest tools/spikes/sketch_random_order.py`` (the test, seeds 1 to 12).

Figures (2026-10-26, this PC, the code at 556f700; 45 steps a seed):

  - on 25884a9 (before the two fixes): seed 2, step 19 raised ExpressionError from Offset's OK with "d" (fault 1,
    fixed in 85489a6); with that fixed, seed 7, step 36 found the committed sketch unsolvable after a cancelled
    pattern edit (fault 2, fixed in 556f700);
  - with both fixed, seeds 1 to 60: 57 pass; seeds 11 (step 28) and 21 (step 18) raise RegenError from
    ``GC_MakeArcOfCircle`` in the region split's face builder (``profiles.py`` ``_build``: an arc piece whose three
    points do not make an arc), fault 3; seed 33 (step 41) commits a mirror of a line whose end lies on the mirror
    line, and the sketch read back from the committed params does not solve ("the Symmetry constraint mirroring the
    second line and the third line about the first line cannot be satisfied"), fault 4;
    In seed 33, L2's start lies on L1's extension beyond its end, so the mirror copy L3 shares that point, and the
    solve from the committed positions fails where the solve before the commit had passed;
  - the census of seeds 1 to 60 took 192 s on this PC (about 3.2 s a seed); the test's seeds 1 to 10 pass and seed
    11 stops it (fault 3).
"""


from __future__ import annotations

import math
import os
import random
import sys
import time
import traceback
from pathlib import Path

import pytest

from jjcad.core import fileformat
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.move import MOVE_TYPES, MoveSpec
from jjcad.core.sketch.pattern import default_params, extras_of, members
from jjcad.core.sketch.solve import solve_sketch
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repo root, for tests.unit when run as a script
from tests.unit.sketch.conftest import rectangle, sketch_registry  # noqa: E402, F401 - the fixture, outside tests/

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
SEEDS = tuple(range(1, 13))
STEPS = 45
LIMIT_S = 300.0 if RUNNER else 120.0  # the whole run, every seed
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"
HALF_TYPED = ("d", "o", "s", "1+", "d1*", "2*(", "x", "-", "abc", "10 mm", "3", "-4", "1/0")


class StepFailed(AssertionError):
    pass


def resolvable(sketch: Sketch, ref: str) -> bool:
    if sketch.is_origin(ref) or ref in sketch.entities or ref in sketch.constraints:
        return True
    try:
        sketch.point(ref)
    except (KeyError, SketchError, ValueError, AttributeError, IndexError):
        return False
    return True


def dangling(sketch: Sketch) -> list[str]:
    """Every reference that names nothing, in words."""
    out = []
    for c in sketch.constraints.values():
        out += [f"{c.id} ({c.type}) names {r}" for r in c.refs if not resolvable(sketch, r)]
        if c.type == "pattern":
            seeds, copies, extras = members(c)
            if len(c.refs) != len(seeds) + len(seeds) * len(copies) + len(extras_of(c.params)):
                out.append(f"{c.id} (pattern) has {len(c.refs)} references for {len(seeds)} seeds and {len(copies)} instances")
            out += [f"{c.id} (pattern) param names {r}" for r in extras_of(c.params) if not resolvable(sketch, r)]
    for d in sketch.dimensions.values():
        out += [f"{d.id} ({d.type} dimension) names {r}" for r in d.refs if not resolvable(sketch, r)]
    return out


def solved_points(params: dict) -> dict[str, tuple[float, float]]:
    sketch = Sketch.from_params(params)
    solve_sketch(sketch)
    out = {}
    for eid, entity in sketch.entities.items():
        for role, point in entity.points().items():
            out[f"{eid}.{role}"] = (round(point[0], 6), round(point[1], 6))
    return out


class Sequence:
    """One seeded sequence on one sketch."""

    def __init__(self, seed: int, tmp_path: Path) -> None:
        from jjcad.plugins.sketch.feature import SketchFeature

        self.seed = seed
        self.rng = random.Random(seed)
        self.tmp_path = tmp_path
        self.session = Session()
        self.feature = SketchFeature("Sketch1", Sketch().to_params())
        self.session.document.features.append(self.feature)
        self.editor = SketchEditor(self.session, self.feature)
        self.session.set_mode("sketch", self.editor)
        self.log: list[str] = []
        self.refusals = 0

    # -- picking --------------------------------------------------------------------------------------------------
    def grid(self, low: float = -60.0, high: float = 60.0) -> float:
        return self.rng.randrange(int(low), int(high) + 1, 5) * 1.0

    def point(self) -> tuple[float, float]:
        return (self.grid(), self.grid())

    def ids(self, *types: str) -> list[str]:
        return sorted((e.id for e in self.editor.sketch.entities.values() if not types or e.type in types), key=lambda i: (i[0], int("".join(ch for ch in i if ch.isdigit()) or 0), i))

    def pick(self, *types: str) -> str | None:
        ids = self.ids(*types)
        return self.rng.choice(ids) if ids else None

    def subset(self, *types: str, most: int = 3) -> list[str]:
        ids = self.ids(*types)
        if not ids:
            return []
        return self.rng.sample(ids, self.rng.randint(1, min(most, len(ids))))

    def point_ref(self) -> str:
        refs = [r for r in self.editor.sketch.point_refs()]
        return self.rng.choice(refs + ["origin"]) if refs else "origin"

    def on_curve(self, eid: str) -> tuple[float, float]:
        entity = self.editor.sketch.entities[eid]
        pts = list(entity.points().values())
        if entity.type == "line":
            t = self.rng.uniform(0.05, 0.95)
            (x0, y0), (x1, y1) = pts[0], pts[1]
            return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        if entity.type in ("circle", "arc"):
            c = getattr(entity, "center")
            r = getattr(entity, "radius")
            if entity.type == "arc":
                a0, a1 = entity.start_angle, entity.end_angle
                sweep = (a1 - a0) % (2 * math.pi) or 2 * math.pi
                a = a0 + sweep * self.rng.uniform(0.05, 0.95)
            else:
                a = self.rng.uniform(0, 2 * math.pi)
            return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        return pts[0] if pts else (0.0, 0.0)

    def text(self) -> str:
        return self.rng.choice(HALF_TYPED)

    # -- operations: each returns what it did, in words ---------------------------------------------------------
    def commit(self, label: str) -> str:
        report = self.editor.commit(label)
        return f"{label}: {report.status}"

    def draw_line(self) -> str:
        a, b = self.point(), self.point()
        if math.dist(a, b) < 5:
            return "line skipped (too short)"
        self.editor.sketch.add_line(a, b)
        return self.commit("Line")

    def draw_circle(self) -> str:
        self.editor.sketch.add_circle(self.point(), self.rng.choice((3.0, 5.0, 8.0, 12.0, 20.0)))
        return self.commit("Circle")

    def draw_rectangle(self) -> str:
        x, y = self.grid(-60, 30), self.grid(-60, 30)
        rectangle(self.editor.sketch, x, y, self.rng.choice((10.0, 15.0, 25.0)), self.rng.choice((10.0, 20.0)))
        return self.commit("Rectangle")

    def draw_arc(self) -> str:
        a0 = self.rng.choice((0.0, 0.5, 1.0, 2.0, 3.0))
        self.editor.sketch.add_arc(self.point(), self.rng.choice((5.0, 10.0, 15.0)), a0, a0 + self.rng.choice((1.0, 2.0, 3.0, 4.5)))
        return self.commit("Arc")

    def dimension(self) -> str:
        eid = self.pick("line", "circle", "arc")
        if eid is None:
            return "dimension skipped"
        entity = self.editor.sketch.entities[eid]
        if entity.type == "line":
            made = self.editor.add_dimension("distance", [f"{eid}.start", f"{eid}.end"])
        else:
            made = self.editor.add_dimension("radius" if entity.type == "arc" else "diameter", [eid])
        return f"dimension on {eid}: {made.id if made else 'none'}"

    def constrain(self) -> str:
        from jjcad.core.sketch.constraints import spec_by_type

        line = self.pick("line")
        if line is None:
            return "constraint skipped"
        kind = self.rng.choice(("horizontal_vertical", "fix"))
        if kind == "fix":
            return f"fix {line}: {self.editor.fix_items([line])}"
        return f"horizontal/vertical {line}: {self.editor.add_constraint(spec_by_type('horizontal_vertical'), [line])}"

    def trim(self) -> str:
        eid = self.pick("line", "circle", "arc")
        if eid is None:
            return "trim skipped"
        return f"trim {eid}: {self.editor.trim([(eid, self.on_curve(eid))])}"

    def extend(self) -> str:
        eid = self.pick("line", "arc")
        if eid is None:
            return "extend skipped"
        role = self.rng.choice(("start", "end"))
        return f"extend {eid}.{role}: {self.editor.extend(eid, role)}"

    def break_(self) -> str:
        eid = self.pick("line", "circle", "arc")
        if eid is None:
            return "break skipped"
        return f"break {eid}: {self.editor.break_at([eid])}"

    def fillet(self) -> str:
        sketch = self.editor.sketch
        joints = [c for c in sketch.constraints.values() if c.type == "coincident" and len(c.refs) == 2
                  and all("." in r and r.split(".")[0] in sketch.entities for r in c.refs)]
        if joints and self.rng.random() < 0.8:
            c = self.rng.choice(joints)
            (a, ra), (b, rb) = (r.split(".") for r in c.refs)
            if a == b:
                return "fillet skipped (one curve)"
            first, second = (a, self._near_end(a, ra)), (b, self._near_end(b, rb))
        else:
            pair = self.subset("line", "arc", most=2)
            if len(pair) < 2:
                return "fillet skipped"
            first, second = (pair[0], self.on_curve(pair[0])), (pair[1], self.on_curve(pair[1]))
        radius = self.rng.choice((1.0, 2.0, 5.0, 8.0))
        return f"fillet {first[0]} {second[0]} r{radius}: {self.editor.fillet(first, second, radius)}"

    def _near_end(self, eid: str, role: str) -> tuple[float, float]:
        entity = self.editor.sketch.entities[eid]
        points = entity.points()
        end = points.get(role)
        other = next((p for r, p in points.items() if r != role and r != "center"), None)
        if end is None or other is None:
            return self.on_curve(eid)
        return (end[0] + (other[0] - end[0]) * 0.2, end[1] + (other[1] - end[1]) * 0.2)

    def offset(self) -> str:
        eid = self.pick("line", "circle", "arc")
        if eid is None:
            return "offset skipped"
        distance = self.rng.choice((1.0, 2.0, 3.0, 5.0))
        side = self.rng.choice((1, -1))
        mode = self.rng.choice(("one", "two", "symmetric"))
        return f"offset {eid} {distance} {side} {mode}: {self.editor.offset(eid, distance, side, mode)}"

    def mirror(self) -> str:
        line = self.pick("line")
        objects = [i for i in self.subset() if i != line]
        if line is None or not objects:
            return "mirror skipped"
        return f"mirror {objects} about {line}: {self.editor.mirror(objects, line)}"

    def rect_params(self) -> dict:
        p = default_params("rectangular")
        p["distance_type"] = self.rng.choice(("extent", "spacing"))
        lines = self.ids("line")
        for key in ("direction1", "direction2"):
            p[key].update(quantity=self.rng.choice((1, 2, 3)), distance=self.rng.choice((-10.0, 8.0, 15.0, 30.0)),
                          symmetric=self.rng.random() < 0.3, line=self.rng.choice(lines) if lines and self.rng.random() < 0.3 else None)
        return p

    def circ_params(self) -> dict:
        p = default_params("circular")
        p.update(center=self.point_ref(), spacing=self.rng.choice(("full", "angle", "symmetric")), quantity=self.rng.choice((2, 3, 5)),
                 angle=math.radians(self.rng.choice((45.0, 90.0, 180.0))))
        return p

    def suppress_some(self, params: dict) -> dict:
        from jjcad.core.sketch.pattern import all_indices

        indices = [i for i in all_indices(params) if i not in (0, (0, 0), [0, 0])]
        if indices and self.rng.random() < 0.5:
            picked = self.rng.sample(indices, self.rng.randint(1, min(2, len(indices))))
            params["suppressed"] = [list(i) if isinstance(i, (list, tuple)) else int(i) for i in picked]
        return params

    def pattern(self) -> str:
        objects = self.subset("line", "circle", "arc", "point", most=2)
        if not objects:
            return "pattern skipped"
        kind = self.rng.choice(("rectangular", "circular"))
        params = self.suppress_some(self.rect_params() if kind == "rectangular" else self.circ_params())
        return f"{kind} pattern of {objects}: {self.editor.pattern(kind, objects, params)}"

    def edit_pattern(self) -> str:
        patterns = sorted(c.id for c in self.editor.sketch.constraints.values() if c.type == "pattern")
        if not patterns:
            return "edit pattern skipped"
        cid = self.rng.choice(patterns)
        params = self.editor.pattern_params(cid)
        if params is None:
            return f"edit pattern {cid}: no params"
        if params["kind"] == "rectangular":
            params["direction1"]["quantity"] = self.rng.choice((1, 2, 3, 4))
        else:
            params["quantity"] = self.rng.choice((2, 3, 4, 6))
        params["suppressed"] = []
        params = self.suppress_some(params)
        return f"edit pattern {cid}: {self.editor.edit_pattern(cid, params)}"

    def scale(self) -> str:
        objects = self.subset(most=3)
        if not objects:
            return "scale skipped"
        ref = self.point_ref()
        factor = self.rng.choice((0.5, 0.8, 1.5, 2.0))
        return f"scale {objects} about {ref} by {factor}: {self.editor.scale(objects, ref, factor)}"

    def move_spec(self) -> MoveSpec:
        kind = self.rng.choice(MOVE_TYPES)
        copy = self.rng.random() < 0.4
        if kind == "translate":
            return MoveSpec(kind, dx=self.grid(-20, 20), dy=self.grid(-20, 20), copy=copy)
        if kind == "free":
            return MoveSpec(kind, dx=self.grid(-20, 20), dy=self.grid(-20, 20), angle=self.rng.choice((0.0, 0.5, -1.0)), copy=copy)
        if kind == "rotate":
            return MoveSpec(kind, angle=self.rng.choice((0.3, 1.0, -2.0, math.pi)), pivot_ref=self.rng.choice((None, self.point_ref())), copy=copy)
        if kind == "point_to_point":
            return MoveSpec(kind, from_ref=self.point_ref(), to_ref=self.point_ref(), copy=copy)
        return MoveSpec(kind, from_ref=self.point_ref(), position=self.point(), copy=copy)

    def move(self) -> str:
        objects = self.subset(most=3)
        if not objects:
            return "move skipped"
        spec = self.move_spec()
        return f"move {objects} {spec.move_type} copy={spec.copy}: {self.editor.move(objects, spec)}"

    def delete(self) -> str:
        sketch = self.editor.sketch
        pool = self.ids() + sorted(sketch.constraints) + sorted(sketch.dimensions)
        if not pool:
            return "delete skipped"
        picked = self.rng.sample(pool, self.rng.randint(1, min(2, len(pool))))
        self.editor.set_selection(picked)
        return f"delete {picked}: {self.editor.delete_selection()}"

    def undo(self) -> str:
        return f"undo: {type(self.session.do_undo()).__name__}"

    def redo(self) -> str:
        return f"redo: {type(self.session.do_redo()).__name__}"

    # -- a modify tool run as its dialog runs it ----------------------------------------------------------------
    def interrupt(self) -> str:
        """What the user does with the dialog open: an undo, a redo or a Delete of the tool's own objects."""
        roll = self.rng.random()
        if roll < 0.4:
            return self.undo()
        if roll < 0.6:
            return self.redo()
        if roll < 0.9 and self.editor.selection:
            picked = [i for i in self.editor.selection if i in self.editor.sketch.entities][:1]
            if picked:
                self.editor.set_selection(picked)
                return f"delete {picked}: {self.editor.delete_selection()}"
        return "nothing"

    def tool(self) -> str:
        from jjcad.plugins.sketch.mirror_tools import MirrorTool
        from jjcad.plugins.sketch.move_tools import MoveTool
        from jjcad.plugins.sketch.offset_tools import OffsetTool
        from jjcad.plugins.sketch.pattern_tools import CircularPatternTool, RectangularPatternTool
        from jjcad.plugins.sketch.scale_tools import ScaleTool

        editor = self.editor
        kind = self.rng.choice(("rectangular", "circular", "mirror", "scale", "move", "offset"))
        objects = self.subset(most=2)
        if not objects:
            return "tool skipped"
        editor.set_selection(objects)
        steps = [f"{kind} tool on {objects}"]
        if kind in ("rectangular", "circular"):
            tool = (RectangularPatternTool if kind == "rectangular" else CircularPatternTool)(self.session, editor)
            editor.set_tool(tool, f"sketch.pattern.{kind}")
            if kind == "rectangular":
                tool.set_direction(1, quantity=self.rng.choice((2, 3)), distance=self.rng.choice((10.0, 20.0)))
            else:
                tool.set_params(center=self.point_ref(), quantity=self.rng.choice((3, 4)))
            if self.rng.random() < 0.5:
                tool.set_suppressed(1 if kind == "circular" else [1, 0], True)
        elif kind == "mirror":
            tool = MirrorTool(self.session, editor)
            editor.set_tool(tool, "sketch.mirror")
            tool.line_id = self.pick("line")
            tool._update()
        elif kind == "scale":
            tool = ScaleTool(self.session, editor)
            editor.set_tool(tool, "sketch.scale")
            tool.point_ref = self.point_ref()
            steps.append(f"factor text: {tool.set_factor_text(self.text())!r}")
            steps.append(f"factor text: {tool.set_factor_text(self.rng.choice(('2', '0.5', '1.5')))!r}")
        elif kind == "move":
            tool = MoveTool(self.session, editor)
            editor.set_tool(tool, "sketch.move")
            tool.set_move_type(self.rng.choice(("free", "translate", "rotate")))
            tool.set_copy(self.rng.random() < 0.4)
            steps.append(f"dx text: {tool.set_text('dx', self.text())!r}")
            steps.append(f"dx text: {tool.set_text('dx', self.rng.choice(('5', '-10', '20')))!r}")
            steps.append(f"angle text: {tool.set_text('angle', self.rng.choice(('0', '30', 'd')))!r}")
        else:
            tool = OffsetTool(self.session, editor)
            editor.set_tool(tool, "sketch.offset")
            chain = self.pick("line", "circle", "arc")
            if chain is None:
                editor.escape()
                return "offset tool skipped"
            tool._pick(chain)
            tool.set_distance_text(self.text())
            steps.append("distance text typed")
            tool.set_distance_text(self.rng.choice(("2", "3", "5")))
        if self.rng.random() < 0.7:
            steps.append(f"while open: {self.interrupt()}")
        if editor.tool is tool and self.rng.random() < 0.8:
            made = tool.make(self.rng.choice(("3", "d", ""))) if kind == "offset" else tool.make()
            steps.append(f"OK: {made}")
        if editor.tool is tool:
            editor.escape()
            steps.append("Esc")
        return "; ".join(steps)

    OPERATIONS = (
        ("draw_line", 6), ("draw_circle", 5), ("draw_rectangle", 4), ("draw_arc", 3), ("dimension", 3), ("constrain", 2),
        ("trim", 4), ("extend", 3), ("break_", 3), ("fillet", 3), ("offset", 3), ("mirror", 3), ("pattern", 4),
        ("edit_pattern", 2), ("scale", 3), ("move", 4), ("delete", 4), ("undo", 5), ("redo", 3), ("tool", 6),
    )

    # -- the checks -----------------------------------------------------------------------------------------------
    def check(self, step: int, what: str) -> None:
        editor = self.editor
        problems = [f"working copy: {p}" for p in dangling(editor.sketch)]
        problems += [f"committed: {p}" for p in dangling(Sketch.from_params(self.feature.params))]
        if editor.report.status in ("failed", "degenerate"):
            problems.append(f"the working copy's solve is {editor.report.status}: {editor.report.message}")
        if problems:
            raise StepFailed(self.where(step, what) + "\n" + "\n".join(problems))

    def where(self, step: int, what: str) -> str:
        recent = "\n".join(f"  {line}" for line in self.log[-8:])
        return f"seed {self.seed}, step {step} ({what}); the last steps:\n{recent}"

    def run(self) -> None:
        names = [n for n, w in self.OPERATIONS for _ in range(w)]
        for step in range(1, STEPS + 1):
            name = self.rng.choice(names)
            try:
                did = getattr(self, name)()
            except SketchError as exc:  # an operation's plain refusal
                self.refusals += 1
                did = f"{name} refused: {exc}"
                if self.editor.tool is not None:
                    self.editor.escape()
            except Exception as exc:  # noqa: BLE001 - anything else is the fault this test looks for
                raise StepFailed(f"{self.where(step, name)}\n{type(exc).__name__}: {exc}\n{traceback.format_exc()}") from exc
            self.log.append(f"{step}: {did}")
            self.check(step, name)
        self.reload()

    def reload(self) -> None:
        path = fileformat.save(self.session.document, self.tmp_path / f"seed{self.seed}.jjcad")
        loaded = fileformat.load(path)
        again = next(f for f in loaded.features if f.name == self.feature.name)
        if again.params != self.feature.params:
            changed = sorted(k for k in set(again.params) | set(self.feature.params) if again.params.get(k) != self.feature.params.get(k))
            raise StepFailed(f"seed {self.seed}: the reloaded sketch's params differ in {changed}")
        before, after = solved_points(self.feature.params), solved_points(again.params)
        moved = [k for k in before if k not in after or math.dist(before[k], after[k]) > 1e-6]
        if moved or set(after) - set(before):
            raise StepFailed(f"seed {self.seed}: the reloaded sketch regenerates differently at {moved[:6]}")


@pytest.mark.usefixtures("sketch_registry")
def test_the_modify_tools_in_random_order_never_crash_dangle_or_degenerate_and_reload_the_same(tmp_path):
    start = time.perf_counter()
    summary = []
    for seed in SEEDS:
        sequence = Sequence(seed, tmp_path)
        sequence.run()
        sketch = sequence.editor.sketch
        summary.append(f"seed {seed}: {len(sketch.entities)} entities, {len(sketch.constraints)} constraints, {len(sketch.dimensions)} dimensions, {sequence.refusals} refusals")
    elapsed = time.perf_counter() - start
    line = f"modify tools in random order: {len(SEEDS)} seeds x {STEPS} steps in {elapsed:.2f} s (limit {LIMIT_S:.0f} s, {'runner' if RUNNER else 'local'} tier)"
    print(line)
    print("\n".join(summary))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert elapsed < LIMIT_S, line


# -- the census and the replay (the spike's command line) -------------------------------------------------------------


def _load_plugins() -> None:
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry

    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")


def census(first: int, last: int) -> None:
    import tempfile
    from collections import defaultdict

    groups: dict[str, list[str]] = defaultdict(list)
    for seed in range(first, last + 1):
        sequence = Sequence(seed, Path(tempfile.mkdtemp()))
        try:
            sequence.run()
            groups["passed"].append(str(seed))
        except StepFailed as exc:
            lines = str(exc).splitlines()
            problem = next((l.strip() for l in lines[1:] if l.strip() and not l.startswith("  ")), lines[-1])
            groups[problem[:160]].append(lines[0][:70])
    for problem, seeds in groups.items():
        print(f"[{len(seeds)}] {problem}")
        for s in seeds[:6]:
            print(f"      {s}")


def replay(seed: int, upto: int) -> None:
    import tempfile

    sequence = Sequence(seed, Path(tempfile.mkdtemp()))
    names = [n for n, w in sequence.OPERATIONS for _ in range(w)]
    for step in range(1, upto + 1):
        name = sequence.rng.choice(names)
        try:
            did = getattr(sequence, name)()
        except SketchError as exc:
            did = f"refused: {exc}"
        fresh = solve_sketch(Sketch.from_params(sequence.feature.params))
        print(f"{step}: {did} | working copy {sequence.editor.report.status} | committed, solved afresh {fresh.status} {fresh.message[:90] if fresh.status != 'ok' else ''}")


if __name__ == "__main__":
    import sys

    _load_plugins()
    if sys.argv[1:2] == ["--replay"]:
        replay(int(sys.argv[2]), int(sys.argv[3]))
    else:
        census(int(sys.argv[1]), int(sys.argv[2]))
