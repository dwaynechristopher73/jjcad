"""The model checks itself (Phase 2.5 item E25, decision 358; the sketch's reach, decision 365).

``Sketch.check()`` and ``Document.check()`` say in plain sentences what is wrong inside a design: each sentence is
seen here on a made design that breaks its rule. The open refuses a design that is wrong inside, with ``file.check``
and its sentences, the file as it was; every design file the repository holds still opens. A command that would put a
place or a size of a sketch past 1e8 mm from its origin is refused before anything changes, with ``sketch.reach``.
The switch ``JJCAD_CHECKS`` checks the design after each commit, undo and redo, and its cost at 50 and 400 entities
is printed (for the planner chat). Every file is written inside the test's own folder (invariant 7).
"""

from __future__ import annotations

import json
import math
import re
import os
import time
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from jjcad.core import fileformat
from jjcad.core.commands import Command, SetFeatureParams
from jjcad.core.document import Document, missing_feature
from jjcad.core.errors import code_of
from jjcad.core.session import CHECKS, Session
from jjcad.core.sketch.check import REACH_WORDS, past_reach, refuse_past_reach
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Constraint, Dimension, Line, Sketch, SketchError

DATA = Path(__file__).resolve().parents[1] / "data"
NAN, INF = float("nan"), float("inf")
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))


@pytest.fixture
def builtins():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry

    registry.clear()
    manager = PluginManager(registry)
    manager.discover_builtin()
    yield registry
    manager.unload_all()
    registry.clear()


def base() -> Sketch:
    """Two joined lines with a dimension: nothing wrong."""
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (20.0, 0.0))
    sketch.add_line((20.0, 0.0), (20.0, 10.0))
    sketch.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 20.0)
    return sketch


def put(sketch: Sketch, item: Any) -> None:
    """An item put straight into its table (as a fault would), its id's counter kept ahead so only the break shows."""
    table = sketch.constraints if isinstance(item, Constraint) else sketch.dimensions if isinstance(item, Dimension) else sketch.entities
    table[item.id] = item
    sketch.note_id(item.id)


def pattern(refs: list[str], centre: str) -> Constraint:
    return Constraint("K2", "pattern", refs, params={"kind": "circular", "seeds": 1, "instances": [1], "center": centre})


def far_beacon(sketch: Sketch) -> None:
    """A point of a kind no add-on loaded names, far out: its place named plainly though its kind's spec is unknown."""
    beacon = Line("L3", start=(0.0, 0.0), end=(2e8, 0.0))
    beacon.type = "beacon"
    put(sketch, beacon)


def far_spline(sketch: Sketch) -> None:
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 5.0), (20.0, 0.0)])
    spline.poles[1] = (3e8, 0.0)


