"""Phase 2.5 item E29: a spline or an arc whose stored form is damaged is refused in words, and an arc is never kept wound
past one turn (S358 (1); decisions 643 and 644).

- A spline's knots, multiplicities, control points, degree and fit points must fit one another
  (``core.sketch.splines.misfit``): PlaneGCS reads its arrays by them and ends the process where they do not.
  ``Sketch.check`` asks the rule, which the open asks before anything is built, and the solver's ``add_spline`` and
  ``add_bspline`` ask it before PlaneGCS is handed the curve.
- An arc of more than ``MOST_TURNS`` turns is damage; one between one turn and that was JJ CAD's own work (a drag of
  an end past the other wound it, since PlaneGCS's angles have no turn) and opens as the arc its ends leave.
- The loops one entity's numbers size: the region split's angle, the snap tables' cells.

What hands PlaneGCS a damaged spline runs in a process of its own (``tests.fuzzing.Reader``), so a crash is an answer.
"""

from __future__ import annotations

import copy
import functools
import json
import math
import random

import pytest

from jjcad.core.sketch import Sketch, splines
from jjcad.core.sketch.curve_types import (
    explode_text, insert_fit_point, make_spline, raise_fit_knot, set_curvature_handle, set_spline_closed,
)  # fmt: skip
from jjcad.core.sketch.model import Arc, SketchError
from jjcad.core.sketch.solve import solve_sketch
from jjcad.solver.backend import create_backend
from tests import fuzzing
from tests.unit.sketch.test_constraints import make

FIT = [(0.0, 0.0), (20.0, 10.0), (40.0, -5.0), (60.0, 8.0), (75.0, 0.0)]
RING = [(0.0, 0.0), (30.0, 5.0), (35.0, 30.0), (5.0, 28.0)]
TURN = 2 * math.pi


# ---------------------------------------------------------------------------- the rule, clause by clause


@functools.lru_cache(maxsize=4)
def _sound(kind: str) -> str:
    """A sound spline's saved form, as text: ``open`` and ``closed`` through fit points, ``bspline`` by its poles."""
    s = Sketch()
    if kind == "bspline":
        made = splines.interpolate(FIT)
        return json.dumps(s.add_bspline(made.poles, made.knots, made.mults, made.degree).to_dict())
    return json.dumps(make_spline(s, RING if kind == "closed" else FIT, closed=kind == "closed").to_dict())


def _set(key, value):
    return lambda d: d.update({key: value})


def _at(key, index, value):
    def change(d):
        d[key][index] = value(d[key][index]) if callable(value) else value

    return change


def _both(*changes):
    def change(d):
        for one in changes:
            one(d)

    return change


# (what is wrong, the kind of spline, the change that makes it so, a word of the refusal)
DAMAGE = [
    ("degree of nothing", "open", _set("degree", 0), "degree"),
    ("degree past OCCT's", "bspline", _set("degree", 26), "degree"),
    ("degree of nothing, closed", "closed", _set("degree", 0), "degree"),
    ("one knot", "open", _both(_set("knots", [0.0]), _set("mults", [4])), "knot"),
    ("no knot", "closed", _both(_set("knots", []), _set("mults", [])), "knot"),
    ("knots that stand still", "open", _at("knots", 2, lambda k: 0.0), "knot"),
    ("a second knot that stands still", "open", _at("knots", 1, 0.0), "knot"),
    ("knots that go back", "closed", _both(_at("knots", 2, lambda k: 1.0), _at("knots", 1, lambda k: 2.0)), "knot"),
    ("more multiplicities than knots", "open", lambda d: d["mults"].insert(2, 5), "multiplicities"),  # f14f95eedfbc4bed's own
    ("fewer multiplicities than knots", "bspline", lambda d: d["mults"].pop(1), "multiplicities"),
    ("more multiplicities than knots, closed", "closed", lambda d: d["mults"].append(1), "multiplicities"),
    ("a multiplicity of nothing", "open", _at("mults", 1, 0), "multiplicity"),
    ("a multiplicity below nothing", "closed", _at("mults", 1, -3), "multiplicity"),
    ("an inner multiplicity past the degree", "open", _both(_at("mults", 1, 4), lambda d: d["poles"].extend(d["poles"][:3])), "multiplicity"),
    ("an inner multiplicity past the degree, closed", "closed", _both(_at("mults", 1, 4), lambda d: d["poles"].extend(d["poles"][:3])), "multiplicity"),
    ("a first multiplicity short of the degree + 1", "open", _both(_at("mults", 0, 3), lambda d: d["poles"].pop()), "multiplicity"),
    ("a last multiplicity past the degree + 1", "bspline", _both(_at("mults", -1, 5), lambda d: d["poles"].append([1.0, 1.0])), "multiplicity"),
    ("a closed curve's two ends' multiplicities unlike", "closed", _at("mults", 0, lambda m: m + 1), "multiplicities"),
    ("a closed curve's ends past the degree", "closed", _both(_at("mults", 0, 4), _at("mults", -1, 4)), "multiplicit"),
    ("a control point too few", "open", lambda d: d["poles"].pop(), "control points"),
    ("a control point too many", "bspline", lambda d: d["poles"].append([1.0, 1.0]), "control points"),
    ("a control point too few, closed", "closed", lambda d: d["poles"].pop(), "control points"),
    # two knots of one: one control point, where the cubic's padding asks three, and PlaneGCS copies knots from before its array
    ("too few control points for a closed curve", "closed", _both(_set("knots", [0.0, 5.0]), _set("mults", [1, 1]), lambda d: d.update(poles=d["poles"][:1]), _set("params", [0.0, 1.0, 2.0, 3.0])), "control point"),
    ("a parameter too few", "open", lambda d: d["params"].pop(), "parameters"),
    ("a parameter too many", "closed", lambda d: d["params"].append(1.0), "parameters"),
    ("a parameter before the first knot", "open", _at("params", 0, -1.0), "parameter"),
    ("a parameter past the last knot", "open", _at("params", -1, lambda u: u + 1.0), "parameter"),
    ("a parameter at a closed curve's last knot", "closed", lambda d: d["params"].__setitem__(-1, d["knots"][-1]), "parameter"),
    ("a parameter past a closed curve's last knot", "closed", lambda d: d["params"].__setitem__(-1, d["knots"][-1] + 1.0), "parameter"),
]  # fmt: skip


