"""Phase 2.5 item E28, its last part, with no window: a large drawing into the sketch being edited and File > Open's one by
their jobs, and what keeps the design quick once it holds a large sketch. Each short way is proved equal to the long one
it stands for: the edit taken as a worker made it, the solve that lets each piece's solver go, the picks that ask the
curves near the pointer alone, the members not read again while their lists stand."""

from __future__ import annotations

import dataclasses
import gc
import math
import random
import threading
import weakref
from pathlib import Path

import pytest

from jjcad.core import collecting, state
from jjcad.core.document import Document as Design
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.core.sketch import carry, hittest, insert_job, shown, solve
from jjcad.core.sketch.hittest import Nearby, nearest_point, pick, pick_kinds
from jjcad.core.sketch.imported import Similarity, place
from jjcad.core.sketch.model import Arc, BSpline, Circle, EllipseArc, Line, Point, Sketch, SketchError
from jjcad.core.sketch.passes import recording
from jjcad.core.sketch.solve import ProvenPieces, solve_sketch
from jjcad.core.sketch.svg import read_svg
from jjcad.plugins.sketch import insert_worker
from jjcad.plugins.sketch.feature import SketchFeature
from tests.unit.sketch.test_import_work_counted import glyph_text
from tests.unit.sketch.test_insert_job import built, session, text_file  # noqa: F401 - the fixture by its name
from tests.unit.sketch.test_large_drawing_shown import mixed, segments

LINE = {"points": [{"at": [0, -100]}, {"at": [50, -100]}]}


def edited(session, path: Path | None = None) -> None:  # noqa: F811 - the session given, not the fixture
    assert session.execute("sketch.create", {"plane": "XY"}).ok and session.execute("sketch.line", LINE).ok


def by_worker(session, params: dict):  # noqa: F811
    job = insert_worker.start(session, "sketch.insert_svg", params)
    assert job.wait(300) and job.state == "done", job.snapshot()
    insert_worker.keep(session, job.outcome)
    return job


def test_an_insert_into_the_open_sketch_by_its_worker_is_the_edit_the_command_makes(session, tmp_path, monkeypatch):  # noqa: F811
    """The job is given the open sketch as it stands and the typed command takes the edit as made: the same sketch, the
    same build, one undo step, with nothing solved and nothing built in this process, at the edit, its undo or its redo."""
    monkeypatch.setattr(shown, "LARGE_SKETCH", 1_000)
    path = text_file(tmp_path, 60)
    params = {"file": str(path), "x": 5.0, "angle": 30.0}
    alone = Session(global_registry)
    edited(alone)
    own = alone.execute("sketch.insert_svg", params)
    assert own.ok, own.error

    edited(session)
    small = session.active_sketch.feature.params
    by_worker(session, params)
    solves: list[int] = []
    real = solve.solve_sketch
    monkeypatch.setattr("jjcad.core.sketch.editor.solve_sketch", lambda *a, **k: solves.append(1) or real(*a, **k))
    monkeypatch.setattr("jjcad.plugins.sketch.feature.solve_sketch", lambda *a, **k: solves.append(1) or real(*a, **k))
    with recording() as passes:
        made = session.execute("sketch.insert_svg", params)
    assert made.ok and made.value == own.value, made.error
    assert not solves and not passes.get("edges"), f"{len(solves)} solve(s), {passes.get('edges')} edges built here"
    editor, other = session.active_sketch, alone.active_sketch
    assert editor.sketch.to_params() == other.sketch.to_params() and editor.feature.params == other.feature.params
    assert editor.message == other.message and editor.selection == other.selection == []
    assert (editor.report.status, editor.report.dof, editor.report.constrained) == (other.report.status, other.report.dof, other.report.constrained)
    assert built(session.document.sketches["Sketch1"]) == built(alone.document.sketches["Sketch1"])
    assert session.undo.labels() == alone.undo.labels()
    assert session.execute("edit.undo", {}).ok
    assert editor.feature.params == small and len(editor.sketch.entities) == 1
    solves.clear()
    with recording() as passes:
        assert session.execute("edit.redo", {}).ok
    assert editor.sketch.to_params() == other.sketch.to_params()
    assert not solves and not passes.get("edges"), "the insert done again was solved or built again"


def test_a_large_open_sketch_is_given_to_its_job_in_parts_off_the_callers_thread(session, tmp_path, monkeypatch):  # noqa: F811
    """Read off at OK and sent in the job's start message, a sketch of 279,649 curves stood the window 2.5 s and 0.9 s more. The
    call takes its members' names alone; each is read on the job's thread, a part at a time, into the file the worker opens."""
    monkeypatch.setattr(carry, "PART", 2)
    edited(session)
    for y in (-110, -120, -130):
        assert session.execute("sketch.line", {"points": [{"at": [0, y]}, {"at": [50, y]}]}).ok
    working, read_on, given = session.active_sketch.sketch, [], []
    params, line, real = working.to_params(), Line.to_dict, carry.write_params
    monkeypatch.setattr(Line, "to_dict", lambda self: read_on.append(threading.current_thread()) or line(self))

    def written(parts, path, step):
        real(parts, path, step)
        given.append(carry.read_params(path))

    monkeypatch.setattr(carry, "write_params", written)
    job = insert_worker.start(session, "sketch.insert_svg", {"file": str(text_file(tmp_path, 2))})
    (planned,) = job.params["sketches"]
    assert job.wait(300) and job.state == "done", job.snapshot()
    assert isinstance(planned["into"], str) and given == [params]
    assert len(read_on) == 4 and {thread.name for thread in read_on} == {f"job-{job.id}"}