SKETCH_RULES: list[tuple[str, Callable[[Sketch], None], str]] = [
    (
        "a constraint naming nothing",
        lambda s: put(s, Constraint("K2", "parallel", ["L1", "L9"])),
        "K2 (a parallel constraint) names L9, which is not in the sketch.",
    ),
    (
        "a point a curve does not have",
        lambda s: put(s, Dimension("d2", "radius", ["L1.center"], 5.0)),
        "d2 (a radius dimension) names L1.center, but L1 has no point called 'center'.",
    ),
    (
        "a pattern's centre naming nothing",
        lambda s: put(s, pattern(["L1", "L2", "L2.end"], "L7.end")),
        "The settings of K2 (a pattern) name L7.end, which is not in the sketch.",
    ),
    (
        "an id past its counter",
        lambda s: s.entities.__setitem__("L7", Line("L7", start=(0.0, 0.0), end=(1.0, 1.0))),
        "L7 is numbered past the highest L number the sketch has given (2), so a new one could be given an id in use.",
    ),
    (
        "an id given twice",
        lambda s: s.constraints.__setitem__("L1", Constraint("L1", "horizontal", ["L2"])),
        "L1 is the id of both an entity and a constraint.",
    ),
    ("a place that is not finite", lambda s: setattr(s.entities["L1"], "end", (NAN, 0.0)), "L1 holds a number that is not finite in its end (nan)."),
    ("a dimension's value that is not finite", lambda s: setattr(s.dimensions["d1"], "value", INF), "d1 holds a number that is not finite in its value (inf)."),
    (
        "a constraint's setting that is not finite",
        lambda s: setattr(s.constraints["K1"], "params", {"distance": NAN}),
        "K1 holds a number that is not finite in its settings (nan).",
    ),
    (
        "a constraint with too few members",
        lambda s: put(s, Constraint("K2", "symmetric", ["L1.start", "L2.end"])),
        "K2 (a symmetric constraint) has 2 members where it takes 3.",
    ),
    (
        "a dimension with too many members",
        lambda s: put(s, Dimension("d2", "radius", ["L1", "L2"], 5.0)),
        "d2 (a radius dimension) has 2 members where it takes 1.",
    ),
    (
        "a polygon of two sides",
        lambda s: put(s, Constraint("K2", "polygon", ["L1.start", "L1", "L2"])),
        "K2 (a polygon) has 3 members where it takes a centre and at least three sides.",
    ),
    (
        "an offset link with a copy too many",
        lambda s: put(s, Constraint("K2", "offset", ["L1", "L2"], params={"sources": 1, "of": [0, 0]})),
        "K2 (an offset) has 2 members for 1 source curve and 2 copies.",
    ),
    ("a pattern short of a member", lambda s: put(s, pattern(["L1", "L2"], "L2.end")), "K2 (a pattern) has 2 members for 1 seed and 1 instance."),
    ("a constraint of no known kind", lambda s: put(s, Constraint("K2", "glued", ["L1"])), "K2 is a constraint of a kind JJ CAD does not have ('glued')."),
    ("a dimension of no known kind", lambda s: put(s, Dimension("d2", "weight", ["L1"], 1.0)), "d2 is a dimension of a kind JJ CAD does not have ('weight')."),
    (
        "a point past the reach",
        lambda s: setattr(s.entities["L2"], "end", (20.0, 2e8)),
        f"L2's end lies 200,000,000 mm from the sketch's origin, {REACH_WORDS}.",
    ),
    ("a radius past the reach", lambda s: s.add_circle((0.0, 0.0), 2e8), f"C1's radius of 200,000,000 mm is {REACH_WORDS}."),
    ("a length past the reach", lambda s: s.add_line((-0.75e8, 5.0), (0.75e8, 5.0)), f"L3's length of 150,000,000 mm is {REACH_WORDS}."),
    ("a dimension's value past the reach", lambda s: setattr(s.dimensions["d1"], "value", 2e8), f"d1's value of 200,000,000 mm is {REACH_WORDS}."),
    (
        "a text height past the reach",
        lambda s: s.add_text((0.0, 0.0), (10.0, 5.0), "J", {"height": 2e8}),
        f"T1's text height of 200,000,000 mm is {REACH_WORDS}.",
    ),
    ("a spline's control point past the reach", far_spline, f"S1's control point 2 lies 300,000,000 mm from the sketch's origin, {REACH_WORDS}."),
    ("an ellipse's half-axis past the reach", lambda s: s.add_ellipse((0.0, 0.0), 2e8, 1.0, 0.0), f"E1's major radius of 200,000,000 mm is {REACH_WORDS}."),
    ("a far point of a kind no add-on loaded names", far_beacon, f"L3's end lies 200,000,000 mm from the sketch's origin, {REACH_WORDS}."),
    (
        "an offset link's settings that do not read",
        lambda s: put(s, Constraint("K2", "offset", ["L1", "L2"], params={"sources": "two"})),
        "The settings of K2 (an offset) do not read.",
    ),
    (
        "a pattern's settings that do not read",
        lambda s: put(s, Constraint("K2", "pattern", ["L1", "L2", "L2.end"])),
        "The settings of K2 (a pattern) do not read.",
    ),
]


def test_a_sketch_with_nothing_wrong_has_no_sentence():
    assert base().check() == []