def damaged(kind: str, change) -> dict:
    data = json.loads(_sound(kind))
    change(data)
    return data


def params_with(data: dict) -> dict:
    prefix = "".join(c for c in data["id"] if c.isalpha())
    return {"plane": {"kind": "origin", "name": "XY"}, "entities": [data], "constraints": [], "dimensions": [], "options": {}, "next_ids": {prefix: 1}}


def _serve() -> None:
    """The reader process: each line a kind and a case's number in ``DAMAGE``; the solver is handed that spline."""
    import sys

    from jjcad.solver.backend import SolverError

    for line in sys.stdin:
        _what, kind, change, _word = DAMAGE[int(line.rstrip("\n").partition("\t")[2])]
        d = damaged(kind, change)
        backend = create_backend()
        try:
            if kind == "bspline":
                backend.add_bspline(d["id"], d["poles"], d["knots"], d["mults"], d["degree"])
            else:
                backend.add_spline(d["id"], d["fit"], d["params"], d["knots"], d["mults"], d["poles"], d["degree"], d["closed"])
            backend.solve()
            answer = {"verdict": "taken"}
        except SolverError as exc:
            answer = {"verdict": "refused", "code": getattr(exc, "code", ""), "words": str(exc)}
        except Exception as exc:  # noqa: BLE001 - told as it came: the test asks for the solver's own refusal
            answer = {"verdict": "raised", "words": f"{type(exc).__name__}: {exc}"}
        sys.stdout.write(json.dumps(answer) + "\n")
        sys.stdout.flush()


@pytest.fixture(scope="module")
def solver_process():
    reader = fuzzing.Reader(time_limit=30.0, serve="from tests.unit.sketch.test_damaged_curves import _serve; _serve()")
    yield reader
    reader.close()


@pytest.mark.parametrize("kind", ["open", "closed", "bspline"])
def test_a_sound_spline_passes_the_check(kind):
    assert Sketch.from_params(params_with(json.loads(_sound(kind)))).check() == []


@pytest.mark.parametrize(("kind", "change", "word"), [case[1:] for case in DAMAGE], ids=[case[0] for case in DAMAGE])
def test_the_check_names_a_damaged_spline_in_words(kind, change, word):
    data = damaged(kind, change)
    said = Sketch.from_params(params_with(data)).check()
    assert len(said) == 1 and said[0].startswith(f"{data['id']}'s curve is damaged: ") and word in said[0], said


WHOLE = "a whole number from 1 to"
SAYS = {  # each kind of refusal whole, as the open's box shows it after the sketch's name
    "degree past OCCT's": f"B1's curve is damaged: its degree is 26, where a curve takes {WHOLE} 25.",
    "one knot": "S1's curve is damaged: it has 1 knot, where a curve takes two at least.",
    "no knot": "S1's curve is damaged: it has 0 knots, where a curve takes two at least.",
    "a second knot that stands still": "S1's curve is damaged: its knot 2 (0.0) is not greater than the one before it (0.0).",
    "knots that go back": "S1's curve is damaged: its knot 3 (1.0) is not greater than the one before it (2.0).",
    "more multiplicities than knots": "S1's curve is damaged: it has 6 multiplicities for its 5 knots.",
    "an inner multiplicity past the degree": f"S1's curve is damaged: its knot 2 has the multiplicity 4, where it takes {WHOLE} 3.",
    "a first multiplicity short of the degree + 1": "S1's curve is damaged: its first knot has the multiplicity 3, where an open curve of degree 3 takes 4.",
    "a last multiplicity past the degree + 1": "B1's curve is damaged: its last knot has the multiplicity 5, where an open curve of degree 3 takes 4.",
    "a closed curve's ends past the degree": "S1's curve is damaged: its first and last knots have the multiplicities 4 and 4, where a closed curve takes one number at both, from 1 to 3.",
    "a control point too many": "B1's curve is damaged: it has 8 control points, where its knots take 7.",
    "too few control points for a closed curve": "S1's curve is damaged: it has 1 control point, where a curve of degree 3 with these knots takes 3 at least.",
    "a parameter too few": "S1's curve is damaged: it has 4 parameters for its 5 fit points.",
    "a parameter before the first knot": "S1's curve is damaged: the parameter of its fit point 1 (-1.0) is not within its knots, from 0.0 to 88.21440065875103.",
}  # fmt: skip


def test_each_kind_of_refusal_reads_whole():
    cases = {name: (kind, change) for name, kind, change, _word in DAMAGE}
    for name, says in SAYS.items():
        assert Sketch.from_params(params_with(damaged(*cases[name]))).check() == [says]
    turns = "times round its centre, where an arc takes 1,000 turns at most."
    assert Sketch.from_params(arc_params(0.0, 4294967296.0)).check() == [f"A1 is damaged: it turns 683,565,276 {turns}"]
    assert Sketch.from_params(arc_params(0.0, 1e300)).check() == [f"A1 is damaged: it turns 1.59e+299 {turns}"]
    assert splines.misfit([0.0, 1.0], [2, 2], 2, 1, False, [0.0], 1) == "it has 1 fit point, where it takes two at least"
    assert "takes 2 or 1" in splines.misfit([0.0, 1.0], [3, 2], 3, 1, False)
    assert splines.shown(10**39) == str(10**39) and splines.shown(10**40) == f"{str(10**40)[:40]}..."
    with pytest.raises(SketchError) as caught:
        Sketch.from_params(params_with(damaged("open", _set("degree", 2.5))))
    assert str(caught.value) == "Entity S1 (spline) is missing or has a bad value: its degree must be a whole number, not 2.5"


@pytest.mark.parametrize("n", range(len(DAMAGE)), ids=[case[0] for case in DAMAGE])
def test_the_solver_handed_a_damaged_spline_answers_a_coded_error_and_its_process_lives(solver_process, n):
    answer = solver_process.read("solver", n)
    assert answer["verdict"] == "refused" and answer["code"] == "sketch.curve.damaged" and "damaged" in answer["words"], answer
    if DAMAGE[n][0] in SAYS:
        assert answer["words"] == SAYS[DAMAGE[n][0]].rstrip("."), answer