def test_the_open_sketchs_job_gives_no_number_the_sketch_has_given_before(session, tmp_path):  # noqa: F811
    """A line drawn and undone took its number: the kept params no longer say so, the working copy does, and it is the one the
    job is given. The insert by the worker names its curves as the command does."""
    params, made = {"file": str(text_file(tmp_path, 2))}, []
    for one in (session, Session(global_registry)):
        edited(one)
        assert one.execute("sketch.line", {"points": [{"at": [0, -120]}, {"at": [50, -120]}]}).ok and one.execute("edit.undo", {}).ok
        if one is session:
            by_worker(one, params)
        assert one.execute("sketch.insert_svg", params).ok
        made.append(one.active_sketch.feature.params)
    assert made[0] == made[1] and "L2" not in {e["id"] for e in made[0]["entities"]}


def test_an_open_sketch_changed_since_its_job_began_takes_nothing_of_it(session, tmp_path):  # noqa: F811
    """What the job made is of the sketch as it stood: a line drawn since, and the command does the work on the sketch
    as it now is, the line kept."""
    path = text_file(tmp_path, 10)
    edited(session)
    by_worker(session, {"file": str(path)})
    assert session.execute("sketch.line", {"points": [{"at": [0, -120]}, {"at": [50, -120]}]}).ok
    assert insert_worker.take(session, "sketch.insert_svg", {"file": str(path)}) is None
    made = session.execute("sketch.insert_svg", {"file": str(path)})
    assert made.ok and {"L1", "L2"} <= session.active_sketch.sketch.entities.keys()


def test_a_drawing_the_open_sketch_cannot_solve_with_is_refused_by_the_job_in_the_solves_words(tmp_path, monkeypatch):
    path = text_file(tmp_path, 2)
    params = {
        "reader": "svg",
        "file": str(path),
        "values": {},
        "label": "Insert SVG",
        "out_dir": str(tmp_path),
        "sketches": [{"name": "Sketch1", "into": str(tmp_path / "open.pickle"), "plane": {}, "frame": []}],
    }
    carry.write_params(carry.params_in_parts(Sketch()), tmp_path / "open.pickle")
    real = insert_job.solve_sketch

    def failed(sketch, **kwargs):
        report = real(sketch, **kwargs)
        report.status, report.message = "failed", "These constraints cannot hold together"
        return report

    monkeypatch.setattr(insert_job, "solve_sketch", failed)
    with pytest.raises(Exception, match="These constraints cannot hold together") as caught:
        insert_job.run(params, lambda *_a: None)
    assert caught.value.code == "sketch.refused"


def test_the_insert_jobs_progress_only_rises_and_names_each_stage(tmp_path):
    path = text_file(tmp_path, 40)
    frame = insert_job.frame_of(insert_job.SketchPlane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
    sketches = [{"name": "Sketch1", "plane": {"kind": "origin", "name": "XY"}, "frame": frame, "options": {}, "layers": None}]
    told: list[tuple[float | None, str]] = []
    insert_job.run(
        {"reader": "svg", "file": str(path), "values": {}, "label": "Insert SVG", "out_dir": str(tmp_path), "sketches": sketches},
        lambda part, words: told.append((part, words)),
    )
    stages = list(dict.fromkeys(words for _part, words in told))
    assert stages == [
        "reading page.svg",
        "placing page.svg",
        "solving Sketch1",
        "drawing Sketch1",
        "splitting Sketch1 into profiles",
        "building Sketch1's profiles",
        "handing Sketch1 over",
    ]
    parts = [part for part, words in told if words not in ("reading page.svg", "placing page.svg")]
    assert parts == sorted(parts) and parts[0] == 0.0 and parts[-1] == 1.0


def test_a_file_opened_by_its_job_is_the_sketch_the_file_draws(session, tmp_path):  # noqa: F811
    """File > Open's job: the drawing where its own origin puts it, in its own unit, the sketch built."""
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 1  # inches
    doc.modelspace().add_line((1, 1), (3, 1))
    doc.modelspace().add_circle((5, 5), 2)
    path = tmp_path / "plate.dxf"
    doc.saveas(path)
    job = insert_worker.start_open(session, "dxf", str(path), "mm")
    assert job.wait(300) and job.state == "done", job.snapshot()
    (feature,), prepared = job.outcome.features, job.outcome
    sketch = Sketch.from_params(feature.params)
    assert prepared.display_unit == "in" and prepared.entities == 2 and prepared.message == "Inserted 2 entities from plate.dxf."
    assert sketch.entities["L1"].start == pytest.approx((25.4, 25.4)) and sketch.entities["C1"].radius == pytest.approx(50.8)
    assert built(feature._built)[0], "the feature holds its build"
    page = tmp_path / "page.svg"
    page.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 100 50"><path d="M10 20 L30 20"/></svg>', encoding="utf-8"
    )
    job = insert_worker.start_open(session, "svg", str(page), "in")
    assert job.wait(300) and job.state == "done", job.snapshot()
    assert Sketch.from_params(job.outcome.features[0].params).entities["L1"].start == pytest.approx((10.0, -20.0)), "an SVG's own origin, its top left corner"
    assert feature._built.shown is not None, "and the arrays it is drawn by"