@pytest.mark.parametrize("words, brake, sentence", SKETCH_RULES, ids=[r[0] for r in SKETCH_RULES])
def test_each_rule_of_the_sketch_check_is_said_on_a_sketch_that_breaks_it(builtins, words, brake, sentence):
    sketch = base()
    brake(sketch)
    assert sentence in sketch.check(), (words, sketch.check())


def made_design(builtins: Any) -> Document:
    """A parameter, a box and the base sketch, built: nothing wrong."""
    document = Document()
    document.parameters["W"] = {"expr": "20 mm", "value": 20.0, "unit": "mm", "comment": ""}
    document.add_feature(builtins.feature_type("Box")(document.next_feature_name("Box"), {"length": 40.0, "width": "W", "height": 10.0}))
    sketch = base()
    sketch.dimensions.clear()
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 20.0, dimension_id=document.allocate_dimension_id())
    document.add_feature(builtins.feature_type("Sketch")(document.next_feature_name("Sketch"), sketch.to_params()))
    document.regenerate()
    return document


def sketch_params(document: Document, change: Callable[[Sketch], None], index: int = 1) -> dict[str, Any]:
    sketch = Sketch.from_params(document.features[index].params)
    change(sketch)
    return sketch.to_params()


DESIGN_RULES: list[tuple[str, Callable[[Document, Any], None], str, bool]] = [
    (
        "two features of one name",
        lambda d, r: d.features.append(r.feature_type("Box")("Box1", {"length": 1.0, "width": 1.0, "height": 1.0})),
        "Two features are named Box1.",
        False,
    ),
    ("a body made twice", lambda d, r: setattr(d.features[1], "body_ids", ["Body1"]), "Body1 is made by both Box1 and Sketch1.", False),
    (
        "a body past its counter",
        lambda d, r: setattr(d.features[0], "body_ids", ["Body5"]),
        "Box1's Body5 is numbered past the highest body number the design has given (1).",
        False,
    ),
    (
        "a d-number in two sketches",
        lambda d, r: d.features.append(r.feature_type("Sketch")("Sketch2", d.features[1].params)),
        "d1 is a dimension of both Sketch1 and Sketch2.",
        False,
    ),
    (
        "a d-number past its counter",
        lambda d, r: setattr(d, "dimension_counter", 0),
        "Sketch1's d1 is numbered past the highest d-number the design has given (0).",
        False,
    ),
    (
        "a sketch's count past the design's mark",
        lambda d, r: d.id_marks.__setitem__("Sketch1", {"L": 1}),
        "Sketch1 has given L numbers up to 2, past the design's mark for it (1), which an undo could then give again.",
        False,
    ),
    (
        "a parameter that is not finite",
        lambda d, r: d.parameters["W"].__setitem__("value", INF),
        "The parameter W holds a number that is not finite in its value (inf).",
        False,
    ),
    (
        "a feature's value that is not finite",
        lambda d, r: d.features[0].params.__setitem__("length", NAN),
        "Box1 holds a number that is not finite in its length (nan).",
        False,
    ),
    (
        "a sketch's own sentence",
        lambda d, r: setattr(d.features[1], "params", sketch_params(d, lambda s: setattr(s.entities["L1"], "end", (NAN, 0.0)))),
        "Sketch1: L1 holds a number that is not finite in its end (nan).",
        False,
    ),
    (
        "a sketch that does not read",
        lambda d, r: d.features[1].params["entities"][0].__setitem__("type", "bogus"),
        "Sketch1 does not read: Entity L1 has the type 'bogus', which is not known (the add-on that draws it is not loaded)",
        False,
    ),
    ("a body the rebuild did not make", lambda d, r: d.features[0].body_ids.append("Body2"), "Box1 makes Body2, which the rebuilt design does not have.", True),
    ("a fault after a placeholder", lambda d, r: placeholder_first(d), "Sketch1: L1 holds a number that is not finite in its end (nan).", False),
    ("a fault after a sketch that does not read", lambda d, r: unreadable_then_box(d, r), "Box2 holds a number that is not finite in its length (nan).", False),
    (
        "a d-number past its counter after another name",
        lambda d, r: another_name_first(d),
        "Sketch1's d1 is numbered past the highest d-number the design has given (0).",
        False,
    ),
    (
        "a sketch with no mark at all",
        lambda d, r: d.id_marks.pop("Sketch1"),
        "Sketch1 has given L numbers up to 2, past the design's mark for it (0), which an undo could then give again.",
        False,
    ),
    ("a body missing after a suppressed feature", lambda d, r: suppressed_first(d, r), "Box1 makes Body2, which the rebuilt design does not have.", True),
]


