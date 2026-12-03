"""Item E14's spike (Phase 2.5, session PP37, 2026-11-26): the sketch's costs, measured on this PC before any change.

Run from the repo root inside the venv: ``python tools/spikes/sketch_costs.py <part> [...]``, parts:

  pattern   a 10 x 10 pattern of a four-line rectangle on a constrained seed: ``solve_sketch`` whole, its parts (the
            diagnosis before, the solve, the diagnosis after, the probe), and the seed's piece solved alone with the
            copies placed from it (the path E14's SPEC names: a copy has no freedom of its own)
  outline   a free outline (lines and semicircles end to end, nothing fixed) of 50 to 2,000 segments: one diagnosis's
            time against its equation count, to find the count above which a diagnosis passes its bound
  hold      an 8,000-segment fixed import held as constants and the dimension edit beside it, decision 445 (a) off and on
  typed-window  the same steps through the app's own main window, each timed to the end of its repaint (decision 349)
  typed     one typed step (``sketch.line`` through ``Session.execute``) at 50, 100, 200 and 400 lines, with its parts
            from a profile at 400 (decision 349)
  param     a parameter change on the n-segment chain (``SetParameterExpression``) at 50, 100, 200 and 400 (decision 350)
  import    a dimension edit beside an 8,000-segment import, and ``Document.check`` on it (decision 372)
  drag      a drag whose moves fail to solve, at 400 lines, with and without the second tries (decision 400)
  look      the window's look before a new constraint (decision 481) beside an 8,000-segment import and on a free
            2,000-segment outline, and the add itself, on this sha or one before the look (decision 514)
  structural  item E14b's root-cause step (decisions 516 and 524 (c)): the add, a delete, Toggle Driving, a Fix and a
            drag's end beside the 8,000-segment import and on the small sketch alone, each with the window's look where
            the window makes one, and a profile of the add
  unmet     item E14b (decision 524 (c)): a dimension's value edit that a 2,000-segment piece cannot meet
  routes    item E14b, the review's round 1 (S232): that value set from the box outside the sketch (the window's way;
            with ``--before`` at once on the calling thread, and Change Parameters, ``--profile`` for a profile of each),
            and the look on every Enter beside an 8,000-segment import, inside the sketch and outside it
  relocate  item E14b, note (h): a Move whose held solve fails past the bound at 2,000 segments (``relocate.settle``);
            since item E14d the after figures: that held solve (S244 (4) (b)), and a Rotate of it the window's way (the
            look and the run with the answer on the window's thread, the worker's own run), alone and beside an
            8,000-segment import; ``--before`` gives the held solve alone, as PP46 capped it

Each figure is the faster of two timings (decision 168), the slower printed beside it."""

from __future__ import annotations

import cProfile
import io
import os
import pstats
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from jjcad.core.sketch import Sketch  # noqa: E402
from jjcad.core.sketch.solve import build_backend, solve_sketch  # noqa: E402


def faster(fn, times: int = 2):
    out = []
    value = None
    for _ in range(times):
        t0 = time.perf_counter()
        value = fn()
        out.append(time.perf_counter() - t0)
    return min(out), max(out), value


def ms(x: float) -> str:
    return f"{x * 1000:.1f} ms"


def profile_top(fn, n: int = 18) -> str:
    prof = cProfile.Profile()
    prof.enable()
    fn()
    prof.disable()
    buf = io.StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("cumulative").print_stats(n)
    return buf.getvalue()


# -- the pattern -----------------------------------------------------------------------------------------------------


def constrained_rectangle_pattern(q1: int = 10, q2: int = 10) -> Sketch:
    from jjcad.core.sketch.pattern import default_params, pattern_entities
    from tests.unit.sketch.conftest import rectangle

    s = Sketch()
    a, b, _c, _d = rectangle(s, 0.0, 0.0, 10.0, 6.0)
    s.add_constraint("coincident", [f"{a.id}.start", "origin"])
    s.add_dimension("distance", [f"{a.id}.start", f"{a.id}.end"], 10.0)
    s.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 6.0)
    p = default_params("rectangular")
    p["distance_type"] = "spacing"
    p["direction1"].update(quantity=q1, distance=15.0)
    p["direction2"].update(quantity=q2, distance=10.0)
    import jjcad.core.sketch.pattern as pattern_module

    cap = pattern_module.MAX_COPIED_POINTS
    pattern_module.MAX_COPIED_POINTS = 10**9  # the spike measures past the cap too
    try:
        pattern_entities(s, "rectangular", [a.id, b.id, _c.id, _d.id], p)
    finally:
        pattern_module.MAX_COPIED_POINTS = cap
    return s


def seed_alone(s: Sketch) -> tuple[Sketch, list]:
    """The sketch without the pattern's copies, their joints and the pattern constraint: the seed's own system."""
    from jjcad.core.sketch.pattern import members

    out = Sketch.from_params(s.to_params())
    placed = []
    for constraint in [c for c in out.constraints.values() if c.type == "pattern"]:
        seeds, copies, _extras = members(constraint)
        gone = {c for _i, ids in copies for c in ids}
        for cid in [k for k, c in out.constraints.items() if any(out.entity_of(r) in gone for r in c.refs if r != "origin")]:
            del out.constraints[cid]
        for eid in gone:
            del out.entities[eid]
        placed.append((constraint, seeds, copies))
    return out, placed