def test_a_file_with_nothing_to_draw_opens_nothing_and_says_so(session, tmp_path):  # noqa: F811
    path = tmp_path / "words.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm"><text>no</text></svg>', encoding="utf-8")
    job = insert_worker.start_open(session, "svg", str(path), "mm")
    assert job.wait(300) and job.state == "done", job.snapshot()
    assert job.outcome.features == []
    assert job.outcome.message == "words.svg has no geometry a sketch can hold. Skipped 1 text in words.svg: only sketch geometry is inserted."


# -- the solve of many pieces --------------------------------------------------------------------------------------------
def many_pieces() -> Sketch:
    """120 pieces of each kind a drawing brings, some free and some held, one that a dimension moves."""
    sketch = Sketch()
    for n in range(30):
        x = 40.0 * n
        a, b = sketch.add_line((x, 0.0), (x + 10.0, 1.0)), sketch.add_line((x + 10.0, 1.0), (x + 12.0, 9.0))
        sketch.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"])
        sketch.add_constraint("horizontal", [a.id])
        sketch.add_circle((x, 40.0), 5.0)
        arc = sketch.add_arc((x, 60.0), 6.0, 0.2, 2.0)
        sketch.add_constraint("fix", [arc.id])
        sketch.add_bspline([(x, 80.0), (x + 5.0, 90.0), (x + 9.0, 80.0)], [0.0, 1.0], [3, 3], 2)
    return sketch


def test_a_solve_of_more_than_a_hundred_pieces_lets_each_solver_go_and_one_of_a_hundred_keeps_them(monkeypatch):
    for pieces, let_go in ((100, 0), (101, 101)):
        sketch, gone = Sketch(), []
        for n in range(pieces):
            sketch.add_line((20.0 * n, 0.0), (20.0 * n + 10.0, 0.0))
        real = solve._Read
        with monkeypatch.context() as patch:
            patch.setattr(solve, "_Read", type("Counted", (real,), {"__init__": lambda self, *a: gone.append(1) or real.__init__(self, *a)}))
            assert solve_sketch(sketch).status == "ok"
        assert len(gone) == let_go, f"{pieces} pieces"


def test_a_solve_that_lets_each_pieces_solver_go_is_the_solve_that_keeps_them(monkeypatch):
    """The same report and the same geometry to the last bit, and no more than a few solvers alive at once, where the
    other way keeps one for each piece to the end and after it."""
    from jjcad.solver import planegcs_backend

    alive: weakref.WeakSet = weakref.WeakSet()
    most = [0]
    real = planegcs_backend.planegcs.Sketch

    class Watched(real):
        def __init__(self) -> None:
            super().__init__()
            alive.add(self)
            most[0] = max(most[0], len(alive))

    monkeypatch.setattr(planegcs_backend.planegcs, "Sketch", Watched)
    answers = {}
    for name, past in (("kept", 10**9), ("let go", 100)):
        monkeypatch.setattr(solve, "LET_GO_PAST", past)
        gc.collect()
        most[0] = 0
        sketch = many_pieces()
        with collecting.held_off():
            report = solve_sketch(sketch, proven=ProvenPieces())
            answers[name] = (sketch.to_params(), report.status, report.dof, report.constrained, report.piece_dof, report.piece_marks, most[0], len(alive))
    assert answers["kept"][:6] == answers["let go"][:6]
    assert answers["kept"][6] == 120 and answers["kept"][7] == 120
    assert answers["let go"][6] <= 2 and answers["let go"][7] == 0, f"{answers['let go'][6]} solvers alive at once, {answers['let go'][7]} after the solve"


# -- the picks -----------------------------------------------------------------------------------------------------------
def scattered(seed: int) -> Sketch:
    rng = random.Random(seed)
    sketch = Sketch()
    for _n in range(60):
        x, y, r = rng.uniform(-80, 80), rng.uniform(-50, 50), rng.uniform(0.5, 25)
        kind = rng.randrange(6)
        if kind == 0:
            sketch._add(Line(id=sketch.new_id("line"), start=(x, y), end=(x + rng.uniform(-40, 40), y + rng.uniform(-40, 40))))
        elif kind == 1:
            sketch._add(Circle(id=sketch.new_id("circle"), center=(x, y), radius=r))
        elif kind == 2:
            sketch._add(Arc(id=sketch.new_id("arc"), center=(x, y), radius=r, start_angle=rng.uniform(0, 6), end_angle=rng.uniform(0, 6)))
        elif kind == 3:
            poles = [(x + rng.uniform(-20, 20), y + rng.uniform(-20, 20)) for _k in range(4)]
            sketch._add(BSpline(id=sketch.new_id("bspline"), poles=poles, knots=[0.0, 1.0], mults=[4, 4], degree=3))
        elif kind == 4:
            sketch._add(
                EllipseArc(id=sketch.new_id("ellipse_arc"), center=(x, y), major=r + 5, minor=r / 2, angle=rng.uniform(0, 3), start_param=0.3, end_param=2.5)
            )
        else:
            sketch._add(Point(id=sketch.new_id("point"), at=(x, y)))
    return sketch