@pytest.mark.parametrize(("key", "value"), [("degree", 2.5), ("degree", "3"), ("degree", True), ("mults", 1.5), ("mults", None)])
@pytest.mark.parametrize("kind", ["open", "bspline"])
def test_a_degree_or_a_multiplicity_that_is_no_whole_number_is_refused_where_it_is_read(kind, key, value):
    data = json.loads(_sound(kind))
    if key == "mults":
        data["mults"][1] = value
    else:
        data[key] = value
    with pytest.raises(SketchError, match="whole number"):
        Sketch.from_params(params_with(data))


# ---------------------------------------------------------------------------- what JJ CAD makes passes it


def _curves_of(sketch: Sketch) -> int:
    assert sketch.check() == []
    return sum(e.type in ("spline", "bspline", "arc", "ellipse_arc") for e in sketch.entities.values())


def test_every_spline_and_arc_of_the_sample_designs_passes_the_rule():
    import zipfile

    met = 0
    for path in fuzzing.seeds("jjcad"):
        with zipfile.ZipFile(path) as archive:
            history = json.loads(archive.read("history.json"))
        for feature in history["features"]:
            for data in feature["params"].get("entities", []) if feature["type"] == "Sketch" else []:
                if data["type"] in ("spline", "bspline"):
                    fit = data.get("fit")
                    assert (
                        splines.misfit(
                            data["knots"],
                            data["mults"],
                            len(data["poles"]),
                            data["degree"],
                            data.get("closed", False),
                            data.get("params"),
                            None if fit is None else len(fit),
                        )
                        == ""
                    ), (path.name, data["id"])
                    met += 1
                elif data["type"] == "arc":
                    assert abs(data["end_angle"] - data["start_angle"]) <= TURN, (path.name, data["id"])
                    met += 1
    assert met >= 20, met


def test_what_each_spline_tool_leaves_passes_the_rule():
    """The Spline tool (open, closed, started along a line), Insert Spline Fit Point, the curvature handles, a fit point's
    handle (its knot raised), Close and Open Spline (two joined ends among them), an Offset copy, a Mirror, a Scale, a Trim,
    a Break and Explode Text."""
    met = 0
    for closed, fit in ((False, FIT), (True, RING)):
        s = Sketch()
        e = make_spline(s, fit, closed=closed)
        met += _curves_of(s)
        for i in range(len(fit)) if closed else range(1, len(fit) - 1):  # an open spline's ends have handles of their own
            t = Sketch.from_params(s.to_params())
            raise_fit_knot(t.entities[e.id], i)
            met += _curves_of(t)
        insert_fit_point(s, e.id, (10.0, 5.0))
        met += _curves_of(s)
        if not closed:
            for end in (0, 1):
                set_curvature_handle(s, e.id, end, True)
                met += _curves_of(s)
        set_spline_closed(s, e.id, not closed)
        met += _curves_of(s)
    s = Sketch()
    make_spline(s, [*RING, RING[0]], start_tangent=(0.0, 1.0))  # its two ends at one place
    set_spline_closed(s, "S1", True)
    met += _curves_of(s)
    editor, _session = make(s)
    assert editor.offset("S1", 2.0, 1), editor.message
    met += _curves_of(editor.sketch)
    assert editor.scale(["S1"], "origin", 2.0), editor.message
    met += _curves_of(editor.sketch)
    s = Sketch()
    make_spline(s, FIT)
    s.add_line((30.0, -40.0), (30.0, 40.0))
    s.add_line((-10.0, 60.0), (80.0, 60.0))
    editor, _session = make(s)
    assert editor.mirror(["S1"], "L2"), editor.message
    met += _curves_of(editor.sketch)
    at = splines.curve2d(*(getattr(editor.sketch.entities["S1"], k) for k in ("poles", "knots", "mults", "degree"))).Value(5.0)
    assert editor.trim([("S1", (at.X(), at.Y()))]), editor.message
    met += _curves_of(editor.sketch)
    # Break and Trim: a line across the curve, one closed piece running over the seam, past the period
    for closed, fit in ((False, FIT), (True, RING)):
        for how in ("break", "trim"):
            s = Sketch()
            make_spline(s, fit, closed=closed)
            s.add_line((15.0, -60.0), (15.0, 60.0))
            editor, _session = make(s)
            on = splines.curve2d(*(getattr(s.entities["S1"], k) for k in ("poles", "knots", "mults", "degree", "closed"))).Value(3.0)
            done = editor.break_at(["S1"]) if how == "break" else editor.trim([("S1", (on.X(), on.Y()))])
            pieces = [e for e in editor.sketch.entities.values() if e.type == "spline"]
            assert done and len(pieces) == (2 if how == "break" else 1), (closed, how, editor.message)
            met += _curves_of(editor.sketch)
    # cut at the closed curve's seam itself, its first fit point, and once more: each piece ends on the seam
    for how in ("break", "trim"):
        s = Sketch()
        e = make_spline(s, RING, closed=True)
        far = splines.curve2d(e.poles, e.knots, e.mults, e.degree, True).Value(e.knots[-1] / 3)
        cuts = [RING[0], (far.X(), far.Y())]
        s.split_entity("S1", cuts) if how == "break" else s.trim_entity("S1", *cuts)
        pieces = [e for e in s.entities.values() if e.type == "spline"]
        assert len(pieces) == (2 if how == "break" else 1), how
        assert all(min(math.dist(end, RING[0]) for end in (e.fit[0], e.fit[-1])) < 1e-6 for e in pieces), how
        met += _curves_of(s)
    s = Sketch()
    s.add_text((0.0, 0.0), (60.0, 20.0), "Sage 85")
    explode_text(s, "T1")
    met += _curves_of(s)
    assert met >= 40, met


def test_the_curves_an_inserted_drawing_brings_pass_the_rule():
    from jjcad.core.sketch.dxf import read_dxf
    from jjcad.core.sketch.imported import place
    from jjcad.core.sketch.svg import read_svg
    from jjcad.core.sketch.transform import translation

    met = 0
    for kind, read in (("dxf", read_dxf), ("svg", read_svg)):
        for path in fuzzing.seeds(kind):
            try:
                drawing = read(path)
            except ValueError:
                continue  # a damaged sample: refused in words
            s = Sketch()
            place(s, drawing, translation(0.0, 0.0))
            met += _curves_of(s)
    assert met >= 10, met