def placeholder_first(document: Document) -> None:
    """A placeholder ahead of the rest, then a fault after it: the placeholder is passed over, the rest still checked."""
    document.features.insert(0, missing_feature({"type": "Spacer", "name": "Spacer1", "params": {"gap": 2.0}}))
    document.features[2].params = sketch_params(document, lambda s: setattr(s.entities["L1"], "end", (NAN, 0.0)), index=2)


def unreadable_then_box(document: Document, registry: Any) -> None:
    """A sketch that does not read, then a box whose value is not finite: both named."""
    document.features[1].params["entities"][0]["type"] = "bogus"
    document.features.append(registry.feature_type("Box")("Box2", {"length": NAN, "width": 1.0, "height": 1.0}))


def another_name_first(document: Document) -> None:
    """A dimension whose id is no d-number, ahead of a d-number past the design's counter."""

    def change(sketch: Sketch) -> None:
        sketch.dimensions.clear()
        sketch.add_dimension("distance", ["L1.start", "L1.end"], 20.0, dimension_id="w1")
        sketch.add_dimension("distance", ["L2.start", "L2.end"], 10.0, dimension_id="d1")

    document.features[1].params = sketch_params(document, change)
    document.dimension_counter = 0


def suppressed_first(document: Document, registry: Any) -> None:
    """A suppressed box ahead of a box missing a body: the suppressed one passed over, the other named."""
    hidden = registry.feature_type("Box")("Box9", {"length": 1.0, "width": 1.0, "height": 1.0})
    hidden.suppressed = True
    document.features.insert(0, hidden)
    document.features[1].body_ids.append("Body2")


def test_a_design_with_nothing_wrong_has_no_sentence(builtins):
    assert made_design(builtins).check() == []


@pytest.mark.parametrize("words, brake, sentence, built", DESIGN_RULES, ids=[r[0] for r in DESIGN_RULES])
def test_each_rule_of_the_design_check_is_said_on_a_design_that_breaks_it(builtins, words, brake, sentence, built):
    document = made_design(builtins)
    brake(document, builtins)
    assert sentence in document.check(built=built), (words, document.check(built=built))


# -- the open -----------------------------------------------------------------------------------------------------


def rewrite_history(path: Path, change: Callable[[dict[str, Any]], None]) -> None:
    """A saved design's history changed as a fault or another program might leave it (JSON allows NaN)."""
    with zipfile.ZipFile(path) as zf:
        entries = {name: zf.read(name) for name in zf.namelist()}
    history = json.loads(entries["history.json"])
    change(history)
    entries["history.json"] = json.dumps(history).encode("utf-8")
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)


def test_an_opened_file_with_a_number_that_is_not_finite_is_refused_with_its_sentences_and_left_as_it_was(builtins, tmp_path):
    path = tmp_path / "nan.jjcad"
    fileformat.save(made_design(builtins), path)
    rewrite_history(path, lambda h: h["features"][1]["params"]["entities"][0].__setitem__("end", [NAN, 0.0]))
    before = path.read_bytes()
    with pytest.raises(fileformat.FileFormatError) as caught:
        fileformat.load(path)
    assert code_of(caught.value) == "file.check"
    assert str(caught.value) == "nan.jjcad was not opened: the design in it is wrong inside. Sketch1: L1 holds a number that is not finite in its end (nan)."
    assert path.read_bytes() == before, "the file is as it was"
    session = Session(builtins)
    result = session.execute("file.open", {"path": str(path)})
    assert not result.ok and result.error.code == "file.check" and "L1 holds a number that is not finite" in result.error.message
    assert session.document.path is None and session.document.features == [], "the design open before stays open"