@pytest.mark.parametrize("view", ["square on", "turned", "foreshortened", "far from the origin"])
def test_a_pick_among_the_curves_near_the_pointer_is_the_pick_among_them_all(view):
    """Every place of a grid over the canvas, in views square on, turned, foreshortened and zoomed a long way from the
    sketch's origin, the projection rounded to whole pixels as the window's is."""
    axes = {
        "square on": (4.0, 0.0, 0.0, -4.0, 400, 225),
        "turned": (3.0, 2.0, 2.0, -3.0, 400, 225),
        "foreshortened": (4.0, 0.3, 0.2, -0.4, 400, 225),
        "far from the origin": (300.0, 0.0, 0.0, -300.0, 15_000, -9_000),
    }
    ax, bx, ay, by, ox, oy = axes[view]

    def project(x: float, y: float) -> tuple[float, float]:
        return (float(round(ox + ax * x + ay * y)), float(round(oy + bx * x + by * y)))

    found = 0
    for seed in range(4):
        sketch = scattered(seed)
        near = Nearby(sketch)
        for px in range(0, 800, 23):
            for py in range(0, 450, 23):
                at = (float(px), float(py))
                whole = (pick(sketch, at, project), nearest_point(sketch, at, project), pick_kinds(sketch, at, project, ("line", "arc", "curve")))
                quick = (
                    pick(sketch, at, project, near=near),
                    nearest_point(sketch, at, project, near=near),
                    pick_kinds(sketch, at, project, ("line", "arc", "curve"), near=near),
                )
                assert quick == whole, f"seed {seed}, pixel {at}: {quick} near, {whole} among all"
                found += whole[0] is not None
    assert found > (200 if view != "far from the origin" else 10), f"only {found} places had anything under them"


@pytest.mark.parametrize("middle_px", [(400.0, 225.0), (250_000.0, -90_000.0)], ids=["the sketch's origin near", "its origin far off the canvas"])
def test_a_pick_in_a_large_sketch_measures_the_few_curves_near_it(tmp_path, monkeypatch, middle_px):
    """Wherever the view stands: the scale is read off whole pixels near the sketch's origin, a hundredth out, so in a
    view far from it the pointer's place is sought again from where the last reading put it."""
    text, pieces = glyph_text(100)
    path = tmp_path / "near.svg"
    path.write_text(text, encoding="utf-8")
    sketch = Sketch()
    place(sketch, read_svg(str(path)), Similarity())
    asked: list[str] = []
    real = hittest._curve_distance
    monkeypatch.setattr(hittest, "_curve_distance", lambda p, entity, project: asked.append(entity.id) or real(p, entity, project))
    line = next(e for e in sketch.entities.values() if e.type == "line")
    middle = ((line.start[0] + line.end[0]) / 2, (line.start[1] + line.end[1]) / 2)
    # the line's middle stands at ``middle_px`` from the origin's own place on the screen, at 20 pixels a millimetre or more
    scale = max(20.0, math.hypot(*middle_px) / math.hypot(*middle)) if middle_px[0] > 1000 else 20.0

    def project(x: float, y: float) -> tuple[float, float]:
        return (float(round(scale * x)), float(round(-scale * y)))

    at = (round(scale * middle[0]), round(-scale * middle[1]))
    assert pick(sketch, (float(at[0]), float(at[1])), project, 2.0, near=Nearby(sketch)) == line.id
    assert len(asked) < 40, f"{len(asked)} of {pieces} curves measured"


@pytest.mark.parametrize("by_place", [False, True])
def test_a_point_is_picked_at_the_tolerance_itself_and_not_past_it(by_place):
    """A line's end exactly six pixels from the pointer is taken, at seven it is not: among every curve and among those
    near the pointer alike."""
    sketch = Sketch()
    sketch.add_line((100.0, 0.0), (150.0, 0.0))
    near = Nearby(sketch) if by_place else None
    for away, found in ((6.0, "L1.start"), (7.0, None)):
        assert nearest_point(sketch, (100.0 - away, 0.0), lambda x, y: (x, -y), 6.0, near=near) == found


# -- the members' readings ------------------------------------------------------------------------------------------------
class Feature:
    def __init__(self, name: str, params: dict) -> None:
        self.name, self.params = name, params

    def serialize(self) -> dict:
        return {"type": "Sketch", "name": self.name, "suppressed": False, "params": dict(self.params)}


class Document:
    def __init__(self, *features) -> None:
        self.features, self.parameters, self.bodies = list(features), {}, {}


def members(count: int, at: float = 0.0) -> dict:
    return {
        "plane": {"origin": "XY"},
        "entities": [{"id": f"L{n}", "type": "line", "start": [float(n), at], "end": [n + 1.0, at]} for n in range(count)],
        "constraints": [{"id": f"K{n}", "type": "horizontal", "refs": [f"L{n}"]} for n in range(0, count, 2)],
        "dimensions": [],
    }


SMALL = 5  # the members of ``members(3)``: three lines, and a constraint on the first and the third


def plain_changes(before: dict, after: dict) -> tuple[list[str], list[str], list[str]]:
    return (
        sorted(after.keys() - before.keys()),
        sorted(before.keys() - after.keys()),
        sorted(k for k in after.keys() & before.keys() if after[k] != before[k]),
    )


