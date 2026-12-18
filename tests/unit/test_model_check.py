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
from jjcad.core.document import Document, RegenError, missing_feature
from jjcad.core.errors import code_of
from jjcad.core.session import CHECKS, Session
from jjcad.core.sketch.check import REACH_WORDS, past_reach, refusal_code, refuse_past_reach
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
    (
        "a constraint whose kind is two words with too many members",
        lambda s: put(s, Constraint("K2", "ellipse_major", ["L1", "L2", "L1.start"])),
        "K2 (an ellipse major constraint) has 3 members where it takes 2.",
    ),
    (
        "a constraint that takes one member or two with three",
        lambda s: put(s, Constraint("K2", "horizontal", ["L1", "L2", "L1.start"])),
        "K2 (a horizontal constraint) has 3 members where it takes 1 or 2.",
    ),
    (
        "a constraint whose kind is two words naming nothing",
        lambda s: put(s, Constraint("K2", "ellipse_major", ["L1", "L9"])),
        "K2 (an ellipse major constraint) names L9, which is not in the sketch.",
    ),
    (
        "a dimension whose kind is two words naming nothing",
        lambda s: put(s, Dimension("d2", "distance_x", ["L1.start", "L9.end"], 5.0)),
        "d2 (a distance x dimension) names L9.end, which is not in the sketch.",
    ),
    (
        "a sketch that has given no number of a kind",
        lambda s: s.next_ids.pop("L"),
        "L1 is numbered past the highest L number the sketch has given (0), so a new one could be given an id in use.",
    ),
    (
        "a radius dimension past the reach",
        lambda s: (s.add_circle((0.0, 0.0), 5.0), s.add_dimension("radius", ["C1"], 2e8)),
        f"d2's value of 200,000,000 mm is {REACH_WORDS}.",
    ),
    (
        "a diameter dimension past the reach (twice its radius)",
        lambda s: (s.add_circle((0.0, 0.0), 5.0), s.add_dimension("diameter", ["C1"], 2.2e8)),
        f"d2's value of 220,000,000 mm is {REACH_WORDS}.",
    ),
]


def test_each_kind_of_constraint_and_dimension_the_solver_has_a_count_for_is_held_to_it():
    """The member counts are the solver's own (its builders): a kind with no count would let any number through, so each
    kind is in its table (the kinds with a rule of their own in ``_composite_counts`` aside)."""
    from jjcad.core.sketch.check import CONSTRAINT_COUNTS, DIMENSION_COUNTS
    from jjcad.core.sketch.model import DIMENSION_TYPES
    from jjcad.solver.backend import GEOMETRIC_TYPES

    composite = {"polygon", "offset", "pattern"}
    assert set(GEOMETRIC_TYPES) - set(CONSTRAINT_COUNTS) <= composite, set(GEOMETRIC_TYPES) - set(CONSTRAINT_COUNTS)
    assert set(CONSTRAINT_COUNTS) <= set(GEOMETRIC_TYPES)
    assert set(DIMENSION_COUNTS) <= set(DIMENSION_TYPES)
    sketch = base()
    for kind, allowed in CONSTRAINT_COUNTS.items():
        for count in range(1, 6):
            refs = (["L1", "L2", "L1.start", "L1.end", "L2.end", "L2.start"])[:count]
            words = Constraint("K2", kind, refs)
            sketch.constraints["K2"] = words
            said = [s for s in sketch.check() if s.startswith("K2 (") and "members where" in s or s.startswith("K2 (") and "member where" in s]
            assert bool(said) == (count not in allowed), (kind, count, said)
    sketch.constraints.pop("K2")


def test_a_circle_a_point_and_a_spline_pole_exactly_at_the_reach_are_inside_it():
    """``past``: at 1e8 mm exactly is no further than the reach holds."""
    sketch = base()
    sketch.add_circle((0.0, 0.0), 1e8)
    sketch.add_point((1e8, 0.0))
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 5.0), (20.0, 0.0)])
    spline.poles[1] = (0.0, 1e8)
    sketch.add_dimension("radius", ["C1"], 1e8)
    assert past_reach(sketch) == []
    assert past_reach(Sketch()) == []


def test_a_diameter_is_judged_by_the_radius_it_gives_and_a_diametral_distance_by_its_half():
    sketch = base()
    sketch.add_circle((0.0, 0.0), 5.0)
    sketch.add_dimension("diameter", ["C1"], 1.9e8)  # a radius of 0.95e8, inside
    assert past_reach(sketch) == []
    sketch.dimensions["d2"].value = 2.1e8
    assert len(past_reach(sketch)) == 1


