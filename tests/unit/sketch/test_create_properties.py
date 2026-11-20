"""Phase 2.5 item E20 (c): a Hypothesis property over the typed create operations (``plugins/sketch/create_ops``).

Line, the rectangles, circles, arcs, ellipse, polygons, slots, spline, point and text are each run through
``Session.execute`` on a session with no window, with places, typed values and options drawn at random: coordinates
on a coarse grid (so places coincide and entities touch), far out, a hair apart and wholly wild; values that read,
that do not and that the sketch cannot meet; joints to points that exist and to names that do not. Whatever is
asked:

- ``execute`` answers, it never raises;
- an input that is **accepted** gives a valid entity: one undo step; the ids it reports are in the sketch and are
  new, and every id that was there is still there; every number of the sketch is finite; the solve holds (the working
  copy's report is ok and a fresh solve of the committed params reads the same status and freedoms); nothing names
  what is not there; undo gives back exactly the params it replaced and redo exactly what it made, the same ids;
- an input that is **refused** changes nothing in the document: the design as it would be saved, the open sketch's
  working copy and the undo list are as they were, and the refusal has its code and its sentence.

Two profiles, as the editor's property test has (``JJCAD_PROPERTY_PROFILE``): ``short`` in the suite, the same
examples every run; ``deep`` for the property step run by event (``tools/nightly.py --only property``, decision 333),
random and many more, its failing examples kept in ``.hypothesis/``.
"""

from __future__ import annotations

import copy
import math
import os
from pathlib import Path

import pytest
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from hypothesis.database import DirectoryBasedExampleDatabase

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch.create_ops import OPERATIONS
from tests.unit.sketch.test_modify_random_order import dangling

REPO = Path(__file__).resolve().parents[3]
DEEP = os.environ.get("JJCAD_PROPERTY_PROFILE", "short") == "deep"
QUIET = [HealthCheck.too_slow, HealthCheck.filter_too_much, HealthCheck.function_scoped_fixture, HealthCheck.data_too_large]
SETTINGS = (
    settings(max_examples=400, deadline=None, database=DirectoryBasedExampleDatabase(str(REPO / ".hypothesis")), suppress_health_check=QUIET)
    if DEEP
    else settings(max_examples=40, deadline=None, derandomize=True, database=None, suppress_health_check=QUIET)
)

COMMANDS = [*OPERATIONS, "sketch.text"]
# how many places each operation takes (the tangent ones and Text aside, which need more than places)
PLACES = {
    "sketch.line": 2, "sketch.rectangle": 2, "sketch.rectangle.3point": 3, "sketch.rectangle.center": 2, "sketch.circle": 2, "sketch.circle.2point": 2,
    "sketch.circle.3point": 3, "sketch.arc": 3, "sketch.arc.center": 2, "sketch.ellipse": 3, "sketch.polygon": 2, "sketch.polygon.inscribed": 2,
    "sketch.polygon.edge": 3, "sketch.slot": 3, "sketch.slot.overall": 3, "sketch.slot.center_point": 3, "sketch.slot.3point_arc": 4,
    "sketch.slot.center_point_arc": 4, "sketch.spline": 3, "sketch.point": 1,
}  # fmt: skip
NEEDS = {**PLACES, "sketch.arc.tangent": 2, "sketch.circle.2tangent": 1, "sketch.circle.3tangent": 3, "sketch.text": 2}
GRID = st.integers(-8, 8).map(lambda v: v * 5.0)
COORD = st.one_of(
    GRID,
    GRID,
    GRID,
    st.floats(-200, 200, allow_nan=False),
    GRID.map(lambda v: v + 1e-10),  # a hair off a grid place: under every tolerance
    st.sampled_from((0.0, 1e-9, -1e-7, 1e6, -1e9, 1e15, 1e300, -1.7e308, 5e-324)),
)
WILD = st.sampled_from((float("nan"), float("inf"), float("-inf"), "ten", None, [1.0], True))
VALUE = st.sampled_from(("5", "8", "12.5", "20", "40", "90", "0", "-3", "0.00000001", "1e400", "2 in", "abc", "", "1/0", "L1", "45 deg", "400"))
PICK = st.integers(0, 10**6)
ROLE = st.sampled_from(("start", "end", "center", "p0", "corner", "nowhere"))