def part_pattern() -> None:
    for q in (5, 10, 15, 20):
        s = constrained_rectangle_pattern(q, q)
        copies = q * q - 1
        best, slow, report = faster(lambda: solve_sketch(Sketch.from_params(s.to_params())))
        free = sum(1 for eid, ok in report.constrained.items() if not ok)
        print(
            f"{q} x {q} ({copies} copies, {len(s.entities)} lines): solve_sketch {ms(best)} (the slower {ms(slow)}); "
            f"status {report.status}, dof {report.dof}, redundant {len(report.redundant)}, probe {ms(report.probe_seconds)}, "
            f"probe complete {report.probe_complete}, {free} entities coloured free"
        )
        backend = build_backend(Sketch.from_params(s.to_params()))
        t0 = time.perf_counter()
        d0 = backend.diagnose()
        t_diag = time.perf_counter() - t0
        eqs = sum(len(t) for t in backend._tags.values()) + len(backend._internal_tags)  # noqa: SLF001
        print(f"   one diagnosis of the whole system: {ms(t_diag)}, dof {d0.dof}, {eqs} equations")
        alone, _placed = seed_alone(s)
        best2, slow2, report2 = faster(lambda: solve_sketch(Sketch.from_params(alone.to_params())))
        print(
            f"   the seed alone ({len(alone.entities)} lines): solve_sketch {ms(best2)} (the slower {ms(slow2)}), dof {report2.dof}, "
            f"constrained {all(report2.constrained.values())}"
        )


# -- the free outline ------------------------------------------------------------------------------------------------


def part_outline(sizes=(50, 100, 200, 400, 600, 800, 1000, 1200)) -> None:
    from tests.unit.sketch.test_pieces import outline

    for n in sizes:
        s = Sketch()
        outline(s, n, fixed=False)
        backend = build_backend(s)
        backend._realise_tangents()  # noqa: SLF001
        eqs = sum(len(t) for t in backend._tags.values()) + len(backend._internal_tags)  # noqa: SLF001
        params = sum(len(p) for p in backend._params.values())  # noqa: SLF001
        t0 = time.perf_counter()
        d = backend.diagnose()
        one = time.perf_counter() - t0
        line = f"free outline of {n} segments: {eqs} equations, {params} entity params; one diagnosis {ms(one)} (dof {d.dof})"
        if n <= 400:
            best, slow, report = faster(lambda: solve_sketch(Sketch.from_params(s.to_params())))
            line += f"; solve_sketch {ms(best)} (the slower {ms(slow)})"
        print(line, flush=True)


# -- a typed step ----------------------------------------------------------------------------------------------------


def headless_session():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    registry = Registry()
    PluginManager(registry).discover_builtin()
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    return session


def zigzag_step(session, k: int):
    x = 10.0 * k
    return session.execute("sketch.line", {"points": [{"at": [x, 0.0]}, {"at": [x + 10.0, 5.0 if k % 2 == 0 else -5.0]}]})


def part_typed() -> None:
    session = headless_session()
    k = 0
    for size in (50, 100, 200, 400):
        while k < size - 1:
            assert zigzag_step(session, k).ok
            k += 1
        times = []
        for _ in range(2):  # the step at this size, undone between
            t0 = time.perf_counter()
            assert zigzag_step(session, k).ok
            times.append(time.perf_counter() - t0)
            session.undo.undo()
        print(f"typed step (sketch.line) at {size} lines, no window: {ms(min(times))} (the slower {ms(max(times))})", flush=True)
    print(profile_top(lambda: zigzag_step(session, k), 25))


def window_session():
    """The app's own main window on this screen, a sketch on XY open in it (decision 349's "with the window")."""
    from PySide6.QtWidgets import QApplication

    from jjcad.ui.viewer import configure_surface_format

    configure_surface_format()
    app = QApplication.instance() or QApplication([])
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.ui.app import apply_theme
    from jjcad.ui.main_window import MainWindow

    registry.clear()
    PluginManager(registry).discover_builtin()
    apply_theme(app)
    session = Session(registry)
    window = MainWindow(session)
    window.show()
    settle(app, 1.0)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    settle(app, 1.0)
    return app, window, session


def settle(app, seconds: float = 0.0) -> None:
    """Every event the step queued handled (its repaints, its zero-delay timers), and ``seconds`` more."""
    end = time.perf_counter() + seconds
    while True:
        for _ in range(4):
            app.processEvents()
        if time.perf_counter() >= end:
            return
        time.sleep(0.01)


def part_typed_window() -> None:
    app, window, session = window_session()
    k = 0
    for size in (50, 100, 200, 400):
        while k < size - 1:
            assert zigzag_step(session, k).ok
            k += 1
        settle(app, 0.3)
        times = []
        for _ in range(2):  # the step at this size, undone between, each timed to the end of its repaint
            t0 = time.perf_counter()
            assert zigzag_step(session, k).ok
            settle(app)
            times.append(time.perf_counter() - t0)
            session.undo.undo()
            settle(app, 0.2)
        print(f"typed step (sketch.line) at {size} lines, with the window: {ms(min(times))} (the slower {ms(max(times))})", flush=True)
    print(profile_top(lambda: (zigzag_step(session, k), settle(app)), 30), flush=True)
    os._exit(0)  # the design is left unsaved: a close would ask, and the window is the spike's alone


# -- the hold of fixed geometry (decision 445 (a)) --------------------------------------------------------------------