def test_a_spline_with_two_far_poles_is_named_once():
    sketch = base()
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 5.0), (20.0, 0.0)])
    spline.poles[1], spline.poles[2] = (3e8, 0.0), (4e8, 0.0)
    assert [s for s in past_reach(sketch) if "control point" in s] == [f"S1's control point 2 lies 300,000,000 mm from the sketch's origin, {REACH_WORDS}."]


def test_a_number_that_is_not_finite_is_named_by_its_key_in_words():
    from jjcad.core.sketch.check import not_finite

    assert not_finite("T1", {"text_height": NAN, "size": 1.0}) == ["T1 holds a number that is not finite in its text height (nan)."]


def test_a_whole_number_past_any_float_is_named_and_never_raised():
    """The nightly fuzz of 2026-12-18 (the kept file cd8dae76126fb75a.jjcad): a damaged design whose Box height is an
    integer of 400 digits. ``math.isfinite`` raises on such a number, which crashed the open's check where it is to
    refuse the file; it is named in a sentence that quotes its first digits only."""
    from jjcad.core.sketch.check import not_finite

    assert not_finite("Box1", {"width": 20, "height": 10**400, "depth": [1, -(10**400)]}) == [
        "Box1 holds a whole number too large for any design in its height (" + "1" + "0" * 39 + "..., 401 digits).",
        "Box1 holds a whole number too large for any design in its depth (-1" + "0" * 38 + "..., 401 digits).",
    ]
    assert not_finite("Box1", {"height": 10**300, "count": 7}) == []  # large, and a number a float holds


def test_a_sketch_point_far_out_is_named_by_its_place():
    sketch = base()
    sketch.add_point((0.0, 2e8))
    assert any(s.startswith("P1's place lies 200,000,000 mm from the sketch's origin") for s in past_reach(sketch)), past_reach(sketch)


def test_each_fault_is_said_though_an_earlier_one_of_its_kind_is_of_no_known_kind():
    sketch = base()
    put(sketch, Constraint("K2", "glued", ["L1"]))
    put(sketch, Constraint("K3", "parallel", ["L1", "L9"]))
    put(sketch, Dimension("d2", "weight", ["L1"], 1.0))
    put(sketch, Dimension("d3", "radius", ["L9"], 5.0))
    said = sketch.check()
    assert "K3 (a parallel constraint) names L9, which is not in the sketch." in said, said
    assert "d3 (a radius dimension) names L9, which is not in the sketch." in said, said


def test_a_sketch_solved_past_the_reach_is_refused_with_its_words_its_dof_and_no_conflict():
    """The solve's own report (with no earlier one to read): its words are the reach's, no conflict is named and the
    degrees of freedom are the sketch's."""
    from jjcad.core.sketch.solve import solve_sketch

    sketch = Sketch()
    sketch.add_line((9e7, 0.0), (9e7 + 20.0, 0.0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 5e7)
    report = solve_sketch(sketch)
    assert report.status == "failed" and report.reach and report.message == report.reach and report.conflict_words == ""
    assert report.dof == 1
    from jjcad.core.sketch.solve import word_report

    worded = word_report(report, sketch)
    assert worded.message == report.reach and worded.conflict_words == ""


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
        "a parameter that drives a suppressed sketch's dimension past it",
        [
            *SKETCH,
            LINE,
            DIMENSION,
            ["parameters.set", {"name": "W", "expression": "20 mm"}],
            ["sketch.dimension.set", {"dimension": "d1", "value": "W"}],
            ["sketch.finish", {}],
            ["feature.suppress", {"name": "Sketch1", "suppressed": True}],
        ],
        "parameters.set",
        {"name": "W", "expression": "200000000 mm"},
    ),
    (
        "a parameter whose rebuild solves a line past it",
        [
            *SKETCH,
            ["sketch.line", {"points": [{"at": [9e7, 0.0]}, {"at": [9e7 + 20.0, 0.0]}]}],
            ["sketch.constraint.fix", {"refs": ["L1.start"]}],
            DIMENSION,
            ["parameters.set", {"name": "W", "expression": "20 mm"}],
            ["sketch.dimension.set", {"dimension": "d1", "value": "W"}],
            ["sketch.finish", {}],
        ],
        "parameters.set",
        {"name": "W", "expression": "50000000 mm"},
    ),
    (
        "an Equal that makes a driven dimension drive another sketch past it",
        [
            *SKETCH,
            LINE,
            ["sketch.line", {"points": [{"at": [0.0, 10.0]}, {"at": [2000.0, 10.0]}]}],
            ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"], "driven": True}],
            ["sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"]}],
            ["sketch.finish", {}],
            ["sketch.create", {"plane": "XZ"}],
            LINE,
            ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}],
            ["sketch.dimension.set", {"dimension": "d3", "value": "d1 * 100000"}],
            ["sketch.finish", {}],
            ["sketch.edit", {"sketch": "Sketch1"}],
        ],
        "sketch.constraint.equal",
        {"refs": ["L1", "L2"]},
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
    longer = sketch_params(session.document, lambda s: setattr(s.entities["L1"], "end", (2e8, 0.0)))
    with pytest.raises(SketchError) as caught:
        session.push(SetFeatureParams(session.document, feature, longer))
    assert "in Sketch1, L1's end lies 200,000,000 mm from the sketch's origin" in str(caught.value), caught.value  # its words as they are