def test_a_large_sketchs_members_are_read_once_while_its_lists_stand_and_every_change_is_told(monkeypatch):
    """What changed between two states, told from the readings kept and from whole ones, is the same for every step an
    edit can make of a large sketch: added whole, another feature changed beside it, one member of it changed, its order,
    its name, a small one beside it, gone; and the sketch is read again only where a list of it is another."""
    monkeypatch.setattr(state, "LARGE_TABLES", 100)
    first, other = Feature("Sketch1", members(200)), Feature("Sketch2", members(3))  # each state is read twice: as a transaction reads it, and whole
    moved = {**first.params, "entities": [{**e, "end": [99.0, 99.0]} if e["id"] == "L7" else e for e in first.params["entities"]]}
    turned = {**moved, "constraints": list(reversed(moved["constraints"]))}
    grown = {**moved, "entities": [*moved["entities"], {"id": "L900", "type": "line"}]}
    steps = [
        ("nothing", Document(), 0),
        ("the large sketch added", Document(first), 300),
        ("a small one beside it", Document(first, other), 0),
    ]
    taken = []
    for name, document, reads in steps:
        with recording() as passes:
            taken.append((name, state.read_keys(document), state.entity_keys(document)))
        assert sum(passes.get("entity_keys_read", [])) - 2 * SMALL * (other in document.features) == reads, f"{name}: {passes}"
    changes = [
        ("one member moved", moved, 300),
        ("the same members in another order", turned, 300),
        ("the step before it again", moved, 0),
        ("a line more", grown, 301),
        ("without it", moved, 300),  # its reading is no longer one of the two kept
        ("the line again", grown, 0),  # told by what was worked out the other way
        ("without it again", moved, 0),
    ]
    for name, change, reads in changes:
        first.params = change
        with recording() as passes:
            taken.append((name, state.read_keys(Document(first, other)), state.entity_keys(Document(first, other))))
        assert sum(passes.get("entity_keys_read", [])) - 2 * SMALL == reads, f"{name}: {passes}"
    other.name = "Sketch1/B"  # a small one whose members' keys begin as the large one's do
    taken.append(("the small one named under it", state.read_keys(Document(first, other)), state.entity_keys(Document(first, other))))
    first.params = members(4)  # under a large sketch's members now: its lines from the fifth on are gone
    taken.append(("cut down to a small one", state.read_keys(Document(first, other)), state.entity_keys(Document(first, other))))
    first.params = moved
    taken.append(("the large one again", state.read_keys(Document(first, other)), state.entity_keys(Document(first, other))))
    first.name = "Page"
    taken.append(("renamed", state.read_keys(Document(first, other)), state.entity_keys(Document(first, other))))
    taken.append(("gone", state.read_keys(Document(other)), state.entity_keys(Document(other))))
    for (was, before, plain_before), (now, after, plain_after) in zip(taken, taken[1:]):
        assert state.changed_ids(before, after) == plain_changes(plain_before, plain_after), f"{was} to {now}"
    told = {now: state.changed_ids(before, after) for (_w, before, _b), (now, after, _a) in zip(taken, taken[1:])}
    assert told["one member moved"] == ([], [], ["Sketch1/L7", "feature:Sketch1"])
    assert told["the same members in another order"] == ([], [], ["feature:Sketch1"])
    assert len(told["the large sketch added"][0]) == 301
    assert told["a line more"] == told["the line again"] == (["Sketch1/L900"], [], ["feature:Sketch1"])
    assert told["without it"] == told["without it again"] == ([], ["Sketch1/L900"], ["feature:Sketch1"])
    assert len(told["cut down to a small one"][1]) == len(told["the large one again"][0]) == 300 - 6
    assert told["cut down to a small one"][2] == told["the large one again"][2] == ["feature:Sketch1"]


def test_what_an_insert_changes_of_a_large_open_sketch_is_told_before_its_command_and_kept_for_its_undo(session, tmp_path, monkeypatch):  # noqa: F811
    """An insert into a sketch of 139,817 curves stood the window 0.9 s as it was taken in, half of it to tell the members
    it changed one by one. The job tells them, the open sketch's own reading made there too where no command has made one;
    the command, its undo and its redo compare none, and the ids told are those a whole look tells."""
    monkeypatch.setattr(state, "LARGE_TABLES", 20)
    params = {"file": str(text_file(tmp_path, 3))}
    edited(session)
    assert session.execute("sketch.insert_svg", params).ok
    state._readings.clear()  # as a design just opened: no command has read its sketch
    keys = [state.entity_keys(session.document)]
    by_worker(session, {**params, "x": 40.0})
    with recording() as passes:
        made = session.execute("sketch.insert_svg", {**params, "x": 40.0})
        keys.append(state.entity_keys(session.document))
        assert made.ok and session.execute("edit.undo", {}).ok and session.execute("edit.redo", {}).ok
    assert not passes.get("members_compared") and not passes.get("entity_keys_read", [])[1:], passes
    assert (list(made.changed.added), list(made.changed.removed), list(made.changed.modified)) == plain_changes(*keys)
    assert len(made.changed.added) > 100
    # an insert made after an undo: its own undo puts back the lists held as it was made, whose reading is not the last one
    assert session.execute("sketch.line", {"points": [{"at": [0, -150]}, {"at": [50, -150]}]}).ok and session.execute("edit.undo", {}).ok
    by_worker(session, {**params, "x": 80.0})
    assert session.execute("sketch.insert_svg", {**params, "x": 80.0}).ok and session.execute("edit.undo", {}).ok
    with recording() as passes:
        state.read_keys(session.document)
    assert not passes.get("entity_keys_read"), "the undone insert's sketch is read again, member by member"