def part_hold() -> None:
    """An 8,000-segment fixed, joined outline (``test_pieces.outline``) held as constants (the first ``diagnosis_work``
    holds it), then the dimension edit beside it and its full solve; each with ``solve.PLAN_CONSTANTS`` off (the Fix and
    joint equations made and cleared, the form before decision 445 (a)) and on, the faster of two."""
    from jjcad.core.sketch import solve as solve_module
    from tests.unit.sketch.test_pieces import outline

    def hold() -> tuple[float, int]:
        s = Sketch()
        outline(s, 8000)
        backend = build_backend(s)
        t0 = time.perf_counter()
        backend.diagnosis_work()
        return time.perf_counter() - t0, sum(len(t) for t in backend._tags.values())  # type: ignore[attr-defined]

    def edit() -> tuple[float, float]:
        s = Sketch()
        outline(s, 8000)
        line = s.add_line((0.0, 0.0), (10.0, 0.0))
        s.add_constraint("fix", [f"{line.id}.start"])
        s.add_constraint("horizontal", [line.id])
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d1")
        trial = Sketch.from_params(s.to_params())
        t0 = time.perf_counter()
        first = solve_sketch(trial)
        full = time.perf_counter() - t0
        trial.dimensions["d1"].value = 11.0
        t0 = time.perf_counter()
        solve_sketch(trial, previous=first)
        return full, time.perf_counter() - t0

    for planned in (False, True):
        solve_module.PLAN_CONSTANTS = planned
        holds = [hold() for _ in range(2)]
        edits = [edit() for _ in range(2)]
        print(f"PLAN_CONSTANTS {planned}: 8,000 segments held in {ms(min(h for h, _ in holds))} (the slower {ms(max(h for h, _ in holds))}), "
              f"{holds[0][1]} equations left; full solve {ms(min(f for f, _ in edits))}; the dimension edit beside it "
              f"{ms(min(e for _, e in edits))} (the slower {ms(max(e for _, e in edits))})", flush=True)
    solve_module.PLAN_CONSTANTS = True


def part_hold_beziers() -> None:
    """Mr. Hamilton's row 5 of session PP38: an 8,000-Bezier import (fixed quadratic B-splines joined end to end, as
    ``svg.py`` makes every Bezier) loaded and held as constants (``build_backend`` and the first ``diagnosis_work``), in
    three forms, the faster of two each: ``PLAN_CONSTANTS`` off (every equation made and cleared); on with a curve's own
    equations still made and cleared (decision 445 (a) as session PP38 left it: ``expect_constants`` a no-op); on."""
    import math

    from jjcad.core.sketch import solve as solve_module
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    def beziers(count: int) -> Sketch:
        s = Sketch()
        radius = count * 2.0 / (2 * math.pi)
        corners = [(radius * math.cos(2 * math.pi * i / count), radius * math.sin(2 * math.pi * i / count)) for i in range(count)]
        ids = []
        for i in range(count):
            a, b = corners[i], corners[(i + 1) % count]
            bulge = (1.02 * (a[0] + b[0]) / 2, 1.02 * (a[1] + b[1]) / 2)
            ids.append(s.add_bspline([a, bulge, b], [0.0, 1.0], [3, 3], 2).id)
        for i in range(count):
            s.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % count]}.start"], badge=False)
        for eid in ids:
            s.add_constraint("fix", [eid])
        return s

    def hold() -> tuple[float, int]:
        s = beziers(8000)
        t0 = time.perf_counter()
        backend = build_backend(s)
        backend.diagnosis_work()
        return time.perf_counter() - t0, len(backend._internal_tags) + sum(len(t) for t in backend._tags.values())  # type: ignore[attr-defined]

    real = PlaneGCSBackend.expect_constants
    for name, planned, own in (("off", False, True), ("on, own equations made and cleared", True, True), ("on", True, False)):
        solve_module.PLAN_CONSTANTS = planned
        PlaneGCSBackend.expect_constants = real if not own else (lambda self, constraints: None)  # type: ignore[method-assign]
        times = [hold() for _ in range(2)]
        print(f"PLAN_CONSTANTS {name}: 8,000 Beziers loaded and held in {ms(min(t for t, _ in times))} (the slower "
              f"{ms(max(t for t, _ in times))}), {times[0][1]} equations left", flush=True)
    PlaneGCSBackend.expect_constants = real  # type: ignore[method-assign]
    solve_module.PLAN_CONSTANTS = True


# -- the window's look before an add (decision 481) ------------------------------------------------------------------


def part_look() -> None:
    """Mr. Hamilton's row 5 of session PP41 (S219 (2), decision 514): what the window's thread spends on a new
    constraint with the look decision 481 put before it (``SketchEditor.probe``, made as ``judging.run_judged`` makes
    it: a deep copy of the working copy, the add's own run up to where it would be judged, the piece's load and, past
    the bound, its two cuts), and on a sha before the look (``0dc9ef8``), where the add ran alone. Two cases, each the
    faster of two timings, each on a fresh session: Horizontal on a free line beside an 8,000-segment import (below the
    bound: the look finds no trial and the add runs at once), and Horizontal on a line of a free 2,000-segment outline
    (past the bound: the look, then the add with the worker's answer taken, the answer made first and not timed;
    before the look the add ran at once, judged by a report that leaves the piece's freedoms out)."""
    import copy

    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from tests.unit.sketch.test_pieces import outline

    command = "sketch.constraint.horizontal_vertical"

    def beside_import(s: Sketch) -> str:
        outline(s, 8000)
        return s.add_line((0.0, 0.0), (10.0, 3.0)).id

    def free_outline(s: Sketch) -> str:
        return outline(s, 2000, fixed=False)[0]

    def once(build) -> dict[str, float]:
        session = headless_session()
        editor = session.active_sketch
        line = build(editor.sketch)
        editor.commit("Edit sketch")
        params = {"refs": [line]}
        out: dict[str, float] = {}
        if hasattr(editor, "probe"):  # the look (decision 481), timed as the window makes it
            t0 = time.perf_counter()
            copy.deepcopy(editor.sketch)
            out["deep copy"] = time.perf_counter() - t0
            spec = session.registry.command(command)
            values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
            t0 = time.perf_counter()
            trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
            out["look"] = time.perf_counter() - t0
            if trial is not None:
                from jjcad.core.sketch.judgement import judge

                editor.judged = (trial.params, judge(trial.params))  # the worker's answer, not the window's time
        t0 = time.perf_counter()
        result = session.execute(command, params)
        out["add"] = time.perf_counter() - t0
        editor.judged = None
        assert result.ok or result.error is not None
        out["ok"] = float(result.ok)
        return out

    for name, build in (("beside an 8,000-segment import (below the bound)", beside_import), ("on a free 2,000-segment outline (past the bound)", free_outline)):
        runs = [once(build) for _ in range(2)]
        parts = ", ".join(f"{part} {ms(min(r[part] for r in runs))} (the slower {ms(max(r[part] for r in runs))})" for part in runs[0] if part != "ok")
        total = [sum(v for k, v in r.items() if k in ("look", "add")) for r in runs]
        print(f"Horizontal {name}: {parts}; the window's thread {ms(min(total))} (the slower {ms(max(total))}); added: {bool(runs[0]['ok'])}", flush=True)