FAR_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><line x1="2e9" y1="0" x2="2.1e9" y2="0" stroke="black"/></svg>'


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_file_open_of_a_drawing_past_the_reach_warns_and_leaves_the_design_open(builtins, monkeypatch, tmp_path, kind):
    """File > Open of a DXF or an SVG whose places lie past the reach opens nothing (the review's blocker 2): its box
    says so in the reach's sentence, and the design open is the one it was. The openers ask nothing, so a headless
    run calls them as the window does."""
    from types import SimpleNamespace

    from jjcad.plugins.sketch import insert_svg_tools, insert_tools

    path = tmp_path / f"far.{kind}"
    if kind == "dxf":
        import ezdxf

        drawing = ezdxf.new()
        drawing.modelspace().add_line((5e8, 0.0), (5e8 + 10.0, 0.0))
        drawing.saveas(path)
    else:
        path.write_text(FAR_SVG, encoding="utf-8")
    boxes: list[tuple[Any, ...]] = []
    opener_module = insert_tools if kind == "dxf" else insert_svg_tools
    monkeypatch.setattr(opener_module, "QMessageBox", SimpleNamespace(warning=lambda *args, **_kwargs: boxes.append(args)))  # no display here
    session = Session(builtins, made_design(builtins))
    document, features = session.document, list(session.document.features)
    (opener_module.open_dxf if kind == "dxf" else opener_module.open_svg)(session, str(path))
    assert session.document is document and list(document.features) == features
    assert len(boxes) == 1 and boxes[0][1] == f"Cannot open {kind.upper()} file", boxes
    words = str(boxes[0][2])
    assert words.startswith(f"far.{kind} was not opened: L1's start lies ") and "past the 100 km (1e8 mm) from its origin a sketch holds" in words, words
    assert f"Insert {kind.upper()} at a nearer place" in words and "smaller scale" in words, words


def test_the_code_of_a_drawing_past_the_reach_is_sketch_reach(builtins, tmp_path):
    """``refuse_past_reach``'s error object: its code and its sentence, the first place named."""
    path = tmp_path / "far.svg"
    path.write_text(FAR_SVG, encoding="utf-8")
    from jjcad.core.sketch.imported import place
    from jjcad.core.sketch.svg import read_svg
    from jjcad.core.sketch.transform import Similarity

    drawing = read_svg(str(path))
    sketch = Sketch()
    place(sketch, drawing, Similarity(), None)
    with pytest.raises(SketchError) as caught:
        refuse_past_reach(sketch, drawing.name, "SVG")
    assert code_of(caught.value) == "sketch.reach" and str(caught.value).startswith("far.svg was not opened: L1's start lies "), caught.value