def test_a_file_whose_rebuild_leaves_a_feature_without_its_body_is_refused(builtins, tmp_path):
    document = made_design(builtins)
    document.features[0].body_ids.append("Body2")
    document.body_counter = 2
    path = tmp_path / "bodies.jjcad"
    fileformat.save(document, path)
    with pytest.raises(fileformat.FileFormatError) as caught:
        fileformat.load(path)
    assert code_of(caught.value) == "file.check" and "Box1 makes Body2, which the rebuilt design does not have." in str(caught.value)


@pytest.mark.parametrize("path", sorted(DATA.glob("*.jjcad")), ids=lambda p: p.name)
def test_every_design_file_the_repository_holds_still_opens_with_nothing_wrong(builtins, path):
    assert fileformat.load(path).check() == []


# -- the reach: refused before anything changes ------------------------------------------------------------------------

SKETCH = [["sketch.create", {"plane": "XY"}]]
LINE = ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}]
DIMENSION = ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}]
REACH_ASKS: list[tuple[str, list[list[Any]], str, dict[str, Any]]] = [
    ("a circle 1e9 mm out (E23's walk)", SKETCH, "sketch.circle", {"points": [{"at": [1e9, 0.0]}, {"at": [1e9 + 5.0, 0.0]}]}),
    ("a circle of radius 2e8 mm", SKETCH, "sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [2e8, 0.0]}]}),
    ("a centre-point arc 1e9 mm out", SKETCH, "sketch.arc.center", {"points": [{"at": [1e9, 0.0]}, {"at": [1e9 + 10.0, 0.0]}], "sweep": 90.0}),
    ("a line 2e8 mm long", SKETCH, "sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [2e8, 0.0]}]}),
    ("a dimension set to 2e8 mm", [*SKETCH, LINE, DIMENSION], "sketch.dimension.set", {"dimension": "d1", "value": "200000000"}),
    (
        "a parameter that drives a dimension past it",
        [
            *SKETCH,
            LINE,
            DIMENSION,
            ["parameters.set", {"name": "W", "expression": "20 mm"}],
            ["sketch.dimension.set", {"dimension": "d1", "value": "W"}],
            ["sketch.finish", {}],
        ],
        "parameters.set",
        {"name": "W", "expression": "200000000 mm"},
    ),
    ("a point dragged past it", [*SKETCH, LINE], "sketch.drag", {"item": "L1.end", "start": [20.0, 0.0], "path": [[3e8, 0.0]]}),
    (
        "a point let go on a point, its join stretching a line past it",
        [
            *SKETCH,
            ["sketch.line", {"points": [{"at": [-9e7, 0.0]}, {"at": [-9e7 + 20.0, 0.0]}]}],
            ["sketch.line", {"points": [{"at": [9e7, 5.0]}, {"at": [9e7 + 10.0, 5.0]}]}],
            ["sketch.constraint.fix", {"refs": ["L1.start"]}],
            ["sketch.constraint.fix", {"refs": ["L2"]}],
        ],
        "sketch.drag",
        {"item": "L1.end", "start": [-9e7 + 20.0, 0.0], "path": [[0.0, 2.0], [9e7, 5.0]], "scale": 0.5},
    ),
    (
        "a coincident that stretches a line past it",
        [
            *SKETCH,
            ["sketch.line", {"points": [{"at": [-9e7, 0.0]}, {"at": [-9e7 + 20.0, 0.0]}]}],
            ["sketch.line", {"points": [{"at": [9e7, 5.0]}, {"at": [9e7 + 10.0, 5.0]}]}],
            ["sketch.constraint.fix", {"refs": ["L1.start"]}],
            ["sketch.constraint.fix", {"refs": ["L2"]}],
        ],
        "sketch.constraint.coincident",
        {"refs": ["L1.end", "L2.start"]},
    ),
    ("a dimension whose value is past it", [*SKETCH, LINE], "sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"], "value": "150000000"}),
    (
        "a dimension measuring a distance past it",
        [*SKETCH, ["sketch.point", {"points": [{"at": [-9e7, 0.0]}]}], ["sketch.point", {"points": [{"at": [9e7, 0.0]}]}]],
        "sketch.dimension",
        {"type": "distance", "refs": ["P1", "P2"]},
    ),
    ("a move past it", [*SKETCH, LINE], "sketch.move", {"items": ["L1"], "type": "translate", "dx": 2e8, "dy": 0}),
    ("a scale past it", [*SKETCH, LINE], "sketch.scale", {"items": ["L1"], "point": "L1.start", "factor": 1e7}),
    (
        "a pattern past it",
        [*SKETCH, ["sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [5.0, 0.0]}]}]],
        "sketch.pattern.rectangular",
        {"items": ["C1"], "direction1": {"quantity": 3, "distance": 3e8}},
    ),
    ("an offset past it", [*SKETCH, LINE], "sketch.offset", {"curve": "L1", "distance": 2e8}),
    (
        "a DXF inserted into the open sketch past it",
        [*SKETCH, LINE, ["sketch.finish", {}], ["sketch.export_dxf", {"sketch": "Sketch1", "path": "{tmp}/line.dxf"}], ["sketch.create", {"plane": "XZ"}]],
        "sketch.insert_dxf",
        {"file": "{tmp}/line.dxf", "x": 5e8, "y": 0},
    ),
    (
        "another sketch's dimension driven past it by an expression",
        [
            *SKETCH,
            LINE,
            DIMENSION,
            ["sketch.finish", {}],
            ["sketch.create", {"plane": "XZ"}],
            LINE,
            ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}],
            ["sketch.dimension.set", {"dimension": "d2", "value": "d1 * 100000"}],
            ["sketch.finish", {}],
            ["sketch.edit", {"sketch": "Sketch1"}],
        ],
        "sketch.dimension.set",
        {"dimension": "d1", "value": "2000"},
    ),
    (
        "an SVG inserted at a scale past it",
        [*SKETCH, LINE, ["sketch.finish", {}], ["sketch.export_svg", {"sketch": "Sketch1", "path": "{tmp}/line.svg"}]],
        "sketch.insert_svg",
        {"file": "{tmp}/line.svg", "plane": "YZ", "scale": 1e8},
    ),
]