# -- the structural edits beside a large import (item E14b) ----------------------------------------------------------

# The five edits E14b's SPEC names, each through ``Session.execute`` as a typed step makes it; the three the window
# looks before (decision 481) take the look first, made as ``judging.run_judged`` makes it.
STRUCTURAL = (
    ("the add (Horizontal)", "sketch.constraint.horizontal_vertical", lambda ids: {"refs": [ids["free"]]}, True),
    ("a delete", "edit.delete", lambda ids: {"items": [ids["spare"]]}, False),
    ("Toggle Driving", "sketch.toggle_driven", lambda ids: {"dimension": "d1"}, True),
    ("a Fix", "sketch.constraint.fix", lambda ids: {"refs": [f"{ids['free']}.end"]}, True),
    ("a drag's end", "sketch.drag", lambda ids: {"item": f"{ids['free']}.end", "start": [10.0, 3.0], "path": [[11.0, 4.0], [12.0, 5.0]]}, False),
)


def small_sketch(s: Sketch) -> dict[str, str]:
    """The touched piece: a free line, a fixed level line with a driving dimension d1, a spare free line to delete."""
    free = s.add_line((0.0, 0.0), (10.0, 3.0))
    held = s.add_line((20.0, 0.0), (30.0, 0.0))
    s.add_constraint("fix", [f"{held.id}.start"])
    s.add_constraint("horizontal", [held.id])
    s.add_dimension("distance", [f"{held.id}.start", f"{held.id}.end"], 10.0, dimension_id="d1")
    spare = s.add_line((40.0, 0.0), (50.0, 5.0))
    return {"free": free.id, "held": held.id, "spare": spare.id}


def structural_once(beside: bool, command: str, params_of, looked: bool) -> dict[str, float]:
    import copy

    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from tests.unit.sketch.test_pieces import outline

    session = headless_session()
    editor = session.active_sketch
    if beside:
        outline(editor.sketch, 8000)
    ids = small_sketch(editor.sketch)
    assert editor.commit("Edit sketch").ok
    params = params_of(ids)
    out: dict[str, float] = {}
    if looked:
        spec = session.registry.command(command)
        values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
        t0 = time.perf_counter()
        copy.deepcopy(editor.sketch)
        trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
        out["look"] = time.perf_counter() - t0
        assert trial is None, "below the bound the look finds no trial"
    t0 = time.perf_counter()
    result = session.execute(command, params)
    out["edit"] = time.perf_counter() - t0
    assert result.ok, (command, result.error)
    return out


def part_structural() -> None:
    from jjcad.core.sketch import solve as solve_module

    loads = {"n": 0, "entities": 0}
    real = solve_module._load

    def counted(backend, sketch, entities, constraints, dimensions):
        entities = list(entities)
        loads["n"] += 1
        loads["entities"] += len(entities)
        return real(backend, sketch, entities, constraints, dimensions)

    for beside in (True, False):
        where = "beside the 8,000-segment import" if beside else "on the small sketch alone"
        for name, command, params_of, looked in STRUCTURAL:
            runs = []
            for _ in range(2):
                solve_module._load = counted
                loads.update(n=0, entities=0)
                try:
                    runs.append((structural_once(beside, command, params_of, looked), dict(loads)))
                finally:
                    solve_module._load = real
            total = [sum(r.values()) for r, _l in runs]
            parts = ", ".join(f"{part} {ms(min(r[part] for r, _l in runs))}" for part in runs[0][0])
            print(f"{name} {where}: the window's thread {ms(min(total))} (the slower {ms(max(total))}; {parts}); "
                  f"piece loads in the setup and the edit {runs[0][1]['n']}, {runs[0][1]['entities']:,} entities loaded", flush=True)

    from jjcad.core.execute import ExecuteContext  # noqa: F401  (the profile below runs the add alone)
    from tests.unit.sketch.test_pieces import outline

    session = headless_session()
    editor = session.active_sketch
    outline(editor.sketch, 8000)
    ids = small_sketch(editor.sketch)
    assert editor.commit("Edit sketch").ok
    print(profile_top(lambda: session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids["free"]]}), 40), flush=True)