@pytest.mark.parametrize("route", ["a dimension set in the open sketch", "a model parameter", "a user parameter"])
def test_a_refused_step_leaves_no_value_behind_where_an_expression_does_not_evaluate(builtins, tmp_path, route):
    """The review's rounds 2 and 3: Sketch2's ``d2`` divides by ``d1 - 20 mm``, so with ``d1`` at 20 it keeps its last
    value; a step refused for the reach is taken back with the values as they were, not the refused step's: whether the
    push takes the step back (the sketch's edit) or the command refuses itself (the parameters table's edits)."""
    from tests import hostile

    sketch2 = [
        ["sketch.create", {"plane": "XZ"}],
        LINE,
        ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}],
        ["sketch.dimension.set", {"dimension": "d2", "value": "20 mm * (1 mm / (d1 - 20 mm))"}],
        ["sketch.finish", {}],
    ]
    first = [
        *SKETCH,
        ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [21.0, 0.0]}]}],
        DIMENSION,
    ]
    session = run_start(builtins, [*first, ["sketch.finish", {}], *sketch2], tmp_path)
    assert session.execute("sketch.edit", {"sketch": "Sketch1"}).ok
    assert session.execute("sketch.dimension.set", {"dimension": "d1", "value": "20"}).ok  # accepted: d2 fails and keeps its value
    if route == "a user parameter":
        assert session.execute("parameters.set", {"name": "W", "expression": "20 mm"}).ok
        assert session.execute("sketch.dimension.set", {"dimension": "d1", "value": "W"}).ok
    if route != "a dimension set in the open sketch":
        assert session.execute("sketch.finish", {}).ok
    if route == "a dimension set in the open sketch":
        command, params = "sketch.dimension.set", {"dimension": "d1", "value": "20.0000001"}
    elif route == "a model parameter":
        command, params = "parameters.set", {"name": "d1", "expression": "20.0000001"}
    else:
        command, params = "parameters.set", {"name": "W", "expression": "20.0000001 mm"}
    before = hostile.snapshot(session)
    result = session.execute(command, params)
    assert not result.ok and result.error.code == "sketch.reach", (route, result.error)
    assert hostile.snapshot(session) == before, f"{route}: something changed"
    if session.active_sketch is not None:
        assert session.execute("sketch.finish", {}).ok
    session.save(tmp_path / "after.jjcad")
    assert Session(builtins).open(tmp_path / "after.jjcad").check() == [], route


def test_a_sketch_that_is_not_rebuilt_is_refused_past_the_reach_as_a_built_one_is(builtins):
    """The review's round 2, blocker 1: a sketch waiting on a missing add-on's feature (item E12) is not built, so its
    values are judged as the save would hold them; an add-on's direct write of them past the reach is refused."""
    sketch = base()
    sketch.dimensions.clear()
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 20.0, dimension_id="d1")
    params = {**sketch.to_params(), "plane": {"kind": "face", "id": "F:Spacer1:top"}}
    document = Document.deserialize(
        {
            "features": [
                {"name": "Spacer1", "type": "Spacer", "params": {"gap": 2.0}, "bodies": ["Body1"]},
                {"name": "Sketch1", "type": "Sketch", "params": params},
            ],
            "body_counter": 1,
            "dimension_counter": 1,
        }
    )
    document.regenerate()
    assert document.waiting == {"Sketch1": ["Spacer1"]} and "Sketch1" not in document.sketches
    session = Session(builtins, document)
    feature = document.features[1]
    held, depth = feature.params, session.undo.depth
    far = {**held, "dimensions": [{**d, "expr": "200000000", "value": 2e8} for d in held["dimensions"]]}
    with pytest.raises(SketchError) as caught:
        session.push(SetFeatureParams(document, feature, far))
    assert code_of(caught.value) == "sketch.reach" and "in Sketch1, d1's value of 200,000,000 mm is past" in str(caught.value), caught.value
    assert feature.params == held and session.undo.depth == depth and document.waiting == {"Sketch1": ["Spacer1"]}


@pytest.mark.parametrize(
    "values",
    [
        {"constraints": [{"id": "K1", "type": "parallel", "refs": [1, 2]}]},
        {"constraints": ["K1"]},
        {"entities": ["L1"]},
        {"entities": [{"id": "A1", "type": "arc", "center": [5.0]}]},
    ],
)
def test_a_suppressed_sketch_s_values_that_do_not_read_never_stop_a_push(builtins, tmp_path, values):
    """The reach is judged on what a save would hold of a sketch the rebuild does not build; a value that does not read
    there is the open's to refuse, and a push goes on, as does the next one (the review's round 3, major 2)."""
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    feature.suppressed = True
    session.document.regenerate()
    session.push(SetFeatureParams(session.document, feature, {**feature.params, **values}))
    assert session.undo.depth == 1
    session.push(SetFeatureParams(session.document, feature, {**feature.params, **values}))
    assert session.undo.depth == 2
    path = tmp_path / "broken.jjcad"
    session.save(path)
    with pytest.raises(fileformat.FileFormatError) as caught:
        Session(builtins).open(path)
    assert code_of(caught.value) == "file.check" and "Sketch1 does not read" in str(caught.value), caught.value