def run_start(builtins: Any, steps: list[list[Any]], tmp: Path) -> Session:
    session = Session(builtins)
    for step, values in steps:
        done = session.execute(step, json.loads(json.dumps(values).replace("{tmp}", tmp.as_posix())))
        assert done.ok, (step, done.error)
    return session


@pytest.mark.parametrize("words, start, command, params", REACH_ASKS, ids=[r[0] for r in REACH_ASKS])
def test_a_command_that_would_put_a_place_or_a_size_past_the_reach_is_refused_before_anything_changes(builtins, tmp_path, words, start, command, params):
    from tests import hostile

    session = run_start(builtins, start, tmp_path)
    before = hostile.snapshot(session)
    result = session.execute(command, json.loads(json.dumps(params).replace("{tmp}", tmp_path.as_posix())))
    assert not result.ok, f"{words}: done"
    assert result.error.code == "sketch.reach", (words, result.error)
    assert "100 km (1e8 mm)" in result.error.message, result.error.message
    assert re.search(r"a sketch holds( \(and \d+ more past it\))?\.$", result.error.message), result.error.message  # its words whole
    assert hostile.snapshot(session) == before, f"{words}: something changed"
    if session.active_sketch is not None:
        assert session.execute("sketch.finish", {}).ok
    session.save(tmp_path / "after.jjcad")
    assert Session(builtins).open(tmp_path / "after.jjcad").check() == [], f"{words}: the design saved after the refusal does not open clean"


def test_a_refusal_names_the_first_place_and_counts_the_rest(builtins, tmp_path):
    session = run_start(builtins, SKETCH, tmp_path)
    result = session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [2e8, 0.0]}]})
    assert result.error.message == (
        "L1's end lies 200,000,000 mm from the sketch's origin, past the 100 km (1e8 mm) from its origin a sketch holds (and 1 more past it)."
    ), result.error.message