def part_unmet() -> None:
    """Decision 524 (c): a dimension's value edit that a 2,000-segment piece cannot meet, timed on the calling thread (the
    window's, today): a free 2,000-segment outline, one segment's two ends fixed and a driving dimension between them
    at their distance, then set to a value the fixes cannot meet."""
    import math

    from tests.unit.sketch.test_pieces import outline

    def once() -> tuple[float, bool, str]:
        session = headless_session()
        editor = session.active_sketch
        ids = outline(editor.sketch, 2000, fixed=False)
        s = editor.sketch
        line = ids[0]
        s.add_constraint("fix", [f"{line}.start"])
        s.add_constraint("fix", [f"{line}.end"])
        length = math.dist(s.point(f"{line}.start"), s.point(f"{line}.end"))
        s.add_dimension("distance", [f"{line}.start", f"{line}.end"], length, dimension_id="d1", driven=True)
        assert editor.commit("Edit sketch").ok
        s = editor.sketch
        s.dimensions["d1"].driven = False
        editor.commit("Edit sketch")
        t0 = time.perf_counter()
        result = session.execute("sketch.dimension.set", {"dimension": "d1", "value": str(round(length + 1.0, 3))})
        return time.perf_counter() - t0, result.ok, (result.error.message if result.error is not None else editor.message)

    if "--before" in sys.argv:  # the typed way, judged at once on the calling thread (about 4 minutes a timing)
        runs = [once() for _ in range(2)]
        print(f"a value a 2,000-segment piece cannot meet, typed: the calling thread {ms(min(r[0] for r in runs))} (the slower "
              f"{ms(max(r[0] for r in runs))}); done: {runs[0][1]}; said: {runs[0][2][:160]}", flush=True)
    # the window's way since item E14b: the look, then the run with the worker's answer taken (the answer made once here,
    # untimed: it is the worker's time, not the window's)
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch.judgement import judge

    session = headless_session()
    editor = session.active_sketch
    ids = outline(editor.sketch, 2000, fixed=False)
    s = editor.sketch
    s.add_constraint("fix", [f"{ids[0]}.start"])
    s.add_constraint("fix", [f"{ids[0]}.end"])
    length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
    s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1", driven=True)
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions["d1"].driven = False
    editor.commit("Edit sketch")
    params = {"dimension": "d1", "value": str(round(length + 1.0, 3))}
    spec = session.registry.command("sketch.dimension.set")
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    looks, trial = [], None
    for _ in range(2):
        t0 = time.perf_counter()
        trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
        looks.append(time.perf_counter() - t0)
    assert trial is not None and trial.kind == "value", trial
    t0 = time.perf_counter()
    answer = judge(trial.params)
    worker = time.perf_counter() - t0
    taken = []
    for _ in range(2):
        editor.judged = (trial.params, answer)
        t0 = time.perf_counter()
        result = session.execute("sketch.dimension.set", params)
        taken.append(time.perf_counter() - t0)
        editor.judged = None
    print(f"a value a 2,000-segment piece cannot meet, the window's way: the look {ms(min(looks))} (the slower {ms(max(looks))}), "
          f"the run with the answer {ms(min(taken))} (the slower {ms(max(taken))}); the window's thread {ms(min(looks) + min(taken))}; "
          f"the worker's judge {ms(worker)} (one timing), its answer {answer['status']} {answer['conflicting']}; done: {result.ok}; "
          f"said: {(result.error.message if result.error is not None else editor.message)[:160]}", flush=True)


def unmet_session(finished: bool = False):
    """``part_unmet``'s case on a fresh session: the free 2,000-segment outline, its first line's two ends fixed and a
    driving dimension d1 between them at their distance; with ``finished`` the sketch is finished. The session, the
    sketch's name and a value the fixes cannot meet."""
    import math

    from tests.unit.sketch.test_pieces import outline

    session = headless_session()
    editor = session.active_sketch
    ids = outline(editor.sketch, 2000, fixed=False)
    s = editor.sketch
    s.add_constraint("fix", [f"{ids[0]}.start"])
    s.add_constraint("fix", [f"{ids[0]}.end"])
    length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
    s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1", driven=True)
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions["d1"].driven = False
    editor.commit("Edit sketch")
    if finished:
        assert session.execute("sketch.finish", {}).ok
    return session, editor.name, str(round(length + 1.0, 3))