@pytest.mark.parametrize("kept", ["a user parameter", "a sketch's dimension"])
def test_a_refused_step_is_taken_back_where_its_undo_cannot_rebuild_with_the_values_the_step_left(builtins, tmp_path, kept):
    """The review's round 4, major 1: the fillet's radius is ``P`` (or Sketch3's ``d3``), 0.3 mm a millimetre of ``d1``
    through an expression that does not evaluate at ``d1`` 20, where it keeps its 9 mm; with ``d1`` 2000 the box and its
    fillet of radius 600 build and Sketch2's ``d2`` lies past the reach. The undo rebuilds with ``d1`` 20 but the radius
    still at 600, a fillet no 60 mm box takes, so it is done again with the values as they were, then taken back."""
    from tests import hostile

    radius = [["parameters.set", {"name": "P", "expression": "0.3 mm * ((d1 - 20 mm) / (d1 - 20 mm)) * (d1 / (1 mm))"}]]
    if kept != "a user parameter":
        radius = [
            ["sketch.create", {"plane": "YZ"}],
            ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [9.0, 0.0]}]}],
            ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}],
            ["sketch.dimension.set", {"dimension": "d2", "value": "0.3 mm * ((d1 - 20 mm) / (d1 - 20 mm)) * (d1 / (1 mm))"}],
            ["sketch.finish", {}],
        ]
    session = run_start(
        builtins,
        [
            *SKETCH,
            ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [30.0, 0.0]}]}],
            DIMENSION,
            ["sketch.finish", {}],
            *radius,
            ["parameters.set", {"name": "L", "expression": "3 * d1"}],
            ["solid.box", {"length": "L", "width": "L", "height": "L"}],
            ["solid.fillet", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": "P" if kept == "a user parameter" else "d2"}],
            ["sketch.create", {"plane": "XZ"}],
            LINE,
            ["sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]}],
            ["sketch.dimension.set", {"dimension": "d2" if kept == "a user parameter" else "d3", "value": "d1 * 100000"}],
            ["sketch.finish", {}],
            ["sketch.edit", {"sketch": "Sketch1"}],
            ["sketch.dimension.set", {"dimension": "d1", "value": "20"}],
        ],
        tmp_path,
    )
    before = hostile.snapshot(session)
    result = session.execute("sketch.dimension.set", {"dimension": "d1", "value": "2000"})
    assert not result.ok and result.error.code == "sketch.reach", result.error
    assert hostile.snapshot(session) == before
    assert session.execute("sketch.finish", {}).ok
    session.save(tmp_path / "after.jjcad")
    assert Session(builtins).open(tmp_path / "after.jjcad").check() == []


def test_the_values_written_before_a_second_undo_are_each_sketch_dimension_s_by_its_id_and_the_parameters_by_name(builtins):
    """``Session._write_values``: the values held before the step are put back into what stands now, the names and the
    expressions as they are (a rename's undo needs the new name); a dimension the step added is left alone."""
    session = Session(builtins, made_design(builtins))
    document = session.document
    feature = document.features[1]
    held = [(feature, feature.params)], document.parameters.copy()
    first, second = feature.params["dimensions"][0]["id"], "d9"
    dims = [{**d, "value": 99.0, "expr": "99", "name": "renamed"} for d in feature.params["dimensions"]]
    feature.params = {**feature.params, "dimensions": [*dims, {"id": second, "type": "distance", "refs": ["L2.start", "L2.end"], "value": 7.0, "expr": "7"}]}
    document.parameters["W"]["value"] = 77.0
    document.parameters["V"] = {"expr": "5 mm", "value": 5.0, "unit": "mm", "comment": ""}
    session._write_values(held)
    values = {d["id"]: (d["value"], d["expr"]) for d in feature.params["dimensions"]}
    assert values == {first: (20.0, "99"), second: (7.0, "7")}, values
    assert document.parameters["W"]["value"] == 20.0 and document.parameters["V"]["value"] == 5.0