def test_a_feature_s_values_set_past_the_reach_are_taken_back(builtins):
    """An add-on's direct write of a sketch's values (``SetFeatureParams``): the rebuild solves it past the reach, so
    the step is taken back and refused with ``sketch.reach``, the design as it was (the review's blocker 1 (c))."""
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    held, depth = feature.params, session.undo.depth
    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    with pytest.raises(SketchError) as caught:
        session.push(SetFeatureParams(session.document, feature, far))
    assert code_of(caught.value) == "sketch.reach" and str(caught.value).startswith("Edit Sketch1 was not done, so nothing changed: in Sketch1, ")
    assert feature.params == held and session.undo.depth == depth and session.document.check() == []


FAR_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><line x1="2e9" y1="0" x2="2.1e9" y2="0" stroke="black"/></svg>'


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_drawing_opened_past_the_reach_is_refused_and_the_design_open_stays(tmp_path, kind):
    """File > Open of a DXF or an SVG whose places lie past the reach opens nothing (the review's blocker 2)."""
    path = tmp_path / f"far.{kind}"
    if kind == "dxf":
        import ezdxf

        drawing = ezdxf.new()
        drawing.modelspace().add_line((5e8, 0.0), (5e8 + 10.0, 0.0))
        drawing.saveas(path)
    else:
        path.write_text(FAR_SVG, encoding="utf-8")
    from jjcad.core.sketch.dxf import read_dxf
    from jjcad.core.sketch.imported import UNIT_MM, place
    from jjcad.core.sketch.svg import read_svg
    from jjcad.core.sketch.transform import Similarity

    # the window's opener places the drawing at its own places (File > Open hands it the file, and its units dialog
    # needs the window), then calls ``refuse_past_reach`` before it opens anything: the next test holds that call
    drawing = read_dxf(str(path)) if kind == "dxf" else read_svg(str(path))
    sketch = Sketch()
    place(sketch, drawing, Similarity(UNIT_MM["mm"]) if kind == "dxf" else Similarity(), None)
    with pytest.raises(SketchError) as caught:
        refuse_past_reach(sketch, drawing.name, kind.upper())
    words = str(caught.value)
    assert (
        code_of(caught.value) == "sketch.reach"
        and words.startswith(f"far.{kind} was not opened: L1's ")
        and f"Insert {kind.upper()} at a nearer place" in words
    ), words


def test_each_drawing_opener_refuses_past_the_reach_before_it_opens_anything():
    """File > Open's two openers call `refuse_past_reach` on the placed sketch before `set_document` (read from their
    source: the openers ask their units in the window)."""
    import ast

    for rel, name in (("jjcad/plugins/sketch/insert_tools.py", "open_dxf"), ("jjcad/plugins/sketch/insert_svg_tools.py", "open_svg")):
        tree = ast.parse((Path(__file__).resolve().parents[2] / rel).read_text(encoding="utf-8"))
        opener = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)
        calls = [(node.lineno, getattr(node.func, "id", getattr(node.func, "attr", ""))) for node in ast.walk(opener) if isinstance(node, ast.Call)]
        refused = [line for line, called in calls if called == "refuse_past_reach"]
        opened = [line for line, called in calls if called == "set_document"]
        assert refused and opened and max(refused) < min(opened), (name, calls)