def dxf_splines(count: int, seed: int):
    """Control-point splines as a drawing may hold them: any degree, inner knots repeated, the outermost knot of an end
    anywhere past it (it never bears on the curve), clamped or not."""
    rng = random.Random(seed)
    for _ in range(count):
        degree = rng.choice((1, 1, 2, 3, 3, 4, 5))
        poles = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(rng.randint(degree + 1, degree + 8))]
        inner: list[float] = []
        u = 0.0
        while len(inner) < len(poles) - degree - 1:
            u += rng.choice((1.0, 0.25, rng.uniform(0.1, 9.0)))
            inner += [u] * rng.randint(1, degree)
        inner = inner[: len(poles) - degree - 1]
        last = (inner[-1] if inner else 0.0) + 1.0
        ends = [[0.0] * (degree + 1), [last] * (degree + 1)]
        way = rng.randrange(4)
        if way in (1, 3):
            ends[0][0] -= rng.uniform(0.1, 2.0)
        if way in (2, 3):
            ends[1][-1] += rng.uniform(0.001, 2.0)
        if rng.random() < 0.2:  # not clamped at all: every knot of its own
            ends = [[-1.0 * (degree - i) for i in range(degree + 1)], [last + i for i in range(degree + 1)]]
        yield poles, [*ends[0], *inner, *ends[1]], degree


def test_a_control_point_spline_of_a_drawing_is_stored_clamped_whatever_its_outermost_knots():
    """Insert DXF kept an outermost knot past a clamped end as a knot of its own, which the rule refuses from degree 2
    on, with the whole design: JJ CAD's own work, so the curve is stored without it, and one stored before opens so."""
    from jjcad.kernel.bspline2d import clamped

    seen = 0
    for poles, flat, degree in dxf_splines(1500, seed=80):
        made = clamped(poles, flat, degree, None, 1e-3)
        assert made.mults[0] == made.mults[-1] == degree + 1, (degree, flat, made.mults)
        assert splines.misfit(made.knots, made.mults, len(made.poles), made.degree, False) == "", (degree, flat)
        distinct = sorted(set(flat))
        mults = [flat.count(k) for k in distinct]
        if not (mults[0] == 1 and mults[1] == degree or mults[-1] == 1 and mults[-2] == degree):
            continue
        seen += 1  # as it was stored: the file's own knots
        data = {"id": "B1", "type": "bspline", "linetype": "normal", "poles": [list(p) for p in poles], "knots": distinct, "mults": mults, "degree": degree}
        stored = splines.curve2d(poles, distinct, mults, degree)
        opened = Sketch.from_params(params_with(data))
        assert opened.check() == [], (degree, flat)
        entity = opened.entities["B1"]
        curve = splines.curve2d(entity.poles, entity.knots, entity.mults, entity.degree)
        assert (curve.FirstParameter(), curve.LastParameter()) == (stored.FirstParameter(), stored.LastParameter())
        for i in range(9):
            u = stored.FirstParameter() + (stored.LastParameter() - stored.FirstParameter()) * i / 8
            assert curve.Value(u).Distance(stored.Value(u)) < 1e-9, (degree, flat, u)
    assert seen >= 300, seen


@pytest.mark.parametrize(
    ("poles", "degree"),
    [
        ([(0.0, 0.0)] * 3 + [(10.0, 20.0), (20.0, 0.0), (30.0, 20.0)] + [(40.0, 0.0)] * 3, 3),
        ([(0.0, 0.0)] * 2 + [(10.0, 20.0), (20.0, 0.0)] + [(40.0, 0.0)] * 2, 2),
        ([(0.0, 0.0)] * 3 + [(10.0, 20.0), (20.0, 0.0), (30.0, 20.0), (40.0, 5.0)], 3),
    ],
    ids=["cubic", "quadratic", "one end only"],
)
def test_a_spline_whose_end_points_are_repeated_on_even_knots_is_stored_clamped(poles, degree):
    """The textbook way to have a curve on even knots reach its ends: it starts and ends on its first and last point, so
    the reader took it for clamped and kept its knots, which the rule refuses (the item check's row 1). Read, added and
    opened from a design saved before, it is the same curve, clamped."""
    from jjcad.kernel.bspline2d import clamped

    flat = [float(i) for i in range(len(poles) + degree + 1)]
    ones = [1] * len(flat)
    whole = splines.curve2d(poles, flat, ones, degree)
    first, last = whole.FirstParameter(), whole.LastParameter()
    made = clamped(poles, flat, degree, None, 1e-3)
    drawn = Sketch()
    drawn.add_bspline(poles, flat, ones, degree)
    data = {"id": "B1", "type": "bspline", "linetype": "normal", "poles": [list(p) for p in poles], "knots": flat, "mults": ones, "degree": degree}
    opened = Sketch.from_params(params_with(data))
    for what, e in (("read", made), ("added", drawn.entities["B1"]), ("opened", opened.entities["B1"])):
        assert splines.misfit(e.knots, e.mults, len(e.poles), e.degree, False) == "", what
        curve = splines.curve2d(e.poles, e.knots, e.mults, e.degree)
        for i in range(17):
            u = first + (last - first) * i / 16
            assert curve.Value(u).Distance(whole.Value(u)) < 1e-9, (what, u)
    assert opened.check() == [] and solve_sketch(opened).ok


def test_a_point_put_on_a_drawings_polyline_spline_stays_on_it():
    """A curve of degree 1 whose ends have one knot each, as Insert DXF stored it: the solver counted its spans from the
    wrong knot and took the point off the curve."""
    s = Sketch()
    s.add_bspline([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)], [0.0, 1.0, 2.0, 3.0, 4.0], [1, 1, 1, 1, 1], 1)
    s.add_constraint("fix", ["B1"])
    s.add_point((10.4, 4.0))
    s.add_constraint("coincident", ["P1", "B1"])
    assert solve_sketch(s).ok
    x, y = s.entities["P1"].at
    assert x == pytest.approx(10.0, abs=1e-6) and 0.0 <= y <= 10.0, (x, y)


def test_the_rule_takes_a_curve_of_degree_one_whose_ends_have_one_knot_each():
    assert splines.misfit([0.0, 1.0, 2.0, 3.0], [1, 1, 1, 1], 2, 1, False) == ""
    assert "multiplicity" in splines.misfit([0.0, 1.0, 2.0, 3.0], [1, 2, 2, 1], 3, 2, False)