def test_a_step_whose_undo_and_the_do_after_it_both_fail_leaves_no_step_and_no_line(builtins):
    """Round 4, major 2: such a step comes off the history (``UndoStack._take_back``), so nothing is recorded for it and
    the design's values are put back, the failure going on to the caller."""
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    held = feature.params
    calls: list[str] = []

    class Broken(SetFeatureParams):
        label = "Edit Sketch1"

        def do(self) -> None:
            calls.append("do")
            if len(calls) > 1:
                raise RuntimeError("the redo failed")
            super().do()

        def undo(self) -> None:
            calls.append("undo")
            raise RuntimeError("the undo failed")

    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    session.dirty = False
    heard: list[str] = []
    session.subscribe(heard.append)
    lines = session.journal.lines()
    with pytest.raises(RuntimeError, match="the undo failed"):
        session.push(Broken(session.document, feature, far))
    assert calls == ["do", "undo", "do"] and session.undo.depth == 0 and session.undo.redo() is None
    assert session.journal.lines() == lines and session.dirty and "history" in heard
    assert feature.params == held and session.document.check() == []


def test_the_switch_takes_back_a_step_that_puts_a_value_that_does_not_read_in_a_suppressed_sketch(builtins, monkeypatch):
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    feature.suppressed = True
    session.document.regenerate()
    monkeypatch.setenv(CHECKS, "1")
    with pytest.raises(RuntimeError) as caught:
        session.push(SetFeatureParams(session.document, feature, {**feature.params, "constraints": [{"id": "K1", "type": "parallel", "refs": [1, 2]}]}))
    assert code_of(caught.value) == "design.check" and "Sketch1 does not read" in str(caught.value)
    assert session.undo.depth == 0


class Refusing(Command):
    """A command that changes what it should not and then refuses itself, as a real one's put-back leaves it."""

    label = "Refusing"

    def __init__(self, change: Callable[[], None]) -> None:
        self.change = change

    def do(self) -> None:
        self.change()
        raise ValueError("the command refuses itself")

    def undo(self) -> None:
        raise AssertionError("never made")


def test_a_refused_step_leaves_the_parameter_table_s_rows_in_their_places(builtins):
    """A row put back at the bottom is a change (a rename's undo leaves it so): the table's order is the design's."""
    session = Session(builtins, made_design(builtins))
    document = session.document
    document.parameters["V"] = {"expr": "5 mm", "value": 5.0, "unit": "mm", "comment": ""}

    def to_the_bottom() -> None:
        record = document.parameters.pop("W")
        document.parameters["W"] = record

    with pytest.raises(ValueError, match="refuses itself"):
        session.push(Refusing(to_the_bottom))
    assert list(document.parameters) == ["W", "V"] and session.undo.depth == 0


def test_a_design_that_fails_already_fails_as_it_did_when_a_refused_step_is_put_back(builtins, monkeypatch):
    """S22's case at the push's door: the rebuild of what was put back fails too, and the refusal heard is the
    command's own."""
    session = Session(builtins, made_design(builtins))
    document = session.document
    feature = document.features[1]

    def change() -> None:
        feature.params = {**feature.params, "extra": 1}

    def failing() -> None:
        raise RegenError(feature, ValueError("the design fails"))

    monkeypatch.setattr(document, "regenerate", failing)
    with pytest.raises(ValueError, match="refuses itself"):
        session.push(Refusing(change))
    assert "extra" not in feature.params


def test_a_step_whose_undo_fails_stands_with_its_mark_its_line_and_its_listeners_told(builtins):
    """Round 3, major 3: a step refused for the reach whose own undo fails stays in the history (its design holds it),
    so it is recorded as a step is: the design changed, the history told, its line in the record."""
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    heard: list[str] = []

    class Stuck(SetFeatureParams):
        label = "Edit Sketch1"

        def undo(self) -> None:
            raise RuntimeError("the undo failed")

    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    session.dirty = False
    session.subscribe(heard.append)
    lines = len(session.journal.lines())
    with pytest.raises(RuntimeError, match="the undo failed"):
        session.push(Stuck(session.document, feature, far))
    assert session.undo.depth == 1 and session.dirty and "history" in heard
    assert len(session.journal.lines()) > lines and session.journal.lines()[-1]["label"] == "Edit Sketch1"