def part_routes() -> None:
    """Item E14b, the review's round 1 (S232): the routes to a dimension's value beside the value box inside an open
    sketch, each the faster of two timings.

    The value box over a shown dimension outside its sketch (blocker 1; ``sketch.dimension.set`` naming a finished
    sketch): the window's way since session PP45, the editor made for the edit and lent to the command, its look, then
    the run with the worker's answer taken (the answer made once here, untimed: the worker's time). With ``--before``
    the same set at once on the calling thread, as the window made it before (about 4 minutes a timing), and Change
    Parameters (``parameters.set`` on the dimension's row, the regeneration's own solve), which is still the calling
    thread's: its figure and profile go to the planner chat. Then the look on every Enter beside an 8,000-segment
    import (note (j)): a dimensioned line's value set inside the open sketch and outside it."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch.editor import SketchEditor
    from jjcad.core.sketch.judgement import judge
    from tests.unit.sketch.test_pieces import outline

    def values_of(session, params):
        spec = session.registry.command("sketch.dimension.set")
        return spec, with_defaults(dict(params), spec.params if spec.params is not None else empty())

    if "--before" in sys.argv:
        for label, command, params_of in (
            ("the value box outside the sketch, at once", "sketch.dimension.set", lambda name, value: {"sketch": name, "dimension": "d1", "value": value}),
            ("Change Parameters on the dimension's row", "parameters.set", lambda name, value: {"name": "d1", "expression": value}),
        ):
            runs = []
            for _ in range(2):
                session, name, value = unmet_session(finished=True)
                t0 = time.perf_counter()
                result = session.execute(command, params_of(name, value))
                runs.append((time.perf_counter() - t0, result))
            said = runs[0][1].error.message if runs[0][1].error is not None else ""
            print(f"a value a 2,000-segment piece cannot meet, {label}: the calling thread {ms(min(r[0] for r in runs))} (the slower "
                  f"{ms(max(r[0] for r in runs))}); done: {runs[0][1].ok}; said: {said[:160]}", flush=True)
            if "--profile" in sys.argv:
                session, name, value = unmet_session(finished=True)
                print(profile_top(lambda: session.execute(command, params_of(name, value)), 40), flush=True)

    # the window's way on a finished sketch: the editor made for the edit and lent, its look, the run with the answer
    session, name, value = unmet_session(finished=True)
    feature = next(f for f in session.document.features if f.name == name)
    params = {"sketch": name, "dimension": "d1", "value": value}
    spec, values = values_of(session, params)
    looks, taken, answer, worker, result = [], [], None, 0.0, None
    for _ in range(2):
        t0 = time.perf_counter()
        lent = session.sketch_on_loan = SketchEditor(session, feature)
        trial = lent.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
        looks.append(time.perf_counter() - t0)
        assert trial is not None and trial.kind == "value", trial
        if answer is None:
            t0 = time.perf_counter()
            answer = judge(trial.params)
            worker = time.perf_counter() - t0
        lent.judged = (trial.params, answer)
        t0 = time.perf_counter()
        result = session.execute("sketch.dimension.set", params)
        taken.append(time.perf_counter() - t0)
        lent.judged, session.sketch_on_loan = None, None
        lent.leave()
    print(f"a value a 2,000-segment piece cannot meet, the value box outside the sketch, the window's way: the editor made and its look "
          f"{ms(min(looks))} (the slower {ms(max(looks))}), the run with the answer {ms(min(taken))} (the slower {ms(max(taken))}); the window's "
          f"thread {ms(min(looks) + min(taken))}; the worker's judge {ms(worker)} (one timing), its answer {answer['status']} {answer['conflicting']}; "
          f"done: {result.ok}; said: {(result.error.message if result.error is not None else '')[:160]}", flush=True)

    # note (j): the look on every Enter beside an 8,000-segment import, below the bound (no trial: the set runs at once)
    def beside_import(finished: bool):
        session = headless_session()
        editor = session.active_sketch
        outline(editor.sketch, 8000)
        line = editor.sketch.add_line((0.0, 0.0), (10.0, 3.0)).id
        editor.commit("Edit sketch")
        made = session.execute("sketch.dimension", {"type": "distance", "refs": [f"{line}.start", f"{line}.end"]})
        assert made.ok, made.error
        if finished:
            assert session.execute("sketch.finish", {}).ok
        return session, editor.name, made.value["dimension"]

    for label, finished in (("inside the open sketch", False), ("outside the sketch", True)):
        figures = []
        for _ in range(2):
            session, name, dimension = beside_import(finished)
            params = {"dimension": dimension, "value": "12"} if not finished else {"sketch": name, "dimension": dimension, "value": "12"}
            spec, values = values_of(session, params)
            t0 = time.perf_counter()
            if finished:
                feature = next(f for f in session.document.features if f.name == name)
                editor = session.sketch_on_loan = SketchEditor(session, feature)
            else:
                editor = session.active_sketch
            trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
            look = time.perf_counter() - t0
            assert trial is None, trial
            t0 = time.perf_counter()
            result = session.execute("sketch.dimension.set", params)  # outside: on the editor still on loan, as the window runs it
            figures.append((look, time.perf_counter() - t0))
            session.sketch_on_loan = None
            if finished:
                editor.leave()
            assert result.ok, result.error
        print(f"a dimension's value beside an 8,000-segment import, {label}: the look {ms(min(f[0] for f in figures))} (the slower "
              f"{ms(max(f[0] for f in figures))}), the set {ms(min(f[1] for f in figures))} (the slower {ms(max(f[1] for f in figures))}); the window's "
              f"thread {ms(min(f[0] for f in figures) + min(f[1] for f in figures))}", flush=True)


def part_relocate() -> None:
    """Item E14b, the review's note (h) (S232; S230 (5) (c)), and item E14d (decision 534; S244): ``relocate.settle``'s
    held solve past the bound at 2,000 segments, a free outline with its first arc fixed, its first line (joined to that
    arc) moved 5 mm and held. Before E14d (S244) it ran more than 600 s, every sample in PlaneGCS's DogLeg on a system it
    cannot meet. After: the same held solve, then a Rotate of that line 20 degrees about its start the window's way: the
    look (the trial made) and the run with the worker's answer on the window's thread, the worker's own run of the
    relocation (``judgement.judge``), alone and beside an 8,000-segment fixed import. Each figure the faster of two."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch import relocate
    from jjcad.core.sketch.judgement import judge
    from tests.unit.sketch.test_pieces import outline

    runs = []
    for _ in range(2):
        sketch = Sketch()
        ids = outline(sketch, 2000, fixed=False)
        sketch.add_constraint("fix", [ids[1]])
        assert solve_sketch(sketch).ok
        line = sketch.entities[ids[0]]
        line.start, line.end = (line.start[0] + 5.0, line.start[1] + 5.0), (line.end[0] + 5.0, line.end[1] + 5.0)
        t0 = time.perf_counter()
        settled = relocate.settle(sketch, [ids[0]])
        runs.append((time.perf_counter() - t0, settled))
        print(f"  one timing {ms(runs[-1][0])}", flush=True)
    print(f"a Move whose held solve met a joint it cannot keep past the bound, 2,000 segments (relocate.settle): {ms(min(r[0] for r in runs))} "
          f"(the slower {ms(max(r[0] for r in runs))}); {runs[0][1].status}, dropped {runs[0][1].dropped}, rounds {runs[0][1].rounds}", flush=True)
    if "--before" in sys.argv:
        return

    def made(beside: bool):
        session = headless_session()
        editor = session.active_sketch
        if beside:
            outline(editor.sketch, 8000)  # the fixed import
        ids = outline(editor.sketch, 2000, fixed=False)
        editor.sketch.add_constraint("fix", [ids[1]])
        assert editor.commit("Edit sketch").ok
        return session, ids[0]

    for label, beside in (("alone", False), ("beside an 8,000-segment import", True)):
        looks, workers, taken = [], [], []
        result = None
        for _ in range(2):
            session, line = made(beside)
            editor = session.active_sketch
            params = {"items": [line], "type": "rotate", "angle": 0.3490658503988659, "pivot": f"{line}.start"}
            spec = session.registry.command("sketch.move")
            values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
            t0 = time.perf_counter()
            trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
            looks.append(time.perf_counter() - t0)
            assert trial is not None and trial.kind == "relocate", trial
            t0 = time.perf_counter()
            answer = judge(trial.params)
            workers.append(time.perf_counter() - t0)
            editor.judged = (trial.params, answer)
            t0 = time.perf_counter()
            result = session.execute("sketch.move", params)
            taken.append(time.perf_counter() - t0)
            editor.judged = None
            print(f"  one timing ({label}): the look {ms(looks[-1])}, the worker {ms(workers[-1])}, the run with the answer {ms(taken[-1])}", flush=True)
        print(f"a Rotate of L1 off the fixed arc, 2,000 segments, {label}, the window's way: the look {ms(min(looks))} (the slower {ms(max(looks))}), "
              f"the run with the answer {ms(min(taken))} (the slower {ms(max(taken))}); the window's thread {ms(min(looks) + min(taken))}; the worker's "
              f"own run {ms(min(workers))} (the slower {ms(max(workers))}); done: {result.ok}; said: {(result.value or {}).get('message', '')[:140] if result.ok else result.error.message[:140]}", flush=True)