def test_two_thousand_splines_through_random_fit_points_each_pass_the_rule():
    """The parameters are the chord lengths as Python adds them and the knots OCCT's: the last of each differ in the last
    digit about once in fourteen, which the rule's rounding (``splines.knot_index``'s) allows."""
    rng = random.Random(29)
    wrong = []
    apart = 0
    for n in range(2000):
        closed = n % 2 == 1
        size = 10.0 ** rng.uniform(-2, 4)
        fit = [(rng.uniform(-size, size), rng.uniform(-size, size)) for _ in range(rng.randint(3 if closed else 2, 9))]
        made = splines.interpolate(fit, closed)
        apart += not closed and made.params[-1] > made.knots[-1]
        words = splines.misfit(made.knots, made.mults, len(made.poles), made.degree, closed, made.params, len(fit))
        if words:
            wrong.append((n, closed, words))
    print(f"\n{apart} of 1000 open splines end past their last knot by a last digit")
    assert not wrong, (len(wrong), wrong[:3])
    assert apart, "no spline here needs the rounding, so this test does not hold it"


def test_a_point_put_on_a_closed_spline_at_its_seam_starts_below_the_last_knot():
    """At the last knot of a closed curve PlaneGCS looks for the span after the last one, past its arrays, and the seam is
    the last knot's place as well as the first's: the start is the first knot's. The curve a held point is given runs
    twice round, so it starts at the seam between the laps, a whole lap below that curve's last knot."""
    rng = random.Random(644)
    late = []
    for n in range(200):
        size = 10.0 ** rng.uniform(0, 3)
        fit = [(rng.uniform(-size, size), rng.uniform(-size, size)) for _ in range(rng.randint(3, 8))]
        s = Sketch()
        e = make_spline(s, fit, closed=True)
        near = rng.uniform(-1e-9, 1e-9)
        s.add_point((fit[0][0] + near, fit[0][1] - near))
        s.add_constraint("coincident", ["P1", e.id])
        backend = create_backend()
        backend.add_spline(e.id, e.fit, e.params, e.knots, e.mults, e.poles, e.degree, e.closed)
        backend.add_point("P1", *s.entities["P1"].at)
        backend.add_constraint("K1", "coincident", ["P1", e.id])
        nearest = backend._nearest_parameter(e.id, s.entities["P1"].at)
        u, lap = float(backend._sketch.get_param(backend._internal_params[-1])), e.knots[-1] - e.knots[0]
        if not e.knots[0] <= nearest < e.knots[-1]:
            late.append((n, nearest, e.knots[-1], "on the curve itself"))
        if abs(u - e.knots[0] - lap) > 1e-3 * lap or backend.worst_residual() > 1e-6:
            late.append((n, u, lap, backend.worst_residual()))
    assert not late, (len(late), late[:3])


@pytest.mark.parametrize("raised", [False, True], ids=["as drawn", "another fit point's handle dragged"])
def test_a_point_dragged_round_a_closed_spline_past_its_seam_stays_on_it(raised):
    """The solver's parameter of the point ran on past the last knot, where PlaneGCS reads past its arrays (a closed
    spline of JJ CAD's has two knots at its seam) or carries the last span on: the point left the curve by a millimetre
    and more, the solve calling itself ok. 24 moves over the seam each way, then round twice."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    from jjcad.core.sketch.drag import DragSession

    s = Sketch()
    e = make_spline(s, [(40.0, 0.0), (15.0, 35.0), (-30.0, 24.0), (-36.0, -20.0), (10.0, -42.0)], closed=True)
    if raised:
        assert raise_fit_knot(e, 1)
    curve = splines.curve2d(e.poles, e.knots, e.mults, e.degree, True)
    last = e.knots[-1]

    def at(part):
        p = curve.Value(last * (part % 1.0))
        return (p.X(), p.Y())

    s.add_constraint("fix", ["S1"])
    s.add_point(at(0.9))
    s.add_constraint("coincident", ["P1", "S1"])
    drag = DragSession(s, "P1", s.point("P1"))
    solver, solves = drag.backend._sketch, []
    solve = solver.solve
    solver.solve = lambda *a, **k: (solves.append(1), solve(*a, **k))[1]
    ways = [0.9 + 0.2 * i / 24 for i in range(25)]
    for part in [*ways, *reversed(ways), *(0.9 + i / 40 for i in range(81))]:
        cursor = at(part)
        assert drag.move_to((cursor[0] + 0.4, cursor[1] - 0.3)) or part == ways[0], (part, drag.last_status)
        point = s.point("P1")
        off = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*point), curve).LowerDistance()
        assert off < 1e-6 and math.dist(point, cursor) < 15.0, (part, off, point, cursor)  # it slides along behind the cursor
        u = float(solver.get_param(drag.backend._internal_params[-1]))
        assert last / 2 <= u <= 3 * last / 2, (part, u / last)  # half a lap of the solver's curve to spare on either side
    assert len(solves) <= 2 * drag.moves, (len(solves), drag.moves)  # pinned, and where that fails unpinned: none again for the seam


def held_out_of_reach() -> Sketch:
    """A fixed closed spline, a point on it, and the point asked to stand 300 mm from the Y axis, far past the curve."""
    s = Sketch()
    make_spline(s, [(40.0, 0.0), (15.0, 35.0), (-30.0, 24.0), (-36.0, -20.0), (10.0, -42.0)], closed=True)
    s.add_constraint("fix", ["S1"])
    s.add_point((40.0, 0.0))
    s.add_constraint("coincident", ["P1", "S1"])
    return s


@pytest.mark.parametrize("far", [60.0, 300.0, 3000.0])
def test_a_point_asked_further_out_than_its_closed_spline_reaches_is_refused(far):
    """PlaneGCS carries the curve's last span on past its knots, to any distance: a solve that ends there is no solve."""
    s = held_out_of_reach()
    s.add_dimension("distance_x", ["origin", "P1"], far)
    before = s.point("P1")
    report = solve_sketch(s)
    assert not report.ok and s.point("P1") == before, (report.status, s.point("P1"))


def test_a_solve_that_ends_past_both_laps_twice_is_judged_from_inside_them():
    s = held_out_of_reach()
    from jjcad.core.sketch.solve import build_backend

    backend = build_backend(s)
    (param, first, lap, _tag), solver, solves = backend._round[0], backend._sketch, []

    def ends_outside(*_args, **_kwargs):
        solves.append(1)
        solver.set_param(param, first + 2.4 * lap)
        import planegcs

        return planegcs.SolveStatus.Success

    solver.solve = ends_outside
    result = backend.solve(probe=False, diagnose=False)
    assert len(solves) == 2 and 0 <= float(solver.get_param(param)) - first < 2 * lap
    assert result.status == "failed" and backend.worst_residual() > 1.0  # the point is at the seam, the parameter 0.4 of a lap on