@st.composite
def a_place(draw):
    """One place, its handles still numbers: ``resolve`` turns them into names of what the sketch holds then."""
    kind = draw(st.sampled_from(("at", "at", "at", "at", "joins", "joins", "on", "gone", "snap", "wild", "empty")))
    x, y = draw(COORD), draw(COORD)
    if kind == "at":
        return {"at": [x, y]}
    if kind == "joins":
        return {"joins": (draw(PICK), draw(ROLE)), **({"at": [x, y]} if draw(st.booleans()) else {})}
    if kind == "on":
        return {"on": draw(PICK), "at": [x, y]}
    if kind == "gone":
        return draw(st.sampled_from(({"joins": "L99.end"}, {"on": "C77", "at": [x, y]}, {"at": [x, y], "snap": "midpoint", "ref": "L98"})))
    if kind == "snap":
        snap = draw(st.sampled_from(("horizontal", "vertical", "midpoint", "grid", "tangent", "parallel", "nonsense")))
        return {"at": [x, y], "snap": snap, "refs": [draw(PICK)], "group": draw(st.sampled_from(("object", "tracking", "grid")))}
    if kind == "wild":
        return {"at": [draw(st.one_of(COORD, WILD)), draw(st.one_of(COORD, WILD))]}
    return {}


GOOD_VALUE = st.sampled_from(("5", "8", "12.5", "20", "40"))
FREE = st.tuples(st.one_of(GRID, st.floats(-60, 60, allow_nan=False)), st.one_of(GRID, st.floats(-60, 60, allow_nan=False)))


@st.composite
def a_sound_operation(draw):
    """An operation asked as a user or a script would: the places it takes, each a free place or a joint to a point
    that is there, sometimes a typed value. Most are accepted; places that coincide still refuse some."""
    command = draw(st.sampled_from(COMMANDS))
    schema = OPERATIONS[command][1]["properties"] if command in OPERATIONS else {}
    places = []
    for n in range(NEEDS[command]):
        x, y = draw(FREE)
        joins = draw(st.integers(0, 5)) == 0 or (command == "sketch.arc.tangent" and n == 0)
        places.append({"joins": (draw(PICK), "start")} if joins else {"at": [x, y]})
    params: dict = {"points": places}
    keys = sorted(schema.get("values", {}).get("properties", {}))
    if keys and draw(st.integers(0, 2)) == 0:
        params["values"] = {draw(st.sampled_from(keys)): draw(GOOD_VALUE)}
    if "sweep" in schema:
        params["sweep"] = draw(st.sampled_from((90.0, -90.0, 200.0, -300.0)))
    if "sides" in schema:
        params["sides"] = draw(st.sampled_from((3, 5, 6)))
    if "lines" in schema:
        params["lines"] = draw(st.lists(PICK, min_size=NEEDS[command] + 1 if command.endswith("2tangent") else 3, max_size=3, unique=True))
    if command == "sketch.text":
        params.update(text="JJ", height=draw(GOOD_VALUE))
    if draw(st.integers(0, 4)) == 0:
        params["linetype"] = draw(st.sampled_from(("construction", "centerline")))
    return command, params


@st.composite
def a_wild_operation(draw):
    """An operation asked with anything at all: any number of places of any kind, values that do not read, options out
    of range, a parameter it does not have. Most are refused."""
    command = draw(st.sampled_from(COMMANDS))
    schema = OPERATIONS[command][1]["properties"] if command in OPERATIONS else {}
    params: dict = {"points": draw(st.lists(a_place(), min_size=0, max_size=5))}
    keys = sorted(schema.get("values", {}).get("properties", {}))
    if keys and draw(st.booleans()):
        params["values"] = {key: draw(VALUE) for key in draw(st.lists(st.sampled_from(keys), unique=True, max_size=len(keys)))}
    if draw(st.integers(0, 3)) == 0:
        params["linetype"] = draw(st.sampled_from(("normal", "construction", "centerline", "dotted")))
    if draw(st.integers(0, 3)) == 0:
        params["scale"] = draw(st.sampled_from((0.05, 0.5, 4.0, 0.0, -1.0, 1e-12)))
    if "sides" in schema and draw(st.booleans()):
        params["sides"] = draw(st.sampled_from((3, 4, 6, 8, 64, 2, 65, 0)))
    if "sweep" in schema and draw(st.booleans()):
        params["sweep"] = draw(st.sampled_from((90.0, -90.0, 180.0, 359.0, 360.0, 0.0, 720.0, -1e-9, float("nan"))))
    if "closed" in schema and draw(st.booleans()):
        params["closed"] = draw(st.booleans())
    if "lines" in schema:
        params["lines"] = draw(st.lists(PICK, max_size=3))
    if "curve" in schema and draw(st.booleans()):
        params["curve"] = draw(PICK)
    if "tangent_to" in schema and draw(st.integers(0, 3)) == 0:
        params["tangent_to"] = draw(PICK)
    if command == "sketch.text":
        params["text"] = draw(st.sampled_from(("JJ", "A b", "", "x\ny")))
        params["height"] = draw(VALUE)
    if draw(st.integers(0, 9)) == 0:
        params["mistyped"] = 1
    return command, params