def test_a_refused_step_leaves_the_redo_list_a_held_step_s_push_cleared_as_it_was(builtins):
    """Nothing shows a refused step was ever made: the redo list, and what an earlier step's push cleared, which a
    withdrawal of that step brings back (X17, F19)."""
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    first, held_step = SetFeatureParams(session.document, feature, {**feature.params}), SetFeatureParams(session.document, feature, {**feature.params})
    session.push(first)
    assert session.do_undo() is first
    session.push(held_step)  # clears the redo list, which its withdrawal brings back
    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    with pytest.raises(SketchError):
        session.push(SetFeatureParams(session.document, feature, far))
    assert session.undo.last is held_step
    assert session.undo.withdraw(held_step)
    assert session.undo.redo() is first


def test_renaming_a_sketch_that_lies_past_the_reach_is_not_refused_for_it(builtins):
    """The reach is compared by the sketch, not its name: a step that puts no place past the reach is kept though the
    design holds one (an older file's), as a rename would."""
    document = made_design(builtins)
    feature = document.features[1]
    feature.params = sketch_params(document, lambda s: setattr(s.entities["L1"], "end", (2e8, 0.0)))  # a file older than the reach
    document.regenerate()
    session = Session(builtins, document)

    class Rename(Command):
        label = "Rename Sketch1"

        def do(self) -> None:
            feature.name = "Outline"
            document.regenerate()

        def undo(self) -> None:
            feature.name = "Sketch1"
            document.regenerate()

    session.push(Rename())
    assert feature.name == "Outline" and session.undo.depth == 1


def test_a_step_refused_at_the_undo_limit_keeps_the_oldest_step(builtins):
    """A push outside a transaction at the undo list's limit does not drop the oldest step for a step that is refused."""
    session = Session(builtins, made_design(builtins))
    session.undo.limit = 1
    feature = session.document.features[1]
    session.push(SetFeatureParams(session.document, feature, {**feature.params}))
    (kept,) = session.undo._undo
    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    with pytest.raises(SketchError):
        session.push(SetFeatureParams(session.document, feature, far))
    assert session.undo._undo == [kept]
    session.push(SetFeatureParams(session.document, feature, {**feature.params}))
    assert len(session.undo._undo) == 1 and session.undo._undo != [kept], "the limit still holds for a step that stands"


def test_a_push_whose_rebuild_solves_a_sketch_past_the_reach_is_refused_though_its_stored_geometry_is_inside(builtins, tmp_path):
    """The built sketch's own report says it, not what it stores: the values its dimensions store lie inside the reach,
    the solve lands a point past it."""
    session = run_start(
        builtins,
        [*SKETCH, ["sketch.line", {"points": [{"at": [9e7, 0.0]}, {"at": [9e7 + 20.0, 0.0]}]}], ["sketch.constraint.fix", {"refs": ["L1.start"]}], DIMENSION, ["sketch.finish", {}]],
        tmp_path,
    )
    feature = session.document.features[0]
    held = feature.params
    far = {**held, "dimensions": [{**d, "expr": "50000000", "value": 5e7} for d in held["dimensions"]]}
    with pytest.raises(SketchError) as caught:
        session.push(SetFeatureParams(session.document, feature, far))
    assert code_of(caught.value) == "sketch.reach" and "L1's end lies 140,000,000 mm" in str(caught.value)
    assert feature.params == held


def test_a_rebuild_whose_solve_ends_past_the_reach_builds_the_stored_geometry(builtins, tmp_path):
    """The rebuild of a sketch whose solve puts a place past the reach builds the geometry the sketch stores, not the
    far places: a file whose stored values hold a value the geometry does not (a parameter changed by hand)."""
    session = run_start(
        builtins,
        [*SKETCH, ["sketch.line", {"points": [{"at": [9e7, 0.0]}, {"at": [9e7 + 20.0, 0.0]}]}], ["sketch.constraint.fix", {"refs": ["L1.start"]}], DIMENSION, ["sketch.finish", {}]],
        tmp_path,
    )
    feature = session.document.features[0]
    feature.params = {**feature.params, "dimensions": [{**d, "expr": "50000000", "value": 5e7} for d in feature.params["dimensions"]]}
    session.document.regenerate()
    result = session.document.sketches["Sketch1"]
    assert result.report.reach and result.sketch.entities["L1"].end == pytest.approx((9e7 + 20.0, 0.0))