# ---------------------------------------------------------------------------- arcs: the turns


def arc_params(start: float, end: float) -> dict:
    return params_with({"id": "A1", "type": "arc", "linetype": "normal", "center": [0.0, 0.0], "radius": 10.0, "start_angle": start, "end_angle": end})


@pytest.mark.parametrize(
    ("start", "end", "sweep"),
    [
        (0.0, 380.0, 20.0),
        (0.0, -380.0, -20.0),
        (30.0, 30.0 + 360 * 999 + 45.0, 45.0),
        (100.0, 100.0 - 720.0 - 5.0, -5.0),
        (0.0, 359.0, 359.0),
        (0.0, 360.0, 360.0),
        (0.0, 720.0, 360.0),
    ],
)
def test_a_stored_wound_arc_opens_as_the_arc_its_ends_and_its_way_round_say(start, end, sweep):
    s = Sketch.from_params(arc_params(math.radians(start), math.radians(end)))
    arc = s.entities["A1"]
    assert isinstance(arc, Arc) and math.degrees(arc.sweep) == pytest.approx(sweep, abs=1e-6)
    assert math.dist(arc.start, (10 * math.cos(math.radians(start)), 10 * math.sin(math.radians(start)))) < 1e-6
    assert math.dist(arc.end, (10 * math.cos(math.radians(end)), 10 * math.sin(math.radians(end)))) < 1e-6
    assert s.check() == []


@pytest.mark.parametrize("end", [4294967296.0, -4294967296.0, TURN * 1000.5, 1e300])
def test_an_arc_of_more_than_a_thousand_turns_is_damage(end):
    said = Sketch.from_params(arc_params(0.0, end)).check()
    assert len(said) == 1 and said[0].startswith("A1 is damaged: ") and "turns" in said[0] and "1,000" in said[0], said


@pytest.mark.parametrize("sweep", [math.nan, math.inf, -math.inf])
def test_angles_that_are_no_numbers_are_left_for_the_refusal_that_names_them(sweep):
    """An arc asked for 1e308 mm out has no sweep a float holds (two asks the deep fuzz step kept): taking whole turns off
    raised, an internal error in place of the coded refusal."""
    from jjcad.core.sketch import regions
    from jjcad.core.sketch.model import unwound

    for one_way in (False, True):
        start, end = unwound(0.5, sweep, None, one_way)
        assert start == 0.5 and (end == sweep or math.isnan(sweep) and math.isnan(end))
    assert regions._norm_angle(sweep) == 0.0
    params = arc_params(0.0, sweep)
    params["entities"].append({"id": "P1", "type": "point", "linetype": "normal", "at": [1.0, 0.0]})
    params["next_ids"]["P"] = params["next_ids"]["K"] = 1
    for joined in (False, True):  # a reference to the arc's end asked for its place, and the file read as "math domain error"
        params["constraints"] = [{"id": "K1", "type": "coincident", "refs": ["A1.end", "P1"], "badge": False}] if joined else []
        assert any(words.startswith("A1 holds a number that is not finite") for words in Sketch.from_params(params).check()), joined


def test_an_arc_far_round_both_ways_is_judged_by_its_sweep():
    said = Sketch.from_params(arc_params(-600 * TURN, 600 * TURN)).check()
    assert said == ["A1 is damaged: it turns 1,200 times round its centre, where an arc takes 1,000 turns at most."]


def test_a_place_past_the_reach_is_named_beside_an_arc_that_has_none():
    from jjcad.core.sketch.check import past_reach

    s = Sketch.from_params(arc_params(0.0, math.inf))
    s.add_line((0.0, 0.0), (0.0, 2e8))
    assert any(words.startswith("L1's end lies") for words in past_reach(s))


@pytest.mark.parametrize(
    ("role", "at", "left"), [("end", 40.0, (30.0, 40.0)), ("end", 10.0, (30.0, 370.0)), ("start", 340.0, (340.0, 350.0)), ("start", 355.0, (-5.0, 350.0))]
)
def test_an_elliptical_arcs_end_put_past_the_other_stays_within_a_turn_of_it(role, at, left):
    """``set_point`` moves the end it is given and no other: past the other end it goes the long way round."""
    s = Sketch()
    arc = s.add_ellipse_arc((0.0, 0.0), 10.0, 6.0, 0.0, math.radians(30.0), math.radians(350.0))
    arc.set_point(role, *arc.at(math.radians(at)))
    assert (math.degrees(arc.start_param), math.degrees(arc.end_param)) == pytest.approx(left, abs=1e-6)


def test_a_point_on_a_closed_spline_adds_one_freedom_to_it():
    """The curve run twice round that a held point is given adds no unknown of its own: its knots and weights are fixed."""
    s = Sketch()
    make_spline(s, RING, closed=True)
    free = solve_sketch(s).dof
    for n, at in enumerate(((0.0, 0.0), (30.0, 5.0)), 1):
        s.add_point(at)
        s.add_constraint("coincident", [f"P{n}", "S1"])
        assert solve_sketch(s).dof == free + n


def test_a_dragged_arcs_two_ways_of_reading_it_agree():
    """A drag of an arc's end 80 degrees on past its start wound it: its sampled line went round the whole circle and
    its edge was another arc (S358 (1), item E29 (e))."""
    from jjcad.core.sketch.entity_types import spec_of

    s = Sketch()
    s.add_arc((0.0, 0.0), 10.0, 0.0, math.radians(300.0))
    s.add_constraint("fix", ["A1.center"])
    _drag_round(s, "A1.end", 300.0, 380.0)
    arc = s.entities["A1"]
    assert math.degrees(arc.sweep) == pytest.approx(20.0, abs=0.5)
    line = spec_of(arc).sample(arc)
    drawn = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
    curve = spec_of(arc).curve2d(arc)
    assert drawn == pytest.approx(10.0 * (curve.LastParameter() - curve.FirstParameter()), rel=1e-2)