def test_every_large_sketch_of_a_design_is_told_and_one_that_grows_from_a_small_one(monkeypatch):
    """Two large sketches, one of them as it was; both changed at once; and a small one grown large, a member of it changed and
    another gone: each told as a whole look tells it, the last by its few members with one pass over the large one's."""
    monkeypatch.setattr(state, "LARGE_TABLES", 100)
    one, two = Feature("Sketch1", members(200)), Feature("Sketch2", members(200))
    changed = lambda params, at: {**params, "entities": [{**e, "end": [at, at]} if e["id"] == "L7" else e for e in params["entities"]]}  # noqa: E731
    looks = [(state.read_keys(Document(one, two)), state.entity_keys(Document(one, two)))]
    grown = members(200)
    grown["entities"][1] = {**grown["entities"][1], "end": [50.0, 50.0]}
    del grown["entities"][2]
    for first, second in ((None, changed(two.params, 9.0)), (changed(one.params, 5.0), changed(two.params, 6.0)), (members(4), None), (grown, None)):
        one.params, two.params = first or one.params, second or two.params
        looks.append((state.read_keys(Document(one, two)), state.entity_keys(Document(one, two))))
    told = []
    with recording() as passes:
        for (before, plain_before), (after, plain_after) in zip(looks, looks[1:]):
            told.append(state.changed_ids(before, after))
            assert told[-1] == plain_changes(plain_before, plain_after)
    assert told[0][2] == ["Sketch2/L7", "feature:Sketch2"] and told[1][2] == ["Sketch1/L7", "Sketch2/L7", "feature:Sketch1", "feature:Sketch2"]
    assert told[3][1] == ["Sketch1/L2"] and told[3][2] == ["Sketch1/L1", "feature:Sketch1"]
    assert passes["members_compared"] == [600, 600, 600, 300, 299]


def test_a_small_open_sketchs_insert_by_its_job_is_read_as_the_editors_own_commit(session, tmp_path, monkeypatch):  # noqa: F811
    """A file large on the disk that draws little: the edit its worker made is solved again here as this editor's own commit
    is, from the last report, which keeps a count of freedoms the person asked for."""
    edited(session)
    editor, params, given = session.active_sketch, {"file": str(text_file(tmp_path, 2))}, []
    by_worker(session, params)
    last, real = editor.report, editor._solved
    monkeypatch.setattr(editor, "_solved", lambda sketch, **kw: given.append(kw.get("previous")) or real(sketch, **kw))
    assert session.execute("sketch.insert_svg", params).ok
    assert len(given) == 1 and given[0] is last


def test_a_box_clicked_is_shown_after_an_undo_and_a_redo_and_builds_nothing(session, tmp_path, monkeypatch):  # noqa: F811
    """Show Points and Show Profile are what is shown of a build, not what it is made from. Unticked after a large insert, then the
    insert undone and done again: the sketch shows what its own options say, open and finished. (Before, the build came
    back as the box had left it, under a palette that said otherwise; and the next command solved and built it again.)"""
    monkeypatch.setattr(shown, "LARGE_SKETCH", 20)
    edited(session)
    params = {"file": str(text_file(tmp_path, 3))}
    by_worker(session, params)
    assert session.execute("sketch.insert_svg", params).ok
    editor, fills, real = session.active_sketch, [], shown.kernel.fill_arrays
    result = lambda: session.document.sketches["Sketch1"]  # noqa: E731
    monkeypatch.setattr(shown.kernel, "fill_arrays", lambda *a, **k: fills.append(1) or real(*a, **k))

    def shows() -> list[tuple[bool, bool]]:
        return [(a.free is not None or a.fixed is not None, bool(a.fill)) for a in (editor.arrays(), shown.of_result(result()))]

    assert shows() == [(True, True)] * 2
    with recording() as passes:
        for option in ("show_points", "show_profile"):
            assert session.execute("sketch.option", {"option": option, "value": False}).ok
        assert shows() == [(False, False)] * 2
        assert session.execute("edit.undo", {}).ok and session.execute("edit.redo", {}).ok
        assert editor.sketch.options["show_points"] is result().sketch.options["show_points"] is True
        assert shows() == [(True, True)] * 2, "the palette says the boxes are ticked, and the points or the fills are not shown"
        for value in (False, True, False, True):
            assert session.execute("sketch.option", {"option": "show_profile", "value": value}).ok and shows() == [(True, value)] * 2
        dots = editor.arrays().free
        for value in (False, True):
            assert session.execute("sketch.option", {"option": "show_points", "value": value}).ok and shows() == [(value, True)] * 2
        assert dots is not None and editor.arrays().free is dots, "the dots were made again for the box's clicks"
        assert session.execute("sketch.option", {"option": "show_profile", "value": False}).ok
        built_before = result()
        assert session.execute("solid.box", {}).ok or session.execute("sketch.finish", {}).ok and session.execute("solid.box", {}).ok
    assert result() is built_before and not passes.get("edges"), "a box clicked had the next command build the sketch again"
    assert len(fills) <= 1, f"the fills were made {len(fills)} times for the box's clicks"