# -- a parameter change ----------------------------------------------------------------------------------------------


def part_param() -> None:
    from jjcad.core.commands import SetParameterExpression
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from tests.unit.sketch.test_dimensions import chain_document

    registry = Registry()
    PluginManager(registry).discover_builtin()
    for n in (50, 100, 200, 400):
        doc, undo = chain_document(registry, n)
        times = []
        for attempt in range(2):
            t0 = time.perf_counter()
            undo.push(SetParameterExpression(doc, "seg", "10.1"))
            times.append(time.perf_counter() - t0)
            undo.undo()
        print(f"parameter change on the {n}-segment chain: {ms(min(times))} (the slower {ms(max(times))})", flush=True)
        if n == 400:
            print(profile_top(lambda: undo.push(SetParameterExpression(doc, "seg", "10.2")), 22))


# -- the 8,000-segment import ----------------------------------------------------------------------------------------


def part_import() -> None:
    from tests.unit.sketch.test_pieces import outline

    s = Sketch()
    outline(s, 8000)
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [f"{line.id}.start"])
    s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d1")
    best, slow, first = faster(lambda: solve_sketch(Sketch.from_params(s.to_params())))
    print(f"8,000-segment import plus a dimensioned line: the full solve {ms(best)} (the slower {ms(slow)}), {first.status}, dof {first.dof}", flush=True)
    assert solve_sketch(s).ok
    params = s.to_params()

    def edit(keep: bool):
        trial = Sketch.from_params(params)
        trial.dimensions["d1"].value = 11.0
        return solve_sketch(trial, previous=first, keep_sides=keep)

    for keep in (False, True):
        best, slow, report = faster(lambda: edit(keep))
        print(f"   the dimension edit (value-only path, keep_sides {keep}): {ms(best)} (the slower {ms(slow)}), {report.status}", flush=True)
    print(profile_top(lambda: edit(True), 22))


def part_check() -> None:
    from jjcad.core.commands import AddFeature, UndoStack
    from jjcad.core.document import Document
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from tests.unit.sketch.test_pieces import outline

    registry = Registry()
    PluginManager(registry).discover_builtin()
    s = Sketch()
    outline(s, 8000)
    doc = Document()
    undo = UndoStack()
    undo.push(AddFeature(doc, registry.feature_type("Sketch")("Sketch1", s.to_params())))
    best, slow, problems = faster(lambda: doc.check())
    print(f"Document.check on an 8,000-segment import: {ms(best)} (the slower {ms(slow)}), {len(problems)} problems", flush=True)
    from jjcad.core.sketch.check import problems as sketch_problems

    best, slow, _found = faster(lambda: sketch_problems(doc.sketches["Sketch1"].sketch))
    print(f"   Sketch.check alone: {ms(best)} (the slower {ms(slow)})", flush=True)


# -- the drag --------------------------------------------------------------------------------------------------------


def part_drag() -> None:
    from jjcad.core.sketch import drag as drag_module
    from jjcad.solver import planegcs_backend

    s = Sketch()
    x, prev = 0.0, None
    for i in range(400):
        line = s.add_line((x, 0.0), (x + 10.0, 0.0))
        if prev is None:
            s.add_constraint("fix", [f"{line.id}.start"])
        else:
            s.add_constraint("coincident", [f"{prev.id}.end", f"{line.id}.start"], badge=False)
        s.add_constraint("horizontal", [line.id])
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0)
        prev, x = line, x + 10.0
    assert solve_sketch(s).fully_constrained
    tries = planegcs_backend.SECOND_TRIES
    for label, second in (("with the second tries", tries), ("without them", ())):
        planegcs_backend.SECOND_TRIES = second
        try:
            frames = []
            for _ in range(2):
                drag = drag_module.DragSession(s, "L200.end", s.point("L200.end"))
                t = []
                for k in range(10):  # the point is held by its dimension and its chain: every pinned move fails
                    t0 = time.perf_counter()
                    drag.move_to((2000.0 + k, 30.0 + k))
                    t.append(time.perf_counter() - t0)
                frames.append(min(t))
                assert drag.fallbacks == 10 and drag.last_status == "ok", (drag.fallbacks, drag.last_status)
            print(
                f"drag of a held point at 400 lines, {label}: a frame {ms(min(frames))} (the slower {ms(max(frames))}), "
                f"every move's pinned solve failed and the plain solve took it back",
                flush=True,
            )
            best, slow, report = faster(lambda: solve_sketch(Sketch.from_params(s.to_params())))
            print(f"   the release's full solve {ms(best)} (the slower {ms(slow)})", flush=True)
        finally:
            planegcs_backend.SECOND_TRIES = tries