def _drag_round(s: Sketch, ref: str, start: float, end: float, radii: tuple[float, float] = (10.0, 10.0), steps: int = 40, drag=None):
    from jjcad.core.sketch.drag import DragSession

    drag = drag or DragSession(s, ref, s.point(ref))
    move = drag.move_to if hasattr(drag, "move_to") else drag.drag_to
    for i in range(1, steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        move((radii[0] * math.cos(a), radii[1] * math.sin(a)))
    return drag


# the arc's sweep and the end dragged (from where, to where, degrees), and the sweep it is left with; the starts and the ends
# dragged on past each other both ways
PAST = [
    (0.0, 300.0, "end", 300.0, 380.0, 20.0), (0.0, 300.0, "start", 0.0, -80.0, 20.0), (300.0, 0.0, "end", 0.0, -80.0, -20.0),
    (0.0, 300.0, "end", 300.0, 760.0, 40.0), (0.0, 60.0, "end", 60.0, -20.0, -20.0),
]  # fmt: skip


@pytest.mark.parametrize(("start", "end", "role", "of", "to", "left"), PAST)
def test_an_arc_dragged_past_its_other_end_is_kept_within_a_turn_saved_and_opened(sketch_registry, tmp_path, start, end, role, of, to, left):
    from jjcad.core import fileformat

    editor = _open_sketch(lambda s: s.add_arc((0.0, 0.0), 10.0, math.radians(start), math.radians(end)))
    editor.begin_drag(f"A1.{role}", editor.sketch.point(f"A1.{role}"))
    _drag_round(editor.sketch, f"A1.{role}", of, to, drag=editor)
    report = editor.end_drag()
    assert report is not None and report.ok, editor.message
    loaded = fileformat.load(fileformat.save(editor.session.document, tmp_path / "arc.jjcad"))
    stored = next(e for e in loaded.features[0].params["entities"] if e["id"] == "A1")
    assert math.degrees(stored["end_angle"] - stored["start_angle"]) == pytest.approx(left, abs=1.0)
    arc = loaded.sketches[loaded.features[0].name].sketch.entities["A1"]
    assert math.degrees(arc.sweep) == pytest.approx(left, abs=1.0)


def _open_sketch(*draw):
    from jjcad.core.session import Session
    from jjcad.core.sketch.editor import SketchEditor

    from jjcad.plugins.sketch.feature import SketchFeature

    session = Session()
    s = Sketch()
    for one in draw:
        one(s)
    if not s.constraints:
        s.add_constraint("fix", [next(iter(s.entities)) + ".center"])
    feature = SketchFeature("Sketch1", s.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    return editor


@pytest.mark.parametrize(("of", "to", "left"), [(300.0, 380.0, 20.0), (60.0, -20.0, 340.0)])
def test_an_elliptical_arcs_end_dragged_past_its_start_commits(sketch_registry, tmp_path, of, to, left):
    """An elliptical arc turns one way only, so an end taken back past the start leaves the long way round. The drag was
    refused at its release: the params would not read back."""
    from jjcad.core import fileformat

    editor = _open_sketch(lambda s: s.add_ellipse_arc((0.0, 0.0), 10.0, 6.0, 0.0, 0.0, math.radians(of)))
    editor.begin_drag("EA1.end", editor.sketch.point("EA1.end"))
    _drag_round(editor.sketch, "EA1.end", of, to, radii=(10.0, 6.0), drag=editor)
    report = editor.end_drag()
    assert report is not None and report.ok, editor.message
    loaded = fileformat.load(fileformat.save(editor.session.document, tmp_path / "ellipse.jjcad"))
    arc = loaded.sketches["Sketch1"].sketch.entities["EA1"]
    assert math.degrees(arc.sweep) == pytest.approx(left, abs=1.5)


def test_a_point_at_a_dragged_arcs_middle_is_at_the_middle_of_the_arc_it_is_left_as(sketch_registry):
    """The middle of an arc of 380 degrees is half a turn from the middle of the arc of 20 its ends leave: the point goes
    there at once. Left to the solver, the arc went to meet it, its radius from 9 to 20 mm in one move."""

    def draw(s):
        s.add_arc((0.0, 0.0), 10.0, 0.0, math.radians(300.0))
        s.add_point((10.0 * math.cos(math.radians(150.0)), 10.0 * math.sin(math.radians(150.0))))
        s.add_constraint("midpoint", ["P1", "A1"])
        s.add_constraint("fix", ["A1.start"])

    editor = _open_sketch(draw)
    editor.begin_drag("A1.end", editor.sketch.point("A1.end"))
    _drag_round(editor.sketch, "A1.end", 300.0, 380.0, drag=editor)
    report = editor.end_drag()
    assert report is not None and report.ok, editor.message
    arc, at = editor.sketch.entities["A1"], editor.sketch.point("P1")
    assert math.degrees(arc.sweep) == pytest.approx(20.0, abs=2.0) and arc.radius == pytest.approx(10.0, abs=1.0)
    middle = (arc.start_angle + arc.end_angle) / 2
    assert math.dist(at, (arc.center[0] + arc.radius * math.cos(middle), arc.center[1] + arc.radius * math.sin(middle))) < 1e-6


@pytest.mark.parametrize(("role", "of", "to"), [("end", 300.0, 400.0), ("start", 0.0, -100.0)])
def test_a_curved_slots_end_dragged_past_its_other_end_leaves_the_slot_whole(sketch_registry, role, of, to):
    """The slot's caps turn half a turn, so they are not taken back with its path and stand a whole turn from it as the drag
    goes on: their own free angles take that up (the item check's row 3, measured). The slot's centre, radius and width
    change no more there than anywhere on the way: its width has no dimension, so a drag may change it a little."""
    from jjcad.plugins.sketch.slot_tools import curved_slot_outline

    def draw(s):
        path, *members = (s.add_arc(c, r, a, b) for c, r, a, b in curved_slot_outline((0.0, 0.0), 40.0, 0.0, math.radians(300.0), 5.0))
        s.add_constraint("slot_arc", [path.id, *(m.id for m in members)])

    editor = _open_sketch(draw)
    s = editor.sketch
    path, outer, inner, cap0, cap1 = next(c for c in s.constraints.values() if c.type == "slot_arc").refs
    editor.begin_drag(f"{path}.{role}", s.point(f"{path}.{role}"))
    for i in range(1, 41):
        a = math.radians(of + (to - of) * i / 40)
        before, width = (s.entities[path].center, s.entities[path].radius), s.entities[cap0].radius
        editor.drag_to((40.0 * math.cos(a), 40.0 * math.sin(a)))
        now = s.entities[path].center, s.entities[path].radius
        assert abs(s.entities[path].sweep) <= TURN and abs(s.entities[cap0].radius - width) < 0.5, (i, width, s.entities[cap0].radius)
        assert math.dist(before[0], now[0]) < 1.0 and abs(before[1] - now[1]) < 1.0, (i, before, now)
        assert math.dist(s.point(f"{cap0}.center"), s.point(f"{path}.start")) < 1e-6 and math.dist(s.point(f"{cap1}.center"), s.point(f"{path}.end")) < 1e-6, i
    report = editor.end_drag()
    assert report is not None and report.ok, editor.message
    s = editor.sketch
    assert 0 < math.degrees(s.entities[path].sweep) < 60.0 and s.entities[path].radius == pytest.approx(40.0, abs=4.0)
    for member in (outer, inner):
        assert s.entities[member].sweep == pytest.approx(s.entities[path].sweep, abs=1e-6)


@pytest.mark.parametrize("beside", [0, 120], ids=["alone", "beside a hundred pieces"])
def test_an_arc_a_solve_winds_is_read_back_within_a_turn_its_middle_with_it(beside):
    """No drag: the arc's end, at 350 degrees, is held on a fixed point at 10, on past its start. Past a hundred pieces a
    solved piece's solver is let go before its geometry is written."""
    s = Sketch()
    s.add_arc((0.0, 0.0), 10.0, 0.0, math.radians(350.0))
    for angle in (10.0, 175.0):
        s.add_point((10.0 * math.cos(math.radians(angle)), 10.0 * math.sin(math.radians(angle))))
    s.add_constraint("fix", ["A1.center"])
    s.add_constraint("fix", ["A1.start"])
    s.add_constraint("fix", ["P1"])
    s.add_constraint("coincident", ["A1.end", "P1"])
    s.add_constraint("midpoint", ["P2", "A1"])
    for i in range(beside):
        s.add_line((100.0 + i, 0.0), (100.0 + i, 5.0))
    report = solve_sketch(s, probe=False)
    assert report.ok, report.message
    assert math.degrees(s.entities["A1"].sweep) == pytest.approx(10.0, abs=1e-6)
    x, y = s.entities["P2"].at
    assert math.degrees(math.atan2(y, x)) == pytest.approx(5.0, abs=1e-6)


def test_a_middle_that_cannot_be_seated_leaves_its_point_where_it_stood(monkeypatch):
    from jjcad.core.sketch import solve as solving

    s = Sketch()
    s.add_arc((0.0, 0.0), 10.0, 0.0, 1.0)
    s.add_point((-10.0, 0.0))
    s.add_constraint("midpoint", ["P1", "A1"])

    class Refuses:
        def solve(self, **_options):
            return type("Result", (), {"status": "failed"})()

    monkeypatch.setattr(solving, "build_backend", lambda *a, **k: Refuses())
    solving._seat_middles(s, {"A1"})
    assert s.point("P1") == (-10.0, 0.0)


# ---------------------------------------------------------------------------- the loops one number sizes


@pytest.mark.parametrize("far", [1e5, -1e5])
def test_an_angle_far_round_is_brought_within_a_turn_at_once(far):
    """An arc whose two angles are both far round and near each other is one small arc: the split took a turn off at a
    time, for ever from 1e17 on. The turns are counted: the angle counts what is added to it."""
    from jjcad.core.sketch import regions

    steps = []

    class Angle(float):
        def __add__(self, other):
            steps.append(other)
            return Angle(float(self) + other)

        def __sub__(self, other):
            steps.append(-other)
            return Angle(float(self) - other)

    angle = regions._norm_angle(Angle(round(far / TURN) * TURN + 1.0))
    assert 0 <= angle < TURN and angle == pytest.approx(1.0, abs=1e-6)
    assert len(steps) <= 1, len(steps)
    assert regions._norm_angle(-1e-18) == 0.0 and regions._norm_angle(0.0) == 0.0 and regions._norm_angle(-1.0) == TURN - 1.0


def test_a_long_slanted_lines_snap_tables_do_not_grow_with_its_area():
    """The snap tables stood a slanted line in every 10 mm cell of its box: 9 million cells and 4.3 s at 30 m."""
    from jjcad.core.sketch.snaps import build_context

    s = Sketch()
    s.add_line((-10000.0, -10000.0), (10000.0, 10000.0))
    s.add_line((0.0, 50.0), (100.0, 50.0))
    context = build_context(s)
    assert len(context.segment_grid.cells) < 20000, len(context.segment_grid.cells)
    for at in ((10000.0, 10000.0), (55.0, 55.0), (-9000.0, -9000.0)):
        assert "L1" in {context.segments[i][0] for i in context.segment_grid.near(at, 1.0)}
    assert "L2" in {context.segments[i][0] for i in context.segment_grid.near((55.0, 50.0), 1.0)}


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
@pytest.mark.parametrize("where", ["knots", "poles"])
def test_an_unclamped_curve_with_a_number_that_is_none_is_left_for_the_check_to_name(where, bad):
    """Its ends are not clamped, so it would go to OCCT to be clamped, in the app's own process, before the rule is asked."""
    data = {
        "id": "B1",
        "type": "bspline",
        "linetype": "normal",
        "poles": [[0.0, 0.0], [5.0, 9.0], [9.0, 1.0], [14.0, 3.0]],
        "knots": [float(i) for i in range(8)],
        "mults": [1] * 8,
        "degree": 3,
    }
    if where == "knots":
        data["knots"][3] = bad
    else:
        data["poles"][1][0] = bad
    said = Sketch.from_params(params_with(data)).check()
    assert said and any(words.startswith("B1 holds a number that is not finite") for words in said), said


def test_the_sketch_the_check_reads_is_left_as_it_was():
    data = damaged("open", _set("degree", 0))
    params = params_with(data)
    before = copy.deepcopy(params)
    s = Sketch.from_params(params)
    s.check()
    assert params == before and s.to_params()["entities"] == before["entities"]


def test_a_sketch_whose_arc_is_sound_solves_as_before():
    s = Sketch()
    s.add_arc((0.0, 0.0), 10.0, 0.3, 0.3 + math.radians(300.0))
    assert solve_sketch(s).ok and s.entities["A1"].start_angle == pytest.approx(0.3) and s.entities["A1"].sweep == pytest.approx(math.radians(300.0))