def test_a_chain_of_large_edits_keeps_two_readings_and_not_every_one(monkeypatch):
    """What changed is kept with the later reading, which holds the earlier: that one lets go the one before it."""
    monkeypatch.setattr(state, "LARGE_TABLES", 100)
    feature, readings = Feature("Sketch1", members(200)), []
    for n in range(4):
        feature.params = members(200, at=float(n))
        readings.append(state.read_keys(Document(feature)))
        if n:
            assert len(state.changed_ids(readings[-2], readings[-1])[2]) == 201
    assert [len(keys.large["Sketch1"].apart) for keys in readings] == [0, 0, 0, 1]


def test_a_sketch_of_five_thousand_is_a_large_one_to_every_part(monkeypatch):
    """One figure: from 5,000 curves a worker inserts a drawing, arrays show a sketch and its members are read once."""
    assert insert_worker.WORKER_FROM == shown.LARGE_SKETCH == state.LARGE_TABLES == 5_000
    monkeypatch.setattr(state, "LARGE_TABLES", 300)
    assert list(state.read_keys(Document(Feature("Sketch1", members(200)))).large) == ["Sketch1"], "300 members: at the figure"
    monkeypatch.setattr(state, "LARGE_TABLES", 301)
    assert not state.read_keys(Document(Feature("Sketch1", members(200)))).large


def test_a_large_sketch_that_comes_or_goes_whole_is_told_without_a_look_at_each_member(monkeypatch):
    monkeypatch.setattr(state, "LARGE_TABLES", 100)

    class Unread(dict):
        def keys(self):
            raise AssertionError("every member was gone through")

        __iter__ = items = keys

    none, held = state.read_keys(Document()), state.read_keys(Document(Feature("Sketch1", members(200))))
    held.large["Sketch1"] = held.large["Sketch1"]._replace(found=Unread())
    added, removed, modified = state.changed_ids(none, held)
    assert len(added) == 301 and not removed and not modified and added == sorted(added)
    assert state.changed_ids(held, none) == ([], added, [])


def test_members_read_beforehand_are_not_read_by_the_command_that_adds_them(monkeypatch):
    monkeypatch.setattr(state, "LARGE_TABLES", 100)
    feature = Feature("Sketch1", members(200))
    state.prepare(feature)
    with recording() as passes:
        keys = state.read_keys(Document(feature))
    assert not passes.get("entity_keys_read") and len(keys.large["Sketch1"].found) == 300


# -- a large sketch open ----------------------------------------------------------------------------------------------------
SEVEN = 7  # what ``mixed`` holds: a rectangle, a fixed circle, a construction line, a point


def opened(session, monkeypatch, large: int) -> tuple:  # noqa: F811
    """``mixed`` finished in a design and then opened, a sketch of ``large`` curves or more taken for a large one; the
    editor, and how many solves and how many sets of arrays the opening made."""
    document = Design()
    document.add_feature(SketchFeature("Sketch1", mixed().to_params()))
    document.regenerate()
    session.set_document(document)
    monkeypatch.setattr(shown, "LARGE_SKETCH", large)
    solves: list[int] = []
    real = solve.solve_sketch
    monkeypatch.setattr("jjcad.core.sketch.editor.solve_sketch", lambda *a, **k: solves.append(1) or real(*a, **k))
    assert session.execute("sketch.edit", {"sketch": "Sketch1"}).ok
    return session.active_sketch, len(solves)


def test_a_large_sketch_opened_is_read_from_its_build_and_a_smaller_one_solved(session, monkeypatch):  # noqa: F811
    editor, solves = opened(session, monkeypatch, SEVEN)
    assert solves == 0 and editor.report == session.document.sketches["Sketch1"].report
    assert editor.report is not session.document.sketches["Sketch1"].report, "the editor's words would be the build's"
    editor, solves = opened(session, monkeypatch, SEVEN + 1)
    assert solves == 1 and editor.arrays() is None and editor.nearby() is None