def test_a_circle_just_inside_the_reach_is_drawn(builtins, tmp_path):
    session = run_start(builtins, SKETCH, tmp_path)
    assert session.execute("sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [0.99e8, 0.0]}]}).ok
    assert past_reach(session.active_sketch.sketch) == []


# -- the switch -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "command, params",
    [("sketch.dimension.set", {"dimension": "d1", "value": "25"}), ("sketch.constraint.equal", {"refs": ["L1", "L2"]})],
    ids=["a dimension set", "a constraint added"],
)
def test_the_switch_s_refusal_of_a_sketch_edit_keeps_its_code_and_is_never_reported_done(builtins, tmp_path, monkeypatch, command, params):
    """The switch finds the design wrong after a commit: the typed edit is refused with ``design.check``, not reported
    done (a commit refused otherwise than by the reach answered True, the review's round 2 note), the design as it was."""
    from tests import hostile

    session = run_start(builtins, [*SKETCH, LINE, ["sketch.line", {"points": [{"at": [0.0, 10.0]}, {"at": [20.0, 14.0]}]}], DIMENSION], tmp_path)
    before = hostile.snapshot(session)
    monkeypatch.setenv(CHECKS, "1")
    monkeypatch.setattr(session.document, "check", lambda built=True: ["Sketch1 is wrong inside."])
    result = session.execute(command, params)
    monkeypatch.delenv(CHECKS)
    assert not result.ok and result.error.code == "design.check" and "Sketch1 is wrong inside" in result.error.message, result.error
    assert hostile.snapshot(session) == before


def test_a_refusal_keeps_the_codes_of_the_reach_and_the_switch_and_no_other():
    from jjcad.core.errors import said

    assert refusal_code(said("x", "sketch.reach"), "sketch.edit.unsolved") == "sketch.reach"
    assert refusal_code(said("x", "design.check"), "sketch.edit.unsolved") == "design.check"
    assert refusal_code(said("x", "sketch.dimension.flips"), "sketch.edit.unsolved") == "sketch.edit.unsolved"
    assert refusal_code("x", "sketch.edit.unsolved") == "sketch.edit.unsolved"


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


SEVEN = [f"W{i}." for i in range(1, 8)]


@pytest.mark.parametrize("count, more", [(7, " And 2 more."), (5, "")])
def test_a_refused_file_names_five_sentences_and_counts_the_rest(builtins, tmp_path, monkeypatch, count, more):
    path = tmp_path / "many.jjcad"
    fileformat.save(made_design(builtins), path)
    monkeypatch.setattr(Document, "check", lambda self, built=True: SEVEN[:count])
    with pytest.raises(fileformat.FileFormatError) as caught:
        fileformat.load(path)
    assert str(caught.value) == f"many.jjcad was not opened: the design in it is wrong inside. W1. W2. W3. W4. W5.{more}"


class Unlabelled(SetFeatureParams):
    """A step with no label, as an add-on's own can be: its refusals name "the step"."""

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        self.label = ""


@pytest.mark.parametrize("command, label", [(SetFeatureParams, "Edit Sketch1"), (Unlabelled, "the step")])
def test_the_switch_names_the_step_five_sentences_and_the_rest_counted(builtins, monkeypatch, command, label):
    assert CHECKS == "JJCAD_CHECKS"
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    session.push(command(session.document, feature, {**feature.params}))
    monkeypatch.setenv(CHECKS, "1")
    monkeypatch.setattr(session.document, "check", lambda built=True: SEVEN)
    end = "the design is wrong inside: W1. W2. W3. W4. W5. And 2 more."
    with pytest.raises(RuntimeError) as caught:
        session.push(command(session.document, feature, {**feature.params}))
    assert str(caught.value) == f"After {label} {end}"
    with pytest.raises(RuntimeError) as caught:
        session.do_undo()
    assert str(caught.value) == f"After the undo of {label} {end}"
    with pytest.raises(RuntimeError) as caught:
        session.do_redo()
    assert str(caught.value) == f"After the redo of {label} {end}"


def test_a_step_with_no_label_past_the_reach_is_named_as_the_step(builtins):
    session = Session(builtins, made_design(builtins))
    feature = session.document.features[1]
    far = sketch_params(session.document, lambda s: setattr(s.dimensions["d1"], "expr", "200000000"))
    with pytest.raises(SketchError) as caught:
        session.push(Unlabelled(session.document, feature, far))
    assert str(caught.value).startswith("The step was not done, so nothing changed: in Sketch1, d1's value of 200,000,000 mm"), caught.value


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


@pytest.mark.timing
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