an_operation = st.one_of(a_sound_operation(), a_sound_operation(), a_wild_operation())


def resolve(sketch, params: dict) -> dict:
    """The drawn parameters with every pick turned into the name of something the sketch holds now (or of nothing,
    where it holds nothing)."""
    ids = sorted(sketch.entities)
    lines = [i for i in ids if sketch.entities[i].type == "line"]

    def entity(pick: int, among=ids) -> str:
        return among[pick % len(among)] if among else "L1"

    def place(value: dict) -> dict:
        out = dict(value)
        if isinstance(out.get("joins"), tuple):
            pick, role = out["joins"]
            eid = entity(pick)
            roles = sorted(sketch.entities[eid].points()) if eid in sketch.entities else []
            out["joins"] = f"{eid}.{roles[pick % len(roles)]}" if roles and role != "nowhere" else f"{eid}.{role}"
        if isinstance(out.get("on"), int):
            out["on"] = entity(out["on"])
        if "refs" in out:
            out["refs"] = [entity(r) if isinstance(r, int) else r for r in out["refs"]]
        return out

    out = {**params, "points": [place(p) for p in params["points"]]}
    if "lines" in out:
        out["lines"] = [entity(p, lines or ids) if isinstance(p, int) else p for p in out["lines"]]
    for key in ("curve", "tangent_to"):
        if isinstance(out.get(key), int):
            out[key] = entity(out[key])
    return out