def test_a_circle_just_inside_the_reach_is_drawn(builtins, tmp_path):
    session = run_start(builtins, SKETCH, tmp_path)
    assert session.execute("sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [0.99e8, 0.0]}]}).ok
    assert past_reach(session.active_sketch.sketch) == []


# -- the switch -----------------------------------------------------------------------------------------------------


def broken_params(document: Document) -> dict[str, Any]:
    """The sketch with a line numbered past its counter: a fault the rebuild does not see (a reference that names
    nothing it refuses already), so only the check finds it."""
    return sketch_params(document, lambda s: s.entities.__setitem__("L7", Line("L7", start=(0.0, 5.0), end=(9.0, 5.0))))


def test_the_switch_refuses_a_step_that_leaves_the_design_wrong_and_takes_it_back(builtins, monkeypatch):
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    held, depth = feature.params, session.undo.depth
    monkeypatch.setenv(CHECKS, "1")
    with pytest.raises(RuntimeError) as caught:
        session.push(SetFeatureParams(session.document, feature, broken_params(session.document)))
    assert code_of(caught.value) == "design.check"
    assert str(caught.value) == (
        "After Edit Sketch1 the design is wrong inside: Sketch1: L7 is numbered past the highest L number the sketch has given (2), so a new one could be given an id in use."
    )
    assert feature.params == held and session.undo.depth == depth, "the step is taken back"
    monkeypatch.delenv(CHECKS)
    session.push(SetFeatureParams(session.document, feature, broken_params(session.document)))  # off: the user's session today
    assert session.undo.depth == depth + 1


class BreaksOnUndo(Command):
    """A step whose undo leaves a reference that names nothing."""

    def __init__(self, document: Document) -> None:
        self.document, self.label = document, "Break on undo"
        self.feature = document.features[1]
        self.good, self.bad = self.feature.params, broken_params(document)

    def do(self) -> None:
        self.feature.params = self.good

    def undo(self) -> None:
        self.feature.params = self.bad


def test_the_switch_names_a_design_an_undo_or_a_redo_leaves_wrong(builtins, monkeypatch):
    session = Session(builtins, made_design(builtins))
    monkeypatch.setenv(CHECKS, "1")
    session.push(BreaksOnUndo(session.document))
    with pytest.raises(RuntimeError) as caught:
        session.do_undo()
    assert code_of(caught.value) == "design.check" and str(caught.value).startswith("After the undo of Break on undo the design is wrong inside: ")


class BreaksOnRedo(Command):
    """A step done well the first time and wrong when it is done again (a redo)."""

    def __init__(self, document: Document) -> None:
        self.document, self.label, self.done = document, "Break on redo", 0
        self.feature = document.features[1]
        self.good, self.bad = self.feature.params, broken_params(document)

    def do(self) -> None:
        self.done += 1
        self.feature.params = self.good if self.done == 1 else self.bad

    def undo(self) -> None:
        self.feature.params = self.good


def test_the_switch_names_a_design_a_redo_leaves_wrong(builtins, monkeypatch):
    session = Session(builtins, made_design(builtins))
    monkeypatch.setenv(CHECKS, "1")
    session.push(BreaksOnRedo(session.document))
    session.do_undo()
    with pytest.raises(RuntimeError) as caught:
        session.do_redo()
    assert code_of(caught.value) == "design.check" and str(caught.value).startswith("After the redo of Break on redo the design is wrong inside: ")


def long_sketch(count: int) -> Sketch:
    """``count`` lines in a chain, each end joined to the next one's start and each line's length a dimension."""
    sketch = Sketch()
    for i in range(count):
        line = sketch.add_line((float(i), 0.0), (float(i + 1), 0.0))
        sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 1.0)
        if i:
            sketch.add_constraint("coincident", [f"L{i}.end", f"{line.id}.start"], badge=False)
    return sketch


def test_the_design_check_costs_little_at_50_and_400_entities(builtins):
    """Its cost, for the planner chat (decision 358: the switch stays off for the user until it is reported): the
    faster of two timings of ``Document.check()`` on a design of one sketch, the slower printed (decision 168)."""
    figures = {}
    for count in (50, 400):
        document = Document()
        document.add_feature(builtins.feature_type("Sketch")("Sketch1", long_sketch(count).to_params()))
        document.dimension_counter = count
        document.note_ids()
        samples = []
        for _ in range(2):
            started = time.perf_counter()
            wrong = document.check()
            samples.append(time.perf_counter() - started)
        assert wrong == []
        figures[count] = (min(samples), max(samples))
    print("E25: Document.check " + "; ".join(f"at {n} entities {lo * 1000:.1f} ms (slower {hi * 1000:.1f} ms)" for n, (lo, hi) in figures.items()))
    limit = 1.0 if RUNNER else 0.25  # seconds at 400 entities: the runner's tier, then this PC's
    assert figures[400][0] < limit, f"Document.check took {figures[400][0]:.3f} s at 400 entities (limit {limit} s)"
    assert math.isfinite(figures[50][0])