def test_a_large_open_sketch_is_shown_by_its_builds_arrays_and_by_its_own_only_where_it_shows_otherwise(session, monkeypatch):  # noqa: F811
    """The build's arrays, made once; with Show Construction Geometries off, arrays of the sketch's own without the
    construction line; with an open report that colours a curve otherwise, its own too; none while a drag moves the
    sketch, and none before the design has the edit."""
    editor, _solves = opened(session, monkeypatch, SEVEN)
    result = session.document.sketches["Sketch1"]
    made: list[dict] = []
    real = shown.arrays_of
    monkeypatch.setattr(shown, "arrays_of", lambda *a, **k: made.append(k) or real(*a, **k))
    arrays = editor.arrays()
    assert arrays is not None and arrays is result.shown and segments(arrays.lines["under_dashed"]) == 1
    assert editor.arrays() is arrays and len(made) == 1, "the arrays were made again for the same sketch"
    assert session.execute("sketch.option", {"option": "show_construction", "value": False}).ok
    bare = editor.arrays()
    assert "under_dashed" not in bare.lines and segments(bare.lines["under"]) == 4 and editor.arrays() is bare and len(made) == 2
    assert session.execute("sketch.option", {"option": "show_profile", "value": False}).ok
    assert not editor.arrays().fill and editor.arrays().lines is bare.lines, "a box ticked while the construction line is hidden made the curves again"
    assert session.execute("sketch.option", {"option": "show_profile", "value": True}).ok and editor.arrays().fill
    made[2:] = []  # those two boxes' own arrays
    assert result.shown is arrays, "the finished sketch lost its construction line"
    assert session.execute("sketch.option", {"option": "show_construction", "value": True}).ok
    assert editor.arrays() is arrays and len(made) == 2
    for change in ({"constrained": {**editor.report.constrained, "L1": True}}, {"status": "conflicting"}, {"conflicting": ["K1"]}):
        own = editor.report
        editor.report = dataclasses.replace(own, **change)
        assert editor.arrays() is not arrays, f"shown as the design's build with {change}"
        editor.report = own
    for option, held in (("show_profile", lambda a: bool(a.fill)), ("show_points", lambda a: a.free is not None or a.fixed is not None)):
        for value in (False, True):
            assert session.execute("sketch.option", {"option": option, "value": value}).ok
            assert held(editor.arrays()) is value, f"{option} {value} and the open sketch does not show it"
            assert held(shown.of_result(result)) is value, f"{option} {value} and the finished sketch does not show it"
            assert editor.arrays().lines is arrays.lines, "the curves were made again for a box ticked"
    arrays = editor.arrays()
    editor.drag = object()
    assert editor.arrays() is None and editor.nearby() is None
    editor.drag = None
    del session.document.sketches["Sketch1"].sketch.entities["P1"]
    assert editor.arrays() is None, "the design's build of another sketch is shown"
    session.document.sketches.clear()
    assert editor.arrays() is None


def test_an_edit_that_meets_a_corner_a_worker_built_is_the_edit_of_a_build_made_here(session, tmp_path):  # noqa: F811
    """A triangle's corners come back from the worker as the vertices they were: a line drawn from one splits nothing and
    is joined to it, and one across two sides cuts them where a build made here would. (Before: the shapes read back were
    of no kind, and the edit was refused, the model not to be rebuilt.)"""
    path = tmp_path / "corner.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100"><path d="M0 0 H40 V30 Z"/></svg>', encoding="utf-8")
    params, edits = {"file": str(path)}, ([[-20, 15], [-60, 15]], [[0, 40], [15, -40]])
    alone = Session(global_registry)
    for one in (alone, session):
        edited(one)
    assert alone.execute("sketch.insert_svg", params).ok
    by_worker(session, params)
    assert session.execute("sketch.insert_svg", params).ok
    for a, b in edits:
        for one in (alone, session):
            made = one.execute("sketch.line", {"points": [{"at": a}, {"at": b}]})
            assert made.ok, made.error.message
        assert built(session.document.sketches["Sketch1"]) == built(alone.document.sketches["Sketch1"])


def test_an_edit_made_whole_that_is_refused_leaves_the_large_sketch_as_it_was(session, tmp_path, monkeypatch):  # noqa: F811
    """The push that takes a worker's edit refused (another check of the design's): the working copy, the report and the
    undo list as they were, and the next change of the design read from the sketch's own params."""
    editor, _solves = opened(session, monkeypatch, SEVEN)
    before, undo, build = editor.sketch.to_params(), session.undo.labels(), session.document.sketches["Sketch1"]
    params = {"file": str(text_file(tmp_path, 5))}
    by_worker(session, params)
    real = session.push

    def refused(command):
        raise SketchError("the design refused it")

    monkeypatch.setattr(session, "push", refused)
    made = session.execute("sketch.insert_svg", params)
    assert not made.ok and "the design refused it" in made.error.message
    monkeypatch.setattr(session, "push", real)
    assert editor.sketch.to_params() == before and session.undo.labels() == undo and editor.feature._built is build
    assert session.execute("sketch.line", LINE).ok
    assert len(editor.sketch.entities) == SEVEN + 1 and editor.nearby().sketch is editor.sketch


def test_a_sketch_under_another_name_is_built_again_under_it(session, monkeypatch):  # noqa: F811
    monkeypatch.setattr(shown, "LARGE_SKETCH", SEVEN)
    document = Design()
    feature = SketchFeature("Sketch1", mixed().to_params())
    document.add_feature(feature)
    document.regenerate()
    feature.name = "Page"
    document.regenerate()
    result = document.sketches["Page"]
    assert result.name == "Page" and all(":Page:" in name for name in result.names.ids()), "the build of the old name was kept"


def test_a_large_open_sketchs_places_are_made_once_and_again_after_an_edit(session, monkeypatch):  # noqa: F811
    editor, _solves = opened(session, monkeypatch, SEVEN)
    near = editor.nearby()
    assert near is not None and near.sketch is editor.sketch and editor.nearby() is near
    assert session.execute("sketch.option", {"option": "show_points", "value": False}).ok
    assert editor.nearby() is near, "a box clicked had the places of every curve made again"
    assert session.execute("sketch.line", LINE).ok
    after = editor.nearby()
    assert after is not near and after.sketch is editor.sketch and len(after.entities) == SEVEN + 1