def numbers(value):
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from numbers(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from numbers(v)


def same(a, b) -> bool:
    """Two sketches' params alike: the same keys, ids, texts and counts, each number within a millionth of a
    millimetre (the open sketch's working copy is solved once more after a commit, and a slot's arc centre has been
    seen to move in its last digit: 10.001997068451487 against 10.00199706845149)."""
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or a is None:
        return a == b
    if isinstance(a, (int, float)):
        return isinstance(b, (int, float)) and math.isclose(a, b, rel_tol=0.0, abs_tol=1e-6)
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


def check_one(session: Session, command: str, drawn: dict) -> bool:
    """Run one create operation and hold it to the property; whether it was accepted."""
    editor = session.active_sketch
    params = resolve(editor.sketch, drawn)
    asked = f"{command} {params!r}"
    design = copy.deepcopy(session.document.serialize())
    working = copy.deepcopy(editor.sketch.to_params())
    committed = copy.deepcopy(editor.feature.params)
    depth, ids, dirty = session.undo.depth, set(editor.sketch.entities), session.dirty
    result = session.execute(command, copy.deepcopy(params))  # it answers: an exception here fails the property
    sketch = editor.sketch
    if not result.ok:
        assert result.error is not None and result.error.code and result.error.message, f"a refusal with no code or no sentence: {asked}"
        assert session.undo.depth == depth, f"a refused operation left an undo step: {asked} ({result.error.code})"
        assert session.dirty == dirty, f"a refused operation marked the design changed: {asked} ({result.error.code})"
        assert session.document.serialize() == design, f"a refused operation changed the design: {asked} ({result.error.code}: {result.error.message})"
        assert sketch.to_params() == working, f"a refused operation changed the open sketch: {asked} ({result.error.code}: {result.error.message})"
        return False
    added = list(result.value["added"])
    assert session.undo.depth == depth + 1, f"an accepted operation made {session.undo.depth - depth} undo steps: {asked}"
    assert added and set(added) <= set(sketch.entities) and not set(added) & ids, (
        f"the ids it says it added ({added}) are not new entities of the sketch: {asked}"
    )
    assert ids <= set(sketch.entities), f"entities went ({sorted(ids - set(sketch.entities))}): {asked}"
    made = copy.deepcopy(editor.feature.params)
    assert same(sketch.to_params(), made), f"the open sketch is not what was committed: {asked}"
    wrong = [n for n in numbers(made) if not math.isfinite(n)]
    assert not wrong, f"the sketch holds {wrong[:3]}: {asked}"
    report = editor.report
    assert report.status == "ok", f"an accepted operation left the solve {report.status} ({report.message}): {asked}"
    fresh = solve_sketch(Sketch.from_params(copy.deepcopy(made)))
    assert (fresh.status, fresh.dof) == (report.status, report.dof), (
        f"a fresh solve of the committed sketch reads {fresh.status} {fresh.dof}, the editor {report.status} {report.dof}: {asked}"
    )
    problems = [p for p in dangling(sketch) if not p.endswith((" names axis:x", " names axis:y"))]  # the sketch's own axes are always there
    assert not problems, f"{problems}: {asked}"
    assert session.do_undo() is not None and editor.feature.params == committed, f"undo did not give back the sketch it replaced: {asked}"
    assert session.do_redo() is not None and editor.feature.params == made, f"redo did not make the same sketch, ids and all: {asked}"
    assert same(editor.sketch.to_params(), made)
    return True


@SETTINGS
@given(operations=st.lists(an_operation, min_size=1, max_size=6))
def test_a_create_operation_gives_a_valid_entity_or_changes_nothing(registry, operations):
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    accepted = sum(check_one(session, command, drawn) for command, drawn in operations)
    event(f"accepted {accepted} of {len(operations)}")  # shown by --hypothesis-show-statistics


def test_the_property_meets_accepted_and_refused_inputs_of_every_operation(registry):
    """The property is not empty: on a plain input every operation is accepted, and each is refused on a place that
    names nothing (a strategy that only ever drew refusals would pass the property and prove nothing)."""
    places = [{"at": [0.0, 0.0]}, {"at": [30.0, 6.0]}, {"at": [22.0, 14.0]}, {"at": [10.0, 25.0]}]
    accepted = set()
    for command, count in PLACES.items():
        session = Session(registry)
        assert session.execute("sketch.create", {"plane": "XY"}).ok
        extra = {"sweep": 90.0} if command in ("sketch.arc.center", "sketch.slot.center_point_arc") else {}
        if check_one(session, command, {"points": places[:count], **extra}):
            accepted.add(command)
        assert not check_one(session, command, {"points": [{"joins": "L99.end"}, *places[1:count]]}), f"{command} took a joint to a point that is not there"
        if count > 1:  # every place the same place: nothing can be made of them
            assert not check_one(session, command, {"points": [places[2]] * count, **extra}), f"{command} made something of {count} places that are one place"
    assert accepted == set(PLACES), f"not accepted on plain places: {sorted(set(PLACES) - accepted)}"
    # the four that need more than places: each on a triangle of three lines (L1 along the bottom, L2 up the right, L3 back)
    needing = {
        "sketch.arc.tangent": {"points": [{"joins": "L1.end"}, {"at": [50.0, 12.0]}]},
        "sketch.circle.2tangent": {"points": [{"at": [12.0, 5.0]}], "lines": ["L1", "L3"]},
        "sketch.circle.3tangent": {"points": [{"at": [20.0, 0.0]}, {"at": [30.0, 15.0]}, {"at": [10.0, 15.0]}], "lines": ["L1", "L2", "L3"]},
        "sketch.text": {"points": [{"at": [0.0, -30.0]}, {"at": [40.0, -10.0]}], "text": "JJ", "height": "5"},
    }
    for command, params in needing.items():
        session = Session(registry)
        assert session.execute("sketch.create", {"plane": "XY"}).ok
        for a, b in (((0.0, 0.0), (40.0, 0.0)), ((40.0, 0.0), (20.0, 30.0)), ((20.0, 30.0), (0.0, 0.0))):
            assert check_one(session, "sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]})
        assert check_one(session, command, params), f"{command} was refused on a plain input"
        gone = (
            {**params, "points": [{"joins": "L99.end"}, *params["points"][1:]]} if command != "sketch.circle.2tangent" else {**params, "lines": ["L1", "L99"]}
        )
        assert not check_one(session, command, gone), f"{command} took a name that is not there"
    assert set(PLACES) | set(needing) == set(COMMANDS), "an operation was added: give it its plain input here"