def part_parameters() -> None:
    """Item E14e (decision 541 (b)): Change Parameters on a value a free 2,000-segment piece cannot meet, the window's
    way: the command run with the pieces given (the look, which stops where the regeneration would solve the piece), the
    piece's trial cut, the worker's judge (one timing, the worker's own time), then the run with its answer given. The
    window's thread is the look, the cut and the run, each the faster of two; with ``--profile`` each under the profiler.
    Then a value the piece can meet (the outline free, no Fix on the line's ends), the same way. Before: session PP45's
    249,702.0 ms on the calling thread (S234 (2); ``routes --before``)."""
    import math

    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given
    from tests.unit.sketch.test_pieces import outline

    def met_session():
        session = headless_session()
        editor = session.active_sketch
        ids = outline(editor.sketch, 2000, fixed=False)
        s = editor.sketch
        length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
        s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1", driven=True)
        assert editor.commit("Edit sketch").ok
        editor.sketch.dimensions["d1"].driven = False
        editor.commit("Edit sketch")
        assert session.execute("sketch.finish", {}).ok
        return session, editor.name, str(round(length + 0.01, 3))

    for label, make in (("a value a 2,000-segment piece cannot meet", lambda: unmet_session(finished=True)), ("a value it can meet", met_session)):
        if "--met" in sys.argv and make is not met_session:
            continue
        session, name, value = make()
        params = {"name": "d1", "expression": value}
        given = GivenPieces()

        def look():
            given.wanted = []
            with pieces_given(session.document, given):
                return session.execute("parameters.set", params)

        look_best, look_slow, first = faster(look)
        assert not first.ok and len(given.wanted) == 1, (first, given.wanted)
        wanted = given.wanted[0]
        cut_best, cut_slow, trial = faster(lambda: judgement.wanted_trial(wanted, "d1", "d1 was not changed"))
        t0 = time.perf_counter()
        answer = judgement.judge(trial.params)
        worker = time.perf_counter() - t0
        given.answers[wanted.key] = answer
        if answer["status"] == "ok":  # a value set stands: the second timing is its own fresh session's
            runs = []
            for fresh in (session, None):
                if fresh is None:
                    session, name, value = make()
                given.wanted = []
                t0 = time.perf_counter()
                with pieces_given(session.document, given):
                    result = session.execute("parameters.set", params)
                runs.append(time.perf_counter() - t0)
            run_best, run_slow = min(runs), max(runs)
        else:
            run_best, run_slow, result = faster(look)
        assert not given.wanted, "the run asked for the piece again"
        said = result.error.message if result.error is not None else ""
        print(f"{label}, Change Parameters the window's way: the look {ms(look_best)} (the slower {ms(look_slow)}), the trial's cut {ms(cut_best)} "
              f"(the slower {ms(cut_slow)}), the run with the answer {ms(run_best)} (the slower {ms(run_slow)}); the window's thread "
              f"{ms(look_best + cut_best + run_best)}; the worker's judge {ms(worker)} (one timing), its answer {answer['status']} "
              f"{answer['conflicting']}; done: {result.ok}; said: {said[:200]}", flush=True)
        if "--profile" in sys.argv and answer["status"] != "ok":
            print(profile_top(look, 30), flush=True)
        if answer["status"] == "ok":  # what is left on the calling thread once the value is set: the next regeneration
            # with nothing given (a Redo, another command's rebuild, the file's next open: S260 (5) (a)), the piece solved
            # from the stored geometry, which is the old one; each the faster of two, its profile with --profile
            best, slow, _ = faster(session.document.regenerate)
            print(f"   the next regeneration with nothing given (the piece solved from the stored geometry): {ms(best)} (the slower {ms(slow)})", flush=True)
            if "--profile" in sys.argv:
                print(profile_top(session.document.regenerate, 25), flush=True)


def part_stale_long() -> None:
    """S260 (5) (a) and (b), Mr. Hamilton's FLAG on item E14e's check: the next regeneration with nothing given after a
    value is set on the long line joined at the 2,000-segment outline's first point (step 17's design with the long
    line's length dimensioned): the stored geometry is the old one, so the piece is solved again on the calling thread,
    item E10's guard stepping it as the worker did (1,045.3 s there). Run under ``tools/time_limit.py`` with decision
    539's 10-minute cap: past it the figure is a lower bound, with the profile of the part that ran."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "data"))
    from make_free_outline import sketch_of

    from jjcad.core.document import Document
    from jjcad.plugins.sketch.feature import SketchFeature

    document = Document()
    sketch, line = sketch_of(2000)
    start, end = sketch.entities[line].start, sketch.entities[line].end
    length = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
    sketch.add_dimension("distance", [f"{line}.start", f"{line}.end"], length, dimension_id="d1")
    sketch.plane = {"kind": "origin", "name": "XY"}
    feature = SketchFeature("Sketch1", sketch.to_params())
    document.features.append(feature)
    t0 = time.perf_counter()
    document.regenerate()
    print(f"the design built from its stored geometry: {ms(time.perf_counter() - t0)}", flush=True)
    feature.set_model_parameter("d1", value=length + 0.01, expr=repr(length + 0.01))
    print("the long line's d1 a hundredth longer, the stored geometry the old one: the next regeneration with nothing given ...", flush=True)
    t0 = time.perf_counter()
    document.regenerate()
    print(f"   {ms(time.perf_counter() - t0)} (one timing)", flush=True)


PARTS = {
    "pattern": part_pattern,
    "outline": part_outline,
    "typed": part_typed,
    "typed-window": part_typed_window,
    "hold": part_hold,
    "hold-beziers": part_hold_beziers,
    "param": part_param,
    "import": part_import,
    "check": part_check,
    "drag": part_drag,
    "look": part_look,
    "structural": part_structural,
    "unmet": part_unmet,
    "routes": part_routes,
    "relocate": part_relocate,
    "parameters": part_parameters,
    "stale-long": part_stale_long,
}

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if not a.startswith("--")] or list(PARTS):  # a switch (--before, --profile) is its part's to read
        print(f"== {name} ==", flush=True)
        PARTS[name]()
